# ///////////////////////////////////////////////////////////////
# SHARED.RESOURCES - Shared resource definitions
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""Shared static resource path definitions."""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

# Third-party imports
from ezplog.lib_mode import get_logger

# Local imports
from ...resources import (
    base_resources_rc,  # noqa: F401  # pyright: ignore[reportUnusedImport]
)
from ...utils.runtime_paths import get_bin_path
from .icons import Icons as _PackageIcons
from .iconsets import IconNotFoundError, get_icon
from .images import Images as _PackageImages

Icons = _PackageIcons
Images = _PackageImages

_LOGGER = get_logger(__name__)


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////
class _RuntimeAccessor:
    """Stand-in for a class generated in ``bin/`` (``AppIcons``, ``AppImages``).

    The generated module is loaded on the first attribute access, from the bin
    directory active at that moment, so the accessor can be imported at the top
    of any module, before ``init()`` runs.  Nothing from ``bin/`` is executed at
    import time.
    """

    __slots__ = ("_class_name", "_file_name", "_target")

    def __init__(self, class_name: str, file_name: str) -> None:
        self._class_name = class_name
        self._file_name = file_name
        self._target: type | None = None

    def _resolve(self) -> type:
        if self._target is None and not _runtime_loaded:
            load_runtime_rc()
        if self._target is None:
            raise AttributeError(
                f"{self._class_name} is not available: "
                f"{get_bin_path() / self._file_name} was not found. "
                "Run `ezqt-app build-assets` or call init() first."
            )
        return self._target

    def __getattr__(self, name: str) -> Any:
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        return getattr(self._resolve(), name)

    def __dir__(self) -> list[str]:
        try:
            return [n for n in dir(self._resolve()) if not n.startswith("__")]
        except AttributeError:
            return []

    def __repr__(self) -> str:
        state = "loaded" if self._target is not None else "not loaded"
        return f"<{self._class_name} accessor ({state})>"


# Typed accessors for user-compiled resources, generated in bin/ by
# ``ezqt-app build-assets`` (or init()).  Typed as Any: their attributes are
# the generated ones.  Safe to import anywhere; attributes resolve on access.
AppIcons: Any = _RuntimeAccessor("AppIcons", "app_icons.py")
AppImages: Any = _RuntimeAccessor("AppImages", "app_images.py")

_runtime_loaded = False


# ///////////////////////////////////////////////////////////////
# FUNCTIONS
# ///////////////////////////////////////////////////////////////
def _load_module_from_file(module_name: str, file_path: Path) -> ModuleType | None:
    """Import a Python module directly from file when it exists.

    The source is compiled on every call, without bytecode cache, so a file
    rebuilt within the same second as the previous load is never served stale.
    """
    if not file_path.exists() or not file_path.is_file():
        return None

    module = ModuleType(module_name)
    module.__file__ = str(file_path)
    try:
        code = compile(file_path.read_bytes(), str(file_path), "exec")
        exec(code, module.__dict__)  # noqa: S102  # nosec B102
    except Exception as e:
        _LOGGER.warning(
            "Failed to load runtime module %s from %s: %s", module_name, file_path, e
        )
        return None

    sys.modules[module_name] = module
    return module


def load_runtime_rc() -> None:
    """Load (or reload) the compiled resources from the active bin directory.

    Registers ``resources_rc.py`` with the Qt resource system and points
    :data:`AppIcons` and :data:`AppImages` at the classes of ``app_icons.py``
    and ``app_images.py``.  Called by ``init()`` after its asset build step,
    and on the first attribute access of an accessor otherwise.
    """
    global _runtime_loaded  # noqa: PLW0603
    _runtime_loaded = True
    bin_path = get_bin_path()

    sys.modules.pop("ezqt_app._runtime_resources_rc", None)
    _load_module_from_file(
        "ezqt_app._runtime_resources_rc", bin_path / "resources_rc.py"
    )

    for accessor in (AppIcons, AppImages):
        module_name = f"ezqt_app._runtime_{accessor._file_name.removesuffix('.py')}"
        sys.modules.pop(module_name, None)
        module = _load_module_from_file(module_name, bin_path / accessor._file_name)
        accessor._target = (
            getattr(module, accessor._class_name, None) if module is not None else None
        )


# ///////////////////////////////////////////////////////////////
# PUBLIC API
# ///////////////////////////////////////////////////////////////
__all__ = [
    "Icons",
    "Images",
    "AppIcons",
    "AppImages",
    "IconNotFoundError",
    "get_icon",
    "load_runtime_rc",
]
