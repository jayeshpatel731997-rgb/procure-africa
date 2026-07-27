import os

import pytest
from alembic import command
from sqlalchemy import create_engine, inspect, text

from app.db_migrate import alembic_config, ensure_database_ready


V2_TABLES = {
    "agent_memory",
    "approvals",
    "audit_logs",
    "event_evidence",
    "evidence",
    "outcomes",
    "recommendations",
    "risk_assessments",
    "supplier_events",
}
HEAD_REVISION = "0003_phase_2_document_workflow"


def sqlite_url(path) -> str:
    return f"sqlite:///{path.as_posix()}"


def current_revision(database_url: str) -> str:
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            return connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    finally:
        engine.dispose()


def test_fresh_sqlite_database_migrates_to_head(tmp_path):
    database_url = sqlite_url(tmp_path / "fresh.db")
    ensure_database_ready(database_url)

    engine = create_engine(database_url)
    try:
        inspector = inspect(engine)
        assert current_revision(database_url) == HEAD_REVISION
        assert V2_TABLES.issubset(set(inspector.get_table_names()))
        assert {column["name"] for column in inspector.get_columns("suppliers")} >= {
            "name",
            "country",
            "category",
            "status",
        }
        event_indexes = {index["name"] for index in inspector.get_indexes("supplier_events")}
        assert "ix_supplier_events_supplier_status" in event_indexes
        assert "ix_supplier_events_severity_detected" in event_indexes
        assert "extraction_status" in {
            column["name"] for column in inspector.get_columns("supplier_documents")
        }
        assert "document_id" in {column["name"] for column in inspector.get_columns("evidence")}
    finally:
        engine.dispose()


def test_populated_unversioned_v1_database_is_adopted_without_data_loss(tmp_path):
    database_url = sqlite_url(tmp_path / "legacy.db")
    config = alembic_config(database_url)
    command.upgrade(config, "0001_v1_baseline")
    engine = create_engine(database_url)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO suppliers "
                    "(id, company_name, industry_category, location, years_in_operation, profile_completeness) "
                    "VALUES (41, 'Legacy Supplier', 'Logistics', 'Lagos, Nigeria', 7, 91)"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO risk_reports "
                    "(id, supplier_id, created_at, risk_score, risk_category, score_breakdown, "
                    "key_risk_indicators, positive_factors, explanation, recommendation, ai_summary, evidence) "
                    "VALUES (73, 41, '2026-07-27 12:00:00', 12, 'Low', '{}', '[]', '[]', '[]', "
                    "'Proceed', 'Grounded summary', '[]')"
                )
            )
            connection.execute(text("DROP TABLE alembic_version"))
    finally:
        engine.dispose()

    ensure_database_ready(database_url)

    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            supplier = connection.execute(
                text("SELECT id, name, country, category, status FROM suppliers WHERE id = 41")
            ).mappings().one()
            report_count = connection.execute(
                text("SELECT count(*) FROM risk_reports WHERE id = 73 AND supplier_id = 41")
            ).scalar_one()
    finally:
        engine.dispose()

    assert dict(supplier) == {
        "id": 41,
        "name": "Legacy Supplier",
        "country": "Nigeria",
        "category": "Logistics",
        "status": "active",
    }
    assert report_count == 1
    assert current_revision(database_url) == HEAD_REVISION


def test_unknown_unversioned_schema_fails_closed(tmp_path):
    database_url = sqlite_url(tmp_path / "unknown.db")
    engine = create_engine(database_url)
    try:
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE suppliers (id INTEGER PRIMARY KEY, unexpected TEXT)"))
    finally:
        engine.dispose()

    with pytest.raises(RuntimeError, match="does not exactly match"):
        ensure_database_ready(database_url)


def test_phase_2_migration_backfills_extraction_status(tmp_path):
    database_url = sqlite_url(tmp_path / "phase-2-upgrade.db")
    config = alembic_config(database_url)
    command.upgrade(config, "0002_procure_africa_2_schema")
    engine = create_engine(database_url)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO suppliers "
                    "(id, name, country, category, status, location, years_in_operation, profile_completeness) "
                    "VALUES (91, 'Migration Supplier', 'Kenya', 'Agriculture', 'active', "
                    "'Nairobi, Kenya', 5, 90)"
                )
            )
            connection.execute(
                text(
                    "INSERT INTO supplier_documents "
                    "(id, supplier_id, document_type, filename, source, issued_date, expires_at, "
                    "extracted_text, extracted_supplier_name, processing_status) "
                    "VALUES (92, 91, 'tax_certificate', 'tax.txt', 'demo://tax.txt', NULL, NULL, "
                    "'Readable tax evidence', 'Migration Supplier', 'completed')"
                )
            )
    finally:
        engine.dispose()

    command.upgrade(config, "head")
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection:
            status = connection.execute(
                text("SELECT extraction_status FROM supplier_documents WHERE id = 92")
            ).scalar_one()
    finally:
        engine.dispose()

    assert status == "extracted"
    assert current_revision(database_url) == HEAD_REVISION


def test_sqlite_downgrade_and_reupgrade_on_disposable_database(tmp_path):
    database_url = sqlite_url(tmp_path / "round-trip.db")
    config = alembic_config(database_url)
    command.upgrade(config, "head")
    command.downgrade(config, "0001_v1_baseline")

    engine = create_engine(database_url)
    try:
        inspector = inspect(engine)
        assert "company_name" in {column["name"] for column in inspector.get_columns("suppliers")}
        assert not V2_TABLES.intersection(inspector.get_table_names())
    finally:
        engine.dispose()

    command.upgrade(config, "head")
    assert current_revision(database_url) == HEAD_REVISION


@pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="TEST_DATABASE_URL is not configured")
def test_disposable_postgres_database_migrates_to_head():
    database_url = os.environ["TEST_DATABASE_URL"]
    engine = create_engine(database_url)
    try:
        existing_tables = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()
    unexpected_tables = existing_tables - {"alembic_version"}
    if unexpected_tables:
        pytest.fail(
            "TEST_DATABASE_URL must point to an empty disposable database; "
            f"found: {sorted(unexpected_tables)}"
        )

    config = alembic_config(database_url)
    try:
        command.upgrade(config, "head")
        assert current_revision(database_url) == HEAD_REVISION
    finally:
        command.downgrade(config, "base")
