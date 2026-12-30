"""Exercise release gates and artifact checks without contacting a remote."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github/workflows"


def _step(workflow: str, name: str) -> str:
    data = yaml.safe_load((WORKFLOWS / workflow).read_text(encoding="utf-8"))
    return next(
        step["run"]
        for job in data["jobs"].values()
        for step in job.get("steps", [])
        if step.get("name") == name
    )


@pytest.mark.parametrize(
    ("ref", "tag_exists", "action"),
    [
        ("refs/heads/main", False, "create"),
        ("refs/heads/main", True, "skip"),
        ("refs/heads/patch", False, "preview"),
        ("refs/heads/patch", True, "preview"),
    ],
)
def test_tag_gate(ref: str, tag_exists: bool, action: str, tmp_path: Path) -> None:
    script = _step("02-tag-sync.yml", "Determine tag action")
    script = script.replace("${{ steps.version.outputs.version }}", "1.2.3").replace(
        "${{ github.ref }}", ref
    )
    # Model git's tag lookup status; the real gate must never perform a push.
    script = f"git() {{ return {0 if tag_exists else 1}; }}\n" + script
    git = shutil.which("git")
    assert git
    bash = (
        str(Path(git).resolve().parents[1] / "bin/bash.exe")
        if sys.platform == "win32"
        else shutil.which("bash")
    )
    assert bash
    output = tmp_path / "output"
    result = subprocess.run(
        [bash, "-e", "-c", script],
        env={**os.environ, "GITHUB_OUTPUT": output.as_posix()},
        cwd=tmp_path,
        check=False,
        capture_output=True,
    )
    assert result.returncode == 0, result.stderr
    assert f"tag_action={action}" in output.read_text(encoding="utf-8")


@pytest.mark.parametrize("complete", [True, False])
def test_publish_checks_wheel_contents(complete: bool, tmp_path: Path) -> None:
    dist = tmp_path / "dist"
    dist.mkdir()
    with zipfile.ZipFile(dist / "package.whl", "w") as archive:
        archive.writestr("ezqt_app/__init__.py", "")
        if complete:
            for name in (
                "py.typed",
                "resources/fonts/LICENSE-DejaVu.txt",
                "resources/fonts/README.md",
                "resources/fonts/DejaVuSans.ttf",
                "resources/fonts/DejaVuSans-Bold.ttf",
                "resources/fonts/DejaVuSans-Oblique.ttf",
                "resources/fonts/DejaVuSans-BoldOblique.ttf",
                "resources/base_resources_rc.py",
                "resources/config/app.config.yaml",
                "resources/themes/global.qss",
                "resources/templates/main.py.template",
            ):
                archive.writestr(f"ezqt_app/{name}", "")
    step = _step("03-publish.yml", "Verify package contents")
    script = step.split("python - <<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
    result = subprocess.run(
        [sys.executable, "-c", script], cwd=tmp_path, check=False, capture_output=True
    )
    assert result.returncode == (0 if complete else 1), result.stderr


@pytest.mark.parametrize("tag_kind", ["lightweight", "annotated", "missing"])
@pytest.mark.parametrize("matching", [True, False])
def test_publish_requires_checkout_at_release_tag(tmp_path, tag_kind, matching):
    git_executable = shutil.which("git")
    assert git_executable
    bash = (
        str(Path(git_executable).resolve().parents[1] / "bin/bash.exe")
        if sys.platform == "win32"
        else shutil.which("bash")
    )
    assert bash
    source = tmp_path / "source"
    source.mkdir()

    def git(*args, cwd=source):
        return subprocess.run(
            [git_executable, *args], cwd=cwd, check=True, capture_output=True, text=True
        )

    git("init")
    git("config", "user.name", "Release test")
    git("config", "user.email", "test@example.com")
    git("commit", "--allow-empty", "-m", "release")
    if tag_kind == "annotated":
        git("tag", "-a", "v1.2.3", "-m", "release")
    elif tag_kind == "lightweight":
        git("tag", "v1.2.3")
    if not matching:
        git("commit", "--allow-empty", "-m", "unreleased")
    checkout = tmp_path / "checkout"
    git("clone", str(source), str(checkout))
    result = subprocess.run(
        [bash, "-e", "-c", _step("03-publish.yml", "Verify release tag commit")],
        cwd=checkout,
        env={**os.environ, "RELEASE_VERSION": "1.2.3", "BUILD_REF": "refs/tags/v1.2.3"},
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == (0 if matching and tag_kind != "missing" else 1), (
        result.stderr
    )


def test_publish_checks_tag_before_building_for_every_create_run():
    workflow = yaml.safe_load(
        (WORKFLOWS / "03-publish.yml").read_text(encoding="utf-8")
    )
    steps = workflow["jobs"]["validate"]["steps"]
    gate = next(
        step for step in steps if step.get("name") == "Verify release tag commit"
    )
    assert gate["if"] == "inputs.tag_action == 'create'"
    assert steps.index(gate) < next(
        i for i, step in enumerate(steps) if step.get("name") == "Build package"
    )


def test_ci_covers_every_python_on_every_desktop_platform():
    gate = yaml.safe_load((WORKFLOWS / "01-ci.yml").read_text(encoding="utf-8"))
    macos = yaml.safe_load((WORKFLOWS / "06-macos.yml").read_text(encoding="utf-8"))
    jobs = gate["jobs"]
    assert jobs["test"]["strategy"]["matrix"]["os"] == ["ubuntu-24.04", "windows-2025"]
    assert macos["jobs"]["test"]["strategy"]["matrix"]["os"] == ["macos-15"]
    for job in (jobs["test"], macos["jobs"]["test"]):
        assert job["strategy"]["matrix"]["python"] == ["3.13", "3.14", "3.15"]
        assert job["env"]["QT_QPA_PLATFORM"] == "offscreen"


def test_ci_result_requires_every_blocking_job():
    jobs = yaml.safe_load((WORKFLOWS / "01-ci.yml").read_text(encoding="utf-8"))["jobs"]
    assert jobs["result"]["if"] == "always()"
    assert set(jobs["result"]["needs"]) == set(jobs) - {"install-deps", "result"}


def test_publish_dispatch_owns_docs_and_attestations():
    orchestrator = yaml.safe_load(
        (WORKFLOWS / "02-tag-sync.yml").read_text(encoding="utf-8")
    )
    publisher = yaml.safe_load(
        (WORKFLOWS / "03-publish.yml").read_text(encoding="utf-8")
    )
    dispatch = orchestrator["jobs"]["publish"]
    assert dispatch["permissions"] == {"actions": "write"}
    assert '--ref "$TARGET_REF"' in dispatch["steps"][0]["run"]
    assert (
        orchestrator["jobs"]["docs"]["if"]
        == "needs.tag-sync.outputs.tag_action == 'skip'"
    )
    assert "workflow_call" not in publisher.get("on", publisher.get(True, {}))
    steps = publisher["jobs"]["publish"]["steps"]
    upload = next(step for step in steps if step.get("name") == "Publish (OIDC)")
    assert upload["with"]["attestations"] is True
    assert publisher["jobs"]["docs"]["needs"] == ["validate", "publish"]
