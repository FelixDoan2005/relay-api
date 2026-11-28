from app.db import get_job, init_db, insert_job
from worker.main import process_next_job


def test_process_next_job_returns_false_when_queue_empty(tmp_path) -> None:
    db_path = tmp_path / "test.db"
    init_db(db_path)

    assert process_next_job(db_path) is False


def test_process_next_job_marks_job_completed(tmp_path) -> None:
    db_path = tmp_path / "test.db"
    init_db(db_path)
    job_id = insert_job({}, db_path)

    assert process_next_job(db_path) is True
    assert get_job(job_id, db_path)["status"] == "completed"


def test_process_next_job_requeues_failed_job(tmp_path) -> None:
    db_path = tmp_path / "test.db"
    init_db(db_path)
    job_id = insert_job({"fail": True}, db_path)

    assert process_next_job(db_path) is True
    assert get_job(job_id, db_path)["status"] == "queued"


def test_process_next_job_fails_after_max_attempts(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("worker.main.MAX_ATTEMPTS", 1)
    db_path = tmp_path / "test.db"
    init_db(db_path)
    job_id = insert_job({"fail": True}, db_path)

    assert process_next_job(db_path) is True
    assert get_job(job_id, db_path)["status"] == "failed"
