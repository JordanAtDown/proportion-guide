# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Proportion Guide is a Blender 5.3 extension, currently an empty skeleton. Do not infer features
from the project name; wait for them to be specified.

## Commands

```bash
make check     # lint + test + build, exactly what CI runs
make format    # fix lint and formatting
make test
make build     # validate, zip into dist/, then import-check the zip
make notes     # preview the notes of the next release
```

Single test (`-k` matches on the test name):

```bash
uv run --isolated --no-project --python 3.13 --with bpy==5.3.0 python -B -m unittest discover -s tests -k test_refusals -v
```

These two change things outside the repository, so run them only when asked:

- `make install` installs the extension into the user's real Blender preferences.
- `make release VERSION=X.Y.Z` commits, tags and pushes, which publishes a public GitHub release.

## Architecture

**Two Python environments.** `.venv` (`uv sync`) holds Ruff and `fake-bpy-module`, which is stubs
for editor completion: tests cannot run there. Tests, validation and build run in an isolated uv
environment with the real `bpy` wheel, so no Blender installation is needed.
`tools/blender_ext.py` forwards to the extension tool shipped inside that wheel. Only
`make install` uses an installed Blender, set by `BLENDER` in the git-ignored `local.mk`; it may
be a Windows `blender.exe` called from WSL.

**Release pipeline.** `tools/release.py` bumps the version in the manifest, dates the changelog,
commits, tags and pushes. The `v*` tag triggers `release.yml`, which reuses `ci.yml` as its build
job and publishes the zip with that version's changelog section as release text. `release.py` runs
on the system `python3`, so keep it to the standard library.

## Rules

- Only `proportion_guide/` goes into the zip. Use relative imports there: Blender loads installed
  extensions under a different package name.
- `proportion_guide/blender_manifest.toml` holds the only release version; the one in
  `pyproject.toml` is a placeholder.
- A change visible to users of the extension adds a line under `## [Non publié]` in
  `CHANGELOG.md`, in the same commit. `tools/release.py` parses and rewrites that heading: do not
  rename it or date a section by hand.
- Documentation and changelog are in French; code, comments and Blender UI strings in English.
  Reply to the user in French.
- `README.md` is for users of the extension, `CONTRIBUTING.md` for developers.

## Upgrading Blender

Update together: `BPY_VERSION` and the `--python` version in `BPY` (Makefile),
`blender_version_min` (manifest), `requires-python` and `target-version` (`pyproject.toml`), and
the versions written in this file, `README.md` and `CONTRIBUTING.md`.
