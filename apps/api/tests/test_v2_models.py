from datetime import UTC, datetime

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import (
    AgentMemory,
    Approval,
    AuditLog,
    Evidence,
    Outcome,
    Recommendation,
    RiskAssessment,
    Supplier,
    SupplierEvent,
)
from app.schemas import SupplierEventRead


def make_supplier(name: str) -> Supplier:
    return Supplier(
        name=name,
        country="Kenya",
        category="Agriculture",
        status="active",
        location="Nairobi, Kenya",
        years_in_operation=8,
        profile_completeness=95,
    )


def test_complete_governed_decision_graph_and_evidence_provenance(db_session):
    supplier = make_supplier("Phase 1 Graph Supplier")
    evidence = Evidence(
        supplier=supplier,
        source_type="supplier_document",
        source_reference="supplier_document:17#page=3",
        evidence_text="ISO certification expires in 42 days.",
        event_date=datetime(2026, 7, 27, tzinfo=UTC),
        confidence=0.94,
        risk_dimension="compliance",
    )
    event = SupplierEvent(
        supplier=supplier,
        event_type="certification_expiring",
        severity="medium",
        status="open",
        evidence=[evidence],
    )
    assessment = RiskAssessment(
        supplier=supplier,
        event=event,
        overall_score=48,
        dimension_scores={"compliance": 48},
        explanation="The certification is approaching expiry.",
        confidence=0.9,
        model_name="deterministic-test-provider",
    )
    recommendation = Recommendation(
        assessment=assessment,
        recommended_action="Request renewal evidence.",
        rationale="Renewal evidence resolves the identified compliance exception.",
        urgency="medium",
        requires_approval=True,
        status="approved",
    )
    recommendation.approvals.append(
        Approval(approver="buyer@example.test", decision="approved", comment="Proceed with follow-up.")
    )
    recommendation.outcome = Outcome(
        result="Renewal evidence received.", success_flag=True, notes="Event may be closed."
    )
    memory = AgentMemory(
        supplier=supplier,
        memory_type="resolved_case",
        content="Certification renewal was obtained after buyer follow-up.",
        source_entity="outcome:pending",
        confidence=0.95,
    )
    audit = AuditLog(
        actor_type="system",
        actor_id="phase1-test",
        action="recommendation_recorded",
        entity_type="recommendation",
        entity_id="pending",
        input_summary={"evidence_ids": ["pending"]},
        output_summary={"status": "approved"},
    )
    db_session.add_all([supplier, assessment, recommendation, memory, audit])
    db_session.flush()

    event_schema = SupplierEventRead.model_validate(event)
    assert event_schema.evidence_ids == [evidence.id]
    assert recommendation.outcome.success_flag is True
    assert recommendation.approvals[0].decision == "approved"
    assert assessment.dimension_scores == {"compliance": 48}


def test_confidence_constraint_rejects_out_of_range_value(db_session):
    supplier = make_supplier("Invalid Confidence Supplier")
    db_session.add(
        Evidence(
            supplier=supplier,
            source_type="test",
            source_reference="test:1",
            evidence_text="Invalid confidence example.",
            confidence=1.5,
            risk_dimension="quality",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_foreign_key_constraint_rejects_orphan_evidence(db_session):
    db_session.add(
        Evidence(
            supplier_id=999999,
            source_type="test",
            source_reference="test:orphan",
            evidence_text="Evidence must belong to a supplier.",
            confidence=0.8,
            risk_dimension="quality",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
