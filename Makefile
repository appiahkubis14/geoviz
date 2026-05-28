.DEFAULT_GOAL := help
PYTHON := python3
PIP    := $(PYTHON) -m pip
PKG    := geoviz

.PHONY: help install install-dev install-full install-test clean clean-all \
        lint format type-check test test-cov test-integration test-perf \
        build publish publish-test pre-commit-install pre-commit-run \
        docker-build docker-run docs docs-serve benchmark profile

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-22s\033[0m %s\n", $$1, $$2}'

# ── Installation ────────────────────────────────────────────────────────────
install:  ## Install package (runtime deps only)
	$(PIP) install -e .

install-dev:  ## Install package with dev/test extras
	$(PIP) install -e ".[dev,test]"

install-full:  ## Install package with all optional extras
	$(PIP) install -e ".[full,dev,test,docs]"

install-test:  ## Install package with test extras only
	$(PIP) install -e ".[test]"

# ── Code quality ─────────────────────────────────────────────────────────────
lint:  ## Run ruff linter
	$(PYTHON) -m ruff check $(PKG)/ tests/

format:  ## Run ruff formatter (modifies files)
	$(PYTHON) -m ruff format $(PKG)/ tests/

format-check:  ## Check formatting without modifying
	$(PYTHON) -m ruff format --check $(PKG)/ tests/

type-check:  ## Run mypy type checker
	$(PYTHON) -m mypy $(PKG)/

# ── Testing ──────────────────────────────────────────────────────────────────
test:  ## Run the test suite
	$(PYTHON) -m pytest tests/

test-cov:  ## Run tests with coverage report
	$(PYTHON) -m pytest tests/ --cov=$(PKG) --cov-report=term-missing --cov-report=html

test-integration:  ## Run integration tests only
	$(PYTHON) -m pytest tests/test_integration.py -v

test-perf:  ## Run performance benchmark tests
	$(PYTHON) -m pytest tests/test_performance.py -v --timeout=120

# ── Build & publish ──────────────────────────────────────────────────────────
clean:  ## Remove build artifacts
	rm -rf build/ dist/ *.egg-info htmlcov/ .pytest_cache .ruff_cache .mypy_cache

clean-all: clean  ## Remove all generated files including __pycache__
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null; true
	find . -name "*.pyc" -delete
	find . -name "*.pyo" -delete

build: clean  ## Build wheel + sdist
	$(PYTHON) -m hatchling build

publish-test: build  ## Publish to TestPyPI
	$(PYTHON) -m twine upload --repository testpypi dist/*

publish: build  ## Publish to PyPI (requires credentials)
	$(PYTHON) -m twine upload dist/*

# ── Docker ──────────────────────────────────────────────────────────────────
docker-build:  ## Build production Docker image
	docker build -t $(PKG):latest .

docker-run:  ## Run the Docker container
	docker run --rm -it $(PKG):latest --help

# ── Documentation ────────────────────────────────────────────────────────────
docs:  ## Build documentation
	$(PYTHON) -m mkdocs build

docs-serve:  ## Serve docs locally with live reload
	$(PYTHON) -m mkdocs serve

# ── Pre-commit ───────────────────────────────────────────────────────────────
pre-commit-install:  ## Install pre-commit hooks
	pre-commit install

pre-commit-run:  ## Run all pre-commit hooks against all files
	pre-commit run --all-files

# ── Profiling & benchmarking ─────────────────────────────────────────────────
benchmark:  ## Run benchmark scripts
	$(PYTHON) scripts/benchmark.py

profile:  ## Profile the view command on a sample file
	$(PYTHON) -m cProfile -s cumulative -o profile.prof \
	  -c "import geoviz; geoviz.view('tests/fixtures/sample_points.geojson')"
	$(PYTHON) -c "import pstats; p=pstats.Stats('profile.prof'); p.sort_stats('cumulative'); p.print_stats(20)"
