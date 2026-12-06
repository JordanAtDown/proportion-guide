# SPDX-License-Identifier: GPL-3.0-or-later
"""The guides, stored in the scene and saved with the .blend file.

Guides are independent layers: each has its own bounds, color and display settings.
"""

import math
import re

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

from . import kinds, placement
from .core import geometry
from .kinds import lines, rounds, spheres

AXES = (
    ("HEIGHT", "Horizontal", "Horizontal lines: of the height, or of the depth seen from above"),
    ("WIDTH", "Vertical", "Vertical lines: of the width, or of the depth seen from the side"),
    ("DEPTH", "Depth", "Lines dividing the depth only, as made by older versions"),
)

ORIENTATIONS = (
    ("HORIZONTAL", "Horizontal", "Horizontal lines in every view: height, or depth from above"),
    ("VERTICAL", "Vertical", "Vertical lines in every view: width, or depth from the side"),
)

# Defined by the kinds themselves: one more kind is one more item, always at the end.
KINDS = tuple((kind.id, kind.label, kind.description) for kind in kinds.all_kinds())

BARS = (
    ("NONE", "None", "Lines are not joined"),
    ("MIN", "Min", "Join the lines at their left or bottom end"),
    ("MAX", "Max", "Join the lines at their right or top end"),
)

VIEW_MODES = (
    ("FREE", "Free", "Keep the guide in front of the model while the view is turned away"),
    ("FIXED", "Fixed", "Show the guide only in orthographic views looking straight at it"),
)

# Until 1.1, one toggle covered both ways of looking along an axis: where each new one comes from.
FORMER_TOGGLES = {
    "show_back": "show_front",
    "show_right": "show_side",
    "show_left": "show_side",
    "show_bottom": "show_top",
}

# The views a guide of each axis could be seen from up to 1.1.
FORMER_VIEWS = {
    "HEIGHT": ("FRONT", "BACK", "RIGHT", "LEFT"),
    "WIDTH": ("FRONT", "BACK", "TOP", "BOTTOM"),
}

# The names of the axes up to 1.1, which guides of existing files may still carry.
FORMER_AXIS_LABELS = {"HEIGHT": "Height", "WIDTH": "Width", "DEPTH": "Depth"}

AXIS_LABELS = {identifier: label for identifier, label, _description in AXES}
KIND_LABELS = {identifier: label for identifier, label, _description in KINDS}


def default_name(axis, kind):
    return kinds.get(kind).default_name(AXIS_LABELS[axis])


def unique_name(base, guides):
    taken = {guide.name for guide in guides}
    name, number = base, 1
    while name in taken:
        name = f"{base}.{number:03d}"
        number += 1
    return name


def has_default_name(guide):
    """Whether a guide still carries a name it was given, rather than one of the user's own."""
    labels = (AXIS_LABELS[guide.axis], FORMER_AXIS_LABELS[guide.axis])
    names = {kind.default_name(label) for label in labels for kind in kinds.all_kinds()}
    return re.sub(r"\.\d{3}$", "", guide.name) in names


def rename_after_settings(guide):
    """Give a guide the default name matching its direction and type."""
    guides = guide.id_data.proportion_guide.guides
    others = [other for other in guides if other.as_pointer() != guide.as_pointer()]
    guide.name = unique_name(default_name(guide.axis, guide.kind), others)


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
    if has_default_name(guide):
        rename_after_settings(guide)
    redraw_views()


def _flag(name, default=True):
    return BoolProperty(name=name, default=default, update=redraw_views)


def _place_around_target(guide, context):
    box = placement.object_box(guide.target, context.evaluated_depsgraph_get())
    if box:
        placement.frame(guide, guide.id_data.proportion_guide.guides, box)
    redraw_views()


def _shape_changed(guide, context):
    if guide.shape == "SPHERE":
        kinds.of(guide).make_round(guide)
    redraw_views()


def _can_target(guide, obj):
    return placement.can_target(obj)


def _get_view_mode(guide):
    return 0 if guide.free_view else 1


def _set_view_mode(guide, value):
    guide.free_view = value == 0


def _position(name):
    return FloatProperty(name=name, unit="LENGTH", step=1, precision=3, update=redraw_views)


def _reach(name):
    return FloatVectorProperty(
        name=name, size=3, subtype="XYZ", unit="LENGTH", precision=3, update=redraw_views
    )


def _corner():
    # A corner of the box of the model, which the guide is placed around.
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
    # Locked by default: guides of older files show no handles unasked. New guides are unlocked.
    locked: BoolProperty(
        name="Locked",
        description="A locked guide has no handles in the view, and cannot be moved by accident",
        default=True,
        update=redraw_views,
    )
    show_front: _flag("Front")
    show_back: _flag("Back")
    show_right: _flag("Right")
    show_left: _flag("Left")
    show_top: _flag("Top")
    show_bottom: _flag("Bottom")
    # Set on guides that can be seen from all six views; those of older files could not.
    all_views: BoolProperty(default=False, options={"HIDDEN"})
    # No longer used, but read from files saved by older versions.
    show_side: BoolProperty(default=True, options={"HIDDEN"})
    free_view: BoolProperty(
        name="Persist in Free View",
        description="Keep the guide in front of the model while the view is near one of its views",
        default=False,
        update=redraw_views,
    )
    view_mode: EnumProperty(
        name="View",
        items=VIEW_MODES,
        get=_get_view_mode,
        set=_set_view_mode,
        update=redraw_views,
    )
    free_angle: FloatProperty(
        name="Free View Angle",
        description="How far the view can turn away before the guide hides, in free views",
        subtype="ANGLE",
        default=math.radians(90),
        min=math.radians(1),
        max=math.radians(90),
        update=redraw_views,
    )
    free_distance: FloatProperty(
        name="Free View Distance",
        description="How far the guide stands from the model towards the viewer, in free views",
        default=0.2,
        unit="LENGTH",
        step=1,
        precision=3,
        update=redraw_views,
    )
    target: PointerProperty(
        name="Target Object",
        description="The object the guide is placed around, and follows when moved or resized",
        type=bpy.types.Object,
        poll=_can_target,
        update=_place_around_target,
    )
    box_min: _corner()
    box_max: _corner()
    # The target as last seen, to tell its moves from changes of its shape.
    target_matrix: FloatVectorProperty(size=16, options={"HIDDEN"})
    target_min: FloatVectorProperty(size=3, options={"HIDDEN"})
    target_max: FloatVectorProperty(size=3, options={"HIDDEN"})
    start: _position("Start")
    end: _position("End")
    extent_min: _reach("Lines From")
    extent_max: _reach("Lines To")
    bar: EnumProperty(name="Bar", items=BARS, default="MAX", update=redraw_views)
    parts: IntProperty(
        name="Parts",
        description="Number of equal parts between the bounds",
        default=4,
        min=lines.MIN_PARTS,
        max=lines.MAX_PARTS,
        update=redraw_views,
    )
    # Where a round guide is, in world space, and how large.
    center: _reach("Center")
    radius: FloatProperty(
        name="Radius",
        description="Radius of the circle or the sphere",
        default=0.5,
        min=rounds.MIN_RADIUS,
        unit="LENGTH",
        step=1,
        precision=3,
        update=redraw_views,
    )
    half_size: FloatVectorProperty(
        name="Half Size",
        description="Half of the width, depth and height of a cube",
        size=3,
        default=(0.5, 0.5, 0.5),
        min=rounds.MIN_RADIUS,
        subtype="XYZ",
        unit="LENGTH",
        precision=3,
        update=redraw_views,
    )
    angle: FloatProperty(
        name="Angle",
        description="How far the tilted line is turned from the horizontal, counter-clockwise",
        subtype="ANGLE",
        default=0.0,
        min=-math.pi,
        max=math.pi,
        update=redraw_views,
    )
    inner: EnumProperty(
        name="Inside",
        description="The lines inside a circle",
        items=rounds.INNERS,
        default="NONE",
        update=redraw_views,
    )
    shape: EnumProperty(
        name="Shape",
        description="A sphere resized as a whole, or an ellipsoid stretched along each dimension",
        items=spheres.SHAPES,
        default="SPHERE",
        update=_shape_changed,
    )
    sides: EnumProperty(
        name="Sides",
        description="Whether two vertical planes cut the sides of a sphere off, as Loomis does",
        items=rounds.SIDES,
        default="NONE",
        update=redraw_views,
    )
    side_color: FloatVectorProperty(
        name="Side Color",
        description="The color of the cuts of the sides, to tell them from the medians",
        subtype="COLOR_GAMMA",
        size=3,
        min=0.0,
        max=1.0,
        default=(0.98, 0.80, 0.08),
        update=redraw_views,
    )
    side_cut: FloatProperty(
        name="Cut",
        description="How far from the center the side planes stand, by fraction of the radius",
        subtype="FACTOR",
        default=rounds.SIDE_CUT,
        min=rounds.MIN_SIDE_CUT,
        max=rounds.MAX_SIDE_CUT,
        update=redraw_views,
    )
    median: EnumProperty(
        name="Median",
        description="The medians cutting a sphere or a cube in horizontal slices of equal height",
        items=rounds.MEDIANS,
        default="NONE",
        update=redraw_views,
    )
    radius_up: FloatProperty(
        name="Vertical Radius",
        description="Half of the length of the vertical line of a cross",
        default=0.5,
        min=rounds.MIN_RADIUS,
        unit="LENGTH",
        step=1,
        precision=3,
        update=redraw_views,
    )
    rings: IntProperty(
        name="Rings",
        description="Number of concentric rings, the outline being the last one",
        default=1,
        min=rounds.MIN_RINGS,
        max=rounds.MAX_RINGS,
        update=redraw_views,
    )
    text_size: IntProperty(
        name="Text Size",
        description="Size of the names and part texts of the guide",
        default=11,
        min=6,
        max=72,
        update=redraw_views,
    )
    part_text: StringProperty(
        name="Part Label",
        description="Written beside each part instead of its fraction, along the bar",
        update=redraw_views,
    )
    show_fractions: BoolProperty(
        name="Fraction",
        description="Mark each part with the fraction it stands for, without a label of its own",
        default=True,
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
    # No longer used, but read from files saved by older versions: each guide has its own size.
    text_size: IntProperty(default=11, min=6, max=72, options={"HIDDEN"})
    # The shadow and background of the texts are shared by all the guides.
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
    settings = scene.proportion_guide
    for guide in settings.guides:
        if not guide.is_property_set("text_size"):
            guide.text_size = settings.text_size
        for field, former in FORMER_TOGGLES.items():
            if not guide.is_property_set(field):
                setattr(guide, field, getattr(guide, former))
        if not guide.all_views:
            # Off where the guide never showed: it does not appear there unasked.
            seen = FORMER_VIEWS.get(guide.axis)
            for view in geometry.ALL_VIEWS if seen else ():
                if view not in seen:
                    setattr(guide, f"show_{view.lower()}", False)
            guide.all_views = True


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
    bpy.app.handlers.load_post.append(upgrade_file)
    # The file already open when the extension is updated: data is out of reach while registering.
    bpy.app.timers.register(upgrade_file, first_interval=0, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(upgrade_file):
        bpy.app.timers.unregister(upgrade_file)
    bpy.app.handlers.load_post.remove(upgrade_file)
    del bpy.types.Scene.proportion_guide
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
