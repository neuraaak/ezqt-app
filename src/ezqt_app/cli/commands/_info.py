# ///////////////////////////////////////////////////////////////
# EZQT_APP - CLI Info Command
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""
CLI command for displaying the current project status.

This module provides the info command for EzQt_App.
"""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Third-party imports
import typer
from rich.table import Table

# Local imports
from .._console import console
from ._runner import ProjectRunner

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

_STATUS_STYLES: dict[str, str] = {
    "initialized": "bold green",
    "partial": "bold yellow",
    "not_initialized": "bold red",
}

# Project elements reported by ProjectRunner.get_project_info().
_CHECKS: tuple[tuple[str, str], ...] = (
    ("has_bin", "bin/"),
    ("has_qrc", "bin/resources.qrc"),
    ("has_config", "bin/config/app.config.yaml"),
    ("has_main", "main.py"),
    ("has_assets", "assets/"),
    ("has_tests", "tests/"),
)

# ///////////////////////////////////////////////////////////////
# COMMANDS
# ///////////////////////////////////////////////////////////////


def info_command() -> None:
    """Display whether the current directory is an initialized EzQt_App project."""
    try:
        runner = ProjectRunner()
        project_info = runner.get_project_info()
    except (OSError, RuntimeError, ValueError) as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1) from e

    status = str(project_info.get("status", "unknown"))
    console.print(f"Project: [dim]{runner.project_root}[/dim]")
    console.print(
        f"Status: [{_STATUS_STYLES.get(status, 'bold')}]{status}"
        f"[/{_STATUS_STYLES.get(status, 'bold')}]"
    )

    table = Table(show_header=True, header_style="bold blue")
    table.add_column("Element", style="cyan")
    table.add_column("Present")
    for key, label in _CHECKS:
        present = bool(project_info.get(key, False))
        table.add_row(label, "[green]yes[/green]" if present else "[red]no[/red]")
    console.print(table)

    if status != "initialized":
        console.print("Run [bold]ezqt-app init[/bold] to initialize the project.")
