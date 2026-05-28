# Configuration

geoviz can be configured via a JSON/TOML config file, environment variables,
or directly through the `GeoVizConfig` Python model.

---

## Config File

Create `~/.config/geoviz/config.json` (or any path, then load it explicitly):

```json
{
  "theme": "dark",
  "output_dir": "~/maps",
  "auto_reproject": true,
  "default_crs": "EPSG:4326",
  "open_browser": false,
  "verbose": false,
  "cache_enabled": true,
  "performance": {
    "max_features": 50000,
    "simplify_tolerance": 0.0,
    "sample_fraction": 1.0,
    "chunk_size": 10000
  },
  "map_options": {
    "zoom": null,
    "center": null,
    "layer_control": true,
    "scale_bar": false
  }
}
```

Load explicitly in Python:

```python
from geoviz.models import GeoVizConfig
from geoviz.core import GeoViz

config = GeoVizConfig.from_file("~/.config/geoviz/config.json")
gv = GeoViz(config=config)
```

---

## Environment Variables

All config keys are also settable via `GEOVIZ_` prefixed environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `GEOVIZ_THEME` | `light` | Default basemap theme |
| `GEOVIZ_OUTPUT_DIR` | `.` | Directory for saved maps |
| `GEOVIZ_OPEN_BROWSER` | `false` | Auto-open browser after render |
| `GEOVIZ_VERBOSE` | `false` | Enable debug logging |
| `GEOVIZ_CACHE_ENABLED` | `true` | Enable in-memory layer cache |
| `GEOVIZ_CACHE_DIR` | `~/.cache/geoviz` | Disk cache directory |
| `GEOVIZ_AUTO_REPROJECT` | `true` | Reproject layers to WGS84 |
| `GEOVIZ_DEFAULT_CRS` | `EPSG:4326` | Target CRS for reprojection |
| `GEOVIZ_MAX_FEATURES` | `100000` | Row limit for vector reads |
| `GEOVIZ_SIMPLIFY_TOLERANCE` | `0.0` | Auto-simplify tolerance (degrees) |

**Example**

```bash
export GEOVIZ_THEME=satellite
export GEOVIZ_MAX_FEATURES=25000
geoviz view large_dataset.geojson
```

---

## Python API Configuration

```python
from pathlib import Path
from geoviz.models import (
    GeoVizConfig,
    MapOptions,
    MapTheme,
    PerformanceProfile,
)
from geoviz.core import GeoViz

config = GeoVizConfig(
    theme=MapTheme.DARK,
    output_dir=Path("~/maps"),
    auto_reproject=True,
    open_browser=False,
    cache_enabled=True,
    performance=PerformanceProfile(
        max_features=50_000,
        simplify_tolerance=0.001,  # degrees
        sample_fraction=0.5,       # use 50% of features for huge datasets
        chunk_size=5_000,
    ),
    map_options=MapOptions(
        zoom=6,
        layer_control=True,
        scale_bar=True,
    ),
)

gv = GeoViz(config=config)
```

---

## Performance Tuning

| Scenario | Recommended Settings |
|----------|----------------------|
| Small files (< 10k features) | Default settings |
| Medium files (10k–100k) | `max_features=50000`, `simplify_tolerance=0.0001` |
| Large files (100k–1M) | `max_features=100000`, `sample_fraction=0.1`, `simplify_tolerance=0.001` |
| Very large rasters | Use `overview_level=1` or `2` in `RasterVisualizer.read_band()` |
| Remote STAC assets | `chunk_size=2000` |

---

## Cache

geoviz caches loaded GeoDataFrames in-memory by default (keyed on resolved
file path). Clear the cache explicitly:

```python
gv = GeoViz()
n = gv.clear_cache()
print(f"Cleared {n} entries")
```

Or via the CLI:

```bash
geoviz cache --clear
geoviz cache --info    # show location and size
```

Disable caching entirely:

```python
config = GeoVizConfig(cache_enabled=False)
```
