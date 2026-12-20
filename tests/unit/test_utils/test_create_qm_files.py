# ///////////////////////////////////////////////////////////////
# TESTS.UNIT.TEST_UTILS.TEST_CREATE_QM_FILES - .ts → .qm conversion tests
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""Unit tests for cli/create_qm_files.py — XML parsing and .qm binary writing."""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
from pathlib import Path

import pytest
from PySide6.QtCore import QTranslator

from ezqt_app.cli.commands._create_qm_files import (
    create_proper_qm_from_ts,
    create_qt_qm_file,
    extract_translations_from_ts,
)

# ///////////////////////////////////////////////////////////////
# FIXTURES
# ///////////////////////////////////////////////////////////////

MINIMAL_TS = """\
<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="fr_FR">
  <context>
    <name>MainWindow</name>
    <message>
      <source>Hello</source>
      <translation>Bonjour</translation>
    </message>
    <message>
      <source>World</source>
      <translation>Monde</translation>
    </message>
  </context>
</TS>
"""

EMPTY_CONTEXT_TS = """\
<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="fr_FR">
  <context>
    <name>X</name>
  </context>
</TS>
"""


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////


class TestExtractTranslationsFromTs:
    """Tests for extract_translations_from_ts()."""

    def test_should_return_translation_dict_when_ts_file_is_valid(
        self, tmp_path: Path
    ) -> None:
        ts_file = tmp_path / "test.ts"
        ts_file.write_text(MINIMAL_TS, encoding="utf-8")

        result = extract_translations_from_ts(ts_file)

        assert result == {"Hello": "Bonjour", "World": "Monde"}

    def test_should_raise_file_not_found_when_ts_file_is_missing(
        self, tmp_path: Path
    ) -> None:
        with pytest.raises(FileNotFoundError):
            extract_translations_from_ts(tmp_path / "does_not_exist.ts")

    def test_should_return_empty_dict_when_context_has_no_messages(
        self, tmp_path: Path
    ) -> None:
        ts_file = tmp_path / "empty.ts"
        ts_file.write_text(EMPTY_CONTEXT_TS, encoding="utf-8")

        result = extract_translations_from_ts(ts_file)

        assert result == {}

    def test_should_parse_all_messages_when_context_has_multiple_entries(
        self, tmp_path: Path
    ) -> None:
        ts = """\
<?xml version="1.0"?>
<TS><context><name>App</name>
  <message><source>A</source><translation>Alpha</translation></message>
  <message><source>B</source><translation>Beta</translation></message>
  <message><source>C</source><translation>Gamma</translation></message>
</context></TS>
"""
        ts_file = tmp_path / "multi.ts"
        ts_file.write_text(ts, encoding="utf-8")

        result = extract_translations_from_ts(ts_file)

        assert len(result) == 3
        assert result["A"] == "Alpha"
        assert result["C"] == "Gamma"


class TestCreateQtQmFile:
    """Tests for create_qt_qm_file()."""

    def test_should_create_output_file_when_qm_file_is_requested(
        self, tmp_path: Path
    ) -> None:
        qm_file = tmp_path / "out.qm"
        create_qt_qm_file(qm_file, {})
        assert qm_file.exists()

    @pytest.mark.parametrize(
        "translations", [{}, {"Héllo": "Wörld"}, {"A": "B", "C": "D"}]
    )
    def test_should_load_and_translate_with_qt(
        self, tmp_path, qt_application, translations
    ):
        qm_file = tmp_path / "out.qm"
        create_qt_qm_file(qm_file, translations)
        translator = QTranslator()
        assert translator.load(str(qm_file))
        for source, expected in translations.items():
            assert translator.translate("EzQt_App", source) == expected


class TestCreateProperQmFromTs:
    """Tests for create_proper_qm_from_ts()."""

    def test_should_return_true_and_create_file_when_ts_file_is_valid(
        self, tmp_path: Path
    ) -> None:
        ts_file = tmp_path / "test.ts"
        ts_file.write_text(MINIMAL_TS, encoding="utf-8")
        qm_file = tmp_path / "out.qm"

        result = create_proper_qm_from_ts(ts_file, qm_file)

        assert result is True
        assert qm_file.exists()

    def test_should_return_false_when_ts_file_is_missing(self, tmp_path: Path) -> None:
        result = create_proper_qm_from_ts(tmp_path / "missing.ts", tmp_path / "out.qm")
        assert result is False

    def test_should_contain_translations_when_qm_file_is_created(
        self, tmp_path: Path
    ) -> None:
        ts_file = tmp_path / "test.ts"
        ts_file.write_text(MINIMAL_TS, encoding="utf-8")
        qm_file = tmp_path / "out.qm"

        create_proper_qm_from_ts(ts_file, qm_file)

        translator = QTranslator()
        assert translator.load(str(qm_file))
        assert translator.translate("MainWindow", "Hello") == "Bonjour"
        assert translator.translate("MainWindow", "World") == "Monde"

    def test_should_preserve_existing_output_when_compilation_fails(self, tmp_path):
        ts_file = tmp_path / "broken.ts"
        ts_file.write_text("<TS><broken>")
        qm_file = tmp_path / "existing.qm"
        qm_file.write_bytes(b"previous catalog")
        assert not create_proper_qm_from_ts(ts_file, qm_file)
        assert qm_file.read_bytes() == b"previous catalog"


def test_should_report_failed_conversion_batch(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    from ezqt_app.cli.main import cli

    catalogs = tmp_path / "bin/translations"
    catalogs.mkdir(parents=True)
    (catalogs / "valid.ts").write_text(MINIMAL_TS)
    (catalogs / "broken.ts").write_text("<TS><broken>")
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(cli, ["convert"])
    assert result.exit_code == 1
    assert "Process completed!" not in result.output
    translator = QTranslator()
    assert translator.load(str(catalogs / "valid.qm"))
    assert not (catalogs / "broken.qm").exists()


@pytest.mark.parametrize(
    "failure", ["missing_tool", "compiler_error", "invalid_output"]
)
def test_should_fail_when_qt_compilation_is_unavailable_or_invalid(
    tmp_path, monkeypatch, failure
):
    import subprocess

    from ezqt_app.utils import qt_translation

    ts = tmp_path / "test.ts"
    ts.write_text(MINIMAL_TS)
    qm = tmp_path / "test.qm"
    if failure == "missing_tool":
        monkeypatch.setattr(qt_translation, "find_lrelease", lambda: None)
    elif failure == "compiler_error":

        def fail(*_args, **_kwargs):
            raise subprocess.CalledProcessError(1, "lrelease")

        monkeypatch.setattr(qt_translation.subprocess, "run", fail)
    else:
        monkeypatch.setattr(
            qt_translation.subprocess, "run", lambda *_args, **_kwargs: None
        )
    assert not create_proper_qm_from_ts(ts, qm)
    assert not qm.exists()
