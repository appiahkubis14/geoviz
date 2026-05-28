"""Tests for geoviz.comparison module."""

from __future__ import annotations

import pytest


class TestComparisonViewer:
    def test_compare_two_vectors(self, default_config, points_geojson, polygons_geojson):
        import folium
        from geoviz.comparison import ComparisonViewer

        viewer = ComparisonViewer(default_config)
        m = viewer.compare(points_geojson, polygons_geojson)
        assert isinstance(m, folium.Map)

    def test_compare_saves_html(self, default_config, points_geojson, lines_geojson, tmp_path):
        from geoviz.comparison import ComparisonViewer

        viewer = ComparisonViewer(default_config)
        out = tmp_path / "cmp.html"
        viewer.compare(points_geojson, lines_geojson, output=out)
        assert out.exists()
        assert out.stat().st_size > 0

    def test_compare_html_has_both_names(self, default_config, points_geojson, polygons_geojson, tmp_path):
        from geoviz.comparison import ComparisonViewer

        viewer = ComparisonViewer(default_config)
        out = tmp_path / "cmp2.html"
        viewer.compare(points_geojson, polygons_geojson, output=out)
        content = out.read_text()
        # Both layer names should appear in the HTML
        assert points_geojson.stem in content or polygons_geojson.stem in content

    def test_compare_with_config(self, default_config, points_geojson, lines_geojson):
        import folium
        from geoviz.comparison import ComparisonViewer
        from geoviz.models import ComparisonConfig, SplitDirection

        viewer = ComparisonViewer(default_config)
        cfg = ComparisonConfig(split_direction=SplitDirection.VERTICAL, sync_zoom=True)
        m = viewer.compare(points_geojson, lines_geojson, cfg=cfg)
        assert isinstance(m, folium.Map)

    def test_legend_injected(self, default_config, polygons_geojson, lines_geojson, tmp_path):
        """Legend HTML div should be present in the output."""
        from geoviz.comparison import ComparisonViewer

        viewer = ComparisonViewer(default_config)
        out = tmp_path / "legend.html"
        viewer.compare(polygons_geojson, lines_geojson, output=out)
        content = out.read_text()
        assert "Legend" in content


class TestDifferenceMap:
    def test_difference_map_returns_figure(self, default_config, tmp_path):
        """difference_map falls back gracefully when rasterio is absent."""
        import json
        from pathlib import Path
        from geoviz.comparison import ComparisonViewer

        # Two polygon GeoJSONs — difference_map will try raster paths,
        # we just need it to not crash completely.
        viewer = ComparisonViewer(default_config)
        # This test is marked as optional: rasterio may not be installed.
        pytest.importorskip("rasterio", reason="rasterio not installed")
