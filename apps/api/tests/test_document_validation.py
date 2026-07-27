from datetime import date

from app.models import SupplierDocument
from app.services.document_validation import validate_documents


def doc(document_type: str, expiry_date: date | None, text: str | None = "Readable text", name: str = "Acme Supplies"):
    return SupplierDocument(
        document_type=document_type,
        file_name=f"{document_type}.txt",
        storage_uri=f"s3://demo/{document_type}.txt",
        expiry_date=expiry_date,
        text_content=text,
        extracted_supplier_name=name,
    )


def test_missing_required_documents_are_flagged():
    checks = validate_documents([], "Acme Supplies", today=date(2026, 6, 19))
    missing = [check for check in checks if check["status"] == "missing"]
    assert len(missing) == 5
    assert "company_registration" in {check["document_type"] for check in missing}
    assert all(check["finding_title"] for check in missing)
    assert all(check["evidence_source"] == "policy:required_supplier_documents" for check in missing)
    assert all(check["recommended_action"] for check in missing)


def test_expired_document_is_flagged():
    checks = validate_documents(
        [doc("company_registration", date(2026, 6, 1))],
        "Acme Supplies",
        today=date(2026, 6, 19),
    )
    expired = [check for check in checks if check["status"] == "expired"]
    assert expired[0]["document_type"] == "company_registration"
    assert expired[0]["severity"] == "high"
    assert expired[0]["extracted_text_snippet"] == "Readable text"


def test_expiring_soon_and_unreadable_text_are_flagged():
    checks = validate_documents(
        [doc("tax_certificate", date(2026, 7, 10), text="")],
        "Acme Supplies",
        today=date(2026, 6, 19),
    )
    statuses = {check["status"] for check in checks if check["document_type"] == "tax_certificate"}
    assert {"warning", "expiring_soon"}.issubset(statuses)


def test_supplier_name_mismatch_is_flagged():
    checks = validate_documents(
        [doc("banking_confirmation_letter", date(2027, 1, 1), name="Different Supplier")],
        "Acme Supplies",
        today=date(2026, 6, 19),
    )
    assert any("does not match" in check["message"] for check in checks)
