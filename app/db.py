import json
import os
import time
import uuid
from typing import Any

import psycopg
from dotenv import load_dotenv

load_dotenv()


def get_connection(url: str | None = None) -> psycopg.Connection:
    return psycopg.connect(url or os.environ["DATABASE_URL"])


def init_db(url: str | None = None) -> None:
    con = get_connection(url)
    cur = con.cursor()
    cur.execute(
        "CREATE TABLE IF NOT EXISTS jobs("
        "seq BIGSERIAL,"  # gives every job an automatic increasing number - replaces rowid
        "id TEXT PRIMARY KEY, status TEXT, payload TEXT, "
        "attempts INTEGER NOT NULL DEFAULT 0, "
        "run_after DOUBLE PRECISION NOT NULL DEFAULT 0)"  # double precision more accurate than real
    )
    con.commit()
    con.close()


def insert_job(payload: dict[str, Any], url: str | None = None) -> str:
    job_id = str(uuid.uuid4())
    con = get_connection(url)
    con.execute(
        "INSERT INTO jobs (id, status, payload) VALUES (%s, %s, %s)",
        (job_id, "queued", json.dumps(payload)),
    )
    con.commit()
    con.close()
    return job_id


def get_job(job_id: str, url: str | None = None) -> dict[str, Any] | None:
    con = get_connection(url)
    row = con.execute(
        "SELECT id, status, payload, attempts FROM jobs WHERE id = %s", (job_id,)
    ).fetchone()
    con.close()
    if row is None:
        return None
    return {
        "id": row[0],
        "status": row[1],
        "payload": json.loads(row[2]),
        "attempts": row[3],
    }


def list_jobs(
    limit: int = 20,
    offset: int = 0,
    status: str | None = None,
    url: str | None = None,
) -> list[dict[str, Any]]:
    con = get_connection(url)
    sql = "SELECT id, status, payload, attempts FROM jobs"
    if status is None:
        sql += " ORDER BY seq LIMIT %s OFFSET %s"
        rows = con.execute(sql, [limit, offset]).fetchall()
    else:
        sql += " WHERE status = %s ORDER BY seq LIMIT %s OFFSET %s"
        rows = con.execute(sql, [status, limit, offset]).fetchall()
    con.close()
    return [
        {
            "id": row[0],
            "status": row[1],
            "payload": json.loads(row[2]),
            "attempts": row[3],
        }
        for row in rows
    ]


def update_job_status(job_id: str, status: str, url: str | None = None) -> None:
    con = get_connection(url)
    con.execute("UPDATE jobs SET status = %s WHERE id = %s", (status, job_id))
    con.commit()
    con.close()


def grab_next_job(url: str | None = None) -> dict[str, Any] | None:
    con = get_connection(url)
    row = con.execute(
        "UPDATE jobs SET status = 'running', attempts = attempts + 1 WHERE id = "
        "(SELECT id FROM jobs WHERE status = 'queued' AND run_after <= %s ORDER BY seq LIMIT 1 FOR UPDATE SKIP LOCKED)"
        "RETURNING id, status, payload, attempts",
        (time.time(),),
    ).fetchone()
    con.commit()
    con.close()
    if row is None:
        return None
    return {
        "id": row[0],
        "status": row[1],
        "payload": json.loads(row[2]),
        "attempts": row[3],
    }


def retry_job(job_id: str, run_after: float, url: str | None = None) -> None:
    con = get_connection(url)
    con.execute(
        "UPDATE jobs SET status = 'queued', run_after = %s WHERE id = %s",
        (run_after, job_id),
    )
    con.commit()
    con.close()
