import argparse
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app.config import get_settings


V1_BASELINE_REVISION = "0001_v1_baseline"
EXPECTED_V1_COLUMNS = {
    "suppliers": {
        "id",
        "company_name",
        "industry_category",
        "location",
        "years_in_operation",
        "profile_completeness",
    },
    "supplier_documents": {
        "id",
        "supplier_id",
        "document_type",
        "file_name",
        "storage_uri",
        "issued_date",
        "expiry_date",
        "text_content",
        "extracted_supplier_name",
    },
    "platform_activity": {
        "id",
        "supplier_id",
        "supplier_rating",
        "buyer_reviews_count",
        "rfq_participation_count",
        "response_rate",
        "awards_count",
    },
    "public_information": {
        "id",
        "supplier_id",
        "website_url",
        "linkedin_url",
        "public_news_mentions_count",
        "adverse_information_flag",
        "notes",
    },
    "risk_reports": {
        "id",
        "supplier_id",
        "created_at",
        "risk_score",
        "risk_category",
        "score_breakdown",
        "key_risk_indicators",
        "positive_factors",
        "explanation",
        "recommendation",
        "ai_summary",
        "evidence",
    },
}


def alembic_config(database_url: str) -> Config:
    api_root = Path(__file__).resolve().parents[1]
    config = Config(str(api_root / "alembic.ini"))
    config.set_main_option("script_location", str(api_root / "alembic"))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    config.attributes["database_url"] = database_url
    return config


def _application_tables(database_url: str) -> tuple[set[str], dict[str, set[str]]]:
    engine = create_engine(database_url)
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        columns = {
            table: {column["name"] for column in inspector.get_columns(table)}
            for table in tables
            if table != "alembic_version"
        }
        return tables, columns
    finally:
        engine.dispose()


def ensure_database_ready(database_url: str | None = None) -> None:
    resolved_url = database_url or get_settings().database_url
    config = alembic_config(resolved_url)
    tables, columns = _application_tables(resolved_url)
    application_tables = tables - {"alembic_version"}

    if "alembic_version" in tables:
        command.upgrade(config, "head")
        return

    if not application_tables:
        command.upgrade(config, "head")
        return

    if application_tables == set(EXPECTED_V1_COLUMNS) and columns == EXPECTED_V1_COLUMNS:
        command.stamp(config, V1_BASELINE_REVISION)
        command.upgrade(config, "head")
        return

    raise RuntimeError(
        "Database has an unversioned schema that does not exactly match the verified v1 baseline. "
        "Back it up and review the schema before applying migrations."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Safely prepare the Procure Africa database.")
    parser.add_argument("command", nargs="?", default="upgrade", choices={"upgrade", "current"})
    args = parser.parse_args()
    settings = get_settings()
    if args.command == "upgrade":
        ensure_database_ready(settings.database_url)
    else:
        command.current(alembic_config(settings.database_url), verbose=True)


if __name__ == "__main__":
    main()
