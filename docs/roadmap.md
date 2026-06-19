# Roadmap

## Near Term

- Add file upload endpoints for supplier documents.
- Add OCR extraction pipeline for PDF/image documents.
- Add document authenticity metadata and reviewer notes.
- Add richer report export, such as PDF or shareable procurement memo.
- Add integration tests for API endpoints and database persistence.

## Integration Phase

- Replace seeded supplier data with Procure Africa platform APIs.
- Move from SQLite to Postgres.
- Replace local file paths with object storage such as S3, Azure Blob Storage, or compatible storage.
- Add role-aware authentication only once integration boundaries are known.

## Future Intelligence

- Add public-source connectors with stored source URLs.
- Add adverse media workflow with human verification.
- Add monitoring jobs for expiring compliance documents.
- Add configurable buyer risk thresholds by category or industry.

## Explicitly Out of Scope for This Prototype

- Sanctions database integration.
- Automated supplier approval or rejection.
- Complex machine learning models.
- Real-time monitoring.
- Real Procure Africa supplier data.
