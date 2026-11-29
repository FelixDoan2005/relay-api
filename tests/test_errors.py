def test_http_error_format(client) -> None:
    response = client.get("/fakeurl.com")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": 404, "message": "Not Found"}}


def test_validation_error_format(client) -> None:
    response = client.post("/v1/jobs", json={})
    assert response.status_code == 422
    assert response.json() == {"error": {"code": 422, "message": "Invalid request"}}


def test_unknown_job_error_format(client) -> None:
    response = client.get("/v1/jobs/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {"error": {"code": 404, "message": "Job not found"}}


def test_auth_error_format(client) -> None:
    response = client.get("/v1/jobs", headers={"X-API-Key": "wrong-key"})
    assert response.status_code == 401
    assert response.json() == {
        "error": {"code": 401, "message": "Invalid or missing API key"}
    }
