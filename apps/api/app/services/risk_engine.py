from datetime import date
from typing import Any

from app.models import RiskReport, Supplier
from app.services.ai_summary import AISummaryProvider, get_summary_provider
from app.services.document_validation import validate_documents


def risk_category(score: int) -> str:
    if score <= 33:
        return "Low"
    if score <= 66:
        return "Medium"
    return "High"


def recommendation_for(category: str, indicators: list[str]) -> str:
    if category == "High":
        return "Escalate for manual due diligence before shortlisting or award."
    if any("expired" in indicator.lower() or "missing" in indicator.lower() for indicator in indicators):
        return "Request updated supplier evidence before award."
    if category == "Medium":
        return "Proceed with caution and resolve highlighted checks before contracting."
    return "Proceed with standard procurement review."


def run_risk_assessment(
    supplier: Supplier,
    today: date | None = None,
    summary_provider: AISummaryProvider | None = None,
) -> RiskReport:
    document_checks = validate_documents(supplier.documents, supplier.company_name, today=today)
    platform = supplier.platform_activity
    public = supplier.public_information

    breakdown = {"documents": 0, "profile": 0, "platform": 0, "public_info": 0}
    indicators: list[str] = []
    positives: list[str] = []
    explanation: list[str] = []
    evidence: list[dict[str, Any]] = []

    for check in document_checks:
        status = check["status"]
        severity = check["severity"]
        points = 0
        if status == "missing":
            points = 14
        elif status == "expired":
            points = 12
        elif status == "expiring_soon":
            points = 7 if severity == "medium" else 5
        elif status == "warning":
            points = 6 if severity == "medium" else 3

        breakdown["documents"] += points
        evidence.append({"source": "document", **check})

        if status != "valid":
            indicators.append(check["message"])
            explanation.append(f"Document check: {check['message']} (+{points})")

    valid_required = [check for check in document_checks if check["status"] == "valid" and check["document_type"] != "other_compliance_document"]
    if len(valid_required) == 5:
        positives.append("All required compliance documents passed the demo validation checks.")

    if supplier.profile_completeness < 70:
        breakdown["profile"] += 8
        indicators.append("Supplier profile is materially incomplete.")
        explanation.append("Profile completeness is below 70%. (+8)")
    elif supplier.profile_completeness < 90:
        breakdown["profile"] += 3
        indicators.append("Supplier profile has moderate completeness gaps.")
        explanation.append("Profile completeness is below 90%. (+3)")
    else:
        positives.append("Supplier profile is highly complete.")

    if supplier.years_in_operation < 2:
        breakdown["profile"] += 8
        indicators.append("Supplier has less than two years of operating history.")
        explanation.append("Limited years in operation increases onboarding risk. (+8)")
    elif supplier.years_in_operation < 5:
        breakdown["profile"] += 3
        explanation.append("Supplier has a moderate operating history. (+3)")
    else:
        positives.append("Supplier has an established operating history.")

    if platform.supplier_rating < 3:
        breakdown["platform"] += 10
        indicators.append("Supplier platform rating is below 3.0.")
        explanation.append("Low buyer rating is a platform activity risk. (+10)")
    elif platform.supplier_rating < 3.8:
        breakdown["platform"] += 5
        indicators.append("Supplier platform rating is moderate.")
        explanation.append("Moderate buyer rating adds review risk. (+5)")
    else:
        positives.append("Supplier has a strong platform rating.")

    if platform.response_rate < 50:
        breakdown["platform"] += 10
        indicators.append("Supplier response rate is below 50%.")
        explanation.append("Low response rate may slow procurement cycles. (+10)")
    elif platform.response_rate < 75:
        breakdown["platform"] += 5
        indicators.append("Supplier response rate is below 75%.")
        explanation.append("Moderate response rate adds delivery-process risk. (+5)")
    else:
        positives.append("Supplier has a strong RFQ response rate.")

    if platform.buyer_reviews_count < 2:
        breakdown["platform"] += 4
        indicators.append("Supplier has limited buyer review history.")
        explanation.append("Few buyer reviews reduce confidence in platform evidence. (+4)")
    if platform.rfq_participation_count < 3:
        breakdown["platform"] += 4
        indicators.append("Supplier has limited RFQ participation history.")
        explanation.append("Limited RFQ activity reduces platform signal strength. (+4)")
    if platform.awards_count == 0:
        breakdown["platform"] += 4
        indicators.append("Supplier has no recorded award history.")
        explanation.append("No award history adds procurement confidence risk. (+4)")
    elif platform.awards_count >= 5:
        positives.append("Supplier has repeat award history on the platform.")

    missing_public_channels = 0
    if not public.website_url:
        missing_public_channels += 1
        breakdown["public_info"] += 5
        indicators.append("No company website is recorded.")
        explanation.append("Missing website limits public verification. (+5)")
    else:
        positives.append("Company website is available for buyer review.")

    if not public.linkedin_url:
        missing_public_channels += 1
        breakdown["public_info"] += 3
        indicators.append("No LinkedIn presence is recorded.")
        explanation.append("Missing LinkedIn page limits online presence checks. (+3)")

    if public.public_news_mentions_count == 0:
        breakdown["public_info"] += 2
        explanation.append("No public news mentions were found in demo data. (+2)")
    elif public.public_news_mentions_count >= 3:
        positives.append("Supplier has multiple public information references.")

    if missing_public_channels >= 2 and public.public_news_mentions_count == 0:
        breakdown["public_info"] += 5
        indicators.append("Supplier has limited online presence.")
        explanation.append("No website, LinkedIn, or news references creates a limited online presence warning. (+5)")

    if public.adverse_information_flag:
        breakdown["public_info"] += 20
        indicators.append("Adverse public information flag is present.")
        explanation.append("Adverse public information requires manual review. (+20)")
    else:
        positives.append("No adverse public information flag is present in demo data.")

    for source, value in breakdown.items():
        evidence.append({"source": source, "points": value})

    score = min(100, sum(breakdown.values()))
    category = risk_category(score)
    recommendation = recommendation_for(category, indicators)
    findings = {
        "supplier_name": supplier.company_name,
        "risk_score": score,
        "risk_category": category,
        "score_breakdown": breakdown,
        "key_risk_indicators": indicators,
        "positive_factors": positives,
        "explanation": explanation,
        "recommendation": recommendation,
    }
    provider = summary_provider or get_summary_provider()
    ai_summary = provider.summarize(findings)

    return RiskReport(
        supplier_id=supplier.id,
        risk_score=score,
        risk_category=category,
        score_breakdown=breakdown,
        key_risk_indicators=indicators,
        positive_factors=positives,
        explanation=explanation,
        recommendation=recommendation,
        ai_summary=ai_summary,
        evidence=evidence,
    )
