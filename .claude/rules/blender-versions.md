---
paths:
  - "proportion_guide/**"
  - "Makefile"
  - "pyproject.toml"
  - "tools/legacy_zip.py"
  - "tools/check_package.py"
  - "tools/exit_early.py"
  - "tools/blender_ext.py"
---

# Blender versions and packages

The same sources run from Blender 3.6 (Python 3.10) to 5.3 (Python 3.13), in two zips: the
extension for 4.2 and newer, and a legacy add-on for 3.6 to 4.1.

- Only `proportion_guide/` goes into the zips. Use relative imports there: Blender loads installed
  extensions under a different package name.
- The `bl_info` of the legacy zip is written by `tools/legacy_zip.py`: never add one to the sources.
- `proportion_guide/blender_manifest.toml` holds the only release version; the one in
  `pyproject.toml` is a placeholder.
- CI cannot test 3.6 (download.blender.org refuses GitHub): `make ci` is what it runs,
  `make check` adds `compat-legacy`.
- `bpy` 4.2 segfaults as Python exits, after the tests: `make compat` runs them through
  `tools/exit_early.py`, which keeps their exit code.
- Upgrading the development version, update together: `BPY_VERSION` and the `--python` version in
  `BPY` (Makefile), `requires-python` (`pyproject.toml`), and the versions written in `CLAUDE.md`,
  this file, `README.md` and `CONTRIBUTING.md`.
- Changing an oldest supported version, update together: `MIN_BPY_VERSION` / `LEGACY_BPY_VERSION`
  and their `--python` versions (Makefile), `blender_version_min` (manifest) or `OLDEST`
  (`tools/legacy_zip.py`), `target-version` (`pyproject.toml`), and the same documents.
