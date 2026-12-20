"""Compile translation catalogs with Qt's supported toolchain."""

from __future__ import annotations

import shutil
import subprocess  # nosec B404
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QTranslator


def find_lrelease() -> Path | None:
    """Find the wrapper on PATH or the compiler bundled with PySide6."""
    executable = shutil.which("pyside6-lrelease")
    if executable:
        return Path(executable)

    import PySide6

    package = Path(PySide6.__file__).parent
    for directory in (package, package / "Qt" / "libexec", package / "Qt" / "bin"):
        for name in ("lrelease", "lrelease.exe"):
            candidate = directory / name
            if candidate.is_file():
                return candidate
    return None


def compile_qm(ts_path: Path, qm_path: Path, *, executable: Path | None = None) -> None:
    """Compile and validate a catalog before replacing the output file.

    Raises an exception for missing tools, invalid input, compiler failures or
    output rejected by QTranslator. An existing output is preserved on failure.
    """
    executable = executable or find_lrelease()
    if executable is None:
        raise FileNotFoundError("Qt lrelease not found; install PySide6 tools")
    with TemporaryDirectory(prefix=".qm-", dir=qm_path.parent) as temp:
        compiled = Path(temp) / qm_path.name
        subprocess.run(  # nosec B603
            [str(executable), str(ts_path), "-qm", str(compiled)],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
        if not QTranslator().load(str(compiled)):
            raise ValueError(f"Qt rejected the compiled catalog: {ts_path}")
        compiled.replace(qm_path)
