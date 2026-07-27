from datetime import date, datetime
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class SupplierDocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    document_type: str
    file_name: str = Field(validation_alias=AliasChoices("filename", "file_name"))
    storage_uri: str = Field(validation_alias=AliasChoices("source", "storage_uri"))
    issued_date: date | None
    expiry_date: date | None = Field(validation_alias=AliasChoices("expires_at", "expiry_date"))
    text_content: str | None = Field(validation_alias=AliasChoices("extracted_text", "text_content"))
    extracted_supplier_name: str | None
    processing_status: str | None = None
    extraction_status: str | None = None


class PlatformActivityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    supplier_rating: float
    buyer_reviews_count: int
    rfq_participation_count: int
    response_rate: float
    awards_count: int


class PublicInformationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    website_url: str | None
    linkedin_url: str | None
    public_news_mentions_count: int
    adverse_information_flag: bool
    notes: str | None


class SupplierSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    company_name: str = Field(validation_alias=AliasChoices("name", "company_name"))
    industry_category: str = Field(validation_alias=AliasChoices("category", "industry_category"))
    location: str
    years_in_operation: int
    profile_completeness: float
    latest_risk_score: int | None = None
    latest_risk_category: str | None = None


class SupplierDetail(SupplierSummary):
    documents: list[SupplierDocumentRead]
    platform_activity: PlatformActivityRead
    public_information: PublicInformationRead


class DocumentCheck(BaseModel):
    document_type: str
    status: str
    message: str
    severity: str
    evidence: dict[str, Any]


class RiskReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    supplier_id: int
    created_at: datetime
    risk_score: int
    risk_category: str
    score_breakdown: dict[str, int]
    key_risk_indicators: list[str]
    positive_factors: list[str]
    explanation: list[str]
    recommendation: str
    ai_summary: str
    evidence: list[dict[str, Any]]
