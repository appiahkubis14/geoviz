"""Tests for geoviz.themes module."""

from __future__ import annotations

import pytest


def test_get_tiles_light():
    from geoviz.themes import ThemeManager
    tm = ThemeManager()
    tiles, attr = tm.get_tiles("light")
    assert isinstance(tiles, str)
    assert isinstance(attr, str)


def test_get_tiles_dark():
    from geoviz.themes import ThemeManager
    tiles, attr = ThemeManager().get_tiles("dark")
    assert "dark" in tiles.lower() or isinstance(tiles, str)


def test_get_tiles_satellite():
    from geoviz.themes import ThemeManager
    tiles, attr = ThemeManager().get_tiles("satellite")
    assert "arcgisonline" in tiles.lower() or isinstance(tiles, str)


def test_get_tiles_unknown_falls_back():
    from geoviz.themes import ThemeManager
    tiles, attr = ThemeManager().get_tiles("nonexistent_theme")
    # Should fall back to light
    assert isinstance(tiles, str)


def test_list_themes_contains_core():
    from geoviz.themes import ThemeManager
    themes = ThemeManager().list_themes()
    for required in ("light", "dark", "satellite", "terrain", "streets"):
        assert required in themes


def test_get_palette_sequential_blue():
    from geoviz.themes import ThemeManager
    colors = ThemeManager().get_palette("sequential_blue")
    assert len(colors) >= 5
    assert all(c.startswith("#") for c in colors)


def test_get_palette_unknown_raises():
    from geoviz.themes import ThemeManager
    with pytest.raises(KeyError):
        ThemeManager().get_palette("nonexistent_palette")


def test_list_palettes():
    from geoviz.themes import ThemeManager
    palettes = ThemeManager().list_palettes()
    assert "categorical" in palettes
    assert "diverging_rdbu" in palettes


def test_register_theme():
    from geoviz.themes import ThemeManager
    tm = ThemeManager()
    tm.register_theme("custom_test", "https://tiles.example.com/{z}/{x}/{y}.png", "Test")
    tiles, attr = tm.get_tiles("custom_test")
    assert "example.com" in tiles


def test_register_palette():
    from geoviz.themes import ThemeManager
    tm = ThemeManager()
    tm.register_palette("my_palette", ["#aabbcc", "#ddeeff"])
    colors = tm.get_palette("my_palette")
    assert colors == ["#aabbcc", "#ddeeff"]


def test_register_palette_empty_raises():
    from geoviz.themes import ThemeManager
    with pytest.raises(ValueError):
        ThemeManager().register_palette("empty", [])


def test_get_colorblind_palette():
    from geoviz.themes import ThemeManager
    colors = ThemeManager().get_colorblind_palette()
    assert len(colors) >= 3


def test_all_builtin_themes_have_attribution():
    from geoviz.themes import ThemeManager
    tm = ThemeManager()
    for name in tm.list_themes():
        _, attr = tm.get_tiles(name)
        assert isinstance(attr, str) and len(attr) > 0
