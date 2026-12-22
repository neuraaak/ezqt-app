"""Check what the demo and the project generator of the docs show.

The committed fragments must match the sources, the generated projects must be
valid and start, and the pictures must show the application.
"""

from __future__ import annotations

import ast
import json
import re
import runpy
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml
from PySide6.QtGui import QImage

from ezqt_app.services.application.settings_loader import _RuntimeAppConfigSchema
from ezqt_app.services.config.config_service import ConfigService
from ezqt_app.services.ui.theme_service import ThemeService

ROOT = Path(__file__).resolve().parents[2]
WIDGETS = runpy.run_path(str(ROOT / ".scripts/dev/generate_docs_widgets.py"))
CAPTURES = runpy.run_path(str(ROOT / ".scripts/dev/capture_docs_app.py"))
TASKS: dict[str, dict[str, Any]] = {t["id"]: t for t in WIDGETS["build_tasks"]()}
HOSTILE = "C:\\new\\\"</script>${a}{page}: # -\n\x07\x7f\x85\u2028\ufeff'é😀"
CONFIG_NAME, SCRIPT_NAME = "bin/config/app.config.yaml", "main.py"


def _changes(field: dict[str, Any]) -> list[Any]:
    """List the values a reader can give to a field."""
    if "choices" in field:
        return [choice["value"] for choice in field["choices"]]
    return ["", "Text", HOSTILE]


CASES = [(task_id, {}) for task_id in TASKS] + [
    (task_id, {field["name"]: value})
    for task_id, task in TASKS.items()
    for field in task["fields"]
    for value in _changes(field)
]


def test_should_match_the_committed_fragments_when_regenerated() -> None:
    for path, expected in WIDGETS["render_all"]().items():
        assert path.read_text(encoding="utf-8") == expected, (
            f"{path.name} is out of date: run `uv run poe docs-widgets`"
        )


def test_should_offer_the_themes_of_the_runtime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The project of the tests has no theme file: read the shipped one.
    monkeypatch.setattr(
        ConfigService, "load_config", lambda _self, name: WIDGETS["read_config"](name)
    )
    offered = [(label, value) for value, label in WIDGETS["theme_choices"]()]

    assert offered == ThemeService.get_available_themes()


@pytest.mark.parametrize(("task_id", "answers"), CASES)
def test_should_pass_the_runtime_validation_when_a_project_is_generated(
    task_id: str, answers: dict[str, Any]
) -> None:
    files = WIDGETS["render_files"](TASKS[task_id], answers)
    config = yaml.safe_load(files[CONFIG_NAME])

    _RuntimeAppConfigSchema.model_validate(config, strict=True)
    assert ConfigService()._validate_config_payload("app", config)
    compile(files[SCRIPT_NAME], SCRIPT_NAME, "exec")
    values = {field["name"]: field["value"] for field in TASKS[task_id]["fields"]}
    values |= {name: value for name, value in answers.items() if value != ""}
    assert values.pop("page") in [
        node.value
        for node in _constants(files[SCRIPT_NAME])
        if isinstance(node.value, str)
    ]
    settings = config["settings_panel"]
    assert values.pop("theme") == settings["theme"]["default"]
    assert values.pop("language") == settings["language"]["default"]
    assert values.items() <= config["app"].items()


def _constants(source: str) -> list[Any]:
    """Return the literals of a script."""
    return [
        node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Constant)
    ]


@pytest.mark.slow
@pytest.mark.parametrize("task_id", TASKS)
def test_should_open_the_window_when_a_generated_project_starts(
    task_id: str, tmp_path: Path
) -> None:
    answers = {
        "name": "Stock",
        "app_width": 1024,
        "app_height": 640,
        "theme": "warm-dark:light",
        "language": "Français",
    }
    run = CAPTURES["run"]
    run(["-c", "from ezqt_app.cli.main import main; main()", "init"], tmp_path)
    for name, content in WIDGETS["render_files"](TASKS[task_id], answers).items():
        assert (tmp_path / name).is_file(), f"init no longer creates {name}"
        (tmp_path / name).write_text(content, encoding="utf-8")
    # A test must not call the online translation services.
    translation = tmp_path / "bin/config/translation.config.yaml"
    content = translation.read_text(encoding="utf-8")
    translation.write_text(
        content.replace(
            "auto_translation_enabled: true", "auto_translation_enabled: false"
        ),
        encoding="utf-8",
    )
    observer = """
import json, runpy
from PySide6.QtWidgets import QApplication
from ezqt_app import EzApplication, EzQt_App
from ezqt_app.services.settings import get_settings_service
from ezqt_app.services.translation import get_translation_service

def observe(_app):
    window, = [w for w in QApplication.topLevelWidgets() if isinstance(w, EzQt_App)]
    gui = get_settings_service().gui
    print("STATE", json.dumps({
        "title": window.windowTitle(),
        "size": [window.width(), window.height()],
        "theme": f"{gui.THEME_PRESET}:{gui.THEME}",
        "language": get_translation_service().get_current_language_code(),
        "menu": not window.ui.menu_container.isHidden(),
        "settings": not window.ui.header_container.settings_btn.isHidden(),
    }))
    return 0

EzApplication.exec = observe
runpy.run_path("main.py", run_name="__main__")
"""

    output = run(["-c", observer], tmp_path)

    state = json.loads(re.search(r"^STATE (.*)$", output, re.MULTILINE)[1])
    assert state == {
        "title": "Stock",
        "size": [1024, 640],
        "theme": "warm-dark:light",
        "language": "fr",
        "menu": task_id in ("full", "no-settings"),
        "settings": task_id in ("full", "no-menu"),
    }


@pytest.mark.skipif(shutil.which("node") is None, reason="requires Node.js")
def test_should_render_the_same_files_when_using_the_browser_script() -> None:
    script = ROOT / "docs/javascripts/project-generator.js"
    harness = """
        const { readFileSync } = require("node:fs");
        const { runInThisContext } = require("node:vm");
        globalThis.document$ = { subscribe() {} };
        runInThisContext(readFileSync(process.argv[1], "utf8"));
        const cases = JSON.parse(readFileSync(0, "utf8"));
        const rendered = cases.map(([task, answers]) => renderFiles(task, answers));
        process.stdout.write(JSON.stringify(rendered));
    """
    cases = [(TASKS[task_id], answers) for task_id, answers in CASES]

    result = subprocess.run(
        ["node", "-e", harness, str(script)],  # noqa: S607
        input=json.dumps(cases),
        capture_output=True,
        encoding="utf-8",
        check=True,
    )

    expected = [list(WIDGETS["render_files"](*case).values()) for case in cases]
    assert json.loads(result.stdout) == expected


@pytest.mark.slow
@pytest.mark.skipif(
    sys.platform != "linux", reason="the recorded session comes from Linux"
)
def test_should_capture_every_picture_and_the_recorded_session(tmp_path: Path) -> None:
    pages = [*(ROOT / "includes").glob("*.md"), *(ROOT / "docs/guides").glob("*.md")]
    text = "".join(page.read_text(encoding="utf-8") for page in pages)
    expected = set(re.findall(r"assets/window/([\w-]+\.png)", text))

    session = CAPTURES["capture_all"](tmp_path)

    recorded = WIDGETS["DEMO_SESSION"].read_text(encoding="utf-8")
    assert session == recorded, "run `uv run poe docs-captures`, then `docs-widgets`"
    pictures = {path.name: QImage(str(path)) for path in tmp_path.glob("*.png")}
    assert pictures.keys() == expected
    size = tuple(int(side * CAPTURES["SCALE"]) for side in WIDGETS["WINDOW_SIZE"])
    for name, image in pictures.items():
        assert (image.width(), image.height()) == size, name
    for theme in WIDGETS["SITE_THEMES"]:
        # Each step changes the window: run, menu, settings, theme.
        steps = [
            pictures[f"demo-{step}-{last}-{theme}.png"]
            for step, last in ((2, 0), (3, 5), (4, 5), (5, 0))
        ]
        assert all(a != b for a, b in zip(steps, steps[1:], strict=False))
    themes = [image for name, image in pictures.items() if name.startswith("theme-")]
    assert all(a != b for i, a in enumerate(themes) for b in themes[:i])
