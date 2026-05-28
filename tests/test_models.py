"""Tests for geoviz.models module."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest


def test_vector_style_defaults():
    from geoviz.models import VectorStyle
    s = VectorStyle()
    assert s.fill_color == "#3388ff"
    assert 0 <= s.fill_opacity <= 1
    assert s.clustering is False


def test_vector_style_color_validation():
    from geoviz.models import VectorStyle
    s = VectorStyle(fill_color="red")
    assert s.fill_color == "red"


def test_vector_style_invalid_color():
    from geoviz.models import VectorStyle
    with pytest.raises(Exception):
        VectorStyle(fill_color="12345notacolor")


def test_raster_style_defaults():
    from geoviz.models import RasterStyle
    s = RasterStyle()
    assert s.colormap == "viridis"
    assert s.percentile_stretch is True


def test_raster_style_alpha_clamp():
    from geoviz.models import RasterStyle
    with pytest.raises(Exception):
        RasterStyle(alpha=1.5)


def test_map_options_theme():
    from geoviz.models import MapOptions, MapTheme
    opts = MapOptions(theme=MapTheme.DARK)
    assert opts.theme == MapTheme.DARK


def test_map_options_zoom_bounds():
    from geoviz.models import MapOptions
    with pytest.raises(Exception):
        MapOptions(zoom=99)


def test_geoviz_config_defaults():
    from geoviz.models import GeoVizConfig
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = GeoVizConfig(output_dir=Path(tmpdir), cache_dir=Path(tmpdir) / "cache")
    assert cfg.auto_reproject is True
    assert cfg.default_crs == "EPSG:4326"


def test_geoviz_config_creates_dirs():
    from geoviz.models import GeoVizConfig
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = GeoVizConfig(
            output_dir=Path(tmpdir) / "out",
            cache_dir=Path(tmpdir) / "cache",
            cache_enabled=True,
        )
        assert cfg.output_dir.exists()
        assert cfg.cache_dir.exists()


def test_geoviz_config_from_json(tmp_path):
    from geoviz.models import GeoVizConfig
    data = '{"theme": "dark", "verbose": true}'
    config_file = tmp_path / "geoviz.json"
    config_file.write_text(data)
    cfg = GeoVizConfig.from_file(config_file)
    assert cfg.theme.value == "dark"
    assert cfg.verbose is True


def test_geoviz_config_from_invalid_file(tmp_path):
    from geoviz.exceptions import ConfigError
    from geoviz.models import GeoVizConfig
    bad = tmp_path / "bad.xyz"
    bad.write_text("invalid")
    with pytest.raises(ConfigError):
        GeoVizConfig.from_file(bad)


def test_layer_metadata_file_size_mb():
    from geoviz.models import LayerMetadata
    meta = LayerMetadata(name="test", layer_type="vector", file_size_bytes=5_242_880)
    assert meta.file_size_mb == 5.0


def test_layer_metadata_no_size():
    from geoviz.models import LayerMetadata
    meta = LayerMetadata(name="test", layer_type="vector")
    assert meta.file_size_mb is None


def test_performance_profile_defaults():
    from geoviz.models import PerformanceProfile
    p = PerformanceProfile()
    assert p.chunk_size == 10_000
    assert p.sample_fraction == 1.0


def test_export_options_quality_bounds():
    from geoviz.models import ExportOptions
    with pytest.raises(Exception):
        ExportOptions(quality=200)


def test_comparison_config_defaults():
    from geoviz.models import ComparisonConfig, SplitDirection
    cfg = ComparisonConfig()
    assert cfg.sync_zoom is True
    assert cfg.split_direction == SplitDirection.VERTICAL


def test_map_theme_enum_values():
    from geoviz.models import MapTheme
    values = [t.value for t in MapTheme]
    assert "light" in values
    assert "dark" in values
    assert "satellite" in values


def test_output_format_enum():
    from geoviz.models import OutputFormat
    assert OutputFormat.HTML.value == "html"
    assert OutputFormat.PNG.value == "png"


def test_geometry_type_enum():
    from geoviz.models import GeometryType
    assert GeometryType.POINT.value == "Point"
    assert GeometryType.POLYGON.value == "Polygon"
