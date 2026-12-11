# SPDX-License-Identifier: GPL-3.0-or-later
"""Where what each 3D view chose is kept. What the choices mean is not known here: see `viewports`.

The choices of a view are stored in the scene, under the id of the view: undo restores them as the
rest of the scene. Only views have ids here, not scenes.

Blender stores no property on a 3D view, nor on its area, so the id of a view is found by:

- its pointer while the file is open, which stays the same when areas are split or joined;
- its place in its screen once saved, as pointers do not last from one file to the next.

The id of a view never changes, but its place can: it is written when the file is saved.
"""

import json
import uuid

import bpy
from bpy.app.handlers import persistent
from bpy.props import StringProperty

from .core.choices import ViewChoices

# {pointer of a 3D view: its id}, None until read from the screens of the file.
_ids = None


def new_id():
    """An id to tell one thing from the others, for good."""
    return uuid.uuid4().hex[:12]


def _places(screen):
    """The 3D views of a screen: ((index of the area, index in the area), view)."""
    for area_index, area in enumerate(screen.areas):
        for space_index, space in enumerate(area.spaces):
            if space.type == "VIEW_3D":
                yield (area_index, space_index), space


def _read_ids():
    ids = {}
    for screen in bpy.data.screens:
        if not screen.proportion_guide_view_ids:
            continue
        spaces = dict(_places(screen))
        for area_index, space_index, view_id in json.loads(screen.proportion_guide_view_ids):
            space = spaces.get((area_index, space_index))
            if space:
                ids[space.as_pointer()] = view_id
    return ids


def _registry():
    global _ids
    if _ids is None:
        _ids = _read_ids()
    return _ids


def read(space, settings):
    """What was chosen in a 3D view for the guides of a scene."""
    view_id = _registry().get(space.as_pointer())
    saved = settings.views.get(view_id) if view_id else None
    return ViewChoices.from_data(json.loads(saved.choices)) if saved else ViewChoices()


def write(space, settings, choices):
    view_id = _registry().setdefault(space.as_pointer(), new_id())
    saved = settings.views.get(view_id)
    if saved is None:
        saved = settings.views.add()
        saved.name = view_id
    saved.choices = json.dumps(choices.to_data())


@persistent
def save_view_ids(*_args):
    """Before saving, write on each screen the id of its views at the place they have now."""
    ids = _registry()
    for screen in bpy.data.screens:
        saved = [
            (*place, ids[space.as_pointer()])
            for place, space in _places(screen)
            if space.as_pointer() in ids
        ]
        if saved:
            screen.proportion_guide_view_ids = json.dumps(saved)
        elif screen.proportion_guide_view_ids:
            screen.proportion_guide_view_ids = ""


@persistent
def forget_view_ids(*_args):
    """Another file is open: the pointers kept are those of the views of the previous one.

    The ids of the new views are read from its screens when first asked for.
    """
    global _ids
    _ids = None


def register():
    bpy.types.Screen.proportion_guide_view_ids = StringProperty(options={"HIDDEN"})
    bpy.app.handlers.save_pre.append(save_view_ids)
    bpy.app.handlers.load_post.append(forget_view_ids)


def unregister():
    bpy.app.handlers.load_post.remove(forget_view_ids)
    bpy.app.handlers.save_pre.remove(save_view_ids)
    del bpy.types.Screen.proportion_guide_view_ids
    forget_view_ids()
