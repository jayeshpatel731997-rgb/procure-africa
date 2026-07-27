"""Add the Procure Africa 2.0 governed investigation schema.

Revision ID: 0002_procure_africa_2_schema
Revises: 0001_v1_baseline
"""

from typing import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0002_procure_africa_2_schema"
down_revision: str | None = "0001_v1_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def json_type():
    return sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.drop_index("ix_suppliers_company_name", table_name="suppliers")
    with op.batch_alter_table("suppliers") as batch_op:
        batch_op.alter_column("company_name", new_column_name="name", existing_type=sa.String(255))
        batch_op.alter_column(
            "industry_category", new_column_name="category", existing_type=sa.String(120)
        )
        batch_op.add_column(sa.Column("country", sa.String(length=120), nullable=True))
        batch_op.add_column(
            sa.Column("status", sa.String(length=30), nullable=True, server_default="active")
        )

    connection = op.get_bind()
    suppliers = sa.table(
        "suppliers",
        sa.column("id", sa.Integer()),
        sa.column("location", sa.String()),
        sa.column("country", sa.String()),
        sa.column("status", sa.String()),
    )
    for row in connection.execute(sa.select(suppliers.c.id, suppliers.c.location)).mappings():
        location = (row["location"] or "").strip()
        country = location.rsplit(",", 1)[-1].strip() if "," in location else "Unknown"
        country = country or "Unknown"
        connection.execute(
            suppliers.update()
            .where(suppliers.c.id == row["id"])
            .values(country=country, status="active")
        )

    with op.batch_alter_table("suppliers") as batch_op:
        batch_op.alter_column("country", existing_type=sa.String(120), nullable=False)
        batch_op.alter_column("status", existing_type=sa.String(30), nullable=False)
        batch_op.create_check_constraint(
            "ck_suppliers_status",
            "status IN ('active', 'inactive', 'under_review', 'suspended')",
        )
    op.create_index("ix_suppliers_name", "suppliers", ["name"], unique=False)

    with op.batch_alter_table("supplier_documents") as batch_op:
        batch_op.alter_column("file_name", new_column_name="filename", existing_type=sa.String(255))
        batch_op.alter_column("storage_uri", new_column_name="source", existing_type=sa.String(500))
        batch_op.alter_column("expiry_date", new_column_name="expires_at", existing_type=sa.Date())
        batch_op.alter_column("text_content", new_column_name="extracted_text", existing_type=sa.Text())
        batch_op.add_column(sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(
            sa.Column("processing_status", sa.String(length=30), nullable=True, server_default="pending")
        )

    documents = sa.table(
        "supplier_documents",
        sa.column("id", sa.Integer()),
        sa.column("extracted_text", sa.Text()),
        sa.column("processing_status", sa.String()),
    )
    for row in connection.execute(sa.select(documents.c.id, documents.c.extracted_text)).mappings():
        processing_status = "completed" if (row["extracted_text"] or "").strip() else "needs_review"
        connection.execute(
            documents.update()
            .where(documents.c.id == row["id"])
            .values(processing_status=processing_status)
        )

    with op.batch_alter_table("supplier_documents") as batch_op:
        batch_op.alter_column("processing_status", existing_type=sa.String(30), nullable=False)
        batch_op.create_check_constraint(
            "ck_supplier_documents_processing_status",
            "processing_status IN ('pending', 'processing', 'completed', 'needs_review', 'failed')",
        )
    op.create_index(
        "ix_supplier_documents_supplier_status",
        "supplier_documents",
        ["supplier_id", "processing_status"],
        unique=False,
    )
    op.create_index(
        "ix_supplier_documents_expires_at", "supplier_documents", ["expires_at"], unique=False
    )

    op.create_table(
        "evidence",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("supplier_id", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=80), nullable=False),
        sa.Column("source_reference", sa.String(length=500), nullable=False),
        sa.Column("evidence_text", sa.Text(), nullable=False),
        sa.Column("event_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("risk_dimension", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_evidence_confidence"),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_evidence_supplier_dimension_date",
        "evidence",
        ["supplier_id", "risk_dimension", "event_date"],
        unique=False,
    )

    op.create_table(
        "supplier_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("supplier_id", sa.Integer(), nullable=False),
        sa.Column("event_type", sa.String(length=100), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.CheckConstraint(
            "severity IN ('low', 'medium', 'high', 'critical')",
            name="ck_supplier_events_severity",
        ),
        sa.CheckConstraint(
            "status IN ('open', 'investigating', 'pending_approval', 'resolved', 'closed')",
            name="ck_supplier_events_status",
        ),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_supplier_events_supplier_status", "supplier_events", ["supplier_id", "status"], unique=False
    )
    op.create_index(
        "ix_supplier_events_severity_detected",
        "supplier_events",
        ["severity", "detected_at"],
        unique=False,
    )

    op.create_table(
        "event_evidence",
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("evidence_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["supplier_events.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["evidence_id"], ["evidence.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("event_id", "evidence_id"),
    )
    op.create_index(
        "ix_event_evidence_evidence_id", "event_evidence", ["evidence_id"], unique=False
    )

    op.create_table(
        "risk_assessments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("supplier_id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("overall_score", sa.Integer(), nullable=False),
        sa.Column("dimension_scores", json_type(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("model_name", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "overall_score >= 0 AND overall_score <= 100", name="ck_risk_assessments_score"
        ),
        sa.CheckConstraint(
            "confidence >= 0 AND confidence <= 1", name="ck_risk_assessments_confidence"
        ),
        sa.ForeignKeyConstraint(["event_id"], ["supplier_events.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_risk_assessments_supplier_created",
        "risk_assessments",
        ["supplier_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_risk_assessments_event_created",
        "risk_assessments",
        ["event_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "recommendations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("assessment_id", sa.Integer(), nullable=False),
        sa.Column("recommended_action", sa.Text(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("urgency", sa.String(length=20), nullable=False),
        sa.Column("requires_approval", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.CheckConstraint(
            "urgency IN ('low', 'medium', 'high', 'immediate')",
            name="ck_recommendations_urgency",
        ),
        sa.CheckConstraint(
            "status IN ('proposed', 'pending_approval', 'approved', 'rejected', "
            "'more_evidence_requested', 'executed', 'closed')",
            name="ck_recommendations_status",
        ),
        sa.ForeignKeyConstraint(["assessment_id"], ["risk_assessments.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_recommendations_assessment_id", "recommendations", ["assessment_id"], unique=False)
    op.create_index(
        "ix_recommendations_status_approval",
        "recommendations",
        ["status", "requires_approval"],
        unique=False,
    )

    op.create_table(
        "approvals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("recommendation_id", sa.Integer(), nullable=False),
        sa.Column("approver", sa.String(length=255), nullable=False),
        sa.Column("decision", sa.String(length=40), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "decision IN ('approved', 'rejected', 'more_evidence_requested')",
            name="ck_approvals_decision",
        ),
        sa.ForeignKeyConstraint(["recommendation_id"], ["recommendations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_approvals_recommendation_decided",
        "approvals",
        ["recommendation_id", "decided_at"],
        unique=False,
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("actor_type", sa.String(length=20), nullable=False),
        sa.Column("actor_id", sa.String(length=255), nullable=False),
        sa.Column("action", sa.String(length=120), nullable=False),
        sa.Column("entity_type", sa.String(length=80), nullable=False),
        sa.Column("entity_id", sa.String(length=64), nullable=False),
        sa.Column("input_summary", json_type(), nullable=True),
        sa.Column("output_summary", json_type(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "actor_type IN ('user', 'agent', 'system', 'integration')",
            name="ck_audit_logs_actor_type",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_audit_logs_entity_timestamp",
        "audit_logs",
        ["entity_type", "entity_id", "timestamp"],
        unique=False,
    )
    op.create_index(
        "ix_audit_logs_actor_timestamp",
        "audit_logs",
        ["actor_type", "actor_id", "timestamp"],
        unique=False,
    )

    op.create_table(
        "outcomes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("recommendation_id", sa.Integer(), nullable=False),
        sa.Column("result", sa.Text(), nullable=False),
        sa.Column("success_flag", sa.Boolean(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("measured_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["recommendation_id"], ["recommendations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("recommendation_id"),
    )
    op.create_index(
        "ix_outcomes_success_measured", "outcomes", ["success_flag", "measured_at"], unique=False
    )

    op.create_table(
        "agent_memory",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("supplier_id", sa.Integer(), nullable=False),
        sa.Column("memory_type", sa.String(length=80), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("source_entity", sa.String(length=160), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_agent_memory_confidence"),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_agent_memory_supplier_type_updated",
        "agent_memory",
        ["supplier_id", "memory_type", "updated_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("agent_memory")
    op.drop_table("outcomes")
    op.drop_table("audit_logs")
    op.drop_table("approvals")
    op.drop_table("recommendations")
    op.drop_table("risk_assessments")
    op.drop_table("event_evidence")
    op.drop_table("supplier_events")
    op.drop_table("evidence")

    op.drop_index("ix_supplier_documents_expires_at", table_name="supplier_documents")
    op.drop_index("ix_supplier_documents_supplier_status", table_name="supplier_documents")
    with op.batch_alter_table("supplier_documents") as batch_op:
        batch_op.drop_constraint("ck_supplier_documents_processing_status", type_="check")
        batch_op.drop_column("processing_status")
        batch_op.drop_column("uploaded_at")
        batch_op.alter_column("extracted_text", new_column_name="text_content", existing_type=sa.Text())
        batch_op.alter_column("expires_at", new_column_name="expiry_date", existing_type=sa.Date())
        batch_op.alter_column("source", new_column_name="storage_uri", existing_type=sa.String(500))
        batch_op.alter_column("filename", new_column_name="file_name", existing_type=sa.String(255))

    op.drop_index("ix_suppliers_name", table_name="suppliers")
    with op.batch_alter_table("suppliers") as batch_op:
        batch_op.drop_constraint("ck_suppliers_status", type_="check")
        batch_op.drop_column("status")
        batch_op.drop_column("country")
        batch_op.alter_column("category", new_column_name="industry_category", existing_type=sa.String(120))
        batch_op.alter_column("name", new_column_name="company_name", existing_type=sa.String(255))
    op.create_index("ix_suppliers_company_name", "suppliers", ["company_name"], unique=False)
