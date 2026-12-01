# Invoice Intelligence — Backend

FastAPI backend for invoice ingestion, ML fraud-risk prediction and audit
review.

## Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file (copy `.env.example`) with at least:

```env
DATABASE_URL=mysql+pymysql://user:password@localhost/invoice_intelligence
SECRET_KEY=replace-with-a-long-random-string
# Optional overrides:
# FRONTEND_URL=http://localhost:5173
# ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

Generate a secret key with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Tables are created automatically on startup. Run the tests with:

```bash
pytest
```

Run the API:

```bash
uvicorn app.main:app --reload
```

## Machine-learning model

The models are trained on a real, labelled Kaggle dataset:

> **Procurement Invoice Fraud Dataset** — `tokelomashile2/procurement-invoice-fraud-dataset`
> License: Apache-2.0 — <https://www.kaggle.com/datasets/tokelomashile2/procurement-invoice-fraud-dataset>

There is **no synthetic seeder**. The previous `generate_dataset.py` script
and its `synthetic_invoices.csv` have been removed; training always reads an
external, labelled dataset and fails with a clear error if one is missing.

### 1. Download the data

```bash
python -m app.scripts.download_dataset
```

`kagglehub` reads credentials from `~/.kaggle/kaggle.json` or the
`KAGGLE_USERNAME` / `KAGGLE_KEY` environment variables. The dataset is large
(~2.8 GB, it also ships invoice images), so credentials are usually required.
Tabular files are copied to `app/ml/data/kaggle/`, which is git-ignored. Data
is never committed.

### 2. Build the training table

The dataset ships related tables (`invoices`, `labels`, `suppliers` and
`behavioural_features`) rather than one flat file, so merge them first:

```bash
python -m app.scripts.prepare_training_data
```

This writes `app/ml/data/kaggle/training_data.csv` and reports the fraud rate.

### 3. Train

```bash
python -m app.scripts.train_model --data-path app/ml/data/kaggle/training_data.csv
```

`--data-path` accepts a directory (the most invoice-like table is discovered
automatically) or a single CSV/Parquet/JSONL file. The adapter maps the source
columns onto the project feature schema, derives behavioural features from
dates/vendor ids where possible, and prints which columns were resolved,
derived or defaulted.

Options:

```bash
python -m app.scripts.train_model \
  --data-path /path/to/invoices.csv \
  --label-column is_fraud \
  --mapping column_mapping.json
```

`column_mapping.json` maps canonical feature names to source columns, e.g.:

```json
{ "invoice_amount": "Amount", "vendor_age_days": "SupplierTenureDays" }
```

A starting point is `app/ml/column_mapping.example.json`.

Because the download is a folder of tables, inspect it first if column names
are unclear:

```bash
python -m app.scripts.train_model --inspect --data-path app/ml/data/kaggle
```

This prints every tabular file and its columns without training.

Training fits `LogisticRegression` and `GaussianNB` pipelines, prints
accuracy/precision/recall/F1/ROC-AUC/PR-AUC and saves
`app/ml/saved_models/*.joblib`. The evaluation scores, confusion matrix and
test-split size are stored inside each artifact, so the API can report real
measured accuracy instead of a hard-coded number.

### Feature schema

The single source of truth is `app/ml/features.py`; both training and
inference import it, so they cannot drift apart.

| Raw feature              | Notes                                              |
| ------------------------ | -------------------------------------------------- |
| `invoice_amount`         | required from the dataset                          |
| `tax_rate`               | 0–1; derived from tax amount when absent           |
| `vendor_age_days`        | derived from the vendor's first invoice            |
| `vendor_invoice_count`   | derived by grouping on the vendor                  |
| `invoices_last_30_days`  | derived from invoice dates                         |
| `amount_deviation_ratio` | amount / vendor mean amount                        |
| `payment_terms_days`     | due date − invoice date (default 30)               |
| `days_until_due`         | defaults to the payment terms                      |
| `is_weekend`             | derived from the invoice date                      |

Engineered features (`is_new_vendor`, `unusual_amount_score`,
`rapid_invoicing_score`) are computed from the raw features.

## Database schema

The platform is offered to companies, so **`Company` is the account and the
tenant boundary**. It holds the onboarding profile and the sign-in credentials
(email + password hash):

- company profile (`company_name`, `slug`, `industry`, `website`,
  `registration_number`, `tax_number`, `country`, `address`,
  `monthly_invoice_volume`),
- account owner (`contact_name`, `phone`, `email`, `password_hash`),
- lifecycle (`status`, `onboarded_at`, `created_at`, `updated_at`).

Every tenant-owned table carries a `company_id` foreign key to `companies.id`:

- `invoices` — the single denormalised invoice entity that holds vendor
  identity, invoice core, model output, engineered features and an optional
  ground-truth `is_fraud` label.
- `vendors` — the vendor registry used for invoice verification.
- `audit_reviews` — a company's decision on one of its invoices. The company is
  the reviewer, so `company_id` replaces the old `reviewer_id`.

Tenant isolation is enforced in three layers:

- `company_id` is `NOT NULL` on invoices, vendors and audit reviews.
- Aggregation, listing, verification and duplicate detection always filter by
  the authenticated company.
- Uniqueness is tenant-scoped. Invoice duplicates are constrained on
  `(company_id, vendor_key, invoice_number_key)` and vendor names on
  `(company_id, vendor_key)`, so two companies may legitimately hold the same
  vendor name or invoice number.

Scalability:

- `vendor_key` / `invoice_number_key` are normalised lookup columns.
- Composite indexes cover the hot paths: vendor history
  (`company_id`, `vendor_key`, `invoice_date`), the dashboard
  (`company_id`, `status`, `invoice_date`) and risk filtering
  (`company_id`, `risk_level`, `invoice_date`).
- `GET /api/invoices` is paginated so responses stay bounded as the table grows.

### Upgrading an existing database

This release replaces individual users with company accounts. The migration
creates one company per legacy user (reusing the same email and password hash),
then assigns legacy invoices, vendors and reviews to it:

```bash
python -m app.scripts.migrate_company_accounts
```

If the legacy database has no users yet, onboard a company through the form
first, then rerun the script to assign the existing rows. The old tables are
kept as `*_legacy` until the copy succeeds.

For a throwaway development database you can still reset it:

```bash
python -m app.scripts.reset_db --yes
```

For production use, add Alembic migrations rather than dropping tables.

## Authentication

Passwords are stored as salted PBKDF2-SHA256 hashes, and sessions use JWT
bearer tokens. The JWT subject is the **company id**. Send the token from
login/onboarding as:

```
Authorization: Bearer <access_token>
```

| Method | Endpoint                  | Auth | Description                                  |
| ------ | ------------------------- | ---- | -------------------------------------------- |
| POST   | `/api/auth/onboard`       | No   | Create a company account, returns token + company |
| POST   | `/api/auth/login`         | No   | Log in, returns token + company              |
| GET    | `/api/auth/me`            | Yes  | Profile of the authenticated company         |
| GET    | `/api/dashboard/overview` | Yes  | Dashboard stats for the company              |

There is no individual user sign-up: the platform is for companies only.
`POST /api/auth/onboard` body (only `company_name`, `contact_name`, `email` and
`password` are required; the rest are optional profile fields):

```json
{
  "company_name": "Acme Finance Ltd",
  "contact_name": "Alex Auditor",
  "email": "finance@acme.example",
  "password": "Password123",
  "industry": "Manufacturing",
  "country": "Kenya",
  "website": "https://acme.example",
  "registration_number": "CPR/2024/123456",
  "tax_number": "P051234567X",
  "address": "123 Market Street, Nairobi",
  "monthly_invoice_volume": "101-500"
}
```

Passwords must be 8–128 characters and contain at least one letter and one
number. Company emails are unique and case-insensitive.

## Invoices and predictions

| Method | Endpoint               | Auth | Description                              |
| ------ | ---------------------- | ---- | ---------------------------------------- |
| POST   | `/api/invoices/upload` | Yes  | Upload a CSV/XLSX/PDF invoice and score |
| GET    | `/api/invoices`        | Yes  | Paginated list, filterable               |
| POST   | `/api/predictions/predict` | Yes | Score a single invoice from raw features |

`GET /api/invoices` query parameters: `limit` (1–500, default 50), `offset`,
`status`, `risk_level`, `vendor` (exact normalised vendor name) and `search`
(case-insensitive vendor name or invoice number match).

Uploaded CSV/XLSX files need at least `vendor_name`, `invoice_number`,
`invoice_date` and `amount` (see `sample_invoices.csv`).

PDF uploads contain one invoice per file. The backend extracts the same
fields from the PDF text layer using common invoice labels (for example
`Invoice Number`, `Invoice Date`, `Due Date`, `Amount Due`/`Grand Total` and
`VAT`/`Tax`), then scores the extracted record with the normal validation and
risk pipeline. Uploads are text-based PDFs; scanned image-only PDFs have no
text layer and must be OCR'd first. A clear `400` response lists any fields
that could not be found.

The upload response returns a `data` block with import, duplicate, invalid and
risk counts plus a `predictions` array. Each prediction carries the invoice
identity, dates, amount, risk score/level, indicators and `model_used`, so the
upload view can render and download the generated report as CSV or JSON.

Every row is also checked against the vendor registry. Predictions include
`vendor_registered`, `vendor_status` and `vendor_matched_on`, and the response adds
`registered_vendor_count` / `unregistered_vendor_count`. Unknown, inactive or
blocked vendors add an indicator to `risk_indicators`; the model's probability is
left unchanged.

## Vendor registry

Vendors are registered once per company, then used for invoice verification.
The registry is managed through the authenticated endpoints below (the
dashboard's **Vendors** view is the UI). Each company has its own isolated
registry; vendor names and tax numbers are unique within a company, not across
the whole platform.

| Method | Endpoint                   | Auth | Description                              |
| ------ | -------------------------- | ---- | ---------------------------------------- |
| GET    | `/api/vendors`             | Yes  | Paginated list; `search`, `status`, `limit`, `offset` |
| POST   | `/api/vendors`             | Yes  | Register a vendor                        |
| GET    | `/api/vendors/{id}`        | Yes  | Single vendor                            |
| PATCH  | `/api/vendors/{id}`        | Yes  | Update name, contact, status or notes    |
| DELETE | `/api/vendors/{id}`        | Yes  | Remove a vendor from the registry        |
| GET    | `/api/vendors/verify`      | Yes  | Verify a vendor by name, tax number or email |

`POST /api/vendors` body:

```json
{
  "vendor_name": "Acme Supplies Ltd",
  "email": "accounts@acme.example",
  "tax_number": "TAX-ACME-1",
  "status": "active",
  "notes": "Approved supplier"
}
```

`status` is one of `active`, `inactive` or `blocked`. Vendor names are normalised
(trimmed and case-folded), so `ACME Supplies Ltd` and `acme supplies ltd` are the
same vendor. Duplicate names and duplicate tax numbers return `409`.

Verification matches in this order: normalised name, tax number, email. The
response reports `registered`, `is_trusted` (registered and active), `matched_on`,
the matched vendor and the indicators that invoice scoring would add:

```json
{
  "registered": true,
  "is_trusted": false,
  "matched_on": "name",
  "status": "blocked",
  "vendor_id": 4,
  "vendor": { "vendor_name": "Acme Supplies Ltd", "...": "..." },
  "indicators": ["Vendor is blocked"]
}
```

`POST /api/predictions/predict` also accepts optional `vendor_name`, `tax_number`
and `email` fields. When any are supplied, the response's `data` includes a
`vendor_verification` block and the same indicators are appended to
`risk_indicators`.

`GET /api/invoices` annotates each invoice with `vendor_registered`, computed from
the current registry at request time. Removing a vendor therefore makes its
historical invoices show as unregistered.

## Dashboard

`GET /api/dashboard/overview` returns data computed from the database — the
`company` block always reflects the token's owner, and every stat is aggregated
from that company's invoices and audit reviews:

```json
{
  "company": {
    "id": 1,
    "company_name": "Acme Finance Ltd",
    "contact_name": "Alex Auditor",
    "email": "finance@acme.example",
    "industry": "Manufacturing",
    "status": "active"
  },
  "total_invoices": 0,
  "total_amount": 0,
  "average_risk_score": 0,
  "pending_invoices": 0,
  "overdue_invoices": 0,
  "risk_distribution": [
    { "level": "Low", "count": 0 },
    { "level": "Medium", "count": 0 },
    { "level": "High", "count": 0 }
  ],
  "company_review_count": 0,
  "last_review_at": null
}
```

Risk levels are derived from each invoice's stored `risk_score`:
Low (< 0.3), Medium (0.3–0.6), High (≥ 0.6).

## Risk analysis, model performance and notifications

These read-only endpoints power the remaining dashboard views. They require the
same bearer token as the rest of the API and are scoped to the company.

| Method | Endpoint                   | Auth | Description |
| ------ | -------------------------- | ---- | ----------- |
| GET    | `/api/risk/analysis`       | Yes  | Risk distribution, indicator frequencies, vendor concentration and a six-month trend |
| GET    | `/api/models/performance`  | Yes  | Held-out accuracy/precision/recall/F1/ROC-AUC from each artifact, plus live usage and audit-based accuracy |
| GET    | `/api/notifications`       | Yes  | Live alerts derived from risk, overdue invoices, unregistered vendors, audit activity and model health |

`/api/models/performance` returns `metrics: null` only when an artifact was
trained by an older release that did not record scores; retraining fixes it.
The `live` block separately reports accuracy on labelled dataset rows and on
human audit decisions for this company.

## Audit reviews

Audit reviews are the company's decisions on risky invoices. A review is
created or updated per invoice, and the invoice status follows the verdict.
The queue contains invoices whose model risk level is High or Medium, invoices
already marked `flagged`, and invoices carrying a vendor-verification risk
indicator (unregistered, blocked, inactive or name-mismatched vendor) even when
their model risk level is Low. Queue items include `vendor_registered`, computed
from the current registry at request time.

| Method | Endpoint                        | Auth | Description |
| ------ | ------------------------------- | ---- | ----------- |
| GET    | `/api/audit-reviews`            | Yes  | Queue of High/Medium-risk invoices; `status` = `needs_review` (default), `reviewed` or `all`; also `risk_level`, `search`, `limit`, `offset` |
| GET    | `/api/audit-reviews/history`    | Yes  | All recorded decisions, newest first |
| POST   | `/api/audit-reviews`            | Yes  | Create or update a decision: `approved`, `rejected` or `flagged` |

```json
{
  "invoice_id": 42,
  "decision": "rejected",
  "comments": "Duplicate payment confirmed with the vendor."
}
```

`approved` and `rejected` are treated as ground truth for live model accuracy;
`flagged` means more information is needed and is excluded.
