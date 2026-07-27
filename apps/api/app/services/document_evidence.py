from sqlalchemy.orm import Session

from app.models import Evidence, Supplier, SupplierDocument


DOCUMENT_RISK_DIMENSIONS = {
    "company_registration": "compliance",
    "tax_certificate": "compliance",
    "bbbee_certificate": "compliance",
    "banking_confirmation_letter": "financial",
    "insurance_certificate": "compliance",
    "other_compliance_document": "compliance",
}


def evidence_snippet(text: str | None, limit: int = 280) -> str | None:
    normalized = " ".join((text or "").split())
    if not normalized:
        return None
    return normalized if len(normalized) <= limit else f"{normalized[: limit - 1].rstrip()}…"


def add_document_evidence(document: SupplierDocument, supplier_id: int) -> Evidence | None:
    if not (document.extracted_text or "").strip():
        return None
    evidence = Evidence(
        supplier_id=supplier_id,
        document=document,
        source_type="supplier_document",
        source_reference=document.source,
        evidence_text=document.extracted_text,
        confidence=0.95,
        risk_dimension=DOCUMENT_RISK_DIMENSIONS.get(document.document_type, "compliance"),
    )
    return evidence


def ensure_supplier_document_evidence(db: Session, supplier: Supplier) -> list[Evidence]:
    created: list[Evidence] = []
    for document in supplier.documents:
        has_document_evidence = any(
            item.source_type == "supplier_document" for item in document.evidence_items
        )
        if not has_document_evidence:
            evidence = add_document_evidence(document, supplier.id)
            if evidence:
                db.add(evidence)
                created.append(evidence)
    if created:
        db.flush()
    return created
