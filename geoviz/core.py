"""Core GeoViz orchestrator class."""

from __future__ import annotations

import logging
import webbrowser
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from geoviz.exceptions import (
    ConfigError,
    GeoVizError,
    NoDataError,
    UnsupportedFormatError,
)
from geoviz.models import (
    ComparisonConfig,
    ExportOptions,
    GeoVizConfig,
    LayerMetadata,
    MapOptions,
    MapTheme,
    OutputFormat,
    PerformanceProfile,
    VectorStyle,
)
from geoviz.utils import detect_file_type, get_bounds_safe, get_optimal_zoom

logger = logging.getLogger(__name__)

# Formats dispatched to each handler
_VECTOR_FORMATS = {
    "geojson", "shapefile", "geopackage", "kml", "gpx",
    "flatgeobuf", "geoparquet", "csv", "topojson",
}
_RASTER_FORMATS = {
    "geotiff", "netcdf", "hdf5", "vrt", "erdas_img",
    "ascii_grid", "xyz", "zarr", "png", "jpeg", "jp2",
}


class GeoViz:
    """Main orchestrator for geoviz visualizations.

    The ``GeoViz`` class is the primary programmatic API. It detects
    file types, delegates to specialist handlers, and produces interactive
    :class:`folium.Map` objects (or static image files).

    Args:
        config: Optional :class:`~geoviz.models.GeoVizConfig` instance.
            If ``None``, a default config is created. Pass a config object
            to override defaults programmatically; alternatively set
            ``GEOVIZ_*`` environment variables.
        theme: Short-cut to set ``config.theme``. Ignored when *config*
            is supplied explicitly.
        output_dir: Short-cut to set ``config.output_dir``.
        verbose: Enable debug logging.

    Example::

        >>> from geoviz import GeoViz
        >>> gv = GeoViz(theme="dark")
        >>> m = gv.view("cities.geojson")
        >>> m.save("cities.html")
    """

    def __init__(
        self,
        config: Optional[GeoVizConfig] = None,
        *,
        theme: str = "light",
        output_dir: Union[str, Path, None] = None,
        verbose: bool = False,
    ) -> None:
        if config is not None:
            self.config = config
        else:
            try:
                theme_enum = MapTheme(theme)
            except ValueError:
                raise ConfigError(
                    f"Unknown theme {theme!r}. Choose from: "
                    + ", ".join(m.value for m in MapTheme),
                    config_key="theme",
                )
            self.config = GeoVizConfig(
                theme=theme_enum,
                output_dir=Path(output_dir) if output_dir else Path("."),
                verbose=verbose,
            )

        if verbose or self.config.verbose:
            logging.basicConfig(level=logging.DEBUG)
        else:
            logging.basicConfig(level=logging.INFO)

        # Layer cache: path → (metadata, map_object)
        self._cache: Dict[str, Any] = {}

    # ------------------------------------------------------------------ #
    # Primary public API                                                   #
    # ------------------------------------------------------------------ #

    def view(
        self,
        source: Union[str, Path],
        *,
        layer: Optional[str] = None,
        style: Optional[Dict[str, Any]] = None,
        zoom: Optional[int] = None,
        output: Optional[Union[str, Path]] = None,
        open_browser: Optional[bool] = None,
        performance: Optional[PerformanceProfile] = None,
        map_options: Optional[MapOptions] = None,
        **kwargs: Any,
    ) -> Any:
        """Visualize a geospatial file.

        Auto-detects the file type and dispatches to the correct handler.
        Returns a :class:`folium.Map` in all cases.

        Args:
            source: Path to a geospatial file.
            layer: Layer name for multi-layer formats (GPKG, KML, etc.).
            style: Style overrides. For vectors: folium path options dict.
                For rasters: ``{"colormap": "terrain", "vmin": 0}``.
            zoom: Override the auto-calculated zoom level.
            output: Save the map to this path. Extension determines format
                (``.html``, ``.png``).
            open_browser: Open the result in the system browser. Defaults
                to ``self.config.open_browser``.
            performance: Override performance settings for this call.
            map_options: Override map display settings for this call.
            **kwargs: Forwarded to the format-specific handler.

        Returns:
            :class:`folium.Map` instance.

        Raises:
            UnsupportedFormatError: File format not supported.
            GeoVizError: Any other visualization failure.

        Example::

            >>> m = gv.view("data/roads.gpkg", layer="primary_roads",
            ...              style={"color": "#cc0000", "weight": 3})
        """
        path = Path(source)
        if not path.exists():
            raise GeoVizError(f"File not found: {path}")

        perf = performance or self.config.performance
        mopts = map_options or self.config.map_options
        fmt = detect_file_type(path)
        logger.info("Detected format: %s → %s", path.name, fmt)

        cache_key = str(path.resolve())
        if self.config.cache_enabled and cache_key in self._cache:
            logger.debug("Cache hit for %s", cache_key)
            folium_map = self._cache[cache_key]
        elif fmt in _VECTOR_FORMATS:
            folium_map = self._view_vector(
                path, layer=layer, style=style, zoom=zoom,
                perf=perf, mopts=mopts, **kwargs
            )
        elif fmt in _RASTER_FORMATS:
            folium_map = self._view_raster(
                path, style=style, zoom=zoom,
                perf=perf, mopts=mopts, **kwargs
            )
        elif fmt == "pmtiles":
            folium_map = self._view_pmtiles(
                path, zoom=zoom, mopts=mopts, **kwargs
            )
        else:
            raise UnsupportedFormatError(
                fmt, list(_VECTOR_FORMATS | _RASTER_FORMATS | {"pmtiles"})
            )

        if self.config.cache_enabled:
            self._cache[cache_key] = folium_map

        if output is not None:
            self._save(folium_map, Path(output))

        should_open = open_browser if open_browser is not None else self.config.open_browser
        if should_open and output:
            webbrowser.open(str(Path(output).resolve()))

        return folium_map

    def compare(
        self,
        source_a: Union[str, Path],
        source_b: Union[str, Path],
        *,
        comparison_config: Optional[ComparisonConfig] = None,
        output: Optional[Union[str, Path]] = None,
        **kwargs: Any,
    ) -> Any:
        """Generate a side-by-side or swipe comparison of two layers.

        Args:
            source_a: First geospatial file.
            source_b: Second geospatial file.
            comparison_config: Options for the comparison layout.
            output: Save the comparison map to this path.
            **kwargs: Forwarded to :meth:`view` for each source.

        Returns:
            :class:`folium.Map` with both layers and a comparison control.

        Example::

            >>> m = gv.compare("before.tif", "after.tif",
            ...                 output="comparison.html")
        """
        from geoviz.comparison import ComparisonViewer

        cfg = comparison_config or ComparisonConfig()
        viewer = ComparisonViewer(self.config)
        result = viewer.compare(
            Path(source_a), Path(source_b), cfg=cfg, **kwargs
        )
        if output:
            self._save(result, Path(output))
        return result

    def profile(
        self,
        source: Union[str, Path],
        layer: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate a data quality and statistics report for a file.

        Args:
            source: Path to the geospatial file.
            layer: Layer name for multi-layer formats.

        Returns:
            Dict containing: ``format``, ``crs``, ``bounds``, ``feature_count``,
            ``geometry_types``, ``field_stats``, ``file_size``,
            and ``quality_issues``.

        Example::

            >>> report = gv.profile("buildings.gpkg")
            >>> print(report["feature_count"])
            48320
        """
        from geoviz.utils import (
            detect_file_type,
            estimate_feature_count,
            format_bytes,
            get_bounds_safe,
            get_crs_from_file,
        )

        path = Path(source)
        fmt = detect_file_type(path)
        file_size = path.stat().st_size
        bounds = get_bounds_safe(path, layer=layer)
        crs = get_crs_from_file(path)
        feat_count = estimate_feature_count(path, layer=layer)

        report: Dict[str, Any] = {
            "path": str(path),
            "format": fmt,
            "file_size": format_bytes(file_size),
            "file_size_bytes": file_size,
            "crs": crs,
            "bounds": bounds,
            "feature_count": feat_count,
            "layer": layer,
        }

        # Attempt deeper stats for vector files
        if fmt in _VECTOR_FORMATS:
            report.update(self._vector_profile(path, layer=layer))
        elif fmt in _RASTER_FORMATS:
            report.update(self._raster_profile(path))

        return report

    def serve(
        self,
        source: Union[str, Path],
        host: str = "localhost",
        port: int = 8765,
        open_browser: bool = True,
    ) -> None:
        """Start a local tile server and open the visualization in a browser.

        Requires the ``server`` extra (``pip install geoviz[server]``).

        Args:
            source: Path to the geospatial file.
            host: Bind address for the server.
            port: Port to listen on.
            open_browser: Automatically open the browser.

        Raises:
            MissingDependencyError: ``flask`` or ``localtileserver`` missing.

        Example::

            >>> gv.serve("large_raster.tif", port=8080)
        """
        from geoviz.utils import safe_import

        flask = safe_import("flask", feature="serve", install_cmd="pip install geoviz[server]")

        app = flask.Flask(__name__)

        @app.route("/")
        def index():  # type: ignore[return]
            m = self.view(source)
            return m._repr_html_()

        url = f"http://{host}:{port}"
        logger.info("Serving at %s – press Ctrl+C to stop", url)
        if open_browser:
            webbrowser.open(url)
        app.run(host=host, port=port, debug=False)

    def animate(
        self,
        sources: List[Union[str, Path]],
        *,
        duration_ms: int = 500,
        output: Optional[Union[str, Path]] = None,
        **kwargs: Any,
    ) -> Any:
        """Create a time-series animation from a list of geospatial files.

        Each file in *sources* becomes one frame in the animation.

        Args:
            sources: Ordered list of file paths (one per time step).
            duration_ms: Milliseconds per frame.
            output: Save the animation to this HTML path.
            **kwargs: Forwarded to :meth:`view` for each frame.

        Returns:
            :class:`folium.Map` with a TimestampedGeoJson or similar control.

        Example::

            >>> m = gv.animate(["jan.geojson","feb.geojson","mar.geojson"],
            ...                 output="animation.html")
        """
        import folium
        from folium.plugins import TimestampedGeoJson

        features_list: list[dict[str, Any]] = []
        for i, src in enumerate(sources):
            path = Path(src)
            try:
                import geopandas as gpd  # type: ignore[import]

                gdf = gpd.read_file(str(path))
                timestamp = f"2024-{i+1:02d}-01T00:00:00"
                for _, row in gdf.iterrows():
                    feat = row.__geo_interface__
                    feat["properties"] = dict(row.drop("geometry")) if hasattr(row, "drop") else {}
                    feat["properties"]["times"] = [timestamp] * 1
                    features_list.append(feat)
            except Exception as exc:
                logger.warning("Skipping %s: %s", path.name, exc)

        bounds = get_bounds_safe(Path(sources[0])) if sources else (-180, -90, 180, 90)
        if bounds:
            center = [(bounds[1] + bounds[3]) / 2, (bounds[0] + bounds[2]) / 2]
            zoom = get_optimal_zoom(bounds)
        else:
            center = [0, 0]
            zoom = 2

        m = folium.Map(location=center, zoom_start=zoom)
        TimestampedGeoJson(
            {"type": "FeatureCollection", "features": features_list},
            period=f"P1M",
            duration=f"P1M",
            auto_play=True,
            loop=True,
            max_speed=5,
            loop_button=True,
            time_slider_drag_update=True,
        ).add_to(m)

        if output:
            self._save(m, Path(output))

        return m

    def get_metadata(
        self,
        source: Union[str, Path],
        layer: Optional[str] = None,
    ) -> LayerMetadata:
        """Return :class:`~geoviz.models.LayerMetadata` for a file.

        Args:
            source: Path to the geospatial file.
            layer: Layer name for multi-layer formats.

        Returns:
            Populated :class:`LayerMetadata` instance.

        Example::

            >>> meta = gv.get_metadata("roads.gpkg")
            >>> print(meta.feature_count)
            8192
        """
        from geoviz.models import GeometryType
        from geoviz.utils import (
            detect_file_type,
            estimate_feature_count,
            format_bytes,
            get_bounds_safe,
            get_crs_from_file,
        )

        path = Path(source)
        fmt = detect_file_type(path)
        bounds = get_bounds_safe(path, layer=layer)
        crs = get_crs_from_file(path)
        feat_count = estimate_feature_count(path, layer=layer)
        file_size = path.stat().st_size

        # Determine geometry type for vectors
        geom_type = GeometryType.UNKNOWN
        fields: Optional[Dict[str, str]] = None
        if fmt in _VECTOR_FORMATS:
            try:
                import geopandas as gpd  # type: ignore[import]

                kw: dict[str, Any] = {}
                if layer:
                    kw["layer"] = layer
                gdf = gpd.read_file(str(path), rows=1, **kw)
                if len(gdf) and gdf.geometry.iloc[0] is not None:
                    geom_type = GeometryType(
                        gdf.geometry.geom_type.iloc[0]
                        if hasattr(gdf.geometry.geom_type, "iloc")
                        else str(gdf.geometry.geom_type)
                    )
                fields = {
                    col: str(gdf[col].dtype)
                    for col in gdf.columns
                    if col != "geometry"
                }
            except Exception:
                pass

        return LayerMetadata(
            name=layer or path.stem,
            layer_type=(
                "raster" if fmt in _RASTER_FORMATS
                else "pmtiles" if fmt == "pmtiles"
                else "vector"
            ),
            geometry_type=geom_type,
            crs=crs,
            bounds=bounds,
            feature_count=feat_count,
            file_size_bytes=file_size,
            fields=fields,
        )

    def clear_cache(self) -> int:
        """Clear the in-memory layer cache.

        Returns:
            Number of entries cleared.

        Example::

            >>> n = gv.clear_cache()
            >>> print(f"Cleared {n} entries")
        """
        n = len(self._cache)
        self._cache.clear()
        return n

    # ------------------------------------------------------------------ #
    # Private helpers                                                      #
    # ------------------------------------------------------------------ #

    def _view_vector(
        self,
        path: Path,
        *,
        layer: Optional[str],
        style: Optional[Dict[str, Any]],
        zoom: Optional[int],
        perf: PerformanceProfile,
        mopts: MapOptions,
        **kwargs: Any,
    ) -> Any:
        from geoviz.vector import VectorVisualizer

        vis = VectorVisualizer(self.config)
        return vis.create_folium_map(
            path,
            layer=layer,
            style=style,
            zoom=zoom,
            perf=perf,
            map_options=mopts,
            **kwargs,
        )

    def _view_raster(
        self,
        path: Path,
        *,
        style: Optional[Dict[str, Any]],
        zoom: Optional[int],
        perf: PerformanceProfile,
        mopts: MapOptions,
        **kwargs: Any,
    ) -> Any:
        from geoviz.raster import RasterVisualizer

        vis = RasterVisualizer(self.config)
        return vis.create_interactive_overlay(
            path,
            style=style,
            zoom=zoom,
            perf=perf,
            map_options=mopts,
            **kwargs,
        )

    def _view_pmtiles(
        self,
        path: Path,
        *,
        zoom: Optional[int],
        mopts: MapOptions,
        **kwargs: Any,
    ) -> Any:
        from geoviz.pmtiles import PMTilesViewer
        
        viewer = PMTilesViewer(self.config)
        meta = viewer.load_metadata(path)
        
        logger.info(f"PMTiles type: {'Raster' if meta['is_raster'] else 'Vector' if meta['is_vector'] else 'Unknown'}")
        
        # Create the appropriate viewer
        m = viewer.create_leaflet_viewer(path, zoom=zoom, map_options=mopts, **kwargs)
        
        return m
        
        
        
    def _view_raster_pmtiles(
        self,
        path: Path,
        zoom: Optional[int],
        mopts: MapOptions,
        **kwargs: Any,
    ) -> Any:
        """Handle raster PMTiles by starting a local tile server."""
        import folium
        import threading
        import http.server
        import socketserver
        from geoviz.themes import ThemeManager
        
        # Parse metadata
        import struct
        with open(path, "rb") as fh:
            header = fh.read(127)
            min_lon = struct.unpack_from("<i", header, 102)[0] / 1e7
            min_lat = struct.unpack_from("<i", header, 106)[0] / 1e7
            max_lon = struct.unpack_from("<i", header, 110)[0] / 1e7
            max_lat = struct.unpack_from("<i", header, 114)[0] / 1e7
            bounds = (min_lon, min_lat, max_lon, max_lat)
            center_lat = (bounds[1] + bounds[3]) / 2
            center_lon = (bounds[0] + bounds[2]) / 2
        
        # Start a simple HTTP server to serve the PMTiles file
        import os
        os.chdir(path.parent)
        
        class PMTilesHandler(http.server.SimpleHTTPRequestHandler):
            def end_headers(self):
                self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Access-Control-Allow-Methods', 'GET')
                super().end_headers()
            
            def log_message(self, format, *args):
                pass  # Suppress logs
        
        PORT = 8765
        handler = PMTilesHandler
        
        # Check if server is already running
        if not hasattr(self, '_pmtiles_server'):
            self._pmtiles_server = socketserver.TCPServer(("", PORT), handler)
            server_thread = threading.Thread(target=self._pmtiles_server.serve_forever)
            server_thread.daemon = True
            server_thread.start()
            logger.info(f"PMTiles server started on port {PORT}")
        
        # Create map
        theme_mgr = ThemeManager()
        tiles, attr = theme_mgr.get_tiles(mopts.theme.value)
        
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=zoom or 12,
            tiles=tiles,
            attr=attr,
        )
        
        # Add raster tile layer
        tile_url = f"http://localhost:{PORT}/{path.name}" + "/{z}/{x}/{y}"
        
        folium.TileLayer(
            tiles=tile_url,
            attr="NDRE Tiles",
            name="NDRE Raster",
            overlay=True,
            control=True,
            opacity=0.85,
            tms=False
        ).add_to(m)
        
        folium.LayerControl().add_to(m)
        m.fit_bounds([[bounds[1], bounds[0]], [bounds[3], bounds[2]]])
        
        return m
        
        
        
        

    def _vector_profile(
        self,
        path: Path,
        layer: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Compute extra statistics for vector files."""
        stats: Dict[str, Any] = {
            "geometry_types": [],
            "field_stats": {},
            "quality_issues": [],
        }
        try:
            import geopandas as gpd  # type: ignore[import]

            kw: dict[str, Any] = {}
            if layer:
                kw["layer"] = layer
            limit = self.config.performance.max_features or 10_000
            gdf = gpd.read_file(str(path), rows=limit, **kw)

            stats["geometry_types"] = gdf.geometry.geom_type.unique().tolist()
            invalid = (~gdf.geometry.is_valid).sum()
            null_geoms = gdf.geometry.isna().sum()
            if invalid:
                stats["quality_issues"].append(f"{invalid} invalid geometries")
            if null_geoms:
                stats["quality_issues"].append(f"{null_geoms} null geometries")

            for col in gdf.select_dtypes(include=["number"]).columns:
                s = gdf[col]
                stats["field_stats"][col] = {
                    "min": float(s.min()),
                    "max": float(s.max()),
                    "mean": float(s.mean()),
                    "null_count": int(s.isna().sum()),
                }
        except Exception as exc:
            logger.debug("Vector profile failed: %s", exc)
        return stats

    def _raster_profile(self, path: Path) -> Dict[str, Any]:
        """Compute extra statistics for raster files."""
        stats: Dict[str, Any] = {
            "band_count": None,
            "dtype": None,
            "nodata": None,
            "band_stats": {},
            "quality_issues": [],
        }
        try:
            import rasterio  # type: ignore[import]
            import numpy as np

            with rasterio.open(str(path)) as ds:
                stats["band_count"] = ds.count
                stats["dtype"] = str(ds.dtypes[0])
                stats["nodata"] = ds.nodata
                stats["width"] = ds.width
                stats["height"] = ds.height
                stats["crs"] = str(ds.crs)
                for i in range(1, min(ds.count + 1, 4)):
                    data = ds.read(i).astype(float)
                    mask = data == ds.nodata if ds.nodata is not None else np.zeros_like(data, bool)
                    valid = data[~mask]
                    if valid.size:
                        stats["band_stats"][f"band_{i}"] = {
                            "min": float(valid.min()),
                            "max": float(valid.max()),
                            "mean": float(valid.mean()),
                            "std": float(valid.std()),
                        }
        except Exception as exc:
            logger.debug("Raster profile failed: %s", exc)
        return stats

    def _save(self, m: Any, output: Path) -> None:
        """Save a folium map to an HTML or PNG file."""
        output.parent.mkdir(parents=True, exist_ok=True)
        suffix = output.suffix.lower()
        if suffix == ".html":
            m.save(str(output))
            logger.info("Saved HTML map → %s", output)
        elif suffix in (".png", ".jpg", ".jpeg"):
            # Attempt headless render via playwright or selenium
            html_tmp = output.with_suffix(".tmp.html")
            m.save(str(html_tmp))
            try:
                from playwright.sync_api import sync_playwright  # type: ignore[import]

                with sync_playwright() as p:
                    browser = p.chromium.launch()
                    page = browser.new_page()
                    page.goto(f"file://{html_tmp.resolve()}")
                    page.wait_for_load_state("networkidle")
                    page.screenshot(path=str(output))
                    browser.close()
            except ImportError:
                logger.warning(
                    "playwright not installed; saving HTML instead of PNG. "
                    "Install with: pip install playwright && playwright install chromium"
                )
                import shutil

                shutil.move(str(html_tmp), str(output.with_suffix(".html")))
                return
            finally:
                if html_tmp.exists():
                    html_tmp.unlink()
            logger.info("Saved PNG → %s", output)
        else:
            m.save(str(output))
