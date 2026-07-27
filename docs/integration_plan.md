# Integration Plan

## Stable v1 boundary

The current FastAPI contract remains available for existing dashboard consumers:

- `GET /suppliers`
- `GET /suppliers/{id}`
- `POST /suppliers/{id}/risk-check`
- `GET /suppliers/{id}/risk-report/latest`

Phase 1 changes canonical database names but preserves the legacy JSON field names through Pydantic compatibility schemas. New 2.0 records are internal until their workflows are implemented and versioned.

## Database integration

SQLite remains the local demo default. Alembic revisions create the same logical schema on Postgres using JSONB for structured values. A database containing the exact unversioned v1 schema can be safely adopted; an unknown schema fails closed.

Production-like environments should:

1. Back up retained data.
2. Set `DATABASE_URL` without committing credentials.
3. Run `python -m app.db_migrate upgrade` as an explicit release step.
4. Start the API with `AUTO_MIGRATE=false` and `DEMO_SEED_ENABLED=false`.
5. Verify the Alembic revision with `python -m app.db_migrate current`.

## Future workflow APIs

Later phases should add versioned interfaces in dependency order:

1. Document upload and processing status.
2. Evidence and deterministic supplier events.
3. One-event-at-a-time investigation and structured assessment.
4. Recommendation and human approval workflow.
5. Audit timeline, outcome capture, metrics, and memory retrieval.

Every write endpoint must validate input, enforce role permissions, record an audit entry, and prevent raw LLM text from directly changing governed state.

## Storage and intelligence providers

Document `source` values remain URI-compatible for future S3, Azure Blob Storage, or equivalent object storage. Phase 2 will define safe upload handling and extraction provenance.

The current summary provider interface remains grounded in deterministic findings. A later `LLMProvider` abstraction must validate structured output, store model and prompt-version metadata, cite evidence IDs, and fall back safely when a provider fails.

## Security boundary

No phase may permit an agent to send email, modify a purchase order, create a financial transaction, suspend a supplier, or terminate a supplier without an authenticated and auditable human approval path.
