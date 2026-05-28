"""Version information for geoviz."""

from __future__ import annotations

__version__ = "1.0.0"

#: Version as a tuple of ints for programmatic comparison
__version_tuple__: tuple[int, ...] = tuple(int(x) for x in __version__.split("."))


def version_info() -> dict[str, str]:
    """Return a dict with version metadata.

    Returns:
        Dict with keys ``version``, ``python_requires``, ``git_hash``
        (populated when installed from a git checkout).

    Example::

        >>> from geoviz.version import version_info
        >>> info = version_info()
        >>> info["version"]
        '1.0.0'
    """
    import sys

    info: dict[str, str] = {
        "version": __version__,
        "python": sys.version.split()[0],
        "python_requires": ">=3.9",
        "git_hash": _get_git_hash(),
    }
    return info


def _get_git_hash() -> str:
    """Return the abbreviated git commit hash, or 'unknown'."""
    try:
        import subprocess  # noqa: S404

        result = subprocess.run(  # noqa: S603,S607
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=2,
        )
        return result.stdout.strip() if result.returncode == 0 else "unknown"
    except Exception:
        return "unknown"


def parse_version(version_str: str) -> tuple[int, ...]:
    """Parse a PEP-440 version string into a comparable tuple.

    Args:
        version_str: A version string such as ``"1.0.0"`` or ``"2.3.1"``.

    Returns:
        Tuple of ints, e.g. ``(1, 0, 0)``.

    Example::

        >>> parse_version("2.1.0") > parse_version("1.9.9")
        True
    """
    parts = version_str.split(".")
    result: list[int] = []
    for part in parts:
        numeric = "".join(ch for ch in part if ch.isdigit())
        result.append(int(numeric) if numeric else 0)
    return tuple(result)
