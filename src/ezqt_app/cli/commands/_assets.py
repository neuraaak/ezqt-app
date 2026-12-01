# ///////////////////////////////////////////////////////////////
# EZQT_APP - CLI Assets Commands
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""
CLI commands that compile the project assets before the application runs.

``build-assets`` compiles ``bin/`` once; ``watch-assets`` rebuilds it each
time a source file changes.
"""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library imports
import time
from pathlib import Path
from typing import Annotated

# Third-party imports
import typer

# Local imports
from ...domain.errors import ResourceCompilationError
from ...services.application.assets_service import AssetsService
from ...services.application.file_service import FileService
from .._console import console

# ///////////////////////////////////////////////////////////////
# TYPES
# ///////////////////////////////////////////////////////////////

BinPathOption = Annotated[
    Path | None,
    typer.Option(
        "--bin-path",
        "-b",
        help="Assets directory (default: ./bin)",
        file_okay=False,
    ),
]

# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def _resolve_bin_path(bin_path: Path | None) -> Path:
    """Return the absolute assets directory, defaulting to ``./bin``."""
    return (bin_path or Path("bin")).resolve()


def _build(bin_path: Path, force: bool) -> bool:
    """Build the assets and report the result; return ``False`` on failure."""
    try:
        rebuilt = AssetsService.build_assets(
            base_path=bin_path.parent, bin_path=bin_path, force=force
        )
    except ResourceCompilationError as e:
        console.print(f"[bold red]Asset build failed:[/bold red] {e.message}")
        stderr = str((e.context or {}).get("stderr", "")).strip()
        if stderr:
            console.print(stderr, style="red", markup=False)
        return False

    if rebuilt:
        console.print(f"[green]Assets built in[/green] [dim]{bin_path}[/dim]")
    else:
        console.print("[dim]Assets are up to date.[/dim]")
    return True


# ///////////////////////////////////////////////////////////////
# COMMANDS
# ///////////////////////////////////////////////////////////////


def build_assets_command(
    bin_path: BinPathOption = None,
    force: Annotated[
        bool,
        typer.Option("--force", "-f", help="Rebuild even if assets are up to date"),
    ] = False,
) -> None:
    """Compile bin/ sources into resources_rc.py, app_icons.py and app_images.py."""
    if not _build(_resolve_bin_path(bin_path), force=force):
        raise typer.Exit(1)


def watch_assets_command(
    bin_path: BinPathOption = None,
    interval: Annotated[
        float,
        typer.Option(
            "--interval", "-i", min=0.1, help="Seconds between two change checks"
        ),
    ] = 0.5,
) -> None:
    """Rebuild the assets each time a file changes in bin/fonts, icons, images or themes."""
    resolved = _resolve_bin_path(bin_path)
    _build(resolved, force=False)

    watcher = FileService(base_path=resolved.parent, bin_path=resolved)
    snapshot = watcher.source_snapshot()
    console.print(
        f"[bright_blue]Watching[/bright_blue] [dim]{resolved}[/dim] "
        "[dim](Ctrl+C to stop)[/dim]"
    )

    try:
        while True:
            time.sleep(interval)
            current = watcher.source_snapshot()
            if current == snapshot:
                continue

            # Wait until the files stop changing, so that one save or one
            # batch copy triggers a single build.
            while True:
                time.sleep(interval)
                settled = watcher.source_snapshot()
                if settled == current:
                    break
                current = settled

            snapshot = current
            console.print("[yellow]Change detected, rebuilding...[/yellow]")
            _build(resolved, force=True)
    except KeyboardInterrupt:
        console.print("\n[dim]Stopped watching assets.[/dim]")
