# ///////////////////////////////////////////////////////////////
# CLI.MAIN - CLI Main Entry Point
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""
EzQt_App CLI - Main entry point.

Command-line interface for managing EzQt_App projects
and framework utilities.
"""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library imports
import sys
from io import TextIOWrapper
from pathlib import Path
from typing import Annotated

# Third-party imports
import typer
from rich.panel import Panel
from rich.text import Text

# Local imports
from ezqt_app.services.application.file_service import INTERACTIVE_PROMPTS
from ezqt_app.services.bootstrap import OverwritePolicy
from ezqt_app.services.bootstrap import init as bootstrap_init
from ezqt_app.utils.diagnostics import warn_tech

from .._version import __version__
from ._console import console
from .commands import (
    ProjectRunner,
    build_assets_command,
    convert_qm,
    docs_command,
    icons_app,
    info_command,
    watch_assets_command,
)

# ///////////////////////////////////////////////////////////////
# CLI GROUP
# ///////////////////////////////////////////////////////////////


cli = typer.Typer(
    name="ezqt-app",
    invoke_without_command=True,
    context_settings={"help_option_names": ["-h", "--help"]},
    add_completion=False,
    pretty_exceptions_enable=False,
    pretty_exceptions_show_locals=False,
)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"EzQt_App CLI version {__version__}")
        raise typer.Exit()


def _cli_callback(
    ctx: typer.Context,
    _version: Annotated[
        bool,
        typer.Option(
            "--version",
            "-v",
            callback=_version_callback,
            is_eager=True,
            help="Show the version and exit.",
            metavar="",
        ),
    ] = False,
) -> None:
    """EzQt_App CLI - Framework utilities and project management.

    Use 'ezqt-app <command> --help' for command details.
    """
    if ctx.invoked_subcommand is None:
        _display_welcome()
        typer.echo(ctx.get_help())


cli.callback()(_cli_callback)


def _display_welcome() -> None:
    """Display a welcome message."""
    try:
        welcome_text = Text()
        welcome_text.append("EzQt_App CLI", style="bold bright_blue")
        welcome_text.append(" - Qt Application Framework", style="dim white")

        panel = Panel(
            welcome_text,
            title="[bold bright_blue]Welcome[/bold bright_blue]",
            border_style="bright_blue",
            padding=(1, 2),
        )
        console.print(panel)
    except (OSError, RuntimeError, ValueError):
        typer.echo("EzQt_App CLI - Qt Application Framework")


def _error(message: str) -> None:
    """Print an error message in red on standard error."""
    typer.echo(typer.style(message, fg="red"), err=True)


# ///////////////////////////////////////////////////////////////
# COMMAND GROUPS
# ///////////////////////////////////////////////////////////////

# Register commands and groups
cli.command("docs", help="Open the online documentation")(docs_command)
cli.command("info", help="Show the current project status")(info_command)
cli.command("build-assets", help="Compile the project assets in bin/")(
    build_assets_command
)
cli.command("watch-assets", help="Rebuild the project assets when they change")(
    watch_assets_command
)
cli.add_typer(icons_app, name="icons")


# ///////////////////////////////////////////////////////////////
# COMMANDS
# ///////////////////////////////////////////////////////////////


@cli.command()
def init(
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Force overwrite of existing files")
    ] = False,
    verbose: Annotated[
        bool,
        typer.Option(
            "--verbose", "-v", help="Verbose output with detailed information"
        ),
    ] = False,
    no_main: Annotated[
        bool, typer.Option("--no-main", help="Skip main.py generation")
    ] = False,
) -> None:
    """Initialize a new EzQt_App project.

    Create a new EzQt_App project with all required assets and files.
    """
    if verbose:
        typer.echo("Verbose mode enabled")
        typer.echo(f"Current directory: {Path.cwd()}")

    token = INTERACTIVE_PROMPTS.set(True)
    try:
        typer.echo("Initializing EzQt_App project...")
        policy = OverwritePolicy.FORCE if force else OverwritePolicy.ASK

        if verbose:
            typer.echo("Running unified initialization workflow...")

        summary = bootstrap_init(
            mk_theme=True,
            verbose=verbose,
            project_root=str(Path.cwd()),
            bin_path=str(Path.cwd() / "bin"),
            overwrite_policy=policy,
            mk_config=True,
            mk_translations=True,
            build_resources=True,
            generate_main=not no_main,
        )
    except Exception as e:
        warn_tech(
            "cli.init.failed",
            "Project initialization command failed",
            error=e,
        )
        _error(f"Error during initialization: {e}")
        if verbose:
            import traceback

            typer.echo(traceback.format_exc(), err=True)
        raise typer.Exit(1) from e
    finally:
        INTERACTIVE_PROMPTS.reset(token)

    if not summary.get("success", False):
        _error("Initialization failed")
        raise typer.Exit(1)

    typer.echo("Project initialization completed!")

    if verbose:
        typer.echo("\nGenerated files:")
        typer.echo("  - bin/config/app.config.yaml")
        typer.echo("  - bin/themes/*.qss")
        typer.echo("  - bin/translations/*.ts")
        typer.echo("  - bin/resources.qrc")
        typer.echo("  - bin/resources_rc.py (if pyside6-rcc available)")
        if not no_main:
            typer.echo("  - main.py (example)")


@cli.command()
def convert() -> None:
    """Convert translation files.

    Convert .ts files to .qm format for Qt applications.
    """
    try:
        convert_qm()
    except Exception as e:
        warn_tech(
            "cli.convert.failed",
            "Translation conversion command failed",
            error=e,
        )
        _error(f"Error during conversion: {e}")
        raise typer.Exit(1) from e


@cli.command()
def create(
    template: Annotated[
        str | None,
        typer.Option("--template", "-t", help="Template type (basic, advanced)"),
    ] = None,
    name: Annotated[
        str | None, typer.Option("--name", "-n", help="Project name")
    ] = None,
    verbose: Annotated[
        bool, typer.Option("--verbose", "-v", help="Verbose output")
    ] = False,
) -> None:
    """Create project template.

    Create a new project with predefined templates.
    """
    if verbose:
        typer.echo("Verbose mode enabled")

    runner = ProjectRunner(verbose)

    try:
        success = runner.create_project_template(template, name)
    except Exception as e:
        warn_tech(
            "cli.create.failed",
            "Project template creation command failed",
            error=e,
        )
        _error(f"Error creating template: {e}")
        raise typer.Exit(1) from e

    if not success:
        _error("Failed to create project template")
        raise typer.Exit(1)

    typer.echo("Project template created successfully!")


# ///////////////////////////////////////////////////////////////
# MAIN ENTRY POINT
# ///////////////////////////////////////////////////////////////


def main() -> None:
    """Main entry point for the CLI."""
    # Redirected Windows streams may use an encoding without emoji support.
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, TextIOWrapper):
            stream.reconfigure(errors="replace")
    try:
        cli()
    except SystemExit as e:
        if e.code == 130:
            console.print("\n[yellow]Interrupted by user[/yellow]")
            raise SystemExit(1) from e
        raise
    except KeyboardInterrupt as e:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        raise SystemExit(1) from e
    except (OSError, RuntimeError, ValueError) as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise SystemExit(1) from e


if __name__ == "__main__":
    main()
