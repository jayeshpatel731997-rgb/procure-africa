# Procure Africa 2.0 Architecture

## Purpose

Procure Africa 2.0 evolves the existing buyer-facing risk dashboard into a governed supplier-risk investigation system. Phase 2 introduces document intake, deterministic extraction, evidence-linked findings, and portable report exports while preserving v1 behavior.

## Runtime components

- **Web application:** React and Vite. The supplier workspace shows document coverage, validation evidence, risk results, and JSON/Markdown export controls.
- **API:** FastAPI with synchronous SQLAlchemy sessions and Pydantic response validation.
- **System of record:** SQLite for the zero-setup demo, with Alembic migrations verified for Postgres compatibility.
- **Document intelligence:** A constrained extraction interface supports plain text, Markdown, CSV, and embedded text in PDFs. An OCR provider boundary exists, but no OCR service is enabled.
- **System of intelligence:** Deterministic document validation and risk scoring. The summary provider receives only structured findings and evidence.
- **System of action:** Recommendations, approvals, audit records, and outcomes exist in the data model, but Phase 2 does not execute external actions.

## Phase 2 request flow

```text
Buyer selects supplier
  -> document status endpoint returns required-document coverage
  -> optional multipart upload validates type, name, and size
  -> deterministic extractor returns text and explicit status
  -> SupplierDocument and document-linked Evidence are persisted
  -> buyer runs the unchanged deterministic risk check
  -> findings cite document/evidence IDs, sources, and safe snippets
  -> RiskReport is persisted
  -> buyer exports the latest report as JSON or Markdown
```

Raw upload bytes are not stored in this demo. The `source` value is a safe demo URI, while extracted text and provenance are stored in the database. Failed extraction remains visible and does not silently become evidence.

## Evidence and explainability boundary

Each document finding includes severity, title, explanation, document type, evidence source, optional extracted-text snippet, and recommended action. When a document exists, the finding can cite both `document_id` and `evidence_id`. Missing-document findings cite the required-document policy rather than fabricating document evidence.

The summary layer can rephrase structured findings, but it is not allowed to invent supplier facts. Document checks and scoring remain deterministic. An OCR placeholder returns no result unless a future reviewed provider is explicitly configured.

## Compatibility boundary

`RiskReport` remains the v1 aggregate. Existing endpoint paths, status codes, scoring weights, bands, and top-level response fields are unchanged. Canonical storage attributes are mapped to legacy names such as `company_name`, `file_name`, `storage_uri`, `expiry_date`, and `text_content` through compatibility schemas.

Phase 2 adds endpoints without making new fields mandatory for existing clients. The web application uses the added document-status and export endpoints while continuing to use the v1 risk-check response.

## Procure Africa 2.0 closed loop

```text
Evidence
  -> SupplierEvent
  -> RiskAssessment
  -> Recommendation
  -> Approval
  -> Outcome
  -> AgentMemory
```

Phase 2 strengthens the first step by linking evidence to its source document. Exception detection and agent-led investigation remain future phases.

## Database lifecycle

1. An empty database is migrated from `0001_v1_baseline` to Alembic head.
2. An exact unversioned v1 database is stamped at the baseline and upgraded.
3. Any unknown unversioned schema fails closed.
4. `0003_phase_2_document_workflow` adds extraction status and the document/evidence relationship without changing v1 reports.
5. Demo seeding inserts missing records and evidence without deleting supplier history.

SQLite enables foreign keys on every connection. Portable JSON becomes JSONB on Postgres. Governed history uses restrictive foreign keys and explicit checks.

## Deferred production capabilities

Production object storage, malware scanning, OCR, authentication, authorization, sanctions checks, live data feeds, PDF report rendering, and external actions are intentionally out of scope. Their insertion points and controls are described in [docs/phase_2_document_workflow.md](docs/phase_2_document_workflow.md).
