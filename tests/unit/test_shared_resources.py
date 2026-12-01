# ///////////////////////////////////////////////////////////////
# TESTS.UNIT.TEST_SHARED_RESOURCES - Shared resources tests
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""Unit tests for shared/resources/__init__.py."""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from ezqt_app.shared import resources


@pytest.fixture(autouse=True)
def reset_runtime_accessors() -> Iterator[None]:
    """Give every test unloaded AppIcons/AppImages accessors."""
    for accessor in (resources.AppIcons, resources.AppImages):
        accessor._target = None
    resources._runtime_loaded = False
    yield
    for accessor in (resources.AppIcons, resources.AppImages):
        accessor._target = None
    resources._runtime_loaded = False


def _write_runtime_files(bin_path: Path) -> None:
    (bin_path / "resources_rc.py").write_text("# rc\n", encoding="utf-8")
    (bin_path / "app_icons.py").write_text(
        "class AppIcons:\n    check: str = ':/icons/check.png'\n",
        encoding="utf-8",
    )
    (bin_path / "app_images.py").write_text(
        "class AppImages:\n    hero: str = ':/images/hero.png'\n",
        encoding="utf-8",
    )


class TestRuntimeResourceLoading:
    """Tests for runtime module loading helpers."""

    def test_should_return_none_when_runtime_module_file_is_missing(
        self, tmp_path: Path
    ) -> None:
        mod = resources._load_module_from_file(
            "ezqt_app._missing_runtime", tmp_path / "x.py"
        )
        assert mod is None

    def test_should_load_module_from_file_when_python_file_is_valid(
        self, tmp_path: Path
    ) -> None:
        runtime_file = tmp_path / "runtime_mod.py"
        runtime_file.write_text("VALUE = 7\n", encoding="utf-8")

        module_name = "ezqt_app._runtime_test_valid"
        mod = resources._load_module_from_file(module_name, runtime_file)

        assert mod is not None
        assert mod.VALUE == 7
        assert module_name in sys.modules

    def test_should_return_none_when_runtime_module_exec_fails(
        self, tmp_path: Path
    ) -> None:
        bad_file = tmp_path / "bad_mod.py"
        bad_file.write_text("raise RuntimeError('broken')\n", encoding="utf-8")

        mod = resources._load_module_from_file("ezqt_app._runtime_bad", bad_file)

        assert mod is None

    def test_should_load_runtime_icons_and_images_when_files_exist(
        self, tmp_path: Path, monkeypatch
    ) -> None:
        (tmp_path / "resources_rc.py").write_text("# rc\n", encoding="utf-8")
        (tmp_path / "app_icons.py").write_text(
            "class AppIcons:\n    check: str = ':/icons/check.png'\n",
            encoding="utf-8",
        )
        (tmp_path / "app_images.py").write_text(
            "class AppImages:\n    hero: str = ':/images/hero.png'\n",
            encoding="utf-8",
        )

        monkeypatch.setattr(resources, "get_bin_path", lambda: tmp_path)

        resources.load_runtime_rc()

        assert resources.AppIcons is not None
        assert resources.AppImages is not None
        assert resources.AppIcons.check == ":/icons/check.png"
        assert resources.AppImages.hero == ":/images/hero.png"


class TestRuntimeAccessors:
    """Tests for the lazily resolved AppIcons/AppImages accessors."""

    def test_should_resolve_accessor_imported_before_files_exist(
        self, tmp_path: Path, monkeypatch
    ) -> None:
        monkeypatch.setattr(resources, "get_bin_path", lambda: tmp_path)
        from ezqt_app.shared.resources import AppIcons

        # Files are generated after the import, as on a first run.
        _write_runtime_files(tmp_path)

        assert AppIcons.check == ":/icons/check.png"
        assert "check" in dir(AppIcons)

    def test_should_point_to_build_assets_when_files_are_missing(
        self, tmp_path: Path, monkeypatch
    ) -> None:
        monkeypatch.setattr(resources, "get_bin_path", lambda: tmp_path)

        with pytest.raises(AttributeError, match="ezqt-app build-assets"):
            _ = resources.AppIcons.check

    def test_should_pick_up_rebuilt_files_on_reload(
        self, tmp_path: Path, monkeypatch
    ) -> None:
        monkeypatch.setattr(resources, "get_bin_path", lambda: tmp_path)
        _write_runtime_files(tmp_path)
        assert resources.AppIcons.check == ":/icons/check.png"

        (tmp_path / "app_icons.py").write_text(
            "class AppIcons:\n    other: str = ':/icons/other.png'\n",
            encoding="utf-8",
        )
        resources.load_runtime_rc()

        assert resources.AppIcons.other == ":/icons/other.png"
