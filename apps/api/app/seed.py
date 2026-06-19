from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models import PlatformActivity, PublicInformation, Supplier, SupplierDocument


def _doc(
    document_type: str,
    supplier_name: str,
    expires_in_days: int | None,
    text: str | None = None,
    extracted_name: str | None = None,
) -> SupplierDocument:
    expiry_date = None if expires_in_days is None else date.today() + timedelta(days=expires_in_days)
    label = document_type.replace("_", "-")
    return SupplierDocument(
        document_type=document_type,
        file_name=f"{supplier_name.lower().replace(' ', '-')}-{label}.txt",
        storage_uri=f"s3://future-procure-africa-demo/{supplier_name.lower().replace(' ', '-')}/{label}.txt",
        issued_date=date.today() - timedelta(days=180),
        expiry_date=expiry_date,
        text_content=text if text is not None else f"{supplier_name} {document_type.replace('_', ' ')} compliance evidence.",
        extracted_supplier_name=extracted_name or supplier_name,
    )


def seed_demo_data(db: Session) -> None:
    existing_demo_suppliers = (
        db.query(Supplier)
        .filter(
            Supplier.company_name.in_(
                [
                    "Kopano Industrial Supplies",
                    "Moyo Facilities Group",
                    "Naledi Rapid Logistics",
                ]
            )
        )
        .all()
    )
    for supplier in existing_demo_suppliers:
        db.delete(supplier)
    if existing_demo_suppliers:
        db.commit()

    low = Supplier(
        company_name="Kopano Industrial Supplies",
        industry_category="Industrial supplies",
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
        company_name="Moyo Facilities Group",
        industry_category="Facilities management",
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
        company_name="Naledi Rapid Logistics",
        industry_category="Logistics",
        location="Gaborone, Botswana",
        years_in_operation=3,
        profile_completeness=72,
        documents=[
            _doc("company_registration", "Naledi Rapid Logistics", 365),
            _doc("tax_certificate", "Naledi Rapid Logistics", -10, text="Naledi tax evidence"),
            _doc("bbbee_certificate", "Naledi Rapid Logistics", 45),
            _doc("banking_confirmation_letter", "Naledi Rapid Logistics", 30, extracted_name="Naledi Logistics CC"),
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
            notes="Demo adverse flag with a limited public footprint; real implementation would link supporting public evidence.",
        ),
    )

    db.add_all([low, medium, high])
    db.commit()
