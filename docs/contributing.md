# Contributing

Thank you for considering contributing to geoviz! This document covers
everything you need to get started.

---

## Development Setup

```bash
# 1. Fork and clone
git clone https://github.com/yourusername/geoviz.git
cd geoviz

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install in editable mode with all dev extras
pip install -e ".[full,dev,docs]"

# 4. Install pre-commit hooks
pre-commit install
```

---

## Running Tests

```bash
# Run all tests
make test

# With coverage report
make test-cov

# A single file
pytest tests/test_vector.py -v

# A single test
pytest tests/test_utils.py::test_format_bytes -v

# Fast run (skip slow performance tests)
pytest -m "not slow" -v
```

The test suite requires at least the **core** dependencies. Raster tests are
automatically skipped if `rasterio` is not installed.

---

## Code Style

geoviz uses **ruff** for linting/formatting and **mypy** for type-checking:

```bash
make lint      # ruff check + mypy
make format    # ruff format (auto-fix)
make type      # mypy only
```

Pre-commit hooks run these automatically on every commit.

Key style rules:

- 2-space indentation is **not** enforced — use 4 spaces (PEP 8)
- All public functions must have a Google-style docstring with `Args:`,
  `Returns:`, `Raises:`, and at least one `Example::`
- Type annotations required for all function signatures
- Maximum line length: 100 characters

---

## Project Structure

```
geoviz/
├── geoviz/            Core package source
│   ├── __init__.py    Public API surface + lazy imports
│   ├── core.py        GeoViz orchestrator
│   ├── cli.py         Click CLI commands
│   ├── vector.py      Vector handler
│   ├── raster.py      Raster handler
│   ├── pmtiles.py     PMTiles handler
│   ├── stac.py        STAC catalog browser
│   ├── comparison.py  Side-by-side diff viewer
│   ├── themes.py      Basemap & palette registry
│   ├── widget.py      Jupyter widget
│   ├── models.py      Pydantic config/style models
│   ├── utils.py       30+ shared utilities
│   ├── exceptions.py  Custom exception hierarchy
│   └── version.py     Version info
├── tests/             pytest test suite
│   ├── fixtures/      Sample data files
│   └── test_*.py      Test modules
├── docs/              MkDocs documentation source
├── .github/workflows/ CI/CD pipelines
├── pyproject.toml     Package metadata + build config
├── Makefile           Developer convenience targets
└── Dockerfile         Multi-stage container build
```

---

## Adding a New Format

1. Register the extension in `utils._EXTENSION_MAP`
2. Add the format name to `core._VECTOR_FORMATS` or `core._RASTER_FORMATS`
3. Ensure geopandas/rasterio can open it (most GDAL formats work)
4. Add at least one test in `tests/test_vector.py` or `tests/test_raster.py`
5. Document it in `docs/formats.md`

---

## Adding a New CLI Command

1. Add a `@main.command()` function in `geoviz/cli.py`
2. Follow the existing pattern: `_make_gv()`, `console.status()`, error handling
3. Add tests in `tests/test_cli.py`
4. Document in `docs/cli.md`

---

## Pull Request Checklist

- [ ] Tests pass (`make test`)
- [ ] Coverage stays ≥ 90% (`make test-cov`)
- [ ] Lint passes (`make lint`)
- [ ] New public functions have docstrings with `Example::` blocks
- [ ] `CHANGELOG.md` updated under `Unreleased`
- [ ] PR description explains *what* and *why*

---

## Reporting Bugs

Please open an issue and include:

1. geoviz version (`geoviz --version`)
2. Python version (`python --version`)
3. OS and architecture
4. Minimal reproducible example
5. Full traceback

---

## Release Process (maintainers)

```bash
# Bump version in geoviz/version.py and pyproject.toml
# Update CHANGELOG.md
git tag v1.x.y
git push origin v1.x.y
# GitHub Actions handles TestPyPI → PyPI → Docker automatically
```
