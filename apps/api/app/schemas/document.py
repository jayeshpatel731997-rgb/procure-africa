from datetime import date
from typing import Any

from pydantic import BaseModel

from app.schemas.supplier import SupplierDocumentRead


class DocumentFindingRead(BaseModel):
    document_type: str
    status: str
    severity: str
    finding_title: str
    explanation: str
    evidence_source: str
    extracted_text_snippet: str | None
    recommended_action: str
    document_id: int | None
    evidence_id: int | None
    evidence: dict[str, Any]


class DocumentStatusRead(BaseModel):
    document_type: str
    label: str
    status: str
    severity: str
    filename: str | None
    expires_at: date | None
    extraction_status: str | None
    evidence_snippet: str | None
    findings: list[DocumentFindingRead]


class DocumentIntakeRead(BaseModel):
    document: SupplierDocumentRead
    evidence_id: int | None
    extraction_message: str
