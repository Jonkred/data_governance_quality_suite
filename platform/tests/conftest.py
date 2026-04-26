import os
from collections.abc import Generator

import pytest

os.environ["DGQS_DATABASE_URL"] = "sqlite:///./test_platform.db"

from governance_suite.config import Settings  # noqa: E402
from governance_suite.db import ensure_schema, session  # noqa: E402


@pytest.fixture(scope="session")
def settings() -> Settings:
    cfg = Settings()
    cfg.data_path.mkdir(parents=True, exist_ok=True)
    cfg.reports_path.mkdir(parents=True, exist_ok=True)
    ensure_schema(cfg)
    return cfg


@pytest.fixture()
def conn(settings: Settings) -> Generator:
    with session(settings) as db_conn:
        yield db_conn
