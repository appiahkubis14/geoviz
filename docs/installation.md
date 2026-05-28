# Installation

## Requirements

- **Python** 3.9 – 3.12
- **pip** ≥ 22

## Core Install

Installs the core package with vector, folium, and CLI support:

```bash
pip install geoviz
```

The core install handles: GeoJSON, Shapefile, GeoPackage, KML, GPX, GeoParquet,
FlatGeobuf, CSV (lat/lon columns), and PMTiles.

## Optional Extras

Install additional capabilities with extras:

```bash
# Raster support (GeoTIFF, NetCDF, HDF5, Zarr)
pip install "geoviz[raster]"

# Jupyter notebook widgets
pip install "geoviz[notebook]"

# Local tile server (for large rasters)
pip install "geoviz[server]"

# STAC catalog browsing (Sentinel, Landsat, etc.)
pip install "geoviz[cloud]"

# Everything
pip install "geoviz[full]"

# Development (includes tests and linting)
pip install "geoviz[dev]"
```

### Extra groups summary

| Extra | Packages added | Use case |
|-------|---------------|----------|
| `raster` | rasterio, rioxarray, xarray | GeoTIFF, NetCDF, HDF5 |
| `notebook` | ipywidgets, ipyleaflet, jupyter | Jupyter widget |
| `server` | flask, localtileserver | Local tile serving |
| `cloud` | pystac-client, boto3 | STAC catalogs |
| `full` | All of the above | Complete installation |
| `dev` | pytest, ruff, mypy | Development |
| `docs` | mkdocs-material, mkdocstrings | Documentation |

## Docker

```bash
docker pull ghcr.io/yourusername/geoviz:latest
docker run --rm -v $(pwd):/data geoviz view /data/cities.geojson
```

## Verify Installation

```bash
geoviz --version
# geoviz, version 1.0.0

python -c "import geoviz; print(geoviz.version_info())"
```

## Upgrading

```bash
pip install --upgrade geoviz
```
