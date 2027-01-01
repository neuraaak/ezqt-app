# EzQt-App

[![PyPI version](https://img.shields.io/pypi/v/ezqt-app?style=flat&logo=pypi&logoColor=white&cacheSeconds=900)](https://pypi.org/project/ezqt-app/)
[![Python versions](https://img.shields.io/pypi/pyversions/ezqt-app?style=flat&logo=python&logoColor=white&cacheSeconds=900)](https://pypi.org/project/ezqt-app/)
[![PyPI status](https://img.shields.io/pypi/status/ezqt-app?style=flat&logo=pypi&logoColor=white&cacheSeconds=900)](https://pypi.org/project/ezqt-app/)
[![License](https://img.shields.io/badge/license-MIT-green?style=flat&logo=github&logoColor=white&cacheSeconds=900)](https://github.com/neuraaak/ezqt-app/blob/main/LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/neuraaak/ezqt-app/01-ci.yml?style=flat&label=CI&logo=githubactions&logoColor=white&cacheSeconds=900)](https://github.com/neuraaak/ezqt-app/actions/workflows/01-ci.yml)
[![Docs](https://img.shields.io/badge/docs-Github%20Pages-blue?style=flat&logo=materialformkdocs&logoColor=white&cacheSeconds=900)](https://neuraaak.github.io/ezqt-app/)
[![uv](https://img.shields.io/badge/package%20manager-uv-DE5FE9?style=flat&logo=uv&logoColor=white&cacheSeconds=900)](https://github.com/astral-sh/uv)
[![linter](https://img.shields.io/badge/linter-ruff-orange?style=flat&logo=ruff&logoColor=white&cacheSeconds=900)](https://github.com/astral-sh/ruff)
[![type checker](https://img.shields.io/badge/type%20checker-ty-orange?style=flat&logo=astral&logoColor=white&cacheSeconds=900)](https://github.com/astral-sh/ty)

<img src="https://raw.githubusercontent.com/neuraaak/ezqt-app/main/assets/branding/logo.svg" alt="EzQt-App logo" width="128">

**EzQt-App** is a PySide6 framework to bootstrap and structure desktop applications with a ready-to-use shell, configuration workflow, translation support, and reusable UI components.

## 🚀 Quick start

Install with uv:

```bash
uv add ezqt-app
```

Install with pip:

```bash
pip install ezqt-app
```

From source:

```bash
git clone https://github.com/neuraaak/ezqt-app.git
cd ezqt_app
pip install .
```

Minimal application:

```python
import sys
from ezqt_app import EzApplication, EzQt_App, init

init()
app = EzApplication(sys.argv)
window = EzQt_App().build()
window.show()
sys.exit(app.exec())
```

## ✨ Key features

- Application bootstrap: init, assets generation, and project setup workflows
- Modular services: config, settings, runtime, translation, and UI orchestration
- Hexagonal architecture: domain contracts, service adapters, and clean boundaries
- Translation stack: .ts loading + .qm lifecycle, EzTranslator interceptor, non-blocking auto-translation
- Built-in CLI: commands for project init/create, docs, info, and translation conversion
- Typed codebase: Python 3.13+ with strict linting/typing toolchain

## 📚 Documentation

- [Getting Started](https://neuraaak.github.io/ezqt-app/getting-started/) - Installation, bootstrap, and first app
- [User Guides](https://neuraaak.github.io/ezqt-app/guides/) - Development, testing, and styling guidance
- [API Reference](https://neuraaak.github.io/ezqt-app/api/) - Service- and architecture-oriented API documentation
- [CLI Reference](https://neuraaak.github.io/ezqt-app/cli/) - Command-line utilities and command options
- [Examples](https://neuraaak.github.io/ezqt-app/examples/) - Practical usage snippets for common scenarios
- [Concepts](https://neuraaak.github.io/ezqt-app/concepts/) - Architecture rationale and design decisions

## 🖥️ CLI commands

```bash
ezqt-app init [--force] [--verbose] [--no-main]
ezqt-app create [--template basic|advanced] [--name my_app] [--verbose]
ezqt-app convert
ezqt-app docs
ezqt-app info
ezqt-app build-assets [--bin-path bin] [--force]
ezqt-app watch-assets [--bin-path bin] [--interval 0.5]
ezqt-app --version
```

See the full [CLI reference](https://neuraaak.github.io/ezqt-app/cli/).

## 🧪 Testing

```bash
# Install development dependencies
uv sync --group dev

# Run tests
uv run poe test

# Unit tests only
uv run poe test-unit

# With the coverage gate
uv run poe test-ci

# Full quality gate
uv run poe check
```

See the [testing guide](https://neuraaak.github.io/ezqt-app/guides/testing/).

## 📋 Requirements

- Python >= 3.13 (3.13, 3.14 and 3.15 are tested)
- PySide6 >= 6.11, < 7

## ⚖️ License

MIT License - see [LICENSE](LICENSE) for details.

## 🔗 Links

- Repository: [github.com/neuraaak/ezqt-app](https://github.com/neuraaak/ezqt-app)
- Issues: [github.com/neuraaak/ezqt-app/issues](https://github.com/neuraaak/ezqt-app/issues)
- Documentation: [neuraaak.github.io/ezqt-app](https://neuraaak.github.io/ezqt-app/)
- PyPI: [pypi.org/project/ezqt-app](https://pypi.org/project/ezqt-app/)
- Changelog: [neuraaak.github.io/ezqt-app/changelog](https://neuraaak.github.io/ezqt-app/changelog/)
