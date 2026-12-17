"""Shared fixtures. Tests never touch the real progress database."""

import pytest
from fastapi.testclient import TestClient

from backend import progress


@pytest.fixture(autouse=True)
def isolated_progress_db(tmp_path, monkeypatch):
    monkeypatch.setattr(progress, "DB_PATH", tmp_path / "progress.sqlite")


@pytest.fixture
def client():
    from backend.main import app

    return TestClient(app)
