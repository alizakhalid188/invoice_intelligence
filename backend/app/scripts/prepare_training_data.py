"""Merge the Kaggle procurement tables into one training frame.

The Kaggle *Procurement Invoice Fraud Dataset* ships several related tables
(``invoices``, ``labels``, ``suppliers`` and ``behavioural_features``) rather
than one flat file. ``train_model`` trains on a single table, so build it first:

    python -m app.scripts.download_dataset
    python -m app.scripts.prepare_training_data
    python -m app.scripts.train_model --data-path app/ml/data/kaggle/training_data.csv

The output is written to ``app/ml/data/kaggle/training_data.csv`` by default.
The directory is git-ignored, so neither the source tables nor the merged frame
are committed.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd


DEFAULT_DATA_DIR = (
    Path(__file__).resolve().parents[1] / "ml" / "data" / "kaggle"
)

REQUIRED_TABLES = {
    "invoices": "invoices.parquet",
    "labels": "labels.parquet",
    "suppliers": "suppliers.parquet",
    "behavioural": "behavioural_features.parquet",
}

OUTPUT_COLUMNS = [
    "vendor_name",
    "invoice_date",
    "invoice_amount",
    "payment_terms_days",
    "supplier_age_days",
    "vendor_invoice_count",
    "invoices_last_30_days",
    "amount_deviation_ratio",
    "is_fraud",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Directory containing the downloaded Kaggle tables.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output CSV path (default: <data-dir>/training_data.csv).",
    )

    return parser.parse_args()


def read_table(directory: Path, filename: str) -> pd.DataFrame:
    path = directory / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Missing {filename}. Download the dataset first with:\n"
            "    python -m app.scripts.download_dataset"
        )

    return pd.read_parquet(path)


def build_frame(directory: Path) -> pd.DataFrame:
    invoices = read_table(directory, REQUIRED_TABLES["invoices"])
    labels = read_table(directory, REQUIRED_TABLES["labels"])
    suppliers = read_table(directory, REQUIRED_TABLES["suppliers"])
    behavioural = read_table(directory, REQUIRED_TABLES["behavioural"])

    frame = invoices.merge(
        labels[["invoice_id", "is_fraud"]],
        on="invoice_id",
        how="inner",
    )

    frame = frame.merge(
        suppliers[
            ["supplier_id", "supplier_age_days", "avg_invoice_amount"]
        ],
        on="supplier_id",
        how="left",
    )

    frame = frame.merge(
        behavioural[["invoice_id", "supplier_invoice_count_30d"]],
        on="invoice_id",
        how="left",
    )

    frame["vendor_invoice_count"] = frame.groupby("supplier_id")[
        "invoice_id"
    ].transform("count")

    frame["payment_terms_days"] = (
        frame["payment_terms"]
        .astype(str)
        .str.extract(r"(\d+)")[0]
        .astype(float)
        .fillna(30.0)
    )

    frame["invoices_last_30_days"] = frame["supplier_invoice_count_30d"]

    frame["amount_deviation_ratio"] = np.where(
        frame["avg_invoice_amount"] > 0,
        frame["invoice_amount"] / frame["avg_invoice_amount"],
        1.0,
    )

    frame = frame.rename(columns={"supplier_id": "vendor_name"})

    return frame[OUTPUT_COLUMNS].dropna(
        subset=["vendor_name", "invoice_date", "invoice_amount", "is_fraud"]
    )


def main() -> int:
    args = parse_args()
    output = args.output or (args.data_dir / "training_data.csv")

    try:
        frame = build_frame(args.data_dir)
    except FileNotFoundError as error:
        print(str(error), file=sys.stderr)
        return 1
    except Exception as error:
        print(f"Could not build the training frame: {error}", file=sys.stderr)
        return 1

    output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output, index=False)

    print(f"Training frame written to: {output}")
    print(f"Rows: {len(frame)}")
    print(
        f"Fraud rows: {int(frame['is_fraud'].sum())} "
        f"({frame['is_fraud'].mean():.1%})"
    )
    print("\nTrain with:")
    print(f"    python -m app.scripts.train_model --data-path {output}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
