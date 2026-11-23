# ML data

This directory is for **local, downloaded training data only**. Datasets are
large and licensed separately, so nothing here is committed to git.

## Canonical dataset

- **Procurement Invoice Fraud Dataset**
  `tokelomashile2/procurement-invoice-fraud-dataset`
  License: Apache-2.0
  <https://www.kaggle.com/datasets/tokelomashile2/procurement-invoice-fraud-dataset>

## Getting the data

```bash
# from backend/, with Kaggle credentials configured
python -m app.scripts.download_dataset

# then train
python -m app.scripts.train_model --data-path app/ml/data/kaggle
```

`download_dataset` writes tabular files into `app/ml/data/kaggle/` (git-ignored)
and `train_model` discovers the most invoice-like table automatically.

`test_upload.csv` is a tiny upload fixture used for manual checks and is safe
to keep.

## Previous synthetic dataset

`generate_dataset.py` and `synthetic_invoices.csv` were removed. Training no
longer generates or falls back to synthetic rows.
