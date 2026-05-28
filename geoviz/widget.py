"""Jupyter widget integration for geoviz."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from geoviz.exceptions import MissingDependencyError
from geoviz.models import GeoVizConfig, MapTheme, VectorStyle
from geoviz.utils import safe_import

logger = logging.getLogger(__name__)


class GeoVizWidget:
    """Interactive ipywidgets-based map widget for Jupyter notebooks.

    Requires the ``notebook`` extra: ``pip install geoviz[notebook]``.

    Args:
        config: The master :class:`~geoviz.models.GeoVizConfig` instance.

    Example::

        >>> widget = GeoVizWidget(config)
        >>> widget.show("cities.geojson")
    """

    def __init__(self, config: GeoVizConfig) -> None:
        self.config = config
        self._map: Any = None
        self._source: Optional[Path] = None

    # ------------------------------------------------------------------ #
    # Public API                                                            #
    # ------------------------------------------------------------------ #

    def show(
        self,
        source: Union[str, Path],
        layer: Optional[str] = None,
        **kwargs: Any,
    ) -> Any:
        """Create and display an interactive map in a Jupyter cell.

        Builds a full :class:`ipywidgets.VBox` containing a map and
        interactive controls (theme selector, zoom, opacity slider).

        Args:
            source: Path to any geospatial file.
            layer: Layer name for multi-layer formats.
            **kwargs: Forwarded to the underlying :class:`~geoviz.core.GeoViz`.

        Returns:
            An :class:`ipywidgets.VBox` (rendered inline in Jupyter).

        Raises:
            MissingDependencyError: ``ipywidgets`` not installed.

        Example::

            >>> widget.show("world.gpkg", layer="countries")
        """
        widgets = safe_import(
            "ipywidgets", feature="Jupyter widgets",
            install_cmd="pip install geoviz[notebook]",
        )
        self._source = Path(source)
        self._layer = layer
        self._kwargs = kwargs

        m = self._render_map()

        # Controls
        theme_dd = widgets.Dropdown(
            options=[t.value for t in MapTheme],
            value=self.config.map_options.theme.value,
            description="Theme:",
            layout=widgets.Layout(width="220px"),
        )
        opacity_slider = widgets.FloatSlider(
            value=0.7, min=0.0, max=1.0, step=0.05,
            description="Opacity:", readout_format=".2f",
            layout=widgets.Layout(width="300px"),
        )
        export_btn = widgets.Button(
            description="Export HTML",
            button_style="info",
            icon="download",
        )
        status_label = widgets.Label(value="Ready")

        def on_theme_change(change: Any) -> None:
            self.config.map_options.theme = MapTheme(change["new"])
            _refresh()

        def on_opacity_change(change: Any) -> None:
            self._kwargs["opacity"] = change["new"]
            _refresh()

        def on_export(_: Any) -> None:
            out = self._source.with_suffix(".html") if self._source else Path("export.html")
            m_fresh = self._render_map()
            m_fresh.save(str(out))
            status_label.value = f"Saved → {out}"

        theme_dd.observe(on_theme_change, names="value")
        opacity_slider.observe(on_opacity_change, names="value")
        export_btn.on_click(on_export)

        out = widgets.Output()
        with out:
            try:
                from IPython.display import display  # type: ignore[import]
                display(m)
            except Exception:
                pass

        def _refresh() -> None:
            out.clear_output(wait=True)
            with out:
                try:
                    from IPython.display import display  # type: ignore[import]
                    display(self._render_map())
                except Exception:
                    pass

        controls = widgets.HBox([theme_dd, opacity_slider, export_btn, status_label])
        return widgets.VBox([controls, out])

    def layer_manager(self, sources: List[Union[str, Path]]) -> Any:
        """Build a multi-layer manager widget.

        Args:
            sources: List of file paths to load as toggleable layers.

        Returns:
            :class:`ipywidgets.VBox` with per-layer toggles.

        Raises:
            MissingDependencyError: ``ipywidgets`` not installed.

        Example::

            >>> widget.layer_manager(["roads.geojson", "buildings.gpkg"])
        """
        widgets = safe_import("ipywidgets", "layer_manager", "pip install geoviz[notebook]")

        toggles = [
            widgets.ToggleButton(
                value=True,
                description=Path(s).stem,
                layout=widgets.Layout(width="180px"),
            )
            for s in sources
        ]
        label = widgets.Label("Toggle layers on/off")
        out = widgets.Output()

        def _render_all(_: Any = None) -> None:
            import folium  # type: ignore[import]

            from geoviz.core import GeoViz

            gv = GeoViz(config=self.config)
            active = [s for s, t in zip(sources, toggles) if t.value]
            out.clear_output(wait=True)
            if not active:
                return
            m = gv.view(active[0])
            for s in active[1:]:
                try:
                    extra = gv.view(s)
                    for child in list(extra._children.values()):
                        child.add_to(m)
                except Exception:
                    pass
            with out:
                try:
                    from IPython.display import display  # type: ignore[import]
                    display(m)
                except Exception:
                    pass

        for toggle in toggles:
            toggle.observe(_render_all, names="value")

        _render_all()
        return widgets.VBox([label, widgets.HBox(toggles), out])

    # ------------------------------------------------------------------ #
    # Private helpers                                                       #
    # ------------------------------------------------------------------ #

    def _render_map(self) -> Any:
        from geoviz.core import GeoViz

        gv = GeoViz(config=self.config)
        return gv.view(
            self._source,
            layer=getattr(self, "_layer", None),
            **getattr(self, "_kwargs", {}),
        )
