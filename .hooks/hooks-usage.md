# Git hooks

All hooks are local and run through the project environment. After installing
the development group, run `uv run pre-commit install`.

The hooks validate merge markers and YAML/TOML syntax, format and lint Python,
run ty and import contracts, and synchronize `_version.py` when `pyproject.toml`
changes. YAML validation accepts MkDocs tags without executing constructors.
Pyright and the full test suite run through `uv run poe check` and CI.

Run all hooks manually with `uv run pre-commit run --all-files`. If a hook changes
a file, review its diff, stage it again and retry the commit.
