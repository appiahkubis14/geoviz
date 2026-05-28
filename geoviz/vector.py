"""Vector data visualization for geoviz."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from geoviz.exceptions import GeoVizError, InvalidGeometryError, NoDataError
from geoviz.models import GeoVizConfig, MapOptions, PerformanceProfile, VectorStyle
from geoviz.utils import (
    color_to_hex,
    get_bounds_safe,
    get_optimal_zoom,
    simplify_geometry_smart,
    validate_geometry,
)

logger = logging.getLogger(__name__)

# Supported input drivers by extension
_DRIVER_MAP: Dict[str, str] = {
    ".geojson": "GeoJSON",
    ".json":    "GeoJSON",
    ".shp":     "ESRI Shapefile",
    ".gpkg":    "GPKG",
    ".kml":     "KML",
    ".kmz":     "KML",
    ".gpx":     "GPX",
    ".fgb":     "FlatGeobuf",
    ".parquet": "parquet",
    ".csv":     "csv",
}

# Default folium style for each geometry type
_DEFAULT_STYLES: Dict[str, Dict[str, Any]] = {
    "Point":        {"radius": 6, "color": "#3388ff", "fillColor": "#3388ff", "fillOpacity": 0.7, "weight": 1},
    "LineString":   {"color": "#e63946", "weight": 2, "opacity": 0.9},
    "Polygon":      {"color": "#2a9d8f", "weight": 1.5, "fillColor": "#2a9d8f", "fillOpacity": 0.4},
    "default":      {"color": "#3388ff", "weight": 1.5, "fillColor": "#3388ff", "fillOpacity": 0.5},
}


class VectorVisualizer:
    """Handles all vector data visualizations.

    Args:
        config: The master :class:`~geoviz.models.GeoVizConfig` instance.

    Example::

        >>> vis = VectorVisualizer(config)
        >>> m = vis.create_folium_map(Path("cities.geojson"))
    """

    def __init__(self, config: GeoVizConfig) -> None:
        self.config = config

    # ------------------------------------------------------------------ #
    # Public methods                                                        #
    # ------------------------------------------------------------------ #

    def load_vector(
        self,
        path: Path,
        layer: Optional[str] = None,
        bbox: Optional[Tuple[float, float, float, float]] = None,
        perf: Optional[PerformanceProfile] = None,
    ) -> Any:
        """Load a vector file into a GeoDataFrame.

        Supports: GeoJSON, Shapefile, GeoPackage, KML, GPX, GeoParquet,
        FlatGeobuf, CSV (with lat/lon columns), TopoJSON.

        Args:
            path: Path to the vector file.
            layer: Layer name for multi-layer formats.
            bbox: Optional ``(xmin, ymin, xmax, ymax)`` spatial filter.
            perf: Performance profile (controls row limit).

        Returns:
            :class:`geopandas.GeoDataFrame`

        Raises:
            NoDataError: The layer contains zero features.
            GeoVizError: Any other read failure.

        Example::

            >>> gdf = vis.load_vector(Path("roads.gpkg"), layer="primary")
        """
        import geopandas as gpd  # type: ignore[import]

        perf = perf or self.config.performance
        max_rows = perf.max_features

        ext = path.suffix.lower()

        try:
            if ext in (".parquet", ".geoparquet"):
                gdf = gpd.read_parquet(str(path))
            elif ext == ".csv":
                gdf = self._load_csv(path)
            else:
                read_kw: Dict[str, Any] = {}
                if layer:
                    read_kw["layer"] = layer
                if bbox:
                    read_kw["bbox"] = bbox
                if max_rows:
                    read_kw["rows"] = max_rows
                gdf = gpd.read_file(str(path), **read_kw)
        except Exception as exc:
            raise GeoVizError(f"Cannot read {path.name}: {exc}") from exc

        if gdf is None or len(gdf) == 0:
            raise NoDataError(str(path))

        # Reproject to WGS84 if configured
        if self.config.auto_reproject and gdf.crs is not None:
            if gdf.crs.to_epsg() != 4326:
                logger.debug("Reprojecting from %s → EPSG:4326", gdf.crs)
                gdf = gdf.to_crs(epsg=4326)

        return gdf

    def auto_style(
        self,
        gdf: Any,
        overrides: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Build a folium style dict appropriate for *gdf*'s geometry type.

        Args:
            gdf: A :class:`geopandas.GeoDataFrame`.
            overrides: Key-value pairs that override the auto-chosen defaults.

        Returns:
            Folium path options dict.

        Example::

            >>> style = vis.auto_style(gdf, overrides={"color": "#ff0000"})
        """
        geom_types = gdf.geometry.geom_type.dropna().unique().tolist()
        dominant = geom_types[0] if geom_types else "default"
        # Normalise multi-types → base type
        for base in ("Polygon", "LineString", "Point"):
            if any(base in g for g in geom_types):
                dominant = base
                break

        style = dict(_DEFAULT_STYLES.get(dominant, _DEFAULT_STYLES["default"]))
        if overrides:
            style.update(overrides)
        return style

    def create_folium_map(
        self,
        path: Path,
        layer: Optional[str] = None,
        style: Optional[Dict[str, Any]] = None,
        zoom: Optional[int] = None,
        perf: Optional[PerformanceProfile] = None,
        map_options: Optional[MapOptions] = None,
        bbox: Optional[Tuple[float, float, float, float]] = None,
    ) -> Any:
        """Build an interactive :class:`folium.Map` for a vector file.

        Args:
            path: Vector file path.
            layer: Layer name for multi-layer files.
            style: Folium path options overrides.
            zoom: Override auto-zoom.
            perf: Performance profile.
            map_options: Map display options.
            bbox: Spatial filter.

        Returns:
            :class:`folium.Map`

        Example::

            >>> m = vis.create_folium_map(Path("cities.geojson"), zoom=6)
            >>> m.save("cities.html")
        """
        import folium  # type: ignore[import]
        from folium.plugins import MarkerCluster  # type: ignore[import]

        from geoviz.themes import ThemeManager

        mopts = map_options or self.config.map_options
        perf = perf or self.config.performance

        gdf = self.load_vector(path, layer=layer, bbox=bbox, perf=perf)
        gdf = validate_geometry(gdf, repair=True)

        # Simplify if data is large
        if len(gdf) > 10_000 and perf.simplify_tolerance == 0.0:
            logger.debug("Auto-simplifying %d features", len(gdf))
            gdf = simplify_geometry_smart(gdf)

        bounds = tuple(float(x) for x in gdf.total_bounds)  # xmin,ymin,xmax,ymax
        center_lat = (bounds[1] + bounds[3]) / 2
        center_lon = (bounds[0] + bounds[2]) / 2
        auto_zoom = zoom or mopts.zoom or get_optimal_zoom(bounds)

        theme_mgr = ThemeManager()
        tiles, attr = theme_mgr.get_tiles(mopts.theme.value)

        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=auto_zoom,
            tiles=tiles,
            attr=attr,
            prefer_canvas=True,
        )

        final_style = self.auto_style(gdf, overrides=style)
        use_clustering = (style or {}).pop("clustering", False) or False

        geom_types = gdf.geometry.geom_type.dropna().unique().tolist()
        is_point = any("Point" in g for g in geom_types)

        if is_point and use_clustering:
            mc = MarkerCluster().add_to(m)
            for _, row in gdf.iterrows():
                if row.geometry is None:
                    continue
                lon, lat = row.geometry.x, row.geometry.y
                popup_html = self._build_popup(row)
                folium.CircleMarker(
                    location=[lat, lon],
                    radius=final_style.get("radius", 6),
                    color=final_style.get("color", "#3388ff"),
                    fill=True,
                    fill_color=final_style.get("fillColor", "#3388ff"),
                    fill_opacity=final_style.get("fillOpacity", 0.7),
                    popup=folium.Popup(popup_html, max_width=300),
                ).add_to(mc)
        else:
            # Use GeoJson layer for non-point or non-clustered features
            def style_function(feature: Any) -> Dict[str, Any]:
                return final_style

            popup_fields = [c for c in gdf.columns if c != "geometry"][:8]
            tooltip = folium.GeoJsonTooltip(
                fields=popup_fields,
                labels=True,
                sticky=False,
            ) if popup_fields else None

            folium.GeoJson(
                gdf,
                style_function=style_function,
                tooltip=tooltip,
                name=layer or path.stem,
            ).add_to(m)

        if mopts.layer_control:
            folium.LayerControl().add_to(m)
        if mopts.scale_bar:
            folium.plugins.MeasureControl(position="bottomleft").add_to(m)  # type: ignore[attr-defined]

        # Fit bounds
        m.fit_bounds([[bounds[1], bounds[0]], [bounds[3], bounds[2]]])

        return m

    def create_static_map(
        self,
        path: Path,
        layer: Optional[str] = None,
        style: Optional[Dict[str, Any]] = None,
        figsize: Tuple[int, int] = (12, 8),
        dpi: int = 150,
        output: Optional[Path] = None,
    ) -> Any:
        """Render a static matplotlib figure.

        Args:
            path: Vector file path.
            layer: Layer name.
            style: matplotlib plot kwargs (color, edgecolor, linewidth, …).
            figsize: Figure size in inches.
            dpi: Image resolution.
            output: Save to this path if provided.

        Returns:
            :class:`matplotlib.figure.Figure`

        Example::

            >>> fig = vis.create_static_map(Path("countries.gpkg"))
            >>> fig.savefig("countries.png", dpi=150)
        """
        import matplotlib.pyplot as plt  # type: ignore[import]

        gdf = self.load_vector(path, layer=layer)
        fig, ax = plt.subplots(figsize=figsize, dpi=dpi)

        plot_kwargs: Dict[str, Any] = {
            "ax": ax,
            "edgecolor": style.get("edgecolor", "white") if style else "white",
            "linewidth": style.get("linewidth", 0.3) if style else 0.3,
        }
        if style and "color" in style:
            plot_kwargs["color"] = style["color"]
        if style and "cmap" in style:
            plot_kwargs["cmap"] = style["cmap"]

        gdf.plot(**plot_kwargs)
        ax.set_title(path.stem.replace("_", " ").title())
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        fig.tight_layout()

        if output:
            fig.savefig(str(output), dpi=dpi, bbox_inches="tight")
        return fig

    def export_to_html(self, path: Path, output: Path, **kwargs: Any) -> Path:
        """Save a self-contained HTML viewer.

        Args:
            path: Vector file.
            output: Destination HTML path.
            **kwargs: Forwarded to :meth:`create_folium_map`.

        Returns:
            Path to the saved HTML file.
        """
        m = self.create_folium_map(path, **kwargs)
        output.parent.mkdir(parents=True, exist_ok=True)
        m.save(str(output))
        return output

    # ------------------------------------------------------------------ #
    # Private helpers                                                       #
    # ------------------------------------------------------------------ #

    def _load_csv(self, path: Path) -> Any:
        import geopandas as gpd  # type: ignore[import]
        import pandas as pd
        from shapely.geometry import Point

        df = pd.read_csv(str(path))
        lat_col = next((c for c in df.columns if c.lower() in ("lat", "latitude", "y")), None)
        lon_col = next((c for c in df.columns if c.lower() in ("lon", "lng", "longitude", "x")), None)
        if not lat_col or not lon_col:
            raise GeoVizError(
                f"CSV {path.name} must have lat/lon columns. "
                f"Found: {list(df.columns)}"
            )
        geom = [Point(row[lon_col], row[lat_col]) for _, row in df.iterrows()]
        return gpd.GeoDataFrame(df, geometry=geom, crs="EPSG:4326")

    @staticmethod
    def _build_popup(row: Any) -> str:
        parts = ["<table style='font-family:sans-serif;font-size:12px'>"]
        for k, v in row.items():
            if k == "geometry":
                continue
            parts.append(f"<tr><th>{k}</th><td>{v}</td></tr>")
        parts.append("</table>")
        return "".join(parts)
