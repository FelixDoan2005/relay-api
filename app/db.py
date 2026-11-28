import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any


def get_connection(path: str | Path = "relay.db") -> sqlite3.Connection:
    return sqlite3.connect(path)


def init_db(path: str | Path = "relay.db") -> None:
    con = get_connection(path)
    cur = con.cursor()
    cur.execute(
        "CREATE TABLE IF NOT EXISTS jobs("
        "id TEXT PRIMARY KEY, status TEXT, payload TEXT, "
        "attempts INTEGER NOT NULL DEFAULT 0, "
        "run_after REAL NOT NULL DEFAULT 0)"
    )
    con.commit()
    con.close()


def insert_job(payload: dict[str, Any], path: str | Path = "relay.db") -> str:
    job_id = str(uuid.uuid4())
    con = get_connection(path)
    con.execute(
        "INSERT INTO jobs (id, status, payload) VALUES (?, ?, ?)",
        (job_id, "queued", json.dumps(payload)),
    )
    con.commit()
    con.close()
    return job_id


def get_job(job_id: str, path: str | Path = "relay.db") -> dict[str, Any] | None:
    con = get_connection(path)
    row = con.execute(
        "SELECT id, status, payload, attempts FROM jobs WHERE id = ?", (job_id,)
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
    path: str | Path = "relay.db",
) -> list[dict[str, Any]]:
    con = get_connection(path)
    sql = "SELECT id, status, payload, attempts FROM jobs"
    if status is None:
        sql += " ORDER BY rowid LIMIT ? OFFSET ?"
        rows = con.execute(sql, [limit, offset]).fetchall()
    else:
        sql += " WHERE status = ? ORDER BY rowid LIMIT ? OFFSET ?"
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


def update_job_status(job_id: str, status: str, path: str | Path = "relay.db") -> None:
    con = get_connection(path)
    con.execute("UPDATE jobs SET status = ? WHERE id = ?", (status, job_id))
    con.commit()
    con.close()


def grab_next_job(path: str | Path = "relay.db") -> dict[str, Any] | None:
    con = get_connection(path)
    row = con.execute(
        "UPDATE jobs SET status = 'running', attempts = attempts + 1 WHERE id = "
        "(SELECT id FROM jobs WHERE status = 'queued' AND run_after <= ? ORDER BY rowid LIMIT 1)"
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


def retry_job(job_id: str, run_after: float, path: str | Path = "relay.db") -> None:
    con = get_connection(path)
    con.execute(
        "UPDATE jobs SET status = 'queued', run_after = ? WHERE id = ?",
        (run_after, job_id),
    )
    con.commit()
    con.close()
