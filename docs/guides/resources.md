# Qt resources pipeline

This guide explains the end-to-end Qt resource pipeline: what `init()` generates,
how to use `AppIcons` and `AppImages`, and how to customize the output directory.

## 🧭 Find all embedded assets

Use the dedicated API page to browse every built-in icon/image symbol and runtime
asset accessors:

- [Asset catalog](../api/assets.md)

Quick lookup import for built-in resources:

```python
from ezqt_app.shared.resources import Icons, Images

close_icon = Icons.icon_close
app_logo = Images.logo_placeholder
```

## ⚙️ Building the assets

`ezqt-app build-assets` compiles the files in `bin/fonts`, `bin/icons`,
`bin/images` and `bin/themes` and writes these files into `bin/` (or the
directory given with `--bin-path`):

| File                  | Purpose                                                                                        |
| :-------------------- | :--------------------------------------------------------------------------------------------- |
| `bin/resources.qrc`   | Qt resource list of the files above                                                            |
| `bin/resources_rc.py` | Compiled Qt resource module — registers `:/icons/` and `:/images/` with the Qt resource system |
| `bin/app_icons.py`    | Auto-generated class `AppIcons` — one attribute per file in `bin/icons/`                       |
| `bin/app_images.py`   | Auto-generated class `AppImages` — one attribute per file in `bin/images/`                     |
| `bin/app_iconsets.json` | Icons listed in `icons.embed` of `app.config.yaml` — see [Icon sets](icon-sets.md)           |

While you work, `ezqt-app watch-assets` rebuilds them each time one of these
files is added, removed or modified.

Build the assets **before** launching the application: the application then
starts without compiling anything, and `pyside6-rcc` is not needed at run time.
`init()` remains a fallback: it builds the assets only when they are missing or
out of date, and never rebuilds up-to-date assets.

!!! note "Built-in icons"
    The package icons (`Icons.cil_home`, …) are not copied into `bin/icons/`.
    Use `Icons` and `Images` for them; `AppIcons` and `AppImages` only list
    your own files.

## 🔗 Resource path format

All Qt resource paths use a single prefix segment:

```qss
:/icons/<filename>.png
:/images/<filename>.jpg
```

!!! warning "Old double-prefix paths are invalid"
    Prior versions emitted paths like `:/icons/icons/cil-3d.png`. This was a
    bug. The correct format is `:/icons/cil-3d.png`. Update any hard-coded
    paths in your QSS files or Python code accordingly.

## 🖼️ Using AppIcons and AppImages

`AppIcons` and `AppImages` are exported from `ezqt_app.shared.resources`.
They stand in for the classes generated in `bin/app_icons.py` and
`bin/app_images.py`: these files are loaded on the first attribute access,
from the bin directory set by `init()`. Nothing from `bin/` runs at import
time, so you can import the accessors at the top of any module, even before
`init()` runs and on the very first run.

With `bin/icons/my-icon.png` and `bin/images/my-logo.png`:

```python
from ezqt_app import init
from ezqt_app.shared.resources import AppIcons, AppImages

init()

icon_path = AppIcons.my_icon   # ":/icons/my-icon.png"
logo_path = AppImages.my_logo  # ":/images/my-logo.png"
```

Reading an attribute before `init()` (for example in a module-level constant)
works when the assets were already built. Otherwise it raises an
`AttributeError` that points to `ezqt-app build-assets`.

### Attribute names

Each file becomes one attribute, named after its path relative to
`bin/icons/` or `bin/images/`, without the extension:

| File                      | Attribute          |
| :------------------------ | :----------------- |
| `my-icon.png`             | `my_icon`          |
| `status/ok.png`           | `status_ok`        |
| `4k.png`                  | `_4k`              |
| `class.png`               | `class_`           |
| `icon.png` and `icon.svg` | `icon`, `icon_svg` |

Characters not allowed in a Python name become `_`. A name that starts with a
digit gets a leading `_`, and a Python keyword gets a trailing `_`. When two
files give the same name, the extension is added to the second one, then a
number.

## 📁 What is no longer in the QRC

Starting from this version, `config/` and `translations/` are no longer
embedded in `resources_rc.py`. Those assets are read directly from the
filesystem at runtime.

This reduces the compiled resource size and avoids stale embedded copies
diverging from the user's project files.

## ⚠️ Configuration strictness

Configuration files loaded from disk are now validated with strict schemas on
known sections. Keep project config keys aligned with the shipped templates.

For theme defaults, set `settings_panel.theme.default` in `app.config.yaml`.

## 📝 Custom `bin_path`

By default `init()` writes all generated assets to `<project_root>/bin/`.
Pass `bin_path` to choose a different directory:

```python
from ezqt_app import init

# Relative path — resolved against project_root (defaults to Path.cwd())
init(bin_path="binaries")

# Absolute path
from pathlib import Path
init(bin_path=Path("/opt/myapp/assets"))
```

The `bin_path` value is forwarded to `InitOptions.bin_path` and resolved in
`InitOptions.resolve()`. Relative values are made absolute by joining them
with `project_root`.

!!! note
    When using a custom `bin_path`, make sure your application code and
    `load_runtime_rc()` can locate the generated files. The path is stored
    in the runtime path registry and used automatically by the bootstrap
    sequence, but any hard-coded `bin/` references in your own code will
    need updating.

## ⚠️ ResourceCompilationError

If `pyside6-rcc` is not available on `PATH` when the assets are built,
a `ResourceCompilationError` is raised immediately instead of silently
producing an empty or broken resource module:

```text
ezqt_app.domain.errors.ResourceCompilationError: pyside6-rcc not found
```

This is an explicit failure — it prevents the application from starting with
broken Qt resources. See the
[Troubleshooting section](../getting-started.md#pyside6-rcc-not-found) in
Getting Started for the fix.

## 🔍 How `load_runtime_rc()` works

The bootstrap sequence calls `load_runtime_rc()` after its asset build step.
This function:

1. Loads `bin/resources_rc.py`, registering all Qt resources with the Qt
   resource system.
2. Points `AppIcons` at the class generated in `bin/app_icons.py`.
3. Points `AppImages` at the class generated in `bin/app_images.py`.

Each file is compiled again on every call, so a rebuilt file is never served
from a stale cache. You do not need to call `load_runtime_rc()` manually: it
is invoked by `init()`, and on the first attribute access of an accessor.

## ➡️ See also

- [Getting Started](../getting-started.md) — bootstrap and install
- [Asset catalog](../api/assets.md) — full embedded icons/images listing
- [Icon sets](icon-sets.md) — Lucide, Material and other Iconify sets
- [API Reference — Application Layer](../api/reference/application.md) — `InitOptions`, `InitService`
- [Examples](../examples/index.md) — working code snippets

## Font redistribution

EzQt App bundles unmodified DejaVu Sans Regular, Bold, Oblique and Bold Oblique
under the Bitstream Vera font license (DejaVu changes are public domain).
The distribution includes `resources/fonts/LICENSE-DejaVu.txt` and per-file
provenance and hashes in `resources/fonts/README.md`. These notices accompany
the wheel and source distribution; the fonts are not covered by the MIT license.

System Segoe UI is preferred when installed. When it is absent, Qt substitutes
the bundled DejaVu Sans. No Microsoft Segoe UI font files are distributed.
Custom fonts in `bin/fonts/` need their own redistribution permission.
