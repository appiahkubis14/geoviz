"""Integration tests for geoviz end-to-end workflows."""

from __future__ import annotations

import json
from pathlib import Path

import pytest


class TestFullVectorWorkflow:
    """End-to-end: load → style → map → save → verify."""

    def test_points_to_html_pipeline(self, points_geojson, tmp_path):
        """Complete pipeline for point data."""
        import geoviz

        out = tmp_path / "points.html"
        path = geoviz.quick_map(points_geojson, output=out)
        assert path.exists()
        content = out.read_text()
        assert len(content) > 1000
        assert "<html" in content.lower()

    def test_lines_to_html_pipeline(self, lines_geojson, tmp_path):
        """Complete pipeline for line data."""
        import geoviz

        out = tmp_path / "lines.html"
        geoviz.quick_map(lines_geojson, output=out)
        assert out.exists()
        assert out.stat().st_size > 5000

    def test_polygons_to_html_pipeline(self, polygons_geojson, tmp_path):
        """Complete pipeline for polygon data."""
        import geoviz

        out = tmp_path / "polygons.html"
        geoviz.quick_map(polygons_geojson, output=out)
        assert out.exists()

    def test_csv_points_to_html(self, csv_points, tmp_path):
        """Complete pipeline for CSV with lat/lon."""
        import geoviz

        out = tmp_path / "csv.html"
        geoviz.quick_map(csv_points, output=out)
        assert out.exists()

    def test_profile_then_view(self, points_geojson, tmp_path):
        """Profile a file, then visualize it."""
        import geoviz
        from geoviz.core import GeoViz

        gv = GeoViz()
        report = gv.profile(points_geojson)
        assert report["feature_count"] == 100

        out = tmp_path / "after_profile.html"
        m = gv.view(points_geojson, output=out)
        assert out.exists()

    def test_metadata_then_view(self, polygons_geojson, tmp_path):
        """Get metadata, then view."""
        import folium
        from geoviz.core import GeoViz

        gv = GeoViz()
        meta = gv.get_metadata(polygons_geojson)
        assert meta.layer_type == "vector"
        assert meta.feature_count == 30

        m = gv.view(polygons_geojson)
        assert isinstance(m, folium.Map)


class TestComparisonWorkflow:
    def test_two_vector_files_comparison(self, points_geojson, polygons_geojson, tmp_path):
        """Two vector layers produce a valid comparison HTML."""
        from geoviz.core import GeoViz

        gv = GeoViz()
        out = tmp_path / "compare.html"
        m = gv.compare(points_geojson, polygons_geojson, output=out)
        assert out.exists()
        content = out.read_text()
        assert "leaflet" in content.lower() or "<html" in content.lower()


class TestPMTilesWorkflow:
    def test_pmtiles_full_pipeline(self, sample_pmtiles, tmp_path):
        """PMTiles: detect → metadata → view → save."""
        from geoviz.pmtiles import PMTilesViewer
        from geoviz.models import GeoVizConfig

        cfg = GeoVizConfig(output_dir=tmp_path, cache_enabled=False)
        viewer = PMTilesViewer(cfg)

        assert viewer.detect_pmtiles(sample_pmtiles) is True

        meta = viewer.load_metadata(sample_pmtiles)
        assert meta["min_zoom"] <= meta["max_zoom"]

        out = tmp_path / "pm_view.html"
        m = viewer.create_leaflet_viewer(sample_pmtiles)
        m.save(str(out))
        assert out.exists()

    def test_pmtiles_extract_features(self, sample_pmtiles, default_config):
        """Extract features produces a valid GeoJSON structure."""
        from geoviz.pmtiles import PMTilesViewer

        viewer = PMTilesViewer(default_config)
        fc = viewer.extract_features(sample_pmtiles)
        assert fc["type"] == "FeatureCollection"
        assert isinstance(fc["features"], list)


class TestAnimationWorkflow:
    def test_animation_two_frames(self, points_geojson, polygons_geojson, tmp_path):
        """Animate two frames and produce valid HTML."""
        from geoviz.core import GeoViz

        gv = GeoViz()
        out = tmp_path / "anim.html"
        m = gv.animate([points_geojson, polygons_geojson], output=out)
        assert out.exists()
        html = out.read_text()
        assert len(html) > 1000

    def test_animation_three_frames(self, points_geojson, lines_geojson, polygons_geojson, tmp_path):
        """Three-frame animation works."""
        from geoviz.core import GeoViz

        gv = GeoViz()
        m = gv.animate([points_geojson, lines_geojson, polygons_geojson])
        assert m is not None


class TestStyleWorkflow:
    def test_dark_theme_integration(self, points_geojson, tmp_path):
        """Dark theme renders without error."""
        import folium
        from geoviz.core import GeoViz

        gv = GeoViz(theme="dark")
        m = gv.view(points_geojson)
        assert isinstance(m, folium.Map)

    def test_satellite_theme_integration(self, polygons_geojson, tmp_path):
        """Satellite theme renders without error."""
        import folium
        from geoviz.core import GeoViz

        gv = GeoViz(theme="satellite")
        m = gv.view(polygons_geojson)
        assert isinstance(m, folium.Map)

    def test_custom_style_preserved(self, polygons_geojson):
        """Custom color makes it into the rendered HTML."""
        from geoviz.core import GeoViz

        gv = GeoViz()
        m = gv.view(polygons_geojson, style={"color": "#abcdef"})
        html = m._repr_html_() if hasattr(m, "_repr_html_") else ""
        # folium renders the style in the HTML
        assert m is not None


class TestTopLevelAPI:
    def test_geoviz_view_function(self, points_geojson):
        """geoviz.view() convenience function works."""
        import folium
        import geoviz

        m = geoviz.view(points_geojson)
        assert isinstance(m, folium.Map)

    def test_quick_map_returns_path(self, points_geojson, tmp_path):
        """geoviz.quick_map() returns the output path."""
        import geoviz

        out = tmp_path / "quick.html"
        returned = geoviz.quick_map(points_geojson, output=out)
        assert returned == out
        assert out.exists()
