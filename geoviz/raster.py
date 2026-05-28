"""Raster data visualization for geoviz."""

from __future__ import annotations

import base64
import io
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from geoviz.exceptions import GeoVizError, MissingDependencyError, NoDataError
from geoviz.models import GeoVizConfig, MapOptions, PerformanceProfile, RasterStyle
from geoviz.utils import get_optimal_zoom, guess_colormap, safe_import

logger = logging.getLogger(__name__)


class RasterVisualizer:
    """Handles raster (GeoTIFF, NetCDF, HDF, etc.) visualizations.

    Args:
        config: The master :class:`~geoviz.models.GeoVizConfig` instance.

    Example::

        >>> vis = RasterVisualizer(config)
        >>> m = vis.create_interactive_overlay(Path("elevation.tif"))
    """

    def __init__(self, config: GeoVizConfig) -> None:
        self.config = config

    # ------------------------------------------------------------------ #
    # Public methods                                                        #
    # ------------------------------------------------------------------ #

    def load_raster(self, path: Path) -> Tuple[Any, Any]:
        """Open a raster file with rasterio.

        Args:
            path: Path to the raster file.

        Returns:
            Tuple ``(dataset, profile)`` where *dataset* is an open
            :class:`rasterio.DatasetReader` and *profile* is its metadata
            dict.

        Raises:
            MissingDependencyError: rasterio not installed.
            GeoVizError: File cannot be opened.

        Example::

            >>> ds, profile = vis.load_raster(Path("dem.tif"))
            >>> print(profile["crs"])
        """
        rasterio = safe_import("rasterio", feature="raster visualization",
                               install_cmd="pip install geoviz[raster]")
        try:
            ds = rasterio.open(str(path))
            return ds, dict(ds.profile)
        except Exception as exc:
            raise GeoVizError(f"Cannot open raster {path.name}: {exc}") from exc

    def auto_colormap(self, ds: Any, band: int = 1) -> str:
        """Select an appropriate colormap for a raster band.

        Args:
            ds: Open rasterio dataset.
            band: Band index (1-indexed).

        Returns:
            Matplotlib colormap name.

        Example::

            >>> cmap = vis.auto_colormap(ds, band=1)
        """
        # Try band description / name first
        desc = ds.descriptions[band - 1] if ds.descriptions else None
        if desc:
            return guess_colormap(desc)
        # Guess from file stem
        return guess_colormap(Path(ds.name).stem)

    def read_band(
        self,
        ds: Any,
        band: int = 1,
        overview_level: Optional[int] = None,
    ) -> Tuple[Any, Dict[str, Any]]:
        """Read a single raster band as a numpy array.

        Args:
            ds: Open rasterio dataset.
            band: Band index (1-indexed).
            overview_level: Read from this overview level for fast display.

        Returns:
            Tuple ``(array, transform_info)`` where *array* is a 2-D numpy
            array and *transform_info* contains ``bounds`` and ``transform``.

        Example::

            >>> data, info = vis.read_band(ds, band=1)
        """
        import numpy as np  # type: ignore[import]

        kw: Dict[str, Any] = {}
        if overview_level is not None and ds.overviews(band):
            ovrs = ds.overviews(band)
            if overview_level < len(ovrs):
                factor = ovrs[overview_level]
                kw["out_shape"] = (
                    1,
                    max(1, ds.height // factor),
                    max(1, ds.width // factor),
                )
                kw["resampling"] = safe_import("rasterio.enums").Resampling.bilinear

        data = ds.read(band, **kw).astype(float)
        nodata = ds.nodata
        if nodata is not None:
            data[data == nodata] = np.nan
        return data, {"bounds": ds.bounds, "transform": ds.transform}

    def create_rgb_composite(
        self,
        path: Path,
        bands: Tuple[int, int, int] = (1, 2, 3),
        percentile_stretch: bool = True,
    ) -> Any:
        """Create an RGB composite numpy array from three bands.

        Args:
            path: Raster file path.
            bands: Triple of band indices (R, G, B), 1-indexed.
            percentile_stretch: Apply 2–98th percentile contrast stretch.

        Returns:
            Uint8 numpy array of shape ``(H, W, 3)``.

        Example::

            >>> rgb = vis.create_rgb_composite(Path("sentinel.tif"), bands=(4,3,2))
        """
        import numpy as np  # type: ignore[import]

        rasterio = safe_import("rasterio", feature="raster visualization",
                               install_cmd="pip install geoviz[raster]")

        with rasterio.open(str(path)) as ds:
            arrays = []
            for b in bands:
                data = ds.read(b).astype(float)
                nodata = ds.nodata
                if nodata is not None:
                    data[data == nodata] = np.nan
                if percentile_stretch:
                    p2, p98 = np.nanpercentile(data, [2, 98])
                    data = np.clip((data - p2) / max(p98 - p2, 1e-6), 0, 1)
                else:
                    vmin, vmax = np.nanmin(data), np.nanmax(data)
                    data = (data - vmin) / max(vmax - vmin, 1e-6)
                arrays.append((data * 255).astype(np.uint8))
        return np.stack(arrays, axis=-1)

    def create_interactive_overlay(
        self,
        path: Path,
        style: Optional[Dict[str, Any]] = None,
        zoom: Optional[int] = None,
        perf: Optional[PerformanceProfile] = None,
        map_options: Optional[MapOptions] = None,
    ) -> Any:
        """Create an interactive folium map with a raster overlay.

        For single-band rasters a colormap is applied; for multi-band files
        an RGB composite is generated.

        Args:
            path: Raster file path.
            style: Dict with keys like ``colormap``, ``vmin``, ``vmax``,
                ``alpha``, ``bands``.
            zoom: Override auto-zoom.
            perf: Performance profile.
            map_options: Map display options.

        Returns:
            :class:`folium.Map`

        Example::

            >>> m = vis.create_interactive_overlay(Path("dem.tif"))
            >>> m.save("dem.html")
        """
        import folium  # type: ignore[import]
        import matplotlib.cm as cm  # type: ignore[import]
        import matplotlib.colors as mc  # type: ignore[import]
        import numpy as np  # type: ignore[import]
        from PIL import Image  # type: ignore[import]

        from geoviz.themes import ThemeManager

        rasterio = safe_import("rasterio", feature="raster visualization",
                               install_cmd="pip install geoviz[raster]")
        mopts = map_options or self.config.map_options

        style = style or {}
        alpha = float(style.get("alpha", 0.8))
        bands_override = style.get("bands", None)

        with rasterio.open(str(path)) as ds:
            bounds = ds.bounds
            b_left, b_bottom, b_right, b_top = bounds.left, bounds.bottom, bounds.right, bounds.top

            # Reproject bounds to WGS84 if needed
            if ds.crs and ds.crs.to_epsg() != 4326:
                from pyproj import Transformer  # type: ignore[import]

                transformer = Transformer.from_crs(ds.crs, "EPSG:4326", always_xy=True)
                b_left, b_bottom = transformer.transform(bounds.left, bounds.bottom)
                b_right, b_top = transformer.transform(bounds.right, bounds.top)

            wgs_bounds = (b_left, b_bottom, b_right, b_top)
            center_lat = (b_bottom + b_top) / 2
            center_lon = (b_left + b_right) / 2
            auto_zoom = zoom or mopts.zoom or get_optimal_zoom(wgs_bounds)

            # Determine if RGB or single-band
            n_bands = ds.count
            if n_bands >= 3 and bands_override is None:
                use_bands = (1, 2, 3)
                rgb_array = self.create_rgb_composite(path, bands=use_bands)
                # Add alpha channel
                alpha_channel = np.full((*rgb_array.shape[:2], 1), int(alpha * 255), dtype=np.uint8)
                rgba = np.concatenate([rgb_array, alpha_channel], axis=-1)
            else:
                band_idx = (bands_override[0] if isinstance(bands_override, (list, tuple)) else 1)
                data = ds.read(band_idx).astype(float)
                nodata = ds.nodata
                if nodata is not None:
                    data[data == nodata] = np.nan

                cmap_name = style.get("colormap") or self.auto_colormap(ds, band=band_idx)
                vmin = style.get("vmin") or float(np.nanpercentile(data, 2))
                vmax = style.get("vmax") or float(np.nanpercentile(data, 98))

                normed = np.clip((data - vmin) / max(vmax - vmin, 1e-6), 0, 1)
                colormap = cm.get_cmap(cmap_name)
                rgba_float = colormap(normed)  # (H, W, 4)
                rgba_float[..., 3] = np.where(np.isnan(data), 0, alpha)
                rgba = (rgba_float * 255).astype(np.uint8)

        # Encode to PNG in memory
        img = Image.fromarray(rgba, mode="RGBA")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        buf.seek(0)
        img_b64 = base64.b64encode(buf.getvalue()).decode()

        theme_mgr = ThemeManager()
        tiles, attr = theme_mgr.get_tiles(mopts.theme.value)

        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=auto_zoom,
            tiles=tiles,
            attr=attr,
        )

        folium.raster_layers.ImageOverlay(
            image=f"data:image/png;base64,{img_b64}",
            bounds=[[b_bottom, b_left], [b_top, b_right]],
            opacity=alpha,
            name=path.stem,
        ).add_to(m)

        if mopts.layer_control:
            folium.LayerControl().add_to(m)

        return m

    def create_matplotlib_plot(
        self,
        path: Path,
        band: int = 1,
        style: Optional[Dict[str, Any]] = None,
        figsize: Tuple[int, int] = (10, 8),
        dpi: int = 150,
        output: Optional[Path] = None,
    ) -> Any:
        """Render a static matplotlib figure with colorbar.

        Args:
            path: Raster file path.
            band: Band index (1-indexed).
            style: Dict with ``colormap``, ``vmin``, ``vmax``.
            figsize: Figure size in inches.
            dpi: Image DPI.
            output: Save to this path if provided.

        Returns:
            :class:`matplotlib.figure.Figure`

        Example::

            >>> fig = vis.create_matplotlib_plot(Path("elevation.tif"))
            >>> fig.savefig("elevation.png")
        """
        import matplotlib.pyplot as plt  # type: ignore[import]
        import numpy as np  # type: ignore[import]

        rasterio = safe_import("rasterio", feature="static raster plot",
                               install_cmd="pip install geoviz[raster]")

        style = style or {}
        with rasterio.open(str(path)) as ds:
            data = ds.read(band).astype(float)
            nodata = ds.nodata
            if nodata is not None:
                data[data == nodata] = np.nan
            cmap_name = style.get("colormap") or self.auto_colormap(ds, band=band)
            vmin = style.get("vmin") or float(np.nanpercentile(data, 2))
            vmax = style.get("vmax") or float(np.nanpercentile(data, 98))
            extent = [ds.bounds.left, ds.bounds.right, ds.bounds.bottom, ds.bounds.top]

        fig, ax = plt.subplots(figsize=figsize, dpi=dpi)
        im = ax.imshow(
            data, cmap=cmap_name, vmin=vmin, vmax=vmax,
            extent=extent, origin="upper", interpolation="bilinear",
        )
        plt.colorbar(im, ax=ax, fraction=0.03, pad=0.04, label=f"Band {band}")
        ax.set_title(path.stem.replace("_", " ").title())
        ax.set_xlabel("X")
        ax.set_ylabel("Y")
        fig.tight_layout()

        if output:
            fig.savefig(str(output), dpi=dpi, bbox_inches="tight")
        return fig

    def compare_rasters(
        self,
        path_a: Path,
        path_b: Path,
        output: Optional[Path] = None,
        figsize: Tuple[int, int] = (18, 6),
    ) -> Any:
        """Create a three-panel matplotlib figure: A | B | Difference.

        Args:
            path_a: First raster.
            path_b: Second raster.
            output: Save path.
            figsize: Figure dimensions.

        Returns:
            :class:`matplotlib.figure.Figure`

        Example::

            >>> fig = vis.compare_rasters(Path("before.tif"), Path("after.tif"))
        """
        import matplotlib.pyplot as plt  # type: ignore[import]
        import numpy as np  # type: ignore[import]

        rasterio = safe_import("rasterio", "compare_rasters",
                               "pip install geoviz[raster]")

        def _read(p: Path) -> Tuple[Any, Any]:
            with rasterio.open(str(p)) as ds:
                d = ds.read(1).astype(float)
                nd = ds.nodata
                if nd is not None:
                    d[d == nd] = np.nan
                return d, ds.bounds

        data_a, bounds_a = _read(path_a)
        data_b, bounds_b = _read(path_b)

        fig, axes = plt.subplots(1, 3, figsize=figsize)
        for ax, data, title, cmap in [
            (axes[0], data_a, path_a.stem, "viridis"),
            (axes[1], data_b, path_b.stem, "viridis"),
            (axes[2], data_b - data_a, "Difference (B−A)", "RdBu_r"),
        ]:
            im = ax.imshow(data, cmap=cmap, interpolation="bilinear")
            ax.set_title(title)
            ax.axis("off")
            plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

        fig.tight_layout()
        if output:
            fig.savefig(str(output), dpi=150, bbox_inches="tight")
        return fig
