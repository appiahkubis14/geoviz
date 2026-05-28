"""Tests for geoviz.core (GeoViz class)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


class TestGeoVizInit:
    def test_default_init(self, default_config):
        from geoviz.core import GeoViz
        gv = GeoViz(config=default_config)
        assert gv.config is not None

    def test_theme_string_init(self):
        import tempfile
        from geoviz.core import GeoViz
        with tempfile.TemporaryDirectory() as d:
            gv = GeoViz(theme="dark", output_dir=d)
            assert gv.config.theme.value == "dark"

    def test_invalid_theme_raises(self):
        import tempfile
        from geoviz.exceptions import ConfigError
        from geoviz.core import GeoViz
        with tempfile.TemporaryDirectory() as d:
            with pytest.raises(ConfigError):
                GeoViz(theme="neonpurple", output_dir=d)

    def test_cache_empty_initially(self, geoviz_instance):
        assert geoviz_instance._cache == {}


class TestGeoVizView:
    def test_view_points_returns_map(self, geoviz_instance, points_geojson):
        import folium
        m = geoviz_instance.view(points_geojson)
        assert isinstance(m, folium.Map)

    def test_view_lines_returns_map(self, geoviz_instance, lines_geojson):
        import folium
        m = geoviz_instance.view(lines_geojson)
        assert isinstance(m, folium.Map)

    def test_view_polygons_returns_map(self, geoviz_instance, polygons_geojson):
        import folium
        m = geoviz_instance.view(polygons_geojson)
        assert isinstance(m, folium.Map)

    def test_view_pmtiles_returns_map(self, geoviz_instance, sample_pmtiles):
        import folium
        m = geoviz_instance.view(sample_pmtiles)
        assert isinstance(m, folium.Map)

    def test_view_missing_file_raises(self, geoviz_instance):
        from geoviz.exceptions import GeoVizError
        with pytest.raises(GeoVizError):
            geoviz_instance.view("nonexistent_file.geojson")

    def test_view_with_style_override(self, geoviz_instance, polygons_geojson):
        import folium
        m = geoviz_instance.view(polygons_geojson, style={"color": "#ff0000"})
        assert isinstance(m, folium.Map)

    def test_view_saves_html(self, geoviz_instance, points_geojson, tmp_path):
        out = tmp_path / "output.html"
        geoviz_instance.view(points_geojson, output=out)
        assert out.exists()
        assert out.stat().st_size > 0

    def test_view_html_content(self, geoviz_instance, points_geojson, tmp_path):
        out = tmp_path / "output.html"
        geoviz_instance.view(points_geojson, output=out)
        html = out.read_text()
        assert "<html" in html.lower() or "leaflet" in html.lower()

    def test_view_csv_points(self, geoviz_instance, csv_points):
        import folium
        m = geoviz_instance.view(csv_points)
        assert isinstance(m, folium.Map)

    def test_caching_disabled(self, geoviz_instance, points_geojson):
        # With cache_enabled=False, _cache should remain empty
        geoviz_instance.view(points_geojson)
        assert len(geoviz_instance._cache) == 0


class TestGeoVizProfile:
    def test_profile_returns_dict(self, geoviz_instance, points_geojson):
        report = geoviz_instance.profile(points_geojson)
        assert isinstance(report, dict)

    def test_profile_has_format_key(self, geoviz_instance, points_geojson):
        report = geoviz_instance.profile(points_geojson)
        assert "format" in report
        assert report["format"] == "geojson"

    def test_profile_has_feature_count(self, geoviz_instance, points_geojson):
        report = geoviz_instance.profile(points_geojson)
        assert "feature_count" in report
        assert report["feature_count"] == 100

    def test_profile_has_bounds(self, geoviz_instance, points_geojson):
        report = geoviz_instance.profile(points_geojson)
        assert "bounds" in report
        assert report["bounds"] is not None

    def test_profile_has_geometry_types(self, geoviz_instance, points_geojson):
        report = geoviz_instance.profile(points_geojson)
        assert "geometry_types" in report

    def test_profile_quality_issues_list(self, geoviz_instance, points_geojson):
        report = geoviz_instance.profile(points_geojson)
        assert "quality_issues" in report
        assert isinstance(report["quality_issues"], list)


class TestGeoVizMetadata:
    def test_get_metadata_returns_layermetadata(self, geoviz_instance, points_geojson):
        from geoviz.models import LayerMetadata
        meta = geoviz_instance.get_metadata(points_geojson)
        assert isinstance(meta, LayerMetadata)

    def test_metadata_name(self, geoviz_instance, points_geojson):
        meta = geoviz_instance.get_metadata(points_geojson)
        assert meta.name == "sample_points"

    def test_metadata_layer_type(self, geoviz_instance, points_geojson):
        meta = geoviz_instance.get_metadata(points_geojson)
        assert meta.layer_type == "vector"

    def test_metadata_pmtiles_type(self, geoviz_instance, sample_pmtiles):
        meta = geoviz_instance.get_metadata(sample_pmtiles)
        assert meta.layer_type == "pmtiles"

    def test_metadata_bounds(self, geoviz_instance, points_geojson):
        meta = geoviz_instance.get_metadata(points_geojson)
        assert meta.bounds is not None
        xmin, ymin, xmax, ymax = meta.bounds
        assert xmin < xmax
        assert ymin < ymax


class TestGeoVizCache:
    def test_clear_cache_returns_count(self):
        import tempfile
        from geoviz.core import GeoViz
        with tempfile.TemporaryDirectory() as d:
            gv = GeoViz(output_dir=d)
            gv._cache["a"] = "x"
            gv._cache["b"] = "y"
            n = gv.clear_cache()
            assert n == 2
            assert gv._cache == {}

    def test_clear_empty_cache(self, geoviz_instance):
        n = geoviz_instance.clear_cache()
        assert n == 0


class TestGeoVizCompare:
    def test_compare_two_vector_files(self, geoviz_instance, points_geojson, polygons_geojson):
        import folium
        m = geoviz_instance.compare(points_geojson, polygons_geojson)
        assert isinstance(m, folium.Map)

    def test_compare_saves_html(self, geoviz_instance, points_geojson, lines_geojson, tmp_path):
        out = tmp_path / "compare.html"
        geoviz_instance.compare(points_geojson, lines_geojson, output=out)
        assert out.exists()


class TestGeoVizAnimate:
    def test_animate_returns_map(self, geoviz_instance, points_geojson, polygons_geojson):
        import folium
        m = geoviz_instance.animate([points_geojson, polygons_geojson])
        assert isinstance(m, folium.Map)

    def test_animate_saves_html(self, geoviz_instance, points_geojson, lines_geojson, tmp_path):
        out = tmp_path / "anim.html"
        geoviz_instance.animate([points_geojson, lines_geojson], output=out)
        assert out.exists()
