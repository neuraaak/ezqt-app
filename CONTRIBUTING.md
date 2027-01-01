# Contributing to EzQt-App

All contributors must open a **pull request** targeting `main`, including for
documentation changes. Only the repository owner may commit or push directly
to `main`.

## Start a change

1. Check existing issues and pull requests for related work. For a large
   change, discuss the proposed behavior before implementing it.
2. Fork the repository if you need write access. In your clone, create a
   branch from the latest `main` and keep it focused on one change.
3. Install [uv](https://docs.astral.sh/uv/) and run these commands from the
   repository root.

```sh
uv sync --locked --group dev
uv run poe check
```

## Verify your change

Add a regression test for a bug fix. Update examples and documentation when
behavior changes. Run `uv run poe check` again before submitting code and
`uv run poe docs-build` when you change the documentation site.

Edit logos and the favicon in `assets/branding/`. Both `uv run poe docs` and
`uv run poe docs-build` copy them to `docs/assets/branding/` before Zensical
starts. Restart the preview after changing the originals.

For changes to application startup, launch a minimal PySide6 app with a fresh
configuration directory. Check both first launch and restart.

## Open a pull request

Use English and [Conventional Commits](https://www.conventionalcommits.org/)
for commit messages. Push your branch and open a pull request against `main`.
Include the following so reviewers can reproduce your results.

- The problem, the proposed change and any related issue.
- Steps to verify the behavior, including the expected result.
- Checks you ran, their results and any checks you skipped with the reason.

Follow [SECURITY.md](SECURITY.md) for private vulnerability reports. Remove
credentials and personal data from logs and examples before sharing them.
