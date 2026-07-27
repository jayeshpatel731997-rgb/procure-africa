from datetime import UTC, date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship, synonym

from app.database import Base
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


def utc_now() -> datetime:
    return datetime.now(UTC)


def portable_json():
    return JSON().with_variant(JSONB(), "postgresql")


event_evidence = Table(
    "event_evidence",
    Base.metadata,
    Column("event_id", ForeignKey("supplier_events.id", ondelete="CASCADE"), primary_key=True),
    Column("evidence_id", ForeignKey("evidence.id", ondelete="CASCADE"), primary_key=True),
    Index("ix_event_evidence_evidence_id", "evidence_id"),
)


class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'inactive', 'under_review', 'suspended')",
            name="ck_suppliers_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    country: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default=SupplierStatus.ACTIVE.value)
    location: Mapped[str] = mapped_column(String(120), nullable=False)
    years_in_operation: Mapped[int] = mapped_column(Integer, nullable=False)
    profile_completeness: Mapped[float] = mapped_column(Float, nullable=False)

    company_name = synonym("name")
    industry_category = synonym("category")

    documents: Mapped[list["SupplierDocument"]] = relationship(
        back_populates="supplier", cascade="all, delete-orphan", order_by="SupplierDocument.id"
    )
    platform_activity: Mapped["PlatformActivity"] = relationship(
        back_populates="supplier", uselist=False, cascade="all, delete-orphan"
    )
    public_information: Mapped["PublicInformation"] = relationship(
        back_populates="supplier", uselist=False, cascade="all, delete-orphan"
    )
    risk_reports: Mapped[list["RiskReport"]] = relationship(
        back_populates="supplier", cascade="all, delete-orphan", order_by="RiskReport.created_at.desc()"
    )
    evidence_items: Mapped[list["Evidence"]] = relationship(back_populates="supplier")
    events: Mapped[list["SupplierEvent"]] = relationship(back_populates="supplier")
    assessments: Mapped[list["RiskAssessment"]] = relationship(back_populates="supplier")
    memory_entries: Mapped[list["AgentMemory"]] = relationship(back_populates="supplier")


class SupplierDocument(Base):
    __tablename__ = "supplier_documents"
    __table_args__ = (
        CheckConstraint(
            "processing_status IN ('pending', 'processing', 'completed', 'needs_review', 'failed')",
            name="ck_supplier_documents_processing_status",
        ),
        CheckConstraint(
            "extraction_status IN ('extracted', 'fallback_used', 'failed')",
            name="ck_supplier_documents_extraction_status",
        ),
        Index("ix_supplier_documents_supplier_status", "supplier_id", "processing_status"),
        Index("ix_supplier_documents_expires_at", "expires_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), nullable=False)
    document_type: Mapped[str] = mapped_column(String(80), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    source: Mapped[str] = mapped_column(String(500), nullable=False)
    uploaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, default=utc_now)
    issued_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expires_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_supplier_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    processing_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default=DocumentProcessingStatus.PENDING.value
    )
    extraction_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default=ExtractionStatus.FALLBACK_USED.value
    )

    file_name = synonym("filename")
    storage_uri = synonym("source")
    expiry_date = synonym("expires_at")
    text_content = synonym("extracted_text")

    supplier: Mapped[Supplier] = relationship(back_populates="documents")
    evidence_items: Mapped[list["Evidence"]] = relationship(back_populates="document")


class PlatformActivity(Base):
    __tablename__ = "platform_activity"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), nullable=False, unique=True)
    supplier_rating: Mapped[float] = mapped_column(Float, nullable=False)
    buyer_reviews_count: Mapped[int] = mapped_column(Integer, nullable=False)
    rfq_participation_count: Mapped[int] = mapped_column(Integer, nullable=False)
    response_rate: Mapped[float] = mapped_column(Float, nullable=False)
    awards_count: Mapped[int] = mapped_column(Integer, nullable=False)

    supplier: Mapped[Supplier] = relationship(back_populates="platform_activity")


class PublicInformation(Base):
    __tablename__ = "public_information"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), nullable=False, unique=True)
    website_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    public_news_mentions_count: Mapped[int] = mapped_column(Integer, nullable=False)
    adverse_information_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    supplier: Mapped[Supplier] = relationship(back_populates="public_information")


class RiskReport(Base):
    __tablename__ = "risk_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utc_now)
    risk_score: Mapped[int] = mapped_column(Integer, nullable=False)
    risk_category: Mapped[str] = mapped_column(String(20), nullable=False)
    score_breakdown: Mapped[dict] = mapped_column(portable_json(), nullable=False)
    key_risk_indicators: Mapped[list] = mapped_column(portable_json(), nullable=False)
    positive_factors: Mapped[list] = mapped_column(portable_json(), nullable=False)
    explanation: Mapped[list] = mapped_column(portable_json(), nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    ai_summary: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[list] = mapped_column(portable_json(), nullable=False)

    supplier: Mapped[Supplier] = relationship(back_populates="risk_reports")


class Evidence(Base):
    __tablename__ = "evidence"
    __table_args__ = (
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_evidence_confidence"),
        Index("ix_evidence_supplier_dimension_date", "supplier_id", "risk_dimension", "event_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id", ondelete="RESTRICT"), nullable=False)
    document_id: Mapped[int | None] = mapped_column(
        ForeignKey("supplier_documents.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    source_type: Mapped[str] = mapped_column(String(80), nullable=False)
    source_reference: Mapped[str] = mapped_column(String(500), nullable=False)
    evidence_text: Mapped[str] = mapped_column(Text, nullable=False)
    event_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    risk_dimension: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    supplier: Mapped[Supplier] = relationship(back_populates="evidence_items")
    document: Mapped[SupplierDocument | None] = relationship(back_populates="evidence_items")
    events: Mapped[list["SupplierEvent"]] = relationship(
        secondary=event_evidence, back_populates="evidence"
    )


class SupplierEvent(Base):
    __tablename__ = "supplier_events"
    __table_args__ = (
        CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_supplier_events_severity",
        ),
        CheckConstraint(
            "status IN ('open', 'investigating', 'pending_approval', 'resolved', 'closed')",
            name="ck_supplier_events_status",
        ),
        Index("ix_supplier_events_supplier_status", "supplier_id", "status"),
        Index("ix_supplier_events_severity_detected", "severity", "detected_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id", ondelete="RESTRICT"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default=EventStatus.OPEN.value)

    supplier: Mapped[Supplier] = relationship(back_populates="events")
    evidence: Mapped[list[Evidence]] = relationship(secondary=event_evidence, back_populates="events")
    assessments: Mapped[list["RiskAssessment"]] = relationship(back_populates="event")

    @property
    def evidence_ids(self) -> list[int]:
        return [item.id for item in self.evidence]


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    __table_args__ = (
        CheckConstraint("overall_score >= 0 AND overall_score <= 100", name="ck_risk_assessments_score"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_risk_assessments_confidence"),
        Index("ix_risk_assessments_supplier_created", "supplier_id", "created_at"),
        Index("ix_risk_assessments_event_created", "event_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id", ondelete="RESTRICT"), nullable=False)
    event_id: Mapped[int] = mapped_column(ForeignKey("supplier_events.id", ondelete="RESTRICT"), nullable=False)
    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)
    dimension_scores: Mapped[dict] = mapped_column(portable_json(), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    supplier: Mapped[Supplier] = relationship(back_populates="assessments")
    event: Mapped[SupplierEvent] = relationship(back_populates="assessments")
    recommendations: Mapped[list["Recommendation"]] = relationship(back_populates="assessment")


class Recommendation(Base):
    __tablename__ = "recommendations"
    __table_args__ = (
        CheckConstraint(
            "urgency IN ('low', 'medium', 'high', 'immediate')",
            name="ck_recommendations_urgency",
        ),
        CheckConstraint(
            "status IN ('proposed', 'pending_approval', 'approved', 'rejected', "
            "'more_evidence_requested', 'executed', 'closed')",
            name="ck_recommendations_status",
        ),
        Index("ix_recommendations_status_approval", "status", "requires_approval"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    assessment_id: Mapped[int] = mapped_column(
        ForeignKey("risk_assessments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    urgency: Mapped[str] = mapped_column(String(20), nullable=False)
    requires_approval: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default=RecommendationStatus.PROPOSED.value)

    assessment: Mapped[RiskAssessment] = relationship(back_populates="recommendations")
    approvals: Mapped[list["Approval"]] = relationship(back_populates="recommendation")
    outcome: Mapped["Outcome | None"] = relationship(back_populates="recommendation", uselist=False)


class Approval(Base):
    __tablename__ = "approvals"
    __table_args__ = (
        CheckConstraint(
            "decision IN ('approved', 'rejected', 'more_evidence_requested')",
            name="ck_approvals_decision",
        ),
        Index("ix_approvals_recommendation_decided", "recommendation_id", "decided_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recommendation_id: Mapped[int] = mapped_column(
        ForeignKey("recommendations.id", ondelete="RESTRICT"), nullable=False
    )
    approver: Mapped[str] = mapped_column(String(255), nullable=False)
    decision: Mapped[str] = mapped_column(String(40), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    recommendation: Mapped[Recommendation] = relationship(back_populates="approvals")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (
        CheckConstraint(
            "actor_type IN ('user', 'agent', 'system', 'integration')",
            name="ck_audit_logs_actor_type",
        ),
        Index("ix_audit_logs_entity_timestamp", "entity_type", "entity_id", "timestamp"),
        Index("ix_audit_logs_actor_timestamp", "actor_type", "actor_id", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor_type: Mapped[str] = mapped_column(String(20), nullable=False, default=ActorType.SYSTEM.value)
    actor_id: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), nullable=False)
    input_summary: Mapped[dict | None] = mapped_column(portable_json(), nullable=True)
    output_summary: Mapped[dict | None] = mapped_column(portable_json(), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class Outcome(Base):
    __tablename__ = "outcomes"
    __table_args__ = (Index("ix_outcomes_success_measured", "success_flag", "measured_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    recommendation_id: Mapped[int] = mapped_column(
        ForeignKey("recommendations.id", ondelete="RESTRICT"), nullable=False, unique=True
    )
    result: Mapped[str] = mapped_column(Text, nullable=False)
    success_flag: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    recommendation: Mapped[Recommendation] = relationship(back_populates="outcome")


class AgentMemory(Base):
    __tablename__ = "agent_memory"
    __table_args__ = (
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_agent_memory_confidence"),
        Index("ix_agent_memory_supplier_type_updated", "supplier_id", "memory_type", "updated_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id", ondelete="RESTRICT"), nullable=False)
    memory_type: Mapped[str] = mapped_column(String(80), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    source_entity: Mapped[str] = mapped_column(String(160), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    supplier: Mapped[Supplier] = relationship(back_populates="memory_entries")
