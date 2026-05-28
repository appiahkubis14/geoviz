# CLI Reference

geoviz provides a rich command-line interface built on [Click](https://click.palletsprojects.com/)
with colourized output via [Rich](https://rich.readthedocs.io/).

## Global Options

These options apply to **all** commands:

```
Options:
  --theme [light|dark|satellite|terrain|streets]
                    Map base theme.  [default: light]
  --output-dir DIR  Directory where output files are written.  [default: .]
  --verbose / --quiet
                    Enable debug logging.
  -V, --version     Show the version and exit.
  -h, --help        Show this message and exit.
```

---

## view

Visualize any geospatial file as an interactive HTML map.

```
Usage: geoviz view [OPTIONS] SOURCE

Options:
  -l, --layer TEXT          Layer name for multi-layer files (GPKG, KML…)
  -o, --output FILE         Save output to FILE (.html or .png)
  --zoom INTEGER            Override the auto-calculated zoom level
  --color TEXT              Fill/stroke color for vectors (CSS name or hex)
  --opacity FLOAT           Layer opacity 0–1
  --cluster / --no-cluster  Enable point clustering  [default: no-cluster]
  --open / --no-open        Open map in browser after rendering  [default: no-open]
  -h, --help                Show this message and exit.
```

**Examples**

```bash
# Basic view
geoviz view cities.geojson

# Save to HTML and open in browser
geoviz view roads.gpkg -o roads.html --open

# Custom styling
geoviz view buildings.shp --color '#e63946' --opacity 0.6 -o buildings.html

# Select a specific layer from a GeoPackage
geoviz view data.gpkg --layer primary_roads -o roads.html

# Cluster thousands of points
geoviz view 100k_points.geojson --cluster -o clustered.html

# Dark theme
geoviz --theme dark view parcels.geojson -o dark.html
```

---

## compare

Side-by-side or swipe comparison of two geospatial files.

```
Usage: geoviz compare [OPTIONS] SOURCE_A SOURCE_B

Options:
  -o, --output FILE   Output HTML file  [default: comparison.html]
  --swipe / --split   Use swipe mode (vs split-screen)  [default: split]
  -h, --help          Show this message and exit.
```

**Examples**

```bash
geoviz compare before.tif after.tif
geoviz compare 2020.geojson 2024.geojson --swipe -o swipe.html
```

---

## animate

Create a time-series animation from a list of files.

```
Usage: geoviz animate [OPTIONS] [SOURCES]...

Options:
  -o, --output FILE     Output HTML file  [default: animation.html]
  --duration INTEGER    Milliseconds per frame  [default: 500]
  -h, --help            Show this message and exit.
```

**Examples**

```bash
geoviz animate jan.geojson feb.geojson mar.geojson -o anim.html
geoviz animate frames/*.geojson --duration 300 -o fast.html
```

---

## serve

Start a local HTTP server and serve the visualization in your browser.

```
Usage: geoviz serve [OPTIONS] SOURCE

Options:
  --host TEXT         Bind address  [default: localhost]
  --port INTEGER      Port to listen on  [default: 8765]
  --no-browser        Do not open browser automatically
  -h, --help          Show this message and exit.
```

**Examples**

```bash
geoviz serve large_raster.tif
geoviz serve data.gpkg --port 8080 --no-browser
```

---

## profile

Data quality report: feature count, CRS, bounds, field stats, geometry issues.

```
Usage: geoviz profile [OPTIONS] SOURCE

Options:
  -l, --layer TEXT  Layer name for multi-layer files
  --json            Output as JSON (machine-readable)
  -h, --help        Show this message and exit.
```

**Examples**

```bash
geoviz profile buildings.gpkg
geoviz profile dem.tif --json | jq .band_count
```

---

## info

Display structured metadata for a file (name, type, CRS, bounds, feature count).

```
Usage: geoviz info [OPTIONS] SOURCE

Options:
  -l, --layer TEXT  Layer name
  --json            Output as JSON
  -h, --help        Show this message and exit.
```

---

## preview

Quick preview: generate a default HTML map and save it.

```
Usage: geoviz preview [OPTIONS] SOURCE

Options:
  -o, --output FILE   [default: preview.html]
  --zoom INTEGER      Override zoom level
  -h, --help          Show this message and exit.
```

---

## schema

Print field names and data types for a vector file.

```
Usage: geoviz schema [OPTIONS] SOURCE

Options:
  -l, --layer TEXT  Layer name
  -h, --help        Show this message and exit.
```

**Example output**

```
           Schema: buildings.gpkg
┏━━━━━━━━━━━┳━━━━━━━━━━━━┓
┃ Field     ┃ Type       ┃
┡━━━━━━━━━━━╇━━━━━━━━━━━━┩
│ id        │ int64      │
│ name      │ object     │
│ floors    │ int64      │
│ area_m2   │ float64    │
│ geometry  │ geometry   │
└───────────┴────────────┘
```

---

## stats

Geometry statistics: feature count, CRS, bounds, geometry types, invalid count.

```
Usage: geoviz stats [OPTIONS] SOURCE

Options:
  -l, --layer TEXT  Layer name
  -h, --help        Show this message and exit.
```

---

## validate

Check geometry validity and report issues (invalid, null geometries).

```
Usage: geoviz validate [OPTIONS] SOURCE

Options:
  -l, --layer TEXT  Layer name
  -h, --help        Show this message and exit.
```

Exit code `0` = all valid; `1` = issues found.

---

## convert

Convert a vector file to another format. Reprojects to EPSG:4326 by default.

```
Usage: geoviz convert [OPTIONS] SOURCE DESTINATION

Options:
  -l, --layer TEXT              Input layer name
  --reproject / --no-reproject  Reproject to EPSG:4326  [default: reproject]
  -h, --help                    Show this message and exit.
```

**Supported output formats:** `.geojson` `.gpkg` `.shp` `.parquet` `.fgb` `.csv` `.kml`

**Examples**

```bash
geoviz convert roads.shp roads.geojson
geoviz convert buildings.geojson buildings.gpkg --no-reproject
```

---

## layers

List layers in a multi-layer file (GeoPackage, KML).

```
Usage: geoviz layers [OPTIONS] SOURCE

  -h, --help  Show this message and exit.
```

---

## merge

Merge multiple vector files into one.

```
Usage: geoviz merge [OPTIONS] [SOURCES]...

Options:
  -o, --output FILE  Output file path  [required]
  -h, --help         Show this message and exit.
```

**Example**

```bash
geoviz merge part1.geojson part2.geojson part3.geojson -o merged.geojson
```

---

## formats

List all supported input/output format extensions.

```
Usage: geoviz formats
```

---

## config

Display or reset the geoviz configuration.

```
Usage: geoviz config [OPTIONS]

Options:
  --show   Show current configuration as JSON
  --reset  Reset to defaults
  -h, --help  Show this message and exit.
```

---

## cache

Manage the geoviz disk cache.

```
Usage: geoviz cache [OPTIONS]

Options:
  --info   Show cache location and size
  --clear  Delete all cached files
  -h, --help  Show this message and exit.
```
