"""geoviz command-line interface."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from geoviz.version import __version__

console = Console()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_gv(theme: str, verbose: bool, output_dir: str) -> "GeoViz":
    from geoviz.core import GeoViz  # lazy import keeps startup < 0.5 s

    return GeoViz(theme=theme, output_dir=output_dir, verbose=verbose)


def _print_metadata(meta: dict) -> None:
    t = Table(show_header=True, header_style="bold cyan")
    t.add_column("Key", style="dim")
    t.add_column("Value")
    for k, v in meta.items():
        t.add_row(str(k), str(v) if v is not None else "[italic]None[/italic]")
    console.print(t)


# ---------------------------------------------------------------------------
# Main group
# ---------------------------------------------------------------------------

@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, "-V", "--version", prog_name="geoviz")
@click.option("--theme", default="light",
              type=click.Choice(["light","dark","satellite","terrain","streets"]),
              help="Map base theme.", show_default=True)
@click.option("--output-dir", default=".", metavar="DIR",
              help="Directory where output files are written.", show_default=True)
@click.option("--verbose/--quiet", default=False, help="Enable debug logging.")
@click.pass_context
def main(ctx: click.Context, theme: str, output_dir: str, verbose: bool) -> None:
    """geoviz – Zero-config instant visualization for any geospatial data.

    \b
    Quick start:
      geoviz view data.geojson
      geoviz view elevation.tif --output map.html
      geoviz compare before.tif after.tif
      geoviz serve raster.tif
    """
    ctx.ensure_object(dict)
    ctx.obj["theme"] = theme
    ctx.obj["output_dir"] = output_dir
    ctx.obj["verbose"] = verbose


# ---------------------------------------------------------------------------
# view
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("-l", "--layer", default=None, help="Layer name for multi-layer files.")
@click.option("-o", "--output", default=None, metavar="FILE",
              help="Save output to FILE (.html or .png).")
@click.option("--zoom", type=int, default=None, help="Override zoom level.")
@click.option("--color", default=None, help="Fill/stroke color for vectors (CSS or hex).")
@click.option("--opacity", type=float, default=None, help="Layer opacity [0–1].")
@click.option("--cluster/--no-cluster", default=False,
              help="Enable point clustering.")
@click.option("--open/--no-open", "open_browser", default=False,
              help="Open map in browser after rendering.")
@click.pass_context
def view(
    ctx: click.Context,
    source: str,
    layer: Optional[str],
    output: Optional[str],
    zoom: Optional[int],
    color: Optional[str],
    opacity: Optional[float],
    cluster: bool,
    open_browser: bool,
) -> None:
    """Visualize any geospatial file.

    \b
    Examples:
      geoviz view cities.geojson
      geoviz view elevation.tif --output map.html
      geoviz view roads.gpkg --layer primary_roads --color '#cc0000'
      geoviz view points.geojson --cluster --open
    """
    gv = _make_gv(ctx.obj["theme"], ctx.obj["verbose"], ctx.obj["output_dir"])
    style: dict = {}
    if color:
        style["color"] = color
        style["fillColor"] = color
    if opacity is not None:
        style["fillOpacity"] = opacity
    if cluster:
        style["clustering"] = True

    out_path = Path(output) if output else None
    with console.status(f"[cyan]Visualizing {Path(source).name}…"):
        try:
            m = gv.view(
                source, layer=layer, style=style or None,
                zoom=zoom, output=out_path, open_browser=open_browser,
            )
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            sys.exit(1)

    saved_to = output or "memory"
    console.print(f"[green]✓[/green] Map ready → [bold]{saved_to}[/bold]")
    if output is None and not open_browser:
        console.print("[dim]Tip: add -o map.html to save, or --open to view in browser.[/dim]")


# ---------------------------------------------------------------------------
# compare
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source_a", type=click.Path(exists=True))
@click.argument("source_b", type=click.Path(exists=True))
@click.option("-o", "--output", default="comparison.html", show_default=True,
              help="Output HTML file.")
@click.option("--swipe/--split", default=False, help="Use swipe (vs split-screen) mode.")
@click.pass_context
def compare(
    ctx: click.Context,
    source_a: str,
    source_b: str,
    output: str,
    swipe: bool,
) -> None:
    """Side-by-side or swipe comparison of two files.

    \b
    Examples:
      geoviz compare before.tif after.tif
      geoviz compare 2020.geojson 2024.geojson --swipe -o swipe.html
    """
    from geoviz.models import ComparisonConfig, SplitDirection

    gv = _make_gv(ctx.obj["theme"], ctx.obj["verbose"], ctx.obj["output_dir"])
    cfg = ComparisonConfig(
        split_direction=SplitDirection.VERTICAL,
        sync_zoom=True,
    )
    with console.status("[cyan]Building comparison map…"):
        try:
            m = gv.compare(source_a, source_b, comparison_config=cfg, output=Path(output))
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            sys.exit(1)
    console.print(f"[green]✓[/green] Comparison saved → [bold]{output}[/bold]")


# ---------------------------------------------------------------------------
# animate
# ---------------------------------------------------------------------------

@main.command()
@click.argument("sources", nargs=-1, required=True, type=click.Path(exists=True))
@click.option("-o", "--output", default="animation.html", show_default=True)
@click.option("--duration", default=500, show_default=True,
              help="Milliseconds per frame.")
@click.pass_context
def animate(
    ctx: click.Context,
    sources: tuple[str, ...],
    output: str,
    duration: int,
) -> None:
    """Create a time-series animation from multiple files.

    \b
    Example:
      geoviz animate jan.geojson feb.geojson mar.geojson -o anim.html
    """
    gv = _make_gv(ctx.obj["theme"], ctx.obj["verbose"], ctx.obj["output_dir"])
    with console.status(f"[cyan]Building animation from {len(sources)} frames…"):
        try:
            m = gv.animate(
                list(sources), duration_ms=duration, output=Path(output)
            )
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            sys.exit(1)
    console.print(f"[green]✓[/green] Animation saved → [bold]{output}[/bold]")


# ---------------------------------------------------------------------------
# serve
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("--host", default="localhost", show_default=True)
@click.option("--port", default=8765, show_default=True, type=int)
@click.option("--no-browser", is_flag=True, default=False,
              help="Do not open browser automatically.")
@click.pass_context
def serve(
    ctx: click.Context,
    source: str,
    host: str,
    port: int,
    no_browser: bool,
) -> None:
    """Start a local server to interactively explore a file.

    \b
    Example:
      geoviz serve large_raster.tif --port 8080
    """
    gv = _make_gv(ctx.obj["theme"], ctx.obj["verbose"], ctx.obj["output_dir"])
    console.print(
        Panel(
            f"[cyan]Serving[/cyan] {Path(source).name}\n"
            f"[dim]http://{host}:{port}[/dim]\n"
            "[dim]Press Ctrl+C to stop[/dim]",
            title="geoviz serve",
        )
    )
    try:
        gv.serve(source, host=host, port=port, open_browser=not no_browser)
    except KeyboardInterrupt:
        console.print("\n[yellow]Server stopped.[/yellow]")


# ---------------------------------------------------------------------------
# profile
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("-l", "--layer", default=None, help="Layer name for multi-layer files.")
@click.option("--json", "as_json", is_flag=True, default=False,
              help="Output as JSON.")
@click.pass_context
def profile(
    ctx: click.Context,
    source: str,
    layer: Optional[str],
    as_json: bool,
) -> None:
    """Show data quality and statistics for a geospatial file.

    \b
    Example:
      geoviz profile buildings.gpkg --layer buildings
      geoviz profile elevation.tif --json
    """
    gv = _make_gv(ctx.obj["theme"], ctx.obj["verbose"], ctx.obj["output_dir"])
    with console.status("[cyan]Profiling…"):
        try:
            report = gv.profile(source, layer=layer)
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            sys.exit(1)

    if as_json:
        click.echo(json.dumps(report, indent=2, default=str))
    else:
        console.print(Panel(f"[bold]{Path(source).name}[/bold]", title="Profile"))
        _print_metadata(report)


# ---------------------------------------------------------------------------
# info
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("-l", "--layer", default=None)
@click.option("--json", "as_json", is_flag=True, default=False)
@click.pass_context
def info(
    ctx: click.Context,
    source: str,
    layer: Optional[str],
    as_json: bool,
) -> None:
    """Display metadata for a geospatial file.

    \b
    Example:
      geoviz info world.gpkg
      geoviz info dem.tif --json
    """
    gv = _make_gv(ctx.obj["theme"], ctx.obj["verbose"], ctx.obj["output_dir"])
    try:
        meta = gv.get_metadata(source, layer=layer)
    except Exception as exc:
        console.print(f"[red]Error:[/red] {exc}")
        sys.exit(1)

    data = meta.model_dump()
    if as_json:
        click.echo(json.dumps(data, indent=2, default=str))
    else:
        console.print(Panel(f"[bold]{Path(source).name}[/bold]", title="Metadata"))
        _print_metadata(data)


# ---------------------------------------------------------------------------
# preview
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("-o", "--output", default="preview.html", show_default=True)
@click.option("--zoom", type=int, default=None)
@click.pass_context
def preview(
    ctx: click.Context,
    source: str,
    output: str,
    zoom: Optional[int],
) -> None:
    """Generate a quick preview map and save as HTML.

    \b
    Example:
      geoviz preview countries.geojson -o preview.html
    """
    gv = _make_gv(ctx.obj["theme"], ctx.obj["verbose"], ctx.obj["output_dir"])
    with console.status("[cyan]Generating preview…"):
        try:
            gv.view(source, zoom=zoom, output=Path(output))
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            sys.exit(1)
    console.print(f"[green]✓[/green] Preview → [bold]{output}[/bold]")


# ---------------------------------------------------------------------------
# convert
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.argument("destination")
@click.option("-l", "--layer", default=None, help="Input layer name.")
@click.option("--reproject/--no-reproject", default=True,
              help="Reproject to EPSG:4326 before writing.")
@click.pass_context
def convert(
    ctx: click.Context,
    source: str,
    destination: str,
    layer: Optional[str],
    reproject: bool,
) -> None:
    """Convert a vector file to another format.

    \b
    Supported output formats: .geojson .gpkg .shp .parquet .fgb .csv .kml
    Example:
      geoviz convert roads.shp roads.geojson
      geoviz convert buildings.geojson buildings.gpkg --no-reproject
    """
    try:
        import geopandas as gpd  # type: ignore[import]
    except ImportError:
        console.print("[red]geopandas is required for convert.[/red]")
        sys.exit(1)

    src = Path(source)
    dst = Path(destination)
    with console.status(f"[cyan]Converting {src.name} → {dst.name}…"):
        try:
            kw: dict = {}
            if layer:
                kw["layer"] = layer
            gdf = gpd.read_file(str(src), **kw)
            if reproject and gdf.crs and gdf.crs.to_epsg() != 4326:
                gdf = gdf.to_crs(epsg=4326)
            if dst.suffix == ".parquet":
                gdf.to_parquet(str(dst))
            elif dst.suffix == ".csv":
                gdf.to_csv(str(dst), index=False)
            else:
                gdf.to_file(str(dst))
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            sys.exit(1)
    console.print(f"[green]✓[/green] Saved → [bold]{dst}[/bold]")


# ---------------------------------------------------------------------------
# layers
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.pass_context
def layers(ctx: click.Context, source: str) -> None:
    """List layers in a multi-layer file (GPKG, KML, etc.).

    \b
    Example:
      geoviz layers data.gpkg
    """
    try:
        import fiona  # type: ignore[import]

        layer_names = fiona.listlayers(source)
    except ImportError:
        try:
            import geopandas as gpd  # type: ignore[import]

            layer_names = gpd.list_layers(source)["name"].tolist() if hasattr(gpd, "list_layers") else []
        except Exception:
            layer_names = []
    except Exception as exc:
        console.print(f"[red]Error:[/red] {exc}")
        sys.exit(1)

    if not layer_names:
        console.print("[yellow]No layers found (or single-layer format).[/yellow]")
    else:
        t = Table(title=f"Layers in {Path(source).name}")
        t.add_column("#", style="dim")
        t.add_column("Layer Name", style="bold")
        for i, name in enumerate(layer_names, 1):
            t.add_row(str(i), name)
        console.print(t)


# ---------------------------------------------------------------------------
# formats
# ---------------------------------------------------------------------------

@main.command("formats")
def formats_cmd() -> None:
    """List all supported input/output formats.

    \b
    Example:
      geoviz formats
    """
    from geoviz.utils import _EXTENSION_MAP

    t = Table(title="Supported Formats", header_style="bold cyan")
    t.add_column("Extension", style="green")
    t.add_column("Format")
    for ext, fmt in sorted(_EXTENSION_MAP.items()):
        t.add_row(ext, fmt)
    console.print(t)


# ---------------------------------------------------------------------------
# schema
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("-l", "--layer", default=None)
@click.pass_context
def schema(ctx: click.Context, source: str, layer: Optional[str]) -> None:
    """Print the field names and types for a vector file.

    \b
    Example:
      geoviz schema buildings.gpkg --layer buildings
    """
    try:
        import geopandas as gpd  # type: ignore[import]

        kw: dict = {}
        if layer:
            kw["layer"] = layer
        gdf = gpd.read_file(str(source), rows=0, **kw)
        t = Table(title=f"Schema: {Path(source).name}")
        t.add_column("Field", style="bold")
        t.add_column("Type")
        for col in gdf.columns:
            t.add_row(col, str(gdf[col].dtype))
        console.print(t)
    except Exception as exc:
        console.print(f"[red]Error:[/red] {exc}")
        sys.exit(1)


# ---------------------------------------------------------------------------
# stats
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("-l", "--layer", default=None)
@click.pass_context
def stats(ctx: click.Context, source: str, layer: Optional[str]) -> None:
    """Print geometry statistics for a vector file.

    \b
    Example:
      geoviz stats countries.geojson
    """
    try:
        import geopandas as gpd  # type: ignore[import]

        kw: dict = {}
        if layer:
            kw["layer"] = layer
        gdf = gpd.read_file(str(source), **kw)
        t = Table(title=f"Stats: {Path(source).name}")
        t.add_column("Metric")
        t.add_column("Value")
        t.add_row("Features", str(len(gdf)))
        t.add_row("CRS", str(gdf.crs))
        t.add_row("Geometry types", ", ".join(gdf.geometry.geom_type.unique()))
        bounds = gdf.total_bounds
        t.add_row("Bounds (xmin,ymin,xmax,ymax)", f"{bounds[0]:.4f},{bounds[1]:.4f},{bounds[2]:.4f},{bounds[3]:.4f}")
        invalid = (~gdf.geometry.is_valid).sum()
        t.add_row("Invalid geometries", str(invalid))
        console.print(t)
    except Exception as exc:
        console.print(f"[red]Error:[/red] {exc}")
        sys.exit(1)


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("-l", "--layer", default=None)
@click.pass_context
def validate(ctx: click.Context, source: str, layer: Optional[str]) -> None:
    """Validate geometry in a vector file and report issues.

    \b
    Example:
      geoviz validate buildings.geojson
    """
    try:
        import geopandas as gpd  # type: ignore[import]

        kw: dict = {}
        if layer:
            kw["layer"] = layer
        gdf = gpd.read_file(str(source), **kw)
        invalid = gdf[~gdf.geometry.is_valid]
        null_geom = gdf[gdf.geometry.isna()]

        if len(invalid) == 0 and len(null_geom) == 0:
            console.print(f"[green]✓[/green] All {len(gdf)} geometries are valid.")
        else:
            console.print(f"[yellow]⚠[/yellow]  Found issues in [bold]{Path(source).name}[/bold]:")
            if len(invalid):
                console.print(f"  • {len(invalid)} invalid geometries")
            if len(null_geom):
                console.print(f"  • {len(null_geom)} null geometries")
            sys.exit(1)
    except Exception as exc:
        console.print(f"[red]Error:[/red] {exc}")
        sys.exit(1)


# ---------------------------------------------------------------------------
# merge
# ---------------------------------------------------------------------------

@main.command()
@click.argument("sources", nargs=-1, required=True, type=click.Path(exists=True))
@click.option("-o", "--output", required=True, help="Output file path.")
@click.pass_context
def merge(ctx: click.Context, sources: tuple[str, ...], output: str) -> None:
    """Merge multiple vector files into one.

    \b
    Example:
      geoviz merge part1.geojson part2.geojson -o merged.geojson
    """
    try:
        import geopandas as gpd  # type: ignore[import]
        import pandas as pd

        gdfs = [gpd.read_file(s) for s in sources]
        merged = pd.concat(gdfs, ignore_index=True)
        result = gpd.GeoDataFrame(merged, crs=gdfs[0].crs)
        result.to_file(output)
        console.print(f"[green]✓[/green] Merged {len(sources)} files → [bold]{output}[/bold]  ({len(result)} features)")
    except Exception as exc:
        console.print(f"[red]Error:[/red] {exc}")
        sys.exit(1)


# ---------------------------------------------------------------------------
# config
# ---------------------------------------------------------------------------

@main.command("config")
@click.option("--show", is_flag=True, default=False, help="Show current config.")
@click.option("--reset", is_flag=True, default=False, help="Reset to defaults.")
def config_cmd(show: bool, reset: bool) -> None:
    """Manage geoviz configuration.

    \b
    Example:
      geoviz config --show
    """
    from geoviz.models import GeoVizConfig

    if show or (not show and not reset):
        cfg = GeoVizConfig()
        click.echo(cfg.model_dump_json(indent=2))
    if reset:
        console.print("[yellow]Config reset to defaults (no persistent file).[/yellow]")


# ---------------------------------------------------------------------------
# cache
# ---------------------------------------------------------------------------

@main.command("cache")
@click.option("--clear", is_flag=True, help="Clear the disk cache directory.")
@click.option("--info", "show_info", is_flag=True, help="Show cache location and size.")
def cache_cmd(clear: bool, show_info: bool) -> None:
    """Manage the geoviz data cache.

    \b
    Example:
      geoviz cache --info
      geoviz cache --clear
    """
    from pathlib import Path

    from geoviz.models import GeoVizConfig
    from geoviz.utils import format_bytes

    cache_dir = GeoVizConfig().cache_dir
    if show_info or (not clear and not show_info):
        if cache_dir.exists():
            total = sum(f.stat().st_size for f in cache_dir.rglob("*") if f.is_file())
            console.print(f"Cache location: [bold]{cache_dir}[/bold]")
            console.print(f"Cache size:     {format_bytes(total)}")
        else:
            console.print(f"Cache directory does not exist: {cache_dir}")
    if clear:
        import shutil

        if cache_dir.exists():
            shutil.rmtree(cache_dir)
            console.print(f"[green]✓[/green] Cache cleared: {cache_dir}")
        else:
            console.print("[yellow]Cache directory does not exist.[/yellow]")


# ---------------------------------------------------------------------------
# reproject
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.argument("destination")
@click.option("--crs", default="EPSG:4326", show_default=True,
              help="Target CRS (any EPSG code or PROJ string).")
@click.pass_context
def reproject(ctx: click.Context, source: str, destination: str, crs: str) -> None:
    """Reproject SOURCE to a different coordinate reference system."""
    gv = _make_gv(ctx)
    with console.status(f"Reprojecting → {crs}…"):
        try:
            import geopandas as gpd
            gdf = gpd.read_file(source)
            out = gdf.to_crs(crs)
            out.to_file(destination, driver=_driver_for(destination))
            console.print(f"[green]✓[/green] Reprojected {len(out):,} features → {destination}")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            ctx.exit(1)


# ---------------------------------------------------------------------------
# clip
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.argument("destination")
@click.option("--bbox", required=True,
              help="Bounding box as 'minx,miny,maxx,maxy'.")
@click.option("-l", "--layer", default=None, help="Layer name for multi-layer files.")
@click.pass_context
def clip(ctx: click.Context, source: str, destination: str,
         bbox: str, layer: Optional[str]) -> None:
    """Clip SOURCE to a bounding box and write to DESTINATION."""
    import geopandas as gpd
    from shapely.geometry import box

    try:
        coords = [float(v) for v in bbox.split(",")]
        if len(coords) != 4:
            raise ValueError("bbox must have exactly 4 values")
        minx, miny, maxx, maxy = coords
    except ValueError as exc:
        console.print(f"[red]Invalid bbox:[/red] {exc}")
        ctx.exit(1)
        return

    with console.status("Clipping…"):
        try:
            read_kwargs: dict = {}
            if layer:
                read_kwargs["layer"] = layer
            gdf = gpd.read_file(source, **read_kwargs)
            clipped = gdf.cx[minx:maxx, miny:maxy]
            clipped.to_file(destination, driver=_driver_for(destination))
            console.print(
                f"[green]✓[/green] Clipped {len(clipped):,} / {len(gdf):,} features → {destination}"
            )
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            ctx.exit(1)


# ---------------------------------------------------------------------------
# simplify
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.argument("destination")
@click.option("--tolerance", type=float, default=0.001, show_default=True,
              help="Simplification tolerance in CRS units.")
@click.option("--preserve-topology/--no-preserve-topology", default=True,
              show_default=True, help="Preserve topology during simplification.")
@click.pass_context
def simplify(ctx: click.Context, source: str, destination: str,
             tolerance: float, preserve_topology: bool) -> None:
    """Simplify geometries in SOURCE and write to DESTINATION."""
    with console.status(f"Simplifying (tolerance={tolerance})…"):
        try:
            import geopandas as gpd
            gdf = gpd.read_file(source)
            gdf["geometry"] = gdf.geometry.simplify(
                tolerance, preserve_topology=preserve_topology
            )
            gdf.to_file(destination, driver=_driver_for(destination))
            console.print(f"[green]✓[/green] Simplified → {destination}")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            ctx.exit(1)


# ---------------------------------------------------------------------------
# buffer
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.argument("destination")
@click.option("--distance", type=float, required=True,
              help="Buffer distance in CRS units (degrees for EPSG:4326).")
@click.option("--cap-style", "cap_style",
              type=click.Choice(["round", "flat", "square"], case_sensitive=False),
              default="round", show_default=True)
@click.pass_context
def buffer(ctx: click.Context, source: str, destination: str,
           distance: float, cap_style: str) -> None:
    """Buffer geometries in SOURCE by DISTANCE and write to DESTINATION."""
    cap_map = {"round": 1, "flat": 2, "square": 3}
    with console.status(f"Buffering by {distance}…"):
        try:
            import geopandas as gpd
            gdf = gpd.read_file(source)
            gdf["geometry"] = gdf.geometry.buffer(distance, cap_style=cap_map[cap_style])
            gdf.to_file(destination, driver=_driver_for(destination))
            console.print(f"[green]✓[/green] Buffered {len(gdf):,} features → {destination}")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            ctx.exit(1)


# ---------------------------------------------------------------------------
# centroid
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.argument("destination")
@click.option("-l", "--layer", default=None, help="Layer name.")
@click.pass_context
def centroid(ctx: click.Context, source: str, destination: str,
             layer: Optional[str]) -> None:
    """Extract centroids of geometries in SOURCE."""
    with console.status("Extracting centroids…"):
        try:
            import geopandas as gpd
            read_kwargs: dict = {}
            if layer:
                read_kwargs["layer"] = layer
            gdf = gpd.read_file(source, **read_kwargs)
            gdf["geometry"] = gdf.geometry.centroid
            gdf.to_file(destination, driver=_driver_for(destination))
            console.print(f"[green]✓[/green] Extracted {len(gdf):,} centroids → {destination}")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            ctx.exit(1)


# ---------------------------------------------------------------------------
# bounds
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("-l", "--layer", default=None, help="Layer name.")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
@click.pass_context
def bounds(ctx: click.Context, source: str, layer: Optional[str],
           as_json: bool) -> None:
    """Print the bounding box of SOURCE."""
    with console.status("Reading bounds…"):
        try:
            import geopandas as gpd
            read_kwargs: dict = {}
            if layer:
                read_kwargs["layer"] = layer
            gdf = gpd.read_file(source, **read_kwargs)
            minx, miny, maxx, maxy = gdf.total_bounds
            if as_json:
                import json as _json
                click.echo(_json.dumps({"minx": minx, "miny": miny,
                                        "maxx": maxx, "maxy": maxy}))
            else:
                table = Table(title=f"Bounds: {Path(source).name}", box=None)
                table.add_column("Key", style="cyan")
                table.add_column("Value")
                for k, v in [("minx", minx), ("miny", miny),
                              ("maxx", maxx), ("maxy", maxy)]:
                    table.add_row(k, f"{v:.6f}")
                console.print(table)
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            ctx.exit(1)


# ---------------------------------------------------------------------------
# sample
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.argument("destination")
@click.option("-n", "--count", type=int, default=1000, show_default=True,
              help="Number of features to sample.")
@click.option("--seed", type=int, default=42, show_default=True,
              help="Random seed for reproducibility.")
@click.option("-l", "--layer", default=None, help="Layer name.")
@click.pass_context
def sample(ctx: click.Context, source: str, destination: str,
           count: int, seed: int, layer: Optional[str]) -> None:
    """Randomly sample N features from SOURCE."""
    with console.status(f"Sampling {count:,} features…"):
        try:
            import geopandas as gpd
            read_kwargs: dict = {}
            if layer:
                read_kwargs["layer"] = layer
            gdf = gpd.read_file(source, **read_kwargs)
            n = min(count, len(gdf))
            sampled = gdf.sample(n, random_state=seed)
            sampled.to_file(destination, driver=_driver_for(destination))
            console.print(
                f"[green]✓[/green] Sampled {n:,} / {len(gdf):,} features → {destination}"
            )
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            ctx.exit(1)


# ---------------------------------------------------------------------------
# head
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("-n", "--count", type=int, default=10, show_default=True,
              help="Number of features to show.")
@click.option("-l", "--layer", default=None, help="Layer name.")
@click.option("--json", "as_json", is_flag=True, help="Output as GeoJSON.")
@click.pass_context
def head(ctx: click.Context, source: str, count: int,
         layer: Optional[str], as_json: bool) -> None:
    """Show the first N features of SOURCE."""
    with console.status(f"Reading first {count} features…"):
        try:
            import geopandas as gpd
            import json as _json
            read_kwargs: dict = {}
            if layer:
                read_kwargs["layer"] = layer
            gdf = gpd.read_file(source, rows=count, **read_kwargs)
            if as_json:
                click.echo(gdf.to_json(indent=2))
            else:
                table = Table(title=f"Head ({count}): {Path(source).name}")
                cols = [c for c in gdf.columns if c != "geometry"][:8]
                for c in cols:
                    table.add_column(str(c), overflow="fold")
                for _, row in gdf.iterrows():
                    table.add_row(*[str(row[c])[:40] for c in cols])
                console.print(table)
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            ctx.exit(1)


# ---------------------------------------------------------------------------
# crs
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("-l", "--layer", default=None, help="Layer name.")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON.")
@click.pass_context
def crs(ctx: click.Context, source: str, layer: Optional[str],
        as_json: bool) -> None:
    """Show the coordinate reference system of SOURCE."""
    with console.status("Reading CRS…"):
        try:
            import geopandas as gpd
            read_kwargs: dict = {}
            if layer:
                read_kwargs["layer"] = layer
            gdf = gpd.read_file(source, rows=1, **read_kwargs)
            crs_obj = gdf.crs
            if crs_obj is None:
                console.print("[yellow]No CRS found in file.[/yellow]")
                return
            if as_json:
                import json as _json
                click.echo(_json.dumps({
                    "epsg": crs_obj.to_epsg(),
                    "wkt":  crs_obj.to_wkt(),
                    "proj": crs_obj.to_proj4(),
                }))
            else:
                table = Table(title=f"CRS: {Path(source).name}", box=None)
                table.add_column("Key", style="cyan")
                table.add_column("Value")
                table.add_row("EPSG", str(crs_obj.to_epsg() or "unknown"))
                table.add_row("Name", str(crs_obj.name))
                table.add_row("PROJ4", crs_obj.to_proj4())
                console.print(table)
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            ctx.exit(1)


# ---------------------------------------------------------------------------
# explore (alias for view with auto-open)
# ---------------------------------------------------------------------------

@main.command()
@click.argument("source", type=click.Path(exists=True))
@click.option("-l", "--layer", default=None, help="Layer name.")
@click.option("--zoom", type=int, default=None, help="Override zoom level.")
@click.pass_context
def explore(ctx: click.Context, source: str, layer: Optional[str],
            zoom: Optional[int]) -> None:
    """Render SOURCE as an HTML map and immediately open in browser."""
    gv = _make_gv(ctx)
    with console.status(f"Rendering {Path(source).name}…"):
        try:
            import webbrowser, tempfile
            kwargs: dict = {}
            if layer:
                kwargs["layer"] = layer
            if zoom:
                kwargs["zoom"] = zoom
            m = gv.view(Path(source), **kwargs)
            out = Path(tempfile.mktemp(suffix=".html"))
            m.save(str(out))
            webbrowser.open(out.as_uri())
            console.print(f"[green]✓[/green] Opened {out}")
        except Exception as exc:
            console.print(f"[red]Error:[/red] {exc}")
            ctx.exit(1)


# ---------------------------------------------------------------------------
# Helpers used by new commands
# ---------------------------------------------------------------------------

def _driver_for(path: str) -> str:
    """Return a GDAL/OGR driver string for a file path."""
    ext = Path(path).suffix.lower()
    return {
        ".geojson": "GeoJSON",
        ".json":    "GeoJSON",
        ".gpkg":    "GPKG",
        ".shp":     "ESRI Shapefile",
        ".fgb":     "FlatGeobuf",
        ".kml":     "KML",
    }.get(ext, "GeoJSON")
