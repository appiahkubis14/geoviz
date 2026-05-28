# Themes & Styling

## Map Themes

geoviz ships with six built-in basemap themes:

| Theme | Key | Description |
|-------|-----|-------------|
| Light | `light` | CartoDB Positron — clean white background |
| Dark | `dark` | CartoDB Dark Matter — dark background for vibrant data |
| Satellite | `satellite` | Esri World Imagery — real aerial/satellite imagery |
| Terrain | `terrain` | Stamen Terrain — hillshade + terrain features |
| Streets | `streets` | OpenStreetMap standard tiles |
| Toner | `toner` | Stamen Toner — high-contrast B&W |

### Selecting a theme

=== "CLI"

    ```bash
    geoviz --theme dark view cities.geojson -o dark_map.html
    geoviz --theme satellite view forests.geojson -o satellite.html
    ```

=== "Python"

    ```python
    from geoviz import GeoViz

    gv = GeoViz(theme="satellite")
    m = gv.view("forests.geojson")
    ```

=== "Config model"

    ```python
    from geoviz.models import GeoVizConfig, MapOptions, MapTheme

    config = GeoVizConfig()
    config.map_options = MapOptions(theme=MapTheme.DARK)
    ```

---

## Vector Styling

Vector layers accept standard [Folium path options](https://leafletjs.com/reference.html#path):

```python
style = {
    "color":       "#e63946",   # stroke color
    "weight":      2,            # stroke width (px)
    "opacity":     0.9,          # stroke opacity
    "fillColor":   "#e63946",   # fill color (polygons)
    "fillOpacity": 0.4,          # fill opacity
}

m = gv.view("buildings.geojson", style=style)
```

### Point-specific options

```python
style = {
    "radius":      8,            # circle marker radius
    "color":       "#3388ff",
    "fillColor":   "#3388ff",
    "fillOpacity": 0.8,
    "clustering":  True,         # enable MarkerCluster
}
```

### Auto-styling

When no `style` is provided, geoviz picks defaults based on geometry type:

| Geometry | Color | Notes |
|----------|-------|-------|
| Point | `#3388ff` (blue) | radius=6, fillOpacity=0.7 |
| LineString | `#e63946` (red) | weight=2 |
| Polygon | `#2a9d8f` (teal) | weight=1.5, fillOpacity=0.4 |

---

## Raster Styling

```python
style = {
    "colormap": "terrain",   # any matplotlib colormap
    "vmin":     0,            # minimum data value
    "vmax":     3000,         # maximum data value
    "alpha":    0.85,         # layer opacity
    "bands":    [4, 3, 2],   # RGB composite bands (multi-band rasters)
}

m = gv.view("elevation.tif", style=style)
```

### Auto-colormap selection

geoviz automatically picks a colormap based on the band name:

| Keyword in band name | Colormap |
|---------------------|---------|
| `elevation`, `dem`, `height` | `terrain` |
| `temperature`, `temp` | `RdYlBu_r` |
| `ndvi`, `vegetation` | `RdYlGn` |
| `rainfall`, `precip` | `Blues` |
| `population`, `density` | `YlOrRd` |
| *(anything else)* | `viridis` |

---

## Color Palettes

The `ThemeManager` provides curated color palettes:

```python
from geoviz.themes import ThemeManager

tm = ThemeManager()
print(tm.list_palettes())
# ['accessibility', 'categorical', 'diverging_rdbu', 'diverging_rdylgn',
#  'high_contrast', 'sequential_blue', 'sequential_green', 'sequential_red']

colors = tm.get_palette("categorical")
# ['#e41a1c', '#377eb8', '#4daf4a', '#984ea3', '#ff7f00', '#a65628', '#f781bf']

# Colorblind-safe palette
safe = tm.get_colorblind_palette()
```

---

## Custom Basemaps

Register any XYZ tile provider:

```python
from geoviz.themes import ThemeManager

tm = ThemeManager()
tm.register_theme(
    "mapbox_streets",
    "https://api.mapbox.com/styles/v1/mapbox/streets-v12/tiles/{z}/{x}/{y}?access_token=YOUR_TOKEN",
    "© Mapbox © OpenStreetMap",
)
```

Then use it:

```python
from geoviz.models import GeoVizConfig, MapOptions, MapTheme

config = GeoVizConfig()
config.map_options.theme = MapTheme("mapbox_streets")  # if registered
```
