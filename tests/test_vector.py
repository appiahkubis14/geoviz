"""Tests for geoviz.vector module."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# VectorVisualizer.load_vector
# ---------------------------------------------------------------------------

class TestLoadVector:
    def test_load_geojson_points(self, points_geojson, default_config):
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        gdf = vis.load_vector(points_geojson)
        assert len(gdf) == 100

    def test_load_geojson_lines(self, lines_geojson, default_config):
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        gdf = vis.load_vector(lines_geojson)
        assert len(gdf) == 50

    def test_load_geojson_polygons(self, polygons_geojson, default_config):
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        gdf = vis.load_vector(polygons_geojson)
        assert len(gdf) == 30

    def test_load_csv_with_latlon(self, csv_points, default_config):
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        gdf = vis.load_vector(csv_points)
        assert len(gdf) == 50
        assert gdf.geometry is not None

    def test_load_csv_point_geom_type(self, csv_points, default_config):
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        gdf = vis.load_vector(csv_points)
        assert all(g.geom_type == "Point" for g in gdf.geometry if g is not None)

    def test_nonexistent_file_raises(self, default_config):
        from geoviz.exceptions import GeoVizError
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        with pytest.raises(Exception):
            vis.load_vector(Path("nonexistent_file.geojson"))

    def test_reprojection_to_wgs84(self, points_geojson, default_config):
        import geopandas as gpd
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        gdf = vis.load_vector(points_geojson)
        # GeoJSON is already WGS84
        assert gdf.crs is not None
        assert gdf.crs.to_epsg() == 4326


# ---------------------------------------------------------------------------
# VectorVisualizer.auto_style
# ---------------------------------------------------------------------------

class TestAutoStyle:
    def test_point_style(self, sample_gdf, default_config):
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        style = vis.auto_style(sample_gdf)
        assert "color" in style
        assert "radius" in style or "fillColor" in style

    def test_polygon_style(self, polygons_geojson, default_config):
        import geopandas as gpd
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        gdf = gpd.read_file(str(polygons_geojson))
        style = vis.auto_style(gdf)
        assert "color" in style

    def test_line_style(self, lines_geojson, default_config):
        import geopandas as gpd
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        gdf = gpd.read_file(str(lines_geojson))
        style = vis.auto_style(gdf)
        assert "weight" in style

    def test_override_color(self, sample_gdf, default_config):
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        style = vis.auto_style(sample_gdf, overrides={"color": "#ff0000"})
        assert style["color"] == "#ff0000"


# ---------------------------------------------------------------------------
# VectorVisualizer.create_folium_map
# ---------------------------------------------------------------------------

class TestCreateFoliumMap:
    def test_returns_folium_map(self, points_geojson, default_config):
        import folium
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        m = vis.create_folium_map(points_geojson)
        assert isinstance(m, folium.Map)

    def test_map_has_center(self, points_geojson, default_config):
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        m = vis.create_folium_map(points_geojson)
        assert m.location is not None
        lat, lon = m.location
        assert -90 <= lat <= 90
        assert -180 <= lon <= 180

    def test_lines_map(self, lines_geojson, default_config):
        import folium
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        m = vis.create_folium_map(lines_geojson)
        assert isinstance(m, folium.Map)

    def test_polygons_map(self, polygons_geojson, default_config):
        import folium
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        m = vis.create_folium_map(polygons_geojson)
        assert isinstance(m, folium.Map)

    def test_zoom_override(self, points_geojson, default_config):
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        m = vis.create_folium_map(points_geojson, zoom=5)
        assert m.options.get("zoom") == 5 or m.options.get("zoom_start") == 5

    def test_style_override(self, polygons_geojson, default_config):
        import folium
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        m = vis.create_folium_map(polygons_geojson, style={"color": "#aabbcc"})
        assert isinstance(m, folium.Map)

    def test_dark_theme(self, points_geojson, default_config):
        import folium
        from geoviz.models import MapOptions, MapTheme
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        mopts = MapOptions(theme=MapTheme.DARK)
        m = vis.create_folium_map(points_geojson, map_options=mopts)
        assert isinstance(m, folium.Map)

    def test_save_to_html(self, points_geojson, default_config, tmp_path):
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        out = tmp_path / "test.html"
        vis.export_to_html(points_geojson, out)
        assert out.exists()
        content = out.read_text()
        assert "leaflet" in content.lower() or "folium" in content.lower() or "<html" in content.lower()

    def test_clustering(self, points_geojson, default_config):
        import folium
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        m = vis.create_folium_map(points_geojson, style={"clustering": True})
        assert isinstance(m, folium.Map)


# ---------------------------------------------------------------------------
# Static map
# ---------------------------------------------------------------------------

class TestStaticMap:
    def test_returns_figure(self, polygons_geojson, default_config):
        import matplotlib.pyplot as plt
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        fig = vis.create_static_map(polygons_geojson)
        assert hasattr(fig, "savefig")
        plt.close("all")

    def test_save_png(self, polygons_geojson, default_config, tmp_path):
        import matplotlib.pyplot as plt
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        out = tmp_path / "test.png"
        vis.create_static_map(polygons_geojson, output=out)
        assert out.exists()
        assert out.stat().st_size > 0
        plt.close("all")

    def test_custom_figsize(self, lines_geojson, default_config):
        import matplotlib.pyplot as plt
        from geoviz.vector import VectorVisualizer
        vis = VectorVisualizer(default_config)
        fig = vis.create_static_map(lines_geojson, figsize=(8, 6))
        assert fig is not None
        plt.close("all")
