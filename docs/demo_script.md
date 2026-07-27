# Phase 2 Demo Script

## Opening

Procurement teams need more than a supplier score: they need to see which documents are present, what evidence supports a finding, and what can be shared for review. Procure Africa Phase 2 demonstrates that controlled workflow using synthetic data and no proprietary integrations.

## Setup

1. Start the API:

   ```powershell
   cd apps/api
   .venv\Scripts\Activate.ps1
   uvicorn app.main:app --reload --port 8001
   ```

2. Start the web application:

   ```powershell
   cd apps/web
   npm install
   npm run dev:demo
   ```

3. Open `http://127.0.0.1:5175`.

## Buyer walkthrough

1. Select `Kopano Industrial Supplies` and point out the six document status cards.
2. Run the risk check. Show that complete, current documents contribute positive factors while the risk score remains in the locked v1 low-risk band.
3. Select `Moyo Facilities Group` and run the check.
4. Open a document warning. Show its severity, evidence source, extracted snippet, and recommended action. Explain that the summary is grounded in these findings.
5. Select `Naledi Rapid Logistics` and run the check. Contrast policy-backed missing-document findings with document-backed expired findings.
6. Use `Export JSON` and `Export Markdown`. Explain that both exports contain the same latest persisted report and provenance-friendly findings.

## Optional document intake demonstration

Create a small local text file containing synthetic certificate text, then upload it through the API:

```powershell
curl.exe -X POST `
  -F "document_type=other_compliance_document" `
  -F "file=@sample-document.txt;type=text/plain" `
  http://127.0.0.1:8001/suppliers/1/documents
```

Refresh the supplier. The document appears with an explicit extraction result and linked evidence. Raw bytes are not retained in this demo.

## Control narrative

- File extension, content type, filename, and 2 MB size limit are checked before processing.
- Plain text extraction is deterministic. PDFs use embedded text only; blank/scanned PDFs are marked for fallback/manual review.
- The OCR provider is intentionally unavailable, so the demo never suggests OCR succeeded when it did not.
- Missing documents cite policy requirements. Existing documents cite their stored source and evidence ID.
- AI-style summarization can explain recorded findings but cannot create unsupported supplier facts.
- No email, purchase-order change, supplier suspension, transaction, or other external action is executed.

## Closing message

Phase 2 makes supplier risk review more explainable and portable: buyers can see coverage, trace findings to evidence, run the unchanged risk assessment, and export the report. Production storage, malware scanning, OCR, identity controls, live verification sources, and governed action workflows remain deliberate future integrations.
