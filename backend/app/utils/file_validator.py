
from io import BytesIO

import pandas as pd


REQUIRED_COLUMNS = [
    "vendor_name",
    "invoice_number",
    "invoice_date",
    "amount"
]


def read_invoice_file(filename: str, content: bytes) -> pd.DataFrame:
    extension = filename.rsplit(".", 1)[-1].lower()

    if extension == "csv":
        dataframe = pd.read_csv(BytesIO(content))

    elif extension == "xlsx":
        dataframe = pd.read_excel(BytesIO(content), engine="openpyxl")

    else:
        raise ValueError("Only CSV and XLSX files are supported.")

    # Normalize column names
    dataframe.columns = (
        dataframe.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    # Check required columns
    missing_columns = [
        column
        for column in REQUIRED_COLUMNS
        if column not in dataframe.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {', '.join(missing_columns)}"
        )

    if dataframe.empty:
        raise ValueError("The uploaded file contains no invoice records.")

    return dataframe
