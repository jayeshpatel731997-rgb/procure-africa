# Procure Africa 2.0 Architecture

## Purpose

Procure Africa 2.0 evolves the existing buyer-facing risk dashboard into a governed supplier-event investigation and exception-management system. Phase 1 provides the data and migration foundation while preserving the complete v1 behavior.

## Runtime components

- **Web application:** React and Vite. It currently consumes only the v1 supplier and risk-report endpoints.
- **API:** FastAPI with synchronous SQLAlchemy sessions and Pydantic response validation.
- **System of record:** SQLite for the zero-setup demo, with the same Alembic schema verified against Postgres.
- **System of intelligence:** The existing deterministic document checks and risk scoring engine. The summary provider receives only structured findings.
- **System of action:** Phase 1 stores recommendations, approvals, audit records, and outcomes but exposes no execution endpoints.

## Current v1 request flow

```text
React dashboard
  -> FastAPI supplier endpoint
  -> SQLAlchemy supplier/document/activity records
  -> deterministic document validation and risk scoring
  -> grounded summary provider
  -> persisted RiskReport
  -> unchanged v1 response schema
```

`RiskReport` remains the v1 aggregate and preserves its JSON evidence snapshot. It is not silently converted into a 2.0 assessment.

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

The new records are relational and governed:

- An event links to one or more evidence records through `event_evidence`.
- An assessment belongs to exactly one supplier event.
- Recommendations belong to assessments and can retain multiple approval decisions.
- A recommendation has at most one measured outcome.
- Audit records use entity and actor references without allowing AI output to directly mutate workflow records.
- Supplier memory always points back to a source entity and confidence value.

## Compatibility boundary

The storage model uses canonical `name`, `category`, `filename`, `source`, `expires_at`, and `extracted_text` fields. The v1 HTTP responses continue to publish `company_name`, `industry_category`, `file_name`, `storage_uri`, `expiry_date`, and `text_content` through explicit compatibility schemas.

The scoring service reads the canonical attributes, but its checks, thresholds, weights, categories, explanations, and recommendations are unchanged. Regression tests lock the three synthetic supplier score ranges and all existing response keys.

## Database lifecycle

1. An empty database is migrated from `0001_v1_baseline` to Alembic head.
2. An unversioned database whose table and column fingerprint exactly matches v1 is stamped at the baseline and upgraded.
3. Any unknown unversioned schema fails closed.
4. Demo seeding inserts missing suppliers only and never deletes existing history.

SQLite enables foreign-key enforcement for every connection. The model uses portable JSON with JSONB selected on Postgres, string-backed enums with check constraints, UTC-aware timestamps for new workflow records, and restrictive foreign keys for governed history.

## Phase boundaries

Phase 1 includes schema, migrations, internal validation types, compatibility, and tests. Later phases will add document ingestion, deterministic exception rules, restricted agent investigation, policy skills, human approval endpoints and UI, audit timelines, outcome metrics, retrieval, authentication, and role-based authorization.
