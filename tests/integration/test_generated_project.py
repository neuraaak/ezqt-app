"""Exercise the shipped project template against the real runtime."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration


def test_should_start_generated_project_offscreen(tmp_path: Path) -> None:
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", PYTHONIOENCODING="utf-8")
    # Qt tools are installed alongside this interpreter, even if the caller
    # invokes pytest by absolute path without activating the environment.
    scripts_dir = str(Path(sys.executable).parent)
    env["PATH"] = os.pathsep.join((scripts_dir, env.get("PATH", "")))
    assert shutil.which("pyside6-rcc", path=env["PATH"]), "PySide6 RCC is required"
    assert shutil.which("pyside6-lrelease", path=env["PATH"]), "Qt lrelease is required"
    initialized = subprocess.run(
        [sys.executable, "-c", "from ezqt_app.cli.main import main; main()", "init"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    assert initialized.returncode == 0, initialized.stdout + initialized.stderr
    assert (tmp_path / "main.py").is_file()
    assert (tmp_path / "bin/config/app.config.yaml").is_file()
    assert (tmp_path / "bin/resources_rc.py").is_file()

    # Keep the generated entry point unchanged. Observe the first event-loop
    # turn after it constructs and shows the real window, then exit cleanly.
    observer = textwrap.dedent("""\
        import runpy
        import traceback
        from pathlib import Path
        from unittest.mock import patch
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QApplication, QLabel
        from ezqt_app import EzApplication, EzQt_App

        real_exec = EzApplication.exec

        def observed_exec(self):
            def check_window():
                try:
                    windows = [w for w in QApplication.topLevelWidgets()
                               if isinstance(w, EzQt_App) and w.isVisible()]
                    assert len(windows) == 1, 'Expected one visible application window'
                    assert any(label.text() == 'Home'
                               for label in windows[0].findChildren(QLabel)), 'Template content missing'
                    print('GENERATED_PROJECT_STARTED', flush=True)
                    windows[0].close()
                    self.exit(0)
                except Exception:
                    traceback.print_exc()
                    self.exit(1)

            QTimer.singleShot(0, check_window)
            return real_exec()

        EzApplication.exec = observed_exec
        # Keep translation caches inside the temporary project.
        with patch('pathlib.Path.home', return_value=Path.cwd() / '.test-home'):
            runpy.run_path('main.py', run_name='__main__')
        """)
    started = subprocess.run(
        [sys.executable, "-c", observer],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )
    output = started.stdout + started.stderr
    assert started.returncode == 0, output
    assert "GENERATED_PROJECT_STARTED" in started.stdout, output
