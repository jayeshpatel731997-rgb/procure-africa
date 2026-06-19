from datetime import UTC, date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    industry_category: Mapped[str] = mapped_column(String(120), nullable=False)
    location: Mapped[str] = mapped_column(String(120), nullable=False)
    years_in_operation: Mapped[int] = mapped_column(Integer, nullable=False)
    profile_completeness: Mapped[float] = mapped_column(Float, nullable=False)

    documents: Mapped[list["SupplierDocument"]] = relationship(
        back_populates="supplier", cascade="all, delete-orphan"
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


class SupplierDocument(Base):
    __tablename__ = "supplier_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    supplier_id: Mapped[int] = mapped_column(ForeignKey("suppliers.id"), nullable=False)
    document_type: Mapped[str] = mapped_column(String(80), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_uri: Mapped[str] = mapped_column(String(500), nullable=False)
    issued_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    text_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_supplier_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    supplier: Mapped[Supplier] = relationship(back_populates="documents")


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
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=lambda: datetime.now(UTC))
    risk_score: Mapped[int] = mapped_column(Integer, nullable=False)
    risk_category: Mapped[str] = mapped_column(String(20), nullable=False)
    score_breakdown: Mapped[dict] = mapped_column(JSON, nullable=False)
    key_risk_indicators: Mapped[list] = mapped_column(JSON, nullable=False)
    positive_factors: Mapped[list] = mapped_column(JSON, nullable=False)
    explanation: Mapped[list] = mapped_column(JSON, nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    ai_summary: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[list] = mapped_column(JSON, nullable=False)

    supplier: Mapped[Supplier] = relationship(back_populates="risk_reports")
