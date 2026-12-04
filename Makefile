PY ?= python

.PHONY: install dev test bench data api ui build up down

install:
	$(PY) -m pip install -r requirements.txt
	$(PY) -m pip install -e .
	cd frontend && npm install

data:
	$(PY) scripts/generate_sample_data.py

test:
	$(PY) -m pytest tests -q

bench:
	$(PY) scripts/run_benchmarks.py

api:
	$(PY) -m bond_engine.main

ui:
	cd frontend && npm run dev

build:
	cd frontend && npm run build

up:
	docker compose up --build

down:
	docker compose down
