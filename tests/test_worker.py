from app.db import get_job, insert_job
from worker.main import process_next_job


def test_process_next_job_returns_false_when_queue_empty(db_url) -> None:
    assert process_next_job(db_url) is False


def test_process_next_job_marks_job_completed(db_url) -> None:
    job_id = insert_job({}, db_url)

    assert process_next_job(db_url) is True
    assert get_job(job_id, db_url)["status"] == "completed"


def test_process_next_job_requeues_failed_job(db_url) -> None:
    job_id = insert_job({"fail": True}, db_url)

    assert process_next_job(db_url) is True
    assert get_job(job_id, db_url)["status"] == "queued"


def test_process_next_job_fails_after_max_attempts(db_url, monkeypatch) -> None:
    monkeypatch.setattr("worker.main.MAX_ATTEMPTS", 1)
    job_id = insert_job({"fail": True}, db_url)

    assert process_next_job(db_url) is True
    assert get_job(job_id, db_url)["status"] == "failed"
