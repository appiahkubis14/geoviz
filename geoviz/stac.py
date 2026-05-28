"""STAC catalog browsing and visualization for geoviz."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from geoviz.exceptions import GeoVizError, MissingDependencyError, NetworkError
from geoviz.models import GeoVizConfig
from geoviz.utils import safe_import

logger = logging.getLogger(__name__)

# Well-known STAC API endpoints
KNOWN_CATALOGS: Dict[str, str] = {
    "earth-search":    "https://earth-search.aws.element84.com/v1",
    "planetary-computer": "https://planetarycomputer.microsoft.com/api/stac/v1",
    "usgs-landsat":    "https://landsatlook.usgs.gov/stac-server",
}


class STACViewer:
    """Browse and visualize STAC (SpatioTemporal Asset Catalog) collections.

    Args:
        config: The master :class:`~geoviz.models.GeoVizConfig` instance.
        catalog_url: STAC API root URL. Defaults to Earth Search.

    Example::

        >>> viewer = STACViewer(config, catalog_url="earth-search")
        >>> items = viewer.search_items(bbox=(-74, 40, -73, 41), max_items=5)
    """

    def __init__(
        self,
        config: GeoVizConfig,
        catalog_url: str = "earth-search",
    ) -> None:
        self.config = config
        self.catalog_url = KNOWN_CATALOGS.get(catalog_url, catalog_url)
        self._client: Any = None

    # ------------------------------------------------------------------ #
    # Catalog connection                                                    #
    # ------------------------------------------------------------------ #

    def _get_client(self) -> Any:
        """Return a connected pystac_client.Client, creating it if needed."""
        if self._client is None:
            pystac_client = safe_import(
                "pystac_client",
                feature="STAC browsing",
                install_cmd="pip install geoviz[cloud]",
            )
            try:
                self._client = pystac_client.Client.open(self.catalog_url)
                logger.info("Connected to STAC catalog: %s", self.catalog_url)
            except Exception as exc:
                raise NetworkError(self.catalog_url) from exc
        return self._client

    def browse_catalog(self) -> List[Dict[str, Any]]:
        """List all collections in the STAC catalog.

        Returns:
            List of dicts with ``id``, ``title``, ``description``,
            ``spatial_extent``, and ``temporal_extent``.

        Raises:
            NetworkError: Cannot connect to the STAC API.

        Example::

            >>> collections = viewer.browse_catalog()
            >>> for c in collections[:5]:
            ...     print(c["id"], c["title"])
        """
        client = self._get_client()
        results = []
        try:
            for coll in client.get_collections():
                entry: Dict[str, Any] = {
                    "id": coll.id,
                    "title": getattr(coll, "title", coll.id),
                    "description": getattr(coll, "description", "")[:200],
                }
                # Spatial extent
                if hasattr(coll, "extent") and coll.extent.spatial:
                    entry["spatial_extent"] = coll.extent.spatial.bboxes[0] if coll.extent.spatial.bboxes else None
                # Temporal extent
                if hasattr(coll, "extent") and coll.extent.temporal:
                    intervals = coll.extent.temporal.intervals
                    if intervals and intervals[0]:
                        entry["temporal_extent"] = [str(t) for t in intervals[0] if t]
                results.append(entry)
        except Exception as exc:
            logger.warning("Error browsing catalog: %s", exc)
        return results

    def search_items(
        self,
        collections: Optional[List[str]] = None,
        bbox: Optional[Tuple[float, float, float, float]] = None,
        datetime_range: Optional[str] = None,
        max_cloud_cover: Optional[float] = None,
        max_items: int = 20,
    ) -> List[Any]:
        """Search for STAC items matching the given criteria.

        Args:
            collections: Collection IDs to search. ``None`` = all.
            bbox: Bounding box ``(xmin, ymin, xmax, ymax)``.
            datetime_range: ISO 8601 interval string e.g.
                ``"2023-01-01/2023-12-31"``.
            max_cloud_cover: Maximum cloud cover percentage (0–100).
                Only applied when the property ``eo:cloud_cover`` exists.
            max_items: Maximum results to return.

        Returns:
            List of :class:`pystac.Item` objects.

        Example::

            >>> items = viewer.search_items(
            ...     collections=["sentinel-2-l2a"],
            ...     bbox=(-74.1, 40.6, -73.7, 40.9),
            ...     max_cloud_cover=20,
            ... )
        """
        client = self._get_client()
        search_kw: Dict[str, Any] = {"max_items": max_items}
        if collections:
            search_kw["collections"] = collections
        if bbox:
            search_kw["bbox"] = bbox
        if datetime_range:
            search_kw["datetime"] = datetime_range

        try:
            search = client.search(**search_kw)
            items = list(search.items())
        except Exception as exc:
            raise GeoVizError(f"STAC search failed: {exc}") from exc

        # Filter by cloud cover
        if max_cloud_cover is not None:
            filtered = []
            for item in items:
                cc = item.properties.get("eo:cloud_cover")
                if cc is None or float(cc) <= max_cloud_cover:
                    filtered.append(item)
            items = filtered

        return items[:max_items]

    def preview_item(
        self,
        item: Any,
        output: Optional[Path] = None,
    ) -> Any:
        """Create a folium map showing a STAC item's footprint and thumbnail.

        Args:
            item: A :class:`pystac.Item` object.
            output: Save the map to this HTML path.

        Returns:
            :class:`folium.Map`

        Example::

            >>> items = viewer.search_items(bbox=(-74,40,-73,41), max_items=1)
            >>> m = viewer.preview_item(items[0])
        """
        import folium  # type: ignore[import]

        from geoviz.themes import ThemeManager
        from geoviz.utils import get_optimal_zoom

        geom = item.geometry
        bbox = item.bbox  # [xmin, ymin, xmax, ymax]
        center = [(bbox[1] + bbox[3]) / 2, (bbox[0] + bbox[2]) / 2]
        zoom = get_optimal_zoom(tuple(bbox))

        theme_mgr = ThemeManager()
        tiles, attr = theme_mgr.get_tiles(self.config.map_options.theme.value)
        m = folium.Map(location=center, zoom_start=zoom, tiles=tiles, attr=attr)

        # Footprint
        if geom:
            folium.GeoJson(
                geom,
                style_function=lambda _: {
                    "color": "#ff6600",
                    "weight": 2,
                    "fillOpacity": 0.15,
                },
                tooltip=f"ID: {item.id}\nDate: {item.datetime}",
            ).add_to(m)

        # Thumbnail overlay if available
        thumbnail_href = None
        for key in ("thumbnail", "overview", "rendered_preview"):
            if key in item.assets:
                thumbnail_href = item.assets[key].href
                break

        if thumbnail_href:
            folium.raster_layers.ImageOverlay(
                image=thumbnail_href,
                bounds=[[bbox[1], bbox[0]], [bbox[3], bbox[2]]],
                opacity=0.8,
                name="Thumbnail",
            ).add_to(m)

        # Info panel
        props = item.properties or {}
        cloud = props.get("eo:cloud_cover", "N/A")
        info_html = f"""
        <div style='position:fixed;top:10px;right:10px;z-index:9999;
                    background:white;padding:10px 14px;border-radius:8px;
                    box-shadow:2px 2px 8px rgba(0,0,0,0.2);font-family:sans-serif;
                    font-size:13px;max-width:280px'>
          <b>{item.id}</b><br>
          Date: {item.datetime}<br>
          Cloud cover: {cloud}%<br>
          Collection: {item.collection_id or 'unknown'}
        </div>
        """
        m.get_root().html.add_child(folium.Element(info_html))
        folium.LayerControl().add_to(m)

        if output:
            output.parent.mkdir(parents=True, exist_ok=True)
            m.save(str(output))

        return m

    def load_asset(
        self,
        item: Any,
        asset_key: str = "visual",
        output: Optional[Path] = None,
    ) -> Any:
        """Load a STAC asset as a raster and visualize it.

        Args:
            item: :class:`pystac.Item`.
            asset_key: Asset key to load (e.g. ``"visual"``, ``"B04"``).
            output: Save HTML map to this path.

        Returns:
            :class:`folium.Map` or ``None`` if asset not available.

        Example::

            >>> m = viewer.load_asset(item, asset_key="visual")
        """
        if asset_key not in item.assets:
            available = list(item.assets.keys())
            raise GeoVizError(
                f"Asset {asset_key!r} not found. Available: {available}"
            )

        href = item.assets[asset_key].href
        logger.info("Loading STAC asset: %s", href)

        # For HTTP/HTTPS assets use rasterio's VSICURL
        if href.startswith(("http://", "https://", "s3://")):
            virtual_path = Path(f"/vsicurl/{href}") if href.startswith("http") else Path(href)
        else:
            virtual_path = Path(href)

        from geoviz.raster import RasterVisualizer

        vis = RasterVisualizer(self.config)
        try:
            m = vis.create_interactive_overlay(virtual_path)
        except Exception as exc:
            logger.warning("Could not load raster asset %s: %s", href, exc)
            return self.preview_item(item, output=output)

        if output:
            m.save(str(output))
        return m

    def timeline_view(
        self,
        items: List[Any],
        output: Optional[Path] = None,
    ) -> Any:
        """Create a temporal map showing all item footprints coloured by date.

        Args:
            items: List of :class:`pystac.Item` objects.
            output: Save the map to this path.

        Returns:
            :class:`folium.Map`

        Example::

            >>> items = viewer.search_items(
            ...     collections=["sentinel-2-l2a"],
            ...     bbox=(-74,40,-73,41))
            >>> m = viewer.timeline_view(items)
        """
        import folium  # type: ignore[import]
        import matplotlib.cm as cm  # type: ignore[import]

        from geoviz.utils import color_to_hex, get_optimal_zoom

        if not items:
            raise GeoVizError("No items provided for timeline view.")

        all_bboxes = [item.bbox for item in items if item.bbox]
        if all_bboxes:
            xmin = min(b[0] for b in all_bboxes)
            ymin = min(b[1] for b in all_bboxes)
            xmax = max(b[2] for b in all_bboxes)
            ymax = max(b[3] for b in all_bboxes)
            global_bounds = (xmin, ymin, xmax, ymax)
        else:
            global_bounds = (-180.0, -90.0, 180.0, 90.0)

        center = [
            (global_bounds[1] + global_bounds[3]) / 2,
            (global_bounds[0] + global_bounds[2]) / 2,
        ]
        zoom = get_optimal_zoom(global_bounds)
        m = folium.Map(location=center, zoom_start=zoom)

        colormap = cm.get_cmap("plasma", len(items))
        for idx, item in enumerate(items):
            if not item.geometry:
                continue
            rgba = colormap(idx)
            color = color_to_hex(tuple(int(c * 255) for c in rgba[:3]))
            dt_str = str(item.datetime) if item.datetime else "unknown"
            folium.GeoJson(
                item.geometry,
                style_function=lambda _, c=color: {
                    "color": c, "fillColor": c, "fillOpacity": 0.25, "weight": 1.5
                },
                tooltip=f"{item.id} | {dt_str}",
            ).add_to(m)

        if output:
            output.parent.mkdir(parents=True, exist_ok=True)
            m.save(str(output))
        return m
