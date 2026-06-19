from datetime import date

from app.models import PlatformActivity, PublicInformation, Supplier, SupplierDocument
from app.services.ai_summary import DeterministicSummaryProvider
from app.services.risk_engine import run_risk_assessment


def make_doc(document_type: str, expiry_date: date, supplier_name: str = "Demo Supplier", text: str = "Readable"):
    return SupplierDocument(
        document_type=document_type,
        file_name=f"{document_type}.txt",
        storage_uri=f"s3://demo/{document_type}.txt",
        expiry_date=expiry_date,
        text_content=text,
        extracted_supplier_name=supplier_name,
    )


def supplier_fixture(
    name: str,
    docs: list[SupplierDocument],
    rating: float,
    reviews: int,
    rfqs: int,
    response_rate: float,
    awards: int,
    website: str | None,
    linkedin: str | None,
    news: int,
    adverse: bool,
    years: int,
    completeness: float,
):
    return Supplier(
        id=1,
        company_name=name,
        industry_category="Demo",
        location="Cape Town",
        years_in_operation=years,
        profile_completeness=completeness,
        documents=docs,
        platform_activity=PlatformActivity(
            supplier_rating=rating,
            buyer_reviews_count=reviews,
            rfq_participation_count=rfqs,
            response_rate=response_rate,
            awards_count=awards,
        ),
        public_information=PublicInformation(
            website_url=website,
            linkedin_url=linkedin,
            public_news_mentions_count=news,
            adverse_information_flag=adverse,
            notes=None,
        ),
    )


def complete_docs(name: str = "Demo Supplier"):
    future = date(2027, 6, 19)
    return [
        make_doc("company_registration", future, name),
        make_doc("tax_certificate", future, name),
        make_doc("bbbee_certificate", future, name),
        make_doc("banking_confirmation_letter", future, name),
        make_doc("insurance_certificate", future, name),
    ]


def test_low_risk_supplier_example_scores_low():
    supplier = supplier_fixture(
        "Demo Supplier",
        complete_docs(),
        rating=4.8,
        reviews=12,
        rfqs=20,
        response_rate=93,
        awards=8,
        website="https://example.com",
        linkedin="https://linkedin.com/company/demo",
        news=4,
        adverse=False,
        years=10,
        completeness=97,
    )
    report = run_risk_assessment(supplier, today=date(2026, 6, 19), summary_provider=DeterministicSummaryProvider())
    assert report.risk_category == "Low"
    assert report.risk_score <= 33


def test_medium_risk_supplier_example_scores_medium():
    docs = complete_docs("Demo Supplier")
    docs[1].expiry_date = date(2026, 7, 10)
    docs[4].text_content = ""
    supplier = supplier_fixture(
        "Demo Supplier",
        docs,
        rating=3.6,
        reviews=4,
        rfqs=8,
        response_rate=68,
        awards=2,
        website=None,
        linkedin="https://linkedin.com/company/demo",
        news=1,
        adverse=False,
        years=4,
        completeness=82,
    )
    report = run_risk_assessment(supplier, today=date(2026, 6, 19), summary_provider=DeterministicSummaryProvider())
    assert report.risk_category == "Medium"
    assert 34 <= report.risk_score <= 66


def test_high_risk_supplier_example_scores_high():
    docs = [
        make_doc("company_registration", date(2026, 5, 1), "Demo Supplier"),
        make_doc("tax_certificate", date(2026, 5, 15), "Demo Supplier"),
        make_doc("banking_confirmation_letter", date(2026, 7, 10), "Wrong Name"),
    ]
    supplier = supplier_fixture(
        "Demo Supplier",
        docs,
        rating=2.1,
        reviews=1,
        rfqs=1,
        response_rate=40,
        awards=0,
        website=None,
        linkedin=None,
        news=0,
        adverse=True,
        years=1,
        completeness=55,
    )
    report = run_risk_assessment(supplier, today=date(2026, 6, 19), summary_provider=DeterministicSummaryProvider())
    assert report.risk_category == "High"
    assert report.risk_score >= 67
    assert any("Adverse public information" in indicator for indicator in report.key_risk_indicators)


def test_fallback_ai_summary_uses_only_structured_findings():
    supplier = supplier_fixture(
        "Demo Supplier",
        complete_docs(),
        rating=4.8,
        reviews=12,
        rfqs=20,
        response_rate=93,
        awards=8,
        website="https://example.com",
        linkedin="https://linkedin.com/company/demo",
        news=4,
        adverse=False,
        years=10,
        completeness=97,
    )
    report = run_risk_assessment(supplier, today=date(2026, 6, 19), summary_provider=DeterministicSummaryProvider())
    assert "Demo Supplier" in report.ai_summary
    assert f"{report.risk_score}/100" in report.ai_summary
    assert "sanctions" not in report.ai_summary.lower()
