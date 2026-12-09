# SPDX-License-Identifier: GPL-3.0-or-later
"""The guides, stored in the scene and saved with the .blend file.

Guides are independent layers: each has its own bounds, color and display settings.
"""

import math
import re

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

from . import kinds, placement, viewports
from .kinds import cubes, lines, pivots, rounds, spheres, triangles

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

SNAPS = (
    ("NONE", "None", "Corners go where the mouse is"),
    ("FACE", "Face", "Corners catch on the surface of the target object under the mouse"),
    (
        "VOLUME",
        "Volume",
        "Corners catch in the middle of the target object, between where the mouse line comes in "
        "and goes out",
    ),
)

VIEW_MODES = (
    ("FREE", "Free", "Keep the guide in front of the model while the view is turned away"),
    ("FIXED", "Fixed", "Show the guide only in orthographic views looking straight at it"),
)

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


def _get_median_color(guide):
    return tuple(guide.chosen_median_color if guide.own_median_color else guide.color)


def _set_median_color(guide, value):
    guide.chosen_median_color = value
    guide.own_median_color = True


def _view_3d():
    space = bpy.context.space_data
    return space if space is not None and space.type == "VIEW_3D" else None


def _get_shown_here(guide):
    space = _view_3d()
    return viewports.eye(space, guide) if space else guide.visible


def _set_shown_here(guide, value):
    space = _view_3d()
    if space:
        viewports.show(space, guide, value)
    else:
        guide.visible = value


def _position(name):
    return FloatProperty(name=name, unit="LENGTH", step=1, precision=3, update=redraw_views)


def _reach(name):
    return FloatVectorProperty(
        name=name, size=3, subtype="XYZ", unit="LENGTH", precision=3, update=redraw_views
    )


def _corner():
    # A corner of the box of the model, which the guide is placed around.
    return FloatVectorProperty(size=3, options={"HIDDEN"}, update=redraw_views)


def _spread(name):
    return FloatProperty(
        name=name,
        description="Angle between a side of a triangle and its axis",
        subtype="ANGLE",
        default=triangles.SPREAD,
        # Negative for a side moved on its own past the axis.
        min=-triangles.MAX_SPREAD,
        max=triangles.MAX_SPREAD,
        update=redraw_views,
    )


def _label():
    return StringProperty(
        name="Line Name", description="Written at the end of the line", update=redraw_views
    )


def _vertical_median(name, faces):
    return EnumProperty(
        name=name,
        description=f"The vertical medians cutting the {faces} of a cube in slices of equal width",
        items=cubes.VERTICAL_MEDIANS,
        default="NONE",
        update=redraw_views,
    )


def _vertical_parts():
    return IntProperty(
        name="Parts",
        description="Number of equal parts between the vertical medians",
        default=4,
        min=lines.MIN_PARTS,
        max=lines.MAX_PARTS,
        update=redraw_views,
    )


def _median_switch(cut, description):
    return BoolProperty(
        name=cut.title,
        description=description,
        get=lambda guide: cubes.is_on(guide, cut),
        set=lambda guide, on: cubes.switch(guide, cut, on),
        update=redraw_views,
    )


def _line_count(default):
    return IntProperty(
        name="Line",
        description="Lines through the center: the main one, one square to it, then two at 45°",
        default=default,
        min=1,
        max=pivots.MAX_LINES,
        update=redraw_views,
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
    # Whether the 3D views show it, until one of them chooses for itself: see `viewports`.
    visible: _flag("Visible")
    # What tells it from the others for the views, whatever its name and place in the list.
    uid: StringProperty(options={"HIDDEN"})
    # The eye of the list. A property rather than an operator: dragging across eyes sets them all.
    shown_here: BoolProperty(
        name="Show in This View",
        description="Show the guide in this 3D view",
        get=_get_shown_here,
        set=_set_shown_here,
        update=redraw_views,
    )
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
    snap: EnumProperty(
        name="Snap",
        description="What the corners catch on while dragged, of the target object",
        items=SNAPS,
        default="NONE",
    )
    # The four corners of a quad, one after the other.
    quad_points: FloatVectorProperty(size=12, options={"HIDDEN"}, update=redraw_views)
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
        description="How far the guide is turned, counter-clockwise",
        subtype="ANGLE",
        default=0.0,
        min=-math.pi,
        max=math.pi,
        update=redraw_views,
    )
    # The sides of a triangle, whose lengths are `radius` and `radius_up`.
    spread_left: _spread("Left Side Angle")
    spread_right: _spread("Right Side Angle")
    closed: BoolProperty(
        name="Closed",
        description="Close the triangle with its base, or leave it open",
        default=True,
        update=redraw_views,
    )
    line_count: _line_count(1)
    # Crosses of older files, which saved no count, have two.
    cross_line_count: _line_count(2)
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
    # The families of medians of a cube: whether each was switched off, and its button. Nothing is
    # off by default: cubes of older files show the horizontal medians they had.
    off_horizontal: BoolProperty(options={"HIDDEN"})
    off_front: BoolProperty(options={"HIDDEN"})
    off_side: BoolProperty(options={"HIDDEN"})
    medians_horizontal: _median_switch(cubes.HORIZONTAL, "Horizontal medians, all around the cube")
    medians_front: _median_switch(cubes.FRONT, "Vertical medians of the front and back")
    medians_side: _median_switch(cubes.SIDE, "Vertical medians of the sides")
    # That of the guide until one is chosen, as for the cubes of older files.
    median_color: FloatVectorProperty(
        name="Median Color",
        description="The color of the medians of a cube, that of the guide until chosen",
        subtype="COLOR_GAMMA",
        size=3,
        min=0.0,
        max=1.0,
        get=_get_median_color,
        set=_set_median_color,
        update=redraw_views,
    )
    chosen_median_color: FloatVectorProperty(size=3, options={"HIDDEN"})
    own_median_color: BoolProperty(options={"HIDDEN"})
    median_front: _vertical_median("Front / Back Median", "front and back")
    median_side: _vertical_median("Side Median", "sides")
    parts_front: _vertical_parts()
    parts_side: _vertical_parts()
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
    # The names of the vertical medians of a cube.
    label_front_first: _label()
    label_front_second: _label()
    label_front_third: _label()
    label_front_fourth: _label()
    label_front_fifth: _label()
    label_side_first: _label()
    label_side_second: _label()
    label_side_third: _label()
    label_side_fourth: _label()
    label_side_fifth: _label()
    line_width: FloatProperty(
        name="Line Width", default=2.0, min=1.0, max=10.0, subtype="PIXEL", update=redraw_views
    )
    opacity: FloatProperty(
        name="Opacity", default=1.0, min=0.0, max=1.0, subtype="FACTOR", update=redraw_views
    )
    fade_back: BoolProperty(
        name="Fade Back",
        description="Fade the lines on the far side of a volume where the model covers them",
        default=False,
        update=redraw_views,
    )
    fill: FloatProperty(
        name="Fill",
        description="Opacity of the plane filled between the corners, none at zero",
        default=0.25,
        min=0.0,
        max=1.0,
        subtype="FACTOR",
        update=redraw_views,
    )
    back_opacity: FloatProperty(
        name="Back Opacity",
        description="What the covered lines of the far side keep of the opacity, none at zero",
        default=0.25,
        min=0.0,
        max=1.0,
        subtype="FACTOR",
        update=redraw_views,
    )


class ProportionGuideView(bpy.types.PropertyGroup):
    """What was chosen in one 3D view, named by the id of the view: see `view_store`."""

    choices: StringProperty(options={"HIDDEN"})


class ProportionGuideSettings(bpy.types.PropertyGroup):
    # Layers: the first guide of the list is drawn over the others.
    guides: CollectionProperty(type=ProportionGuideGuide)
    active_guide_index: IntProperty(name="Active Guide", update=redraw_views)
    views: CollectionProperty(type=ProportionGuideView)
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


# Dependencies first: a group must be registered before the one that holds it.
CLASSES = (ProportionGuideGuide, ProportionGuideView, ProportionGuideSettings)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.proportion_guide = PointerProperty(type=ProportionGuideSettings)


def unregister():
    del bpy.types.Scene.proportion_guide
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
