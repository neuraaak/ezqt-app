---
hide:
  - navigation
  - toc
---

<div class="ez-hero" markdown>

![](assets/branding/logo.svg){ .ez-hero__logo width="128" }

# EzQt App

A PySide6 desktop application with its menu, settings and themes, from one command.
{ .ez-hero__tagline }

[Get started](getting-started.md){ .md-button .md-button--primary }
[Build your own project](examples/index.md#build-your-own-project){ .md-button }

<div class="ez-hero__flow" markdown>

1. [`ezqt-app init`](cli/index.md)
2. [`add_menu("Home")`](getting-started.md#step-4-add-pages)
3. [Your application](examples/index.md#build-your-own-project)

</div>

</div>

--8<-- "includes/startup-demo.md"

The terminal and the window are captured from a real run, each time this site is built.
{ .ez-demo__caption }

**EzQt App** — a PySide6 framework to bootstrap and structure desktop applications: a window with a side menu and a settings panel, themes, configuration files, translations and reusable services.

[![PyPI version](https://img.shields.io/pypi/v/ezqt-app?style=flat&logo=pypi&logoColor=white&cacheSeconds=900)](https://pypi.org/project/ezqt-app/)
[![Python versions](https://img.shields.io/pypi/pyversions/ezqt-app?style=flat&logo=python&logoColor=white&cacheSeconds=900)](https://pypi.org/project/ezqt-app/)
[![PyPI status](https://img.shields.io/pypi/status/ezqt-app?style=flat&logo=pypi&logoColor=white&cacheSeconds=900)](https://pypi.org/project/ezqt-app/)
[![License](https://img.shields.io/badge/license-MIT-green?style=flat&logo=github&logoColor=white&cacheSeconds=900)](https://github.com/neuraaak/ezqt-app/blob/main/LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/neuraaak/ezqt-app/01-ci.yml?style=flat&label=CI&logo=githubactions&logoColor=white&cacheSeconds=900)](https://github.com/neuraaak/ezqt-app/actions/workflows/01-ci.yml)
[![Docs](https://img.shields.io/badge/docs-Github%20Pages-blue?style=flat&logo=materialformkdocs&logoColor=white&cacheSeconds=900)](https://neuraaak.github.io/ezqt-app/)
[![uv](https://img.shields.io/badge/package%20manager-uv-DE5FE9?style=flat&logo=uv&logoColor=white&cacheSeconds=900)](https://github.com/astral-sh/uv)
[![linter](https://img.shields.io/badge/linter-ruff-orange?style=flat&logo=ruff&logoColor=white&cacheSeconds=900)](https://github.com/astral-sh/ruff)
[![type checker](https://img.shields.io/badge/type%20checker-ty-orange?style=flat&logo=astral&logoColor=white&cacheSeconds=900)](https://github.com/astral-sh/ty)
[![tests](https://img.shields.io/badge/tests-pytest-0A9EDC?style=flat&logo=pytest&logoColor=white&cacheSeconds=900)](https://github.com/pytest-dev/pytest)

## 🚀 Quick start

Install from PyPI, then follow [Getting started](getting-started.md) to open your first window in a few minutes.

=== "uv"

    ```bash
    uv add ezqt-app
    ```

=== "pip"

    ```bash
    pip install ezqt-app
    ```

Create the project files, then start the application they contain:

```bash
ezqt-app init
python main.py
```

To choose the size, the theme and the language of the window, use the [project generator](examples/index.md#build-your-own-project).

## ✨ Key features

- **Ready-made window** — header, side menu, pages, settings panel and bottom bar, each [optional](guides/modular-ui.md)
- **Themes** — three presets in dark and light, which users change in the settings panel
- **Project setup** — `ezqt-app init` writes the configuration, themes, translations and Qt resources
- **Configuration** — YAML files checked by a strict schema, saved with their comments
- **Translations** — `.ts` files compiled on the fly, language change without restart, optional automatic translation
- **Icons** — Lucide included, and [other icon sets](guides/icon-sets.md) on demand
- **Services with explicit contracts** — [hexagonal architecture](architecture.md), typed API

## 📚 Documentation

<div class="grid cards" markdown>

- :material-rocket-launch: **[Getting started](getting-started.md)**

    ---

    Install the package, create a project and open its window.

- :material-lightbulb-on: **[Concepts](concepts/index.md)**

    ---

    How the package is organized and why.

- :material-map: **[User guides](guides/index.md)**

    ---

    One page per task: window layout, themes, icons, resources, logs.

- :material-api: **[API reference](api/index.md)**

    ---

    Application, configuration, translation and UI services.

- :material-image-multiple: **[Asset catalog](api/assets.md)**

    ---

    Every bundled icon and image, with its Python name.

- :material-console: **[CLI reference](cli/index.md)**

    ---

    The `ezqt-app` command: projects, assets, icons, translations.

- :material-code-braces: **[Examples](examples/index.md)**

    ---

    A project generator and code to copy.

- :material-graph: **[Architecture](architecture.md)**

    ---

    Import graph of the package, generated from code.

- :material-shield-check: **[Coverage](coverage.md)**

    ---

    Test coverage report of the package.

- :material-history: **[Changelog](changelog.md)**

    ---

    Released versions and their changes.

</div>

## 📋 Requirements

- Python >= 3.13
- PySide6 >= 6.11, < 7
- A graphical desktop session to display windows

## ⚖️ License

[MIT](https://github.com/neuraaak/ezqt-app/blob/main/LICENSE)
