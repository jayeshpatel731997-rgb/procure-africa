# Demo Script

## Opening

Procure Africa buyers need to assess supplier risk before awarding work, but early due diligence can be slow and inconsistent when documents, platform history, and public signals are reviewed manually.

I built `Procure Africa Risk Check`, a standalone API-first proof of concept that shows how a buyer could run a first-pass supplier risk review without needing access to Procure Africa's production repo or real supplier data.

## Setup

1. Start the backend:

   ```bash
   cd apps/api
   .venv\Scripts\activate
   uvicorn app.main:app --reload --port 8001
   ```

2. Start the frontend:

   ```bash
   cd apps/web
   npm install
   npm run dev:demo
   ```

3. Open `http://127.0.0.1:5175`.

## What I Built

- A FastAPI backend with supplier, document, platform activity, public information, and risk report models.
- A deterministic scoring engine that returns score, category, indicators, positive factors, evidence, recommendation, and grounded AI-style summary.
- A React/Vite buyer dashboard where the user selects a supplier and clicks `Run Risk Check`.
- SQLite local persistence, SQLAlchemy models that can move to Postgres, and object-storage-style document URIs for future S3-style storage.

## Walkthrough

1. Show the supplier list with three fake suppliers: low, medium, and high risk examples.
2. Select `Kopano Industrial Supplies`.
3. Click `Run Risk Check`.
4. Explain that the low-risk supplier has complete documents, strong platform activity, and public presence.
5. Select `Moyo Facilities Group`.
6. Click `Run Risk Check`.
7. Highlight expiring documents, unreadable insurance text, moderate response rate, and missing website.
8. Select `Naledi Rapid Logistics`.
9. Click `Run Risk Check`.
10. Highlight missing/expired documents, weaker platform signals, missing LinkedIn/news evidence, and adverse public information flag.

## Closing Message

This proof of concept demonstrates how Procure Africa could add an integration-ready due diligence API that supports buyer decision-making while keeping final approval, document authenticity checks, and adverse-information review with procurement professionals.
