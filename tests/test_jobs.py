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


def test_create_and_get_job(client) -> None:
    payload = {"url": "https://example.com"}

    response = client.post("/v1/jobs", json={"payload": payload})
    assert response.status_code == 201
    job = response.json()
    assert job["status"] == "queued"
    assert job["payload"] == payload
    assert job["attempts"] == 0
    assert response.headers["Location"] == f"/v1/jobs/{job['id']}"

    response = client.get(f"/v1/jobs/{job['id']}")
    assert response.status_code == 200
    assert response.json() == job


def test_get_unknown_job_returns_404(client) -> None:
    response = client.get("/v1/jobs/doesnt-exist")
    assert response.status_code == 404


def test_create_job_without_payload_returns_422(client) -> None:
    response = client.post("/v1/jobs", json={})
    assert response.status_code == 422


def test_create_job_with_wrong_payload_type_returns_422(client) -> None:
    response = client.post("/v1/jobs", json={"payload": "wrong format"})
    assert response.status_code == 422


def test_list_jobs_with_empty_list_returns_200(client) -> None:
    response = client.get("/v1/jobs")
    assert response.status_code == 200
    assert response.json() == []


def test_list_jobs_returns_all_jobs(client) -> None:
    job_1 = client.post("/v1/jobs", json={"payload": {"test": 1}}).json()
    job_2 = client.post("/v1/jobs", json={"payload": {"test": 2}}).json()
    response = client.get("/v1/jobs")
    assert response.status_code == 200
    assert response.json() == [job_1, job_2]


def test_list_jobs_paging_skip_first_return_second(client) -> None:
    client.post("/v1/jobs", json={"payload": {"test": 1}}).json()
    job_2 = client.post("/v1/jobs", json={"payload": {"test": 2}}).json()
    client.post("/v1/jobs", json={"payload": {"test": 3}}).json()
    response = client.get("/v1/jobs?limit=1&offset=1")  # skips 1 and returns limit of 1
    assert response.status_code == 200
    assert response.json() == [job_2]


def test_list_jobs_paging_skip_first_return_all(client) -> None:
    client.post("/v1/jobs", json={"payload": {"test": 1}}).json()
    job_2 = client.post("/v1/jobs", json={"payload": {"test": 2}}).json()
    job_3 = client.post("/v1/jobs", json={"payload": {"test": 3}}).json()
    response = client.get("/v1/jobs?offset=1")  # skips 1 and returns all jobs
    assert response.status_code == 200
    assert response.json() == [job_2, job_3]


def test_list_jobs_filters_by_status(client) -> None:
    job = client.post("/v1/jobs", json={"payload": {"test": 1}}).json()
    response = client.get("/v1/jobs?status=queued")
    assert response.status_code == 200
    assert response.json() == [job]

    response = client.get("/v1/jobs?status=completed")
    assert response.status_code == 200
    assert response.json() == []


def test_list_jobs_invalid_limit_returns_422(client) -> None:
    response = client.get("/v1/jobs?limit=101")
    assert response.status_code == 422


def test_wrong_api_key_returns_401(client) -> None:
    response = client.get("/v1/jobs", headers={"X-API-key": "wrong-key"})
    assert response.status_code == 401


def test_missing_api_key_returns_401(client) -> None:
    del client.headers["X-API-Key"]
    response = client.get("/v1/jobs")
    assert response.status_code == 401


def test_blank_api_key_returns_401(client, monkeypatch) -> None:
    monkeypatch.setenv("API_KEY", "")
    response = client.get("/v1/jobs", headers={"X-API-key": ""})
    assert response.status_code == 401


def test_unset_api_key_returns_401(client, monkeypatch) -> None:
    monkeypatch.delenv("API_KEY")
    response = client.get("/v1/jobs")
    assert response.status_code == 401


def test_rejected_request_creates_no_job(client) -> None:
    response = client.post(
        "/v1/jobs",
        json={"payload": {"test": 1}},
        headers={"X-API-Key": "wrong-key"},
    )
    assert response.status_code == 401
    assert client.get("/v1/jobs").json() == []


anonymous = TestClient(app)  # no header


def test_get_job_without_key_returns_401(client) -> None:
    job = client.post("/v1/jobs", json={"payload": {"test": 1}}).json()
    response = anonymous.get(f"/v1/jobs/{job['id']}")
    assert response.status_code == 401
