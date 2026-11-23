# invoice_intelligence

Monorepo layout:

- `frontend/` — Vue 3 + Vite + TypeScript app
- `backend/` — Python service

## Frontend

Dependencies are managed at the repo root via npm workspaces, so run npm commands from this directory:

```sh
npm install        # installs frontend dependencies
npm run dev        # start the Vite dev server
npm run build      # type-check and build
npm run preview    # preview the production build
```

You can also work inside `frontend/` directly with the same npm commands.

## Backend

```sh
cd backend
pip install -r requirements.txt
```
