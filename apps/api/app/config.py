import os
from dataclasses import dataclass


DEFAULT_DATABASE_URL = "sqlite:///./risk_check.db"


def _read_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be one of true/false, yes/no, on/off, or 1/0")


@dataclass(frozen=True)
class Settings:
    database_url: str
    test_database_url: str | None
    auto_migrate: bool
    demo_seed_enabled: bool

    @classmethod
    def from_environment(cls) -> "Settings":
        database_url = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
        is_sqlite = database_url.startswith("sqlite")
        return cls(
            database_url=database_url,
            test_database_url=os.getenv("TEST_DATABASE_URL"),
            auto_migrate=_read_bool("AUTO_MIGRATE", is_sqlite),
            demo_seed_enabled=_read_bool("DEMO_SEED_ENABLED", is_sqlite),
        )


def get_settings() -> Settings:
    return Settings.from_environment()
