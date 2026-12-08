---
paths:
  - "proportion_guide/core/shortcuts.py"
  - "proportion_guide/kinds/**"
  - "proportion_guide/ui/**"
  - "proportion_guide/operators.py"
  - "tests/test_shortcuts.py"
  - "docs/shortcuts.md"
---

# Shortcuts and ways to handle a guide

Before adding or changing a way to move, turn, resize or shape a guide, read `docs/shortcuts.md` and
reuse what the other guides do: one action, one key.

- Turning is `R` while dragging (`TurnMixin`), never a handle of its own. Angles go by 5°
  (`ANGLE_STEP`), `Shift` makes them fine, `Ctrl` frees a symmetry, `X` `Y` `Z` hold an axis.
- A key is named only in `core/shortcuts.py`. Elsewhere, use `shortcuts.<KEY>.pressed(event)`,
  `.held(event)` or `.released(event)`: no `event.shift`, no `"LEFT_CTRL"`.
- No key outside a drag: it would take it from Blender.
- A new key or a new meaning: ask the user first, then update `docs/shortcuts.md`.
- If one guide changes how it does an action, check the others that do it, and ask whether they
  should follow.
