.PHONY: help up down logs trigger-dag run-local run-docker test test-docker web-dev web-build deploy-vercel

PYTHON ?= python3
COMPOSE ?= docker compose
DAG_ID ?= bpd_global_evidence_lakehouse

help:
	@echo "Global BPD Evidence & Hope Observatory — Commands"
	@echo "  make up            Build and start local Airflow + PySpark + Delta Lake stack"
	@echo "  make down          Stop local stack"
	@echo "  make logs          Tail Airflow webserver & scheduler logs"
	@echo "  make trigger-dag   Trigger the Airflow Medallion DAG ($(DAG_ID))"
	@echo "  make run-local     Run end-to-end pipeline locally (auto-detects Spark or Python engine)"
	@echo "  make run-docker    Run full PySpark + Delta Lake pipeline inside Docker container"
	@echo "  make test          Run pytest unit tests locally"
	@echo "  make test-docker   Run pytest unit tests inside Docker container"
	@echo "  make web-dev       Start React editorial frontend dev server"
	@echo "  make web-build     Build static frontend bundle"
	@echo "  make deploy-vercel Deploy static web frontend to Vercel"

up:
	$(COMPOSE) up -d --build

down:
	$(COMPOSE) down

logs:
	$(COMPOSE) logs -f airflow-webserver airflow-scheduler

trigger-dag:
	$(COMPOSE) exec airflow-scheduler airflow dags trigger $(DAG_ID)

run-local:
	PYTHONPATH=pipeline/src $(PYTHON) pipeline/scripts/run_local_pipeline.py --stage all --engine auto

run-docker:
	$(COMPOSE) exec airflow-scheduler python3 /opt/airflow/pipeline/scripts/run_local_pipeline.py --stage all --engine spark

test:
	PYTHONPATH=pipeline/src $(PYTHON) -m pytest pipeline/tests -v

test-docker:
	$(COMPOSE) exec airflow-scheduler pytest /opt/airflow/pipeline/tests -v

web-dev:
	cd web && npm run dev

web-build:
	cd web && npm run build

deploy-vercel:
	cd web && npx vercel --prod
