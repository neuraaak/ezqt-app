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


def write_ts_catalog(
    ts_path: Path, language: str, translations: dict[str, str]
) -> None:
    """Merge a batch into a TS catalog and atomically replace its XML source."""
    # Only construction/serialization use stdlib; parsing uses defusedxml.
    from xml.etree.ElementTree import Element, ElementTree, SubElement  # nosec B405

    import defusedxml.ElementTree as ET  # type: ignore[import-untyped]

    if ts_path.exists():
        root = ET.parse(ts_path).getroot()
        if root is None or root.tag != "TS":
            raise ValueError(f"Not a TS catalog: {ts_path}")
    else:
        root = Element("TS", language=language, version="2.1")
    context = root.find("context")
    if context is None:
        context = SubElement(root, "context")
        SubElement(context, "name").text = "EzQt_App"
    messages = {
        message.findtext("source"): message for message in context.findall("message")
    }
    for original, translated in translations.items():
        message = messages.get(original)
        if message is None:
            message = SubElement(context, "message")
            SubElement(message, "source").text = original
        translation = message.find("translation")
        if translation is None:
            translation = SubElement(message, "translation")
        translation.attrib.pop("type", None)
        translation.text = translated
    ts_path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".ts-", dir=ts_path.parent) as temp:
        source = Path(temp) / ts_path.name
        ElementTree(root).write(source, encoding="utf-8", xml_declaration=True)
        source.replace(ts_path)
