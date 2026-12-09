# CLAUDE.md

Sculpt Guides is a Blender extension (3.6 LTS and newer, developed on 5.3) that draws guides over
the 3D view, for sculpting an object: lines and divisions, circles, triangles, crosses and tilted lines (2D),
spheres, cubes and quads (3D). Guides are independent layers.

- Do not add features beyond what has been specified: ask first.
- Reply to the user in French.

## Documentation

Read the one matching your task before changing code:

- `docs/architecture.md`: folders, direction of dependencies, the path of a guide to the screen.
- `docs/guide-kinds.md`: the `GuideKind` abstraction and the checklist to add a kind of guide.
- `docs/shortcuts.md`: the keys, and one way for each action on every guide (turning is `R`...).
- `docs/state.md`: where a setting is kept (guide, scene, 3D view...), before adding one.

A change to the structure or to the contract of a base class updates them in the same commit.

## Commands

```bash
make check     # everything, on Blender 5.3, 4.2 and 3.6: run it before calling a change done
make format    # fix lint and formatting
# One test (-k matches on its name):
uv run --isolated --no-project --python 3.13 --with bpy==5.3.0 python -B -m unittest discover -s tests -k test_refusals -v
```

- Tests run with the real `bpy` wheel in an isolated environment: no installed Blender is needed.
  `.venv` only holds Ruff and editor stubs, tests cannot run there.
- A pre-commit hook runs `make check` (`make hooks` enables it). Do not skip it (`--no-verify`)
  unless asked.

**Only when asked**, as these change things outside the repository:

- `make install` installs the extension into the user's real Blender preferences.
- `make release VERSION=X.Y.Z` publishes a public GitHub release and sends the version to
  extensions.blender.org.

## Invariants

- A guide is data; its kind (`kinds.of(guide)`) does the work. Never compare `guide.kind` to a string
  outside `kinds/`: read a capability (`uses_bar`, `uses_views`…) or call a method of the kind.
- `core/` and `kinds/` do not import `bpy`; put logic there so it is tested.
- Guides never add objects to the scene and are never selectable. Computed lines are never stored.
- Never test `bpy.app.version` in a module: what differs between versions goes through
  `ui/compat.py`.
- The extension is named *Sculpt Guides*, but its id stays `proportion_guide` (package, `bl_idname`s,
  `scene.proportion_guide`, zip name): it is saved in users' .blend files and known to
  extensions.blender.org. Do not rename it.

## Writing

- Documentation (`README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `docs/`), code, comments and
  Blender UI strings are in English. Keep `docs/` in simple English.
- A change visible to users adds a line under `## [Unreleased]` in `CHANGELOG.md`, in the same
  commit. `tools/release.py` parses that heading: do not rename it or date a section by hand.
- `README.md` is a short summary for users: do not document every feature there.

## Checking the display

Tests do not cover drawing, handles or the panel, which need a window: use the `check-in-blender`
skill. Never try them in the user's real Blender preferences.
