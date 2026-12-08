---
paths:
  - "proportion_guide/properties.py"
  - "proportion_guide/operators.py"
  - "proportion_guide/view_store.py"
  - "proportion_guide/viewports.py"
  - "proportion_guide/core/choices.py"
  - "proportion_guide/core/visibility.py"
  - "proportion_guide/ui/**"
  - "tests/test_state.py"
  - "tests/test_visibility.py"
  - "docs/state.md"
---

# Where a setting is kept

Before adding or changing a setting, a toggle or a filter, read `docs/state.md` and choose its scope:
a guide, the scene, a 3D view, Blender's own, or nowhere.

- If the scope is not obvious from what was asked, ask the user: "the same in every 3D view, or each
  view its own?"
- What a 3D view keeps is a part of `ViewChoices` (`core/choices.py`). No other storage, and nothing
  about the meaning of a choice in `view_store.py`.
- Never rename a saved key, and never convert the data of a file when it is opened.
- A new field of the scene or key of a view goes in the tables of `docs/state.md`, in the same commit.
