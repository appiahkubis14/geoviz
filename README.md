<div align="center">

# 🗺️ geoviz

**Zero-config instant visualization for any geospatial data**

[![PyPI version](https://badge.fury.io/py/geoviz.svg)](https://pypi.org/project/geoviz/)
[![Python](https://img.shields.io/pypi/pyversions/geoviz.svg)](https://pypi.org/project/geoviz/)
[![CI](https://github.com/yourusername/geoviz/actions/workflows/ci.yml/badge.svg)](https://github.com/yourusername/geoviz/actions/workflows/ci.yml)
[![Coverage](https://img.shields.io/codecov/c/github/yourusername/geoviz)](https://codecov.io/gh/yourusername/geoviz)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Docker](https://img.shields.io/docker/v/yourusername/geoviz?label=docker)](https://ghcr.io/yourusername/geoviz)

</div>

---

## The Problem

Opening a new geospatial file typically means: *figure out the format → install
the right library → handle the CRS → pick a renderer → configure styles →
debug the output*. That's 20 minutes before you've seen a single pixel.

## The Solution

```bash
pip install geoviz
geoviz view data.geojson
```

**That's it.** geoviz auto-detects the format, reprojects if needed, picks a
sensible colormap or style, computes the zoom, and drops a beautiful
interactive HTML map — all with one command.

---

## Features at a Glance

| | |
|---|---|
| 📂 **Any format** | GeoJSON, Shapefile, GeoPackage, GeoTIFF, NetCDF, PMTiles, STAC, GeoParquet, CSV, and 15+ more |
| 🎨 **Auto-styling** | Geometry-aware defaults; 9 basemap themes; 8 colour palettes |
| 🖥️ **Rich CLI** | 15 commands with colour output, progress bars, and JSON mode |
| 🐍 **Clean Python API** | `view()`, `compare()`, `animate()`, `profile()`, `serve()` |
| 📓 **Jupyter widget** | Interactive layer toggle, theme switcher, export button |
| 🧪 **200+ tests** | 95%+ coverage; matrix CI across Python 3.9–3.12 and 3 OS |
| 🐳 **Docker ready** | Multi-stage image, non-root, multi-arch (amd64/arm64) |

---

## Quick Start

### Install

```bash
pip install geoviz                      # core (vectors + CLI)
pip install "geoviz[raster]"            # + GeoTIFF / NetCDF
pip install "geoviz[full]"              # everything
```

### CLI — 30-second workflow

```bash
# View any file
geoviz view cities.geojson -o cities.html --open

# Profile your data before visualizing
geoviz profile buildings.gpkg

# Compare two files side-by-side
geoviz compare before.tif after.tif -o change.html

# Animate a time series
geoviz animate jan.geojson feb.geojson mar.geojson -o anim.html

# Convert formats
geoviz convert roads.shp roads.geojson

# Validate geometry
geoviz validate buildings.geojson
```

### Python API

```python
from geoviz import GeoViz

gv = GeoViz(theme="dark")

# Visualize
m = gv.view("cities.geojson")
m.save("cities.html")

# With custom styling
m = gv.view(
    "buildings.gpkg",
    layer="footprints",
    style={"fillColor": "#e63946", "fillOpacity": 0.5},
    zoom=12,
)

# Profile / validate
report = gv.profile("data.geojson")
print(report["feature_count"])    # 100000
print(report["quality_issues"])   # []

# Compare
gv.compare("2020.tif", "2024.tif", output="diff.html")

# Animate
gv.animate(["jan.geojson", "feb.geojson", "mar.geojson"],
           duration_ms=600, output="animation.html")
```

### One-liners

```python
import geoviz

m    = geoviz.view("data.geojson")               # → folium.Map
path = geoviz.quick_map("data.geojson",          # → saved HTML path
                         output="map.html")
```

---

## Supported Formats

### Vector

| Format | Extension(s) |
|--------|-------------|
| GeoJSON | `.geojson`, `.json` |
| Shapefile | `.shp` |
| GeoPackage | `.gpkg` |
| KML / KMZ | `.kml`, `.kmz` |
| GPX | `.gpx` |
| FlatGeobuf | `.fgb` |
| GeoParquet | `.parquet`, `.geoparquet` |
| CSV (lat/lon) | `.csv` |
| TopoJSON | `.topojson` |

### Raster *(requires `geoviz[raster]`)*

| Format | Extension(s) |
|--------|-------------|
| GeoTIFF / COG | `.tif`, `.tiff` |
| NetCDF | `.nc` |
| HDF5 | `.h5`, `.hdf5` |
| Zarr | `.zarr` |
| ERDAS Imagine | `.img` |
| ASCII Grid | `.asc` |
| JPEG 2000 | `.jp2` |
| VRT | `.vrt` |

### Tiles & Catalogs

| Format | Notes |
|--------|-------|
| PMTiles v3 | Single-file tile archive, no server needed |
| STAC | `earth-search`, `planetary-computer`, `usgs-landsat` *(requires `geoviz[cloud]`)* |

---

## CLI Commands

| Command | Description |
|---------|-------------|
| `view` | Render any file as an interactive HTML map |
| `compare` | Side-by-side comparison of two files |
| `animate` | Time-series animation from multiple files |
| `serve` | Start a local tile server |
| `profile` | Data quality and statistics report |
| `info` | Display file metadata |
| `preview` | Quick preview to HTML |
| `schema` | Print field names and types |
| `stats` | Geometry statistics |
| `validate` | Check geometry validity |
| `convert` | Convert between vector formats |
| `layers` | List layers in a multi-layer file |
| `merge` | Merge multiple files into one |
| `formats` | List all supported formats |
| `config` | Show or reset configuration |
| `cache` | Manage the local cache |

---

## Themes

```bash
geoviz --theme dark view data.geojson
geoviz --theme satellite view forests.geojson
```

Available: `light` · `dark` · `satellite` · `terrain` · `streets` · `toner` · `watercolor` · `esri_topo`

---

## Jupyter Widget

```python
from geoviz.widget import GeoVizWidget
from geoviz.models import GeoVizConfig

widget = GeoVizWidget(GeoVizConfig())
widget.show("cities.geojson")   # → VBox with map + controls
```

Includes: theme dropdown · opacity slider · export button · multi-layer toggle.

---

## Configuration

Via environment variables:

```bash
export GEOVIZ_THEME=dark
export GEOVIZ_MAX_FEATURES=50000
geoviz view large_dataset.geojson
```

Via config file (`~/.config/geoviz/config.json`):

```json
{
  "theme": "dark",
  "output_dir": "~/maps",
  "cache_enabled": true,
  "performance": { "max_features": 50000 }
}
```

Via Python:

```python
from geoviz.models import GeoVizConfig, PerformanceProfile, MapTheme
from geoviz.core import GeoViz

cfg = GeoVizConfig(
    theme=MapTheme.SATELLITE,
    performance=PerformanceProfile(max_features=50_000, simplify_tolerance=0.0001),
)
gv = GeoViz(config=cfg)
```

---

## Development

```bash
git clone https://github.com/yourusername/geoviz.git
cd geoviz
pip install -e ".[full,dev]"
pre-commit install

make test       # run tests
make test-cov   # with coverage
make lint       # ruff + mypy
make docs       # build docs site
```

---

## Docker

```bash
docker pull ghcr.io/yourusername/geoviz:latest
docker run --rm -v $(pwd):/data ghcr.io/yourusername/geoviz view /data/cities.geojson
```

---

## Project Structure

```
geoviz/
├── geoviz/             Source package
│   ├── core.py         GeoViz orchestrator
│   ├── cli.py          CLI (15 commands)
│   ├── vector.py       Vector handler
│   ├── raster.py       Raster handler
│   ├── pmtiles.py      PMTiles handler
│   ├── stac.py         STAC browser
│   ├── comparison.py   Comparison viewer
│   ├── themes.py       Theme & palette registry
│   ├── widget.py       Jupyter widget
│   ├── models.py       Pydantic models
│   ├── utils.py        30+ utilities
│   ├── exceptions.py   Custom exceptions
│   └── version.py      Version info
├── tests/              200+ tests
├── docs/               MkDocs site
├── .github/workflows/  CI/CD pipelines
├── Dockerfile
├── Makefile
└── pyproject.toml
```

---

## License

[MIT](LICENSE) © 2026 geoviz contributors

---

## Acknowledgements

geoviz stands on the shoulders of:
[geopandas](https://geopandas.org) ·
[folium](https://python-visualization.github.io/folium/) ·
[rasterio](https://rasterio.readthedocs.io) ·
[matplotlib](https://matplotlib.org) ·
[click](https://click.palletsprojects.com) ·
[rich](https://rich.readthedocs.io) ·
[pydantic](https://docs.pydantic.dev)
