# Kinds of guides

A guide is only data. Its **kind** (`GuideKind`) does all the work for it. A kind is an object with
no state, registered once. You get it with `kinds.of(guide)`.

The full contract is in the docstrings and comments of `proportion_guide/kinds/base.py`. How each
kind behaves is in its own module.

## Overview

```mermaid
classDiagram
    direction TB
    GuideKind <|-- FlatKind : 2D, faces a view
    GuideKind <|-- VolumeKind : 3D, seen from everywhere
    FlatKind <|-- LineKind
    LineKind <|-- SingleLine
    LineKind <|-- Half
    LineKind <|-- Thirds
    LineKind <|-- Custom
    FlatKind <|-- Circle
    FlatKind <|-- Triangle
    FlatKind <|-- PivotKind : lines through a center
    PivotKind <|-- Tilt
    PivotKind <|-- Cross
    VolumeKind <|-- Sphere
    VolumeKind <|-- Cube
    VolumeKind <|-- Quad : four corners placed in space
```

Kinds also share code through mixins:

| Mixin             | What it gives                          | Used by                           |
| ----------------- | -------------------------------------- | --------------------------------- |
| `CenteredMixin`   | a center and a size: place and follow  | all except lines                  |
| `PlaneMixin`      | lies in the plane of the view          | `Circle`, `Triangle`, `PivotKind` |
| `TurnMixin`       | turns with R                           | `Triangle`, `PivotKind`           |
| `ThreeSizesMixin` | width, depth, height, a grip per side  | `Sphere`, `Cube`                  |
| `MedianMixin`     | horizontal cuts (`Cube`: vertical too) | `Sphere`, `Cube`                  |
| `SidesMixin`      | sides cut off (Loomis method)          | `Sphere`                          |

## The contract

| A kind...             | with                                                     |
| --------------------- | -------------------------------------------------------- |
| says who it is        | `id` (saved in files), `label`, `description`, `family`  |
| says where it shows   | `sight` (already written in `FlatKind` and `VolumeKind`) |
| places itself         | `frame`, `recenter`, `follow`; `face_view` at the add    |
| draws itself          | `drawing`, `label_fields`, `label_titles`                |
| has a far side        | `split_back`; volumes only write `in_front`              |
| can be moved          | `handles`, `drag_plane`, `drag`, `snapshot`, `restore`   |
| catches on others     | `anchors`, `attract`; flat kinds can write `placed`      |
| sets up the interface | `uses_*` capabilities, false by default                  |

- **Family**: kinds of the same family save their guides the same way, so a guide can change from one
  to the other (the divisions).
- **Buttons**: each dimension has one row. `addable` says if a kind has a button in it,
  and `first_button` puts it first. A `retired` kind is only kept for the guides of existing files:
  other kinds cannot turn into it.
- **Capabilities**: the panel and the operators read them (`uses_bar`, `uses_views`...) instead of
  testing the kind.
  `lines_field` names the setting that counts the lines through a center.
- **Medians**: `median_settings` lists the choices of medians the panel offers for a guide. A
  `MedianSetting` with a `switch` is turned on and off by a button of its own.
- **Declared behaviors**: you only declare them, and `ui/` does the rest.
  - `axis_handles`: handles you can drag along X, Y or Z.
  - `free_handles`: handles with a symmetry that Ctrl frees. While it is held, `drag_free` is called
    instead of `drag`.
  - `key_turn_step`: the guide turns with R while a handle is dragged. Use `TurnMixin`.
  - `snapped_handles`: handles that move in steps (hold Shift to move freely). `step_of` can give no
    step to a freed handle.

  The keys are in [shortcuts.md](shortcuts.md).
  - `handle_lines`: lines highlighted when the mouse is over a handle.
  - `accent_colors`: lines with their own color.
  - `back_sign`: the volume drawn on the button that fades the far side (`"ball"` or `"box"`).
  - `uses_snap` and `snap_handles`: handles that catch on the surface or the volume of the target
    object, as the *Snap To Target* setting of the guide says (see below).
  - `uses_fill` and `fill_triangles`: a plane filled with the color of the guide, as opaque as its
    *Fill* setting.

## From a kind to the screen

A kind paints nothing. It receives a `Sight` (where you look from) and returns a `Drawing` in world
coordinates. Then `ui/draw.py` projects it to the screen and paints it.

```mermaid
flowchart LR
    guide[(guide)] --> kind
    sight[Sight] --> kind[GuideKind.drawing]
    kind --> drawing["Drawing<br/>Segment · Curve · Text"]
    drawing --> draw[ui/draw.py]
```

A kind does not know whether its guide is hidden: `viewports.sight` answers `None` for a guide that\nthe 3D view hides, and asks the kind otherwise.\n\nWhen the far side of a guide is faded, `split_back` cuts the `Drawing` in two: front and back. For a
volume (`uses_back`), `in_front` says on which side a point is, from the shape of the guide only. The
front is drawn on top of the model. The back is drawn in the scene, and is faded only where the model
covers it.

## Snapping between guides

While a handle is dragged, it catches on the other flat guides seen from the same side (`uses_anchors`,
only flat kinds), unless Shift is held. A handle that moves in steps does not catch.

- `anchors` gives the points of a guide that others catch on.
- `placed` gives the points that a handle moves: they are the ones that can catch.
- `attract` changes the move of the mouse so that one of them lands on an anchor. Each direction of
  the screen catches on its own. A kind rewrites it when its handle does not follow the mouse (the
  bar of lines, the radius of the circle).

Nothing is saved: the guides are not linked after the drag.

## Snapping to the target object

A guide with `uses_snap` has a *Snap To Target* setting: *None*, *Face* or *Volume*. While one of its
`snap_handles` is dragged, `ui/handles.py` casts the line of sight through the mouse at the target
object of the guide (and only at that one). *Face* puts the handle on the first surface the line
meets. *Volume* puts it in the middle of what the line crosses of the object, between where it comes
in and where it goes out (`geometry.surface_point`). Where the line misses the object, or the guide has
no target, the handle follows the mouse as usual. Holding X, Y or Z, or Shift, turns it off. The kind
only declares it: its `drag` receives the move as for any other drag.

## Adding a kind

1. **Class**: write it in `kinds/`, without `bpy`. It extends `FlatKind`, `VolumeKind` or an existing
   kind, and has the `@register` decorator.
2. **Order**: it must be registered **last** (import its module at the end of `kinds/__init__.py`).
3. **Data**: a new field goes in `ProportionGuideGuide` (`properties.py`), with a default that does
   not change old files. A value only for new guides goes in `operators.guide_add`.
4. **Handles**: each new key of `handle_help` needs a grip in `GRIP_OF` (`ui/handles.py`).
5. **Icon**: add `kind.<ID>` in `core/pictograms.py`.
6. **Tests**: write `tests/test_<module>.py` using a `SimpleNamespace`, and update the expected values
   in `tests/test_kinds.py`.
7. **Documentation**: update the diagram above and `CHANGELOG.md`.
8. **Check**: run `make check`, then [check in Blender](../.claude/skills/check-in-blender/SKILL.md).

## Traps

- Never change the order of the kinds or an `id`: files save the kind by its position in the list.
- A kind has no state: everything that changes is in the guide.
- A flat guide with no axis (the circle) keeps `axis = "HEIGHT"`, because the view code reads this
  field.
- A drag is measured from the starting state: read `handles(...)` again after `restore`.
