# ///////////////////////////////////////////////////////////////
# SERVICES.APPLICATION.ICONSET_SERVICE - Icon set download service
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""Downloads icon sets in the Iconify JSON format into a project.

Iconify publishes each icon set as the npm package ``@iconify-json/<set>``.
Its ``icons.json`` holds every icon of the set; its ``info.json`` names the
author and the license.  Both are written to ``bin/iconsets/``, where
:func:`ezqt_app.shared.resources.iconsets.get_icon` finds them.
"""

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
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

# Third-party imports
import requests

# Local imports
from ...domain.errors import IconSetDownloadError
from ...shared.resources.iconsets import ICONSETS_DIR, split_icon_name

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////
NPM_REGISTRY = "https://registry.npmjs.org"
_TIMEOUT_SECONDS = 30
# Material Symbols, one of the largest sets, is a 1.3 MB tarball.
_MAX_TARBALL_BYTES = 50 * 1024 * 1024


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////
@dataclass(frozen=True, slots=True)
class IconSetInfo:
    """Summary of a downloaded icon set."""

    prefix: str
    name: str
    version: str
    total: int
    license: str
    path: Path


class IconSetService:
    """Downloads Iconify icon sets from the npm registry."""

    @staticmethod
    def _error(message: str, **context: Any) -> IconSetDownloadError:
        return IconSetDownloadError(
            code="resources.iconset_download_failed",
            message=message,
            context=context or None,
        )

    @staticmethod
    def _validate_prefix(prefix: str) -> None:
        try:
            split_icon_name(f"{prefix}:x")
        except ValueError as e:
            raise IconSetService._error(
                f"Invalid icon set name {prefix!r}: use lowercase letters, "
                "digits and '-' (e.g. 'lucide', 'material-symbols')."
            ) from e

    @staticmethod
    def _get(url: str) -> requests.Response:
        try:
            response = requests.get(url, timeout=_TIMEOUT_SECONDS)
        except requests.RequestException as e:
            raise IconSetService._error(f"Download failed: {e}", url=url) from e
        return response

    @staticmethod
    def fetch(prefix: str) -> tuple[dict[str, Any], dict[str, Any], str]:
        """Download a set and return its icons, its info and its version.

        Raises:
            IconSetDownloadError: If the set does not exist, the download
                fails, or the package does not match its published checksum.
        """
        IconSetService._validate_prefix(prefix)
        package = f"@iconify-json/{prefix}"
        response = IconSetService._get(f"{NPM_REGISTRY}/{package}/latest")
        if response.status_code == 404:
            raise IconSetService._error(
                f"Icon set {prefix!r} does not exist. "
                "Browse the sets at https://icon-sets.iconify.design/.",
                package=package,
            )
        if not response.ok:
            raise IconSetService._error(
                f"npm registry answered {response.status_code} for {package}.",
                package=package,
            )
        metadata = response.json()
        dist = metadata.get("dist", {})
        tarball_url = str(dist.get("tarball", ""))
        if urlparse(tarball_url).netloc != urlparse(NPM_REGISTRY).netloc:
            raise IconSetService._error(
                "Unexpected tarball location.", tarball=tarball_url
            )

        tarball = IconSetService._get(tarball_url)
        if not tarball.ok or len(tarball.content) > _MAX_TARBALL_BYTES:
            raise IconSetService._error(
                f"Could not download {package}.", tarball=tarball_url
            )
        IconSetService._check_integrity(tarball.content, str(dist.get("integrity")))

        icons = IconSetService._read_member(tarball.content, "package/icons.json")
        info = IconSetService._read_member(tarball.content, "package/info.json")
        if icons.get("prefix") != prefix or not isinstance(icons.get("icons"), dict):
            raise IconSetService._error(f"{package} is not a valid Iconify set.")
        return icons, info, str(metadata.get("version", ""))

    @staticmethod
    def _check_integrity(content: bytes, integrity: str) -> None:
        """Compare the tarball with its ``sha512-<base64>`` npm checksum."""
        algorithm, _, expected = integrity.partition("-")
        if algorithm != "sha512" or not expected:
            raise IconSetService._error("Missing package checksum.")
        actual = base64.b64encode(hashlib.sha512(content).digest()).decode()
        if actual != expected:
            raise IconSetService._error("Package checksum mismatch.")

    @staticmethod
    def _read_member(content: bytes, member: str) -> dict[str, Any]:
        """Return a JSON file of the tarball, read in memory (never extracted)."""
        try:
            with tarfile.open(fileobj=io.BytesIO(content), mode="r:gz") as archive:
                file = archive.extractfile(member)
                if file is None:
                    raise KeyError(member)
                return json.loads(file.read().decode("utf-8"))
        except (KeyError, tarfile.TarError, ValueError) as e:
            raise IconSetService._error(f"Package file {member} is missing.") from e

    @staticmethod
    def add(prefix: str, bin_path: Path) -> IconSetInfo:
        """Download a set into ``<bin_path>/iconsets/``.

        Writes ``<set>.json`` (the icons) and ``<set>.info.json`` (author,
        license and version).  An existing copy is replaced.
        """
        icons, info, version = IconSetService.fetch(prefix)
        target_dir = bin_path / ICONSETS_DIR
        target_dir.mkdir(parents=True, exist_ok=True)
        icons_path = target_dir / f"{prefix}.json"
        icons_path.write_text(
            json.dumps(icons, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        info["version"] = version
        (target_dir / f"{prefix}.info.json").write_text(
            json.dumps(info, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        license_info = info.get("license", {})
        return IconSetInfo(
            prefix=prefix,
            name=str(info.get("name", prefix)),
            version=version,
            total=len(icons["icons"]),
            license=str(license_info.get("spdx") or license_info.get("title", "?")),
            path=icons_path,
        )
