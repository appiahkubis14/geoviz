"""PMTiles visualization for geoviz - Supports both raster and vector PMTiles."""

from __future__ import annotations

import json
import logging
import struct
from pathlib import Path
from typing import Any, Dict, Optional

from geoviz.exceptions import GeoVizError
from geoviz.models import GeoVizConfig, MapOptions

logger = logging.getLogger(__name__)


class PMTilesViewer:
    """Visualizes PMTiles files (both raster and vector)."""

    def __init__(self, config: GeoVizConfig) -> None:
        self.config = config

    def detect_pmtiles(self, path: Path) -> bool:
        """Return True if *path* is a valid PMTiles file."""
        try:
            with open(path, "rb") as fh:
                return fh.read(7) == b"PMTiles"
        except OSError:
            return False

    def load_metadata(self, path: Path) -> Dict[str, Any]:
        """Extract metadata from a PMTiles file."""
        import struct

        if not self.detect_pmtiles(path):
            raise GeoVizError(f"{path.name} is not a valid PMTiles file")

        meta: Dict[str, Any] = {
            "bounds": (-180.0, -90.0, 180.0, 90.0),
            "min_zoom": 0,
            "max_zoom": 14,
            "tile_type": "unknown",
            "file_size_bytes": path.stat().st_size,
            "is_raster": False,
            "is_vector": False,
        }

        try:
            with open(path, "rb") as fh:
                header = fh.read(127)
                if len(header) < 127:
                    return meta

                meta["min_zoom"] = header[100]
                meta["max_zoom"] = header[101]
                
                # Tile type: 1=MVT (vector), 2=PNG, 3=JPEG, 4=WEBP
                tile_type = header[99]
                tile_type_map = {1: "mvt", 2: "png", 3: "jpeg", 4: "webp"}
                meta["tile_type"] = tile_type_map.get(tile_type, "unknown")
                
                # Determine if raster or vector
                if meta["tile_type"] == "mvt":
                    meta["is_vector"] = True
                    meta["is_raster"] = False
                elif meta["tile_type"] in ["png", "jpeg", "webp"]:
                    meta["is_raster"] = True
                    meta["is_vector"] = False
                
                # Parse bounds
                min_lon = struct.unpack_from("<i", header, 102)[0] / 1e7
                min_lat = struct.unpack_from("<i", header, 106)[0] / 1e7
                max_lon = struct.unpack_from("<i", header, 110)[0] / 1e7
                max_lat = struct.unpack_from("<i", header, 114)[0] / 1e7
                
                if not (min_lon == 0 and min_lat == 0 and max_lon == 0 and max_lat == 0):
                    meta["bounds"] = (min_lon, min_lat, max_lon, max_lat)

        except Exception as exc:
            logger.debug(f"PMTiles metadata read error: {exc}")

        return meta

    def create_leaflet_viewer(
        self,
        path: Path,
        zoom: Optional[int] = None,
        map_options: Optional[MapOptions] = None,
        layer: Optional[str] = None,
    ) -> Any:
        """Build an interactive map for PMTiles (auto-detects raster vs vector)."""
        
        from folium import Element, Map
        from geoviz.themes import ThemeManager
        
        meta = self.load_metadata(path)
        bounds = meta["bounds"]
        center_lat = (bounds[1] + bounds[3]) / 2
        center_lon = (bounds[0] + bounds[2]) / 2
        
        # Determine which viewer to use
        if meta["is_raster"]:
            return self._create_raster_viewer(path, meta, center_lat, center_lon, zoom)
        elif meta["is_vector"]:
            return self._create_vector_viewer(path, meta, center_lat, center_lon, zoom, layer)
        else:
            # Fallback to generic viewer
            return self._create_generic_viewer(path, meta, center_lat, center_lon, zoom)

    def _create_raster_viewer(
        self, 
        path: Path, 
        meta: Dict[str, Any], 
        center_lat: float, 
        center_lon: float, 
        zoom: Optional[int]
    ) -> Any:
        """Create viewer for raster PMTiles (PNG, JPEG, WEBP)."""
        
        from folium import Element, Map
        
        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <title>Raster PMTiles Viewer - {path.name}</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script src="https://unpkg.com/pmtiles@3.2.0/dist/pmtiles.js"></script>
    <script src="https://unpkg.com/leaflet-pmtiles@1.0.0/leaflet-pmtiles.js"></script>
    <style>
        body {{ margin:0; padding:0; }}
        #map {{ position:absolute; top:0; bottom:0; width:100%; }}
        .info-panel {{
            position: fixed;
            bottom: 20px;
            right: 20px;
            background: rgba(0,0,0,0.85);
            color: white;
            padding: 12px 16px;
            border-radius: 8px;
            font-size: 12px;
            font-family: monospace;
            z-index: 1000;
            border-left: 3px solid #2a9d8f;
            pointer-events: none;
            backdrop-filter: blur(5px);
            max-width: 280px;
        }}
        .info-panel h4 {{ margin: 0 0 8px 0; color: #2a9d8f; }}
        .info-panel p {{ margin: 4px 0; font-size: 11px; opacity: 0.8; }}
        .legend {{
            position: fixed;
            bottom: 20px;
            left: 20px;
            background: rgba(0,0,0,0.85);
            color: white;
            padding: 10px 15px;
            border-radius: 8px;
            font-size: 11px;
            z-index: 1000;
            font-family: monospace;
        }}
        .legend .color-bar {{
            width: 200px;
            height: 20px;
            background: linear-gradient(to right, #1a3c34, #2a9d8f, #e9c46a, #e76f51);
            margin: 8px 0;
            border-radius: 4px;
        }}
    </style>
</head>
<body>
    <div id="map"></div>
    <div class="info-panel">
        <h4>📸 {path.name}</h4>
        <p>Type: Raster Tiles ({meta['tile_type'].upper()})</p>
        <p>Zoom: {meta['min_zoom']} - {meta['max_zoom']}</p>
        <p>Size: {meta['file_size_bytes'] / 1024 / 1024:.1f} MB</p>
        <p id="zoom-info">Current zoom: {zoom or 12}</p>
    </div>
    <div class="legend">
        <strong>NDRE Value</strong>
        <div class="color-bar"></div>
        <div style="display: flex; justify-content: space-between;">
            <span>Low</span>
            <span>Medium</span>
            <span>High</span>
        </div>
    </div>
    <script>
        const map = L.map('map').setView([{center_lat}, {center_lon}], {zoom or 12});
        
        // Add base map
        L.tileLayer('https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}.png', {{
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; CARTO',
            subdomains: 'abcd'
        }}).addTo(map);
        
        // Add raster PMTiles layer
        const pmtilesUrl = '{str(path).replace(chr(92), "/")}';
        const rasterLayer = L.tileLayer.pmtiles(pmtilesUrl, {{
            opacity: 0.85,
            minZoom: {meta['min_zoom']},
            maxZoom: {meta['max_zoom']}
        }});
        
        rasterLayer.addTo(map);
        
        // Update zoom info
        map.on('zoomend', () => {{
            document.getElementById('zoom-info').innerHTML = `Current zoom: ${{map.getZoom()}}`;
        }});
        
        console.log('Raster PMTiles viewer initialized');
    </script>
</body>
</html>"""
        
        from folium import Element, Map
        m = Map(location=[center_lat, center_lon], zoom_start=zoom or 12)
        m.get_root().html.add_child(Element(html_content))
        return m

    def _create_vector_viewer(
        self, 
        path: Path, 
        meta: Dict[str, Any], 
        center_lat: float, 
        center_lon: float, 
        zoom: Optional[int],
        layer_name: Optional[str] = None
    ) -> Any:
        """Create viewer for vector PMTiles (MVT)."""
        
        from folium import Element, Map
        
        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <title>Vector PMTiles Viewer - {path.name}</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script src="https://unpkg.com/pmtiles@3.2.0/dist/pmtiles.js"></script>
    <script src="https://unpkg.com/leaflet-pmtiles@1.0.0/leaflet-pmtiles.js"></script>
    <style>
        body {{ margin:0; padding:0; }}
        #map {{ position:absolute; top:0; bottom:0; width:100%; }}
        .info-panel {{
            position: fixed;
            bottom: 20px;
            right: 20px;
            background: rgba(0,0,0,0.85);
            color: white;
            padding: 12px 16px;
            border-radius: 8px;
            font-size: 12px;
            font-family: monospace;
            z-index: 1000;
            border-left: 3px solid #4a90e2;
            backdrop-filter: blur(5px);
            max-width: 280px;
        }}
        .info-panel h4 {{ margin: 0 0 8px 0; color: #4a90e2; }}
        .info-panel p {{ margin: 4px 0; font-size: 11px; opacity: 0.8; }}
        .layer-control {{
            position: fixed;
            top: 20px;
            right: 20px;
            background: white;
            padding: 10px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.2);
            z-index: 1000;
            font-size: 12px;
            min-width: 150px;
        }}
        .layer-control h4 {{ margin: 0 0 8px 0; font-size: 13px; }}
        .layer-item {{
            display: flex;
            align-items: center;
            gap: 8px;
            margin-bottom: 5px;
            cursor: pointer;
        }}
        .layer-item:hover {{ opacity: 0.7; }}
        .layer-color {{
            width: 12px;
            height: 12px;
            border-radius: 2px;
        }}
    </style>
</head>
<body>
    <div id="map"></div>
    <div class="info-panel">
        <h4>🗺️ {path.name}</h4>
        <p>Type: Vector Tiles (MVT)</p>
        <p>Zoom: {meta['min_zoom']} - {meta['max_zoom']}</p>
        <p>Size: {meta['file_size_bytes'] / 1024 / 1024:.1f} MB</p>
        <p id="zoom-info">Current zoom: {zoom or 12}</p>
        <p id="feature-info">Hover over features for details</p>
    </div>
    <script>
        const map = L.map('map').setView([{center_lat}, {center_lon}], {zoom or 12});
        
        // Add base map
        L.tileLayer('https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}.png', {{
            attribution: '&copy; CARTO',
            subdomains: 'abcd'
        }}).addTo(map);
        
        // For vector tiles, we need to use a different approach
        // Vector PMTiles are typically served via MapLibre GL or similar
        const vectorUrl = '{str(path).replace(chr(92), "/")}';
        
        // Register PMTiles protocol
        const protocol = new pmtiles.Protocol();
        
        // Note: Vector tiles require MapLibre GL for proper rendering
        // For now, add a notification
        console.log('Vector PMTiles detected. Full vector rendering requires MapLibre GL.');
        
        // Add a simple marker to show the area
        const bounds = L.latLngBounds(
            [{bounds[1]}, {bounds[0]}],
            [{bounds[3]}, {bounds[2]}]
        );
        L.rectangle(bounds, {{
            color: "#4a90e2",
            weight: 2,
            fillOpacity: 0.1
        }}).addTo(map);
        
        map.on('zoomend', () => {{
            document.getElementById('zoom-info').innerHTML = `Current zoom: ${{map.getZoom()}}`;
        }});
        
        // Fit bounds to the vector tile extent
        map.fitBounds(bounds);
        
        console.log('Vector PMTiles viewer initialized');
    </script>
</body>
</html>"""
        
        from folium import Element, Map
        m = Map(location=[center_lat, center_lon], zoom_start=zoom or 12)
        m.get_root().html.add_child(Element(html_content))
        return m

    def _create_generic_viewer(
        self, 
        path: Path, 
        meta: Dict[str, Any], 
        center_lat: float, 
        center_lon: float, 
        zoom: Optional[int]
    ) -> Any:
        """Create a generic viewer for unknown PMTiles types."""
        
        from folium import Element, Map
        
        html_content = f"""<!DOCTYPE html>
<html>
<head>
    <title>PMTiles Viewer - {path.name}</title>
    <meta charset="utf-8">
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
    <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
    <script src="https://unpkg.com/pmtiles@3.2.0/dist/pmtiles.js"></script>
    <script src="https://unpkg.com/leaflet-pmtiles@1.0.0/leaflet-pmtiles.js"></script>
    <style>
        body {{ margin:0; padding:0; }}
        #map {{ position:absolute; top:0; bottom:0; width:100%; }}
        .info-panel {{
            position: fixed;
            bottom: 20px;
            right: 20px;
            background: rgba(0,0,0,0.85);
            color: white;
            padding: 12px 16px;
            border-radius: 8px;
            font-size: 12px;
            z-index: 1000;
        }}
    </style>
</head>
<body>
    <div id="map"></div>
    <div class="info-panel">
        <strong>📁 {path.name}</strong><br>
        Type: Unknown PMTiles<br>
        Size: {meta['file_size_bytes'] / 1024 / 1024:.1f} MB
    </div>
    <script>
        const map = L.map('map').setView([{center_lat}, {center_lon}], {zoom or 12});
        
        L.tileLayer('https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}.png', {{
            attribution: '© CARTO',
            subdomains: 'abcd'
        }}).addTo(map);
        
        const pmtilesUrl = '{str(path).replace(chr(92), "/")}';
        const layer = L.tileLayer.pmtiles(pmtilesUrl, {{ opacity: 0.85 }});
        layer.addTo(map);
    </script>
</body>
</html>"""
        
        from folium import Element, Map
        m = Map(location=[center_lat, center_lon], zoom_start=zoom or 12)
        m.get_root().html.add_child(Element(html_content))
        return m