"""Bounded translation admission, deduplication and shutdown contracts."""

import threading
from unittest.mock import MagicMock

import pytest

from ezqt_app.services.translation.auto_translator import AutoTranslator


@pytest.mark.parametrize("success", [False, True])
def test_should_bound_workers_and_reject_overflow(tmp_path, qt_application, success):
    translator = AutoTranslator(tmp_path, max_workers=2, max_pending=4)
    release = threading.Event()
    both_running = threading.Event()
    lock = threading.Lock()
    active = maximum = calls = 0

    def translate(*_args):
        nonlocal active, maximum, calls
        with lock:
            calls += 1
            active += 1
            maximum = max(maximum, active)
            if active == 2:
                both_running.set()
        assert release.wait(5)
        with lock:
            active -= 1
        return "translated" if success else None

    provider = MagicMock(name="offline")
    provider.name = "offline"
    provider.rate_limit_delay = 0
    provider.translate.side_effect = translate
    translator.providers = [provider]
    starts, errors, ready = [], [], []
    translator.translation_started.connect(lambda *args: starts.append(args))
    translator.translation_job_error.connect(lambda *args: errors.append(args))
    translator.translation_job_ready.connect(lambda *args: ready.append(args))
    try:
        for number in range(100):
            translator.translate(str(number), "en", "fr")
        assert both_running.wait(5)
        translator.translate("0", "en", "fr")
        assert len(starts) == 4
        assert len(errors) == 96
        release.set()
        translator._executor.shutdown(wait=True)
        qt_application.processEvents()
        assert maximum == 2
        assert calls == 4
        assert len(ready) == (4 if success else 0)
        assert len(errors) == (96 if success else 100)
        assert not translator._pending
    finally:
        release.set()
        translator.cleanup()


def test_should_cancel_queued_jobs_and_reject_after_shutdown(tmp_path, qt_application):
    translator = AutoTranslator(tmp_path, max_workers=1, max_pending=3)
    entered, release = threading.Event(), threading.Event()
    provider = MagicMock()
    provider.name = "offline"

    def translate(*_args):
        entered.set()
        assert release.wait(5)
        return "late"

    provider.translate.side_effect = translate
    translator.providers = [provider]
    errors, ready = [], []
    translator.translation_job_error.connect(lambda *args: errors.append(args))
    translator.translation_job_ready.connect(lambda *args: ready.append(args))
    try:
        translator.translate("running", "en", "fr")
        assert entered.wait(5)
        translator.translate("queued-1", "en", "fr")
        translator.translate("queued-2", "en", "fr")
        translator.cleanup()
        translator.translate("rejected", "en", "fr")
    finally:
        release.set()
        translator._executor.shutdown(wait=True)
    qt_application.processEvents()
    assert len(errors) == 4
    assert {args[0] for args in errors} == {
        "running",
        "queued-1",
        "queued-2",
        "rejected",
    }
    assert not ready
    assert provider.translate.call_count == 1
    assert not translator._pending
