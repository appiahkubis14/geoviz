"""geoviz – Zero-config instant visualization for any geospatial data.

Usage::

    import geoviz

    # Shortest possible workflow: auto-detect and visualize
    m = geoviz.view("my_data.geojson")   # returns a folium.Map
    m                                     # renders in Jupyter

    # Or use the full class API for more control
    viz = geoviz.GeoViz(output_dir="maps/", theme="dark")
    viz.view("roads.gpkg", style={"color": "#ff4444", "weight": 2})
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from geoviz.version import __version__, __version_tuple__

__author__ = "Your Name"
__email__ = "your@email.com"
__license__ = "MIT"
__copyright__ = "Copyright 2024 Your Name"

if TYPE_CHECKING:
    from pathlib import Path
    from typing import Any, Optional, Union

__all__ = [
    # Version
    "__version__",
    "__version_tuple__",
    # Top-level convenience API
    "view",
    "quick_map",
    # Main classes
    "GeoViz",
    # Sub-modules (imported lazily)
    "vector",
    "raster",
    "pmtiles",
    "stac",
    "comparison",
    "themes",
    # Exceptions
    "GeoVizError",
    "UnsupportedFormatError",
    "MissingDependencyError",
]


# ---------------------------------------------------------------------------
# Lazy top-level convenience functions
# ---------------------------------------------------------------------------

def view(
    source: "Union[str, Path]",
    *,
    style: "Optional[dict[str, Any]]" = None,
    theme: str = "light",
    zoom: "Optional[int]" = None,
    output: "Optional[Union[str, Path]]" = None,
    **kwargs: "Any",
) -> "Any":
    """Visualize any geospatial file in one line.

    This is the primary entry point for geoviz. It automatically detects
    the file format and dispatches to the correct handler.

    Args:
        source: Path to a geospatial file. Supported formats include
            GeoJSON, Shapefile, GeoPackage, GeoTIFF, PMTiles, and more.
        style: Optional style overrides as a dict. Keys depend on geometry
            type (e.g. ``{"color": "#ff0000", "weight": 2}`` for vectors).
        theme: Map theme name. One of ``"light"``, ``"dark"``,
            ``"satellite"``, ``"terrain"``, ``"streets"``.
        zoom: Override the auto-computed zoom level (1–20).
        output: If provided, save the map to this path (HTML or PNG).
        **kwargs: Additional keyword arguments forwarded to the format-
            specific visualizer.

    Returns:
        A :class:`folium.Map` instance. In Jupyter notebooks this renders
        inline; in scripts call ``.save(path)`` or let *output* handle it.

    Raises:
        UnsupportedFormatError: The file extension is not recognised.
        GeoVizError: Any other visualization failure.

    Example::

        >>> import geoviz
        >>> m = geoviz.view("cities.geojson")
        >>> m.save("cities.html")
    """
    from geoviz.core import GeoViz  # lazy import keeps CLI fast

    gv = GeoViz(theme=theme)
    return gv.view(source, style=style, zoom=zoom, output=output, **kwargs)


def quick_map(
    source: "Union[str, Path]",
    output: "Union[str, Path]" = "quick_map.html",
    **kwargs: "Any",
) -> "Path":
    """Generate a standalone HTML map and return its path.

    Convenience wrapper around :func:`view` that always writes an HTML file.

    Args:
        source: Path to a geospatial file.
        output: Destination HTML path. Defaults to ``"quick_map.html"``.
        **kwargs: Forwarded to :func:`view`.

    Returns:
        :class:`pathlib.Path` pointing to the generated HTML file.

    Example::

        >>> import geoviz
        >>> path = geoviz.quick_map("regions.gpkg", output="regions.html")
        >>> print(f"Map saved to {path}")
    """
    from pathlib import Path

    out_path = Path(output)
    m = view(source, output=out_path, **kwargs)
    if hasattr(m, "save"):
        m.save(str(out_path))
    return out_path


# ---------------------------------------------------------------------------
# Lazy class / module exports
# ---------------------------------------------------------------------------

def __getattr__(name: str) -> "Any":
    """Lazily import heavy modules on attribute access."""
    if name == "GeoViz":
        from geoviz.core import GeoViz

        return GeoViz
    if name == "vector":
        from geoviz import vector

        return vector
    if name == "raster":
        from geoviz import raster

        return raster
    if name == "pmtiles":
        from geoviz import pmtiles

        return pmtiles
    if name == "stac":
        from geoviz import stac

        return stac
    if name == "comparison":
        from geoviz import comparison

        return comparison
    if name == "themes":
        from geoviz import themes

        return themes
    if name == "GeoVizError":
        from geoviz.exceptions import GeoVizError

        return GeoVizError
    if name == "UnsupportedFormatError":
        from geoviz.exceptions import UnsupportedFormatError

        return UnsupportedFormatError
    if name == "MissingDependencyError":
        from geoviz.exceptions import MissingDependencyError

        return MissingDependencyError
    raise AttributeError(f"module 'geoviz' has no attribute {name!r}")
