# ///////////////////////////////////////////////////////////////
# TESTS.UNIT.TEST_SERVICES.TEST_FILE_SERVICE - FileService tests
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""Unit tests for services/application/file_service.py."""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from ezqt_app.domain.errors import (
    InvalidOverwritePolicyError,
    MissingPackageResourceError,
    ResourceCompilationError,
)
from ezqt_app.services.application.file_service import FileService


@pytest.fixture
def mocked_printer() -> MagicMock:
    """Return a mocked printer used by FileService."""
    with patch("ezqt_app.services.application.file_service.get_printer") as factory:
        printer = MagicMock()
        factory.return_value = printer
        yield printer


class TestFileServiceBasics:
    """Tests for constructor, policies and basic helpers."""

    def test_should_raise_error_for_invalid_overwrite_policy(self) -> None:
        with pytest.raises(InvalidOverwritePolicyError):
            FileService(overwrite_policy="invalid")

    def test_should_generate_fallback_error_code_for_unknown_key(
        self, mocked_printer
    ) -> None:
        service = FileService(base_path=Path("."), overwrite_policy="skip")
        assert service._error_code("My Custom Key") == "resources.my_custom_key"

    def test_should_skip_existing_file_when_policy_is_skip(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        target = tmp_path / "already.txt"
        target.write_text("x", encoding="utf-8")

        service = FileService(base_path=tmp_path, overwrite_policy="skip")
        assert service._should_write(target) is False
        mocked_printer.verbose_msg.assert_called()

    def test_should_write_existing_file_when_policy_is_force(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        target = tmp_path / "already.txt"
        target.write_text("x", encoding="utf-8")

        service = FileService(base_path=tmp_path, overwrite_policy="force")
        assert service._should_write(target) is True

    def test_should_skip_existing_file_when_policy_is_ask_and_no_context(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        target = tmp_path / "already.txt"
        target.write_text("x", encoding="utf-8")

        service = FileService(base_path=tmp_path, overwrite_policy="ask")
        assert service._should_write(target) is False

    @pytest.mark.parametrize("answer", [True, False])
    def test_should_prompt_when_policy_is_ask_and_cli_is_interactive(
        self, tmp_path: Path, mocked_printer, monkeypatch, answer: bool
    ) -> None:
        import typer

        from ezqt_app.services.application.file_service import INTERACTIVE_PROMPTS

        target = tmp_path / "already.txt"
        target.write_text("x", encoding="utf-8")
        monkeypatch.setattr(typer, "confirm", lambda *_args, **_kwargs: answer)

        service = FileService(base_path=tmp_path, overwrite_policy="ask")
        token = INTERACTIVE_PROMPTS.set(True)
        try:
            assert service._should_write(target) is answer
        finally:
            INTERACTIVE_PROMPTS.reset(token)


class TestFileServiceCopies:
    """Tests for YAML/QSS/TS copy workflows."""

    def test_should_copy_yaml_from_package(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        src = tmp_path / "src.yaml"
        src.write_text("app: {}", encoding="utf-8")

        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        target = service.make_yaml_from_package(src)

        assert target is not None
        assert target.exists()
        mocked_printer.action.assert_called()

    def test_should_copy_every_yaml_file_from_directory(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        config = tmp_path / "config"
        config.mkdir()
        for name in ("app.config.yaml", "theme.config.yaml"):
            (config / name).write_text("x: 1", encoding="utf-8")

        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        target = service.make_yaml_from_package(config)

        assert target == tmp_path / "bin" / "config"
        assert sorted(p.name for p in target.iterdir()) == [
            "app.config.yaml",
            "theme.config.yaml",
        ]

    def test_should_keep_existing_yaml_when_policy_is_skip(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        src = tmp_path / "app.config.yaml"
        src.write_text("new", encoding="utf-8")
        existing = tmp_path / "bin" / "config" / "app.config.yaml"
        existing.parent.mkdir(parents=True)
        existing.write_text("old", encoding="utf-8")

        service = FileService(
            base_path=tmp_path, bin_path=tmp_path / "bin", overwrite_policy="skip"
        )
        service.make_yaml_from_package(src)

        assert existing.read_text(encoding="utf-8") == "old"

    def test_should_raise_error_when_yaml_source_is_missing(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")

        with pytest.raises(MissingPackageResourceError):
            service.make_yaml_from_package(tmp_path / "missing.yaml")

    def test_should_copy_qss_files_from_directory(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        themes = tmp_path / "themes"
        themes.mkdir()
        (themes / "dark.qss").write_text("QWidget {}", encoding="utf-8")

        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        assert service.make_qss_from_package(themes) is True
        assert (tmp_path / "bin" / "themes" / "dark.qss").exists()

    def test_should_copy_translation_files_from_directory(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        translations = tmp_path / "translations"
        translations.mkdir()
        (translations / "ezqt_app_fr.ts").write_text("<TS/>", encoding="utf-8")

        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        assert service.make_translations_from_package(translations) is True
        assert (tmp_path / "bin" / "translations" / "ezqt_app_fr.ts").exists()


class TestFileServiceResources:
    """Tests for QRC/RC and generated python accessors."""

    def test_should_generate_qrc_from_bin_content(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        for folder in ("fonts", "images", "icons", "themes"):
            path = tmp_path / "bin" / folder
            path.mkdir(parents=True, exist_ok=True)
            (path / f"{folder}.txt").write_text("x", encoding="utf-8")

        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        assert service.make_qrc() is True

        qrc = tmp_path / "bin" / "resources.qrc"
        assert qrc.exists()
        content = qrc.read_text(encoding="utf-8")
        assert "fonts/fonts.txt" in content

    def test_should_escape_xml_special_characters_in_qrc(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        icons = tmp_path / "bin" / "icons"
        icons.mkdir(parents=True)
        (icons / "a&b.png").write_bytes(b"x")

        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        service.make_qrc()

        content = (tmp_path / "bin" / "resources.qrc").read_text(encoding="utf-8")
        assert "<file>icons/a&amp;b.png</file>" in content

    @staticmethod
    def _build_fake_assets(bin_path: Path) -> FileService:
        """Write one icon and the files a successful build produces."""
        icons = bin_path / "icons"
        icons.mkdir(parents=True)
        (icons / "home.png").write_bytes(b"x")
        service = FileService(base_path=bin_path.parent, bin_path=bin_path)
        service.make_qrc()
        for name in ("resources_rc.py", "app_icons.py", "app_images.py"):
            (bin_path / name).write_text("", encoding="utf-8")
        return service

    def test_should_report_assets_stale_when_never_built(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        assert service.assets_are_stale() is True

    def test_should_report_assets_up_to_date_after_build(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        service = self._build_fake_assets(tmp_path / "bin")
        assert service.assets_are_stale() is False

    def test_should_report_assets_stale_when_source_is_added(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        service = self._build_fake_assets(tmp_path / "bin")
        (tmp_path / "bin" / "images").mkdir()
        (tmp_path / "bin" / "images" / "logo.png").write_bytes(b"x")
        assert service.assets_are_stale() is True

    def test_should_report_assets_stale_when_source_is_removed(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        service = self._build_fake_assets(tmp_path / "bin")
        (tmp_path / "bin" / "icons" / "home.png").unlink()
        assert service.assets_are_stale() is True

    def test_should_report_assets_stale_when_source_is_modified(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        import os

        service = self._build_fake_assets(tmp_path / "bin")
        icon = tmp_path / "bin" / "icons" / "home.png"
        built_at = (tmp_path / "bin" / "resources_rc.py").stat().st_mtime
        os.utime(icon, (built_at + 10, built_at + 10))
        assert service.assets_are_stale() is True

    def test_should_change_snapshot_when_source_changes(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        service = self._build_fake_assets(tmp_path / "bin")
        before = service.source_snapshot()
        (tmp_path / "bin" / "icons" / "home.png").write_bytes(b"longer")
        assert service.source_snapshot() != before

    def test_should_warn_when_make_rc_py_called_without_qrc(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")

        service.make_rc_py()

        mocked_printer.warning.assert_called_once()

    def test_should_raise_resource_error_when_rcc_returns_called_process_error(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        service._qrc_file = str(tmp_path / "bin" / "resources.qrc")

        import subprocess

        with (
            patch(
                "ezqt_app.services.application.file_service.subprocess.run",
                side_effect=subprocess.CalledProcessError(
                    1,
                    ["pyside6-rcc"],
                    output=b"stdout",
                    stderr=b"stderr",
                ),
            ),
            pytest.raises(ResourceCompilationError) as exc_info,
        ):
            service.make_rc_py()

        assert exc_info.value.code == "resources.qrc_compilation_failed"

    def test_should_raise_resource_error_when_rcc_tool_is_missing(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        service._qrc_file = str(tmp_path / "bin" / "resources.qrc")

        with (
            patch(
                "ezqt_app.services.application.file_service.subprocess.run",
                side_effect=FileNotFoundError(),
            ),
            pytest.raises(ResourceCompilationError),
        ):
            service.make_rc_py()

    def test_should_call_qrc_result_on_successful_compilation(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        service._qrc_file = str(tmp_path / "bin" / "resources.qrc")

        with patch("ezqt_app.services.application.file_service.subprocess.run"):
            service.make_rc_py()

        mocked_printer.qrc_compilation_result.assert_called_once_with(True)

    def test_should_generate_app_icons_and_images_python_modules(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        icons = tmp_path / "bin" / "icons" / "status"
        images = tmp_path / "bin" / "images"
        icons.mkdir(parents=True, exist_ok=True)
        images.mkdir(parents=True, exist_ok=True)

        (icons / "ok-icon.png").write_bytes(b"img")
        (images / "hero photo.jpg").write_bytes(b"img")

        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        service.make_app_icons_py()

        app_icons = (tmp_path / "bin" / "app_icons.py").read_text(encoding="utf-8")
        app_images = (tmp_path / "bin" / "app_images.py").read_text(encoding="utf-8")

        assert "status_ok_icon" in app_icons
        assert "hero_photo" in app_images

    @pytest.mark.parametrize(
        ("files", "expected"),
        [
            (["4k.png"], ["_4k"]),
            (["class.png"], ["class_"]),
            (["café (1).png"], ["café__1_"]),
            (["icon.png", "icon.svg"], ["icon", "icon_svg"]),
            (["a-b.png", "a_b.png", "a b.png"], ["a_b", "a_b_png", "a_b_2"]),
        ],
    )
    def test_should_generate_valid_unique_attribute_names(
        self, files: list[str], expected: list[str], tmp_path: Path, mocked_printer
    ) -> None:
        icons = tmp_path / "bin" / "icons"
        icons.mkdir(parents=True)
        for name in files:
            (icons / name).write_bytes(b"img")

        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        service.make_app_icons_py()

        namespace: dict[str, object] = {}
        source = (tmp_path / "bin" / "app_icons.py").read_text(encoding="utf-8")
        exec(compile(source, "app_icons.py", "exec"), namespace)  # noqa: S102
        attrs = [n for n in vars(namespace["AppIcons"]) if not n.startswith("__")]
        assert sorted(attrs) == sorted(expected)

    @pytest.mark.skipif(
        sys.platform == "win32", reason="Windows forbids quotes in file names"
    )
    def test_should_quote_resource_paths_safely(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        icons = tmp_path / "bin" / "icons"
        icons.mkdir(parents=True)
        (icons / 'say "hi".png').write_bytes(b"img")

        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        service.make_app_icons_py()

        namespace: dict[str, object] = {}
        source = (tmp_path / "bin" / "app_icons.py").read_text(encoding="utf-8")
        exec(compile(source, "app_icons.py", "exec"), namespace)  # noqa: S102
        assert namespace["AppIcons"].say__hi_ == ':/icons/say "hi".png'  # type: ignore[attr-defined]

    def test_should_build_stale_assets(self, tmp_path: Path, mocked_printer) -> None:
        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        with (
            patch.object(service, "assets_are_stale", return_value=True),
            patch.object(service, "make_qrc") as make_qrc,
            patch.object(service, "make_rc_py") as make_rc_py,
            patch.object(service, "make_app_icons_py") as make_icons,
        ):
            assert service.build_assets() is True

        make_qrc.assert_called_once()
        make_rc_py.assert_called_once()
        make_icons.assert_called_once()

    @pytest.mark.parametrize(("force", "rebuilt"), [(False, False), (True, True)])
    def test_should_rebuild_up_to_date_assets_only_when_forced(
        self, force: bool, rebuilt: bool, tmp_path: Path, mocked_printer
    ) -> None:
        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        with (
            patch.object(service, "assets_are_stale", return_value=False),
            patch.object(service, "make_qrc"),
            patch.object(service, "make_rc_py") as make_rc_py,
            patch.object(service, "make_app_icons_py"),
        ):
            assert service.build_assets(force=force) is rebuilt

        assert make_rc_py.called is rebuilt

    def test_should_build_accessors_when_generating_all_assets(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        with (
            patch.object(service, "make_yaml_from_package"),
            patch.object(service, "make_qss_from_package"),
            patch.object(service, "make_translations_from_package"),
            patch.object(service, "build_assets") as build,
        ):
            assert service.generate_all_assets() is True

        build.assert_called_once_with()

    def test_should_generate_main_file_from_template(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        template = tmp_path / "main.py.template"
        template.write_text("print('hello')", encoding="utf-8")

        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        service.make_main_from_template(template)

        assert (tmp_path / "main.py").exists()

    def test_should_expose_accessor_values(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        service = FileService(base_path=tmp_path, bin_path=tmp_path / "bin")
        service._qrc_file = "abc.qrc"

        assert service.get_bin_path() == tmp_path / "bin"
        assert service.get_qrc_file() == "abc.qrc"


class TestFileServiceEmbeddedIcons:
    """Tests for the icons.embed step of build_assets()."""

    @staticmethod
    def _configure(bin_path: Path, embed: str) -> None:
        config_dir = bin_path / "config"
        config_dir.mkdir(parents=True, exist_ok=True)
        (config_dir / "app.config.yaml").write_text(
            f"icons:\n  embed: {embed}\n", encoding="utf-8"
        )

    def test_should_embed_listed_icons(self, tmp_path: Path, mocked_printer) -> None:
        import json

        bin_path = tmp_path / "bin"
        self._configure(bin_path, '["lucide:house", "lucide:house", "lucide:x"]')
        FileService(base_path=tmp_path, bin_path=bin_path).make_embedded_iconsets()

        embedded = json.loads((bin_path / "app_iconsets.json").read_text())
        assert sorted(embedded["lucide"]["icons"]) == ["house", "x"]
        assert embedded["lucide"]["icons"]["house"]["width"] == 24
        mocked_printer.action.assert_called_once()

    def test_should_not_rewrite_unchanged_file(
        self, tmp_path: Path, mocked_printer
    ) -> None:
        bin_path = tmp_path / "bin"
        self._configure(bin_path, '["lucide:house"]')
        service = FileService(base_path=tmp_path, bin_path=bin_path)
        service.make_embedded_iconsets()
        service.make_embedded_iconsets()
        assert mocked_printer.action.call_count == 1

    @pytest.mark.parametrize("embed", ["[]", "null"])
    def test_should_remove_file_when_list_is_empty(
        self, embed: str, tmp_path: Path, mocked_printer
    ) -> None:
        bin_path = tmp_path / "bin"
        self._configure(bin_path, embed)
        (bin_path / "app_iconsets.json").write_text("{}", encoding="utf-8")
        FileService(base_path=tmp_path, bin_path=bin_path).make_embedded_iconsets()
        assert not (bin_path / "app_iconsets.json").exists()

    def test_should_ignore_missing_config(self, tmp_path: Path, mocked_printer) -> None:
        bin_path = tmp_path / "bin"
        FileService(base_path=tmp_path, bin_path=bin_path).make_embedded_iconsets()
        assert not (bin_path / "app_iconsets.json").exists()

    @pytest.mark.parametrize("name", ["lucide:no-such-icon", "nope:house", "house"])
    def test_should_fail_on_unknown_icon(
        self, name: str, tmp_path: Path, mocked_printer
    ) -> None:
        bin_path = tmp_path / "bin"
        self._configure(bin_path, f'["{name}"]')
        with pytest.raises(ResourceCompilationError) as error:
            FileService(base_path=tmp_path, bin_path=bin_path).make_embedded_iconsets()
        assert error.value.code == "resources.unknown_icon"
