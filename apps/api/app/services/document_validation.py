from datetime import date
from typing import Any

from app.models import SupplierDocument
from app.services.document_evidence import evidence_snippet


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

STATUS_PRIORITY = {
    "missing": 6,
    "expired": 5,
    "warning": 4,
    "expiring_soon": 3,
    "valid": 2,
    "not_provided": 1,
}


def _normalise(value: str | None) -> str:
    return " ".join((value or "").lower().replace("-", " ").split())


def _linked_evidence(document: SupplierDocument | None):
    if not document:
        return None
    return next(
        (item for item in document.evidence_items if item.source_type == "supplier_document"),
        None,
    )


def _finding(
    *,
    document_type: str,
    status: str,
    title: str,
    explanation: str,
    severity: str,
    recommended_action: str,
    document: SupplierDocument | None,
    evidence: dict[str, Any],
) -> dict[str, Any]:
    linked = _linked_evidence(document)
    return {
        "document_type": document_type,
        "status": status,
        "message": explanation,
        "severity": severity,
        "evidence": evidence,
        "finding_title": title,
        "explanation": explanation,
        "evidence_source": (
            linked.source_reference
            if linked
            else document.source
            if document
            else "policy:required_supplier_documents"
        ),
        "extracted_text_snippet": evidence_snippet(document.extracted_text if document else None),
        "recommended_action": recommended_action,
        "document_id": document.id if document else None,
        "evidence_id": linked.id if linked else None,
    }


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
        label = DOCUMENT_LABELS[document_type]

        if not document:
            explanation = f"{label} is missing."
            checks.append(
                _finding(
                    document_type=document_type,
                    status="missing",
                    title=f"Missing {label.lower()}",
                    explanation=explanation,
                    severity="high",
                    recommended_action=f"Upload a current {label.lower()} before supplier approval or award.",
                    document=None,
                    evidence={"required": True},
                )
            )
            continue

        text = (document.extracted_text or "").strip()
        if not text:
            explanation = f"{label} has no readable extracted text."
            checks.append(
                _finding(
                    document_type=document_type,
                    status="warning",
                    title=f"Unreadable {label.lower()}",
                    explanation=explanation,
                    severity="medium",
                    recommended_action="Request a text-readable replacement or complete manual document review.",
                    document=document,
                    evidence={"file_name": document.filename, "check": "empty_text"},
                )
            )

        if document.expires_at:
            days_to_expiry = (document.expires_at - current_date).days
            if days_to_expiry < 0:
                explanation = f"{label} expired on {document.expires_at.isoformat()}."
                checks.append(
                    _finding(
                        document_type=document_type,
                        status="expired",
                        title=f"Expired {label.lower()}",
                        explanation=explanation,
                        severity="high",
                        recommended_action=f"Upload renewed {label.lower()} evidence before supplier approval or award.",
                        document=document,
                        evidence={
                            "file_name": document.filename,
                            "expiry_date": document.expires_at.isoformat(),
                        },
                    )
                )
            elif days_to_expiry <= 90:
                window = 60 if days_to_expiry <= 60 else 90
                explanation = f"{label} expires within {window} days."
                checks.append(
                    _finding(
                        document_type=document_type,
                        status="expiring_soon",
                        title=f"{label} expiring soon",
                        explanation=explanation,
                        severity="medium" if window == 60 else "low",
                        recommended_action=f"Request renewal evidence before {document.expires_at.isoformat()}.",
                        document=document,
                        evidence={
                            "file_name": document.filename,
                            "expiry_date": document.expires_at.isoformat(),
                            "days_to_expiry": days_to_expiry,
                        },
                    )
                )

        extracted_name = _normalise(document.extracted_supplier_name)
        if extracted_name and extracted_name != _normalise(supplier_name):
            explanation = f"{label} supplier name does not match the profile name."
            checks.append(
                _finding(
                    document_type=document_type,
                    status="warning",
                    title=f"Supplier name mismatch on {label.lower()}",
                    explanation=explanation,
                    severity="medium",
                    recommended_action="Verify supplier identity and request corrected evidence before approval.",
                    document=document,
                    evidence={
                        "profile_name": supplier_name,
                        "extracted_supplier_name": document.extracted_supplier_name,
                        "file_name": document.filename,
                    },
                )
            )

        if not any(check["document_type"] == document_type for check in checks):
            explanation = f"{label} appears valid for the current demo checks."
            checks.append(
                _finding(
                    document_type=document_type,
                    status="valid",
                    title=f"{label} validated",
                    explanation=explanation,
                    severity="none",
                    recommended_action="No document-specific action is required.",
                    document=document,
                    evidence={
                        "file_name": document.filename,
                        "expiry_date": document.expires_at.isoformat() if document.expires_at else None,
                    },
                )
            )

    for document in documents:
        if document.document_type not in REQUIRED_DOCUMENT_TYPES:
            has_text = bool((document.extracted_text or "").strip())
            label = DOCUMENT_LABELS.get(document.document_type, "Other document")
            explanation = f"{label} recorded."
            checks.append(
                _finding(
                    document_type=document.document_type,
                    status="valid" if has_text else "warning",
                    title=f"{label} recorded" if has_text else f"Unreadable {label.lower()}",
                    explanation=explanation,
                    severity="none" if has_text else "low",
                    recommended_action=(
                        "No document-specific action is required."
                        if has_text
                        else "Review the original document manually or request a text-readable replacement."
                    ),
                    document=document,
                    evidence={"file_name": document.filename, "required": False},
                )
            )

    return checks


def document_statuses(
    documents: list[SupplierDocument],
    supplier_name: str,
    today: date | None = None,
) -> list[dict[str, Any]]:
    checks = validate_documents(documents, supplier_name, today=today)
    documents_by_type = {document.document_type: document for document in documents}
    statuses: list[dict[str, Any]] = []

    for document_type, label in DOCUMENT_LABELS.items():
        document = documents_by_type.get(document_type)
        findings = [check for check in checks if check["document_type"] == document_type]
        if not document and document_type == "other_compliance_document":
            statuses.append(
                {
                    "document_type": document_type,
                    "label": label,
                    "status": "not_provided",
                    "severity": "none",
                    "filename": None,
                    "expires_at": None,
                    "extraction_status": None,
                    "evidence_snippet": None,
                    "findings": [],
                }
            )
            continue

        overall = max(findings, key=lambda item: STATUS_PRIORITY[item["status"]])
        statuses.append(
            {
                "document_type": document_type,
                "label": label,
                "status": overall["status"],
                "severity": overall["severity"],
                "filename": document.filename if document else None,
                "expires_at": document.expires_at if document else None,
                "extraction_status": document.extraction_status if document else None,
                "evidence_snippet": evidence_snippet(document.extracted_text if document else None),
                "findings": findings,
            }
        )
    return statuses
