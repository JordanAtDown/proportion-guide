# SPDX-License-Identifier: GPL-3.0-or-later
"""The guides each 3D view shows, apart from the other views.

What was chosen in a view is stored in the scene, under the id of the view: undo restores it as the
rest of the scene. Blender stores no property on a 3D view, so the ids are kept here while the file
is open, and written on its screens when it is saved, with the place of each view there.
"""

import json
import uuid

import bpy
from bpy.app.handlers import persistent
from bpy.props import StringProperty

from . import kinds
from .core.visibility import ViewVisibility

# {pointer of a 3D view: its id}, None until read from the screens of the file.
_ids = None


def _new_id():
    return uuid.uuid4().hex[:12]


def _places(screen):
    """The 3D views of a screen: ((index of the area, index in the area), view)."""
    for area_index, area in enumerate(screen.areas):
        for space_index, space in enumerate(area.spaces):
            if space.type == "VIEW_3D":
                yield (area_index, space_index), space


def _read():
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
        _ids = _read()
    return _ids


def _chosen(space, settings):
    """What was chosen in a 3D view for the guides of a scene."""
    view_id = _registry().get(space.as_pointer())
    saved = settings.views.get(view_id) if view_id else None
    return ViewVisibility.from_data(json.loads(saved.choices)) if saved else ViewVisibility()


def _choose(space, settings, chosen):
    view_id = _registry().setdefault(space.as_pointer(), _new_id())
    saved = settings.views.get(view_id)
    if saved is None:
        saved = settings.views.add()
        saved.name = view_id
    saved.choices = json.dumps(chosen.to_data())


def identify(guide):
    """The uid of a guide, given to it if it has none yet, as those of older files."""
    if not guide.uid:
        guide.uid = _new_id()
    return guide.uid


def shows(space, guide):
    """Whether a 3D view shows a guide."""
    return _chosen(space, guide.id_data.proportion_guide).shows(guide.uid, guide.visible)


def show(space, guide, shown):
    settings = guide.id_data.proportion_guide
    chosen = _chosen(space, settings)
    chosen.set(identify(guide), shown)
    _choose(space, settings, chosen)


def show_all(space, settings, shown):
    chosen = _chosen(space, settings)
    chosen.set_all(shown)
    _choose(space, settings, chosen)


def sight(context, guide):
    """What the current region sees of a guide, None if it is not shown there."""
    if not shows(context.space_data, guide):
        return None
    return kinds.sight_of_region(guide, context.region_data)


@persistent
def save_ids(*_args):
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
def forget_ids(*_args):
    """Another file is open: the ids of its views are read when first asked for."""
    global _ids
    _ids = None


def register():
    bpy.types.Screen.proportion_guide_view_ids = StringProperty(options={"HIDDEN"})
    bpy.app.handlers.save_pre.append(save_ids)
    bpy.app.handlers.load_post.append(forget_ids)


def unregister():
    bpy.app.handlers.load_post.remove(forget_ids)
    bpy.app.handlers.save_pre.remove(save_ids)
    del bpy.types.Screen.proportion_guide_view_ids
    forget_ids()
