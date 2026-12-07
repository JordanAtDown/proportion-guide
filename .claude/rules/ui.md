---
paths:
  - "proportion_guide/ui/**"
---

# Drawing and handles

- Gizmos only catch the mouse and report hovering; `draw.py` paints the grips after the lines,
  which would otherwise cross them.
- Paint with Blender's built-in shaders: custom shaders drawn from a gizmo came out washed out.
- A difference between Blender versions is a method of the `Blender` interface of `compat.py`, with
  what only old versions need kept in their class, and a test in `tests/test_compat.py`.
