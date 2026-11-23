"""Download the training dataset from Kaggle.

The default dataset is:

    https://www.kaggle.com/datasets/tokelomashile2/procurement-invoice-fraud-dataset

It is Apache-2.0 licensed, but it is large (~2.8 GB) because it also ships
rendered invoice images. Data is never committed to this repository: the
download lands in Kaggle's local cache (or ``--output-dir``) and is git-ignored.

Authentication
--------------
``kagglehub`` reads Kaggle credentials from ``~/.kaggle/kaggle.json`` or the
``KAGGLE_USERNAME`` / ``KAGGLE_KEY`` environment variables. Anonymous access
works for some public files, but large datasets generally require credentials.
Never commit credentials.

Usage
-----
    python -m app.scripts.download_dataset
    python -m app.scripts.download_dataset --file-path invoices.csv
    python -m app.scripts.download_dataset --output-dir app/ml/data/kaggle
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from app.ml.dataset_adapter import (
    DATASET_HANDLE,
    DatasetError,
    discover_tabular_files,
)

DEFAULT_OUTPUT_DIR = (
    Path(__file__).resolve().parents[1] / "ml" / "data" / "kaggle"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--handle",
        default=DATASET_HANDLE,
        help=f"Kaggle dataset handle (default: {DATASET_HANDLE}).",
    )
    parser.add_argument(
        "--file-path",
        default=None,
        help=(
            "Download only a single file from the dataset, e.g. "
            "'invoices.csv'. Leave empty to download every file."
        ),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=(
            "Copy the tabular files here. Defaults to app/ml/data/kaggle. "
            "Use --no-copy to leave the download in the Kaggle cache."
        ),
    )
    parser.add_argument(
        "--no-copy",
        action="store_true",
        help="Do not copy files out of the Kaggle cache.",
    )

    return parser.parse_args()


def main() -> int:
    args = parse_args()

    try:
        import kagglehub
    except ImportError:
        print(
            "kagglehub is not installed. Install the requirements first:\n"
            "    pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 1

    print(f"Downloading {args.handle} from Kaggle ...")

    try:
        if args.file_path:
            downloaded = kagglehub.dataset_download(
                args.handle, path=args.file_path
            )
        else:
            downloaded = kagglehub.dataset_download(args.handle)
    except Exception as error:  # kagglehub raises its own error types.
        print(f"Download failed: {error}", file=sys.stderr)
        print(
            "\nKaggle credentials are usually required for large datasets. "
            "Create ~/.kaggle/kaggle.json or set KAGGLE_USERNAME and "
            "KAGGLE_KEY.",
            file=sys.stderr,
        )
        return 1

    downloaded = Path(downloaded)
    print(f"Downloaded to: {downloaded}")

    if args.no_copy:
        print("\nUse it with:")
        print(f"    python -m app.scripts.train_model --data-path {downloaded}")
        return 0

    args.output_dir.mkdir(parents=True, exist_ok=True)

    try:
        if downloaded.is_file():
            tabular_files = [downloaded]
            copy_root = downloaded.parent
        else:
            tabular_files = discover_tabular_files(downloaded)
            copy_root = downloaded
    except DatasetError as error:
        print(f"Could not inspect download: {error}", file=sys.stderr)
        return 1

    if not tabular_files:
        print(
            "No CSV/Parquet/JSONL files were found in the download. "
            "Pass --file-path to fetch a specific table.",
            file=sys.stderr,
        )
        return 1

    copied = []

    for source in tabular_files:
        # Keep the path relative to the download root to avoid collisions
        # between tables that share a filename in different folders.
        try:
            relative = source.relative_to(copy_root)
        except ValueError:
            relative = Path(source.name)

        destination = args.output_dir / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        copied.append(destination)
        print(f"Copied: {destination}")

    print("\nTrain the model with:")
    print(
        "    python -m app.scripts.train_model "
        f"--data-path {args.output_dir}"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
