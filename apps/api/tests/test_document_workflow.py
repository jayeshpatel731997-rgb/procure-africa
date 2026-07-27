from fastapi.testclient import TestClient

from app.main import app
from app.services.document_intake import MAX_DOCUMENT_BYTES


def supplier_id_by_name(client: TestClient, name: str) -> int:
    suppliers = client.get("/suppliers").json()
    return next(item["id"] for item in suppliers if item["company_name"] == name)


def test_text_document_intake_creates_provenance_linked_evidence():
    with TestClient(app) as client:
        supplier_id = supplier_id_by_name(client, "Naledi Rapid Logistics")
        response = client.post(
            f"/suppliers/{supplier_id}/documents",
            data={"document_type": "other_compliance_document", "expires_at": "2027-07-27"},
            files={
                "file": (
                    "naledi-safety-policy.txt",
                    b"Naledi Rapid Logistics safety policy reviewed 2026-07-27.",
                    "text/plain",
                )
            },
        )

        assert response.status_code == 201
        intake = response.json()
        assert intake["document"]["extraction_status"] == "extracted"
        assert intake["document"]["processing_status"] == "completed"
        assert intake["evidence_id"] is not None
        assert intake["document"]["storage_uri"].startswith("demo-upload://supplier/")

        statuses = client.get(f"/suppliers/{supplier_id}/documents/status").json()
        other = next(item for item in statuses if item["document_type"] == "other_compliance_document")
        assert "safety policy" in other["evidence_snippet"]
        assert other["findings"][0]["evidence_id"] == intake["evidence_id"]
        assert other["findings"][0]["evidence_source"].startswith("demo-upload://supplier/")


def test_required_document_duplicate_is_rejected_without_overwriting_history():
    with TestClient(app) as client:
        supplier_id = supplier_id_by_name(client, "Kopano Industrial Supplies")
        response = client.post(
            f"/suppliers/{supplier_id}/documents",
            data={"document_type": "tax_certificate"},
            files={"file": ("tax.txt", b"Replacement tax certificate", "text/plain")},
        )

    assert response.status_code == 409
    assert "versioning" in response.json()["detail"]


def test_unsupported_upload_is_rejected():
    with TestClient(app) as client:
        supplier_id = supplier_id_by_name(client, "Kopano Industrial Supplies")
        response = client.post(
            f"/suppliers/{supplier_id}/documents",
            data={"document_type": "other_compliance_document"},
            files={"file": ("unsafe.exe", b"not allowed", "application/octet-stream")},
        )

    assert response.status_code == 422


def test_oversized_upload_is_rejected_before_extraction():
    with TestClient(app) as client:
        supplier_id = supplier_id_by_name(client, "Kopano Industrial Supplies")
        response = client.post(
            f"/suppliers/{supplier_id}/documents",
            data={"document_type": "other_compliance_document"},
            files={
                "file": (
                    "oversized.txt",
                    b"x" * (MAX_DOCUMENT_BYTES + 1),
                    "text/plain",
                )
            },
        )

    assert response.status_code == 413


def test_risk_check_findings_link_to_document_evidence_and_exports():
    with TestClient(app) as client:
        supplier_id = supplier_id_by_name(client, "Moyo Facilities Group")
        report_response = client.post(f"/suppliers/{supplier_id}/risk-check")
        assert report_response.status_code == 200
        report = report_response.json()
        tax_findings = [
            item
            for item in report["evidence"]
            if item.get("source") == "document"
            and item.get("document_type") == "tax_certificate"
            and item.get("status") == "expiring_soon"
        ]
        assert tax_findings
        assert tax_findings[0]["evidence_id"] is not None
        assert tax_findings[0]["extracted_text_snippet"]
        assert tax_findings[0]["recommended_action"]

        json_export = client.get(
            f"/suppliers/{supplier_id}/risk-report/latest/export?format=json"
        )
        assert json_export.status_code == 200
        assert json_export.headers["content-disposition"].endswith('.json"')
        payload = json_export.json()
        assert payload["export_version"] == "phase-2-v1"
        assert payload["risk_report"]["id"] == report["id"]
        assert len(payload["document_statuses"]) == 6

        markdown_export = client.get(
            f"/suppliers/{supplier_id}/risk-report/latest/export?format=markdown"
        )
        assert markdown_export.status_code == 200
        assert markdown_export.headers["content-type"].startswith("text/markdown")
        assert "# Supplier Risk Report: Moyo Facilities Group" in markdown_export.text
        assert "Evidence source" in markdown_export.text
        assert "Decision-support notice" in markdown_export.text
