.PHONY: install test lint run

install:
	python -m pip install -e ".[dev]"

test:
	python -m pytest -q

lint:
	ruff check .

run:
	python main.py
