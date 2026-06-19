# Procure Africa Risk Check

Standalone API-first proof-of-concept for an AI-assisted supplier due diligence workflow.

The demo lets a buyer select a supplier, run a deterministic risk check, and receive an explainable supplier risk assessment based on supplier documents, profile data, platform activity, and public information. It uses fake demo data only.

## Project Structure

```text
apps/api        FastAPI backend, SQLite persistence, scoring engine, tests
apps/web        React/Vite buyer dashboard
docs            Methodology, demo script, roadmap, integration plan
sample_data     Local fake supplier/document examples
```

## Quick Demo Setup

In this workspace, the backend virtual environment has already been created at `apps/api/.venv`.

```bash
cd apps/api
.venv\Scripts\activate
uvicorn app.main:app --reload --port 8001
```

API runs at `http://127.0.0.1:8001`.

In a second terminal:

```bash
cd apps/web
npm install
npm run dev:demo
```

Dashboard runs at `http://127.0.0.1:5175`.

If you are setting this up on a fresh machine and `.venv` does not exist, create it first with Python 3.11+:

```bash
cd apps/api
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

Useful endpoints:

- `GET /suppliers`
- `GET /suppliers/{supplier_id}`
- `POST /suppliers/{supplier_id}/risk-check`
- `GET /suppliers/{supplier_id}/risk-report/latest`

## Optional Default Ports

If port `8000` is available and you want the conventional FastAPI port:

```bash
cd apps/api
.venv\Scripts\activate
uvicorn app.main:app --reload
```

Then point the frontend at that backend:

```bash
cd apps/web
set VITE_API_BASE_URL=http://127.0.0.1:8000&& npm run dev
```

## Tests

```bash
cd apps/api
python -m pytest
```

## Demo Notes

- SQLite is used locally via `DATABASE_URL=sqlite:///./risk_check.db`.
- The model layer uses SQLAlchemy and can be pointed at Postgres later with a Postgres `DATABASE_URL`.
- Document storage is represented with `storage_uri` values shaped like future S3/object-storage paths.
- The AI summary provider is interface-based. If no API key is present, deterministic fallback text is used so the demo always works.
- The AI summary must only summarize structured findings already produced by the scoring engine.

## What This Is Not

This prototype does not use real Procure Africa data, sanctions databases, real-time monitoring, automated approvals, or complex ML.
