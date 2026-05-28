"""Tests for geoviz.version module."""

from __future__ import annotations


def test_version_is_string():
    from geoviz.version import __version__
    assert isinstance(__version__, str)


def test_version_format():
    from geoviz.version import __version__
    parts = __version__.split(".")
    assert len(parts) == 3
    assert all(p.isdigit() for p in parts)


def test_version_tuple():
    from geoviz.version import __version__, __version_tuple__
    expected = tuple(int(x) for x in __version__.split("."))
    assert __version_tuple__ == expected


def test_version_info_keys():
    from geoviz.version import version_info
    info = version_info()
    assert "version" in info
    assert "python" in info
    assert "python_requires" in info
    assert "git_hash" in info


def test_parse_version_ordering():
    from geoviz.version import parse_version
    assert parse_version("2.0.0") > parse_version("1.9.9")
    assert parse_version("1.0.0") == parse_version("1.0.0")
    assert parse_version("0.1.0") < parse_version("1.0.0")


def test_get_git_hash_returns_string():
    from geoviz.version import _get_git_hash
    result = _get_git_hash()
    assert isinstance(result, str)


def test_package_version_matches():
    import geoviz
    from geoviz.version import __version__
    assert geoviz.__version__ == __version__
