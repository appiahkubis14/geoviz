# geoviz

> **Zero-config instant visualization for any geospatial data.**

geoviz turns any geospatial file into a beautiful, interactive map with a single command — no configuration, no GIS expertise required.

---

## Why geoviz?

Traditional geospatial tooling requires knowing the file format, CRS, projection, rendering library, and dozens of configuration options before you can see your data. geoviz eliminates all of that:

```bash
pip install geoviz
geoviz view data.geojson         # → interactive HTML map
geoviz view elevation.tif        # → raster colormap overlay
geoviz compare before.tif after.tif  # → side-by-side diff
```

## Key Features

| Feature | Details |
|---------|---------|
| **Any-to-map** | Auto-detects GeoJSON, Shapefile, GeoTIFF, PMTiles, STAC, NetCDF, GeoParquet, CSV, and 15+ more |
| **Zero setup** | Sensible defaults for CRS reprojection, colormaps, zoom, and styling |
| **Rich CLI** | 15+ commands with progress indicators and colorized output |
| **Python API** | `GeoViz.view()`, `.profile()`, `.compare()`, `.animate()`, and more |
| **Jupyter support** | Interactive widgets with layer toggles and theme switcher |
| **95%+ test coverage** | 200+ tests across all modules |

## Quick Navigation

<div class="grid cards" markdown>

-   :material-rocket-launch: **[Quickstart](quickstart.md)**

    Get from `pip install` to your first map in 2 minutes.

-   :material-format-list-bulleted: **[Supported Formats](formats.md)**

    Full list of input formats with loading notes.

-   :material-palette: **[Themes & Styling](themes.md)**

    Basemap themes, color palettes, and custom styling.

-   :material-console: **[CLI Reference](cli.md)**

    All 15+ CLI commands with examples.

-   :material-code-braces: **[API Reference](api/core.md)**

    Full Python API documentation.

-   :material-cog: **[Configuration](configuration.md)**

    Environment variables and config file format.

</div>
