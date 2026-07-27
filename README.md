# Procure Africa Risk Check

Procure Africa is a locally demoable, synthetic-data supplier-risk system. The original internship proof of concept remains available at the `v1-poc` tag. The current Phase 1 branch adds the governed data foundation for Procure Africa 2.0 without changing the v1 scoring method, API contract, or React dashboard.

## Current capabilities

- FastAPI and SQLAlchemy backend with SQLite as the default database.
- React/Vite buyer dashboard.
- Explainable deterministic supplier-risk scoring across documents, supplier profile, platform activity, and public information.
- Grounded deterministic summaries that only use structured scoring findings.
- Three synthetic suppliers demonstrating low, medium, and high risk.
- Alembic migrations that support fresh databases and exact unversioned v1 databases.
- Postgres-compatible evidence, event, assessment, recommendation, approval, audit, outcome, and memory models.

Phase 1 does not expose 2.0 workflow endpoints. Authentication, ingestion, exception detection, agent investigation, and approval UI remain later phases.

## Repository structure

```text
apps/api        FastAPI backend, SQLAlchemy models, Alembic migrations, tests
apps/web        React/Vite buyer dashboard
docs            Methodology, demo script, roadmap, integration plan
sample_data     Synthetic supplier examples
```

See [ARCHITECTURE.md](ARCHITECTURE.md) and [DATA_MODEL.md](DATA_MODEL.md) for the Phase 1 design.

## Quick local demo

Python 3.11 or newer and Node.js are required.

```powershell
cd apps/api
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

SQLite is the default. On startup, the application safely migrates an empty database or an exact v1 schema and inserts any missing demo suppliers. It does not delete existing suppliers or risk reports.

In another terminal:

```powershell
cd apps/web
npm install
npm run dev:demo
```

Open `http://127.0.0.1:5175`. The API runs at `http://127.0.0.1:8001`.

## Existing v1 API contract

- `GET /health`
- `GET /suppliers`
- `GET /suppliers/{supplier_id}`
- `POST /suppliers/{supplier_id}/risk-check`
- `GET /suppliers/{supplier_id}/risk-report/latest`

Legacy response names such as `company_name`, `industry_category`, `file_name`, `storage_uri`, `expiry_date`, and `text_content` are preserved by compatibility schemas.

## Database configuration

| Variable | Local default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./risk_check.db` | Application database |
| `AUTO_MIGRATE` | `true` for SQLite | Safely upgrade on application startup |
| `DEMO_SEED_ENABLED` | `true` for SQLite | Insert missing synthetic suppliers |
| `TEST_DATABASE_URL` | unset | Empty disposable Postgres database used by migration tests |

For an explicit migration or revision check:

```powershell
cd apps/api
.venv\Scripts\python.exe -m app.db_migrate upgrade
.venv\Scripts\python.exe -m app.db_migrate current
```

An unversioned database is adopted only when its tables and columns exactly match the verified v1 baseline. Any other unknown schema fails closed and requires review.

## Optional Postgres verification

Copy `.env.example` to a local `.env`, change the local-only password, and start the optional service:

```powershell
docker compose --profile postgres up -d
$env:TEST_DATABASE_URL="postgresql+psycopg://procure_africa:<local-password>@127.0.0.1:5433/procure_africa_test"
cd apps/api
.venv\Scripts\python.exe -m pytest
```

`TEST_DATABASE_URL` must identify an empty disposable database. The Postgres migration test refuses to touch a database containing tables and downgrades it to an empty schema after the test.

## Verification

```powershell
cd apps/api
.venv\Scripts\python.exe -m pytest

cd ../web
npm run build
```

The scoring methodology remains documented in [docs/methodology.md](docs/methodology.md). Phase 1 intentionally does not change any scoring weights or bands.

## Migration and rollback safety

- Back up any database containing retained data before upgrading.
- The v1 schema is represented by Alembic revision `0001_v1_baseline`.
- The Phase 1 schema is revision `0002_procure_africa_2_schema`.
- Downgrade is tested only for disposable development databases because it drops all 2.0 records.
- For retained data, prefer a reviewed forward-fix migration instead of downgrade.
