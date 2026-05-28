"""Shared pytest fixtures for geoviz tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


# ---------------------------------------------------------------------------
# File path fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def fixtures_dir() -> Path:
    """Return the fixtures directory path."""
    return FIXTURES_DIR


@pytest.fixture(scope="session")
def points_geojson(fixtures_dir: Path) -> Path:
    """Path to sample_points.geojson (100 random points)."""
    return fixtures_dir / "sample_points.geojson"


@pytest.fixture(scope="session")
def lines_geojson(fixtures_dir: Path) -> Path:
    """Path to sample_lines.geojson (50 road segments)."""
    return fixtures_dir / "sample_lines.geojson"


@pytest.fixture(scope="session")
def polygons_geojson(fixtures_dir: Path) -> Path:
    """Path to sample_polygons.geojson (30 building footprints)."""
    return fixtures_dir / "sample_polygons.geojson"


@pytest.fixture(scope="session")
def sample_pmtiles(fixtures_dir: Path) -> Path:
    """Path to sample.pmtiles (minimal valid PMTiles)."""
    return fixtures_dir / "sample.pmtiles"


@pytest.fixture(scope="session")
def sample_stac_json(fixtures_dir: Path) -> Path:
    """Path to sample_stac.json (STAC item)."""
    return fixtures_dir / "sample_stac.json"


@pytest.fixture(scope="session")
def csv_points(fixtures_dir: Path) -> Path:
    """Path to sample_csv_points.csv (lat/lon CSV)."""
    return fixtures_dir / "sample_csv_points.csv"


# ---------------------------------------------------------------------------
# Config / instance fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def default_config():
    """Return a default GeoVizConfig with temp cache dir."""
    import tempfile

    from geoviz.models import GeoVizConfig

    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = GeoVizConfig(
            output_dir=Path(tmpdir) / "output",
            cache_dir=Path(tmpdir) / "cache",
            cache_enabled=False,
        )
        yield cfg


@pytest.fixture
def geoviz_instance(default_config):
    """Return a GeoViz instance with default config."""
    from geoviz.core import GeoViz

    return GeoViz(config=default_config)


@pytest.fixture
def sample_gdf(points_geojson):
    """Return a GeoDataFrame loaded from sample_points.geojson."""
    import geopandas as gpd  # type: ignore[import]

    return gpd.read_file(str(points_geojson))


@pytest.fixture
def cli_runner():
    """Return a Click CliRunner."""
    from click.testing import CliRunner

    return CliRunner()
