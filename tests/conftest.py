import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    # relay.db is a relative path, so running from a temp folder keeps the
    # real database untouched
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("API_KEY", "test-key")
    # "with" runs the lifespan, which creates the jobs table
    with TestClient(app, headers={"X-API-key": "test-key"}) as client:
        yield client
