# SPDX-License-Identifier: GPL-3.0-or-later
"""Handles to adjust the active guide in the view, while "Edit in View" is on."""

import math

import bpy
from bpy.props import EnumProperty
from bpy_extras.view3d_utils import (
    location_3d_to_region_2d,
    region_2d_to_origin_3d,
    region_2d_to_vector_3d,
)
from mathutils import Matrix, Vector

from . import geometry, paint, screen, view
from .properties import redraw_views

# Sizes are in pixels, before the interface scale. A grip is described for a line running across
# the screen: (width, height, corner radius). It is turned for a line running up.
GRIPS = {
    "bound": (18.0, 24.0, 7.0),
    "end": (24.0, 18.0, 7.0),
    "bar": (26.0, 26.0, 13.0),
    "flip": (16.0, 16.0, 5.0),
}
FLIP_OFFSET = 28.0  # from the grip in the middle of the bar, along the bar
HANDLE_FACE = (0.10, 0.10, 0.11, 1.0)
# Switching sides is a secondary action: until hovered, its grip is dimmer and thinner than those
# adjusting the guide.
FLIP_ALPHA = 0.55
HOVER_GROWTH = 1.15
HIT_MARGIN = 4.0  # grips are grabbed a little around their outline
WHITE = (1.0, 1.0, 1.0, 1.0)

GRIP_OF = {
    "START": "bound",
    "END": "bound",
    "MIN": "end",
    "MAX": "end",
    "BAR": "bar",
    "FLIP": "flip",  # clicked rather than dragged
}
DESCRIPTIONS = {
    "START": "Drag to move this bound: the lines in between follow",
    "END": "Drag to move this bound: the lines in between follow",
    "MIN": "Drag to change the length of the lines",
    "MAX": "Drag to change the length of the lines",
    "BAR": "Drag along the bar to move the whole guide, across it to move the bar",
}

# The handle under the mouse in each region, as reported by the gizmos while drawing.
_hovered = {}


def _grip_size(grip, upright, hovered, scale):
    """Width, height and corner radius of a grip on screen."""
    width, height, radius = GRIPS[grip]
    if upright:
        width, height = height, width
    growth = scale * (HOVER_GROWTH if hovered else 1.0)
    return width * growth, height * growth, radius * growth


def _view_of(context, guide):
    """The view the guide is drawn as in the current region, None if it is not shown there."""
    settings = context.scene.proportion_guide
    direction = view.direction(context.region_data)
    return view.of_guide(guide, direction, math.degrees(settings.free_angle))


def _active_handles(context):
    """The grips of the active guide in a view: {handle: (position in pixels, upright)}."""
    guide = context.scene.proportion_guide.active_guide
    region, region_3d = context.region, context.region_data
    if not context.window_manager.proportion_guide_edit or guide is None:
        return {}
    side = _view_of(context, guide)
    points = geometry.handles(guide, side) if side else {}
    if not points:
        return {}

    def project(point):
        position = location_3d_to_region_2d(region, region_3d, point)
        return None if position is None else (position.x, position.y)

    ends = [project(point) for point in geometry.segment(guide, side, guide.start)]
    upright = None not in ends and abs(ends[1][1] - ends[0][1]) > abs(ends[1][0] - ends[0][0])
    projected = ((key, project(point)) for key, point in points.items())
    grips = {key: (position, upright) for key, position in projected if position is not None}
    if "BAR" in grips:
        bar = [project(point) for point in geometry.bar_segment(guide, side)]
        if None not in bar:
            offset = FLIP_OFFSET * context.preferences.system.ui_scale
            grips["FLIP"] = screen.beside(grips["BAR"][0], *bar, offset), upright
    return grips


def paint_handles(context):
    """Draw the grips. Called after the lines, which would otherwise cross them."""
    if not context.space_data.show_gizmo:  # hidden gizmos cannot be grabbed
        return
    handles = _active_handles(context)
    if not handles:
        return
    guide = context.scene.proportion_guide.active_guide
    scale = context.preferences.system.ui_scale
    hovered = _hovered.get(context.region.as_pointer())
    for key, (center, upright) in handles.items():
        _paint_grip(GRIP_OF[key], center, upright, key == hovered, tuple(guide.color), scale)


def _paint_grip(grip, center, upright, hovered, color, scale):
    width, height, radius = _grip_size(grip, upright, hovered, scale)
    tint = (*color, 1.0)
    quiet = grip == "flip"
    line = (*color, FLIP_ALPHA) if quiet else tint
    # Under the mouse, the colors swap.
    fill, edge, sign = (tint, WHITE, HANDLE_FACE) if hovered else (HANDLE_FACE, line, line)
    border, stroke = (1.0, 1.2) if quiet else (1.6, 1.7)
    paint.button(center, (width, height), radius, fill, edge, border * scale, scale)

    growth = scale * (HOVER_GROWTH if hovered else 1.0)
    paint.strokes(_sign(grip, center, upright, growth), stroke * scale, sign)


def _sign(grip, center, upright, growth):
    """The arrows of a grip, showing where it goes."""
    along, across = ((0, 1), (1, 0)) if upright else ((1, 0), (0, 1))  # of the lines

    def at(forward, aside=0.0):
        return tuple(
            center[i] + (along[i] * forward + across[i] * aside) * growth for i in range(2)
        )

    def toward(axis, way):
        return (axis[0] * way, axis[1] * way)

    segments = []
    if grip == "flip":  # two opposite arrows: swap sides
        for way in (1, -1):
            tip = at(3.8 * way, 2.4 * way)
            segments.append((at(-3.8 * way, 2.4 * way), tip))
            segments += screen.chevron(tip, toward(along, way), 2.2 * growth)
        return segments
    for way in (1, -1):
        if grip in ("end", "bar"):
            tip = at(7.0 * way)
            segments += screen.chevron(tip, toward(along, way), 3.2 * growth)
            if grip == "bar":  # shafts make the four arrows a "move" sign
                segments.append((center, tip))
        if grip in ("bound", "bar"):
            tip = at(0.0, 7.0 * way)
            segments += screen.chevron(tip, toward(across, way), 3.2 * growth)
            if grip == "bar":
                segments.append((center, tip))
    return segments


class PROPORTIONGUIDE_OT_handle_drag(bpy.types.Operator):
    """Drag a handle of the active guide. Right click or Esc cancels"""

    bl_idname = "proportion_guide.handle_drag"
    bl_label = "Move Guide Handle"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    handle: EnumProperty(
        name="Handle", items=tuple((key, key.title(), "") for key in geometry.HANDLES)
    )

    @classmethod
    def description(cls, context, properties):
        return f"{DESCRIPTIONS[properties.handle]}. Right click or Esc cancels"

    def invoke(self, context, event):
        guide = context.scene.proportion_guide.active_guide
        if guide is None or context.region_data is None:
            return {"CANCELLED"}
        self._view = _view_of(context, guide)
        points = geometry.handles(guide, self._view) if self._view else {}
        if self.handle not in points:
            return {"CANCELLED"}
        self._anchor = Vector(points[self.handle])
        self._saved = geometry.snapshot(guide)
        self._grabbed = self._under_mouse(context, event)
        if self._grabbed is None:
            return {"CANCELLED"}
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        guide = context.scene.proportion_guide.active_guide
        if event.type == "MOUSEMOVE":
            under = self._under_mouse(context, event)
            if under is not None:
                geometry.drag(guide, self._view, self.handle, self._saved, under - self._grabbed)
                redraw_views()
        elif event.type == "LEFTMOUSE" and event.value == "RELEASE":
            return {"FINISHED"}
        elif event.type in {"RIGHTMOUSE", "ESC"}:
            geometry.restore(guide, self._saved)
            redraw_views()
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}

    def _under_mouse(self, context, event):
        """World position under the mouse in the plane of the lines, maybe seen askew."""
        region, region_3d = context.region, context.region_data
        mouse = (event.mouse_region_x, event.mouse_region_y)
        index = geometry.NORMAL_INDEX[self._view]
        point = geometry.on_plane(
            region_2d_to_origin_3d(region, region_3d, mouse),
            region_2d_to_vector_3d(region, region_3d, mouse),
            index,
            self._anchor[index],
            forward_only=region_3d.is_perspective,
        )
        return None if point is None else Vector(point)


class PROPORTIONGUIDE_GT_handle(bpy.types.Gizmo):
    """The grabbable area of a grip. It is painted by `paint_handles`, over the lines"""

    bl_idname = "PROPORTIONGUIDE_GT_handle"

    __slots__ = ("key", "center", "upright", "scale")

    def setup(self):
        self.key, self.center, self.upright, self.scale = "START", (0.0, 0.0), False, 1.0

    def test_select(self, context, location):
        grip = GRIP_OF[self.key]
        width, height, _radius = _grip_size(grip, self.upright, self.is_highlight, self.scale)
        margin = HIT_MARGIN * self.scale
        inside = all(
            abs(location[i] - self.center[i]) <= side / 2 + margin
            for i, side in enumerate((width, height))
        )
        return 0 if inside else -1

    def draw(self, context):
        if self.is_highlight:
            _hovered[context.region.as_pointer()] = self.key


class PROPORTIONGUIDE_GGT_handles(bpy.types.GizmoGroup):
    bl_idname = "PROPORTIONGUIDE_GGT_handles"
    bl_label = "Proportion Guide Handles"
    bl_space_type = "VIEW_3D"
    bl_region_type = "WINDOW"
    bl_options = {"PERSISTENT", "SHOW_MODAL_ALL"}  # a 2D group: positions are in pixels

    @classmethod
    def poll(cls, context):
        return (
            context.window_manager.proportion_guide_edit
            and context.scene.proportion_guide.active_guide is not None
        )

    def setup(self, context):
        self._handles = {}
        for key in GRIP_OF:
            gizmo = self.gizmos.new(PROPORTIONGUIDE_GT_handle.bl_idname)
            if key == "FLIP":
                gizmo.target_set_operator("proportion_guide.guide_bar").side = "OTHER"
            else:
                gizmo.target_set_operator("proportion_guide.handle_drag").handle = key
            gizmo.key = key
            gizmo.use_draw_modal = True
            self._handles[key] = gizmo

    def draw_prepare(self, context):
        # Runs before the gizmos draw, which report again what is under the mouse.
        _hovered.pop(context.region.as_pointer(), None)
        handles = _active_handles(context)
        for key, gizmo in self._handles.items():
            gizmo.hide = key not in handles
            if gizmo.hide:
                continue
            gizmo.center, gizmo.upright = handles[key]
            gizmo.matrix_basis = Matrix.Translation((*gizmo.center, 0.0))
            gizmo.scale = context.preferences.system.ui_scale


# The gizmo first: the group creates instances of it.
CLASSES = (PROPORTIONGUIDE_OT_handle_drag, PROPORTIONGUIDE_GT_handle, PROPORTIONGUIDE_GGT_handles)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    _hovered.clear()
