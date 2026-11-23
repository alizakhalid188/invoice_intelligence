# Invoice Intelligence — Frontend

Vue 3 + TypeScript + Vite dashboard for invoice upload, ML risk scoring and
audit review. The upload view accepts CSV, XLSX and text-based PDF invoices.

## Setup

```bash
cd frontend
npm install
npm run dev
```

The dev server proxies `/api` to the FastAPI backend at
`http://127.0.0.1:8000` (see `vite.config.ts`), so start the backend first:

```bash
cd ../backend
uvicorn app.main:app --reload
```

Production builds can point at a different API origin:

```bash
VITE_API_BASE_URL=https://api.example.com/api npm run build
```

When the frontend and backend are served from the same origin, the default
`/api` base URL is used and no configuration is needed.

## Authentication

The platform is for companies, not individual users. `/onboarding` is the
self-service company onboarding form (company profile → contact and security),
and `/dashboard/*` shows a company sign-in screen until a session exists.
Tokens and the current company are persisted in `localStorage` and attached to
requests by the axios interceptor in `src/services/api.ts`.

| Endpoint                  | Used for                         |
| ------------------------- | -------------------------------- |
| `POST /api/auth/onboard`  | Onboard a company account        |
| `POST /api/auth/login`    | Sign in as a company             |
| `GET /api/auth/me`        | Validate a cached company session |

## Live data

`OverviewView` now loads real data instead of sample figures:

- `GET /api/dashboard/overview` — totals, pending/overdue counts, risk
  distribution, average risk.
- `GET /api/invoices?limit=500` — recent invoices and weekday activity.

Loading, error (with retry) and empty states are handled. The sidebar and
header show the signed-in company and a sign-out action.

## Vendor registry

`VendorsView` manages the vendors used for invoice verification:

- add, edit, activate/deactivate and remove vendors;
- filter by name/email/tax number and status;
- verify a vendor by name, tax number or email with
  `GET /api/vendors/verify`, showing the same indicators the scoring pipeline
  adds;
- see registry totals for active, inactive and blocked vendors.

The upload report also shows a **Vendor check** badge per prediction and counts
unregistered vendors, using the extra fields in the upload response.

## Project layout

- `src/services/` — axios client, typed API calls, shared response types.
- `src/stores/auth.ts` — Pinia auth store (company login, onboarding, session,
  logout).
- `src/views/OnboardingView.vue` — two-step company onboarding form.
- `src/components/auth/AuthScreen.vue` — company sign-in form.
- `src/components/layout/` — sidebar, header, dashboard shell.
- `src/views/` — dashboard pages.
