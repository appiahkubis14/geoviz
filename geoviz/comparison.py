"""Side-by-side and swipe comparison visualizations for geoviz."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

from geoviz.exceptions import GeoVizError
from geoviz.models import ComparisonConfig, GeoVizConfig, MapOptions, SplitDirection
from geoviz.utils import get_bounds_safe, get_optimal_zoom

logger = logging.getLogger(__name__)


class ComparisonViewer:
    """Creates side-by-side, swipe, and difference map visualizations.

    Args:
        config: The master :class:`~geoviz.models.GeoVizConfig` instance.

    Example::

        >>> viewer = ComparisonViewer(config)
        >>> m = viewer.compare(Path("before.tif"), Path("after.tif"))
    """

    def __init__(self, config: GeoVizConfig) -> None:
        self.config = config

    # ------------------------------------------------------------------ #
    # Primary comparison                                                    #
    # ------------------------------------------------------------------ #

    def compare(
        self,
        source_a: Path,
        source_b: Path,
        cfg: Optional[ComparisonConfig] = None,
        output: Optional[Path] = None,
        **kwargs: Any,
    ) -> Any:
        """Build a dual-panel comparison map.

        Layers A and B are rendered as two overlapping GeoJSON/raster layers
        on the same folium map. A ``SideBySideLayers`` control allows the
        user to swipe between them when supported.

        Args:
            source_a: First geospatial file.
            source_b: Second geospatial file.
            cfg: Comparison configuration.
            output: Save the HTML map to this path.
            **kwargs: Forwarded to each layer's visualizer.

        Returns:
            :class:`folium.Map`

        Example::

            >>> m = viewer.compare(Path("2020.geojson"), Path("2024.geojson"))
        """
        cfg = cfg or ComparisonConfig()

        from geoviz.utils import detect_file_type

        fmt_a = detect_file_type(source_a)
        fmt_b = detect_file_type(source_b)

        from geoviz.core import _RASTER_FORMATS

        if fmt_a in _RASTER_FORMATS and fmt_b in _RASTER_FORMATS:
            return self._compare_rasters(source_a, source_b, cfg=cfg, output=output)
        return self._compare_vectors(source_a, source_b, cfg=cfg, output=output)

    # ------------------------------------------------------------------ #
    # Vector comparison                                                     #
    # ------------------------------------------------------------------ #

    def _compare_vectors(
        self,
        source_a: Path,
        source_b: Path,
        cfg: ComparisonConfig,
        output: Optional[Path] = None,
    ) -> Any:
        import folium  # type: ignore[import]

        from geoviz.themes import ThemeManager
        from geoviz.vector import VectorVisualizer

        vis = VectorVisualizer(self.config)
        gdf_a = vis.load_vector(source_a)
        gdf_b = vis.load_vector(source_b)

        bounds_a = tuple(float(x) for x in gdf_a.total_bounds)
        center_lat = (bounds_a[1] + bounds_a[3]) / 2
        center_lon = (bounds_a[0] + bounds_a[2]) / 2
        zoom = get_optimal_zoom(bounds_a)

        theme_mgr = ThemeManager()
        tiles, attr = theme_mgr.get_tiles(self.config.map_options.theme.value)
        m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom, tiles=tiles, attr=attr)

        # Layer A – blue
        folium.GeoJson(
            gdf_a,
            name=source_a.stem,
            style_function=lambda _: {
                "color": "#1d6fa5", "fillColor": "#1d6fa5", "fillOpacity": 0.5, "weight": 2
            },
            tooltip=f"Layer A: {source_a.name}",
        ).add_to(m)

        # Layer B – orange
        folium.GeoJson(
            gdf_b,
            name=source_b.stem,
            style_function=lambda _: {
                "color": "#e07b00", "fillColor": "#e07b00", "fillOpacity": 0.4, "weight": 2
            },
            tooltip=f"Layer B: {source_b.name}",
        ).add_to(m)

        folium.LayerControl().add_to(m)
        self._add_legend(m, [
            (source_a.stem, "#1d6fa5"),
            (source_b.stem, "#e07b00"),
        ])

        if output:
            output.parent.mkdir(parents=True, exist_ok=True)
            m.save(str(output))
        return m

    # ------------------------------------------------------------------ #
    # Raster comparison                                                     #
    # ------------------------------------------------------------------ #

    def _compare_rasters(
        self,
        source_a: Path,
        source_b: Path,
        cfg: ComparisonConfig,
        output: Optional[Path] = None,
    ) -> Any:
        from geoviz.raster import RasterVisualizer

        vis = RasterVisualizer(self.config)
        # Create overlapping opacity map: A at 0.6, B at 0.4
        m = vis.create_interactive_overlay(source_a, style={"alpha": 0.6})
        vis2 = RasterVisualizer(self.config)
        # Merge B as a second overlay on the same map
        import folium  # type: ignore[import]
        import base64, io
        import numpy as np
        from PIL import Image  # type: ignore[import]

        try:
            rasterio = __import__("rasterio")
            import matplotlib.cm as cm

            with rasterio.open(str(source_b)) as ds:
                bounds = ds.bounds
                data = ds.read(1).astype(float)
                nodata = ds.nodata
                if nodata is not None:
                    data[data == nodata] = np.nan
                p2, p98 = np.nanpercentile(data, [2, 98])
                normed = np.clip((data - p2) / max(p98 - p2, 1e-6), 0, 1)
                cmap = cm.get_cmap("inferno")
                rgba = (cmap(normed) * 255).astype(np.uint8)
                rgba[..., 3] = np.where(np.isnan(data), 0, int(0.5 * 255))
                img = Image.fromarray(rgba, mode="RGBA")
                buf = io.BytesIO()
                img.save(buf, "PNG")
                b64 = base64.b64encode(buf.getvalue()).decode()
            folium.raster_layers.ImageOverlay(
                image=f"data:image/png;base64,{b64}",
                bounds=[[bounds.bottom, bounds.left], [bounds.top, bounds.right]],
                opacity=0.5,
                name=source_b.stem,
            ).add_to(m)
        except Exception as exc:
            logger.warning("Could not add second raster overlay: %s", exc)

        folium.LayerControl().add_to(m)
        if output:
            output.parent.mkdir(parents=True, exist_ok=True)
            m.save(str(output))
        return m

    # ------------------------------------------------------------------ #
    # Difference map                                                        #
    # ------------------------------------------------------------------ #

    def difference_map(
        self,
        source_a: Path,
        source_b: Path,
        output: Optional[Path] = None,
    ) -> Any:
        """Compute and visualize the spatial difference between two rasters.

        Args:
            source_a: Baseline raster.
            source_b: Comparison raster.
            output: Save the figure to this path.

        Returns:
            :class:`matplotlib.figure.Figure`

        Example::

            >>> fig = viewer.difference_map(Path("2020.tif"), Path("2024.tif"))
        """
        from geoviz.raster import RasterVisualizer

        vis = RasterVisualizer(self.config)
        return vis.compare_rasters(source_a, source_b, output=output)

    # ------------------------------------------------------------------ #
    # Private helpers                                                       #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _add_legend(m: Any, items: list[tuple[str, str]]) -> None:
        """Inject a small HTML legend into the folium map."""
        import folium  # type: ignore[import]

        rows = "".join(
            f"<tr><td style='width:18px;height:14px;background:{c};border-radius:3px'></td>"
            f"<td style='padding-left:6px'>{label}</td></tr>"
            for label, c in items
        )
        legend_html = f"""
        <div style='position:fixed;bottom:30px;right:30px;z-index:9999;
                    background:white;padding:10px;border-radius:8px;
                    box-shadow:2px 2px 6px rgba(0,0,0,0.25);font-family:sans-serif;
                    font-size:12px'>
          <b>Legend</b><br>
          <table style='border-collapse:collapse;margin-top:5px'>{rows}</table>
        </div>
        """
        m.get_root().html.add_child(folium.Element(legend_html))
