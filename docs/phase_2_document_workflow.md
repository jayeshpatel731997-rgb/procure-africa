# Phase 2 Supplier Document Workflow

## What Phase 2 added

Phase 2 adds a demo-safe path from supplier document intake to evidence-linked risk findings:

```text
Validated upload
  -> deterministic text extraction
  -> SupplierDocument status
  -> document-linked Evidence
  -> deterministic validation finding
  -> unchanged risk scoring
  -> JSON or Markdown report export
```

The API accepts `.txt`, `.md`, `.csv`, and `.pdf` files up to 2 MB. It normalizes filenames, validates the declared document type and content type, extracts usable text, records a source reference, and creates an audit entry. Required document types are unique per supplier; `other_compliance_document` can represent additional supporting material.

Extraction outcomes are explicit:

- `extracted`: usable text was read from the file.
- `fallback_used`: alternate deterministic decoding was needed, or a PDF contained no embedded text and requires manual/OCR follow-up.
- `failed`: parsing failed and no text was accepted as evidence.

The buyer UI shows company registration, tax certificate, B-BBEE certificate, banking confirmation letter, insurance certificate, and other compliance document. Findings show severity, explanation, provenance, an optional snippet, and a recommended human action. The latest persisted risk report can be downloaded as JSON or Markdown.

## Evidence-linked explainability

Successful extraction creates an `Evidence` row with `document_id`, source type, safe source reference, evidence text, confidence, and risk dimension. A document finding can therefore cite both the source document and evidence record. The UI uses a bounded snippet rather than presenting an unsupported paraphrase as fact.

Missing-document findings are different: their evidence source is the required-document policy. They do not receive a fake document or evidence ID. Failed extraction remains a visible review condition rather than silently producing claims.

## Grounded summary behavior

The risk engine remains deterministic. Its thresholds, weights, categories, and score bands did not change in Phase 2. The summary provider receives structured findings and may summarize those findings, but it must not invent dates, certificate status, supplier identity, or other facts absent from evidence. Unreadable or missing material is described as missing evidence or requiring review.

This boundary allows a future LLM to improve readability without becoming the system of record or directly mutating supplier records.

## What is simulated

- Document `source` values are safe demo URIs, not durable object-storage locations.
- Raw upload bytes are not retained.
- Seeded supplier documents and content are synthetic.
- PDF support reads embedded text only.
- The OCR provider is an unavailable placeholder.
- No authenticity, issuer, sanctions, adverse-media, or live public-record check occurs.
- Exports are JSON and Markdown; PDF rendering is deferred.
- There is no authentication or role-based authorization in this phase.

## Future OCR and storage integration

The extraction service is defined behind a provider interface. A production implementation could send only approved documents to an OCR service, return page-level text and confidence, and preserve page numbers on evidence claims. Provider failures should continue to map to explicit extraction states and manual review.

Production storage can replace the demo URI with an object-store key while keeping document metadata in Postgres. A safe implementation should add malware scanning, encryption, signed short-lived downloads, retention policies, content hashing, tenant isolation, and an audit event for each access. The API should persist the object only after validation and should never trust the client filename as a path.

## Real supplier-document integration path

1. Add authenticated buyer and supplier roles before accepting real documents.
2. Store uploads in a private object store and keep metadata/provenance in Postgres.
3. Add malware scanning and content hashing before extraction.
4. Route text-based documents through the deterministic extractor and scanned documents through a reviewed OCR provider.
5. Convert extracted claims into page-level evidence with calibrated confidence and manual verification for material facts.
6. Add issuer or registry integrations only through documented connectors with freshness and failure states.
7. Feed verified evidence into the deterministic exception engine, then into a restricted investigation agent that cites evidence IDs.
8. Keep approval and external action separate so a model cannot modify purchase orders, terminate suppliers, or send communications directly.

## API reference

- `GET /suppliers/{supplier_id}/documents/status` returns the six status cards.
- `POST /suppliers/{supplier_id}/documents` accepts multipart `document_type` and `file` values.
- `POST /suppliers/{supplier_id}/risk-check` runs the unchanged assessment and persists the report.
- `GET /suppliers/{supplier_id}/risk-report/latest/export?format=json` downloads structured JSON.
- `GET /suppliers/{supplier_id}/risk-report/latest/export?format=markdown` downloads a portable human-readable report.

PDF report generation remains future work because it introduces a rendering dependency and additional security/quality testing without improving the Phase 2 evidence model.
