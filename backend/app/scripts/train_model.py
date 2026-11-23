"""Train the invoice-fraud models on a real, labelled Kaggle dataset.

There is no synthetic fallback: if the dataset is missing or unlabelled the
script fails with an actionable error rather than inventing rows.

Dataset (Apache-2.0):
    https://www.kaggle.com/datasets/tokelomashile2/procurement-invoice-fraud-dataset

Typical usage:
    python -m app.scripts.download_dataset
    python -m app.scripts.train_model --data-path app/ml/data/kaggle

Or point it at any CSV/Parquet/JSONL table with an invoice amount and a
binary fraud label:
    python -m app.scripts.train_model --data-path /path/to/invoices.csv
    python -m app.scripts.train_model --data-path /path/to/file.csv \
        --label-column is_fraud --mapping column_mapping.json
"""

from __future__ import annotations

import argparse
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.dataset_adapter import (
    DatasetError,
    inspect_dataset,
    load_mapping_file,
    load_training_frame,
)
from app.ml.features import FEATURES, TARGET

BASE_DIR = Path(__file__).resolve().parents[1]

DEFAULT_DATA_DIR = BASE_DIR / "ml" / "data" / "kaggle"

MODEL_DIR = BASE_DIR / "ml" / "saved_models"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--data-path",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help=(
            "CSV/Parquet/JSONL file, or a directory of tables. Defaults to "
            "app/ml/data/kaggle (run download_dataset first)."
        ),
    )
    parser.add_argument(
        "--label-column",
        default=None,
        help="Explicit name of the binary fraud label column.",
    )
    parser.add_argument(
        "--mapping",
        type=Path,
        default=None,
        help=(
            "Optional JSON file mapping canonical feature names to source "
            "columns, e.g. {\"invoice_amount\": \"Amount\"}."
        ),
    )
    parser.add_argument(
        "--test-size",
        type=float,
        default=0.2,
        help="Fraction of rows held out for evaluation (default 0.2).",
    )
    parser.add_argument(
        "--random-state",
        type=int,
        default=42,
        help="Random seed for the split (default 42).",
    )
    parser.add_argument(
        "--inspect",
        action="store_true",
        help=(
            "List the tabular files under --data-path and their columns, "
            "then exit without training."
        ),
    )

    return parser.parse_args()


def split_data(data: pd.DataFrame, test_size: float, random_state: int):
    labels = data[TARGET]

    if labels.nunique() < 2:
        raise SystemExit(
            "The dataset must contain both fraudulent and non-fraudulent "
            "invoices; only one class was found."
        )

    counts = labels.value_counts()
    stratify = labels if counts.min() >= 2 else None

    try:
        return train_test_split(
            data[FEATURES],
            labels,
            test_size=test_size,
            random_state=random_state,
            stratify=stratify,
        )
    except ValueError:
        # Extremely small or very imbalanced data can break stratification.
        return train_test_split(
            data[FEATURES],
            labels,
            test_size=test_size,
            random_state=random_state,
            stratify=None,
        )


def _metric(value: float) -> float | None:
    """Convert NaN/NumPy scalars to JSON-friendly Python values."""

    value = float(value)

    return None if math.isnan(value) else round(value, 6)


def evaluate(name: str, model, X_test, y_test) -> tuple[dict, dict]:
    print("\n" + "=" * 50)
    print("Training:", name)
    print("=" * 50)

    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)[:, 1]

    accuracy = accuracy_score(y_test, predictions)
    precision = precision_score(y_test, predictions, zero_division=0)
    recall = recall_score(y_test, predictions, zero_division=0)
    f1 = f1_score(y_test, predictions, zero_division=0)

    roc_auc = float("nan")
    pr_auc = float("nan")

    if y_test.nunique() > 1:
        roc_auc = roc_auc_score(y_test, probabilities)
        pr_auc = average_precision_score(y_test, probabilities)

    print(f"Accuracy:  {accuracy:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall:    {recall:.4f}")
    print(f"F1 Score:  {f1:.4f}")
    print(f"ROC-AUC:   {roc_auc:.4f}")
    print(f"PR-AUC:    {pr_auc:.4f}")

    matrix = confusion_matrix(y_test, predictions).tolist()

    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, predictions))

    print("\nClassification Report:")
    print(classification_report(y_test, predictions, zero_division=0))

    summary = {
        "Model": name,
        "Accuracy": accuracy,
        "Precision": precision,
        "Recall": recall,
        "F1 Score": f1,
        "ROC-AUC": roc_auc,
        "PR-AUC": pr_auc,
    }

    metrics = {
        "accuracy": _metric(accuracy),
        "precision": _metric(precision),
        "recall": _metric(recall),
        "f1_score": _metric(f1),
        "roc_auc": _metric(roc_auc),
        "pr_auc": _metric(pr_auc),
        "confusion_matrix": matrix,
        "test_rows": int(len(y_test)),
        "test_fraud_rows": int(y_test.sum()),
        "test_normal_rows": int(len(y_test) - y_test.sum()),
    }

    return summary, metrics


def build_models() -> dict[str, Pipeline]:
    return {
        "Logistic Regression": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "classifier",
                    LogisticRegression(
                        max_iter=2000,
                        random_state=42,
                        class_weight="balanced",
                    ),
                ),
            ]
        ),
        "Naive Bayes": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("classifier", GaussianNB()),
            ]
        ),
    }


def main() -> int:
    args = parse_args()

    if args.inspect:
        print(f"Inspecting tabular files under: {args.data_path}\n")

        try:
            items = inspect_dataset(args.data_path)
        except DatasetError as error:
            print(f"Dataset error: {error}", file=sys.stderr)
            return 1

        for item in items:
            print(item["file"])

            if "error" in item:
                print(f"  error: {item['error']}")
            else:
                print(f"  columns: {', '.join(item['columns'])}")

        return 0

    mapping = load_mapping_file(args.mapping) if args.mapping else None

    try:
        data, report = load_training_frame(
            args.data_path,
            mapping=mapping,
            label_column=args.label_column,
        )
    except DatasetError as error:
        print(f"Dataset error: {error}", file=sys.stderr)
        return 1

    print("\nDataset loaded successfully!")
    print(f"Source file: {report.source_file}")
    print(f"Dataset shape: {data.shape}")
    print(
        f"Fraud rows: {report.fraud_rows} / {report.rows} "
        f"({report.fraud_rows / max(report.rows, 1):.1%})"
    )

    print("\nResolved columns:")
    for feature, column in report.resolved.items():
        print(f"  {feature:<26} <- {column or '(not found)'}")

    if report.derived:
        print("\nDerived features:")
        for feature in report.derived:
            print(f"  {feature}")

    if report.defaulted:
        print("\nDefaulted features (no source column):")
        for feature in report.defaulted:
            print(f"  {feature}")

    X_train, X_test, y_train, y_test = split_data(
        data, args.test_size, args.random_state
    )

    print("\nTraining records:", len(X_train))
    print("Testing records:", len(X_test))

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    metadata = {
        "dataset": report.source_file,
        "rows": report.rows,
        "fraud_rows": report.fraud_rows,
        "features": FEATURES,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "test_size": args.test_size,
        "random_state": args.random_state,
    }

    results = []

    for name, model in build_models().items():
        model.fit(X_train, y_train)

        summary, metrics = evaluate(name, model, X_test, y_test)
        results.append(summary)

        filename = (
            "logistic_regression.joblib"
            if name == "Logistic Regression"
            else "naive_bayes.joblib"
        )

        joblib.dump(
            {
                "pipeline": model,
                "features": FEATURES,
                "metadata": metadata,
                "metrics": metrics,
            },
            MODEL_DIR / filename,
        )

        print(f"\nModel saved: {filename}")

    comparison = pd.DataFrame(results)

    print("\n\nMODEL PERFORMANCE COMPARISON")
    print("=" * 70)
    print(comparison.to_string(index=False))

    print("\nTraining completed successfully!")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
