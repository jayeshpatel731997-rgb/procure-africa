# Integration Plan

## API Boundary

Procure Africa can integrate by calling the FastAPI service as a supplier risk microservice:

- `GET /suppliers`: list suppliers available for risk review.
- `GET /suppliers/{id}`: return profile, documents, activity, and public information.
- `POST /suppliers/{id}/risk-check`: run and persist a new report.
- `GET /suppliers/{id}/risk-report/latest`: fetch the latest explainable report.

In production, `GET /suppliers` and `GET /suppliers/{id}` could be backed by Procure Africa platform data rather than local seed data.

## Database

The prototype uses SQLite for local speed. The SQLAlchemy model layer is Postgres-ready: set `DATABASE_URL` to a Postgres connection string and add a migration tool such as Alembic before production use.

## Storage

Documents use `storage_uri` fields rather than embedding files in the database. Local demo values are shaped like object-storage URIs so they can later point to S3-compatible storage.

## AI Provider

The AI summary provider is an interface. Current behavior uses deterministic fallback text. Future provider implementation should:

- Accept only structured findings produced by the scoring engine.
- Return summaries with no invented evidence.
- Store prompt/version metadata for auditability.
- Fail closed to deterministic fallback when the provider is unavailable.

## Security and Governance

Production integration should add:

- Authentication and authorization.
- Audit logs for risk checks.
- Source links for public information.
- Buyer-visible disclaimer that results are decision support, not automated approval.
- Data retention controls for supplier documents and reports.
