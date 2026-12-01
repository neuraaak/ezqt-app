# ///////////////////////////////////////////////////////////////
# EZQT_APP - CLI Icons Commands
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""
CLI commands that manage the icon sets of a project.

``icons add`` downloads Iconify icon sets into ``bin/iconsets/``;
``icons list`` shows the sets available to the project.
"""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library imports
import json
from pathlib import Path
from typing import Annotated

# Third-party imports
import typer
from rich.table import Table

# Local imports
from ...domain.errors import IconSetDownloadError
from ...services.application.iconset_service import IconSetService
from ...shared.resources.iconsets import ICONSETS_DIR, bundled_iconset_path
from .._console import console
from ._assets import BinPathOption, _resolve_bin_path

# ///////////////////////////////////////////////////////////////
# APPLICATION
# ///////////////////////////////////////////////////////////////

icons_app = typer.Typer(
    help="Manage the icon sets of the project",
    no_args_is_help=True,
)

# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////


def _read_info(icons_file: Path) -> dict:
    """Return the ``<set>.info.json`` next to an icon set, or ``{}``."""
    info_file = icons_file.with_name(f"{icons_file.stem}.info.json")
    try:
        return json.loads(info_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# ///////////////////////////////////////////////////////////////
# COMMANDS
# ///////////////////////////////////////////////////////////////


@icons_app.command("add")
def add_command(
    sets: Annotated[
        list[str],
        typer.Argument(
            help="Iconify set names, e.g. material-symbols mdi tabler",
            show_default=False,
        ),
    ],
    bin_path: BinPathOption = None,
) -> None:
    """Download icon sets from Iconify into bin/iconsets/.

    Browse the sets at https://icon-sets.iconify.design/. Use an icon with
    get_icon("<set>:<icon>").
    """
    resolved = _resolve_bin_path(bin_path)
    failed = False
    for prefix in sets:
        try:
            with console.status(f"Downloading {prefix}..."):
                info = IconSetService.add(prefix, resolved)
        except IconSetDownloadError as e:
            console.print(f"[bold red]{prefix}:[/bold red] {e.message}")
            failed = True
            continue
        console.print(
            f"[green]Added[/green] {info.name} [dim]({info.prefix}, "
            f"{info.total} icons, {info.license}, v{info.version})[/dim]"
        )
    if failed:
        raise typer.Exit(1)


@icons_app.command("list")
def list_command(bin_path: BinPathOption = None) -> None:
    """List the icon sets available to the project."""
    table = Table(show_header=True, header_style="bold")
    for column in ("Set", "Name", "Icons", "License", "Source"):
        table.add_column(column)

    sources = [
        (path, "project")
        for path in sorted((_resolve_bin_path(bin_path) / ICONSETS_DIR).glob("*.json"))
        if not path.name.endswith(".info.json")
    ]
    sources.append((bundled_iconset_path("lucide"), "bundled"))
    for path, origin in sources:
        info = _read_info(path)
        license_info = info.get("license", {})
        table.add_row(
            path.stem,
            str(info.get("name", "")),
            str(info.get("total", "")),
            str(license_info.get("spdx") or license_info.get("title", "")),
            origin,
        )
    console.print(table)
