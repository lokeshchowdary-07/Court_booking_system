.PHONY: up test lint typecheck

up:
	docker compose up --build

test:
	pytest

lint:
	ruff check .
	ruff format --check .

typecheck:
	mypy
