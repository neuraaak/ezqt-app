#!/usr/bin/env python3
# ///////////////////////////////////////////////////////////////
# CAPTURE_DOCS_APP - Pictures of the real application for the docs
# ///////////////////////////////////////////////////////////////

"""Run the example application of the documentation and take its picture.

Runs ``ezqt-app init`` in a temporary folder, replaces the generated ``main.py``
with ``docs/examples/first_app/main.py``, then starts it once per scene. The
event loop is replaced by the scene, which clicks what a user would click and
saves what Qt really paints to ``docs/assets/window/``. The text printed on the
way goes to ``docs/examples/first_app/session.txt``.

The pictures are not committed: they are an input of the documentation build,
like the coverage report, so they always match the sources. The session is
committed, because the demo fragment contains it.

Usage:
    uv run poe docs-captures
"""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library imports
import argparse
import itertools
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "docs" / "assets" / "window"
WIDGETS = runpy.run_path(str(ROOT / ".scripts" / "dev" / "generate_docs_widgets.py"))

SCALE = 1.5  # Pixels per point: the pages show the pictures reduced.
SETTLE_MS = 700  # Longer than the 400 ms animations of the panels.
PRESET = "blue-gray"
OTHER_THEME = "warm-dark"

# Builder call of each picture of the modular UI guide.
LAYOUTS = {
    "no-settings": "EzQt_App().no_settings_panel()",
    "no-menu": "EzQt_App().no_menu()",
    "content": "EzQt_App().no_menu().no_settings_panel()",
}
SCENES = ("demo-light", "demo-dark", "themes", *LAYOUTS)

# ///////////////////////////////////////////////////////////////
# SCENES, RUN INSIDE THE APPLICATION
# ///////////////////////////////////////////////////////////////


def wait(milliseconds: int) -> None:
    """Let Qt run timers, animations and paint events."""
    from PySide6.QtCore import QEventLoop, QTimer

    loop = QEventLoop()
    QTimer.singleShot(milliseconds, loop.quit)
    loop.exec()


def save(window: Any, path: Path) -> None:
    """Save what a window paints."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPixmap

    pixmap = QPixmap(window.size() * SCALE)
    pixmap.setDevicePixelRatio(SCALE)
    pixmap.fill(Qt.GlobalColor.transparent)
    window.render(pixmap)
    if not pixmap.save(str(path)):
        raise OSError(f"Cannot write {path}")


def expect(what: str, value: Any, expected: Any) -> None:
    """Stop when the application is not in the state that a picture must show."""
    if value != expected:
        raise RuntimeError(f"{what}: expected {expected!r}, got {value!r}")


def play_demo(window: Any, theme: str, folder: Path) -> None:
    """Open the menu, then the settings, then choose another theme."""
    ui = window.ui
    steps = {step["label"]: step for step in WIDGETS["DEMO"]}

    def pictures(label: str) -> None:
        step = steps[label]
        number = WIDGETS["DEMO"].index(step)
        for picture in range(step["pictures"]):
            last = picture == step["pictures"] - 1
            wait(SETTLE_MS if last else WIDGETS["PICTURE_MS"])
            save(window, folder / f"demo-{number}-{picture}-{theme}.png")

    pictures("python main.py")
    ui.menu_container.toggle_button.click()
    pictures("Open the menu")
    expect("Menu", ui.menu_container.width(), ui.menu_container.get_extended_width())
    ui.header_container.settings_btn.click()
    pictures("Open the settings")
    expect("Settings panel", ui.settings_panel.width(), 240)
    name = dict(WIDGETS["theme_choices"]())[f"{OTHER_THEME}:{theme}"]
    ui.settings_panel.get_theme_selector().set_value(name)
    pictures("Change the theme")

    from ezqt_app.services.settings import get_settings_service

    expect("Theme", get_settings_service().gui.THEME_PRESET, OTHER_THEME)


def show_themes(window: Any, themes: dict[str, str], folder: Path) -> None:
    """Save the window in several themes, keyed by picture name."""
    from ezqt_app.services.settings import get_settings_service

    for name, theme in themes.items():
        get_settings_service().set_theme(theme)
        window.update_ui()
        wait(SETTLE_MS)
        save(window, folder / f"{name}.png")


def play_scene(window: Any, scene: str, folder: Path) -> None:
    """Take the pictures of a scene."""
    window.resize(*WIDGETS["WINDOW_SIZE"])
    wait(SETTLE_MS)
    if scene.startswith("demo-"):
        play_demo(window, scene.removeprefix("demo-"), folder)
    elif scene == "themes":
        themes = [value for value, _ in WIDGETS["theme_choices"]()]
        show_themes(window, {f"theme-{t.replace(':', '-')}": t for t in themes}, folder)
    else:
        show_themes(
            window,
            {f"layout-{scene}-{t}": f"{PRESET}:{t}" for t in WIDGETS["SITE_THEMES"]},
            folder,
        )


def run_scene(scene: str, folder: Path) -> None:
    """Start the application of the current folder and play a scene in it."""
    script = Path("main.py").resolve()
    # The runtime looks for bin/ next to the script that was started.
    sys.argv = [str(script)]

    from PySide6.QtWidgets import QApplication

    from ezqt_app import EzApplication, EzQt_App

    def play(_app: EzApplication | None = None) -> int:
        windows = [w for w in QApplication.topLevelWidgets() if isinstance(w, EzQt_App)]
        expect("Windows", len(windows), 1)
        play_scene(windows[0], scene, folder)
        windows[0].close()
        return 0

    # The script stays unchanged: only its event loop is replaced.
    EzApplication.exec = play
    runpy.run_path(str(script), run_name="__main__")


# ///////////////////////////////////////////////////////////////
# CAPTURES
# ///////////////////////////////////////////////////////////////


def run(arguments: list[str], cwd: Path) -> str:
    """Run Python in the example project and return what it prints."""
    env = dict(
        os.environ,
        HOME=str(cwd),
        PYTHONIOENCODING="utf-8",
        # The Qt tools are next to this interpreter.
        PATH=os.pathsep.join(
            (str(Path(sys.executable).parent), os.environ.get("PATH", ""))
        ),
    )
    # A build machine has no display. Windows and macOS keep their own platform.
    if sys.platform == "linux":
        env.setdefault("QT_QPA_PLATFORM", "offscreen")
    result = subprocess.run(
        [sys.executable, *arguments],
        cwd=cwd,
        env=env,
        capture_output=True,
        encoding="utf-8",
        timeout=120,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(f"{arguments} failed:\n{result.stdout}{result.stderr}")
    return result.stdout


def clean(output: str) -> str:
    """Keep what does not depend on the machine."""
    lines = [
        line.rstrip() for line in re.sub(r"\x1b\[[\d;]*m", "", output).splitlines()
    ]
    # Fonts load in the order of the disk: sort each run of these lines.
    blocks = itertools.groupby(lines, key=lambda line: "Font loaded" in line)
    return "".join(
        f"{line}\n"
        for fonts, block in blocks
        for line in (sorted(block) if fonts else block)
    )


def set_default_theme(project: Path, theme: str) -> None:
    """Change the theme that the project starts with."""
    path = project / "bin" / "config" / "app.config.yaml"
    config = path.read_text(encoding="utf-8")
    changed, count = re.subn(
        rf'default: "{PRESET}:\w+"', f'default: "{PRESET}:{theme}"', config
    )
    expect("Themes in app.config.yaml", count, 1)
    path.write_text(changed, encoding="utf-8")


def capture_all(folder: Path = OUTPUT) -> str:
    """Save every picture and return the terminal session."""
    folder = folder.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    source = WIDGETS["DEMO_SCRIPT"].read_text(encoding="utf-8")
    launches = {}
    with tempfile.TemporaryDirectory() as temporary:
        project = Path(temporary) / "project"
        project.mkdir()
        cli = "from ezqt_app.cli.main import main; main()"
        initialised = run(["-c", cli, "init"], project)
        shutil.copytree(project / "bin", Path(temporary) / "bin")
        for scene in SCENES:
            # The application saves the theme it was closed with.
            shutil.rmtree(project / "bin")
            shutil.copytree(Path(temporary) / "bin", project / "bin")
            set_default_theme(project, "light" if scene == "demo-light" else "dark")
            builder = LAYOUTS.get(scene, "EzQt_App()")
            (project / "main.py").write_text(
                source.replace("EzQt_App().build()", f"{builder}.build()"),
                encoding="utf-8",
            )
            launches[scene] = run(
                [str(Path(__file__).resolve()), str(folder), "--scene", scene], project
            )
    # The dark demo runs on the configuration that init wrote.
    return (
        f"$ ezqt-app init\n{clean(initialised)}"
        f"$ python main.py\n{clean(launches['demo-dark'])}"
    )


# ///////////////////////////////////////////////////////////////
# MAIN
# ///////////////////////////////////////////////////////////////


def main() -> None:
    """Write the pictures and the terminal session."""
    parser = argparse.ArgumentParser(description="Capture the documented application.")
    parser.add_argument("folder", nargs="?", type=Path, default=OUTPUT)
    parser.add_argument("--scene", choices=SCENES, help=argparse.SUPPRESS)
    options = parser.parse_args()
    if options.scene:
        run_scene(options.scene, options.folder)
        return

    session = capture_all(options.folder)
    WIDGETS["DEMO_SESSION"].write_text(session, encoding="utf-8", newline="\n")
    print(session)
    for path in sorted(options.folder.glob("*.png")):
        print(f"{path.name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
