# Supported Formats

geoviz auto-detects file types using a combination of magic bytes (file
signature inspection) and file extension. No manual driver specification
is needed.

---

## Vector Formats

| Format | Extensions | Notes |
|--------|-----------|-------|
| **GeoJSON** | `.geojson`, `.json` | RFC 7946; always WGS84 |
| **Shapefile** | `.shp` (+ `.dbf`, `.shx`) | Side-car files must be present |
| **GeoPackage** | `.gpkg` | Supports multiple named layers |
| **KML / KMZ** | `.kml`, `.kmz` | Placemarks, paths, polygons |
| **GPX** | `.gpx` | Tracks, routes, waypoints |
| **FlatGeobuf** | `.fgb` | Binary, spatially indexed |
| **GeoParquet** | `.parquet`, `.geoparquet` | Arrow columnar, cloud-optimised |
| **CSV** | `.csv` | Requires `lat`/`lon` or `latitude`/`longitude` columns |
| **TopoJSON** | `.topojson` | Loaded via geopandas driver |

!!! note "Layer selection"
    Multi-layer formats (GeoPackage, KML) accept a `--layer` / `layer=` argument.
    Run `geoviz layers data.gpkg` to list available layers.

---

## Raster Formats

Raster support requires `pip install "geoviz[raster]"`.

| Format | Extensions | Notes |
|--------|-----------|-------|
| **GeoTIFF** | `.tif`, `.tiff` | Single or multi-band; COG supported |
| **Cloud-Optimised GeoTIFF** | `.tif` | Streamed with rasterio VSICURL |
| **NetCDF** | `.nc` | Atmospheric / climate data |
| **HDF5** | `.h5`, `.hdf5` | Hierarchical; first dataset used |
| **ERDAS Imagine** | `.img` | Legacy raster |
| **ASCII Grid** | `.asc` | ESRI ASCII raster |
| **XYZ** | `.xyz` | Space-delimited point cloud raster |
| **Zarr** | `.zarr` | Chunked, cloud-optimised |
| **JPEG / PNG** | `.jpg`, `.jpeg`, `.png` | Requires world file or CRS sidecar for overlay |
| **JPEG 2000** | `.jp2` | Lossy compressed |
| **VRT** | `.vrt` | GDAL virtual raster |

---

## Tile Formats

| Format | Extensions | Notes |
|--------|-----------|-------|
| **PMTiles** | `.pmtiles` | Single-file tile archive (vector or raster) |

PMTiles are detected via magic bytes (`PMTiles` at offset 0). Metadata
(zoom range, layer list, bounds) is parsed without a tile server.

---

## STAC Assets

geoviz can browse any STAC-compliant catalog and load assets directly:

```bash
# Requires pip install "geoviz[cloud]"
python -c "
from geoviz.stac import STACViewer
from geoviz.models import GeoVizConfig

viewer = STACViewer(GeoVizConfig(), catalog_url='earth-search')
items = viewer.search_items(
    collections=['sentinel-2-l2a'],
    bbox=(-74.1, 40.6, -73.7, 40.9),
    max_cloud_cover=20,
    max_items=5,
)
m = viewer.preview_item(items[0])
m.save('sentinel.html')
"
```

### Built-in catalog shortcuts

| Shortcut | URL |
|---------|-----|
| `earth-search` | `https://earth-search.aws.element84.com/v1` |
| `planetary-computer` | `https://planetarycomputer.microsoft.com/api/stac/v1` |
| `usgs-landsat` | `https://landsatlook.usgs.gov/stac-server` |

---

## Format Detection Logic

1. **Magic bytes** — read the first 12 bytes and compare against known signatures
   (PMTiles, GeoTIFF, HDF5, ZIP/KMZ, etc.)
2. **Extension map** — fall back to file extension
3. **Content sniffing** — for `.json` files, peek at the first 512 bytes to
   distinguish GeoJSON from TopoJSON
4. **Unknown** — returns `"unknown"` and logs a warning; geoviz will still
   attempt to read the file with geopandas

---

## Adding Custom Format Support

geoviz uses geopandas + rasterio internally. Any format supported by GDAL/OGR
is readable — geoviz simply needs the extension registered:

```python
from geoviz.utils import _EXTENSION_MAP
_EXTENSION_MAP[".custom"] = "custom_format_name"
```
