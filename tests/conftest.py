import psycopg
import pytest
from fastapi.testclient import TestClient

from app.db import init_db
from app.main import app

TEST_DATABASE_URL = "postgresql://postgres:relay@localhost:5433/relay_test"


@pytest.fixture
def db_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", TEST_DATABASE_URL)
    with psycopg.connect(TEST_DATABASE_URL) as con:
        con.execute("DROP TABLE IF EXISTS jobs")
    init_db()
    return TEST_DATABASE_URL


@pytest.fixture
def client(db_url, monkeypatch):
    monkeypatch.setenv("API_KEY", "test-key")
    # "with" runs the lifespan, which creates the jobs table
    with TestClient(app, headers={"X-API-key": "test-key"}) as client:
        yield client
