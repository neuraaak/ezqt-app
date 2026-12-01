# ///////////////////////////////////////////////////////////////
# SHARED.RESOURCES.ICONSETS - On-demand icons from Iconify icon sets
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""
On-demand icons from icon sets in the Iconify JSON format.

An icon is named ``"<set>:<icon>"``, as in Iconify: ``"lucide:house"``,
``"material-symbols:settings-outline"``.  Only the requested icon is read
from its set, then rendered as a vector, so it stays sharp at any size and
screen density.

A set is looked up, in this order, in:

1. ``bin/app_iconsets.json``: the icons that ``ezqt-app build-assets``
   copied there from the ``icons.embed`` list of ``app.config.yaml``;
2. ``bin/iconsets/<set>.json``: the sets added with ``ezqt-app icons add``;
3. the sets bundled with ezqt_app (Lucide).
"""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library imports
import json
import re
from collections.abc import Iterator
from importlib.resources import files as _pkg_files
from pathlib import Path
from typing import Any, override

# Third-party imports
from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QIconEngine, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

# Local imports
from ...utils.runtime_paths import get_bin_path
from ._lucide_names import LucideIconName

# ///////////////////////////////////////////////////////////////
# CONSTANTS
# ///////////////////////////////////////////////////////////////
ICONSETS_DIR = "iconsets"
"""Folder of ``bin/`` holding the sets added with ``ezqt-app icons add``."""

EMBEDDED_ICONS_FILE = "app_iconsets.json"
"""File of ``bin/`` holding the icons embedded by ``build-assets``."""

# Iconify set prefixes and icon names: lowercase words joined by "-".
_NAME_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_DEFAULT_SIZE = 16
# Size reported to QIcon.availableSizes(): ThemeIcon recolors that pixmap.
_REFERENCE_SIZE = 64
_DISABLED_OPACITY = 0.4

type IconName = LucideIconName | str
"""``"<set>:<icon>"``; Lucide names are listed for autocompletion."""


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////
class IconNotFoundError(LookupError):
    """Raised when an icon or its set cannot be found."""


class _SvgIconEngine(QIconEngine):
    """Icon engine that renders an SVG document at the requested size."""

    def __init__(self, svg: bytes, width: int, height: int) -> None:
        super().__init__()
        self._svg = svg
        self._width = width
        self._height = height

    @override
    def paint(
        self,
        painter: QPainter,
        rect: Any,
        mode: QIcon.Mode,
        state: QIcon.State,  # noqa: ARG002
    ) -> None:
        if mode == QIcon.Mode.Disabled:
            painter.setOpacity(_DISABLED_OPACITY)
        QSvgRenderer(QByteArray(self._svg)).render(painter, QRectF(rect))

    @override
    def pixmap(self, size: QSize, mode: QIcon.Mode, state: QIcon.State) -> QPixmap:
        return self.scaledPixmap(size, mode, state, 1.0)

    @override
    def scaledPixmap(
        self, size: QSize, mode: QIcon.Mode, state: QIcon.State, scale: float
    ) -> QPixmap:
        pixmap = QPixmap(size * scale)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        self.paint(painter, pixmap.rect(), mode, state)
        painter.end()
        pixmap.setDevicePixelRatio(scale)
        return pixmap

    @override
    def availableSizes(
        self,
        mode: QIcon.Mode = QIcon.Mode.Normal,  # noqa: ARG002
        state: QIcon.State = QIcon.State.Off,  # noqa: ARG002
    ) -> list[QSize]:
        longest = max(self._width, self._height)
        return [
            QSize(
                round(_REFERENCE_SIZE * self._width / longest),
                round(_REFERENCE_SIZE * self._height / longest),
            )
        ]

    @override
    def clone(self) -> QIconEngine:
        return _SvgIconEngine(self._svg, self._width, self._height)


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////
_set_cache: dict[Path, tuple[float, dict[str, Any]]] = {}


def _read_json(path: Path) -> dict[str, Any] | None:
    """Return the parsed JSON file, cached until the file changes."""
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return None
    cached = _set_cache.get(path)
    if cached is not None and cached[0] == mtime:
        return cached[1]
    data = json.loads(path.read_text(encoding="utf-8"))
    _set_cache[path] = (mtime, data)
    return data


def bundled_iconset_path(prefix: str) -> Path:
    """Return the path of a set bundled with ezqt_app (it may not exist)."""
    return Path(str(_pkg_files("ezqt_app").joinpath("resources", ICONSETS_DIR))) / (
        f"{prefix}.json"
    )


def split_icon_name(name: str) -> tuple[str, str]:
    """Split ``"<set>:<icon>"`` into its set prefix and icon name.

    Raises:
        ValueError: If ``name`` is not a valid ``"<set>:<icon>"`` name.
    """
    prefix, sep, icon = name.partition(":")
    if not (sep and _NAME_PATTERN.fullmatch(prefix) and _NAME_PATTERN.fullmatch(icon)):
        raise ValueError(f"Invalid icon name {name!r}: expected '<set>:<icon>'.")
    return prefix, icon


def is_icon_name(value: object) -> bool:
    """Return whether ``value`` is a ``"<set>:<icon>"`` name.

    A file path never matches: it holds a ``/``, a ``\\`` or a ``.``.
    """
    if not isinstance(value, str):
        return False
    try:
        split_icon_name(value)
    except ValueError:
        return False
    return True


def _iconset_sources(
    prefix: str, include_embedded: bool, bin_path: Path | None
) -> Iterator[dict[str, Any]]:
    """Yield the icon sets that may hold icons of ``prefix``, in lookup order."""
    bin_path = bin_path or get_bin_path()
    if include_embedded:
        embedded = _read_json(bin_path / EMBEDDED_ICONS_FILE)
        if embedded is not None and prefix in embedded:
            yield embedded[prefix]
    for path in (
        bin_path / ICONSETS_DIR / f"{prefix}.json",
        bundled_iconset_path(prefix),
    ):
        data = _read_json(path)
        if data is not None:
            yield data


def find_icon(
    name: str, include_embedded: bool = True, bin_path: Path | None = None
) -> tuple[str, int, int]:
    """Return the SVG body, width and height of an icon.

    Aliases are followed to their parent icon.  Iconify alias transforms
    (rotation, flips) are not applied; the bundled and common sets use none.

    Args:
        name: Icon name, ``"<set>:<icon>"``.
        include_embedded: Also look in ``bin/app_iconsets.json``.
        bin_path: Assets directory (default: the active ``bin/``).

    Raises:
        ValueError: If ``name`` is not a valid icon name.
        IconNotFoundError: If no available set holds the icon.
    """
    prefix, icon = split_icon_name(name)
    found_set = False
    for data in _iconset_sources(prefix, include_embedded, bin_path):
        found_set = True
        icons: dict[str, Any] = data.get("icons", {})
        aliases: dict[str, Any] = data.get("aliases", {})
        current = icon
        for _ in range(len(aliases) + 1):
            if current in icons or current not in aliases:
                break
            current = aliases[current]["parent"]
        entry = icons.get(current)
        if entry is None:
            continue
        width = int(entry.get("width", data.get("width", _DEFAULT_SIZE)))
        height = int(entry.get("height", data.get("height", _DEFAULT_SIZE)))
        return entry["body"], width, height

    if not found_set:
        raise IconNotFoundError(
            f"Icon set {prefix!r} is not available. "
            f"Run `ezqt-app icons add {prefix}` to add it to the project."
        )
    raise IconNotFoundError(f"Icon {icon!r} does not exist in set {prefix!r}.")


def _svg_document(
    body: str, width: int, height: int, color: QColor | str | None
) -> bytes:
    """Wrap an icon body in an SVG document, in ``color`` when given."""
    if color is not None:
        body = body.replace("currentColor", QColor(color).name())
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f"{body}</svg>"
    ).encode()


def icon_svg(name: IconName, color: QColor | str | None = None) -> bytes:
    """Return the SVG document of an icon.

    Args:
        name: Icon name, ``"<set>:<icon>"``.
        color: Color replacing ``currentColor`` (default: black).  Icons of
            monochrome sets (Lucide, Material…) take this color entirely.
    """
    return _svg_document(*find_icon(name), color)


def get_icon(name: IconName, color: QColor | str | None = None) -> QIcon:
    """Return an icon of an icon set as a scalable ``QIcon``.

    Wrap it in ``ezqt_widgets.ThemeIcon`` to follow the application theme.

    Example:
        >>> button.setIcon(get_icon("lucide:house", "#E6E6E6"))

    Args:
        name: Icon name, ``"<set>:<icon>"``.
        color: Color of the icon (default: black).

    Raises:
        ValueError: If ``name`` is not a valid icon name.
        IconNotFoundError: If no available set holds the icon.
    """
    body, width, height = find_icon(name)
    svg = _svg_document(body, width, height, color)
    return QIcon(_SvgIconEngine(svg, width, height))


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////
__all__ = [
    "EMBEDDED_ICONS_FILE",
    "ICONSETS_DIR",
    "IconName",
    "IconNotFoundError",
    "LucideIconName",
    "bundled_iconset_path",
    "find_icon",
    "get_icon",
    "icon_svg",
    "is_icon_name",
    "split_icon_name",
]
