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

While you work, `ezqt-app watch-assets` rebuilds them each time one of these
files is added, removed or modified.

Build the assets **before** launching the application. When they exist,
`ezqt_app.shared.resources` loads them as soon as it is imported, so
`AppIcons` and `AppImages` are populated even in a module imported before
`init()`.

`init()` remains a fallback: it builds the assets only when they are missing
or out of date, and never rebuilds up-to-date assets.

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

`AppIcons` and `AppImages` are module-level variables exported from
`ezqt_app.shared.resources`. They are loaded from `bin/app_icons.py` and
`bin/app_images.py` when the module is imported, and reloaded by `init()` via
`load_runtime_rc()`. They are `None` while the assets have never been built.

### Recommended pattern

With `bin/icons/my-icon.png` and `bin/images/my-logo.png`, build the assets
once (`ezqt-app build-assets`), then import the accessors anywhere:

```python
from ezqt_app import init
from ezqt_app.shared.resources import AppIcons, AppImages

init()

icon_path = AppIcons.my_icon   # ":/icons/my-icon.png"
logo_path = AppImages.my_logo  # ":/images/my-logo.png"
```

### When the assets were not built before the first run

If the assets were never built and you import `AppIcons` at the top of a module
that is loaded before `init()` runs, you capture the initial `None` value:

```python
# top_level_module.py — loaded before init() is called
from ezqt_app.shared.resources import AppIcons  # AppIcons is None here

init()  # too late — AppIcons in this module is still None
print(AppIcons.my_icon)  # AttributeError: 'NoneType' object has no attribute 'my_icon'
```

Run `ezqt-app build-assets` once to fix it, or use one of these patterns:

=== "Module-level attribute access (safest)"

    ```python
    from ezqt_app.shared import resources

    init()
    icon_path = resources.AppIcons.my_icon  # resolved at access time, always live
    ```

=== "Import after `init()`"

    ```python
    from ezqt_app import init

    init()

    from ezqt_app.shared.resources import AppIcons  # safe — init() already ran
    icon_path = AppIcons.my_icon
    ```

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

1. Reloads `bin/resources_rc.py` into `sys.modules`, registering all Qt
   resources with the Qt resource system.
2. Loads `bin/app_icons.py` and assigns its `AppIcons` class to
   `ezqt_app.shared.resources.AppIcons`.
3. Loads `bin/app_images.py` and assigns its `AppImages` class to
   `ezqt_app.shared.resources.AppImages`.

You do not need to call `load_runtime_rc()` manually — it is invoked
automatically as part of `init()`.

## ➡️ See also

- [Getting Started](../getting-started.md) — bootstrap and install
- [Asset catalog](../api/assets.md) — full embedded icons/images listing
- [API Reference — Application Layer](../api/reference/application.md) — `InitOptions`, `InitService`
- [Examples](../examples/index.md) — working code snippets
