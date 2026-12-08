---
paths:
  - "proportion_guide/kinds/**"
  - "proportion_guide/ui/**"
  - "proportion_guide/properties.py"
  - "proportion_guide/placement.py"
  - "proportion_guide/operators.py"
  - "tests/test_kinds.py"
  - "tests/test_rounds.py"
  - "tests/test_cubes.py"
  - "tests/test_tilts.py"
  - "tests/test_triangles.py"
  - "tests/test_spheres.py"
---

# Kinds of guides

Before changing these files, read `docs/guide-kinds.md` (the contract, the existing kinds, how to add
one) and `docs/architecture.md` (folders, who uses what).

- Never compare `guide.kind` to a string outside `proportion_guide/kinds/`: read a capability of
  `kinds.of(guide)` (`uses_bar`, `uses_views`...) or call one of its methods. A new capability goes in
  `GuideKind`, false by default.
- `core/` and `kinds/` do not import `bpy`; `kinds/` imports neither `properties` nor `ui`.
- The order of the imports in `kinds/__init__.py` is the order of the `kind` enum saved in files: add
  at the end, never reorder and never change an `id`.
- A new kind updates `docs/guide-kinds.md`, `tests/test_kinds.py` and the `kind.<ID>` icon in the same
  commit. Details of a kind are documented in its docstrings, not in `docs/`.
