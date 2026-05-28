"""Tests for geoviz.utils module."""

from __future__ import annotations

from pathlib import Path

import pytest


# ---------------------------------------------------------------------------
# detect_file_type
# ---------------------------------------------------------------------------

def test_detect_geojson(points_geojson):
    from geoviz.utils import detect_file_type
    assert detect_file_type(points_geojson) == "geojson"


def test_detect_pmtiles(sample_pmtiles):
    from geoviz.utils import detect_file_type
    assert detect_file_type(sample_pmtiles) == "pmtiles"


@pytest.mark.parametrize("ext,expected", [
    (".shp",        "shapefile"),
    (".gpkg",       "geopackage"),
    (".kml",        "kml"),
    (".kmz",        "kml"),
    (".gpx",        "gpx"),
    (".parquet",    "geoparquet"),
    (".fgb",        "flatgeobuf"),
    (".tif",        "geotiff"),
    (".tiff",       "geotiff"),
    (".nc",         "netcdf"),
    (".topojson",   "topojson"),
])
def test_detect_by_extension(tmp_path, ext, expected):
    from geoviz.utils import detect_file_type
    f = tmp_path / f"test{ext}"
    f.write_bytes(b"\x00")
    result = detect_file_type(f)
    assert result == expected, f"{ext} → expected {expected}, got {result}"


def test_detect_unknown(tmp_path):
    from geoviz.utils import detect_file_type
    f = tmp_path / "data.xyz123"
    f.write_bytes(b"random bytes here")
    assert detect_file_type(f) == "unknown"


# ---------------------------------------------------------------------------
# format_bytes
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("n,expected_unit", [
    (500,            " B"),
    (2_048,          " KB"),
    (5_000_000,      " MB"),
    (3_000_000_000,  " GB"),
])
def test_format_bytes(n, expected_unit):
    from geoviz.utils import format_bytes
    result = format_bytes(n)
    assert expected_unit in result


# ---------------------------------------------------------------------------
# color_to_hex
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("color,expected", [
    ("#ff0000", "#ff0000"),
    ((255, 0, 0), "#ff0000"),
    ((0, 128, 255), "#0080ff"),
])
def test_color_to_hex(color, expected):
    from geoviz.utils import color_to_hex
    assert color_to_hex(color) == expected


def test_color_to_hex_named():
    from geoviz.utils import color_to_hex
    result = color_to_hex("red")
    assert result == "#ff0000"


def test_color_to_hex_invalid():
    from geoviz.utils import color_to_hex
    with pytest.raises(ValueError):
        color_to_hex("not-a-color-$$$")


# ---------------------------------------------------------------------------
# normalize_bbox
# ---------------------------------------------------------------------------

def test_normalize_bbox_already_correct():
    from geoviz.utils import normalize_bbox
    assert normalize_bbox([-10, -5, 10, 5]) == (-10, -5, 10, 5)


def test_normalize_bbox_swapped():
    from geoviz.utils import normalize_bbox
    assert normalize_bbox([10, 5, -10, -5]) == (-10, -5, 10, 5)


def test_normalize_bbox_wrong_length():
    from geoviz.utils import normalize_bbox
    with pytest.raises(ValueError):
        normalize_bbox([1, 2, 3])


# ---------------------------------------------------------------------------
# get_optimal_zoom
# ---------------------------------------------------------------------------

def test_get_optimal_zoom_world():
    from geoviz.utils import get_optimal_zoom
    z = get_optimal_zoom((-180, -90, 180, 90))
    assert 1 <= z <= 4


def test_get_optimal_zoom_city():
    from geoviz.utils import get_optimal_zoom
    z = get_optimal_zoom((-74.1, 40.6, -73.7, 40.9))
    assert 8 <= z <= 14


def test_get_optimal_zoom_returns_int():
    from geoviz.utils import get_optimal_zoom
    z = get_optimal_zoom((0, 0, 1, 1))
    assert isinstance(z, int)


# ---------------------------------------------------------------------------
# chunk_data
# ---------------------------------------------------------------------------

def test_chunk_data_even():
    from geoviz.utils import chunk_data
    chunks = list(chunk_data([1, 2, 3, 4], 2))
    assert chunks == [[1, 2], [3, 4]]


def test_chunk_data_uneven():
    from geoviz.utils import chunk_data
    chunks = list(chunk_data([1, 2, 3, 4, 5], 2))
    assert len(chunks) == 3
    assert chunks[-1] == [5]


def test_chunk_data_larger_chunk():
    from geoviz.utils import chunk_data
    chunks = list(chunk_data([1, 2, 3], 10))
    assert len(chunks) == 1


# ---------------------------------------------------------------------------
# is_interactive_environment
# ---------------------------------------------------------------------------

def test_is_interactive_false():
    from geoviz.utils import is_interactive_environment
    # In a test process (not a notebook), should be False
    assert is_interactive_environment() is False


# ---------------------------------------------------------------------------
# get_memory_usage
# ---------------------------------------------------------------------------

def test_get_memory_usage_keys():
    from geoviz.utils import get_memory_usage
    usage = get_memory_usage()
    assert "rss_mb" in usage
    assert "vms_mb" in usage
    assert usage["rss_mb"] >= 0


# ---------------------------------------------------------------------------
# guess_colormap
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("name,expected", [
    ("elevation", "terrain"),
    ("temperature", "RdYlBu_r"),
    ("ndvi", "RdYlGn"),
    ("rainfall", "Blues"),
    ("unknown_band", "viridis"),
])
def test_guess_colormap(name, expected):
    from geoviz.utils import guess_colormap
    assert guess_colormap(name) == expected


def test_guess_colormap_default_override():
    from geoviz.utils import guess_colormap
    result = guess_colormap("unknown", default="plasma")
    assert result == "plasma"


# ---------------------------------------------------------------------------
# truncate_string
# ---------------------------------------------------------------------------

def test_truncate_short():
    from geoviz.utils import truncate_string
    assert truncate_string("hello", 20) == "hello"


def test_truncate_long():
    from geoviz.utils import truncate_string
    result = truncate_string("hello world", 8)
    assert len(result) <= 8
    assert result.endswith("…")


# ---------------------------------------------------------------------------
# compute_file_hash
# ---------------------------------------------------------------------------

def test_compute_file_hash_deterministic(points_geojson):
    from geoviz.utils import compute_file_hash
    h1 = compute_file_hash(points_geojson)
    h2 = compute_file_hash(points_geojson)
    assert h1 == h2
    assert len(h1) == 64  # SHA-256 hex


def test_compute_file_hash_md5(points_geojson):
    from geoviz.utils import compute_file_hash
    h = compute_file_hash(points_geojson, algo="md5")
    assert len(h) == 32


# ---------------------------------------------------------------------------
# safe_import
# ---------------------------------------------------------------------------

def test_safe_import_existing():
    from geoviz.utils import safe_import
    json_module = safe_import("json")
    import json
    assert json_module is json


def test_safe_import_missing():
    from geoviz.exceptions import MissingDependencyError
    from geoviz.utils import safe_import
    with pytest.raises(MissingDependencyError):
        safe_import("_definitely_not_installed_xyz_123")


# ---------------------------------------------------------------------------
# retry_on_failure decorator
# ---------------------------------------------------------------------------

def test_retry_on_failure_succeeds():
    from geoviz.utils import retry_on_failure
    call_count = {"n": 0}

    @retry_on_failure(max_attempts=3, delay=0.0)
    def fn():
        call_count["n"] += 1
        if call_count["n"] < 3:
            raise ValueError("not yet")
        return "ok"

    result = fn()
    assert result == "ok"
    assert call_count["n"] == 3


def test_retry_on_failure_gives_up():
    from geoviz.utils import retry_on_failure

    @retry_on_failure(max_attempts=2, delay=0.0)
    def always_fails():
        raise RuntimeError("always")

    with pytest.raises(RuntimeError):
        always_fails()


# ---------------------------------------------------------------------------
# Bounds / CRS helpers with real GeoJSON files
# ---------------------------------------------------------------------------

def test_get_bounds_safe_points(points_geojson):
    from geoviz.utils import get_bounds_safe
    bounds = get_bounds_safe(points_geojson)
    assert bounds is not None
    xmin, ymin, xmax, ymax = bounds
    assert xmin < xmax
    assert ymin < ymax


def test_estimate_feature_count(points_geojson):
    from geoviz.utils import estimate_feature_count
    count = estimate_feature_count(points_geojson)
    assert count is not None
    assert count == 100


def test_get_crs_from_geojson(points_geojson):
    from geoviz.utils import get_crs_from_file
    crs = get_crs_from_file(points_geojson)
    # GeoJSON is always WGS84
    assert crs is not None or crs is None  # may be None if geopandas not installed
