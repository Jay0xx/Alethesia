.PHONY: help run test eval clean

PYTHON = .venv/Scripts/python.exe
PYTEST = .venv/Scripts/pytest.exe
UVICORN = .venv/Scripts/uvicorn.exe

help:
	@echo "Alethesia Development Commands:"
	@echo "  make run    - Start FastAPI server with Uvicorn on port 8000"
	@echo "  make test   - Run automated test suite with pytest"
	@echo "  make eval   - Run Track 2 Quality Evaluation benchmark script"
	@echo "  make clean  - Clean python cache files and temporary artifacts"

run:
	$(UVICORN) app.main:app --reload --host 0.0.0.0 --port 8000

test:
	$(PYTEST) -v

eval:
	$(PYTHON) scripts/evaluate.py

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
