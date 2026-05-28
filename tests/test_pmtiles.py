"""Tests for geoviz.pmtiles module."""

from __future__ import annotations

from pathlib import Path

import pytest


class TestDetectPMTiles:
    def test_valid_pmtiles(self, sample_pmtiles):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer.__new__(PMTilesViewer)
        assert viewer.detect_pmtiles(sample_pmtiles) is True

    def test_geojson_not_pmtiles(self, points_geojson):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer.__new__(PMTilesViewer)
        assert viewer.detect_pmtiles(points_geojson) is False

    def test_nonexistent_file_returns_false(self, tmp_path):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer.__new__(PMTilesViewer)
        assert viewer.detect_pmtiles(tmp_path / "nope.pmtiles") is False


class TestLoadMetadata:
    def test_returns_dict(self, sample_pmtiles, default_config):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        meta = viewer.load_metadata(sample_pmtiles)
        assert isinstance(meta, dict)

    def test_has_required_keys(self, sample_pmtiles, default_config):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        meta = viewer.load_metadata(sample_pmtiles)
        for key in ("bounds", "min_zoom", "max_zoom", "format", "layers"):
            assert key in meta, f"Missing key: {key}"

    def test_zoom_range(self, sample_pmtiles, default_config):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        meta = viewer.load_metadata(sample_pmtiles)
        assert 0 <= meta["min_zoom"] <= meta["max_zoom"] <= 22

    def test_bounds_valid(self, sample_pmtiles, default_config):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        meta = viewer.load_metadata(sample_pmtiles)
        xmin, ymin, xmax, ymax = meta["bounds"]
        assert xmin < xmax
        assert ymin < ymax

    def test_vector_layers_parsed(self, sample_pmtiles, default_config):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        meta = viewer.load_metadata(sample_pmtiles)
        # Our fixture embeds two layers
        assert len(meta["vector_layers"]) == 2
        layer_ids = [v["id"] for v in meta["vector_layers"]]
        assert "roads" in layer_ids
        assert "buildings" in layer_ids

    def test_file_size_in_metadata(self, sample_pmtiles, default_config):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        meta = viewer.load_metadata(sample_pmtiles)
        assert meta["file_size_bytes"] == sample_pmtiles.stat().st_size

    def test_invalid_file_raises(self, points_geojson, default_config):
        from geoviz.exceptions import GeoVizError
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        with pytest.raises(GeoVizError):
            viewer.load_metadata(points_geojson)


class TestCreateLeafletViewer:
    def test_returns_folium_map(self, sample_pmtiles, default_config):
        import folium
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        m = viewer.create_leaflet_viewer(sample_pmtiles)
        assert isinstance(m, folium.Map)

    def test_map_has_info_panel(self, sample_pmtiles, default_config):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        m = viewer.create_leaflet_viewer(sample_pmtiles)
        html = m.get_root().render()
        assert sample_pmtiles.name in html

    def test_zoom_override(self, sample_pmtiles, default_config):
        import folium
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        m = viewer.create_leaflet_viewer(sample_pmtiles, zoom=8)
        assert isinstance(m, folium.Map)


class TestExtractFeatures:
    def test_returns_geojson_dict(self, sample_pmtiles, default_config):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        result = viewer.extract_features(sample_pmtiles)
        assert isinstance(result, dict)
        assert result.get("type") == "FeatureCollection"

    def test_features_is_list(self, sample_pmtiles, default_config):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        result = viewer.extract_features(sample_pmtiles)
        assert "features" in result
        assert isinstance(result["features"], list)


class TestPreviewThumbnail:
    def test_returns_folium_map(self, sample_pmtiles, default_config):
        import folium
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        m = viewer.preview_thumbnail(sample_pmtiles)
        assert isinstance(m, folium.Map)

    def test_saves_html_output(self, sample_pmtiles, default_config, tmp_path):
        from geoviz.pmtiles import PMTilesViewer
        viewer = PMTilesViewer(default_config)
        out = tmp_path / "thumb.html"
        viewer.preview_thumbnail(sample_pmtiles, output=out)
        assert out.exists()
        assert out.stat().st_size > 0
