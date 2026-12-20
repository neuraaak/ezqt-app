"""Coalesce catalog writes on one lazy background worker."""

from __future__ import annotations

import threading
import time
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from ...utils.qt_translation import compile_qm, write_ts_catalog


class CatalogWriter(QObject):
    """One worker, one active batch and a coalesced map of pending languages.

    The first queued entry sets a deadline; subsequent entries do not postpone
    it. Shutdown drains pending work before joining the worker. Only the owner
    (a GUI-thread manager) installs the resulting translators.
    """

    catalog_ready = Signal(str, str)
    catalog_error = Signal(str, str)

    def __init__(self, *, batch_delay: float = 0.1) -> None:
        super().__init__()
        self._delay = batch_delay
        self._condition = threading.Condition()
        self._pending: dict[tuple[str, Path], dict[str, str]] = {}
        self._deadline = 0.0
        self._active = False
        self._closed = False
        self._thread: threading.Thread | None = None

    def submit(self, language: str, path: Path, original: str, translated: str) -> None:
        """Merge an entry without scheduling an additional worker or future."""
        with self._condition:
            if self._closed:
                raise RuntimeError("Catalog writer is shut down")
            if not self._pending:
                self._deadline = time.monotonic() + self._delay
            self._pending.setdefault((language, path), {})[original] = translated
            if self._thread is None:
                self._thread = threading.Thread(
                    target=self._run, name="ez-catalog-writer", daemon=True
                )
                self._thread.start()
            self._condition.notify_all()

    def _run(self) -> None:
        while True:
            with self._condition:
                self._condition.wait_for(lambda: bool(self._pending) or self._closed)
                if not self._pending:
                    return
                remaining = self._deadline - time.monotonic()
                if remaining > 0 and not self._closed:
                    self._condition.wait(remaining)
                    continue
                batches, self._pending = self._pending, {}
                self._active = True
            try:
                for (language, path), translations in batches.items():
                    try:
                        write_ts_catalog(path, language, translations)
                        qm_path = path.with_suffix(".qm")
                        compile_qm(path, qm_path)
                        self.catalog_ready.emit(language, str(qm_path))
                    except Exception as error:
                        self.catalog_error.emit(language, str(error))
            finally:
                with self._condition:
                    self._active = False
                    self._condition.notify_all()

    def flush(self, timeout: float = 10) -> bool:
        """Wait for persistence outside normal GUI use (tests and CLI tools)."""
        with self._condition:
            self._deadline = 0
            self._condition.notify_all()
            return self._condition.wait_for(
                lambda: not self._pending and not self._active, timeout
            )

    def close(self) -> None:
        """Drain and join on application exit; compilation has a 30s timeout."""
        with self._condition:
            self._closed = True
            self._condition.notify_all()
        if self._thread is not None:
            self._thread.join()
