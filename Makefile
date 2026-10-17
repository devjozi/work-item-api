.PHONY: install migrate run test check backup restore up down

install:
	python -m pip install -r requirements-dev.txt

migrate:
	mkdir -p data
	python -m alembic upgrade head

run: migrate
	uvicorn app.main:app --host 127.0.0.1 --port 8000

test:
	FOUNDATION_DATABASE_URL=sqlite:///./data/test.db pytest -q

check:
	python -m compileall -q app alembic tests scripts

backup:
	python -m scripts.backup

restore:
	python -m scripts.restore "$$BACKUP_PATH"

up:
	docker compose up --build -d

down:
	docker compose down
