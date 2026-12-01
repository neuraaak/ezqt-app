# ///////////////////////////////////////////////////////////////
# SERVICES.APPLICATION.FILE_SERVICE - File generation service
# Project: ezqt_app
# ///////////////////////////////////////////////////////////////

"""File and resource generation service for EzQt_App projects."""

from __future__ import annotations

# ///////////////////////////////////////////////////////////////
# IMPORTS
# ///////////////////////////////////////////////////////////////
# Standard library imports
import json
import keyword
import shutil
import subprocess  # nosec B404
from contextvars import ContextVar
from html import escape as html_escape
from pathlib import Path
from typing import Any

# Third-party imports
import yaml

# Local imports
from ...domain.errors import (
    InvalidOverwritePolicyError,
    MissingPackageResourceError,
    ResourceCompilationError,
)
from ...shared.resources.iconsets import (
    EMBEDDED_ICONS_FILE,
    IconNotFoundError,
    find_icon,
)
from ...utils.printer import get_printer
from ...utils.runtime_paths import APP_PATH

# Root of the installed ezqt_app package — used to locate bundled resources.
# Resolves correctly whether the package is installed (site-packages) or run
# in-place from the src/ layout.
_PKG_ROOT: Path = Path(__file__).parent.parent.parent

# Set by the CLI while a command runs, so that the "ask" overwrite policy
# prompts only in an interactive command-line session.
INTERACTIVE_PROMPTS: ContextVar[bool] = ContextVar(
    "ezqt_app_interactive_prompts", default=False
)


# ///////////////////////////////////////////////////////////////
# CLASSES
# ///////////////////////////////////////////////////////////////
class FileService:
    """Handles file and resource generation for EzQt_App projects.

    Manages generation of:
    - Asset directories
    - Configuration files (YAML)
    - Theme files (QSS)
    - Translation files (.ts)
    - Resource files (.qrc, _rc.py)
    - Project templates
    """

    _ERROR_CODES: dict[str, str] = {
        "invalid_overwrite_policy": "resources.invalid_overwrite_policy",
        "missing_yaml": "resources.missing_yaml",
        "missing_theme": "resources.missing_theme",
        "missing_translations": "resources.missing_translations",
        "qrc_compilation_failed": "resources.qrc_compilation_failed",
        "unknown_icon": "resources.unknown_icon",
    }

    def __init__(
        self,
        base_path: Path | None = None,
        bin_path: Path | None = None,
        verbose: bool = False,
        overwrite_policy: str = "ask",
    ) -> None:
        self.base_path: Path = base_path or APP_PATH
        self._bin: Path = bin_path or (self.base_path / "bin")
        self._qrc_file: str = ""
        self._overwrite_policy = overwrite_policy.lower().strip()
        if self._overwrite_policy not in {"ask", "skip", "force"}:
            raise InvalidOverwritePolicyError(
                code=self._error_code("invalid_overwrite_policy"),
                message=f"Unsupported overwrite policy: {overwrite_policy}",
                context={"supported": ["ask", "skip", "force"]},
            )
        self.printer = get_printer(verbose)

    # -----------------------------------------------------------
    # Error Code
    # -----------------------------------------------------------

    def _error_code(self, key: str) -> str:
        """Return a codified resource error code for a known key."""
        code = self._ERROR_CODES.get(key)
        if code is not None:
            return code
        slug = key.strip().lower().replace(" ", "_")
        return f"resources.{slug}"

    # -----------------------------------------------------------
    # Overwrite handling
    # -----------------------------------------------------------

    def _should_write(self, target_path: Path) -> bool:
        """Return whether a target file should be written according to policy."""
        if not target_path.exists():
            return True

        if self._overwrite_policy == "force":
            return True

        if self._overwrite_policy == "skip":
            self.printer.verbose_msg(f"Skipping existing file: {target_path}")
            return False

        # Default "ask": prompt interactively, otherwise skip for safety.
        try:
            if INTERACTIVE_PROMPTS.get():
                import typer

                return bool(typer.confirm(f"Overwrite {target_path}?", default=False))
        except Exception as e:
            self.printer.verbose_msg(
                f"Could not prompt for overwrite decision ({target_path}): {e}"
            )

        self.printer.verbose_msg(f"Skipping existing file (ask policy): {target_path}")
        return False

    # -----------------------------------------------------------
    # High-level orchestrators
    # -----------------------------------------------------------

    def setup_project(
        self,
        mk_theme: bool = True,
        mk_config: bool = True,
        mk_translations: bool = True,
        build_resources: bool = True,
    ) -> bool:
        """Create directories and generate all assets."""
        try:
            self.generate_all_assets(
                mk_theme=mk_theme,
                mk_config=mk_config,
                mk_translations=mk_translations,
                build_resources=build_resources,
            )
            return True
        except Exception as e:
            self.printer.error(f"Error setting up project: {e}")
            return False

    def generate_all_assets(
        self,
        mk_theme: bool = True,
        mk_config: bool = True,
        mk_translations: bool = True,
        build_resources: bool = True,
    ) -> bool:
        """Generate all required assets (YAML, QSS, translations, compiled assets)."""
        try:
            self.make_assets_binaries()
            if mk_config:
                self.make_yaml_from_package()
            if mk_theme:
                self.make_qss_from_package()
            if mk_translations:
                self.make_translations_from_package()
            if build_resources:
                self.build_assets()
            return True
        except Exception as e:
            self.printer.error(f"Error generating assets: {e}")
            return False

    # -----------------------------------------------------------
    # Directory / file creation
    # -----------------------------------------------------------

    def make_assets_binaries(self, verbose: bool = False) -> None:
        """Create the standard binary directory tree under ``bin/``."""
        paths_to_make: list[Path] = [
            self._bin,
            self._bin / "fonts",
            self._bin / "images",
            self._bin / "icons",
            self._bin / "themes",
            self._bin / "config",
            self._bin / "translations",
        ]

        created_paths = []
        for path in paths_to_make:
            if not path.exists():
                path.mkdir(parents=True, exist_ok=True)
                created_paths.append(path)

        if created_paths:
            self.printer.action(
                f"[Initializer] Generated assets directories: {len(created_paths)} directories"
            )
            if verbose:
                self.printer.list_items([d.name for d in created_paths])

    def make_yaml_from_package(self, yaml_package: Path | None = None) -> Path:
        """Copy package YAML configuration files into ``bin/config/``.

        Parameters
        ----------
        yaml_package:
            A YAML file, or a directory whose ``*.yaml`` files are all copied.
            Defaults to the package ``resources/config`` directory.

        Returns
        -------
        Path
            The ``bin/config`` directory.
        """
        if yaml_package is None:
            yaml_package = _PKG_ROOT / "resources" / "config"

        if not yaml_package.exists():
            raise MissingPackageResourceError(
                code=self._error_code("missing_yaml"),
                message=f"YAML resource not found at {yaml_package}",
                context={"resource": str(yaml_package)},
            )

        sources = (
            sorted(yaml_package.glob("*.yaml"))
            if yaml_package.is_dir()
            else [yaml_package]
        )
        target_dir = self._bin / "config"
        target_dir.mkdir(parents=True, exist_ok=True)

        copied = 0
        for source in sources:
            target_path = target_dir / source.name
            if not self._should_write(target_path):
                continue
            shutil.copy2(source, target_path)
            copied += 1

        if copied:
            self.printer.action(
                f"[Initializer] Generated YAML config files ({copied})."
            )
        return target_dir

    def make_qss_from_package(self, theme_package: Path | None = None) -> bool:
        """Copy QSS theme files from the package into ``bin/themes/``."""
        if theme_package is None:
            theme_package = _PKG_ROOT / "resources" / "themes"

        if not theme_package.exists():
            raise MissingPackageResourceError(
                code=self._error_code("missing_theme"),
                message=f"Theme resource not found at {theme_package}",
                context={"resource": str(theme_package)},
            )

        target_path = self._bin / "themes"

        try:
            target_path.mkdir(parents=True, exist_ok=True)

            if theme_package.is_file():
                try:
                    target_file = target_path / theme_package.name
                    if not self._should_write(target_file):
                        return True
                    shutil.copy2(theme_package, target_file)
                    self.printer.action("[Initializer] Generated QSS theme files.")
                    return True
                except Exception as e:
                    self.printer.warning(
                        f"Failed to copy theme file {theme_package.name}: {e}"
                    )
                    return False
            else:
                copied_files = []
                for theme_file in theme_package.glob("*.qss"):
                    try:
                        target_file = target_path / theme_file.name
                        if not self._should_write(target_file):
                            continue
                        shutil.copy2(theme_file, target_file)
                        copied_files.append(theme_file.name)
                        self.printer.verbose_msg(
                            f"Copied theme file: {theme_file.name}"
                        )
                    except Exception as e:
                        self.printer.warning(
                            f"Failed to copy theme file {theme_file.name}: {e}"
                        )

                if copied_files:
                    self.printer.action("[Initializer] Generated QSS theme files.")
                    return True

                existing = list(target_path.glob("*.qss"))
                if existing:
                    self.printer.info("[Initializer] QSS theme files already exist.")
                    return True

                self.printer.warning(
                    "[Initializer] No QSS theme files were copied successfully."
                )
                return False

        except Exception as e:
            self.printer.error(f"Error copying theme files: {e}")
            return False

    def make_translations_from_package(
        self, translations_package: Path | None = None
    ) -> bool:
        """Copy ``.ts`` translation files from the package into ``bin/translations/``."""
        if translations_package is None:
            translations_package = _PKG_ROOT / "resources" / "translations"

        if not translations_package.exists():
            raise MissingPackageResourceError(
                code=self._error_code("missing_translations"),
                message=f"Translations resource not found at {translations_package}",
                context={"resource": str(translations_package)},
            )

        target_path = self._bin / "translations"

        try:
            target_path.mkdir(parents=True, exist_ok=True)

            for translation_file in translations_package.glob("*.ts"):
                try:
                    target_file = target_path / translation_file.name
                    if not self._should_write(target_file):
                        continue
                    shutil.copy2(translation_file, target_file)
                    self.printer.verbose_msg(
                        f"Copied translation file: {translation_file.name}"
                    )
                except Exception as e:
                    self.printer.warning(
                        f"Failed to copy translation file {translation_file.name}: {e}"
                    )

            if any(target_path.glob("*.ts")):
                self.printer.action("[Initializer] Generated translation files.")
                return True

            self.printer.warning(
                "[Initializer] No translation files were copied successfully."
            )
            return False

        except Exception as e:
            self.printer.error(f"Error copying translation files: {e}")
            return False

    # Folders of bin/ embedded in resources.qrc.
    _QRC_SOURCE_DIRS: tuple[str, ...] = ("fonts", "images", "icons", "themes")

    # Files generated from the QRC sources by build_assets().
    _GENERATED_FILES: tuple[str, ...] = (
        "resources_rc.py",
        "app_icons.py",
        "app_images.py",
    )

    def _qrc_source_files(self) -> list[Path]:
        """Return the files embedded in ``resources.qrc``, in a stable order."""
        files: list[Path] = []
        for dir_name in self._QRC_SOURCE_DIRS:
            directory = self._bin / dir_name
            if directory.exists():
                files.extend(sorted(p for p in directory.rglob("*") if p.is_file()))
        return files

    def _qrc_content(self) -> str:
        """Return the ``resources.qrc`` content for the current ``bin/`` sources."""
        qrc_content = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            "<RCC>",
            '    <qresource prefix="/">',
        ]
        for file_path in self._qrc_source_files():
            relative_path = html_escape(
                file_path.relative_to(self._bin).as_posix(), quote=False
            )
            qrc_content.append(f"        <file>{relative_path}</file>")
        qrc_content.extend(["    </qresource>", "</RCC>"])
        return "\n".join(qrc_content)

    def source_snapshot(self) -> dict[Path, tuple[float, int]]:
        """Return ``(mtime, size)`` for every QRC source file.

        Two snapshots differ when a source file is added, removed or modified.
        """
        snapshot: dict[Path, tuple[float, int]] = {}
        for file_path in self._qrc_source_files():
            try:
                stat = file_path.stat()
            except OSError:
                continue
            snapshot[file_path] = (stat.st_mtime, stat.st_size)
        return snapshot

    def assets_are_stale(self) -> bool:
        """Return whether the compiled assets must be rebuilt.

        They are stale when a generated file is missing, when a source file
        was added or removed since the last build, or when a source file is
        newer than ``resources_rc.py``.
        """
        generated = [self._bin / name for name in self._GENERATED_FILES]
        qrc_file = self._bin / "resources.qrc"
        if not qrc_file.exists() or not all(p.exists() for p in generated):
            return True

        if qrc_file.read_text(encoding="utf-8") != self._qrc_content():
            return True

        built_at = min(p.stat().st_mtime for p in generated)
        return any(mtime > built_at for mtime, _ in self.source_snapshot().values())

    def build_assets(self, force: bool = False) -> bool:
        """Compile ``bin/`` sources into the QRC, RC and accessor modules.

        Parameters
        ----------
        force:
            Rebuild even when the compiled assets are up to date.

        Returns
        -------
        bool
            ``True`` when the assets were rebuilt, ``False`` when they were
            already up to date.
        """
        self.make_assets_binaries()
        self.make_embedded_iconsets()
        if not force and not self.assets_are_stale():
            self.printer.verbose_msg("[Initializer] Compiled assets are up to date.")
            return False

        self.make_qrc()
        self.make_rc_py()
        self.make_app_icons_py()
        return True

    def make_qrc(self) -> bool:
        """Generate a ``resources.qrc`` file from the ``bin/`` directory contents."""
        qrc_file_path = self._bin / "resources.qrc"
        # resources.qrc is a derived build artifact: always refresh it.
        with open(qrc_file_path, "w", encoding="utf-8") as f:
            f.write(self._qrc_content())

        self._qrc_file = str(qrc_file_path)
        self.printer.action("[Initializer] Generated QRC file from bin folder content.")
        return True

    def make_rc_py(self) -> None:
        """Compile the QRC file to a Python resource module via ``pyside6-rcc``."""
        if not self._qrc_file:
            self.printer.warning("[Initializer] No QRC file")
            return

        # resources_rc.py is a derived build artifact: always regenerate it.
        try:
            subprocess.run(  # nosec B603 B607
                ["pyside6-rcc", self._qrc_file, "-o", "resources_rc.py"],  # noqa: S607
                cwd=self._bin,
                check=True,
                capture_output=True,
            )
            self.printer.qrc_compilation_result(True)
        except subprocess.CalledProcessError as e:
            stderr_text = (
                e.stderr.decode("utf-8", errors="replace")
                if isinstance(e.stderr, bytes | bytearray)
                else str(e.stderr or "")
            )
            stdout_text = (
                e.stdout.decode("utf-8", errors="replace")
                if isinstance(e.stdout, bytes | bytearray)
                else str(e.stdout or "")
            )
            raise ResourceCompilationError(
                code=self._error_code("qrc_compilation_failed"),
                message="QRC compilation failed",
                context={
                    "details": str(e),
                    "qrc_file": self._qrc_file,
                    "stderr": stderr_text,
                    "stdout": stdout_text,
                },
            ) from e
        except FileNotFoundError as e:
            raise ResourceCompilationError(
                code=self._error_code("qrc_compilation_failed"),
                message="pyside6-rcc not found in PATH — install PySide6 or add it to your PATH",
                context={"tool": "pyside6-rcc", "qrc_file": self._qrc_file},
            ) from e

    @staticmethod
    def _identifier(text: str) -> str:
        """Replace every character not allowed in a Python identifier by ``_``."""
        return "".join(c if f"_{c}".isidentifier() else "_" for c in text)

    @staticmethod
    def _accessor_name(relative_path: Path, used: set[str]) -> str:
        """Return a valid, unused Python attribute name for a resource file.

        ``icons/sub/my-icon.png`` gives ``sub_my_icon``. Characters that are
        not valid in an identifier become ``_``; a leading digit or a Python
        keyword gets a ``_`` added. When the name is already used (e.g.
        ``icon.png`` and ``icon.svg``), the extension is appended, then a
        counter.
        """
        parts = [*relative_path.parent.parts, relative_path.stem]
        name = FileService._identifier("_".join(parts)) or "_"
        if name[0].isdigit():
            name = f"_{name}"
        if keyword.iskeyword(name):
            name = f"{name}_"

        if name in used:
            suffix = FileService._identifier(relative_path.suffix.lstrip("."))
            candidate = f"{name}_{suffix}" if suffix else name
            counter = 2
            while candidate in used:
                candidate = f"{name}_{counter}"
                counter += 1
            name = candidate

        used.add(name)
        return name

    def make_app_icons_py(self) -> None:
        """Generate typed accessor modules for user-compiled icon and image resources.

        Produces ``bin/app_icons.py`` (``AppIcons`` class) and
        ``bin/app_images.py`` (``AppImages`` class) from the files present in
        ``bin/icons/`` and ``bin/images/`` respectively.  Each file becomes a
        class attribute whose value is the corresponding Qt resource path
        (e.g. ``:/icons/my_icon.png``).  See :meth:`_accessor_name` for how
        file names map to attribute names.
        """
        image_exts = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".svg", ".ico", ".webp"}

        for dir_name, class_name, prefix, out_name in [
            ("icons", "AppIcons", ":/icons", "app_icons.py"),
            ("images", "AppImages", ":/images", "app_images.py"),
        ]:
            source_dir = self._bin / dir_name
            if not source_dir.exists():
                continue

            used: set[str] = set()
            attrs: list[tuple[str, str]] = []
            for file_path in sorted(source_dir.rglob("*")):
                if file_path.is_file() and file_path.suffix.lower() in image_exts:
                    relative = file_path.relative_to(source_dir)
                    attr = self._accessor_name(relative, used)
                    attrs.append((attr, f"{prefix}/{relative.as_posix()}"))

            lines = [
                "# Auto-generated by ezqt_app — do not edit manually.",
                f"class {class_name}:",
                f'    """Typed accessor for compiled Qt resources under ``{prefix}/``."""',
                "",
            ]
            if attrs:
                for attr, qt_path in attrs:
                    lines.append(f"    {attr}: str = {json.dumps(qt_path)}")
            else:
                lines.append("    pass")
            lines.append("")

            out_file = self._bin / out_name
            with open(out_file, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))

            if attrs:
                self.printer.action(
                    f"[Initializer] Generated {out_name} ({len(attrs)} entries)."
                )
            else:
                self.printer.verbose_msg(f"[Initializer] Generated {out_name} (empty).")

    def _embedded_icon_names(self) -> list[str]:
        """Return the ``icons.embed`` list of ``bin/config/app.config.yaml``."""
        config_file = self._bin / "config" / "app.config.yaml"
        if not config_file.exists():
            return []
        config = yaml.safe_load(config_file.read_text(encoding="utf-8")) or {}
        icons = config.get("icons") if isinstance(config, dict) else None
        names = icons.get("embed") if isinstance(icons, dict) else None
        return sorted({str(n) for n in names}) if isinstance(names, list) else []

    def make_embedded_iconsets(self) -> None:
        """Copy the icons listed in ``icons.embed`` into ``bin/app_iconsets.json``.

        The icons are read from ``bin/iconsets/`` and from the sets bundled
        with ezqt_app.  With the embedded file, a frozen application needs
        neither of them.  The file is removed when the list is empty, and
        rewritten only when its content changes.

        Raises:
            ResourceCompilationError: If a listed icon cannot be found.
        """
        target = self._bin / EMBEDDED_ICONS_FILE
        names = self._embedded_icon_names()
        if not names:
            if target.exists():
                target.unlink()
                self.printer.action(f"[Initializer] Removed {EMBEDDED_ICONS_FILE}.")
            return

        sets: dict[str, dict[str, Any]] = {}
        for name in names:
            try:
                body, width, height = find_icon(
                    name, include_embedded=False, bin_path=self._bin
                )
            except (ValueError, IconNotFoundError) as e:
                raise ResourceCompilationError(
                    code=self._error_code("unknown_icon"),
                    message=f"icons.embed: {e}",
                    context={"icon": name},
                ) from e
            prefix, _, icon = name.partition(":")
            icon_set = sets.setdefault(prefix, {"prefix": prefix, "icons": {}})
            icon_set["icons"][icon] = {"body": body, "width": width, "height": height}

        content = json.dumps(sets, ensure_ascii=False, indent=1, sort_keys=True)
        if target.exists() and target.read_text(encoding="utf-8") == content:
            return
        target.write_text(content, encoding="utf-8")
        self.printer.action(
            f"[Initializer] Generated {EMBEDDED_ICONS_FILE} ({len(names)} icons)."
        )

    def make_main_from_template(self, main_template: Path | None = None) -> None:
        """Copy the ``main.py`` project template into ``base_path``."""
        if main_template is None:
            main_template = _PKG_ROOT / "resources" / "templates" / "main.py.template"

        if not main_template.exists():
            self.printer.warning(f"Main template not found at {main_template}")
            return

        main_file = self.base_path / "main.py"
        if not self._should_write(main_file):
            return

        shutil.copy2(main_template, main_file)
        self.printer.action("[Initializer] Generated main.py file.")

    # -----------------------------------------------------------
    # Accessors
    # -----------------------------------------------------------

    def get_bin_path(self) -> Path:
        """Return the ``bin/`` directory path."""
        return self._bin

    def get_qrc_file(self) -> str:
        """Return the generated QRC file path."""
        return self._qrc_file
