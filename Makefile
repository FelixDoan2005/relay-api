.PHONY: check run

check:
	ruff check --fix .
	ruff format .
	python -m pytest

run:
	uvicorn app.main:app --reload