"""Catalog batching, GUI responsiveness and shutdown regression tests."""

import threading
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import QThread, QTimer, Slot

from ezqt_app.services.translation._catalog_writer import CatalogWriter
from ezqt_app.services.translation.manager import TranslationManager
from ezqt_app.utils.qt_translation import compile_qm, write_ts_catalog


class ObservedManager(TranslationManager):
    @Slot(str, str)
    def _on_catalog_ready(self, language: str, qm_file: str) -> None:
        self.install_threads.append(QThread.currentThread())
        super()._on_catalog_ready(language, qm_file)


def test_should_batch_25_entries_and_keep_gui_responsive(tmp_path, qt_application):
    manager = ObservedManager()
    manager.install_threads = []
    manager.translations_dir = tmp_path
    manager.current_language = "fr"
    manager.auto_save_translations = True
    writer = CatalogWriter(batch_delay=60)
    entered, release = threading.Event(), threading.Event()
    work_threads = []

    def compile_in_worker(*args):
        work_threads.append(threading.get_ident())
        entered.set()
        assert release.wait(5)
        compile_qm(*args)

    with (
        patch(
            "ezqt_app.services.translation.manager.CatalogWriter", return_value=writer
        ),
        patch(
            "ezqt_app.services.translation._catalog_writer.write_ts_catalog",
            wraps=write_ts_catalog,
        ) as write,
        patch(
            "ezqt_app.services.translation._catalog_writer.compile_qm",
            side_effect=compile_in_worker,
        ) as compile_catalog,
    ):
        try:
            for i in range(25):
                manager._on_auto_translation_ready(f"word{i}", f"mot{i}", "en", "fr")
            assert manager.translate("word24") == "mot24"
            assert not writer.flush(timeout=0)
            assert entered.wait(5)
            ticks = []
            QTimer.singleShot(0, lambda: ticks.append(True))
            qt_application.processEvents()
            assert ticks == [True]
            assert not manager.install_threads
            release.set()
            assert writer.flush()
            qt_application.processEvents()
            assert write.call_count == 1
            assert compile_catalog.call_count == 1
            assert work_threads == [writer._thread.ident]
            assert work_threads[0] != threading.get_ident()
            assert manager.install_threads == [manager.thread()]
            assert manager.translator.translate("EzQt_App", "word24") == "mot24"
        finally:
            release.set()
            manager.cleanup()


def test_should_drain_updates_arriving_during_active_batch(tmp_path):
    writer = CatalogWriter(batch_delay=60)
    entered, release = threading.Event(), threading.Event()
    calls = []
    path = tmp_path / "fr.ts"

    def compile_blocked(*args):
        calls.append(threading.get_ident())
        entered.set()
        assert release.wait(5)
        compile_qm(*args)

    with patch(
        "ezqt_app.services.translation._catalog_writer.compile_qm",
        side_effect=compile_blocked,
    ):
        try:
            writer.submit("fr", path, "Hello", "first")
            writer.flush(timeout=0)
            assert entered.wait(5)
            writer.submit("fr", path, "Hello", "latest")
            writer.submit("de", tmp_path / "de.ts", "Hello", "Hallo")
            release.set()
            writer.close()
        finally:
            release.set()
            writer.close()
    assert len(calls) == 3
    assert len(set(calls)) == 1
    from PySide6.QtCore import QTranslator

    translator = QTranslator()
    assert translator.load(str(path.with_suffix(".qm")))
    assert translator.translate("EzQt_App", "Hello") == "latest"
    assert (tmp_path / "de.qm").exists()


def test_should_report_compiler_failure_without_replacing_active_translator(
    tmp_path, qt_application
):
    manager = TranslationManager()
    manager.current_language = "fr"
    manager.translations_dir = tmp_path
    original = manager.translator
    errors = []
    with patch(
        "ezqt_app.services.translation._catalog_writer.compile_qm",
        side_effect=RuntimeError("compiler failed"),
    ):
        manager._save_auto_translation_to_ts("Hello", "Bonjour")
        manager._catalog_writer.catalog_error.connect(lambda *args: errors.append(args))
        assert manager._catalog_writer.flush()
        qt_application.processEvents()
    assert errors == [("fr", "compiler failed")]
    assert manager.translator is original
    assert not list(Path(tmp_path).glob("*.qm"))
    manager.cleanup()
