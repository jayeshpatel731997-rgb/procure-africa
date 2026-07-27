import re
from datetime import UTC, datetime
from typing import Any

from app.models import RiskReport, Supplier


EXPORT_DISCLAIMER = (
    "This report is decision support based on available demo evidence. It does not approve, reject, "
    "or verify the legal status of a supplier."
)


def export_filename(supplier_name: str, extension: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", supplier_name.lower()).strip("-") or "supplier"
    return f"{slug}-risk-report.{extension}"


def build_report_export(
    supplier: Supplier,
    report: RiskReport,
    statuses: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "export_version": "phase-2-v1",
        "generated_at": datetime.now(UTC),
        "supplier": {
            "id": supplier.id,
            "name": supplier.name,
            "country": supplier.country,
            "category": supplier.category,
            "status": supplier.status,
        },
        "risk_report": {
            "id": report.id,
            "created_at": report.created_at,
            "risk_score": report.risk_score,
            "risk_category": report.risk_category,
            "score_breakdown": report.score_breakdown,
            "key_risk_indicators": report.key_risk_indicators,
            "positive_factors": report.positive_factors,
            "explanation": report.explanation,
            "recommendation": report.recommendation,
            "ai_summary": report.ai_summary,
            "evidence": report.evidence,
        },
        "document_statuses": statuses,
        "disclaimer": EXPORT_DISCLAIMER,
    }


def build_markdown_export(payload: dict[str, Any]) -> str:
    supplier = payload["supplier"]
    report = payload["risk_report"]
    lines = [
        f"# Supplier Risk Report: {supplier['name']}",
        "",
        f"- Supplier ID: {supplier['id']}",
        f"- Country: {supplier['country']}",
        f"- Category: {supplier['category']}",
        f"- Report ID: {report['id']}",
        f"- Risk: {report['risk_category']} ({report['risk_score']}/100)",
        "",
        "## Grounded Summary",
        "",
        report["ai_summary"],
        "",
        "## Document Statuses",
        "",
        "| Document | Status | Severity | Expiry |",
        "|---|---|---|---|",
    ]
    for status in payload["document_statuses"]:
        lines.append(
            f"| {status['label']} | {status['status']} | {status['severity']} | "
            f"{status['expires_at'] or '-'} |"
        )
        for finding in status["findings"]:
            lines.extend(
                [
                    "",
                    f"### {finding['finding_title']}",
                    "",
                    finding["explanation"],
                    "",
                    f"- Evidence source: `{finding['evidence_source']}`",
                    f"- Evidence ID: {finding['evidence_id'] or 'Not available'}",
                    f"- Recommended action: {finding['recommended_action']}",
                ]
            )
            if finding["extracted_text_snippet"]:
                lines.extend(["", f"> {finding['extracted_text_snippet']}"])

    lines.extend(
        [
            "",
            "## Recommendation",
            "",
            report["recommendation"],
            "",
            "## Decision-support notice",
            "",
            payload["disclaimer"],
            "",
        ]
    )
    return "\n".join(lines)
