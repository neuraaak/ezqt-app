# ///////////////////////////////////////////////////////////////
# TESTS.INTEGRATION.TEST_CLI - CLI contract tests
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""CLI contracts for typed options, failures and interactive prompts."""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library imports
import importlib
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

# Third-party imports
import pytest
from typer.testing import CliRunner

# Local imports
from ezqt_app import __version__
from ezqt_app.cli import main as cli_main
from ezqt_app.cli.commands import _assets, _docs, _icons
from ezqt_app.cli.main import cli
from ezqt_app.domain.errors import IconSetDownloadError, ResourceCompilationError
from ezqt_app.services.application.file_service import INTERACTIVE_PROMPTS

# ///////////////////////////////////////////////////////////////
# TESTS
# ///////////////////////////////////////////////////////////////


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["--help"],
        ["-h"],
        ["init", "--help"],
        ["convert", "--help"],
        ["create", "--help"],
        ["docs", "--help"],
        ["info", "--help"],
        ["build-assets", "--help"],
        ["watch-assets", "--help"],
        ["icons", "--help"],
        ["icons", "add", "--help"],
        ["icons", "list", "--help"],
    ],
)
def test_help(args: list[str]) -> None:
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == 0, result.output
    assert "Usage" in result.output


@pytest.mark.parametrize("option", ["--version", "-v"])
def test_version(option: str) -> None:
    result = CliRunner().invoke(cli, [option])
    assert result.exit_code == 0
    assert __version__ in result.output
    assert "Welcome" not in result.output


@pytest.mark.parametrize("args", [["version"], ["init", "--unknown"]])
def test_usage_error(args: list[str]) -> None:
    assert CliRunner().invoke(cli, args).exit_code == 2


@pytest.mark.parametrize("opened", [True, False])
def test_docs(opened: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_docs.webbrowser, "open", lambda *_args, **_kwargs: opened)
    result = CliRunner().invoke(cli, ["docs"])
    assert result.exit_code == 0
    assert _docs.DOCS_URL in result.output


def test_docs_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*_args: Any, **_kwargs: Any) -> bool:
        raise OSError("browser unavailable")

    monkeypatch.setattr(_docs.webbrowser, "open", fail)
    result = CliRunner().invoke(cli, ["docs"])
    assert result.exit_code == 1
    assert "browser unavailable" in result.output
    assert "Traceback" not in result.output


@pytest.mark.parametrize(
    ("args", "policy_name", "generate_main"),
    [
        (["init"], "ASK", True),
        (["init", "--force", "--no-main"], "FORCE", False),
    ],
)
@pytest.mark.parametrize("success", [True, False])
def test_init(
    args: list[str],
    policy_name: str,
    generate_main: bool,
    success: bool,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, Any]] = []

    def bootstrap(**kwargs: Any) -> dict[str, bool]:
        calls.append({**kwargs, "interactive": INTERACTIVE_PROMPTS.get()})
        return {"success": success}

    monkeypatch.setattr(cli_main, "bootstrap_init", bootstrap)
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == (0 if success else 1), result.output
    assert len(calls) == 1
    assert calls[0]["overwrite_policy"].name == policy_name
    assert calls[0]["generate_main"] is generate_main
    # Prompts are enabled only while the command runs.
    assert calls[0]["interactive"] is True
    assert INTERACTIVE_PROMPTS.get() is False


def test_init_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(**_kwargs: Any) -> dict[str, bool]:
        raise RuntimeError("boom")

    monkeypatch.setattr(cli_main, "bootstrap_init", fail)
    result = CliRunner().invoke(cli, ["init"])
    assert result.exit_code == 1
    assert "boom" in result.output
    assert INTERACTIVE_PROMPTS.get() is False


@pytest.mark.parametrize("success", [True, False])
def test_create(success: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str | None, str | None]] = []

    def create(_self: Any, template: str | None, name: str | None) -> bool:
        calls.append((template, name))
        return success

    monkeypatch.setattr(cli_main.ProjectRunner, "create_project_template", create)
    result = CliRunner().invoke(cli, ["create", "-t", "advanced", "-n", "demo"])
    assert result.exit_code == (0 if success else 1), result.output
    assert calls == [("advanced", "demo")]


def test_convert_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail() -> None:
        raise OSError("missing lrelease")

    monkeypatch.setattr(cli_main, "convert_qm", fail)
    result = CliRunner().invoke(cli, ["convert"])
    assert result.exit_code == 1
    assert "missing lrelease" in result.output


def test_main_handles_runtime_errors(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    module = importlib.import_module("ezqt_app.cli.main")

    def fail() -> None:
        raise FileNotFoundError("project not found")

    monkeypatch.setattr(module, "cli", fail)
    with pytest.raises(SystemExit) as exc:
        module.main()
    assert exc.value.code == 1
    assert "project not found" in capsys.readouterr().out


def test_info(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["info"])
    assert result.exit_code == 0, result.output
    assert "not_initialized" in result.output
    assert "ezqt-app init" in result.output


def test_info_initialized(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "resources.qrc").write_text("", encoding="utf-8")
    (tmp_path / "main.py").write_text("", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["info"])
    assert result.exit_code == 0, result.output
    assert "initialized" in result.output
    assert "not_initialized" not in result.output
    assert "ezqt-app init" not in result.output


def test_redirected_output_supports_windows_encoding() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "ezqt_app.cli.main", "--help"],
        env={**os.environ, "PYTHONIOENCODING": "cp1252:strict"},
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert b"Usage" in result.stdout


@pytest.mark.parametrize(
    ("args", "rebuilt", "force", "message"),
    [
        (["build-assets"], True, False, "Assets built"),
        (["build-assets"], False, False, "up to date"),
        (["build-assets", "--force"], True, True, "Assets built"),
    ],
)
def test_build_assets(
    args: list[str],
    rebuilt: bool,
    force: bool,
    message: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, Any]] = []

    def build(**kwargs: Any) -> bool:
        calls.append(kwargs)
        return rebuilt

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(_assets.AssetsService, "build_assets", build)
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == 0, result.output
    assert message in result.output
    assert calls == [
        {
            "base_path": tmp_path.resolve(),
            "bin_path": tmp_path.resolve() / "bin",
            "force": force,
        }
    ]


def test_build_assets_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(**_kwargs: Any) -> bool:
        raise ResourceCompilationError(
            code="resources.qrc_compilation_failed",
            message="QRC compilation failed",
            context={"stderr": "bad file"},
        )

    monkeypatch.setattr(_assets.AssetsService, "build_assets", fail)
    result = CliRunner().invoke(cli, ["build-assets"])
    assert result.exit_code == 1
    assert "QRC compilation failed" in result.output
    assert "bad file" in result.output


@pytest.mark.skipif(shutil.which("pyside6-rcc") is None, reason="needs pyside6-rcc")
def test_build_assets_compiles_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    icons = tmp_path / "bin" / "icons"
    icons.mkdir(parents=True)
    source = Path(_assets.__file__).parents[2] / "resources" / "icons" / "cil-home.png"
    shutil.copy(source, icons / "my-icon.png")
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(cli, ["build-assets"])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "bin" / "resources_rc.py").exists()
    assert "my_icon" in (tmp_path / "bin" / "app_icons.py").read_text(encoding="utf-8")

    result = CliRunner().invoke(cli, ["build-assets"])
    assert "up to date" in result.output


def test_watch_assets_rebuilds_on_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    icons = tmp_path / "bin" / "icons"
    icons.mkdir(parents=True)
    builds: list[bool] = []
    ticks = 0

    def build(**kwargs: Any) -> bool:
        builds.append(kwargs["force"])
        return True

    def sleep(_seconds: float) -> None:
        nonlocal ticks
        ticks += 1
        if ticks == 2:
            (icons / "new.png").write_bytes(b"x")
        if ticks == 5:
            raise KeyboardInterrupt

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(_assets.AssetsService, "build_assets", build)
    monkeypatch.setattr(_assets.time, "sleep", sleep)
    result = CliRunner().invoke(cli, ["watch-assets"])
    assert result.exit_code == 0, result.output
    # Initial build, then one forced rebuild for the new icon.
    assert builds == [False, True]
    assert "Change detected" in result.output
    assert "Stopped watching" in result.output


def test_icons_add(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ezqt_app.services.application.iconset_service import IconSetInfo

    added: list[tuple[str, Path]] = []

    def fake_add(prefix: str, bin_path: Path) -> IconSetInfo:
        added.append((prefix, bin_path))
        if prefix == "nope":
            raise IconSetDownloadError(code="x", message="Icon set 'nope' missing")
        return IconSetInfo(prefix, "Demo", "1.0.0", 3, "MIT", bin_path / "demo.json")

    monkeypatch.setattr(_icons.IconSetService, "add", staticmethod(fake_add))
    bin_path = tmp_path / "bin"
    result = CliRunner().invoke(
        cli, ["icons", "add", "demo", "nope", "--bin-path", str(bin_path)]
    )

    assert result.exit_code == 1
    assert "Added Demo" in result.output
    assert "Icon set 'nope' missing" in result.output
    assert added == [("demo", bin_path.resolve()), ("nope", bin_path.resolve())]


def test_icons_list(tmp_path: Path) -> None:
    folder = tmp_path / "bin" / "iconsets"
    folder.mkdir(parents=True)
    (folder / "mdi.json").write_text("{}", encoding="utf-8")
    (folder / "mdi.info.json").write_text(
        '{"name": "Material Design Icons", "total": 7000, '
        '"license": {"spdx": "Apache-2.0"}}',
        encoding="utf-8",
    )
    result = CliRunner().invoke(
        cli, ["icons", "list", "--bin-path", str(tmp_path / "bin")]
    )

    assert result.exit_code == 0, result.output
    assert "mdi" in result.output
    assert "Apache-2.0" in result.output
    assert "lucide" in result.output
    assert "bundled" in result.output


def test_docs_targets_installed_version(monkeypatch: pytest.MonkeyPatch) -> None:
    from ezqt_app._version import __version__

    urls = []
    monkeypatch.setattr(_docs.webbrowser, "open", lambda url, **_: urls.append(url))
    result = CliRunner().invoke(cli, ["docs"])
    assert result.exit_code == 0
    assert urls == [f"https://neuraaak.github.io/ezqt-app/{__version__}/"]
