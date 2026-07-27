"""Create the verified v1 POC schema.

Revision ID: 0001_v1_baseline
Revises: None
"""

from typing import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "0001_v1_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "suppliers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("company_name", sa.String(length=255), nullable=False),
        sa.Column("industry_category", sa.String(length=120), nullable=False),
        sa.Column("location", sa.String(length=120), nullable=False),
        sa.Column("years_in_operation", sa.Integer(), nullable=False),
        sa.Column("profile_completeness", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_suppliers_id", "suppliers", ["id"], unique=False)
    op.create_index("ix_suppliers_company_name", "suppliers", ["company_name"], unique=False)

    op.create_table(
        "supplier_documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("supplier_id", sa.Integer(), nullable=False),
        sa.Column("document_type", sa.String(length=80), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("storage_uri", sa.String(length=500), nullable=False),
        sa.Column("issued_date", sa.Date(), nullable=True),
        sa.Column("expiry_date", sa.Date(), nullable=True),
        sa.Column("text_content", sa.Text(), nullable=True),
        sa.Column("extracted_supplier_name", sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_supplier_documents_id", "supplier_documents", ["id"], unique=False)

    op.create_table(
        "platform_activity",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("supplier_id", sa.Integer(), nullable=False),
        sa.Column("supplier_rating", sa.Float(), nullable=False),
        sa.Column("buyer_reviews_count", sa.Integer(), nullable=False),
        sa.Column("rfq_participation_count", sa.Integer(), nullable=False),
        sa.Column("response_rate", sa.Float(), nullable=False),
        sa.Column("awards_count", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("supplier_id"),
    )
    op.create_index("ix_platform_activity_id", "platform_activity", ["id"], unique=False)

    op.create_table(
        "public_information",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("supplier_id", sa.Integer(), nullable=False),
        sa.Column("website_url", sa.String(length=500), nullable=True),
        sa.Column("linkedin_url", sa.String(length=500), nullable=True),
        sa.Column("public_news_mentions_count", sa.Integer(), nullable=False),
        sa.Column("adverse_information_flag", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("supplier_id"),
    )
    op.create_index("ix_public_information_id", "public_information", ["id"], unique=False)

    op.create_table(
        "risk_reports",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("supplier_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("risk_score", sa.Integer(), nullable=False),
        sa.Column("risk_category", sa.String(length=20), nullable=False),
        sa.Column("score_breakdown", sa.JSON(), nullable=False),
        sa.Column("key_risk_indicators", sa.JSON(), nullable=False),
        sa.Column("positive_factors", sa.JSON(), nullable=False),
        sa.Column("explanation", sa.JSON(), nullable=False),
        sa.Column("recommendation", sa.Text(), nullable=False),
        sa.Column("ai_summary", sa.Text(), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["supplier_id"], ["suppliers.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_risk_reports_id", "risk_reports", ["id"], unique=False)
    op.create_index("ix_risk_reports_supplier_id", "risk_reports", ["supplier_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_risk_reports_supplier_id", table_name="risk_reports")
    op.drop_index("ix_risk_reports_id", table_name="risk_reports")
    op.drop_table("risk_reports")
    op.drop_index("ix_public_information_id", table_name="public_information")
    op.drop_table("public_information")
    op.drop_index("ix_platform_activity_id", table_name="platform_activity")
    op.drop_table("platform_activity")
    op.drop_index("ix_supplier_documents_id", table_name="supplier_documents")
    op.drop_table("supplier_documents")
    op.drop_index("ix_suppliers_company_name", table_name="suppliers")
    op.drop_index("ix_suppliers_id", table_name="suppliers")
    op.drop_table("suppliers")
