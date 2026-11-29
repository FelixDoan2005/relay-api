.PHONY: check run

check:
	python -m ruff check --fix .
	python -m ruff format .
	python -m pytest

run:
	python -m uvicorn app.main:app --reload --env-file .env