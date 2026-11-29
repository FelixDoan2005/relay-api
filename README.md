# Relay
[![CI](https://github.com/FelixDoan2005/relay-api/actions/workflows/ci.yml/badge.svg)](https://github.com/FelixDoan2005/relay-api/actions/workflows/ci.yml)

A background job processing REST API built with FastAPI and PostgreSQL.

## Why I built this

I built Relay to sharpen my backend skills, particularly SQL, API design, background workers, authentication, testing and CI, through a focused project without a frontend. It's also a foundation: I plan to reuse much of its code and structure in future full-stack projects.

The focus is on the backend itself, so the job handler is a placeholder that can sleep or fail on demand.

## Features

- Create, fetch and list jobs, with paging and status filtering
- Separate worker process
- Safe job claiming with `FOR UPDATE SKIP LOCKED`, so two workers don't claim the same job
- Up to 3 attempts per job, with exponential backoff (2s, then 4s)
- API key authentication
- Consistent JSON error format
- pytest tests, run by GitHub Actions on pull requests and pushes to `main`

## Tech stack

Python, FastAPI, Pydantic, PostgreSQL (psycopg, raw SQL), pytest, Ruff, GitHub Actions

## How it works

```
Client  -->  API (FastAPI)  -->  PostgreSQL  <--  Worker
```

Jobs move through `queued -> running -> completed`. A failed job returns to `queued` to be retried, and is marked `failed` after its third attempt.

## API

| Method | Path | Description |
|---|---|---|
| `POST` | `/v1/jobs` | Create a job |
| `GET` | `/v1/jobs/{job_id}` | Get one job |
| `GET` | `/v1/jobs` | List jobs (`limit`, `offset`, `status`) |
| `GET` | `/health` | Health check (no key needed) |

Job endpoints require an `X-API-Key` header.

```bash
curl -X POST http://127.0.0.1:8000/v1/jobs \
  -H "X-API-Key: your-key" \
  -H "Content-Type: application/json" \
  -d '{"payload": {"seconds": 5}}'
```

```json
{"id": "...", "status": "queued", "payload": {"seconds": 5}, "attempts": 0}
```

Errors share one format:

```json
{"error": {"code": 404, "message": "Job not found"}}
```

## Setup

Requires Python 3.11+ and Docker.

### 1. Install dependencies

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
copy .env.example .env
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
cp .env.example .env
```

Then set `API_KEY` in `.env` to a value of your choice.

### 2. Start the database

```bash
docker run --name relay-db -e POSTGRES_PASSWORD=relay -e POSTGRES_DB=relay -p 5433:5432 -d postgres:17
docker exec relay-db createdb -U postgres relay_test
```

The second command creates the database used by the tests. After a restart, start the database again with `docker start relay-db`.

### 3. Run

Start the API and the worker in separate terminals:

```bash
python -m uvicorn app.main:app --reload --env-file .env
```

```bash
python -m worker.main
```

### 4. Try it

1. Open `http://127.0.0.1:8000/docs`.
2. Expand `POST /v1/jobs` and click **Try it out**.
3. Enter your `API_KEY` in the `x-api-key` field, use the body below, or anything you like and click **Execute**.

```json
{"payload": {"seconds": 15}}
```

4. Copy the returned `id` into `GET /v1/jobs/{job_id}`, enter your key again, and watch the status change from `running` to `completed`.

To see retries, use `{"payload": {"fail": true}}`.

## Tests

The tests need the database from step 2 to be running.

```bash
python -m pytest
```

## Makefile

If you have `make` installed:

```bash
make check   # lint, format and test
make run     # start the database, API and worker
```
