.PHONY: setup install ingest eval train drift api worker web lint typecheck test docker-up docker-down

VENV_BIN ?= $(if $(wildcard .venv/Scripts),.venv/Scripts,.venv/bin)
PY := $(VENV_BIN)/python

setup:
	python -m venv .venv
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -e ".[dev]"
	npm --prefix apps/web install

ingest:
	$(PY) -m pipelines.ingestion.flow

eval:
	$(PY) -m pipelines.evaluation.run_eval --ci-gate

train:
	$(PY) -m pipelines.training.train_embeddings
	$(PY) -m pipelines.training.train_lora

drift:
	$(PY) -m infra.evidently.drift_report

api:
	$(PY) -m uvicorn apps.api.main:app --reload --port 8000

worker:
	$(VENV_BIN)/celery -A apps.worker.celery_app worker --loglevel=info

web:
	npm --prefix apps/web run dev

lint:
	$(PY) -m ruff check packages apps pipelines tests
	npm --prefix apps/web run lint

typecheck:
	$(PY) -m mypy packages/rag packages/legal_kg packages/agents apps/api
	npm --prefix apps/web run typecheck

test:
	$(PY) -m pytest tests/ --cov=packages/rag --cov=packages/agents --cov=packages/legal_kg --cov-report=term-missing --cov-fail-under=70
	npm --prefix apps/web run build

docker-up:
	docker compose up --build

docker-down:
	docker compose down
