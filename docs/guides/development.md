# How to set up a development environment

Use Python 3.14 for development and retain compatibility with Python 3.13.
Install uv and Git, then run:

```bash
git clone https://github.com/neuraaak/ezqt-app.git
cd ezqt-app
uv sync --frozen --group dev
uv run pre-commit install
uv run poe check
```

Dependencies and Poe tasks live in `pyproject.toml`. Development groups include
the test and documentation groups; they are not published as package extras.
The requirements files mirror these declarations for pip-based installations.

## Daily commands

| Command               | Purpose                                                            |
| --------------------- | ------------------------------------------------------------------ |
| `uv run poe check`    | Format check, lint, both type checkers, import contracts and tests |
| `uv run poe format`   | Format source and tests                                            |
| `uv run poe lint-fix` | Apply lint fixes                                                   |
| `uv run poe security` | Bandit and dependency vulnerability audit                          |
| `uv run poe test-ci`  | Full tests with a 70% coverage gate                                |
| `uv run poe version`  | Synchronize `_version.py` from `pyproject.toml`                    |
| `uv run poe build`    | Build wheel and source distribution                                |

Comments, Google-style docstrings, CLI help and documentation are written in
English. Python modules retain the section markers and import grouping used
throughout the source tree.

## Documentation

```bash
uv run poe docs-coverage
uv run poe docs-build
uv run poe docs
```

The coverage report is a documentation input. `docs-build` refreshes the
architecture graph and the assets catalog, then builds the site in strict mode.
Release history is generated from commits by the documentation workflow;
reference pages describe the current API and commands.

## CI and release

The numbered workflows run the same Poe tasks and test Python 3.13 and 3.14.
Release tags are immutable. Configure the PyPI trusted publisher for
`03-publish.yml` and the `pypi` environment before publishing.

See [Testing](testing.md) and the [API reference](../api/index.md).
