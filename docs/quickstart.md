# Quickstart

## Your First Map in 30 Seconds

```bash
pip install geoviz
geoviz view cities.geojson
```

That's it. geoviz auto-detects the format, picks a sensible style and zoom
level, and saves `cities.html` — ready to open in any browser.

---

## CLI Workflow

### View any file

```bash
# GeoJSON points
geoviz view cities.geojson -o cities.html

# Shapefile with custom color
geoviz view roads.shp --color '#e63946' -o roads.html

# GeoTIFF elevation raster
geoviz view elevation.tif -o dem.html

# PMTiles vector tileset
geoviz view world.pmtiles -o world.html

# Open result immediately in browser
geoviz view data.geojson --open
```

### Profile your data

```bash
geoviz profile buildings.gpkg
# ╔══════════════════════════╗
# ║  Profile: buildings.gpkg ║
# ╚══════════════════════════╝
#  format          geopackage
#  feature_count   48320
#  crs             EPSG:4326
#  bounds          (-180, -90, 180, 90)
#  geometry_types  Polygon

# JSON output for scripting
geoviz profile buildings.gpkg --json | jq .feature_count
```

### Compare two files

```bash
# Before / after comparison
geoviz compare 2020.tif 2024.tif -o change.html

# Two vector layers side by side
geoviz compare before.geojson after.geojson -o compare.html
```

### Convert formats

```bash
geoviz convert roads.shp roads.geojson
geoviz convert buildings.geojson buildings.gpkg
geoviz convert points.geojson points.parquet
```

### Animate a time series

```bash
geoviz animate jan.geojson feb.geojson mar.geojson -o animation.html
```

---

## Python API

### Basic usage

```python
from geoviz import GeoViz

gv = GeoViz(theme="dark")

# View any file
m = gv.view("cities.geojson")
m.save("cities.html")

# With style overrides
m = gv.view("buildings.gpkg",
            layer="footprints",
            style={"color": "#2a9d8f", "fillOpacity": 0.5})
```

### Convenience functions

```python
import geoviz

# One-liner: view and get map object
m = geoviz.view("data.geojson")

# One-liner: save directly
path = geoviz.quick_map("data.geojson", output="map.html")
```

### Profile and validate

```python
gv = GeoViz()

# Full data quality report
report = gv.profile("data.geojson")
print(report["feature_count"])    # 1000
print(report["quality_issues"])   # []

# Structured metadata
meta = gv.get_metadata("roads.gpkg")
print(meta.crs)              # EPSG:4326
print(meta.bounds)           # (-180.0, -90.0, 180.0, 90.0)
print(meta.geometry_type)    # GeometryType.LINE_STRING
```

### Compare and animate

```python
# Side-by-side comparison
m = gv.compare("before.tif", "after.tif", output="diff.html")

# Time-series animation
m = gv.animate(
    ["jan.geojson", "feb.geojson", "mar.geojson"],
    duration_ms=800,
    output="animation.html",
)
```

### Themes

```python
from geoviz import GeoViz

# Available: "light", "dark", "satellite", "terrain", "streets"
gv = GeoViz(theme="satellite")
m = gv.view("forests.geojson")
```

---

## Jupyter Notebook

```python
from geoviz.widget import GeoVizWidget
from geoviz.models import GeoVizConfig

config = GeoVizConfig()
widget = GeoVizWidget(config)

# Displays an interactive map with theme/opacity controls
widget.show("cities.geojson")
```

---

## Next Steps

- [Supported Formats](formats.md) — complete input format list
- [Themes & Styling](themes.md) — color palettes, custom basemaps
- [CLI Reference](cli.md) — all commands with full option docs
- [API Reference](api/core.md) — complete Python API
