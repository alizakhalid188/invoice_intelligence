"""Adapters for turning a real Kaggle dataset into the training frame.

The project's default dataset is
``tokelomashile2/procurement-invoice-fraud-dataset`` on Kaggle. It ships a
directory of tables (suppliers, departments, invoices, ...) plus invoice
images and JSON rationales, so the download is not a single tidy CSV. This
module:

1. discovers the most invoice-like tabular file in a directory,
2. maps its columns onto the project's canonical feature names, and
3. derives the behavioural features (deviation ratio, invoice frequency,
   payment terms, weekend flags, ...) when the source does not provide them.

Anything that cannot be mapped is filled with a documented neutral default and
reported, so training never silently invents a signal. The label column is
mandatory: training refuses to run on an unlabelled file.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

from app.ml.features import (
    FEATURES,
    FEATURE_DEFAULTS,
    RAW_FEATURES,
    TARGET,
    engineer_features,
)

DATASET_HANDLE = "tokelomashile2/procurement-invoice-fraud-dataset"

TABULAR_SUFFIXES = {".csv", ".parquet", ".jsonl", ".json", ".xlsx", ".xls"}

# Canonical feature -> candidate source column names. Matching is done after
# normalising columns to lower snake_case, so ``Invoice Amount`` and
# ``invoiceAmount`` both hit ``invoice_amount``.
COLUMN_ALIASES: dict[str, list[str]] = {
    "invoice_amount": [
        "invoice_amount", "amount", "total_amount", "invoice_total",
        "gross_amount", "net_amount", "invoice_value", "amt",
        "invoice_amt", "value", "total",
    ],
    "tax_rate": [
        "tax_rate", "tax_ratio", "vat_rate", "tax_percent", "vat_percent",
        "tax_percentage",
    ],
    "vendor_age_days": [
        "vendor_age_days", "supplier_age_days", "vendor_tenure_days",
        "supplier_tenure_days", "days_since_vendor_created", "vendor_age",
    ],
    "vendor_invoice_count": [
        "vendor_invoice_count", "supplier_invoice_count", "invoice_count",
        "num_invoices", "total_invoices", "vendor_total_invoices",
    ],
    "invoices_last_30_days": [
        "invoices_last_30_days", "invoices_30_days", "invoices_last_month",
        "recent_invoice_count", "invoice_count_30d", "invoices_30d",
    ],
    "amount_deviation_ratio": [
        "amount_deviation_ratio", "amount_deviation", "deviation_ratio",
        "amount_ratio",
    ],
    "payment_terms_days": [
        "payment_terms_days", "payment_terms", "terms_days",
        "payment_term_days", "payment_terms_in_days",
    ],
    "days_until_due": [
        "days_until_due", "days_to_due", "days_until_payment",
        "days_to_payment",
    ],
    "is_weekend": [
        "is_weekend", "weekend", "is_weekend_invoice", "weekend_flag",
    ],
    TARGET: [
        "is_fraud", "fraud", "fraud_flag", "is_fraudulent", "fraudulent",
        "fraud_label", "label", "target", "class", "is_anomaly", "anomaly",
        "anomaly_flag", "risk_label",
    ],
}

# Columns we can derive features from when the feature itself is absent.
INVOICE_DATE_ALIASES = [
    "invoice_date", "document_date", "posting_date", "created_date",
    "invoice_created_at", "date", "timestamp",
]
DUE_DATE_ALIASES = [
    "due_date", "payment_due_date", "due_on", "due",
]
VENDOR_ALIASES = [
    "vendor_id", "supplier_id", "vendor", "supplier", "vendor_name",
    "supplier_name",
]
TAX_AMOUNT_ALIASES = [
    "tax_amount", "vat_amount", "tax", "vat",
]

MAX_ROWS_FOR_DERIVED_FREQUENCY = 500_000

POSITIVE_LABELS = {
    "1", "true", "yes", "y", "fraud", "fraudulent", "suspicious",
    "anomaly", "anomalous", "flag", "flagged",
}
NEGATIVE_LABELS = {
    "0", "false", "no", "n", "legit", "legitimate", "normal", "clean",
    "ok", "not_fraud", "non_fraud", "not fraudulent", "non-fraud",
}


class DatasetError(ValueError):
    """Raised when a dataset cannot be turned into a training frame."""


@dataclass
class MappingReport:
    resolved: dict[str, str | None] = field(default_factory=dict)
    derived: list[str] = field(default_factory=list)
    defaulted: list[str] = field(default_factory=list)
    source_file: str | None = None
    rows: int = 0
    fraud_rows: int = 0

    def as_dict(self) -> dict:
        return {
            "source_file": self.source_file,
            "rows": self.rows,
            "fraud_rows": self.fraud_rows,
            "resolved_columns": self.resolved,
            "derived_features": self.derived,
            "defaulted_features": self.defaulted,
        }


def _normalise_name(name: str) -> str:
    """Turn ``Invoice Amount`` / ``invoiceAmount`` into ``invoice_amount``."""

    name = str(name).strip()

    # Split camelCase and acronym runs before lowering so ``isFraud`` and
    # ``SupplierID`` become ``is_fraud`` and ``supplier_id``.
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name)
    name = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", "_", name)
    name = re.sub(r"[\s\-/]+", "_", name)

    return name.strip("_").lower()


def normalise_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Lower-case and snake_case the columns, without mutating the input."""

    frame = frame.copy()

    frame.columns = [
        _normalise_name(column) for column in frame.columns
    ]

    return frame


def _find_column(columns: Iterable[str], aliases: list[str]) -> str | None:
    columns = list(columns)

    # Exact match first so an explicit alias wins over a fuzzy one.
    for alias in aliases:
        if alias in columns:
            return alias

    # Then a containment match, but only for long, specific aliases. Short
    # aliases (``date``, ``total``, ``amount``) would otherwise match
    # unrelated columns such as ``updated_at`` or ``tax_amount``.
    for alias in sorted(aliases, key=len, reverse=True):
        if len(alias) < 10:
            continue

        for column in columns:
            if alias in column:
                return column

    return None


def _read_sample(path: Path, nrows: int = 200) -> pd.DataFrame:
    suffix = path.suffix.lower()

    if suffix == ".csv":
        return pd.read_csv(path, nrows=nrows, low_memory=False)

    if suffix == ".parquet":
        return pd.read_parquet(path).head(nrows)

    if suffix == ".jsonl":
        records = []
        with path.open("r", encoding="utf-8") as handle:
            for index, line in enumerate(handle):
                if index >= nrows:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    break
        return pd.DataFrame(records)

    if suffix == ".json":
        return pd.read_json(path).head(nrows)

    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path, nrows=nrows)

    raise DatasetError(f"Unsupported file type: {path}")


def _read_full(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()

    if suffix == ".csv":
        return pd.read_csv(path, low_memory=False)

    if suffix == ".parquet":
        return pd.read_parquet(path)

    if suffix == ".jsonl":
        return pd.read_json(path, lines=True)

    if suffix == ".json":
        return pd.read_json(path)

    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path)

    raise DatasetError(f"Unsupported file type: {path}")


def discover_tabular_files(root: Path) -> list[Path]:
    if root.is_file():
        return [root]

    if not root.exists():
        raise DatasetError(f"Dataset path does not exist: {root}")

    files = [
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in TABULAR_SUFFIXES
    ]

    return sorted(files)


def _score_candidate(path: Path, sample: pd.DataFrame) -> int:
    """Heuristic score for ``how invoice-and-labelled this file looks``."""

    columns = list(normalise_columns(sample).columns)
    score = 0

    name = path.stem.lower()

    if "invoice" in name:
        score += 4
    if "fraud" in name or "label" in name:
        score += 2
    if "supplier" in name or "vendor" in name:
        score += 1

    if _find_column(columns, COLUMN_ALIASES["invoice_amount"]):
        score += 4
    if _find_column(columns, COLUMN_ALIASES[TARGET]):
        score += 6
    if _find_column(columns, VENDOR_ALIASES):
        score += 2
    if _find_column(columns, INVOICE_DATE_ALIASES):
        score += 2

    # Empty or unreadable samples should never win.
    if sample.empty:
        score -= 10

    return score


def resolve_source_file(data_path: Path) -> Path:
    data_path = Path(data_path)

    if data_path.is_file():
        return data_path

    candidates = discover_tabular_files(data_path)

    if not candidates:
        raise DatasetError(
            f"No CSV/Parquet/JSONL files found under {data_path}. "
            f"Download the dataset first: "
            f"python -m app.scripts.download_dataset"
        )

    scored = []

    for candidate in candidates:
        try:
            sample = _read_sample(candidate)
        except Exception:
            continue

        scored.append((_score_candidate(candidate, sample), candidate))

    if not scored:
        raise DatasetError(
            f"None of the tabular files under {data_path} could be read."
        )

    scored.sort(key=lambda item: (item[0], str(item[1])), reverse=True)

    if scored[0][0] < 0:
        raise DatasetError(
            "Could not find a usable invoice table. "
            "Pass --data-path pointing directly at the invoices file."
        )

    return scored[0][1]


def _numeric(series: pd.Series) -> pd.Series:
    if series.dtype.kind in "ifb":
        return series.astype("float64")

    cleaned = (
        series.astype(str)
        .str.replace(r"[,\s$€£%]", "", regex=True)
        .replace({"": np.nan, "nan": np.nan, "none": np.nan, "-": np.nan})
    )

    return pd.to_numeric(cleaned, errors="coerce")


def _vendor_key(frame: pd.DataFrame, column: str) -> pd.Series:
    return (
        frame[column]
        .astype(str)
        .str.strip()
        .str.lower()
        .replace({"nan": np.nan, "none": np.nan, "": np.nan})
    )


def _to_binary(series: pd.Series) -> pd.Series:
    """Coerce a label column to 0/1, or raise if it is unparseable."""

    if series.dtype == bool:
        return series.astype(int)

    numeric = _numeric(series)

    if numeric.notna().mean() >= 0.95:
        values = numeric.dropna()

        if values.isin([0, 1]).all():
            return numeric.fillna(0).astype(int)

        # Continuous scores (e.g. a fraud probability) become binary at 0.5.
        if values.min() >= 0 and values.max() <= 1:
            return (numeric.fillna(0) >= 0.5).astype(int)

        return (numeric.fillna(0) > 0).astype(int)

    text = series.astype(str).str.strip().str.lower()

    mapped = text.map(
        lambda value: 1
        if value in POSITIVE_LABELS
        else (0 if value in NEGATIVE_LABELS else np.nan)
    )

    if mapped.notna().mean() < 0.95:
        raise DatasetError(
            "The fraud label column could not be interpreted as binary. "
            f"Unrecognised values: "
            f"{sorted(text[mapped.isna()].unique())[:10]}"
        )

    return mapped.fillna(0).astype(int)


def _derive_payment_terms(
    frame: pd.DataFrame,
    invoice_date_col: str | None,
    due_date_col: str | None,
) -> pd.Series | None:
    if not invoice_date_col or not due_date_col:
        return None

    invoice_dates = pd.to_datetime(frame[invoice_date_col], errors="coerce")
    due_dates = pd.to_datetime(frame[due_date_col], errors="coerce")

    terms = (due_dates - invoice_dates).dt.days

    return terms


def build_training_frame(
    frame: pd.DataFrame,
    mapping: dict[str, str] | None = None,
    label_column: str | None = None,
    source_file: Path | None = None,
) -> tuple[pd.DataFrame, MappingReport]:
    """Map an arbitrary invoice table onto ``FEATURES + [TARGET]``."""

    frame = normalise_columns(frame)
    mapping = {key: value for key, value in (mapping or {}).items() if value}
    report = MappingReport()
    report.source_file = str(source_file) if source_file else None

    def resolve(feature: str) -> str | None:
        explicit = mapping.get(feature)
        if explicit:
            if explicit not in frame.columns:
                raise DatasetError(
                    f"Mapped column '{explicit}' for '{feature}' does not "
                    f"exist in the dataset."
                )
            return explicit
        return _find_column(frame.columns, COLUMN_ALIASES[feature])

    for feature in COLUMN_ALIASES:
        report.resolved[feature] = resolve(feature)

    if label_column:
        label_column = normalise_columns(
            pd.DataFrame(columns=[label_column])
        ).columns[0]
        if label_column not in frame.columns:
            raise DatasetError(
                f"Label column '{label_column}' does not exist in the dataset."
            )
        report.resolved[TARGET] = label_column

    if not report.resolved[TARGET]:
        raise DatasetError(
            "No fraud label column found. The training data must be labelled. "
            f"Looked for: {', '.join(COLUMN_ALIASES[TARGET])}. "
            "Use --label-column to name it explicitly."
        )

    if not report.resolved["invoice_amount"]:
        raise DatasetError(
            "No invoice amount column found. "
            f"Looked for: {', '.join(COLUMN_ALIASES['invoice_amount'])}. "
            "Use --data-path to point at the invoices table."
        )

    # Unlabelled rows carry no training signal; drop them before deriving
    # features so the index stays aligned.
    label_series = frame[report.resolved[TARGET]]

    if label_series.isna().any():
        frame = frame[label_series.notna()].copy()

        if frame.empty:
            raise DatasetError("Every row is missing a fraud label.")

    invoice_date_col = _find_column(frame.columns, INVOICE_DATE_ALIASES)
    due_date_col = _find_column(frame.columns, DUE_DATE_ALIASES)
    vendor_col = _find_column(frame.columns, VENDOR_ALIASES)
    tax_amount_col = _find_column(frame.columns, TAX_AMOUNT_ALIASES)

    out = pd.DataFrame(index=frame.index)

    amount = _numeric(frame[report.resolved["invoice_amount"]])
    out["invoice_amount"] = amount

    def take_feature(name: str) -> pd.Series:
        column = report.resolved.get(name)

        if column:
            values = _numeric(frame[column])
            if values.notna().any():
                return values

        return pd.Series(np.nan, index=frame.index, dtype="float64")

    # Start from whatever the dataset provides, then derive or default.
    for name in RAW_FEATURES:
        if name == "invoice_amount":
            continue
        out[name] = take_feature(name)

    derived: set[str] = set()

    # tax_rate: prefer a real rate column, else tax amount / amount.
    if out["tax_rate"].isna().all() and tax_amount_col:
        tax_amount = _numeric(frame[tax_amount_col])
        out["tax_rate"] = (tax_amount / amount).where(amount > 0)
        derived.add("tax_rate")

    if isinstance(out["tax_rate"], pd.Series):
        # Percent-style columns (e.g. 19 for 19%) map to a 0-1 rate.
        out.loc[out["tax_rate"] > 1, "tax_rate"] = (
            out.loc[out["tax_rate"] > 1, "tax_rate"] / 100
        )
        out["tax_rate"] = out["tax_rate"].clip(lower=0, upper=1)

    vendor = (
        _vendor_key(frame, vendor_col)
        if vendor_col
        else pd.Series(np.nan, index=frame.index)
    )

    if out["vendor_invoice_count"].isna().all() and vendor_col:
        out["vendor_invoice_count"] = vendor.map(vendor.value_counts())
        derived.add("vendor_invoice_count")

    if out["amount_deviation_ratio"].isna().all() and vendor_col:
        average = amount.groupby(vendor).transform("mean")
        out["amount_deviation_ratio"] = (amount / average).where(average > 0)
        derived.add("amount_deviation_ratio")

    if (
        out["invoices_last_30_days"].isna().all()
        and vendor_col
        and invoice_date_col
        and len(frame) <= MAX_ROWS_FOR_DERIVED_FREQUENCY
    ):
        out["invoices_last_30_days"] = _derive_recent_count(
            vendor, pd.to_datetime(frame[invoice_date_col], errors="coerce")
        )
        derived.add("invoices_last_30_days")

    payment_terms = _derive_payment_terms(
        frame, invoice_date_col, due_date_col
    )

    if out["payment_terms_days"].isna().all() and payment_terms is not None:
        out["payment_terms_days"] = payment_terms
        derived.add("payment_terms_days")

    if out["days_until_due"].isna().all() and payment_terms is not None:
        out["days_until_due"] = payment_terms
        derived.add("days_until_due")

    if out["days_until_due"].isna().all() and "payment_terms_days" in derived:
        out["days_until_due"] = out["payment_terms_days"]
        derived.add("days_until_due")

    if out["is_weekend"].isna().all() and invoice_date_col:
        weekdays = pd.to_datetime(
            frame[invoice_date_col], errors="coerce"
        ).dt.weekday
        out["is_weekend"] = (weekdays >= 5).astype(float)
        derived.add("is_weekend")

    # Fill anything still missing with the documented neutral default.
    defaulted: list[str] = []

    for name in RAW_FEATURES:
        default = FEATURE_DEFAULTS[name]

        if out[name].isna().all():
            out[name] = default
            if name not in derived:
                defaulted.append(name)
        else:
            out[name] = out[name].fillna(default)

    # payment terms must be positive for the model and the API schema.
    out["payment_terms_days"] = out["payment_terms_days"].clip(lower=1)
    out["days_until_due"] = out["days_until_due"].clip(lower=0)

    out["vendor_invoice_count"] = out["vendor_invoice_count"].round()
    out["invoices_last_30_days"] = out["invoices_last_30_days"].round()

    out[TARGET] = _to_binary(frame[report.resolved[TARGET]])

    # Rows without a usable amount cannot be scored.
    valid = out["invoice_amount"].notna() & (out["invoice_amount"] > 0)
    out = out[valid].copy()

    if out.empty:
        raise DatasetError(
            "After cleaning, no rows with a positive invoice amount remain."
        )

    out = out.replace([np.inf, -np.inf], np.nan)

    for name in RAW_FEATURES:
        out[name] = out[name].fillna(FEATURE_DEFAULTS[name])

    out = engineer_features(out)

    report.rows = len(out)
    report.fraud_rows = int(out[TARGET].sum())
    report.derived = sorted(derived)
    report.defaulted = sorted(set(defaulted))

    return out[FEATURES + [TARGET]], report


def _derive_recent_count(vendor: pd.Series, dates: pd.Series) -> pd.Series:
    """Count same-vendor invoices in the 30 days before each invoice."""

    working = pd.DataFrame(
        {
            "vendor": vendor,
            "date": dates,
            "one": 1,
        }
    )

    working = working.dropna(subset=["date"]).sort_values(
        ["vendor", "date"]
    )

    if working.empty:
        return pd.Series(0.0, index=dates.index)

    counts = (
        working.groupby("vendor")
        .rolling("30D", on="date")["one"]
        .sum()
        .reset_index(level=0, drop=True)
    )

    # The rolling window includes the row itself; subtract it.
    counts = counts - 1

    result = counts.reindex(dates.index).fillna(0).clip(lower=0)

    return result


def load_training_frame(
    data_path: Path,
    mapping: dict[str, str] | None = None,
    label_column: str | None = None,
) -> tuple[pd.DataFrame, MappingReport]:
    """Load a file or directory and return ``(frame, report)``."""

    source_file = resolve_source_file(Path(data_path))
    frame = _read_full(source_file)

    if frame.empty:
        raise DatasetError(f"Dataset file is empty: {source_file}")

    return build_training_frame(
        frame,
        mapping=mapping,
        label_column=label_column,
        source_file=source_file,
    )


def load_mapping_file(path: Path) -> dict[str, str]:
    with Path(path).open("r", encoding="utf-8") as handle:
        mapping = json.load(handle)

    if not isinstance(mapping, dict):
        raise DatasetError("Mapping file must contain a JSON object.")

    return {str(key): str(value) for key, value in mapping.items()}


def inspect_dataset(data_path: Path) -> list[dict]:
    """Describe every tabular file so a human can choose the right table."""

    report = []

    for path in discover_tabular_files(Path(data_path)):
        try:
            sample = normalise_columns(_read_sample(path, nrows=20))
            report.append(
                {
                    "file": str(path),
                    "rows_sampled": len(sample),
                    "columns": list(sample.columns),
                }
            )
        except Exception as error:
            report.append({"file": str(path), "error": str(error)})

    return report
