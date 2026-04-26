import base64
import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

os.environ["DGQS_DATABASE_URL"] = "sqlite:///./test_api.db"
os.environ["DGQS_BASIC_AUTH_USERNAME"] = "admin"
os.environ["DGQS_BASIC_AUTH_PASSWORD"] = "secret"

from app.db.base import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_database() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth_header() -> dict[str, str]:
    token = base64.b64encode(b"admin:secret").decode()
    return {"Authorization": f"Basic {token}"}
