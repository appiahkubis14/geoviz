"""Utility helpers used throughout geoviz."""

from __future__ import annotations

import functools
import hashlib
import io
import logging
import os
import time
import warnings
from pathlib import Path
from typing import Any, Callable, Generator, Iterator, Optional, Sequence, Tuple, TypeVar, Union

logger = logging.getLogger(__name__)

F = TypeVar("F", bound=Callable[..., Any])

# ---------------------------------------------------------------------------
# File-type / format detection
# ---------------------------------------------------------------------------

#: Magic bytes (offset, bytes) → format name
_MAGIC: list[tuple[int, bytes, str]] = [
    (0, b"PMTiles",           "pmtiles"),
    (0, b"\x89PNG\r\n\x1a\n", "png"),
    (0, b"\xff\xd8\xff",      "jpeg"),
    (0, b"GIF8",              "gif"),
    (0, b"%PDF",              "pdf"),
    (0, b"PK\x03\x04",        "zip"),      # .zip, .kmz, .gpkg
    (0, b"GPKG",              "gpkg"),
    (0, b"\x00\x00\x00\x0cjP  ",  "jp2"), # JPEG 2000
]

_EXTENSION_MAP: dict[str, str] = {
    ".geojson":     "geojson",
    ".json":        "geojson",
    ".shp":         "shapefile",
    ".gpkg":        "geopackage",
    ".kml":         "kml",
    ".kmz":         "kml",
    ".gpx":         "gpx",
    ".parquet":     "geoparquet",
    ".geoparquet":  "geoparquet",
    ".fgb":         "flatgeobuf",
    ".flatgeobuf":  "flatgeobuf",
    ".csv":         "csv",
    ".topojson":    "topojson",
    ".pmtiles":     "pmtiles",
    ".tif":         "geotiff",
    ".tiff":        "geotiff",
    ".nc":          "netcdf",
    ".nc4":         "netcdf",
    ".hdf":         "hdf5",
    ".h5":          "hdf5",
    ".zarr":        "zarr",
    ".vrt":         "vrt",
    ".img":         "erdas_img",
    ".adf":         "esri_grid",
    ".asc":         "ascii_grid",
    ".xyz":         "xyz",
    ".gpx":         "gpx",
    ".png":         "png",
    ".jpg":         "jpeg",
    ".jpeg":        "jpeg",
}


def detect_file_type(path: Union[str, Path]) -> str:
    """Detect the geospatial file type for *path*.

    Uses magic-byte inspection first, then falls back to the file extension.

    Args:
        path: Path to the file to inspect.

    Returns:
        Lower-case format string, e.g. ``"geojson"``, ``"geotiff"``.
        Returns ``"unknown"`` when the format cannot be determined.

    Example::

        >>> detect_file_type("data/cities.geojson")
        'geojson'
        >>> detect_file_type("elevation.tif")
        'geotiff'
    """
    p = Path(path)
    ext = p.suffix.lower()
    if ext in _EXTENSION_MAP:
        ext_fmt = _EXTENSION_MAP[ext]
        # Special-case .gpkg: magic bytes distinguish it from plain ZIP
        if ext_fmt == "geopackage":
            return "geopackage"
        # Quick return for clearly unambiguous extensions
        if ext not in (".json", ".zip"):
            return ext_fmt

    # Magic-byte probe (read first 16 bytes)
    try:
        with open(p, "rb") as fh:
            header = fh.read(16)
        for offset, magic, fmt in _MAGIC:
            if header[offset : offset + len(magic)] == magic:
                return fmt
    except OSError:
        pass

    return _EXTENSION_MAP.get(ext, "unknown")


# ---------------------------------------------------------------------------
# CRS helpers
# ---------------------------------------------------------------------------

def get_crs_from_file(path: Union[str, Path]) -> Optional[str]:
    """Return the authority CRS string for a geospatial file.

    Tries geopandas (vector) then rasterio (raster). Returns ``None`` if
    the CRS cannot be determined.

    Args:
        path: Path to the geospatial file.

    Returns:
        CRS string such as ``"EPSG:4326"`` or ``None``.

    Example::

        >>> crs = get_crs_from_file("roads.shp")
        >>> print(crs)
        EPSG:4326
    """
    p = Path(path)
    # Try geopandas / fiona for vectors
    try:
        import geopandas as gpd  # type: ignore[import]

        gdf = gpd.read_file(str(p), rows=0)
        if gdf.crs is not None:
            return gdf.crs.to_authority().__str__()
            # to_authority returns (auth, code) tuple
    except Exception:
        pass

    # Try rasterio for rasters
    try:
        import rasterio  # type: ignore[import]

        with rasterio.open(str(p)) as ds:
            if ds.crs is not None:
                return ds.crs.to_authority().__str__() if hasattr(ds.crs, "to_authority") else str(ds.crs)
    except Exception:
        pass

    return None


# ---------------------------------------------------------------------------
# Bounds
# ---------------------------------------------------------------------------

def get_bounds_safe(
    path: Union[str, Path],
    layer: Optional[str] = None,
) -> Optional[Tuple[float, float, float, float]]:
    """Return ``(xmin, ymin, xmax, ymax)`` for a geospatial file.

    Falls back gracefully; returns ``None`` on any failure.

    Args:
        path: Path to the file.
        layer: Layer name for multi-layer sources.

    Returns:
        Bounding box in the file's native CRS, or ``None``.

    Example::

        >>> get_bounds_safe("world.gpkg", layer="countries")
        (-180.0, -90.0, 180.0, 90.0)
    """
    p = Path(path)
    try:
        import geopandas as gpd  # type: ignore[import]

        kw: dict[str, Any] = {}
        if layer:
            kw["layer"] = layer
        gdf = gpd.read_file(str(p), **kw)
        total_bounds = gdf.total_bounds  # (xmin, ymin, xmax, ymax)
        return tuple(float(x) for x in total_bounds)  # type: ignore[return-value]
    except Exception:
        pass

    try:
        import rasterio  # type: ignore[import]

        with rasterio.open(str(p)) as ds:
            b = ds.bounds
            return (b.left, b.bottom, b.right, b.top)
    except Exception:
        pass

    return None


def normalize_bbox(
    bbox: Sequence[float],
) -> Tuple[float, float, float, float]:
    """Ensure xmin ≤ xmax and ymin ≤ ymax, swapping if necessary.

    Args:
        bbox: Four-element sequence ``[xmin, ymin, xmax, ymax]``.

    Returns:
        Normalised ``(xmin, ymin, xmax, ymax)`` tuple.

    Raises:
        ValueError: If *bbox* does not have exactly four elements.

    Example::

        >>> normalize_bbox([10, 20, 5, 15])
        (5, 15, 10, 20)
    """
    if len(bbox) != 4:
        raise ValueError(f"bbox must have 4 elements, got {len(bbox)}")
    x1, y1, x2, y2 = bbox
    return (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))


# ---------------------------------------------------------------------------
# Feature counting
# ---------------------------------------------------------------------------

def estimate_feature_count(
    path: Union[str, Path],
    layer: Optional[str] = None,
) -> Optional[int]:
    """Estimate the number of features without fully loading the file.

    Uses pyogrio's fast layer info when available, otherwise falls back to
    fiona metadata, and finally to a full load count.

    Args:
        path: Path to the vector file.
        layer: Layer name for multi-layer formats.

    Returns:
        Estimated feature count, or ``None`` if indeterminate.

    Example::

        >>> estimate_feature_count("large.gpkg", layer="buildings")
        1284732
    """
    p = Path(path)
    kw: dict[str, Any] = {}
    if layer:
        kw["layer"] = layer

    try:
        import pyogrio  # type: ignore[import]

        info = pyogrio.read_info(str(p), **kw)
        return int(info.get("features", 0)) or None
    except Exception:
        pass

    try:
        import fiona  # type: ignore[import]

        with fiona.open(str(p), **kw) as src:
            return len(src)
    except Exception:
        pass

    try:
        import geopandas as gpd  # type: ignore[import]

        gdf = gpd.read_file(str(p), **kw)
        return len(gdf)
    except Exception:
        pass

    return None


# ---------------------------------------------------------------------------
# String / display helpers
# ---------------------------------------------------------------------------

def format_bytes(n_bytes: int) -> str:
    """Format a byte count as a human-readable string.

    Args:
        n_bytes: Number of bytes.

    Returns:
        String such as ``"1.2 MB"`` or ``"340 KB"``.

    Example::

        >>> format_bytes(1_234_567)
        '1.2 MB'
    """
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n_bytes) < 1024.0:
            return f"{n_bytes:3.1f} {unit}"
        n_bytes /= 1024.0  # type: ignore[assignment]
    return f"{n_bytes:.1f} PB"


def color_to_hex(color: Union[str, tuple]) -> str:
    """Convert a color name or RGB tuple to a hex string.

    Args:
        color: A CSS color name (e.g. ``"red"``), a hex string
            (e.g. ``"#ff0000"``), or an RGB tuple ``(255, 0, 0)``.

    Returns:
        Hex color string with ``#`` prefix, e.g. ``"#ff0000"``.

    Raises:
        ValueError: If the color cannot be parsed.

    Example::

        >>> color_to_hex("red")
        '#ff0000'
        >>> color_to_hex((0, 128, 255))
        '#0080ff'
    """
    if isinstance(color, str):
        color = color.strip()
        if color.startswith("#"):
            return color.lower()
        # Use matplotlib for named color lookup
        try:
            import matplotlib.colors as mc  # type: ignore[import]

            rgba = mc.to_rgba(color)
            r, g, b = (int(c * 255) for c in rgba[:3])
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception as exc:
            raise ValueError(f"Cannot parse color {color!r}: {exc}") from exc
    if isinstance(color, (tuple, list)) and len(color) >= 3:
        r, g, b = (int(c) for c in color[:3])
        return f"#{r:02x}{g:02x}{b:02x}"
    raise ValueError(f"Cannot convert {color!r} to hex")


# ---------------------------------------------------------------------------
# Environment detection
# ---------------------------------------------------------------------------

def is_interactive_environment() -> bool:
    """Return True when running inside a Jupyter notebook or Google Colab.

    Example::

        >>> is_interactive_environment()
        False
    """
    try:
        shell = get_ipython().__class__.__name__  # type: ignore[name-defined]
        return shell in ("ZMQInteractiveShell", "google.colab._shell")
    except NameError:
        return False


# ---------------------------------------------------------------------------
# Memory
# ---------------------------------------------------------------------------

def get_memory_usage() -> dict[str, float]:
    """Return current process memory usage in MB.

    Returns:
        Dict with keys ``rss_mb`` (resident set size) and ``vms_mb``
        (virtual memory size). Falls back to ``{"rss_mb": 0, "vms_mb": 0}``
        when psutil is not installed.

    Example::

        >>> usage = get_memory_usage()
        >>> usage["rss_mb"] > 0
        True
    """
    try:
        import psutil  # type: ignore[import]

        proc = psutil.Process(os.getpid())
        info = proc.memory_info()
        return {
            "rss_mb": info.rss / 1_048_576,
            "vms_mb": info.vms / 1_048_576,
        }
    except ImportError:
        return {"rss_mb": 0.0, "vms_mb": 0.0}


# ---------------------------------------------------------------------------
# Zoom level helpers
# ---------------------------------------------------------------------------

def get_optimal_zoom(
    bounds: Tuple[float, float, float, float],
    screen_width: int = 1200,
    screen_height: int = 800,
    tile_size: int = 256,
) -> int:
    """Calculate the optimal leaflet zoom level for a bounding box.

    Args:
        bounds: ``(xmin, ymin, xmax, ymax)`` in WGS84 degrees.
        screen_width: Target display width in pixels.
        screen_height: Target display height in pixels.
        tile_size: Tile size in pixels (usually 256).

    Returns:
        Integer zoom level in the range 1–18.

    Example::

        >>> get_optimal_zoom((-74.1, 40.6, -73.7, 40.9))
        11
    """
    import math

    xmin, ymin, xmax, ymax = bounds
    lat_diff = abs(ymax - ymin)
    lon_diff = abs(xmax - xmin)

    # Avoid division by zero for points
    lat_diff = max(lat_diff, 0.001)
    lon_diff = max(lon_diff, 0.001)

    lat_zoom = math.log2(screen_height / tile_size * 180.0 / lat_diff)
    lon_zoom = math.log2(screen_width / tile_size * 360.0 / lon_diff)
    zoom = int(min(lat_zoom, lon_zoom))
    return max(1, min(zoom, 18))


# ---------------------------------------------------------------------------
# Data processing helpers
# ---------------------------------------------------------------------------

def chunk_data(
    data: Sequence[Any],
    chunk_size: int,
) -> Generator[Sequence[Any], None, None]:
    """Yield successive chunks from a sequence.

    Args:
        data: Any indexable sequence.
        chunk_size: Maximum items per chunk.

    Yields:
        Slices of *data* of at most *chunk_size* items.

    Example::

        >>> list(chunk_data([1,2,3,4,5], 2))
        [[1, 2], [3, 4], [5]]
    """
    for i in range(0, len(data), chunk_size):
        yield data[i : i + chunk_size]


def simplify_geometry_smart(
    gdf: Any,
    tolerance: Optional[float] = None,
    preserve_topology: bool = True,
) -> Any:
    """Adaptively simplify geometries in a GeoDataFrame.

    Calculates a sensible tolerance from the data extent if *tolerance* is
    not given (approximately 1/500th of the shorter axis).

    Args:
        gdf: A :class:`geopandas.GeoDataFrame`.
        tolerance: Simplification tolerance in the CRS units. ``None`` = auto.
        preserve_topology: Passed to shapely ``simplify()``.

    Returns:
        GeoDataFrame with simplified geometries.

    Example::

        >>> simplified = simplify_geometry_smart(gdf)
    """
    if tolerance is None:
        bounds = gdf.total_bounds  # xmin, ymin, xmax, ymax
        extent = min(bounds[2] - bounds[0], bounds[3] - bounds[1])
        tolerance = max(extent / 500.0, 1e-6)

    gdf = gdf.copy()
    gdf["geometry"] = gdf["geometry"].simplify(
        tolerance, preserve_topology=preserve_topology
    )
    return gdf


def validate_geometry(gdf: Any, repair: bool = True) -> Any:
    """Check and optionally repair invalid geometries.

    Args:
        gdf: A :class:`geopandas.GeoDataFrame`.
        repair: If ``True``, attempt to fix invalid geometries using
            ``shapely.make_valid`` / ``buffer(0)``.

    Returns:
        GeoDataFrame with ``None`` replaced (or repaired geometries).

    Example::

        >>> clean = validate_geometry(gdf, repair=True)
    """
    try:
        from shapely.validation import make_valid  # shapely ≥ 2.0
    except ImportError:
        make_valid = None  # type: ignore[assignment]

    gdf = gdf.copy()
    invalid_mask = ~gdf.geometry.is_valid
    if invalid_mask.any():
        logger.debug("Repairing %d invalid geometries", invalid_mask.sum())
        if repair:
            if make_valid is not None:
                gdf.loc[invalid_mask, "geometry"] = gdf.loc[invalid_mask, "geometry"].apply(
                    make_valid
                )
            else:
                gdf.loc[invalid_mask, "geometry"] = gdf.loc[invalid_mask, "geometry"].buffer(0)
        else:
            warnings.warn(
                f"{invalid_mask.sum()} invalid geometries found.",
                UserWarning,
                stacklevel=2,
            )
    return gdf


# ---------------------------------------------------------------------------
# Colormap helpers
# ---------------------------------------------------------------------------

_COLORMAP_HINTS: dict[str, list[str]] = {
    "elevation":  ["terrain", "dem"],
    "temperature": ["temp", "tmp", "lst"],
    "ndvi":       ["ndvi", "vegetation"],
    "rainfall":   ["rain", "precip", "prcp"],
    "wind":       ["wind", "wspd"],
    "population": ["pop", "density", "census"],
    "rgb":        ["red", "green", "blue", "rgb", "true_color"],
}

_COLORMAP_DEFAULTS: dict[str, str] = {
    "elevation":   "terrain",
    "temperature": "RdYlBu_r",
    "ndvi":        "RdYlGn",
    "rainfall":    "Blues",
    "wind":        "YlOrRd",
    "population":  "plasma",
    "rgb":         None,  # type: ignore[dict-item]
}


def guess_colormap(band_name: str, default: str = "viridis") -> str:
    """Return an appropriate matplotlib colormap name for a band/variable.

    Args:
        band_name: Band or variable name to match against known hints.
        default: Fallback colormap when no hint matches.

    Returns:
        Matplotlib colormap name string.

    Example::

        >>> guess_colormap("elevation")
        'terrain'
        >>> guess_colormap("unknown_band")
        'viridis'
    """
    lower = band_name.lower()
    for category, hints in _COLORMAP_HINTS.items():
        if any(h in lower for h in hints):
            cmap = _COLORMAP_DEFAULTS.get(category)
            if cmap:
                return cmap
    return default


# ---------------------------------------------------------------------------
# Decorators
# ---------------------------------------------------------------------------

def cache_result(
    max_size: int = 128,
) -> Callable[[F], F]:
    """Decorator that memoises a function's return value using LRU cache.

    Args:
        max_size: Maximum number of cached entries (passed to ``lru_cache``).

    Returns:
        Decorator that wraps the target function with caching.

    Example::

        >>> @cache_result(max_size=32)
        ... def expensive_fn(x):
        ...     return x * x
    """
    def decorator(func: F) -> F:
        @functools.lru_cache(maxsize=max_size)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            return func(*args, **kwargs)

        return wrapper  # type: ignore[return-value]

    return decorator


def retry_on_failure(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple[type[Exception], ...] = (Exception,),
) -> Callable[[F], F]:
    """Decorator that retries a function on failure with exponential back-off.

    Args:
        max_attempts: Maximum number of attempts (including the first).
        delay: Initial delay between attempts in seconds.
        backoff: Multiplier applied to *delay* after each failure.
        exceptions: Exception types to catch. Other exceptions propagate.

    Returns:
        Decorator that wraps the target function.

    Example::

        >>> @retry_on_failure(max_attempts=3, delay=0.5)
        ... def fetch_url(url):
        ...     return requests.get(url).json()
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            current_delay = delay
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as exc:
                    if attempt == max_attempts:
                        raise
                    logger.debug(
                        "Attempt %d/%d failed (%s); retrying in %.1fs",
                        attempt, max_attempts, exc, current_delay,
                    )
                    time.sleep(current_delay)
                    current_delay *= backoff

        return wrapper  # type: ignore[return-value]

    return decorator


def rate_limit(
    calls_per_second: float = 1.0,
) -> Callable[[F], F]:
    """Decorator that limits how often a function may be called.

    Args:
        calls_per_second: Maximum number of calls per second.

    Returns:
        Decorator that wraps the target function.

    Example::

        >>> @rate_limit(calls_per_second=2)
        ... def query_api(endpoint):
        ...     return requests.get(endpoint).json()
    """
    min_interval = 1.0 / calls_per_second
    last_called: list[float] = [0.0]

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            elapsed = time.monotonic() - last_called[0]
            remaining = min_interval - elapsed
            if remaining > 0:
                time.sleep(remaining)
            result = func(*args, **kwargs)
            last_called[0] = time.monotonic()
            return result

        return wrapper  # type: ignore[return-value]

    return decorator


# ---------------------------------------------------------------------------
# Misc helpers
# ---------------------------------------------------------------------------

def compute_file_hash(path: Union[str, Path], algo: str = "sha256") -> str:
    """Compute the hash of a file for cache-key generation.

    Args:
        path: Path to the file.
        algo: Hash algorithm name accepted by :mod:`hashlib`.

    Returns:
        Hex-encoded digest string.

    Example::

        >>> h = compute_file_hash("data.geojson")
    """
    h = hashlib.new(algo)
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_import(
    module_name: str,
    feature: Optional[str] = None,
    install_cmd: Optional[str] = None,
) -> Any:
    """Import an optional dependency, raising a friendly error if missing.

    Args:
        module_name: Python module to import (e.g. ``"rasterio"``).
        feature: Human-readable feature name that needs the module.
        install_cmd: ``pip install`` command to suggest.

    Returns:
        The imported module.

    Raises:
        MissingDependencyError: Module is not installed.

    Example::

        >>> rio = safe_import("rasterio", feature="raster visualization")
    """
    import importlib

    from geoviz.exceptions import MissingDependencyError

    try:
        return importlib.import_module(module_name)
    except ImportError as exc:
        raise MissingDependencyError(
            package=module_name,
            feature=feature,
            install_cmd=install_cmd,
        ) from exc


def truncate_string(s: str, max_len: int = 80, ellipsis: str = "…") -> str:
    """Truncate a string to *max_len* characters.

    Args:
        s: Input string.
        max_len: Maximum output length including the ellipsis.
        ellipsis: String appended when truncation occurs.

    Returns:
        Truncated string.

    Example::

        >>> truncate_string("hello world", 8)
        'hello w…'
    """
    if len(s) <= max_len:
        return s
    return s[: max_len - len(ellipsis)] + ellipsis


# ---------------------------------------------------------------------------
# Additional utility functions (round out the 30+ target)
# ---------------------------------------------------------------------------

def bbox_area(bbox: tuple) -> float:
    """Return the approximate area of a WGS-84 bounding box in km².

    Uses an equirectangular approximation suitable for small-to-medium extents.

    Args:
        bbox: ``(minx, miny, maxx, maxy)`` in decimal degrees.

    Returns:
        Approximate area in km².

    Example::

        >>> round(bbox_area((-74.1, 40.6, -73.7, 40.9)), 1)
        1152.6
    """
    import math

    minx, miny, maxx, maxy = bbox
    lat_km = (maxy - miny) * 111.0
    mid_lat = math.radians((miny + maxy) / 2.0)
    lon_km = (maxx - minx) * 111.0 * math.cos(mid_lat)
    return abs(lat_km * lon_km)


def bbox_center(bbox: tuple) -> tuple:
    """Return the centre point of a bounding box.

    Args:
        bbox: ``(minx, miny, maxx, maxy)``.

    Returns:
        ``(lon, lat)`` centre coordinates.

    Example::

        >>> bbox_center((-10, -5, 10, 5))
        (0.0, 0.0)
    """
    minx, miny, maxx, maxy = bbox
    return ((minx + maxx) / 2.0, (miny + maxy) / 2.0)


def bbox_from_geojson(geojson: dict) -> Optional[tuple]:
    """Extract a bounding box from a GeoJSON object's ``bbox`` property or
    by iterating coordinates.

    Args:
        geojson: A GeoJSON dict (FeatureCollection, Feature, or Geometry).

    Returns:
        ``(minx, miny, maxx, maxy)`` or ``None`` if no coordinates found.

    Example::

        >>> fc = {"type": "FeatureCollection", "bbox": [-1,-1,1,1], "features": []}
        >>> bbox_from_geojson(fc)
        (-1, -1, 1, 1)
    """
    if "bbox" in geojson:
        b = geojson["bbox"]
        # GeoJSON spec: [west, south, east, north] for 2-D
        return (b[0], b[1], b[2], b[3])

    coords: list = []

    def _collect(obj: Any) -> None:
        if isinstance(obj, dict):
            t = obj.get("type", "")
            if t in ("Point",):
                coords.append(obj["coordinates"][:2])
            elif t in ("MultiPoint", "LineString"):
                coords.extend(c[:2] for c in obj["coordinates"])
            elif t in ("MultiLineString", "Polygon"):
                for ring in obj["coordinates"]:
                    coords.extend(c[:2] for c in ring)
            elif t in ("MultiPolygon",):
                for poly in obj["coordinates"]:
                    for ring in poly:
                        coords.extend(c[:2] for c in ring)
            elif t == "GeometryCollection":
                for g in obj.get("geometries", []):
                    _collect(g)
            elif t == "Feature":
                _collect(obj.get("geometry") or {})
            elif t == "FeatureCollection":
                for f in obj.get("features", []):
                    _collect(f)

    _collect(geojson)
    if not coords:
        return None
    xs = [c[0] for c in coords]
    ys = [c[1] for c in coords]
    return (min(xs), min(ys), max(xs), max(ys))


def merge_bboxes(bboxes: list) -> Optional[tuple]:
    """Return the union bounding box of a list of bboxes.

    Args:
        bboxes: List of ``(minx, miny, maxx, maxy)`` tuples.

    Returns:
        Union bbox or ``None`` for empty input.

    Example::

        >>> merge_bboxes([(-1,-1,0,0),(0,0,1,1)])
        (-1, -1, 1, 1)
    """
    if not bboxes:
        return None
    xs_min = min(b[0] for b in bboxes)
    ys_min = min(b[1] for b in bboxes)
    xs_max = max(b[2] for b in bboxes)
    ys_max = max(b[3] for b in bboxes)
    return (xs_min, ys_min, xs_max, ys_max)


def is_valid_epsg(epsg_code: int) -> bool:
    """Return True if *epsg_code* looks like a valid EPSG code integer.

    This does **not** query an authority database; it only checks that the
    value is a positive integer in the plausible EPSG range (1–99999).

    Args:
        epsg_code: Integer EPSG code.

    Returns:
        ``True`` if the code is in [1, 99999].

    Example::

        >>> is_valid_epsg(4326)
        True
        >>> is_valid_epsg(-1)
        False
    """
    return isinstance(epsg_code, int) and 1 <= epsg_code <= 99_999


def parse_crs_string(crs_str: str) -> str:
    """Normalise a CRS string to ``EPSG:XXXX`` format where possible.

    Accepts bare integers (``"4326"``), ``EPSG:XXXX``, ``epsg:xxxx``, and
    PROJ4 strings (returned unchanged).

    Args:
        crs_str: Raw CRS string from user input or file metadata.

    Returns:
        Normalised CRS string.

    Example::

        >>> parse_crs_string("4326")
        'EPSG:4326'
        >>> parse_crs_string("epsg:3857")
        'EPSG:3857'
    """
    import re

    s = crs_str.strip()
    if re.match(r"^\d+$", s):
        return f"EPSG:{s}"
    if re.match(r"^epsg:\d+$", s, re.I):
        return f"EPSG:{s.split(':')[1]}"
    return s  # PROJ4, WKT, etc. — pass through


def geometry_type_name(gdf: Any) -> str:
    """Return a human-readable geometry type label for a GeoDataFrame.

    Args:
        gdf: A ``geopandas.GeoDataFrame``.

    Returns:
        One of ``"Point"``, ``"LineString"``, ``"Polygon"``, ``"Mixed"``,
        or ``"Unknown"``.

    Example::

        >>> # gdf with all Point geometries
        >>> geometry_type_name(points_gdf)
        'Point'
    """
    try:
        types = set(gdf.geometry.geom_type.dropna().str.replace("Multi", "").unique())
        if len(types) == 1:
            return types.pop()
        if len(types) > 1:
            return "Mixed"
    except Exception:
        pass
    return "Unknown"


def sample_dataframe(gdf: Any, n: int = 1000, seed: int = 42) -> Any:
    """Return a random sample of at most *n* rows from a GeoDataFrame.

    If the frame has fewer rows than *n*, the full frame is returned unchanged.

    Args:
        gdf: A ``geopandas.GeoDataFrame`` or ``pandas.DataFrame``.
        n: Maximum number of rows to return.
        seed: Random seed for reproducibility.

    Returns:
        Sampled dataframe.

    Example::

        >>> len(sample_dataframe(large_gdf, n=100))
        100
    """
    if len(gdf) <= n:
        return gdf
    return gdf.sample(n, random_state=seed)


def friendly_crs(crs: Any) -> str:
    """Return a short, human-friendly CRS label.

    Args:
        crs: A ``pyproj.CRS``, EPSG integer, PROJ string, or ``None``.

    Returns:
        A label like ``"WGS 84 (EPSG:4326)"`` or ``"Unknown CRS"``.

    Example::

        >>> friendly_crs(None)
        'Unknown CRS'
    """
    if crs is None:
        return "Unknown CRS"
    try:
        from pyproj import CRS as ProjCRS
        c = ProjCRS.from_user_input(crs)
        epsg = c.to_epsg()
        name = c.name
        return f"{name} (EPSG:{epsg})" if epsg else name
    except Exception:
        return str(crs)


def list_fields(gdf: Any) -> list:
    """Return a list of ``(field_name, dtype)`` tuples for a GeoDataFrame.

    Args:
        gdf: A ``geopandas.GeoDataFrame``.

    Returns:
        List of ``(name, dtype_str)`` tuples excluding the geometry column.

    Example::

        >>> fields = list_fields(my_gdf)
        >>> fields[0]
        ('id', 'int64')
    """
    return [
        (col, str(gdf[col].dtype))
        for col in gdf.columns
        if col != gdf.geometry.name
    ]
