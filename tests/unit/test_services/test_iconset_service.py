# ///////////////////////////////////////////////////////////////
# TESTS.UNIT.TEST_SERVICES.TEST_ICONSET_SERVICE - Icon set download tests
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""Unit tests for IconSetService, with the npm registry mocked."""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library imports
import base64
import hashlib
import io
import json
import tarfile
from pathlib import Path
from typing import Any

# Third-party imports
import pytest
import requests

# Local imports
from ezqt_app.domain.errors import IconSetDownloadError
from ezqt_app.services.application import iconset_service
from ezqt_app.services.application.iconset_service import IconSetService

TARBALL_URL = "https://registry.npmjs.org/@iconify-json/demo/-/demo-1.0.0.tgz"


def _tarball(files: dict[str, Any]) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for name, content in files.items():
            data = json.dumps(content).encode()
            info = tarfile.TarInfo(f"package/{name}")
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def _integrity(content: bytes) -> str:
    return "sha512-" + base64.b64encode(hashlib.sha512(content).digest()).decode()


class _Response:
    def __init__(self, status: int = 200, payload: Any = None, content: bytes = b""):
        self.status_code = status
        self.ok = status < 400
        self._payload = payload
        self.content = content

    def json(self) -> Any:
        return self._payload


def _mock_registry(
    monkeypatch: pytest.MonkeyPatch,
    files: dict[str, Any] | None = None,
    status: int = 200,
    tarball_url: str = TARBALL_URL,
    integrity: str | None = None,
) -> None:
    content = _tarball(
        files
        if files is not None
        else {
            "icons.json": {"prefix": "demo", "icons": {"a": {"body": "<rect/>"}}},
            "info.json": {"name": "Demo", "license": {"spdx": "MIT"}},
        }
    )
    metadata = {
        "version": "1.0.0",
        "dist": {
            "tarball": tarball_url,
            "integrity": integrity or _integrity(content),
        },
    }

    def fake_get(url: str, timeout: int) -> _Response:  # noqa: ARG001
        if url.endswith("/latest"):
            return _Response(status, metadata)
        return _Response(content=content)

    monkeypatch.setattr(iconset_service.requests, "get", fake_get)


def test_add_writes_icons_and_info(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _mock_registry(monkeypatch)
    info = IconSetService.add("demo", tmp_path)

    assert (info.name, info.version, info.total, info.license) == (
        "Demo",
        "1.0.0",
        1,
        "MIT",
    )
    saved = json.loads((tmp_path / "iconsets" / "demo.json").read_text())
    assert saved["icons"] == {"a": {"body": "<rect/>"}}
    saved_info = json.loads((tmp_path / "iconsets" / "demo.info.json").read_text())
    assert saved_info["version"] == "1.0.0"


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"status": 404}, "does not exist"),
        ({"status": 500}, "answered 500"),
        ({"tarball_url": "https://evil.example/demo.tgz"}, "Unexpected tarball"),
        ({"integrity": "sha512-AAAA"}, "checksum mismatch"),
        ({"integrity": "sha1-AAAA"}, "Missing package checksum"),
        ({"files": {"info.json": {}}}, "icons.json is missing"),
        (
            {
                "files": {
                    "icons.json": {"prefix": "other", "icons": {}},
                    "info.json": {},
                }
            },
            "not a valid Iconify set",
        ),
    ],
)
def test_fetch_rejects_bad_packages(
    monkeypatch: pytest.MonkeyPatch, kwargs: dict[str, Any], message: str
) -> None:
    _mock_registry(monkeypatch, **kwargs)
    with pytest.raises(IconSetDownloadError, match=message):
        IconSetService.fetch("demo")


def test_fetch_rejects_invalid_set_names() -> None:
    with pytest.raises(IconSetDownloadError, match="Invalid icon set name"):
        IconSetService.fetch("../etc")


def test_fetch_reports_network_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(url: str, timeout: int) -> None:  # noqa: ARG001
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(iconset_service.requests, "get", fail)
    with pytest.raises(IconSetDownloadError, match="offline"):
        IconSetService.fetch("demo")
