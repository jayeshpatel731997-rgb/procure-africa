from datetime import UTC, date, datetime, timedelta

from sqlalchemy.orm import Session, selectinload

from app.models import PlatformActivity, PublicInformation, Supplier, SupplierDocument
from app.models.enums import DocumentProcessingStatus, ExtractionStatus, SupplierStatus
from app.services.document_evidence import ensure_supplier_document_evidence


def _doc(
    document_type: str,
    supplier_name: str,
    expires_in_days: int | None,
    text: str | None = None,
    extracted_name: str | None = None,
) -> SupplierDocument:
    expires_at = None if expires_in_days is None else date.today() + timedelta(days=expires_in_days)
    label = document_type.replace("_", "-")
    extracted_text = (
        text if text is not None else f"{supplier_name} {document_type.replace('_', ' ')} compliance evidence."
    )
    return SupplierDocument(
        document_type=document_type,
        filename=f"{supplier_name.lower().replace(' ', '-')}-{label}.txt",
        source=f"s3://future-procure-africa-demo/{supplier_name.lower().replace(' ', '-')}/{label}.txt",
        uploaded_at=datetime.now(UTC),
        issued_date=date.today() - timedelta(days=180),
        expires_at=expires_at,
        extracted_text=extracted_text,
        extracted_supplier_name=extracted_name or supplier_name,
        processing_status=(
            DocumentProcessingStatus.COMPLETED.value
            if extracted_text.strip()
            else DocumentProcessingStatus.NEEDS_REVIEW.value
        ),
        extraction_status=(
            ExtractionStatus.EXTRACTED.value
            if extracted_text.strip()
            else ExtractionStatus.FALLBACK_USED.value
        ),
    )


def _demo_suppliers() -> list[Supplier]:
    low = Supplier(
        name="Kopano Industrial Supplies",
        country="South Africa",
        category="Industrial supplies",
        status=SupplierStatus.ACTIVE.value,
        location="Johannesburg, South Africa",
        years_in_operation=12,
        profile_completeness=88,
        documents=[
            _doc("company_registration", "Kopano Industrial Supplies", 500),
            _doc("tax_certificate", "Kopano Industrial Supplies", 85),
            _doc("bbbee_certificate", "Kopano Industrial Supplies", 180),
            _doc("banking_confirmation_letter", "Kopano Industrial Supplies", 365),
            _doc("insurance_certificate", "Kopano Industrial Supplies", 210),
            _doc("other_compliance_document", "Kopano Industrial Supplies", None),
        ],
        platform_activity=PlatformActivity(
            supplier_rating=4.7,
            buyer_reviews_count=18,
            rfq_participation_count=44,
            response_rate=92,
            awards_count=9,
        ),
        public_information=PublicInformation(
            website_url="https://example.com/kopano",
            linkedin_url="https://linkedin.com/company/kopano-industrial-supplies",
            public_news_mentions_count=0,
            adverse_information_flag=False,
            notes="Demo public profile shows normal trading footprint.",
        ),
    )

    medium = Supplier(
        name="Moyo Facilities Group",
        country="South Africa",
        category="Facilities management",
        status=SupplierStatus.ACTIVE.value,
        location="Durban, South Africa",
        years_in_operation=4,
        profile_completeness=82,
        documents=[
            _doc("company_registration", "Moyo Facilities Group", 420),
            _doc("tax_certificate", "Moyo Facilities Group", 45),
            _doc("bbbee_certificate", "Moyo Facilities Group", 80),
            _doc("banking_confirmation_letter", "Moyo Facilities Group", 365),
            _doc("insurance_certificate", "Moyo Facilities Group", 130, text=""),
        ],
        platform_activity=PlatformActivity(
            supplier_rating=3.6,
            buyer_reviews_count=1,
            rfq_participation_count=2,
            response_rate=68,
            awards_count=0,
        ),
        public_information=PublicInformation(
            website_url=None,
            linkedin_url="https://linkedin.com/company/moyo-facilities-group",
            public_news_mentions_count=1,
            adverse_information_flag=False,
            notes="Demo data has limited website evidence but no adverse flag.",
        ),
    )

    high = Supplier(
        name="Naledi Rapid Logistics",
        country="Botswana",
        category="Logistics",
        status=SupplierStatus.ACTIVE.value,
        location="Gaborone, Botswana",
        years_in_operation=3,
        profile_completeness=72,
        documents=[
            _doc("company_registration", "Naledi Rapid Logistics", 365),
            _doc("tax_certificate", "Naledi Rapid Logistics", -10, text="Naledi tax evidence"),
            _doc("bbbee_certificate", "Naledi Rapid Logistics", 45),
            _doc(
                "banking_confirmation_letter",
                "Naledi Rapid Logistics",
                30,
                extracted_name="Naledi Logistics CC",
            ),
        ],
        platform_activity=PlatformActivity(
            supplier_rating=3.2,
            buyer_reviews_count=2,
            rfq_participation_count=4,
            response_rate=64,
            awards_count=1,
        ),
        public_information=PublicInformation(
            website_url="https://example.com/naledi-rapid-logistics",
            linkedin_url=None,
            public_news_mentions_count=0,
            adverse_information_flag=True,
            notes=(
                "Demo adverse flag with a limited public footprint; real implementation would link "
                "supporting public evidence."
            ),
        ),
    )
    return [low, medium, high]


def seed_demo_data(db: Session) -> None:
    demo_suppliers = _demo_suppliers()
    demo_names = [supplier.name for supplier in demo_suppliers]
    existing_names = {
        name
        for (name,) in db.query(Supplier.name).filter(Supplier.name.in_(demo_names)).all()
    }
    missing_suppliers = [supplier for supplier in demo_suppliers if supplier.name not in existing_names]
    if missing_suppliers:
        db.add_all(missing_suppliers)
        db.flush()

    persisted_suppliers = (
        db.query(Supplier)
        .options(selectinload(Supplier.documents).selectinload(SupplierDocument.evidence_items))
        .filter(Supplier.name.in_(demo_names))
        .all()
    )
    evidence_created = False
    for supplier in persisted_suppliers:
        evidence_created = bool(ensure_supplier_document_evidence(db, supplier)) or evidence_created

    if missing_suppliers or evidence_created:
        db.commit()
