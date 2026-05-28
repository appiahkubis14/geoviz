"""Pydantic models for configuration and metadata in geoviz."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from pydantic import BaseModel, Field, field_validator, model_validator


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class MapTheme(str, Enum):
    """Available map themes."""
    LIGHT = "light"
    DARK = "dark"
    SATELLITE = "satellite"
    TERRAIN = "terrain"
    STREETS = "streets"


class OutputFormat(str, Enum):
    """Supported export formats."""
    HTML = "html"
    PNG = "png"
    SVG = "svg"
    PDF = "pdf"
    JPEG = "jpeg"


class SplitDirection(str, Enum):
    """Direction for split-screen comparison."""
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


class GeometryType(str, Enum):
    """Geometry types for vector layers."""
    POINT = "Point"
    MULTIPOINT = "MultiPoint"
    LINESTRING = "LineString"
    MULTILINESTRING = "MultiLineString"
    POLYGON = "Polygon"
    MULTIPOLYGON = "MultiPolygon"
    GEOMETRY_COLLECTION = "GeometryCollection"
    UNKNOWN = "Unknown"


# ---------------------------------------------------------------------------
# Style models
# ---------------------------------------------------------------------------

class VectorStyle(BaseModel):
    """Styling options for vector (point/line/polygon) layers.

    Attributes:
        fill_color: Fill color as hex string or CSS color name.
        fill_opacity: Fill opacity [0.0–1.0].
        stroke_color: Border/stroke color.
        stroke_width: Border width in pixels.
        stroke_opacity: Border opacity [0.0–1.0].
        point_radius: Radius of point markers in pixels.
        clustering: Enable marker clustering for large point datasets.
        cluster_radius: Radius of cluster area in pixels.
        popup_fields: List of attribute fields to show in popups.
        tooltip_fields: List of fields to show on hover.
    """

    fill_color: str = Field(default="#3388ff", description="Fill / marker color")
    fill_opacity: float = Field(default=0.6, ge=0.0, le=1.0)
    stroke_color: str = Field(default="#3388ff")
    stroke_width: float = Field(default=1.5, ge=0.0)
    stroke_opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    point_radius: int = Field(default=6, ge=1)
    clustering: bool = Field(default=False)
    cluster_radius: int = Field(default=80, ge=10)
    popup_fields: Optional[List[str]] = None
    tooltip_fields: Optional[List[str]] = None

    @field_validator("fill_color", "stroke_color")
    @classmethod
    def validate_color(cls, v: str) -> str:
        """Normalise color: accept hex or CSS names."""
        v = v.strip()
        if not (v.startswith("#") or v.isalpha()):
            raise ValueError(f"Invalid color: {v!r}")
        return v


class RasterStyle(BaseModel):
    """Styling options for raster layers.

    Attributes:
        colormap: Matplotlib colormap name (e.g. ``"viridis"``, ``"terrain"``).
        vmin: Minimum value for colormap stretch. ``None`` = auto.
        vmax: Maximum value for colormap stretch. ``None`` = auto.
        alpha: Overall opacity [0.0–1.0].
        bands: Band indices to display (1-indexed). E.g. ``[3,2,1]`` for RGB.
        percentile_stretch: If True, stretch to p2/p98 percentiles.
        hillshade: Overlay hillshade for elevation rasters.
        nan_color: Color to display for no-data pixels.
    """

    colormap: str = Field(default="viridis")
    vmin: Optional[float] = None
    vmax: Optional[float] = None
    alpha: float = Field(default=0.8, ge=0.0, le=1.0)
    bands: Optional[List[int]] = None
    percentile_stretch: bool = Field(default=True)
    hillshade: bool = Field(default=False)
    nan_color: str = Field(default="transparent")


# ---------------------------------------------------------------------------
# Map / display options
# ---------------------------------------------------------------------------

class MapOptions(BaseModel):
    """Options for the base map and display behaviour.

    Attributes:
        theme: Map base theme.
        center: Override map center ``[lat, lon]``. ``None`` = auto from data.
        zoom: Override zoom level. ``None`` = auto.
        min_zoom: Minimum zoom level.
        max_zoom: Maximum zoom level.
        scroll_wheel_zoom: Enable scroll-wheel zoom.
        attribution: Custom attribution string.
        fullscreen_button: Show fullscreen button.
        layer_control: Show layer toggle panel.
        scale_bar: Show scale bar.
        measure_tool: Show measurement tool.
    """

    theme: MapTheme = MapTheme.LIGHT
    center: Optional[Tuple[float, float]] = None
    zoom: Optional[int] = Field(default=None, ge=1, le=22)
    min_zoom: int = Field(default=1, ge=1)
    max_zoom: int = Field(default=19, le=22)
    scroll_wheel_zoom: bool = True
    attribution: Optional[str] = None
    fullscreen_button: bool = True
    layer_control: bool = True
    scale_bar: bool = True
    measure_tool: bool = False


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------

class ComparisonConfig(BaseModel):
    """Options for side-by-side or swipe comparison views.

    Attributes:
        split_direction: Whether to split horizontally or vertically.
        sync_zoom: Keep both panels at the same zoom level.
        sync_pan: Keep both panels centred on the same location.
        show_difference: Compute and show a difference overlay.
    """

    split_direction: SplitDirection = SplitDirection.VERTICAL
    sync_zoom: bool = True
    sync_pan: bool = True
    show_difference: bool = False


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

class ExportOptions(BaseModel):
    """Options for exporting maps to files.

    Attributes:
        format: Output format.
        quality: JPEG quality [1–100]. Only used for JPEG.
        dpi: Resolution for raster exports.
        width: Output width in pixels.
        height: Output height in pixels.
        embed_data: Embed source data in HTML output.
        include_legend: Add a legend to image exports.
    """

    format: OutputFormat = OutputFormat.HTML
    quality: int = Field(default=90, ge=1, le=100)
    dpi: int = Field(default=150, ge=72)
    width: int = Field(default=1200, ge=100)
    height: int = Field(default=800, ge=100)
    embed_data: bool = True
    include_legend: bool = True


# ---------------------------------------------------------------------------
# Layer metadata
# ---------------------------------------------------------------------------

class LayerMetadata(BaseModel):
    """Metadata describing a single geospatial layer.

    Attributes:
        name: Layer name.
        layer_type: One of ``"vector"``, ``"raster"``, ``"pmtiles"``.
        geometry_type: Dominant geometry type.
        crs: CRS authority string (e.g. ``"EPSG:4326"``).
        bounds: Bounding box ``(xmin, ymin, xmax, ymax)`` in WGS84.
        feature_count: Number of features/pixels.
        file_size_bytes: On-disk size in bytes.
        fields: Dict of field name → type for vector layers.
        min_zoom: Minimum tile zoom level (PMTiles).
        max_zoom: Maximum tile zoom level (PMTiles).
        extra: Any additional format-specific metadata.
    """

    name: str
    layer_type: str = Field(description="'vector', 'raster', or 'pmtiles'")
    geometry_type: GeometryType = GeometryType.UNKNOWN
    crs: Optional[str] = None
    bounds: Optional[Tuple[float, float, float, float]] = None
    feature_count: Optional[int] = Field(default=None, ge=0)
    file_size_bytes: Optional[int] = Field(default=None, ge=0)
    fields: Optional[Dict[str, str]] = None
    min_zoom: Optional[int] = None
    max_zoom: Optional[int] = None
    extra: Dict[str, Any] = Field(default_factory=dict)

    @property
    def file_size_mb(self) -> Optional[float]:
        """File size in megabytes."""
        if self.file_size_bytes is None:
            return None
        return round(self.file_size_bytes / 1_048_576, 2)


# ---------------------------------------------------------------------------
# Performance
# ---------------------------------------------------------------------------

class PerformanceProfile(BaseModel):
    """Tuning knobs for memory-efficient handling of large datasets.

    Attributes:
        max_features: Maximum features to load for preview; None = all.
        chunk_size: Rows per chunk when reading large files.
        max_memory_mb: Memory budget for the operation.
        parallel: Use multiple worker threads.
        n_workers: Number of parallel workers (0 = auto).
        simplify_tolerance: Geometry simplification tolerance in degrees.
            0.0 = no simplification.
        sample_fraction: Fraction of features to sample [0.0–1.0].
            1.0 = no sampling.
    """

    max_features: Optional[int] = Field(default=50_000, ge=1)
    chunk_size: int = Field(default=10_000, ge=100)
    max_memory_mb: int = Field(default=512, ge=64)
    parallel: bool = True
    n_workers: int = Field(default=0, ge=0)
    simplify_tolerance: float = Field(default=0.0, ge=0.0)
    sample_fraction: float = Field(default=1.0, ge=0.01, le=1.0)


# ---------------------------------------------------------------------------
# Top-level configuration
# ---------------------------------------------------------------------------

class GeoVizConfig(BaseModel):
    """Master configuration for a :class:`~geoviz.core.GeoViz` instance.

    Supports loading from environment variables with the prefix ``GEOVIZ_``.

    Attributes:
        theme: Default map theme.
        output_dir: Directory where saved maps are written.
        cache_dir: Directory for the tile / data cache.
        cache_enabled: Whether to cache processed layers.
        max_file_size_mb: Refuse files larger than this (0 = unlimited).
        auto_reproject: Reproject to WGS84 before rendering.
        default_crs: Fallback CRS when the file has none.
        map_options: Default map display options.
        performance: Performance tuning profile.
        export: Default export options.
        open_browser: Open the result in a browser when in script mode.
        verbose: Enable verbose / debug logging.
    """

    theme: MapTheme = MapTheme.LIGHT
    output_dir: Path = Field(default=Path("."))
    cache_dir: Path = Field(default=Path.home() / ".cache" / "geoviz")
    cache_enabled: bool = True
    max_file_size_mb: int = Field(default=500, ge=0)
    auto_reproject: bool = True
    default_crs: str = "EPSG:4326"
    map_options: MapOptions = Field(default_factory=MapOptions)
    performance: PerformanceProfile = Field(default_factory=PerformanceProfile)
    export: ExportOptions = Field(default_factory=ExportOptions)
    open_browser: bool = False
    verbose: bool = False

    model_config = {"env_prefix": "GEOVIZ_", "populate_by_name": True}

    @model_validator(mode="after")
    def ensure_directories_exist(self) -> "GeoVizConfig":
        """Create output and cache directories if they do not exist."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        if self.cache_enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        return self

    @classmethod
    def from_file(cls, path: Union[str, Path]) -> "GeoVizConfig":
        """Load configuration from a TOML or JSON file.

        Args:
            path: Path to the config file. ``.toml`` and ``.json`` are
                supported.

        Returns:
            A populated :class:`GeoVizConfig` instance.

        Raises:
            ConfigError: The file is missing, malformed, or uses an
                unsupported format.

        Example::

            >>> cfg = GeoVizConfig.from_file("geoviz.toml")
        """
        import json

        from geoviz.exceptions import ConfigError

        file = Path(path)
        if not file.exists():
            raise ConfigError(f"Config file not found: {file}", config_key="path")
        try:
            if file.suffix == ".toml":
                try:
                    import tomllib  # Python 3.11+
                except ImportError:
                    import tomli as tomllib  # type: ignore[no-redef]
                data = tomllib.loads(file.read_text())
            elif file.suffix == ".json":
                data = json.loads(file.read_text())
            else:
                raise ConfigError(
                    f"Unsupported config format: {file.suffix!r}. Use .toml or .json",
                    config_key="format",
                )
        except Exception as exc:
            raise ConfigError(f"Cannot parse config file: {exc}", config_key=str(path)) from exc
        return cls.model_validate(data)
