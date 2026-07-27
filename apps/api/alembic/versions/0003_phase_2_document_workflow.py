"""Add document extraction state and evidence provenance.

Revision ID: 0003_phase_2_document_workflow
Revises: 0002_procure_africa_2_schema
"""

from typing import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0003_phase_2_document_workflow"
down_revision: str | None = "0002_procure_africa_2_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("supplier_documents") as batch_op:
        batch_op.add_column(
            sa.Column(
                "extraction_status",
                sa.String(length=30),
                nullable=True,
                server_default="fallback_used",
            )
        )

    connection = op.get_bind()
    documents = sa.table(
        "supplier_documents",
        sa.column("processing_status", sa.String()),
        sa.column("extraction_status", sa.String()),
    )
    connection.execute(
        documents.update().values(
            extraction_status=sa.case(
                (documents.c.processing_status == "completed", "extracted"),
                (documents.c.processing_status == "failed", "failed"),
                else_="fallback_used",
            )
        )
    )

    with op.batch_alter_table("supplier_documents") as batch_op:
        batch_op.alter_column("extraction_status", existing_type=sa.String(30), nullable=False)
        batch_op.create_check_constraint(
            "ck_supplier_documents_extraction_status",
            "extraction_status IN ('extracted', 'fallback_used', 'failed')",
        )

    with op.batch_alter_table("evidence") as batch_op:
        batch_op.add_column(sa.Column("document_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_evidence_document_id_supplier_documents",
            "supplier_documents",
            ["document_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch_op.create_index("ix_evidence_document_id", ["document_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("evidence") as batch_op:
        batch_op.drop_index("ix_evidence_document_id")
        batch_op.drop_constraint("fk_evidence_document_id_supplier_documents", type_="foreignkey")
        batch_op.drop_column("document_id")

    with op.batch_alter_table("supplier_documents") as batch_op:
        batch_op.drop_constraint("ck_supplier_documents_extraction_status", type_="check")
        batch_op.drop_column("extraction_status")
