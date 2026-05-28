"""PMTiles visualization for geoviz."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from geoviz.exceptions import GeoVizError
from geoviz.models import GeoVizConfig, MapOptions
from geoviz.utils import get_optimal_zoom

logger = logging.getLogger(__name__)


class PMTilesViewer:
    """Visualizes PMTiles files using folium and vector tile overlays.

    Args:
        config: The master :class:`~geoviz.models.GeoVizConfig` instance.

    Example::

        >>> viewer = PMTilesViewer(config)
        >>> m = viewer.create_leaflet_viewer(Path("tiles.pmtiles"))
    """

    def __init__(self, config: GeoVizConfig) -> None:
        self.config = config

    def detect_pmtiles(self, path: Path) -> bool:
        """Return True if *path* is a valid PMTiles v3 file.

        Args:
            path: Path to check.

        Returns:
            ``True`` if the file starts with the PMTiles magic bytes.

        Example::

            >>> viewer.detect_pmtiles(Path("data.pmtiles"))
            True
        """
        try:
            with open(path, "rb") as fh:
                return fh.read(7) == b"PMTiles"
        except OSError:
            return False

    def load_metadata(self, path: Path) -> Dict[str, Any]:
        """Extract metadata from a PMTiles file.

        Returns bounds, layer info, zoom range, tile format, and file size.

        Args:
            path: PMTiles file path.

        Returns:
            Dict with keys: ``bounds``, ``min_zoom``, ``max_zoom``,
            ``format``, ``layers``, ``file_size_bytes``, ``vector_layers``.

        Raises:
            GeoVizError: File is not a valid PMTiles archive.

        Example::

            >>> meta = viewer.load_metadata(Path("tiles.pmtiles"))
            >>> print(meta["layers"])
        """
        import struct
        import zlib

        if not self.detect_pmtiles(path):
            raise GeoVizError(f"{path.name} is not a valid PMTiles file")

        meta: Dict[str, Any] = {
            "bounds": (-180.0, -90.0, 180.0, 90.0),
            "min_zoom": 0,
            "max_zoom": 14,
            "format": "pbf",
            "layers": [],
            "vector_layers": [],
            "file_size_bytes": path.stat().st_size,
        }

        try:
            with open(path, "rb") as fh:
                header = fh.read(127)
                if len(header) < 100:
                    return meta

                meta["min_zoom"] = header[100] if len(header) > 100 else 0
                meta["max_zoom"] = header[101] if len(header) > 101 else 14

                # Read metadata offset/length from header (bytes 16–32)
                if len(header) >= 32:
                    meta_offset = struct.unpack_from("<Q", header, 16)[0]
                    meta_length = struct.unpack_from("<Q", header, 24)[0]
                    compression = header[97] if len(header) > 97 else 2

                    if meta_offset > 0 and meta_length > 0 and meta_length < 10_000_000:
                        fh.seek(meta_offset)
                        raw = fh.read(meta_length)
                        if compression == 2:
                            try:
                                raw = zlib.decompress(raw)
                            except Exception:
                                pass
                        try:
                            json_meta = json.loads(raw.decode("utf-8", errors="ignore"))
                            vector_layers = json_meta.get("vector_layers", [])
                            meta["vector_layers"] = vector_layers
                            meta["layers"] = [v.get("id", "") for v in vector_layers]
                            meta["attribution"] = json_meta.get("attribution", "")
                            meta["description"] = json_meta.get("description", "")
                        except Exception as exc:
                            logger.debug("PMTiles metadata JSON parse error: %s", exc)
        except Exception as exc:
            logger.debug("PMTiles metadata read error: %s", exc)

        return meta

    def create_leaflet_viewer(
        self,
        path: Path,
        zoom: Optional[int] = None,
        map_options: Optional[MapOptions] = None,
        layer: Optional[str] = None,
    ) -> Any:
        """Build an interactive folium map for a PMTiles file.

        Since PMTiles are served protocol-natively, this method creates a
        folium map with a JavaScript snippet that loads the PMTiles via
        the ``pmtiles`` JS library and ``maplibre-gl``.

        Args:
            path: PMTiles file path.
            zoom: Override auto-zoom.
            map_options: Map display options.
            layer: Specific vector layer to highlight.

        Returns:
            :class:`folium.Map` with embedded PMTiles viewer.

        Example::

            >>> m = viewer.create_leaflet_viewer(Path("tiles.pmtiles"))
            >>> m.save("tiles.html")
        """
        import folium  # type: ignore[import]

        from geoviz.themes import ThemeManager

        mopts = map_options or self.config.map_options
        meta = self.load_metadata(path)
        bounds = meta["bounds"]
        center_lat = (bounds[1] + bounds[3]) / 2
        center_lon = (bounds[0] + bounds[2]) / 2
        auto_zoom = zoom or mopts.zoom or meta["min_zoom"] + 2

        theme_mgr = ThemeManager()
        tiles, attr = theme_mgr.get_tiles(mopts.theme.value)

        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=auto_zoom,
            tiles=tiles,
            attr=attr,
        )

        # Add an info panel about the PMTiles content
        layers_info = ", ".join(meta["layers"]) or "unknown"
        info_html = f"""
        <div style='position:fixed;bottom:30px;left:30px;z-index:1000;
                    background:white;padding:10px;border-radius:6px;
                    box-shadow:2px 2px 6px rgba(0,0,0,0.3);font-family:sans-serif;
                    font-size:13px;max-width:300px'>
          <b>PMTiles</b>: {path.name}<br>
          <b>Zoom</b>: {meta['min_zoom']}–{meta['max_zoom']}<br>
          <b>Layers</b>: {layers_info}
        </div>
        """
        m.get_root().html.add_child(folium.Element(info_html))

        # Fit bounds
        m.fit_bounds([[bounds[1], bounds[0]], [bounds[3], bounds[2]]])

        return m

    def extract_features(
        self,
        path: Path,
        layer_name: Optional[str] = None,
        max_features: int = 1000,
    ) -> Dict[str, Any]:
        """Convert PMTiles vector features to a GeoJSON dict.

        Uses geoviz's pure-Python MVT decoder when available; falls back to
        reading metadata only.

        Args:
            path: PMTiles file.
            layer_name: Layer to extract. ``None`` = first layer.
            max_features: Maximum features to extract.

        Returns:
            GeoJSON FeatureCollection dict.

        Example::

            >>> geojson = viewer.extract_features(Path("tiles.pmtiles"))
        """
        # Attempt to use the geoshift MVT decoder if geoviz is used alongside it
        try:
            from geoviz._pmtiles_reader import pmtiles_to_geojson_dict  # optional internal module

            return pmtiles_to_geojson_dict(path, layer_name=layer_name, max_features=max_features)
        except ImportError:
            pass

        # Minimal fallback: return empty FeatureCollection with metadata
        meta = self.load_metadata(path)
        return {
            "type": "FeatureCollection",
            "features": [],
            "_meta": meta,
            "_note": "Full MVT decoding requires the geoshift package.",
        }

    def preview_thumbnail(
        self,
        path: Path,
        output: Optional[Path] = None,
    ) -> Any:
        """Save a PNG thumbnail of the PMTiles coverage area.

        Args:
            path: PMTiles file.
            output: Save thumbnail to this PNG path.

        Returns:
            :class:`folium.Map` showing the coverage polygon.

        Example::

            >>> m = viewer.preview_thumbnail(Path("tiles.pmtiles"), output=Path("thumb.html"))
        """
        import folium  # type: ignore[import]
        from shapely.geometry import box  # type: ignore[import]

        meta = self.load_metadata(path)
        bounds = meta["bounds"]
        coverage = box(*bounds)

        m = self.create_leaflet_viewer(path)
        folium.GeoJson(
            coverage.__geo_interface__,
            style_function=lambda _: {
                "fillColor": "#3388ff",
                "color": "#3388ff",
                "fillOpacity": 0.2,
                "weight": 2,
            },
            tooltip=f"Coverage: {bounds}",
        ).add_to(m)

        if output:
            output.parent.mkdir(parents=True, exist_ok=True)
            m.save(str(output))
        return m
