# Keyboard shortcuts

All the keys of Sculpt Guides work **while a handle is dragged**. Outside a drag, the extension takes
no key: they belong to Blender. For example, in Sculpt Mode `R` sets the remesh size and `Ctrl`
inverts the brush.

## The keys

| Key                | While a handle is dragged             | A kind turns it on with                        | Guides                             |
| ------------------ | ------------------------------------- | ---------------------------------------------- | ---------------------------------- |
| `Shift`            | Fine: no steps, no snapping           | `snapped_handles`, `uses_anchors`, `uses_snap` | all 2D guides, Quad                |
| `Ctrl`             | Free of a symmetry of the guide       | `free_handles`, `drag_free`                    | Cube, Sphere, Triangle             |
| `R`                | Turn the guide, `R` again to go back  | `key_turn_step` (`TurnMixin`)                  | Line, Triangle                     |
| `X`, `Y`, `Z`      | Hold the move to an axis of the world | `axis_handles`                                 | Cube, Line, Quad, Sphere, Triangle |
| Release click      | Keep the result                       | nothing: always on                             | all                                |
| `Esc`, right click | Cancel                                | nothing: always on                             | all                                |

## One action, one key

A new feature that does one of these things uses the same way as the others:

- **Turning** a guide: `R`, with `TurnMixin`. Never a handle only for turning: every handle stays
  free for the shape.
- **Angles** move in steps of 5° (`ANGLE_STEP`), and `Shift` makes them fine.
- **Symmetry**: a handle moves symmetrically by default, and `Ctrl` frees it.
- **Axis**: a move that can leave the plane of the screen takes `X`, `Y`, `Z`, as in Blender.

A new key, or a new meaning for a key, is a choice of the user: ask first.

## Where the code is

| File                    | What is there                                                    |
| ----------------------- | ---------------------------------------------------------------- |
| `core/shortcuts.py`     | Every key, and the text of the header during a drag              |
| `ui/handles.py`         | The only place that reads the events, through `core/shortcuts`   |
| `kinds/base.py`         | What a kind declares to use a key                                |
| `kinds/rounds.py`       | `TurnMixin`, the turning shared by the guides                    |

Search for `shortcuts.TURN`, `shortcuts.FINE` or `shortcuts.FREE` to find all the code of a key.
`tests/test_shortcuts.py` fails if a key is named elsewhere, or if the table above does not match the
kinds.
