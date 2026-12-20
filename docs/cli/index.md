# CLI reference

`ezqt-app` is the command-line interface for **EzQt App**. It exposes project
initialization, template creation, translation conversion and utility commands.
It is built with [Typer](https://typer.tiangolo.com/).

## 💻 Usage

```bash
ezqt-app [OPTIONS] COMMAND [ARGS]...
```

## ⚙️ Global options

| Option      | Short | Description                |
| :---------- | :---- | :------------------------- |
| `--version` | `-v`  | Show the version and exit  |
| `--help`    | `-h`  | Show help message and exit |

## 📋 Commands

| Command                              | Description                                               |
| :----------------------------------- | :-------------------------------------------------------- |
| [`init`](#ezqt-init)                 | Initialize project assets and configuration               |
| [`create`](#ezqt-create)             | Create a new project from a template                      |
| [`convert`](#ezqt-convert)           | Convert translation `.ts` files to Qt binary `.qm` format |
| [`docs`](#ezqt-docs)                 | Open the online documentation                             |
| [`info`](#ezqt-info)                 | Show whether the current project is initialized           |
| [`build-assets`](#ezqt-build-assets) | Compile the project assets in `bin/`                      |
| [`watch-assets`](#ezqt-watch-assets) | Rebuild the project assets when they change               |
| [`icons add`](#ezqt-icons-add)       | Download Iconify icon sets into `bin/iconsets/`           |
| [`icons list`](#ezqt-icons-list)     | List the icon sets available to the project               |

<a id="ezqt-init"></a>

## 🔧 `ezqt-app init`

Initialize project assets and configuration.

```bash
ezqt-app init [OPTIONS]
```

| Option      | Short | Description                       |
| :---------- | :---- | :-------------------------------- |
| `--force`   | `-f`  | Force overwrite of existing files |
| `--verbose` | `-v`  | Verbose output                    |
| `--no-main` |       | Skip `main.py` generation         |

<a id="ezqt-create"></a>

## 🔧 `ezqt-app create`

Create a new project from a template.

```bash
ezqt-app create [OPTIONS]
```

| Option       | Short | Description    |
| :----------- | :---- | :------------- |
| `--template` | `-t`  | Template type  |
| `--name`     | `-n`  | Project name   |
| `--verbose`  | `-v`  | Verbose output |

<a id="ezqt-convert"></a>

## 🔧 `ezqt-app convert`

Convert translation `.ts` files to Qt binary `.qm` format using Qt's
`lrelease` compiler (provided by PySide6). Each output is checked with
`QTranslator` before replacing an existing catalog. The command exits with
code 1 if any catalog fails or no source catalogs are found.

```bash
ezqt-app convert
```

No options.

<a id="ezqt-docs"></a>

## 🔧 `ezqt-app docs`

Open the documentation matching the installed package version in the default
browser. When no browser can be
opened, the URL is printed instead.

```bash
ezqt-app docs
```

No options.

<a id="ezqt-info"></a>

## 🔧 `ezqt-app info`

Show whether the current directory is an initialized EzQt_App project: overall
status (`initialized`, `partial` or `not_initialized`) and the presence of
`bin/`, `bin/resources.qrc`, `bin/config/app.config.yaml`, `main.py`, `assets/`
and `tests/`.

```bash
ezqt-app info
```

No options.

<a id="ezqt-build-assets"></a>

## 🔧 `ezqt-app build-assets`

Compile the files in `bin/fonts`, `bin/icons`, `bin/images` and `bin/themes`
into `bin/resources.qrc`, `bin/resources_rc.py`, `bin/app_icons.py` and
`bin/app_images.py`. Nothing is rebuilt when these files are already up to
date. Requires `pyside6-rcc` on `PATH`.

It also copies the icons listed in `icons.embed` of `app.config.yaml` into
`bin/app_iconsets.json` (see [Icon sets](../guides/icon-sets.md)).

```bash
ezqt-app build-assets [OPTIONS]
```

| Option       | Short | Description                               |
| :----------- | :---- | :---------------------------------------- |
| `--bin-path` | `-b`  | Assets directory (default: `./bin`)       |
| `--force`    | `-f`  | Rebuild even if the assets are up to date |

<a id="ezqt-watch-assets"></a>

## 🔧 `ezqt-app watch-assets`

Build the assets, then rebuild them each time a file is added, removed or
modified in `bin/fonts`, `bin/icons`, `bin/images` or `bin/themes`. Stop it
with `Ctrl+C`. Restart the application to pick up a new build.

```bash
ezqt-app watch-assets [OPTIONS]
```

| Option       | Short | Description                                        |
| :----------- | :---- | :------------------------------------------------- |
| `--bin-path` | `-b`  | Assets directory (default: `./bin`)                |
| `--interval` | `-i`  | Seconds between two change checks (default: `0.5`) |

<a id="ezqt-icons-add"></a>

## 🔧 `ezqt-app icons add`

Download one or more icon sets from Iconify (npm packages
`@iconify-json/<set>`) into `bin/iconsets/<set>.json`, with their author and
license in `bin/iconsets/<set>.info.json`. Browse the sets at
<https://icon-sets.iconify.design/>. Needs network access; the application
itself then works offline.

```bash
ezqt-app icons add SET... [OPTIONS]
```

| Option       | Short | Description                         |
| :----------- | :---- | :---------------------------------- |
| `--bin-path` | `-b`  | Assets directory (default: `./bin`) |

<a id="ezqt-icons-list"></a>

## 🔧 `ezqt-app icons list`

List the sets of `bin/iconsets/` and the sets bundled with ezqt_app (Lucide),
with their license.

```bash
ezqt-app icons list [OPTIONS]
```

## 🧪 Examples

```bash
# Initialize a new project
ezqt-app init --verbose

# Bootstrap with force overwrite
ezqt-app init --force --no-main

# Create a project from the basic template
ezqt-app create --template basic --name my_app

# Open the online documentation
ezqt-app docs

# Convert translation files
ezqt-app convert

# Compile the assets once, or keep them compiled while you work
ezqt-app build-assets
ezqt-app watch-assets

# Add Material Symbols and Material Design Icons to the project
ezqt-app icons add material-symbols mdi

# Check the project status
ezqt-app info
```

## Troubleshooting

| Issue                      | Solution                                                           |
| :------------------------- | :----------------------------------------------------------------- |
| `ezqt-app` not found       | Reinstall the package in the active environment: `uv sync`         |
| Init fails in wrong folder | Run command from project root                                      |

??? note "CLI source"
    CLI implementation: `src/ezqt_app/cli/main.py`
