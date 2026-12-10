.DEFAULT_GOAL := help

UV ?= uv

.PHONY: help env sync run lint format test

help:
	@printf '%s\n' \
	  'Local:   env sync run' \
	  'Quality: lint format test'

env:
	@test -e .env || cp .env.example .env

sync:
	$(UV) sync --locked

run:
	$(UV) run python main.py

lint:
	$(UV) run ruff check .

format:
	$(UV) run ruff check --fix --select I .
	$(UV) run ruff format .

test:
	$(UV) run pytest -q

