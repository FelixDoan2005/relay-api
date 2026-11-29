import json
import time

from app.db import (
    get_connection,
    get_job,
    grab_next_job,
    init_db,
    insert_job,
    list_jobs,
    retry_job,
    update_job_status,
)


def test_init_db_creates_jobs_table(db_url) -> None:
    init_db(db_url)

    con = get_connection(db_url)
    tables = [
        row[0]
        for row in con.execute("SELECT table_name FROM information_schema.tables")
    ]
    con.close()

    assert "jobs" in tables


def test_insert_job_saves_queued_job(db_url) -> None:
    payload = {"url": "https://example.com"}
    job_id = insert_job(payload, db_url)

    con = get_connection(db_url)
    row = con.execute(
        "SELECT status, payload FROM jobs WHERE id = %s", (job_id,)
    ).fetchone()
    con.close()
    status, saved_payload = row
    assert status == "queued"
    assert json.loads(saved_payload) == payload


def test_get_job_returns_inserted_job(db_url) -> None:
    payload = {"url": "https://example.com"}
    job_id = insert_job(payload, db_url)
    job = get_job(job_id, db_url)
    assert job["id"] == job_id
    assert job["status"] == "queued"
    assert job["payload"] == payload


def test_get_job_returns_none_for_unknown_id(db_url) -> None:
    assert get_job("doesnt-exist", db_url) is None


def test_list_jobs_returns_empty_list_when_no_jobs(db_url) -> None:
    assert list_jobs(url=db_url) == []


def test_list_jobs_returns_all_jobs_in_insertion_order(db_url) -> None:
    ids = [insert_job({"n": i}, db_url) for i in range(3)]

    jobs = list_jobs(url=db_url)

    assert [job["id"] for job in jobs] == ids


def test_list_jobs_limit_caps_the_number_returned(db_url) -> None:
    for i in range(5):
        insert_job({"n": i}, db_url)

    jobs = list_jobs(limit=2, url=db_url)

    assert len(jobs) == 2


def test_list_jobs_offset_skips_the_first_jobs(db_url) -> None:
    ids = [insert_job({"n": i}, db_url) for i in range(5)]

    jobs = list_jobs(limit=2, offset=3, url=db_url)

    assert [job["id"] for job in jobs] == ids[3:5]


def test_list_jobs_filter_by_status(db_url) -> None:
    insert_job({"test": 1}, db_url)
    completed_id = insert_job({"test": 2}, db_url)

    update_job_status(completed_id, "completed", db_url)

    jobs = list_jobs(status="completed", url=db_url)
    assert [job["id"] for job in jobs] == [completed_id]


def test_update_job_status_changes_status(db_url) -> None:
    job_id = insert_job({"test": 1}, db_url)
    update_job_status(job_id, "running", db_url)
    job_running = get_job(job_id, db_url)
    assert job_running["status"] == "running"


def test_grab_next_job_returns_oldest_job_as_running(db_url) -> None:
    first_id = insert_job({"test": 1}, db_url)
    insert_job({"test": 2}, db_url)

    job = grab_next_job(db_url)

    assert job["id"] == first_id
    assert job["status"] == "running"


def test_grab_next_job_returns_none_when_nothing_queued(db_url) -> None:
    assert grab_next_job(db_url) is None


def test_grab_next_job_skips_job_waiting_to_retry(db_url) -> None:
    job_id = insert_job({"test": 1}, db_url)
    retry_job(job_id, time.time() + 60, db_url)

    assert grab_next_job(db_url) is None


def test_grab_next_job_counts_attempts(db_url) -> None:
    job_id = insert_job({"test": 1}, db_url)

    assert grab_next_job(db_url)["attempts"] == 1
    retry_job(job_id, time.time(), db_url)
    assert grab_next_job(db_url)["attempts"] == 2


def test_grab_next_job_skips_locked_job(db_url) -> None:
    first_id = insert_job({"test": 1}, db_url)
    second_id = insert_job({"test": 2}, db_url)

    with get_connection(db_url) as con:
        con.execute("SELECT id FROM jobs WHERE id = %s FOR UPDATE", (first_id,))
        job = grab_next_job(db_url)

    assert job["id"] == second_id
