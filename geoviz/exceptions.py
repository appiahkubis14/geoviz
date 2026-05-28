"""Custom exception hierarchy for geoviz."""

from __future__ import annotations

from typing import Optional, Sequence


# ---------------------------------------------------------------------------
# Base exception
# ---------------------------------------------------------------------------

class GeoVizError(Exception):
    """Base class for all geoviz exceptions.

    All geoviz exceptions inherit from this class so callers can catch
    everything with a single ``except GeoVizError`` clause.

    Args:
        message: Human-readable description of what went wrong.
        context: Optional extra detail (e.g. file path, parameter value).
    """

    def __init__(self, message: str, context: Optional[str] = None) -> None:
        self.context = context
        detail = f" ({context})" if context else ""
        super().__init__(f"{message}{detail}")


# ---------------------------------------------------------------------------
# Format / input errors
# ---------------------------------------------------------------------------

class UnsupportedFormatError(GeoVizError):
    """Raised when the input file format is not supported.

    Args:
        ext_or_format: The file extension or format name that was rejected.
        supported: Sequence of supported formats for the help text.
    """

    def __init__(
        self,
        ext_or_format: str,
        supported: Optional[Sequence[str]] = None,
    ) -> None:
        self.ext_or_format = ext_or_format
        hint = (
            f"  Supported: {', '.join(supported)}"
            if supported
            else "  Run `geoviz formats` to list supported formats."
        )
        super().__init__(
            f"Unsupported format: {ext_or_format!r}.\n{hint}",
            context=ext_or_format,
        )


class InvalidGeometryError(GeoVizError):
    """Raised when geometry is invalid and cannot be repaired automatically.

    Args:
        reason: Short description of the geometry problem.
        source: Optional source file or layer name.
    """

    def __init__(self, reason: str, source: Optional[str] = None) -> None:
        super().__init__(f"Invalid geometry: {reason}", context=source)


class CRSError(GeoVizError):
    """Raised when a Coordinate Reference System cannot be determined or is invalid.

    Args:
        message: Description of the CRS problem.
        source: Optional source file or layer name.
    """

    def __init__(self, message: str, source: Optional[str] = None) -> None:
        super().__init__(f"CRS error: {message}", context=source)


class NoDataError(GeoVizError):
    """Raised when a file or layer contains no usable data.

    Args:
        source: Path or name of the empty data source.
    """

    def __init__(self, source: str) -> None:
        super().__init__(f"No data found in {source!r}", context=source)


# ---------------------------------------------------------------------------
# Dependency errors
# ---------------------------------------------------------------------------

class MissingDependencyError(GeoVizError):
    """Raised when an optional dependency is required but not installed.

    Args:
        package: The missing package name.
        feature: The geoviz feature that requires it.
        install_cmd: Suggested pip install command.
    """

    def __init__(
        self,
        package: str,
        feature: Optional[str] = None,
        install_cmd: Optional[str] = None,
    ) -> None:
        self.package = package
        cmd = install_cmd or f"pip install geoviz[full]"
        feat_text = f" (required for {feature})" if feature else ""
        super().__init__(
            f"Optional dependency {package!r}{feat_text} is not installed.\n"
            f"  Install it with: {cmd}",
            context=package,
        )


# ---------------------------------------------------------------------------
# Rendering errors
# ---------------------------------------------------------------------------

class RenderError(GeoVizError):
    """Raised when the rendering pipeline fails.

    Args:
        message: What went wrong during rendering.
        stage: Optional rendering stage name (e.g. ``"colormap_apply"``).
    """

    def __init__(self, message: str, stage: Optional[str] = None) -> None:
        super().__init__(f"Render failed: {message}", context=stage)


class PreviewError(GeoVizError):
    """Raised when a thumbnail or preview cannot be generated.

    Args:
        source: Path to the source file.
        reason: Why preview failed.
    """

    def __init__(self, source: str, reason: str) -> None:
        super().__init__(
            f"Cannot generate preview for {source!r}: {reason}",
            context=source,
        )


# ---------------------------------------------------------------------------
# Size / memory errors
# ---------------------------------------------------------------------------

class FileTooLargeError(GeoVizError):
    """Raised when a file exceeds the configured size limit.

    Args:
        path: Path to the file.
        size_bytes: Actual file size.
        limit_bytes: Configured maximum size.
    """

    def __init__(self, path: str, size_bytes: int, limit_bytes: int) -> None:
        size_mb = size_bytes / 1_048_576
        limit_mb = limit_bytes / 1_048_576
        super().__init__(
            f"File {path!r} is {size_mb:.1f} MB, exceeding the {limit_mb:.1f} MB limit.\n"
            "  Increase the limit in GeoVizConfig or use --no-size-check.",
            context=path,
        )


class MemoryError(GeoVizError):  # noqa: A001  (shadows builtin intentionally)
    """Raised when an operation would exceed the available memory budget.

    Args:
        operation: Name of the operation that failed.
        needed_mb: Estimated memory requirement in MB.
        available_mb: Available memory in MB.
    """

    def __init__(
        self,
        operation: str,
        needed_mb: float,
        available_mb: float,
    ) -> None:
        super().__init__(
            f"Operation {operation!r} needs ~{needed_mb:.0f} MB but only "
            f"{available_mb:.0f} MB is available.",
            context=operation,
        )


# ---------------------------------------------------------------------------
# Network / timeout errors
# ---------------------------------------------------------------------------

class NetworkError(GeoVizError):
    """Raised when a remote resource (STAC API, tile server) is unreachable.

    Args:
        url: The URL that could not be reached.
        status_code: HTTP status code if available.
    """

    def __init__(self, url: str, status_code: Optional[int] = None) -> None:
        code_text = f" (HTTP {status_code})" if status_code else ""
        super().__init__(
            f"Cannot reach remote resource{code_text}: {url}",
            context=url,
        )


class TimeoutError(GeoVizError):  # noqa: A001
    """Raised when an operation exceeds its time budget.

    Args:
        operation: Name of the operation that timed out.
        timeout_sec: The timeout that was exceeded (seconds).
    """

    def __init__(self, operation: str, timeout_sec: float) -> None:
        super().__init__(
            f"Operation {operation!r} exceeded {timeout_sec:.1f}s timeout.",
            context=operation,
        )


# ---------------------------------------------------------------------------
# Validation / config errors
# ---------------------------------------------------------------------------

class ValidationError(GeoVizError):
    """Raised when input parameters fail validation.

    Args:
        field: Name of the invalid field or parameter.
        message: What the validation constraint is.
        value: The value that was rejected.
    """

    def __init__(
        self,
        field: str,
        message: str,
        value: object = None,
    ) -> None:
        value_text = f" (got {value!r})" if value is not None else ""
        super().__init__(
            f"Validation failed for {field!r}: {message}{value_text}",
            context=field,
        )


class ConfigError(GeoVizError):
    """Raised when the configuration is invalid or self-contradictory.

    Args:
        message: Description of the configuration problem.
        config_key: Optional config key that is invalid.
    """

    def __init__(self, message: str, config_key: Optional[str] = None) -> None:
        super().__init__(f"Configuration error: {message}", context=config_key)
