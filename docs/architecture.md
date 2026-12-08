# Architecture

A guide saved in the scene is only **data**. Everything it can do is asked to its **kind** (see
[guide-kinds.md](guide-kinds.md)). The rest of the extension never checks which kind it is.

## Modules

All are in `proportion_guide/`. An arrow means "uses".

```mermaid
flowchart TD
    subgraph blender [with bpy]
        ui["ui/<br/>drawing, handles, panel"]
        data["properties · operators · placement · view_store · viewports<br/>data, actions, object following, choices of each 3D view"]
    end
    subgraph pure [without bpy, testable]
        kinds["kinds/<br/>the kinds of guides"]
        core["core/<br/>geometry, views, choices of a view, screen, icons, shortcuts"]
    end
    ui --> data
    ui --> kinds
    ui --> core
    data --> kinds
    data --> core
    kinds --> core
```

- `core/` and `kinds/` never import `bpy`: put the logic there.
- `kinds/` does not know `properties` or `ui`: a kind reads the fields of a guide by their name.
- `ui/` does not know any specific kind, only the `GuideKind` interface.

## The life of a guide

```mermaid
flowchart LR
    add[Add<br/>operators] -->|frame| guide[(guide<br/>in the scene)]
    follow[Object moved<br/>placement] -->|follow| guide
    drag[Handle dragged<br/>ui/handles] -->|drag| guide
    guide -->|sight, drawing| draw[3D view<br/>ui/draw]
    guide -->|capabilities| panel[Panel<br/>ui/panel]
```

`ui/draw` paints on the screen, over the model (`POST_PIXEL`). The faded far side of a volume is the
exception: it is drawn in the scene (`POST_VIEW`), where the depth shows what the model covers.

The words on the arrows are methods or attributes of the kind. Sculpting the followed object (changing
its shape without moving it) does not move the guides.

## What each 3D view shows

The guides and their settings belong to the scene. A 3D view only keeps its own **choices**, such as
which guides it shows. [state.md](state.md) says what belongs where.

| Module         | Its part                                                                |
| -------------- | ----------------------------------------------------------------------- |
| `core/choices` | What a view keeps (`ViewChoices`). Rules: `core/visibility`, `listing`  |
| `view_store`   | Where it is kept. It knows nothing of the meaning of the choices        |
| `viewports`    | What the extension asks: does this view show, or list, this guide?      |

- A view that chose nothing shows the guides whose `visible` flag is on.
- The eye, *Show All* and *Hide All* change one view, and not the flag.
- The filters beside the list keep the guides of some views: a view neither lists nor draws the
  others. They leave the eyes as they are.
- The choices of a view are saved **in the scene**, under the id of the view, so that undo restores
  them.
- Blender stores no property on a 3D view. The ids are kept in memory by view, and written on the
  screens of the file when it is saved, with the place of each view there.

## Blender versions

The same code runs from Blender 3.6 (Python 3.10) to the latest version. It is shipped in two
packages: the extension (4.2 and newer) and the legacy add-on (3.6 to 4.1, built by
`tools/legacy_zip.py`).

No module checks the Blender version. What differs between versions is a method of `Blender` in
`ui/compat.py`, with one class for each generation.

## File compatibility

- Files save the `kind` of a guide **by its position** in the list. So never change the order of the
  imports in `kinds/__init__.py`: only add at the end.
- A new property needs a default that does not change old guides. Nothing rewrites the data of a
  file when it is opened (extensions.blender.org does not accept it).
- The `proportion_guide` identifier never changes.
- Guides are not objects of the scene, and computed lines are never saved.

## Tests

`tests/` covers `core/`, `kinds/`, the operators and the `.blend` files. Drawing, handles and the panel
must be [checked in Blender](../.claude/skills/check-in-blender/SKILL.md).
