# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Sculpt Guides is a Blender extension (3.6 LTS and newer, developed on 5.3) that draws proportion
guides over the 3D view, for sculpting a head. A guide is of one kind: a single line, or a division
into equal parts (half, thirds, or 2 to 6 parts) between two bounds, a circle (alone, or with lines
across it), a cross, or a tilted line (these are 2D guides); or a sphere (which can be stretched into an ellipsoid) or a cube, cut or not into slices (these are volumes). Guides
are independent layers. Do not add features beyond what has been specified: ask first.

## Documentation

`docs/` explains how the extension is built. Read the one matching your task before changing code:

- `docs/architecture.md`: folders, direction of dependencies, the path of a guide from storage to screen.
- `docs/guide-kinds.md`: the `GuideKind` abstraction (kinds, capabilities, `Drawing`/`Sight`, registry)
  and the checklist to add a kind of guide.

A change to the structure or to the contract of a base class updates these documents in the same
commit. `.claude/rules/guide-kinds.md` repeats the essentials when you touch the files concerned.

## Commands

```bash
make check     # ci + compat-legacy: run it before calling a change done
make ci        # lint + test + build + compat, exactly what CI runs
make format    # fix lint and formatting
make hooks     # enable .githooks/pre-commit, which runs make check before each commit
make test
make build     # validate, both zips into dist/, import-check the extension one
make compat    # tests and zip imports on 4.2
make compat-legacy  # tests and legacy zip on 3.6, local only: GitHub cannot download that bpy
make notes     # preview the notes of the next release
```

Single test (`-k` matches on the test name):

```bash
uv run --isolated --no-project --python 3.13 --with bpy==5.3.0 python -B -m unittest discover -s tests -k test_refusals -v
```

Do not skip the pre-commit hook (`--no-verify`) unless asked.

**Only when asked**, as these change things outside the repository:

- `make install` installs the extension into the user's real Blender preferences.
- `make release VERSION=X.Y.Z` commits, tags and pushes, which publishes a public GitHub release
  (and the version on extensions.blender.org, once the repository has its token).
  It requires `main`, a clean working tree and a non-empty unreleased changelog section.

## Architecture

All in `proportion_guide/` (details in `docs/architecture.md`):

| Folder / module | Role                                                                          |
| --------------- | ----------------------------------------------------------------------------- |
| `core/`         | **No `bpy`.** Shared maths: `geometry` (views, planes), `view` (which view a 3D view shows), `screen` (pixel shapes), `pictograms` (button icons) |
| `kinds/`        | **No `bpy`.** The kinds of guides: `base` (abstract classes, registry), `lines`, `rounds` (circle, shared round helpers), `spheres`, `sizes`, `crosses`, `cubes`, `tilts` |
| `ui/`           | `draw` (the one `SpaceView3D` draw handler), `handles` (grips to drag or click), `paint` (GPU calls, built-in shaders), `panel` (the sidebar tab), `compat` (differences between Blender versions) |
| `properties.py` | The data, stored on the scene                                                 |
| `placement.py`  | Fit guides around objects and make them follow                                |
| `operators.py`  | Add, delete, order and turn guides, set the bar side                          |

- A guide is data; its kind (`kinds.of(guide)`) does the work. Never compare `guide.kind` to a string
  outside `kinds/`: read a capability (`uses_bar`, `uses_views`…) or call a method of the kind.
- Keep `core/` and `kinds/` free of `bpy`, and put logic there so it is tested.
- Guides never add objects to the scene and are never selectable. Computed lines are never stored.
- Gizmos only catch the mouse and report hovering; `draw.py` paints the grips after the lines,
  which would otherwise cross them. Custom shaders drawn from a gizmo came out washed out.

## Development environment

- `.venv` (`uv sync`) holds Ruff and `fake-bpy-module`, stubs for editor completion: tests cannot
  run there.
- Tests, validation and build run in an isolated uv environment with the real `bpy` wheel, so no
  Blender installation is needed. `tools/blender_ext.py` forwards to the extension tool in it.
- An installed Blender is set by `BLENDER` in the git-ignored `local.mk`; it may be a Windows
  `blender.exe` called from WSL.

## Checking changes in a running Blender

Drawing, handles and the panel need a window: tests do not cover them. Never try them in the user's
real preferences; use temporary ones:

```bash
make build
B=/path/to/blender                                # the BLENDER of local.mk
export BLENDER_USER_RESOURCES=$(mktemp -d)        # temporary preferences
export WSLENV=BLENDER_USER_RESOURCES/p            # only for a Windows blender.exe from WSL
"$B" --command extension install-file --repo user_default --enable dist/sculpt-guides-*.zip
"$B" --enable-event-simulate model.blend --python script.py
```

- Before 4.2, install `dist/legacy-sculpt-guides-*.zip` from a script
  (`bpy.ops.preferences.addon_install`, then `addon_enable`); the module is `proportion_guide`.
- With a Windows `blender.exe`, convert every file path with `wslpath -w`.
- The installed module is `bl_ext.user_default.proportion_guide`.
- A script can drive the window from `bpy.app.timers` with `window.event_simulate`, and capture it
  with `bpy.ops.screen.screenshot_area`. Leave a timer tick between mouse move, press and release,
  or clicks get lost. Look at the captures before reporting a visual change.

## Rules

- Only `proportion_guide/` goes into the zips. Use relative imports there: Blender loads installed
  extensions under a different package name.
- The extension is named *Sculpt Guides*, but its id stays `proportion_guide` (package, `bl_idname`s,
  `scene.proportion_guide`, zip name): it is the one under review on extensions.blender.org and the
  one saved in users' .blend files. Do not rename it.
- `proportion_guide/blender_manifest.toml` holds the only release version; the one in
  `pyproject.toml` is a placeholder.
- A change visible to users of the extension adds a line under `## [Unreleased]` in
  `CHANGELOG.md`, in the same commit. `tools/release.py` parses and rewrites that heading: do not
  rename it or date a section by hand.
- `README.md` is a short summary for users of the extension: do not document every feature there.
  `CONTRIBUTING.md` is for developers.
- `README.md`, `CHANGELOG.md`, code, comments and Blender UI strings are in English;
  `CONTRIBUTING.md` and `docs/` are in French. Reply to the user in French.

## Release pipeline

`tools/release.py` bumps the version in the manifest, dates the changelog, commits, tags and
pushes. The `v*` tag triggers `release.yml`, which reuses `ci.yml` as its build job and publishes
both zips with that version's changelog section as release text. `release.py` runs on the system
`python3`, so keep it to the standard library.

Its last job sends the version to extensions.blender.org when the `BLENDER_EXTENSIONS_TOKEN`
secret exists. `marketplace/` holds the listing text and images; none of it goes into the zip.

## Blender versions

The same sources run from Blender 3.6 (Python 3.10) to 5.3 (Python 3.13), in two zips: the
extension for 4.2 and newer, and a legacy add-on for 3.6 to 4.1, whose `bl_info` is written by
`tools/legacy_zip.py` (never add one to the sources). extensions.blender.org only gets the first.

- Never test `bpy.app.version` in a module: what differs between versions is a method of the
  `Blender` interface of `ui/compat.py`, implemented by a class for each generation.
- `bpy` 4.2 segfaults as Python exits, after the tests: `make compat` runs them through
  `tools/exit_early.py`, which keeps their exit code.
- Upgrading the development version, update together: `BPY_VERSION` and the `--python` version in
  `BPY` (Makefile), `requires-python` (`pyproject.toml`), and the versions written in this file,
  `README.md` and `CONTRIBUTING.md`.
- Changing an oldest supported version, update together: `MIN_BPY_VERSION` / `LEGACY_BPY_VERSION`
  and their `--python` versions (Makefile), `blender_version_min` (manifest) or `OLDEST`
  (`tools/legacy_zip.py`), `target-version` (`pyproject.toml`), and the same documents.
