# Procure Africa 2.0 Data Model

## Legacy-compatible records

### Supplier

Canonical fields are `id`, `name`, `country`, `category`, and `status`. Existing `location`, `years_in_operation`, and `profile_completeness` fields remain because the v1 risk engine uses them.

Supplier status values are `active`, `inactive`, `under_review`, and `suspended`.

### SupplierDocument

Canonical fields include `id`, `supplier_id`, `document_type`, `filename`, `source`, `uploaded_at`, `expires_at`, `extracted_text`, `processing_status`, and `extraction_status`. `issued_date` and `extracted_supplier_name` remain for current validation logic.

Processing status values are `pending`, `processing`, `completed`, `needs_review`, and `failed`. Extraction status values are:

- `extracted`: usable text was obtained normally.
- `fallback_used`: a deterministic fallback was used or a PDF had no embedded text and needs future OCR/manual review.
- `failed`: the file could not be parsed safely.

Phase 2 stores extracted text and a demo source reference, not raw file bytes. A document can have multiple evidence records.

### RiskReport

`RiskReport` is the preserved v1 scoring aggregate. It stores deterministic score, category, breakdown, findings, summary, recommendation, and an evidence snapshot. Phase 2 enriches finding objects without changing existing top-level fields or the scoring methodology.

## Procure Africa 2.0 records

### Evidence

Evidence stores a supplier-linked claim with source type, source reference, exact evidence text, optional event date, confidence, risk dimension, and creation time. Phase 2 adds nullable `document_id` so extracted claims can retain relational provenance to `SupplierDocument`. Confidence is constrained to 0-1.

### SupplierEvent

Stores an exception detected for one supplier. Severity is `low`, `medium`, `high`, or `critical`; status is `open`, `investigating`, `pending_approval`, `resolved`, or `closed`. Events link to evidence through `event_evidence`.

### RiskAssessment

Stores one structured assessment for a supplier event: overall score, dimension scores, explanation, confidence, model identifier, and creation time. Score is constrained to 0-100 and confidence to 0-1.

### Recommendation and Approval

A recommendation contains the proposed action, rationale, urgency, approval requirement, and workflow status. Multiple approval records may be retained so evidence requests and subsequent decisions remain auditable.

### AuditLog

Stores actor, action, entity reference, structured input/output summaries, and timestamp. Phase 2 document intake writes an audit entry containing metadata and extraction outcome, never raw document content.

### Outcome

Stores result, optional success flag, notes, and measurement time for a recommendation. A unique constraint permits at most one outcome per recommendation.

### AgentMemory

Stores supplier-specific structured learning with memory type, content, source entity reference, confidence, and timestamps. It supports future retrieval of past cases; it does not retrain a model.

## Document status and finding projections

The six required UI cards are a validated service projection rather than a separate table:

1. company registration
2. tax certificate
3. B-BBEE certificate
4. banking confirmation letter
5. insurance certificate
6. other compliance document

Findings include `severity`, `finding_title`, `explanation`, `document_type`, `evidence_source`, `extracted_text_snippet`, `recommended_action`, and optional `document_id`/`evidence_id`. Missing documents cite the policy source and do not claim document evidence exists.

## Relationships

```mermaid
erDiagram
    SUPPLIER ||--o{ SUPPLIER_DOCUMENT : has
    SUPPLIER_DOCUMENT ||--o{ EVIDENCE : provides
    SUPPLIER ||--o{ RISK_REPORT : preserves_v1
    SUPPLIER ||--o{ EVIDENCE : has
    SUPPLIER ||--o{ SUPPLIER_EVENT : experiences
    EVIDENCE }o--o{ SUPPLIER_EVENT : supports
    SUPPLIER_EVENT ||--o{ RISK_ASSESSMENT : investigated_by
    RISK_ASSESSMENT ||--o{ RECOMMENDATION : produces
    RECOMMENDATION ||--o{ APPROVAL : reviewed_by
    RECOMMENDATION ||--o| OUTCOME : measured_by
    SUPPLIER ||--o{ AGENT_MEMORY : remembers
```

The document-to-evidence foreign key is restrictive so evidence provenance cannot be orphaned by normal deletion. Event/evidence association rows cascade only with their linked event or evidence.

## Portability and indexing

- Integer identifiers preserve v1 references.
- SQLite JSON maps to JSONB on Postgres.
- New workflow timestamps are UTC-aware.
- Check constraints provide portable enum, score, and confidence validation.
- `evidence.document_id` and frequently filtered workflow fields are indexed.
