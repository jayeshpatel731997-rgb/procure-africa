# Procure Africa 2.0 Data Model

## Legacy-compatible records

### Supplier

Canonical fields are `id`, `name`, `country`, `category`, and `status`. The existing `location`, `years_in_operation`, and `profile_completeness` fields remain because the v1 risk engine uses them.

Supplier status values are `active`, `inactive`, `under_review`, and `suspended`.

### SupplierDocument

Canonical fields are `id`, `supplier_id`, `document_type`, `filename`, `source`, `uploaded_at`, `expires_at`, `extracted_text`, and `processing_status`. `issued_date` and `extracted_supplier_name` remain for the current validation logic.

Processing status values are `pending`, `processing`, `completed`, `needs_review`, and `failed`. Migrated legacy documents retain an unknown `uploaded_at`; readable text is backfilled as `completed` and empty text as `needs_review`.

### RiskReport

`RiskReport` is the preserved v1 scoring aggregate. It stores the deterministic score, category, breakdown, findings, summary, recommendation, and evidence snapshot. It remains separate from event-linked `RiskAssessment` records.

## Procure Africa 2.0 records

### Evidence

Stores a supplier-linked claim with source type, source reference, exact evidence text, optional event date, confidence, risk dimension, and creation time. Confidence is constrained to `0–1`.

### SupplierEvent

Stores an exception detected for one supplier. Severity is `low`, `medium`, `high`, or `critical`; status is `open`, `investigating`, `pending_approval`, `resolved`, or `closed`. Events link to evidence through the composite-key `event_evidence` table.

### RiskAssessment

Stores one structured assessment for a supplier event: overall score, dimension scores, explanation, confidence, model identifier, and creation time. Score is constrained to `0–100` and confidence to `0–1`.

### Recommendation and Approval

A recommendation contains the proposed action, rationale, urgency, approval requirement, and workflow status. Multiple approval records may be retained so rejections, evidence requests, and later decisions remain auditable.

Recommendation urgency is `low`, `medium`, `high`, or `immediate`. Approval decisions are `approved`, `rejected`, or `more_evidence_requested`.

### AuditLog

Stores actor, action, entity reference, structured input/output summaries, and timestamp. Actor type is `user`, `agent`, `system`, or `integration`. Entity IDs are strings to support both internal integer records and future integration identifiers.

### Outcome

Stores the result, optional success flag, notes, and measurement time for a recommendation. A unique constraint permits at most one outcome per recommendation.

### AgentMemory

Stores supplier-specific structured learning with a memory type, content, source entity reference, confidence, and creation/update timestamps. It supports retrieval of past cases; it does not retrain a model.

## Relationships

```mermaid
erDiagram
    SUPPLIER ||--o{ SUPPLIER_DOCUMENT : has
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

Foreign keys protecting evidence, events, assessments, recommendations, approvals, outcomes, and memory use restrictive deletion. Only rows in the event/evidence association table cascade when their linked event or evidence record is removed.

## Portability and indexing

- Integer identifiers preserve v1 references.
- SQLite JSON maps to JSONB on Postgres.
- New workflow timestamps are stored as UTC-aware values.
- Check constraints provide portable enum, score, and confidence validation.
- Composite indexes cover supplier/status, severity/detection time, evidence dimension/date, assessment history, approval queues, audit timelines, outcomes, and memory retrieval.
