import os
from typing import Protocol


class AISummaryProvider(Protocol):
    def summarize(self, findings: dict) -> str:
        """Summarize structured findings without adding new evidence."""


class DeterministicSummaryProvider:
    def summarize(self, findings: dict) -> str:
        supplier_name = findings["supplier_name"]
        category = findings["risk_category"]
        score = findings["risk_score"]
        risks = findings["key_risk_indicators"][:3]
        positives = findings["positive_factors"][:2]

        risk_sentence = " No material risk indicators were found." if not risks else " Key concerns: " + "; ".join(risks) + "."
        positive_sentence = "" if not positives else " Positive signals: " + "; ".join(positives) + "."
        return (
            f"{supplier_name} is assessed as {category} risk with a score of {score}/100."
            f"{risk_sentence}{positive_sentence} {findings['recommendation']}"
        )


class DeferredExternalSummaryProvider:
    def __init__(self, provider_name: str):
        self.provider_name = provider_name
        self.fallback = DeterministicSummaryProvider()

    def summarize(self, findings: dict) -> str:
        base = self.fallback.summarize(findings)
        return f"{base} External {self.provider_name} summarization is configured for future integration but not invoked in this local demo."


def get_summary_provider() -> AISummaryProvider:
    if os.getenv("OPENAI_API_KEY"):
        return DeferredExternalSummaryProvider("OpenAI")
    if os.getenv("ANTHROPIC_API_KEY"):
        return DeferredExternalSummaryProvider("Anthropic")
    return DeterministicSummaryProvider()
