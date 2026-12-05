# SPDX-License-Identifier: GPL-3.0-or-later
"""The guides, stored in the scene and saved with the .blend file.

Guides are independent layers: each has its own bounds, color and display settings.
"""

import bpy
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

AXES = (
    ("HEIGHT", "Height", "Horizontal lines, seen from the front and the side"),
    ("WIDTH", "Width", "Lines across the width, seen from the front and the top"),
    ("DEPTH", "Depth", "Lines across the depth, seen from the side and the top"),
)

KINDS = (
    ("LINE", "Line", "A single line"),
    ("HALF", "Half", "Two bounds and the line in the middle"),
    ("THIRDS", "Thirds", "Two bounds and the two lines cutting them into three equal parts"),
)

BARS = (
    ("NONE", "None", "Lines are not joined"),
    ("MIN", "Min", "Join the lines at their left or bottom end"),
    ("MAX", "Max", "Join the lines at their right or top end"),
)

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
    show_side: _flag("Side")
    show_top: _flag("Top")
    start: _position("Start")
    end: _position("End")
    extent_min: _reach("Lines From")
    extent_max: _reach("Lines To")
    bar: EnumProperty(name="Bar", items=BARS, default="MAX", update=redraw_views)
    show_fractions: _flag("Fractions")
    label_start: _label()
    label_first: _label()
    label_second: _label()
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


def unregister():
    del bpy.types.WindowManager.proportion_guide_edit
    del bpy.types.Scene.proportion_guide
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
