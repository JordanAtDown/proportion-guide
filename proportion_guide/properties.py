# SPDX-License-Identifier: GPL-3.0-or-later
"""The guides, stored in the scene and saved with the .blend file.

Guides are independent layers: each has its own bounds, color and display settings.
"""

import math

import bpy
from bpy.app.handlers import persistent
from bpy.props import (
    BoolProperty,
    CollectionProperty,
    EnumProperty,
    FloatProperty,
    FloatVectorProperty,
    IntProperty,
    PointerProperty,
    StringProperty,
)

from . import geometry

AXES = (
    ("HEIGHT", "Height", "Horizontal lines, seen from the front, the back and the sides"),
    ("WIDTH", "Width", "Lines across the width, seen from the front, back, top and bottom"),
    ("DEPTH", "Depth", "Lines across the depth, seen from the sides, top and bottom"),
)

KINDS = (
    ("LINE", "Line", "A single line"),
    ("HALF", "Half", "Two bounds and the line in the middle"),
    ("THIRDS", "Thirds", "Two bounds and the two lines cutting them into three equal parts"),
    ("PARTS", "Parts", "Two bounds and the lines cutting them into a chosen number of equal parts"),
)

BARS = (
    ("NONE", "None", "Lines are not joined"),
    ("MIN", "Min", "Join the lines at their left or bottom end"),
    ("MAX", "Max", "Join the lines at their right or top end"),
)

# Until 1.1, one toggle covered both ways of looking along an axis: where each new one comes from.
FORMER_TOGGLES = {
    "show_back": "show_front",
    "show_right": "show_side",
    "show_left": "show_side",
    "show_bottom": "show_top",
}

AXIS_LABELS = {identifier: label for identifier, label, _description in AXES}
KIND_LABELS = {identifier: label for identifier, label, _description in KINDS}


def default_name(axis, kind):
    return f"{AXIS_LABELS[axis]} {KIND_LABELS[kind]}"


def redraw_views(self=None, context=None):
    """Redraw every 3D view, so that a change shows immediately."""
    window_manager = bpy.context.window_manager
    if window_manager is None:
        return
    for window in window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


def _rename_after_kind(guide, context):
    # Follow the kind only while the user has not chosen a name of their own.
    if guide.name in {default_name(guide.axis, kind) for kind in KIND_LABELS}:
        guide.name = default_name(guide.axis, guide.kind)
    redraw_views()


def _flag(name, default=True):
    return BoolProperty(name=name, default=default, update=redraw_views)


def _position(name):
    return FloatProperty(name=name, unit="LENGTH", step=1, precision=3, update=redraw_views)


def _reach(name):
    return FloatVectorProperty(
        name=name, size=3, subtype="XYZ", unit="LENGTH", precision=3, update=redraw_views
    )


def _offset(view):
    return FloatProperty(
        name=view,
        description="Distance of the lines from the model towards the viewer, in free views",
        unit="LENGTH",
        step=1,
        precision=3,
        update=redraw_views,
    )


def _corner():
    # Set when fitting a guide, and kept: the guide stays put when the object changes.
    return FloatVectorProperty(size=3, options={"HIDDEN"}, update=redraw_views)


def _label():
    return StringProperty(
        name="Line Name", description="Written at the end of the line", update=redraw_views
    )


class ProportionGuideGuide(bpy.types.PropertyGroup):
    name: StringProperty(name="Name", default="Guide", update=redraw_views)
    color: FloatVectorProperty(
        name="Color",
        subtype="COLOR_GAMMA",
        size=3,
        min=0.0,
        max=1.0,
        default=(0.97, 0.44, 0.44),
        update=redraw_views,
    )
    axis: EnumProperty(name="Axis", items=AXES, default="HEIGHT", update=redraw_views)
    kind: EnumProperty(name="Type", items=KINDS, default="THIRDS", update=_rename_after_kind)
    visible: _flag("Visible")
    show_front: _flag("Front")
    show_back: _flag("Back")
    show_right: _flag("Right")
    show_left: _flag("Left")
    show_top: _flag("Top")
    show_bottom: _flag("Bottom")
    # No longer used, but read from files saved by older versions.
    show_side: BoolProperty(default=True, options={"HIDDEN"})
    free_view: BoolProperty(
        name="Persist in Free View",
        description="Keep the guide in front of the model while the view is near one of its views",
        default=False,
        update=redraw_views,
    )
    offset_front: _offset("Front")
    offset_back: _offset("Back")
    offset_right: _offset("Right")
    offset_left: _offset("Left")
    offset_top: _offset("Top")
    offset_bottom: _offset("Bottom")
    box_min: _corner()
    box_max: _corner()
    start: _position("Start")
    end: _position("End")
    extent_min: _reach("Lines From")
    extent_max: _reach("Lines To")
    bar: EnumProperty(name="Bar", items=BARS, default="MAX", update=redraw_views)
    parts: IntProperty(
        name="Parts",
        description="Number of equal parts between the bounds",
        default=4,
        min=geometry.MIN_PARTS,
        max=geometry.MAX_PARTS,
        update=redraw_views,
    )
    show_fractions: _flag("Fractions")
    part_text: StringProperty(
        name="Part Text",
        description="Written beside each part instead of its fraction",
        update=redraw_views,
    )
    label_start: _label()
    label_first: _label()
    label_second: _label()
    label_third: _label()
    label_fourth: _label()
    label_fifth: _label()
    label_end: _label()
    line_width: FloatProperty(
        name="Line Width", default=2.0, min=1.0, max=10.0, subtype="PIXEL", update=redraw_views
    )
    opacity: FloatProperty(
        name="Opacity", default=1.0, min=0.0, max=1.0, subtype="FACTOR", update=redraw_views
    )


class ProportionGuideSettings(bpy.types.PropertyGroup):
    # Layers: the first guide of the list is drawn over the others.
    guides: CollectionProperty(type=ProportionGuideGuide)
    active_guide_index: IntProperty(name="Active Guide", update=redraw_views)
    free_angle: FloatProperty(
        name="Free View Angle",
        description="How far the view can turn away before persisting guides hide, for all of them",
        subtype="ANGLE",
        default=math.radians(30),
        min=math.radians(1),
        max=math.radians(75),
        update=redraw_views,
    )
    # The look of the texts is shared by all the guides.
    text_size: IntProperty(name="Size", default=11, min=6, max=72, update=redraw_views)
    text_shadow: _flag("Shadow")
    text_background: FloatProperty(
        name="Background",
        description="Opacity of the box behind each text, none at zero",
        default=0.0,
        min=0.0,
        max=1.0,
        subtype="FACTOR",
        update=redraw_views,
    )
    text_background_color: FloatVectorProperty(
        name="Background Color",
        subtype="COLOR_GAMMA",
        size=3,
        min=0.0,
        max=1.0,
        default=(0.08, 0.08, 0.09),
        update=redraw_views,
    )

    @property
    def active_guide(self):
        if 0 <= self.active_guide_index < len(self.guides):
            return self.guides[self.active_guide_index]
        return None


def upgrade(scene):
    """Give the guides saved by an older version the settings added since."""
    for guide in scene.proportion_guide.guides:
        for field, former in FORMER_TOGGLES.items():
            if not guide.is_property_set(field):
                setattr(guide, field, getattr(guide, former))


@persistent
def upgrade_file(*_args):
    for scene in bpy.data.scenes:
        if scene.library is None:
            upgrade(scene)


# Dependencies first: a group must be registered before the one that holds it.
CLASSES = (ProportionGuideGuide, ProportionGuideSettings)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.proportion_guide = PointerProperty(type=ProportionGuideSettings)
    # On the window manager: editing is a state of the session, not of the file.
    bpy.types.WindowManager.proportion_guide_edit = BoolProperty(
        name="Edit in View",
        description="Show handles to drag the bounds and the line ends of the active guide",
        update=redraw_views,
    )
    bpy.app.handlers.load_post.append(upgrade_file)
    # The file already open when the extension is updated: data is out of reach while registering.
    bpy.app.timers.register(upgrade_file, first_interval=0, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(upgrade_file):
        bpy.app.timers.unregister(upgrade_file)
    bpy.app.handlers.load_post.remove(upgrade_file)
    del bpy.types.WindowManager.proportion_guide_edit
    del bpy.types.Scene.proportion_guide
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
