"""Theme and basemap management for geoviz."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Tile provider registry
# ---------------------------------------------------------------------------

#: (tile_url_or_name, attribution)
_TILE_PROVIDERS: Dict[str, Tuple[str, str]] = {
    "light": (
        "CartoDB positron",
        "© OpenStreetMap contributors © CARTO",
    ),
    "dark": (
        "CartoDB dark_matter",
        "© OpenStreetMap contributors © CARTO",
    ),
    "satellite": (
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        "Tiles © Esri",
    ),
    "terrain": (
        "Stamen Terrain",
        "Map tiles by Stamen Design, under CC BY 3.0. Data by OpenStreetMap, under ODbL.",
    ),
    "streets": (
        "OpenStreetMap",
        "© OpenStreetMap contributors",
    ),
    # Extras (accessible via ThemeManager.get_tiles)
    "toner": (
        "Stamen Toner",
        "Map tiles by Stamen Design, under CC BY 3.0. Data by OpenStreetMap, under ODbL.",
    ),
    "watercolor": (
        "Stamen Watercolor",
        "Map tiles by Stamen Design, under CC BY 3.0. Data by OpenStreetMap, under ODbL.",
    ),
    "esri_topo": (
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
        "Tiles © Esri",
    ),
    "esri_streets": (
        "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
        "Tiles © Esri",
    ),
}


# ---------------------------------------------------------------------------
# Color palettes for data types
# ---------------------------------------------------------------------------

#: Curated color ramps for common data categories
COLOR_PALETTES: Dict[str, List[str]] = {
    "sequential_blue":   ["#f7fbff","#deebf7","#9ecae1","#3182bd","#08519c"],
    "sequential_green":  ["#f7fcf5","#c7e9c0","#74c476","#31a354","#006d2c"],
    "sequential_red":    ["#fff5f0","#fdbba2","#fc7050","#d73027","#a50026"],
    "diverging_rdylgn":  ["#d73027","#f46d43","#fdae61","#ffffbf","#a6d96a","#1a9850"],
    "diverging_rdbu":    ["#d73027","#f4a582","#f7f7f7","#92c5de","#2166ac"],
    "categorical":       ["#e41a1c","#377eb8","#4daf4a","#984ea3","#ff7f00","#a65628","#f781bf"],
    "accessibility":     ["#1f78b4","#ff7f00","#33a02c","#e31a1c","#6a3d9a","#a6cee3"],
    "high_contrast":     ["#000000","#ffffff","#ff0000","#00ff00","#0000ff","#ffff00"],
}


class ThemeManager:
    """Manages map themes, basemaps, and color palettes.

    Example::

        >>> tm = ThemeManager()
        >>> tiles, attr = tm.get_tiles("dark")
        >>> palette = tm.get_palette("diverging_rdbu")
    """

    def get_tiles(self, theme: str) -> Tuple[str, str]:
        """Return ``(tile_url_or_name, attribution)`` for a theme.

        Args:
            theme: One of the registered theme names. Unrecognised names
                fall back to ``"light"``.

        Returns:
            Tuple of tile provider string and attribution.

        Example::

            >>> tiles, attr = ThemeManager().get_tiles("satellite")
        """
        return _TILE_PROVIDERS.get(theme, _TILE_PROVIDERS["light"])

    def list_themes(self) -> List[str]:
        """Return all registered theme names.

        Returns:
            Sorted list of theme name strings.

        Example::

            >>> ThemeManager().list_themes()
            ['dark', 'esri_streets', 'esri_topo', 'light', 'satellite', ...]
        """
        return sorted(_TILE_PROVIDERS.keys())

    def get_palette(self, name: str) -> List[str]:
        """Return a list of hex color strings for a named palette.

        Args:
            name: Palette name from :data:`COLOR_PALETTES`.

        Returns:
            List of hex color strings.

        Raises:
            KeyError: Unknown palette name.

        Example::

            >>> colors = ThemeManager().get_palette("categorical")
        """
        if name not in COLOR_PALETTES:
            available = list(COLOR_PALETTES.keys())
            raise KeyError(
                f"Unknown palette {name!r}. Available: {available}"
            )
        return list(COLOR_PALETTES[name])

    def list_palettes(self) -> List[str]:
        """Return all registered palette names.

        Returns:
            Sorted list of palette name strings.

        Example::

            >>> ThemeManager().list_palettes()
            ['accessibility', 'categorical', 'diverging_rdbu', ...]
        """
        return sorted(COLOR_PALETTES.keys())

    def register_theme(self, name: str, tile_url: str, attribution: str) -> None:
        """Register a custom basemap theme.

        Args:
            name: Theme identifier.
            tile_url: Tile URL template or folium tile name.
            attribution: Attribution string.

        Example::

            >>> tm.register_theme(
            ...     "custom",
            ...     "https://my-tiles.example.com/{z}/{x}/{y}.png",
            ...     "© My Tile Provider",
            ... )
        """
        _TILE_PROVIDERS[name] = (tile_url, attribution)

    def register_palette(self, name: str, colors: List[str]) -> None:
        """Register a custom color palette.

        Args:
            name: Palette identifier.
            colors: List of hex color strings.

        Raises:
            ValueError: If *colors* is empty.

        Example::

            >>> tm.register_palette("brand", ["#0033a0", "#e31837", "#ffffff"])
        """
        if not colors:
            raise ValueError("Palette must contain at least one color.")
        COLOR_PALETTES[name] = list(colors)

    def get_colorblind_palette(self) -> List[str]:
        """Return the built-in accessibility / colorblind-safe palette.

        Returns:
            List of hex color strings safe for common color vision deficiencies.

        Example::

            >>> colors = ThemeManager().get_colorblind_palette()
        """
        return list(COLOR_PALETTES["accessibility"])
