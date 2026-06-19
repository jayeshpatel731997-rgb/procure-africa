from datetime import date
from typing import Any

from app.models import SupplierDocument


REQUIRED_DOCUMENT_TYPES = [
    "company_registration",
    "tax_certificate",
    "bbbee_certificate",
    "banking_confirmation_letter",
    "insurance_certificate",
]

DOCUMENT_LABELS = {
    "company_registration": "Company registration",
    "tax_certificate": "Tax certificate",
    "bbbee_certificate": "B-BBEE certificate",
    "banking_confirmation_letter": "Banking confirmation letter",
    "insurance_certificate": "Insurance certificate",
    "other_compliance_document": "Other compliance document",
}


def _normalise(value: str | None) -> str:
    return " ".join((value or "").lower().replace("-", " ").split())


def validate_documents(
    documents: list[SupplierDocument],
    supplier_name: str,
    today: date | None = None,
) -> list[dict[str, Any]]:
    current_date = today or date.today()
    checks: list[dict[str, Any]] = []
    documents_by_type = {document.document_type: document for document in documents}

    for document_type in REQUIRED_DOCUMENT_TYPES:
        document = documents_by_type.get(document_type)
        label = DOCUMENT_LABELS.get(document_type, document_type.replace("_", " ").title())

        if not document:
            checks.append(
                {
                    "document_type": document_type,
                    "status": "missing",
                    "message": f"{label} is missing.",
                    "severity": "high",
                    "evidence": {"required": True},
                }
            )
            continue

        text = (document.text_content or "").strip()
        if not text:
            checks.append(
                {
                    "document_type": document_type,
                    "status": "warning",
                    "message": f"{label} has no readable extracted text.",
                    "severity": "medium",
                    "evidence": {"file_name": document.file_name, "check": "empty_text"},
                }
            )

        if document.expiry_date:
            days_to_expiry = (document.expiry_date - current_date).days
            if days_to_expiry < 0:
                checks.append(
                    {
                        "document_type": document_type,
                        "status": "expired",
                        "message": f"{label} expired on {document.expiry_date.isoformat()}.",
                        "severity": "high",
                        "evidence": {"file_name": document.file_name, "expiry_date": document.expiry_date.isoformat()},
                    }
                )
            elif days_to_expiry <= 90:
                window = 60 if days_to_expiry <= 60 else 90
                checks.append(
                    {
                        "document_type": document_type,
                        "status": "expiring_soon",
                        "message": f"{label} expires within {window} days.",
                        "severity": "medium" if window == 60 else "low",
                        "evidence": {
                            "file_name": document.file_name,
                            "expiry_date": document.expiry_date.isoformat(),
                            "days_to_expiry": days_to_expiry,
                        },
                    }
                )

        extracted_name = _normalise(document.extracted_supplier_name)
        if extracted_name and extracted_name != _normalise(supplier_name):
            checks.append(
                {
                    "document_type": document_type,
                    "status": "warning",
                    "message": f"{label} supplier name does not match the profile name.",
                    "severity": "medium",
                    "evidence": {
                        "profile_name": supplier_name,
                        "extracted_supplier_name": document.extracted_supplier_name,
                        "file_name": document.file_name,
                    },
                }
            )

        if not any(check["document_type"] == document_type for check in checks):
            checks.append(
                {
                    "document_type": document_type,
                    "status": "valid",
                    "message": f"{label} appears valid for the current demo checks.",
                    "severity": "none",
                    "evidence": {
                        "file_name": document.file_name,
                        "expiry_date": document.expiry_date.isoformat() if document.expiry_date else None,
                    },
                }
            )

    for document in documents:
        if document.document_type not in REQUIRED_DOCUMENT_TYPES:
            checks.append(
                {
                    "document_type": document.document_type,
                    "status": "valid" if (document.text_content or "").strip() else "warning",
                    "message": f"{DOCUMENT_LABELS.get(document.document_type, 'Other document')} recorded.",
                    "severity": "none" if (document.text_content or "").strip() else "low",
                    "evidence": {"file_name": document.file_name, "required": False},
                }
            )

    return checks
