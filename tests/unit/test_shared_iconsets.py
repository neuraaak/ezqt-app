# ///////////////////////////////////////////////////////////////
# TESTS.UNIT.TEST_SHARED_ICONSETS - Icon set lookup tests
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""Unit tests for shared/resources/iconsets.py."""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library imports
import json
from pathlib import Path

# Third-party imports
import pytest
from PySide6.QtCore import QSize
from PySide6.QtGui import QColor, QIcon

# Local imports
from ezqt_app.shared.resources import iconsets
from ezqt_app.shared.resources.iconsets import (
    IconNotFoundError,
    find_icon,
    get_icon,
    icon_svg,
    is_icon_name,
    split_icon_name,
)


@pytest.fixture
def bin_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the icon lookup at an empty bin/ directory."""
    monkeypatch.setattr(iconsets, "get_bin_path", lambda: tmp_path)
    return tmp_path


def _write_set(bin_path: Path, prefix: str, icons: dict, **extra: object) -> None:
    folder = bin_path / iconsets.ICONSETS_DIR
    folder.mkdir(exist_ok=True)
    data = {"prefix": prefix, "icons": icons, "width": 24, "height": 24, **extra}
    (folder / f"{prefix}.json").write_text(json.dumps(data), encoding="utf-8")


class TestIconNames:
    @pytest.mark.parametrize(
        ("name", "expected"),
        [
            ("lucide:house", ("lucide", "house")),
            ("material-symbols:home-outline", ("material-symbols", "home-outline")),
        ],
    )
    def test_should_split_valid_names(self, name: str, expected: tuple) -> None:
        assert split_icon_name(name) == expected

    @pytest.mark.parametrize(
        "value",
        ["house", "lucide:", ":house", "Lucide:house", "C:/icons/a.png", "a:b.svg"],
    )
    def test_should_reject_paths_and_invalid_names(self, value: str) -> None:
        assert not is_icon_name(value)
        with pytest.raises(ValueError, match="Invalid icon name"):
            split_icon_name(value)

    def test_should_reject_non_strings(self) -> None:
        assert not is_icon_name(None)
        assert not is_icon_name(QIcon())


class TestFindIcon:
    def test_should_find_bundled_lucide_icon(self, bin_path: Path) -> None:  # noqa: ARG002
        body, width, height = find_icon("lucide:house")
        assert "currentColor" in body
        assert (width, height) == (24, 24)

    def test_should_follow_aliases(self, bin_path: Path) -> None:
        _write_set(
            bin_path,
            "demo",
            {"square": {"body": "<rect/>", "width": 16}},
            aliases={"box": {"parent": "square"}},
        )
        assert find_icon("demo:box") == ("<rect/>", 16, 24)

    def test_should_prefer_embedded_icons(self, bin_path: Path) -> None:
        _write_set(bin_path, "demo", {"square": {"body": "<rect/>"}})
        embedded = {"demo": {"icons": {"square": {"body": "<circle/>"}}}}
        (bin_path / iconsets.EMBEDDED_ICONS_FILE).write_text(
            json.dumps(embedded), encoding="utf-8"
        )
        assert find_icon("demo:square")[0] == "<circle/>"
        assert find_icon("demo:square", include_embedded=False)[0] == "<rect/>"

    def test_should_fall_back_when_embedded_set_lacks_icon(
        self, bin_path: Path
    ) -> None:
        (bin_path / iconsets.EMBEDDED_ICONS_FILE).write_text(
            json.dumps({"lucide": {"icons": {}}}), encoding="utf-8"
        )
        assert find_icon("lucide:house")[1] == 24

    def test_should_reload_a_changed_set(self, bin_path: Path) -> None:
        _write_set(bin_path, "demo", {"a": {"body": "<rect/>"}})
        assert find_icon("demo:a")[0] == "<rect/>"
        _write_set(bin_path, "demo", {"a": {"body": "<circle/>"}})
        path = bin_path / iconsets.ICONSETS_DIR / "demo.json"
        stat = path.stat()
        import os

        os.utime(path, (stat.st_atime, stat.st_mtime + 5))
        assert find_icon("demo:a")[0] == "<circle/>"

    def test_should_report_missing_set(self, bin_path: Path) -> None:  # noqa: ARG002
        with pytest.raises(IconNotFoundError, match="icons add nope"):
            find_icon("nope:house")

    def test_should_report_missing_icon(self, bin_path: Path) -> None:  # noqa: ARG002
        with pytest.raises(IconNotFoundError, match="does not exist"):
            find_icon("lucide:no-such-icon")


class TestRendering:
    def test_should_replace_current_color(self, bin_path: Path) -> None:  # noqa: ARG002
        svg = icon_svg("lucide:house", "#ff0000").decode()
        assert "currentColor" not in svg
        assert 'stroke="#ff0000"' in svg
        assert 'viewBox="0 0 24 24"' in svg

    def test_should_keep_current_color_without_color(
        self,
        bin_path: Path,  # noqa: ARG002
    ) -> None:
        assert b"currentColor" in icon_svg("lucide:house")

    def test_should_render_icon_in_color(
        self,
        qt_application,  # noqa: ARG002
        bin_path: Path,
    ) -> None:
        _write_set(
            bin_path,
            "demo",
            {"block": {"body": '<rect width="24" height="24" fill="currentColor"/>'}},
        )
        icon = get_icon("demo:block", QColor("#00ff00"))
        assert not icon.isNull()
        assert icon.availableSizes() == [QSize(64, 64)]
        image = icon.pixmap(QSize(32, 32)).toImage()
        assert image.size() == QSize(32, 32)
        assert image.pixelColor(16, 16).name() == "#00ff00"

    def test_should_render_disabled_icon_translucent(
        self,
        qt_application,  # noqa: ARG002
        bin_path: Path,
    ) -> None:
        _write_set(
            bin_path,
            "demo",
            {"block": {"body": '<rect width="24" height="24" fill="currentColor"/>'}},
        )
        icon = get_icon("demo:block", "#000000")
        image = icon.pixmap(QSize(16, 16), QIcon.Mode.Disabled).toImage()
        assert 0 < image.pixelColor(8, 8).alpha() < 255
