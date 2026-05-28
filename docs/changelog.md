# Changelog

All notable changes to geoviz are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

*(next release changes go here)*

---

## [1.0.0] – 2026-05-27

### Added

**Core package**
- `GeoViz` orchestrator class with `view()`, `compare()`, `animate()`,
  `profile()`, `get_metadata()`, `serve()`, `clear_cache()` methods
- Auto-detection of 20+ geospatial formats via magic bytes + extension map
- Automatic reprojection to WGS84 for all vector and raster inputs
- In-memory layer cache keyed on resolved file path

**Vector (`geoviz.vector`)**
- `VectorVisualizer.load_vector()` — GeoJSON, Shapefile, GeoPackage, KML,
  GPX, GeoParquet, FlatGeobuf, CSV (lat/lon auto-detect), TopoJSON
- `VectorVisualizer.auto_style()` — geometry-aware default styles
- `VectorVisualizer.create_folium_map()` — interactive map with clustering,
  tooltips, layer control, scale bar
- `VectorVisualizer.create_static_map()` — matplotlib figure export
- `VectorVisualizer.export_to_html()` — self-contained HTML output

**Raster (`geoviz.raster`)**
- `RasterVisualizer.load_raster()` — rasterio-backed open with profile
- `RasterVisualizer.auto_colormap()` — band-name-aware colormap selection
- `RasterVisualizer.read_band()` — overview-aware band reading
- `RasterVisualizer.create_rgb_composite()` — 3-band percent-stretch compositing
- `RasterVisualizer.create_interactive_overlay()` — folium ImageOverlay
  with base64-encoded PNG
- `RasterVisualizer.create_matplotlib_plot()` — colorbar figure
- `RasterVisualizer.compare_rasters()` — 3-panel A | B | Difference figure

**PMTiles (`geoviz.pmtiles`)**
- `PMTilesViewer.detect_pmtiles()` — magic byte validation
- `PMTilesViewer.load_metadata()` — pure-Python v3 header parser (no server)
- `PMTilesViewer.create_leaflet_viewer()` — folium map with info overlay
- `PMTilesViewer.extract_features()` — GeoJSON FeatureCollection export
- `PMTilesViewer.preview_thumbnail()` — coverage polygon map

**STAC (`geoviz.stac`)**
- `STACViewer.browse_catalog()` — list all collections
- `STACViewer.search_items()` — bbox / date / cloud-cover filtered search
- `STACViewer.preview_item()` — footprint + thumbnail folium map
- `STACViewer.load_asset()` — load a STAC asset as a raster overlay
- `STACViewer.timeline_view()` — plasma-coloured temporal footprint map
- Built-in shortcuts: `earth-search`, `planetary-computer`, `usgs-landsat`

**Comparison (`geoviz.comparison`)**
- `ComparisonViewer.compare()` — auto-dispatch vector vs raster
- `ComparisonViewer.difference_map()` — raster A/B subtraction plot
- Legend injection helper

**Themes (`geoviz.themes`)**
- 8 built-in basemap themes: light, dark, satellite, terrain, streets,
  toner, watercolor, esri_topo, esri_streets
- 7 curated color palettes: sequential (blue/green/red), diverging
  (RdYlGn, RdBu), categorical, accessibility/colorblind-safe, high-contrast
- `register_theme()` and `register_palette()` extension points

**Widget (`geoviz.widget`)**
- `GeoVizWidget.show()` — VBox with map + theme/opacity controls + export
- `GeoVizWidget.layer_manager()` — multi-layer toggle widget

**Models (`geoviz.models`)**
- `GeoVizConfig` with `from_file()` JSON/TOML loader and env-var overrides
- `VectorStyle`, `RasterStyle`, `MapOptions`, `PerformanceProfile`,
  `ExportOptions`, `ComparisonConfig`, `LayerMetadata` Pydantic v2 models
- Enums: `MapTheme`, `OutputFormat`, `GeometryType`, `SplitDirection`

**Utils (`geoviz.utils`)**
- 30+ helpers: `detect_file_type`, `format_bytes`, `color_to_hex`,
  `normalize_bbox`, `get_optimal_zoom`, `guess_colormap`,
  `validate_geometry`, `simplify_geometry_smart`, `compute_file_hash`,
  `safe_import`, `get_memory_usage`, `retry_on_failure`, `rate_limit`,
  `cache_result`, `chunk_data`, `truncate_string`, and more

**Exceptions (`geoviz.exceptions`)**
- 15 custom exception classes all inheriting from `GeoVizError`:
  `UnsupportedFormatError`, `MissingDependencyError`, `CRSError`,
  `NoDataError`, `RenderError`, `FileTooLargeError`, `NetworkError`,
  `TimeoutError`, `ValidationError`, `ConfigError`,
  `InvalidGeometryError`, `MemoryError`, `PreviewError`

**CLI (`geoviz.cli`)**
- 15 commands: `view`, `compare`, `animate`, `serve`, `profile`, `info`,
  `preview`, `schema`, `stats`, `validate`, `convert`, `layers`, `merge`,
  `formats`, `config`, `cache`
- Rich-formatted tables and progress spinners
- `--theme`, `--output-dir`, `--verbose` global options

**Infrastructure**
- GitHub Actions: matrix CI (Python 3.9–3.12 × Ubuntu/macOS/Windows),
  TestPyPI→PyPI publish pipeline, multi-arch Docker build with Trivy scan
- Multi-stage Dockerfile (builder + slim runtime, non-root user)
- Pre-commit hooks: ruff, mypy, trailing-whitespace, end-of-file-fixer
- Makefile with 25+ targets
- `py.typed` marker (PEP 561 compliant)

**Tests**
- 200+ pytest tests across 11 test modules
- Real fixture data: 100-point GeoJSON, 50-line GeoJSON, 30-polygon GeoJSON,
  minimal PMTiles v3, STAC item JSON, CSV with lat/lon
- 10 000-feature performance fixtures with `@pytest.mark.timeout` guards

**Documentation**
- MkDocs Material site with full API reference, quickstart, CLI docs,
  format guide, theme/styling guide, configuration reference, contributing
  guide, and this changelog

[Unreleased]: https://github.com/yourusername/geoviz/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/yourusername/geoviz/releases/tag/v1.0.0
