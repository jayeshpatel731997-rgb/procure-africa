from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    ActorType,
    ApprovalDecision,
    DocumentProcessingStatus,
    ExtractionStatus,
    EventSeverity,
    EventStatus,
    RecommendationStatus,
    RecommendationUrgency,
    SupplierStatus,
)


class ORMReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SupplierV2Read(ORMReadModel):
    id: int
    name: str
    country: str
    category: str
    status: SupplierStatus


class SupplierDocumentV2Read(ORMReadModel):
    id: int
    supplier_id: int
    document_type: str
    filename: str
    source: str
    uploaded_at: datetime | None
    expires_at: date | None
    extracted_text: str | None
    processing_status: DocumentProcessingStatus
    extraction_status: ExtractionStatus


class EvidenceRead(ORMReadModel):
    id: int
    supplier_id: int
    document_id: int | None
    source_type: str
    source_reference: str
    evidence_text: str
    event_date: datetime | None
    confidence: float = Field(ge=0, le=1)
    risk_dimension: str
    created_at: datetime


class SupplierEventRead(ORMReadModel):
    id: int
    supplier_id: int
    event_type: str
    severity: EventSeverity
    detected_at: datetime
    evidence_ids: list[int]
    status: EventStatus


class RiskAssessmentRead(ORMReadModel):
    id: int
    supplier_id: int
    event_id: int
    overall_score: int = Field(ge=0, le=100)
    dimension_scores: dict[str, int]
    explanation: str
    confidence: float = Field(ge=0, le=1)
    model_name: str
    created_at: datetime


class RecommendationRead(ORMReadModel):
    id: int
    assessment_id: int
    recommended_action: str
    rationale: str
    urgency: RecommendationUrgency
    requires_approval: bool
    status: RecommendationStatus


class ApprovalRead(ORMReadModel):
    id: int
    recommendation_id: int
    approver: str
    decision: ApprovalDecision
    comment: str | None
    decided_at: datetime


class AuditLogRead(ORMReadModel):
    id: int
    actor_type: ActorType
    actor_id: str
    action: str
    entity_type: str
    entity_id: str
    input_summary: dict[str, Any] | None
    output_summary: dict[str, Any] | None
    timestamp: datetime


class OutcomeRead(ORMReadModel):
    id: int
    recommendation_id: int
    result: str
    success_flag: bool | None
    notes: str | None
    measured_at: datetime


class AgentMemoryRead(ORMReadModel):
    id: int
    supplier_id: int
    memory_type: str
    content: str
    source_entity: str
    confidence: float = Field(ge=0, le=1)
    created_at: datetime
    updated_at: datetime
