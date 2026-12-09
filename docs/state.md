# Where a setting is kept

Every new setting or button has a **scope**: what it changes, and what keeps it. Choose it before you
write code. If the answer is not obvious, **ask the user**.

## The scopes

| Scope         | Kept in                                    | Saved in the file | Undo | Two 3D views |
| ------------- | ------------------------------------------ | ----------------- | ---- | ------------ |
| A guide       | `ProportionGuideGuide`                     | yes               | yes  | same         |
| The scene     | `ProportionGuideSettings`                  | yes               | yes  | same         |
| A 3D view     | `ViewChoices`, in the scene by view id     | yes               | yes  | apart        |
| Blender's own | the interface (not our code)               | by Blender        | no   | apart        |
| Nowhere       | memory, computed again or lost             | no                | no   |              |

## How to choose

Answer in this order and stop at the first "yes":

1. Can it be computed from other settings? **Nowhere**: do not store it (computed lines).
2. Does it only last while the mouse is down or over something? **Nowhere** (a drag, hovering).
3. Does Blender already offer it? **Blender's own**: keep Blender's behaviour.
4. Is it about what a guide *is*: its shape, its look, where it can be seen from? **A guide**.
5. Is it about how *one person looks at the guides* on one side of the screen, and could they want
   something else in the 3D view beside it? **A 3D view**.
6. Otherwise: **the scene**.

## What is kept today

**A guide**: every field of `ProportionGuideGuide`: its shape and place, its look and texts, the views
it is made for (*Shown In*), whether it is locked, its target object and what its corners snap to. Its `visible` flag is only what
the views that chose nothing follow.

**The scene** (`ProportionGuideSettings`):

| Field                   | What it is                                                  |
| ----------------------- | ----------------------------------------------------------- |
| `guides`                | The guides, in the order they are drawn                     |
| `active_guide_index`    | The active guide: one for all the 3D views                  |
| `text_shadow`           | The shadow of all the texts                                 |
| `text_background`       | The opacity of the box behind all the texts                 |
| `text_background_color` | Its color                                                   |
| `views`                 | The storage of the choices of the 3D views, by view id      |

**A 3D view** (the keys of `ViewChoices.to_data()`):

| Key       | What it is                                            | Changed by             |
| --------- | ----------------------------------------------------- | ---------------------- |
| `default` | After *Show All* or *Hide All*, what new guides do    | those two buttons      |
| `guides`  | The guides shown or hidden one by one                 | the eye, adding        |
| `filters` | The views whose guides are listed and shown; none: all | the buttons by the list |

**Blender's own**: the search by name and the sorting of the list, which panels are open.

**Nowhere**: the lines computed from a guide, the drag and hovering, the icons.

`tests/test_state.py` fails if a field of the scene or a key of a 3D view is missing from the two
tables above.

## A setting of a 3D view

The rules are in `core/choices` (what a view keeps), `view_store` (where) and `viewports` (what is
done with it). Add a part to `ViewChoices`, never a new storage. Then:

- A view that chose nothing behaves as before the feature. A new view (split off, or in a new window)
  has chosen nothing.
- The keys already saved are never renamed. Data saved without the new key reads as not chosen: files
  are not converted. An older version drops the keys it does not know when it writes the view again.
- A button that changes it is an operator with `UNDO`, or a property: it is data of the scene, which
  undo restores.
- Say what happens from a script, without a 3D view.
- The active guide belongs to the scene: do not expect it to be shown, or listed, in every view.
- Test it with two 3D views, undo, and saving then opening the file (`tests/test_visibility.py`).
