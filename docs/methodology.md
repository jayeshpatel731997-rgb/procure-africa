# Risk Scoring Methodology

Procure Africa Risk Check assigns a deterministic score from 0 to 100, where a higher score means higher supplier risk. The scoring engine is intentionally explainable for a buyer-facing proof of concept.

## Inputs

The engine evaluates four evidence groups:

- Documents: missing, expired, expiring soon, unreadable text, and supplier-name mismatch checks.
- Supplier profile: years in operation and profile completeness.
- Platform activity: buyer rating, review count, RFQ participation, response rate, and award history.
- Public information: website, LinkedIn, news mention count, adverse information flag, and limited online presence.

## Document Checks

Required documents:

- Company registration
- Tax certificate
- B-BBEE certificate
- Banking confirmation letter
- Insurance certificate

Document statuses:

- `valid`: document passed demo checks.
- `missing`: required document is absent.
- `expired`: expiry date is before the check date.
- `expiring_soon`: expiry date is within 90 days, with stronger concern inside 60 days.
- `warning`: unreadable text or practical supplier-name mismatch.

## Score Bands

- Low: 0-33
- Medium: 34-66
- High: 67-100

## Current Weights

Document checks:

- Missing required document: +14
- Expired document: +12
- Expiring within 60 days: +7
- Expiring within 90 days: +5
- Unreadable text or supplier-name mismatch warning: +6 for medium severity, +3 for low severity

Supplier profile:

- Profile completeness below 70%: +8
- Profile completeness below 90%: +3
- Less than two years in operation: +8
- Less than five years in operation: +3

Platform activity:

- Supplier rating below 3.0: +10
- Supplier rating below 3.8: +5
- Response rate below 50%: +10
- Response rate below 75%: +5
- Fewer than two buyer reviews: +4
- Fewer than three RFQ participations: +4
- No recorded award history: +4

Public information:

- Missing website: +5
- Missing LinkedIn page: +3
- No public news mentions in demo data: +2
- Limited online presence, meaning no website, no LinkedIn page, and no news mentions: +5
- Adverse public information flag: +20

The final score is capped at 100.

## AI Summary Rules

The AI summary layer is not allowed to invent evidence. It receives only structured findings from the scoring engine: score, category, indicators, positives, explanations, and recommendation. The local fallback summary is deterministic. Future external AI providers should follow the same grounded-output contract.

## Limitations

This is a first-pass risk triage tool. It does not approve or reject suppliers, verify document authenticity, screen sanctions databases, conduct legal due diligence, or prove that public information is complete. Demo public-information fields are seeded examples and would need source URLs and reviewer workflows in production.
