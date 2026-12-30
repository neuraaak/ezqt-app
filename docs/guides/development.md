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

See the [translation dependency policy](dependencies.md) for retained legacy
dependencies and the evaluation of replacement candidates.

## Documentation

```bash
uv run poe docs-coverage
uv run poe docs-build
uv run poe docs
```

The coverage report is a documentation input. `docs-build` refreshes the
architecture graph and the assets catalog, captures the application window, then
builds the site in strict mode.

The pictures of the window are not committed: `uv run poe docs-captures` runs
`ezqt-app init` and `docs/examples/first_app/main.py`, and saves what Qt paints to
`docs/assets/window/`. It also records the terminal session of the demo in
`docs/examples/first_app/session.txt`, which is committed. The demo and the project
generator come from `.scripts/dev/generate_docs_widgets.py`. After a change to the
example, to the messages printed at startup or to the shipped configuration, run
`docs-captures`, then `uv run poe docs-widgets`, and commit the session and the
fragments in `includes/`.
Release history is generated from commits by the documentation workflow;
reference pages describe the current API and commands.

## CI and release

The numbered workflows run the same Poe tasks and test Python 3.13, 3.14 and 3.15 on
Ubuntu and Windows. The same suite runs on macOS for pull requests, without blocking.
Release tags are immutable. Configure the PyPI trusted publisher for
`03-publish.yml` and the `pypi` environment before publishing.

To recover a failed PyPI upload, dispatch `03-publish.yml` with the immutable
version tag as the selected ref (for example `gh workflow run 03-publish.yml
--ref v7.0.1 -f tag_action=create`). Every publishing run verifies that the
selected ref is the version tag and the checkout matches the commit behind `v<project.version>` before building. A
missing tag or a different commit fails validation. Use `preview` for builds
from other revisions; never move a release tag to recover an upload.

See [Testing](testing.md) and the [API reference](../api/index.md).

The site uses Zensical with the compatible `mkdocs.yml` configuration. Search
and section indexes are built in; mkdocstrings generates the API reference.
Coverage is embedded from `docs/coverage/report/`. Versioned deployments use
the Zensical-compatible `squidfunk/mike` fork in the separate `deploy` group
(pinned in `uv.lock`) until Zensical provides native versioning.

`02-tag-sync` dispatches `03-publish` as a separate workflow run using
`GITHUB_TOKEN` with `actions: write`. Follow that run for build, upload and
documentation results. `03-publish` revalidates every dispatch, checks the
expected commit when supplied, and enables PyPI attestations from the direct
OIDC publisher. Release docs run only after a successful upload; preview builds
also exercise docs without pushing. The `skip` path deploys docs from `02`.

Between releases, the docs workflow refreshes `/unreleased/` from main and
removes the previous `dev` snapshot after a successful deployment. Release docs
remain under `/<version>/`, with `/latest/` pointing to the latest release.
