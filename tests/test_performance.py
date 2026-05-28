"""Performance and stress tests for geoviz."""

from __future__ import annotations

import json
import random
import tempfile
import time
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def large_points_geojson(tmp_path_factory):
    """Create a 10,000-feature point GeoJSON for performance testing."""
    random.seed(99)
    features = []
    for i in range(10_000):
        lat = random.uniform(-60, 70)
        lon = random.uniform(-170, 170)
        features.append({
            "type": "Feature",
            "properties": {
                "id": i,
                "value": round(random.uniform(0, 1_000_000), 2),
                "cat": random.choice(["A", "B", "C", "D"]),
            },
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
        })
    fc = {"type": "FeatureCollection", "features": features}
    tmp = tmp_path_factory.mktemp("perf")
    out = tmp / "large_points.geojson"
    out.write_text(json.dumps(fc))
    return out


@pytest.fixture(scope="module")
def large_polygons_geojson(tmp_path_factory):
    """Create a 5,000-feature polygon GeoJSON for performance testing."""
    random.seed(77)
    features = []
    for i in range(5_000):
        cx = random.uniform(-170, 170)
        cy = random.uniform(-60, 70)
        s = random.uniform(0.001, 0.01)
        features.append({
            "type": "Feature",
            "properties": {"id": i},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[cx, cy], [cx+s, cy], [cx+s, cy+s], [cx, cy+s], [cx, cy]]],
            },
        })
    fc = {"type": "FeatureCollection", "features": features}
    tmp = tmp_path_factory.mktemp("perf_poly")
    out = tmp / "large_polygons.geojson"
    out.write_text(json.dumps(fc))
    return out


# ---------------------------------------------------------------------------
# Load performance
# ---------------------------------------------------------------------------

class TestLoadPerformance:
    @pytest.mark.timeout(30)
    def test_load_10k_points_under_30s(self, large_points_geojson):
        """Loading 10k points should complete well under 30 s."""
        from geoviz.models import GeoVizConfig
        from geoviz.vector import VectorVisualizer

        with tempfile.TemporaryDirectory() as d:
            cfg = GeoVizConfig(output_dir=Path(d), cache_enabled=False)
            vis = VectorVisualizer(cfg)
            t0 = time.monotonic()
            gdf = vis.load_vector(large_points_geojson)
            elapsed = time.monotonic() - t0
        assert len(gdf) == 10_000
        assert elapsed < 30.0, f"load took {elapsed:.1f}s"

    @pytest.mark.timeout(30)
    def test_load_5k_polygons_under_30s(self, large_polygons_geojson):
        """Loading 5k polygons should complete well under 30 s."""
        from geoviz.models import GeoVizConfig
        from geoviz.vector import VectorVisualizer

        with tempfile.TemporaryDirectory() as d:
            cfg = GeoVizConfig(output_dir=Path(d), cache_enabled=False)
            vis = VectorVisualizer(cfg)
            t0 = time.monotonic()
            gdf = vis.load_vector(large_polygons_geojson)
            elapsed = time.monotonic() - t0
        assert len(gdf) == 5_000
        assert elapsed < 30.0


# ---------------------------------------------------------------------------
# Render performance
# ---------------------------------------------------------------------------

class TestRenderPerformance:
    @pytest.mark.timeout(60)
    def test_render_10k_points_under_60s(self, large_points_geojson):
        """Rendering 10k points as a folium map should finish under 60 s."""
        import folium
        from geoviz.models import GeoVizConfig
        from geoviz.vector import VectorVisualizer

        with tempfile.TemporaryDirectory() as d:
            cfg = GeoVizConfig(output_dir=Path(d), cache_enabled=False)
            vis = VectorVisualizer(cfg)
            t0 = time.monotonic()
            m = vis.create_folium_map(large_points_geojson)
            elapsed = time.monotonic() - t0
        assert isinstance(m, folium.Map)
        assert elapsed < 60.0, f"render took {elapsed:.1f}s"

    @pytest.mark.timeout(60)
    def test_render_5k_polygons_under_60s(self, large_polygons_geojson):
        """Rendering 5k polygons as a folium map should finish under 60 s."""
        import folium
        from geoviz.models import GeoVizConfig
        from geoviz.vector import VectorVisualizer

        with tempfile.TemporaryDirectory() as d:
            cfg = GeoVizConfig(output_dir=Path(d), cache_enabled=False)
            vis = VectorVisualizer(cfg)
            t0 = time.monotonic()
            m = vis.create_folium_map(large_polygons_geojson)
            elapsed = time.monotonic() - t0
        assert isinstance(m, folium.Map)
        assert elapsed < 60.0


# ---------------------------------------------------------------------------
# Profile performance
# ---------------------------------------------------------------------------

class TestProfilePerformance:
    @pytest.mark.timeout(30)
    def test_profile_10k_points_under_30s(self, large_points_geojson):
        """Profiling 10k points should complete under 30 s."""
        from geoviz.core import GeoViz

        with tempfile.TemporaryDirectory() as d:
            gv = GeoViz(output_dir=d)
            t0 = time.monotonic()
            report = gv.profile(large_points_geojson)
            elapsed = time.monotonic() - t0
        assert report["feature_count"] == 10_000
        assert elapsed < 30.0


# ---------------------------------------------------------------------------
# Memory footprint
# ---------------------------------------------------------------------------

class TestMemoryFootprint:
    def test_memory_usage_is_tracked(self):
        """get_memory_usage returns non-negative RSS."""
        from geoviz.utils import get_memory_usage

        usage = get_memory_usage()
        assert usage["rss_mb"] >= 0
        assert usage["vms_mb"] >= usage["rss_mb"]

    def test_load_geojson_memory_reasonable(self, large_points_geojson):
        """Loading 10k points doesn't cause absurd memory usage."""
        from geoviz.models import GeoVizConfig
        from geoviz.utils import get_memory_usage
        from geoviz.vector import VectorVisualizer

        before = get_memory_usage()["rss_mb"]
        with tempfile.TemporaryDirectory() as d:
            cfg = GeoVizConfig(output_dir=Path(d), cache_enabled=False)
            vis = VectorVisualizer(cfg)
            gdf = vis.load_vector(large_points_geojson)
        after = get_memory_usage()["rss_mb"]
        delta_mb = after - before
        # Should not consume more than 500 MB for 10k simple points
        assert delta_mb < 500, f"Memory grew by {delta_mb:.1f} MB"


# ---------------------------------------------------------------------------
# Multiple sequential runs (no memory leak indicator)
# ---------------------------------------------------------------------------

class TestRepeatedRuns:
    def test_repeated_view_no_crash(self, default_config):
        """Running view() 5 times in a row should not crash."""
        import json
        import folium
        from geoviz.core import GeoViz

        # Small inline GeoJSON – no disk fixture needed
        fc = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"id": i},
                    "geometry": {"type": "Point", "coordinates": [i * 0.1, i * 0.1]},
                }
                for i in range(50)
            ],
        }
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "mini.geojson"
            src.write_text(json.dumps(fc))
            gv = GeoViz(config=default_config)
            for _ in range(5):
                m = gv.view(src)
                assert isinstance(m, folium.Map)

    def test_repeated_profile_consistent(self, points_geojson, default_config):
        """Profile returns the same feature_count each time."""
        from geoviz.core import GeoViz

        gv = GeoViz(config=default_config)
        counts = [gv.profile(points_geojson)["feature_count"] for _ in range(3)]
        assert all(c == counts[0] for c in counts)
