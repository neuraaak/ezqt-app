"""Exercise the local validators with valid and invalid files."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    ("hook", "content", "returncode"),
    [
        ("check_toml.py", '[project]\nname = "demo"\n', 0),
        ("check_toml.py", "[project", 1),
        ("check_yaml.py", "formatter: !!python/name:builtins.str\n", 0),
        ("check_yaml.py", "items: [", 1),
        ("check_merge_conflict.py", "ordinary text\n", 0),
        ("check_merge_conflict.py", "<<<<<<< HEAD\nconflict\n", 1),
    ],
)
def test_local_hook(hook: str, content: str, returncode: int, tmp_path: Path) -> None:
    path = tmp_path / "input"
    path.write_text(content, encoding="utf-8")
    script = Path(__file__).resolve().parents[2] / ".scripts" / "dev" / hook
    result = subprocess.run([sys.executable, str(script), str(path)], check=False)
    assert result.returncode == returncode


def test_yaml_does_not_execute_constructors(tmp_path: Path) -> None:
    marker = tmp_path / "executed"
    path = tmp_path / "unsafe.yml"
    path.write_text(
        f'!!python/object/apply:builtins.open ["{marker.as_posix()}", "w"]',
        encoding="utf-8",
    )
    script = Path(__file__).resolve().parents[2] / ".scripts/dev/check_yaml.py"
    subprocess.run([sys.executable, str(script), str(path)], check=True)
    assert not marker.exists()
