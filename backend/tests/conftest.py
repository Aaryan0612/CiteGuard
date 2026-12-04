from __future__ import annotations

from pathlib import Path
from typing import Callable

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.database import init_db
from app.main import create_app


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    db_path = tmp_path / "test_citeguard.db"
    return Settings(
        database_url=f"sqlite:///{db_path.as_posix()}",
        crossref_mailto="test@example.org",
        openalex_api_key="",
        semantic_scholar_api_key="",
        gemini_api_key="",
        gemini_model="gemini-2.5-flash",
        request_timeout_seconds=2.0,
        cache_ttl_hours=24,
        max_references_per_run=20,
        max_input_chars=30000,
    )


@pytest.fixture
def make_test_client(test_settings: Settings) -> Callable[[httpx.MockTransport | None], TestClient]:
    def _factory(transport: httpx.MockTransport | None = None) -> TestClient:
        init_db(test_settings.resolved_database_url)
        app = create_app(
            http_transport=transport,
            database_url=test_settings.resolved_database_url,
        )
        app.dependency_overrides[get_settings] = lambda: test_settings
        return TestClient(app)

    return _factory
