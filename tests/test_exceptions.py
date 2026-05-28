"""Tests for geoviz.exceptions module."""

from __future__ import annotations

import pytest


def test_base_exception_message():
    from geoviz.exceptions import GeoVizError
    exc = GeoVizError("something went wrong")
    assert "something went wrong" in str(exc)


def test_base_exception_context():
    from geoviz.exceptions import GeoVizError
    exc = GeoVizError("bad", context="extra detail")
    assert "extra detail" in str(exc)
    assert exc.context == "extra detail"


def test_unsupported_format_message():
    from geoviz.exceptions import UnsupportedFormatError
    exc = UnsupportedFormatError(".xyz", supported=["GeoJSON", "Shapefile"])
    assert ".xyz" in str(exc)
    assert "GeoJSON" in str(exc)


def test_unsupported_format_no_supported_list():
    from geoviz.exceptions import UnsupportedFormatError
    exc = UnsupportedFormatError("foobar")
    assert "foobar" in str(exc)


def test_missing_dependency_error():
    from geoviz.exceptions import MissingDependencyError
    exc = MissingDependencyError("rasterio", feature="raster visualization")
    assert "rasterio" in str(exc)
    assert "raster visualization" in str(exc)


def test_crs_error():
    from geoviz.exceptions import CRSError
    exc = CRSError("cannot parse CRS string", source="data.shp")
    assert "cannot parse CRS string" in str(exc)


def test_no_data_error():
    from geoviz.exceptions import NoDataError
    exc = NoDataError("empty_layer.gpkg")
    assert "empty_layer.gpkg" in str(exc)


def test_render_error():
    from geoviz.exceptions import RenderError
    exc = RenderError("colormap failed", stage="apply_colormap")
    assert "colormap failed" in str(exc)


def test_file_too_large_error():
    from geoviz.exceptions import FileTooLargeError
    exc = FileTooLargeError("huge.tif", size_bytes=600_000_000, limit_bytes=500_000_000)
    assert "huge.tif" in str(exc)
    assert "572.2 MB" in str(exc) or "600" in str(exc) or "MB" in str(exc)


def test_network_error():
    from geoviz.exceptions import NetworkError
    exc = NetworkError("https://api.example.com", status_code=503)
    assert "503" in str(exc)
    assert "api.example.com" in str(exc)


def test_timeout_error():
    from geoviz.exceptions import TimeoutError
    exc = TimeoutError("fetch_tiles", timeout_sec=30.0)
    assert "30.0" in str(exc)


def test_validation_error():
    from geoviz.exceptions import ValidationError
    exc = ValidationError("zoom", "must be between 1 and 20", value=99)
    assert "zoom" in str(exc)
    assert "99" in str(exc)


def test_config_error():
    from geoviz.exceptions import ConfigError
    exc = ConfigError("theme not found", config_key="theme")
    assert "theme" in str(exc)


def test_invalid_geometry_error():
    from geoviz.exceptions import InvalidGeometryError
    exc = InvalidGeometryError("self-intersecting", source="polys.shp")
    assert "self-intersecting" in str(exc)


def test_memory_error():
    from geoviz.exceptions import MemoryError
    exc = MemoryError("read_raster", needed_mb=1024, available_mb=256)
    assert "1024" in str(exc)
    assert "256" in str(exc)


def test_preview_error():
    from geoviz.exceptions import PreviewError
    exc = PreviewError("big.tif", "file too large")
    assert "big.tif" in str(exc)


def test_all_inherit_from_base():
    from geoviz.exceptions import (
        CRSError,
        ConfigError,
        FileTooLargeError,
        GeoVizError,
        InvalidGeometryError,
        MissingDependencyError,
        NetworkError,
        NoDataError,
        PreviewError,
        RenderError,
        UnsupportedFormatError,
        ValidationError,
    )
    subclasses = [
        CRSError, ConfigError, FileTooLargeError, InvalidGeometryError,
        MissingDependencyError, NetworkError, NoDataError, PreviewError,
        RenderError, UnsupportedFormatError, ValidationError,
    ]
    for cls in subclasses:
        assert issubclass(cls, GeoVizError), f"{cls} does not inherit from GeoVizError"
