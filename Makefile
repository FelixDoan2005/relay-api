.PHONY: check run db api worker

check:
	python -m ruff check --fix .
	python -m ruff format .
	python -m pytest

run: db
	$(MAKE) -j2 api worker

db:
	docker start relay-db
	python -c "import time; time.sleep(3)"

api:
	python -m uvicorn app.main:app --reload --env-file .env

worker:
	python -m worker.main
