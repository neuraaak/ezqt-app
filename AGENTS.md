# AGENTS.md — ezqt-app

Standalone reference for agents working in this repository. Read it before
making changes; no separate manifests or agent profiles are required.

## Project identity

| Field                 | Value                                                            |
| --------------------- | ---------------------------------------------------------------- |
| Distribution / import | `ezqt-app` / `ezqt_app`                                          |
| Python                | 3.14 for development; retain compatibility with 3.13             |
| License               | MIT                                                              |
| Purpose               | PySide6 framework to bootstrap modern desktop applications       |
| CLI                   | `ezqt-app` → `ezqt_app.cli.main:main`                            |
| Repository            | <https://github.com/neuraaak/ezqt-app>                            |
| Documentation         | <https://neuraaak.github.io/ezqt-app/>                            |
| PyPI                  | <https://pypi.org/project/ezqt-app/>                              |

`pyproject.toml` is the source of truth for metadata, dependencies and tooling.
Its version is synchronized to `_version.py` by `uv run poe version` and the
version hook; `__init__.py` re-exports it. Do not hardcode versions elsewhere.

## Architecture

### Hexagonal layered architecture

```text
ezqt_app.cli        # Typer: init, create, convert, docs, info, --version
  ↓
ezqt_app.widgets    # Application window, core and extended widgets
  ↓
ezqt_app.services   # Adapters: bootstrap, config, settings, translation, UI
  ↓
ezqt_app.domain     # Ports (protocols), models, results and errors
  ↓
ezqt_app.shared     # Shared types and generated Qt resources
  ↓
ezqt_app.utils      # Printer, diagnostics, runtime paths, Qt helpers
```

Import-linter enforces this descending layer order. Services implement the
domain ports; keep that boundary when adding a service.

### Source layout

```text
src/ezqt_app/
├── __init__.py          # Public re-exports and __all__
├── _version.py          # Synced from pyproject.toml
├── py.typed             # PEP 561 marker
├── app.py / main.py     # Application window and bootstrap entry points
├── cli/
│   ├── main.py          # Typer application and process entry point
│   ├── _console.py      # Shared Rich console
│   └── commands/        # _create_qm_files, _docs, _info, _runner
├── domain/              # errors, models, ports, results
├── services/            # application, bootstrap, config, runtime, settings,
│                        # translation, ui
├── shared/
├── utils/
├── widgets/             # core, custom_grips, extended
└── resources/           # Bundled config, fonts, icons, themes, templates

tests/unit/             # Services, utils and widgets
tests/integration/      # CLI contracts, application and service flows
tests/tooling/          # Validators and release workflow checks
.scripts/dev/           # Version sync, architecture graph, assets catalog,
                        # validators
```

## Validation commands

Use uv and the existing Poe tasks; do not introduce a parallel task runner.

```bash
uv sync --frozen --group dev
uv run poe check         # format-check → lint → typecheck → imports → test
uv run poe format        # Ruff formatting
uv run poe lint-fix      # Ruff fixes
uv run poe test-unit     # Unit tests only
uv run poe test-ci       # Full suite with a 70% coverage gate
uv run poe security      # Bandit and dependency vulnerability audit
uv run poe docs-coverage # Coverage input for the documentation
uv run poe docs-build    # Refresh graph and assets catalog, build strict docs
uv run poe build         # Wheel and sdist
```

`typecheck` runs Pyright and ty. `imports` runs import-linter with the required
source path. Install hooks with `uv run pre-commit install`; run them manually
with `uv run pre-commit run --all-files`. Review and stage hook fixes before
retrying a commit. Never bypass hooks without an explicit user request.

Tests default to `QT_QPA_PLATFORM=offscreen`. Reuse the shared QApplication
fixtures from `tests/conftest.py`. CLI tests use Typer's `CliRunner`; mock
browsers, project bootstrap and interactive prompts. Available markers are
`unit`, `integration`, `robustness`, `slow`, `qt`, `wizard`, `config` and `cli`.

Validate source changes with `uv run poe check`, and test both Python 3.13 and
3.14 for compatibility changes. Use a separate `UV_PROJECT_ENVIRONMENT` for the
second interpreter. Coverage gates belong in `test-ci`, not global settings.

## Code conventions

| Rule              | Convention                                                           |
| ----------------- | -------------------------------------------------------------------- |
| Formatting        | Ruff, 88 columns, double quotes                                      |
| Language          | English comments, docstrings, CLI help and documentation             |
| Internal methods  | `_snake_case`                                                        |
| Internal modules  | Leading underscore                                                   |
| Public API        | Explicit `__all__`; preserve existing top-level imports              |
| Imports           | Standard library, third-party, then local; sorted within groups      |
| Type-only imports | `TYPE_CHECKING` when runtime evaluation is unnecessary               |
| Typing            | Native generics, union syntax and standard-library `typing.override` |
| Filesystem        | `pathlib.Path`                                                       |
| Docstrings        | Existing Google style                                                |
| Comments          | Explain non-obvious reasons; retain established section markers      |

Preserve the runtime behavior of public type aliases. Converting a union alias
to a PEP 695 `type` statement changes its runtime representation: check callers
and compatibility before doing so.

## Dependencies and packaging

- Runtime dependencies live in `[project.dependencies]`; development tools use
  PEP 735 groups, with `dev` including `test` and `docs`.
- Reuse existing dependencies and helpers before adding another dependency.
- Services must not import a CLI framework at module level; the CLI enables
  interactive prompts through `INTERACTIVE_PROMPTS` while a command runs.
- Use Hatchling; preserve PEP 639 license metadata and the PEP 561 marker.
- Wheels include the bundled resources (config, themes, templates, icons).
- Inspect real wheel and sdist contents after packaging changes. Exclude local
  agent state, instruction files and development configuration from distributions.

## Documentation and releases

Reference pages describe the current API and commands. Release history belongs
in commit/PR explanations and the changelog generated by the docs workflow.
Update usage in place rather than adding migration narratives to reference pages.

The release chain is `00-install-deps` → `01-ci` → `02-tag-sync` → `03-publish` →
`04-docs`. Keep local commands and CI tasks aligned. The CI test matrix covers
Python 3.13, 3.14 and 3.15 on Ubuntu and Windows, with headless Qt.
`06-macos` runs the same suite on macOS for pull requests, without blocking.

Release tags are immutable. Publish/deploy gates use the `tag_action` input;
manual runs default to preview. PyPI uses OIDC with the `03-publish.yml` trusted
publisher and the `pypi` environment. Do not publish, deploy, push or move remote
tags without user authorization.

## Working rules

- Read affected code, callers, tests and configuration before editing.
- Make the smallest complete change; preserve validation, error handling and
  Qt behavior. Avoid unrelated refactors and speculative abstractions.
- Add a focused regression check for non-trivial behavior changes.
- Keep secrets out of output, source, commits and distributions.
- Commit only when requested. Use English Conventional Commits matching the
  repository history, with one logical change per commit.
- Review staged changes before committing. Do not add assistant attribution or
  co-author trailers. Use Bash with a heredoc for commit messages on Windows.
- Preserve unrelated user edits and report validation limits accurately.
