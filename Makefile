.PHONY: setup run test clean

PYTHON := python3
VENV := .venv
PIP := $(VENV)/bin/pip
PYTHON_VENV := $(VENV)/bin/python

setup:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

run:
	$(PYTHON_VENV) -m uvicorn app.main:app --reload

test:
	$(PYTHON_VENV) -m pytest tests/ -v

clean:
	rm -rf $(VENV) __pycache__ .pytest_cache
