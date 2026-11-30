VENV := .venv
PYTHON ?= python3.12
PY := $(CURDIR)/$(VENV)/bin

.PHONY: up down reset install dev-backend dev-frontend test lint audit format e2e-install e2e evals

up:
	docker compose up --build

down:
	docker compose down

reset:
	docker compose down --volumes

install:
	test -d $(VENV) || $(PYTHON) -m venv $(VENV)
	$(PY)/pip install -r backend/requirements-dev.txt
	cd frontend && npm install

dev-backend:
	cd backend && $(PY)/uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

test:
	cd backend && $(PY)/pytest
	cd frontend && npx tsc --noEmit

lint:
	$(PY)/black --check backend

audit:
	cd frontend && npm audit --omit=dev --audit-level=critical

format:
	$(PY)/black backend

e2e-install:
	test -d e2e/.venv || $(PYTHON) -m venv e2e/.venv
	e2e/.venv/bin/pip install -r e2e/requirements.txt
	e2e/.venv/bin/playwright install chromium

e2e:
	./e2e/run.sh

evals:
	cd backend && $(PY)/python evals/run_evals.py
