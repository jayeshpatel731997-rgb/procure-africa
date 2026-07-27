# Procure Africa Risk Check

Procure Africa is a locally demoable, synthetic-data supplier-risk system. The original internship proof of concept remains available at the `v1-poc` tag. Phase 2 adds a controlled supplier-document workflow while preserving the v1 scoring method and response contract.

## Current capabilities

- FastAPI and SQLAlchemy backend with SQLite by default and Postgres-compatible Alembic migrations.
- React/Vite buyer dashboard with supplier selection, document status cards, evidence-linked findings, and report export.
- Explainable deterministic risk scoring across documents, supplier profile, platform activity, and public information.
- Demo-safe intake for text, Markdown, CSV, and text-based PDF documents up to 2 MB.
- Deterministic text extraction with explicit `extracted`, `fallback_used`, and `failed` outcomes.
- Document evidence linked relationally to validation findings.
- JSON and Markdown exports of the latest supplier risk report.
- Grounded summaries that only use structured scoring findings.
- Three synthetic suppliers demonstrating low, medium, and high risk.

Phase 2 deliberately excludes production OCR, cloud object storage, authentication, sanctions checks, live web scraping, and external actions. See [the Phase 2 workflow guide](docs/phase_2_document_workflow.md) for the boundary and extension points.

## Repository structure

```text
apps/api        FastAPI backend, SQLAlchemy models, Alembic migrations, tests
apps/web        React/Vite buyer dashboard
docs            Methodology, demo script, roadmap, and implementation notes
sample_data     Synthetic supplier examples
```

See [ARCHITECTURE.md](ARCHITECTURE.md), [DATA_MODEL.md](DATA_MODEL.md), and [docs/demo_script.md](docs/demo_script.md) for the current design and walkthrough.

## Quick local demo

Python 3.11 or newer and Node.js are required.

```powershell
cd apps/api
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

SQLite is the default. Startup safely migrates an empty database or an exact v1 schema and inserts missing demo suppliers without deleting existing history.

In another terminal:

```powershell
cd apps/web
npm install
npm run dev:demo
```

Open `http://127.0.0.1:5175`. Select a supplier, review the six document status cards, run a risk check, inspect evidence snippets, and export the report as JSON or Markdown.

## API

The existing v1 contract remains available:

- `GET /health`
- `GET /suppliers`
- `GET /suppliers/{supplier_id}`
- `POST /suppliers/{supplier_id}/risk-check`
- `GET /suppliers/{supplier_id}/risk-report/latest`

Phase 2 adds:

- `GET /suppliers/{supplier_id}/documents/status`
- `POST /suppliers/{supplier_id}/documents`
- `GET /suppliers/{supplier_id}/risk-report/latest/export?format=json`
- `GET /suppliers/{supplier_id}/risk-report/latest/export?format=markdown`

The upload endpoint accepts multipart fields `document_type` and `file`. Supported extensions are `.txt`, `.md`, `.csv`, and `.pdf`. Raw file bytes are not retained in Phase 2; extracted text, provenance, processing status, and an audit record are persisted.

Legacy response names such as `company_name`, `industry_category`, `file_name`, `storage_uri`, `expiry_date`, and `text_content` remain available through compatibility schemas.

## Database configuration

| Variable | Local default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./risk_check.db` | Application database |
| `AUTO_MIGRATE` | `true` for SQLite | Safely upgrade on application startup |
| `DEMO_SEED_ENABLED` | `true` for SQLite | Insert missing synthetic suppliers |
| `TEST_DATABASE_URL` | unset | Empty disposable Postgres database used by migration tests |

For explicit migration checks:

```powershell
cd apps/api
.venv\Scripts\python.exe -m app.db_migrate upgrade
.venv\Scripts\python.exe -m app.db_migrate current
.venv\Scripts\alembic.exe check
```

An unversioned database is adopted only when its tables and columns exactly match the verified v1 baseline. Any other unknown schema fails closed.

## Verification

```powershell
cd apps/api
.venv\Scripts\python.exe -m pytest

cd ../web
npm run build
```

The scoring methodology in [docs/methodology.md](docs/methodology.md) is unchanged. Migration `0003_phase_2_document_workflow` adds extraction status and the document-to-evidence link; it does not alter scoring weights or bands.

## Migration and rollback safety

- Back up any database containing retained data before upgrading.
- `0001_v1_baseline` represents v1, `0002_procure_africa_2_schema` represents Phase 1, and `0003_phase_2_document_workflow` represents Phase 2.
- Downgrades are intended only for disposable development databases because earlier downgrades can remove 2.0 records.
- For retained data, use a reviewed forward-fix migration.
