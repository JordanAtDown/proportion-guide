# SPDX-License-Identifier: GPL-3.0-or-later
"""Handles to adjust the active guide in the view, unless it is locked."""

import math

import bpy
from bpy.props import EnumProperty
from bpy_extras.view3d_utils import (
    location_3d_to_region_2d,
    region_2d_to_location_3d,
    region_2d_to_origin_3d,
    region_2d_to_vector_3d,
)
from mathutils import Matrix, Vector

from .. import kinds, viewports
from ..core import geometry, screen, shortcuts
from ..properties import redraw_views
from . import paint

# Sizes are in pixels, before the interface scale. A grip is described for a line running across
# the screen: (width, height, corner radius). It is turned for a line running up.
GRIPS = {
    "bound": (18.0, 24.0, 7.0),
    "end": (24.0, 18.0, 7.0),
    "bar": (26.0, 26.0, 13.0),
    "flip": (16.0, 16.0, 5.0),
    "recenter": (18.0, 18.0, 6.0),
    "back": (18.0, 18.0, 6.0),
    "size": (22.0, 22.0, 11.0),
    "corner": (20.0, 20.0, 10.0),
    "angle_left": (26.0, 26.0, 13.0),
    "angle_right": (26.0, 26.0, 13.0),
    "angle_tip": (26.0, 26.0, 13.0),
    "isosceles": (18.0, 18.0, 6.0),
}
FLIP_OFFSET = 28.0  # from the grip in the middle of the bar, along the bar
RECENTER_OFFSET = 30.0  # from the grip it sits beside
BACK_OFFSET = 26.0  # from the grip recentering the guide, to its right
ISOSCELES_OFFSET = 26.0  # the same, for the guides with two sides to even out
HANDLE_FACE = (0.10, 0.10, 0.11, 1.0)
# Switching sides is a secondary action: until hovered, its grip is dimmer and thinner than those
# adjusting the guide.
FLIP_ALPHA = 0.55
# On the button fading the far side of a volume, the near edges of its sign are bold; the far ones
# are thin and pale while faded.
# The curves of the ball need more room between them.
NEAR_STROKE = {"box": 1.2, "ball": 1.0, "quad": 1.2}
FAR_STROKE = 0.8
# Of the color of the sign, the rest being that of the button. A secondary action as recentering:
# until hovered, even the near edges are not at full strength.
NEAR_STRENGTH = 0.75
FAR_STRENGTH = 0.22
HOVER_GROWTH = 1.15
HIT_MARGIN = 4.0  # grips are grabbed a little around their outline
SNAP_PIXELS = 10.0  # how close a dragged handle gets to another guide before catching on it
WHITE = (1.0, 1.0, 1.0, 1.0)

GRIP_OF = {
    "START": "bound",
    "END": "bound",
    "MIN": "end",
    "MAX": "end",
    "BAR": "bar",
    "FLIP": "flip",  # clicked rather than dragged
    "CENTER": "bar",
    "RADIUS": "end",
    "TOP": "end",
    "LENGTH": "end",
    "WIDTH": "end",
    "WIDTH_LOW": "end",
    "DEPTH": "end",
    "DEPTH_LOW": "end",
    "HEIGHT": "end",
    "HEIGHT_LOW": "end",
    "SIZE": "size",
    "LEFT_END": "angle_left",
    "RIGHT_END": "angle_right",
    "TIP": "angle_tip",
    "CORNER_1": "corner",
    "CORNER_2": "corner",
    "CORNER_3": "corner",
    "CORNER_4": "corner",
    "RECENTER": "recenter",  # clicked rather than dragged
    "BACK": "back",  # clicked rather than dragged
    "ISOSCELES": "isosceles",  # clicked rather than dragged
}

# The handle under the mouse in each region, as reported by the gizmos while drawing.
_hovered = {}
# The handle being dragged in each region, which stays the one the view stresses until it is let go.
_dragged = {}


def _grip_size(grip, upright, hovered, scale):
    """Width, height and corner radius of a grip on screen."""
    width, height, radius = GRIPS[grip]
    if upright:
        width, height = height, width
    growth = scale * (HOVER_GROWTH if hovered else 1.0)
    return width * growth, height * growth, radius * growth


def _active_handles(context):
    """The grips of the active guide in a view: {handle: (position in pixels, upright)}."""
    guide = context.scene.proportion_guide.active_guide
    region, region_3d = context.region, context.region_data
    if guide is None or guide.locked:
        return {}
    kind = kinds.of(guide)
    sight = viewports.sight(context, guide)
    points = kind.handles(guide, sight) if sight else {}
    if not points:
        return {}

    def project(point):
        position = location_3d_to_region_2d(region, region_3d, point)
        return None if position is None else (position.x, position.y)

    main = kind.main_segment(guide, sight)
    ends = [project(point) for point in main] if main else [None]
    upright = None not in ends and abs(ends[1][1] - ends[0][1]) > abs(ends[1][0] - ends[0][0])
    projected = ((key, project(point)) for key, point in points.items())
    vertical = kind.vertical_grips(guide, sight)
    grips = {
        key: (position, upright or key in vertical)
        for key, position in projected
        if position is not None
    }
    scale = context.preferences.system.ui_scale
    if kind.recenter_anchor in grips:
        # Beside the grip, along the guide where it runs, else below it.
        anchor = grips[kind.recenter_anchor][0]
        if None not in ends:
            grips["RECENTER"] = screen.beside(anchor, *ends, RECENTER_OFFSET * scale), upright
        else:
            grips["RECENTER"] = (anchor[0], anchor[1] - RECENTER_OFFSET * scale), False
    if kind.uses_back and "RECENTER" in grips:
        x, y = grips["RECENTER"][0]
        grips["BACK"] = (x + BACK_OFFSET * scale, y), False
    if kind.uses_isosceles and "RECENTER" in grips:
        x, y = grips["RECENTER"][0]
        grips["ISOSCELES"] = (x + ISOSCELES_OFFSET * scale, y), False
    bar = kind.bar_segment(guide, sight) if "BAR" in grips else None
    if bar:
        bar = [project(point) for point in bar]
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
    color = tuple(guide.color)
    for key, (center, upright) in handles.items():
        grip = GRIP_OF[key]
        _paint_grip(grip, center, upright, key == hovered, color, scale)
        if grip == "back":
            growth = scale * (HOVER_GROWTH if key == hovered else 1.0)
            shape = kinds.of(guide).back_sign
            _paint_volume(shape, center, key == hovered, guide.fade_back, color, growth, scale)


def stressed_handle(context):
    """The handle of the active guide the view stresses, and whether it is being dragged: the one
    dragged, else the one under the mouse; only those that change the guide, not its buttons."""
    guide = context.scene.proportion_guide.active_guide
    if guide is None:
        return None, False
    region = context.region.as_pointer()
    dragging = region in _dragged
    key = _dragged[region] if dragging else _hovered.get(region)
    return (key if key in kinds.of(guide).handle_help else None), dragging


def _paint_grip(grip, center, upright, hovered, color, scale):
    width, height, radius = _grip_size(grip, upright, hovered, scale)
    tint = (*color, 1.0)
    quiet = grip in ("flip", "recenter", "back", "isosceles")
    line = (*color, FLIP_ALPHA) if quiet else tint
    # Under the mouse, the colors swap.
    fill, edge, sign = (tint, WHITE, HANDLE_FACE) if hovered else (HANDLE_FACE, line, line)
    border, stroke = (1.0, 1.2) if quiet else (1.6, 1.7)
    paint.button(center, (width, height), radius, fill, edge, border * scale, scale)
    if grip == "back":  # its sign is in two strengths, painted apart
        return

    growth = scale * (HOVER_GROWTH if hovered else 1.0)
    paint.strokes(_sign(grip, center, upright, growth), stroke * scale, sign)


def _volume_edges(shape):
    """The edges of a "ball" or a "box" around the middle of its button, as (near, far) segments."""

    def path(points):
        return list(zip(points, points[1:], strict=False))

    if shape == "box":
        a, b, c, d = (-5.0, -5.0), (1.5, -5.0), (1.5, 1.5), (-5.0, 1.5)
        e, f, g, h = [(x + 3.5, y + 3.5) for x, y in (a, b, c, d)]
        near = path([a, b, c, d, a]) + path([b, f, g, c]) + path([d, h, g])
        return near, [(a, e), (e, f), (e, h)]

    if shape == "quad":  # a tilted quadrilateral, its two far sides at the back
        a, b, c, d = (-5.5, -3.0), (3.5, -4.5), (5.5, 3.0), (-3.5, 4.5)
        return path([a, b, c]), [(c, d), (d, a)]

    def arc(width, height, first, last):
        angles = (math.radians(angle) for angle in range(first, last + 1, 15))
        return path([(width * math.cos(a), height * math.sin(a)) for a in angles])

    # The outline, then the near and far halves of the equator and of a meridian.
    near = arc(5.5, 5.5, 0, 360) + arc(5.5, 2.4, 180, 360) + arc(2.4, 5.5, 90, 270)
    return near, arc(5.5, 2.4, 0, 180) + arc(2.4, 5.5, -90, 90)


def _paint_volume(shape, center, hovered, faded, color, growth, scale):
    """The sign of the button fading the far side of a volume: that volume, seen through."""
    # As on the other grips, the colors swap under the mouse.
    face, sign = (color, HANDLE_FACE[:3]) if hovered else (HANDLE_FACE[:3], color)

    def mixed(strength):
        # Mixed rather than see-through, which would darken where the strokes overlap.
        return (*(f + (s - f) * strength for s, f in zip(sign, face, strict=True)), 1.0)

    near, far = (
        [tuple((center[0] + x * growth, center[1] + y * growth) for x, y in edge) for edge in edges]
        for edges in _volume_edges(shape)
    )
    if faded:
        paint.strokes(far, FAR_STROKE * scale, mixed(FAR_STRENGTH))
    else:
        near += far
    strength = 1.0 if hovered else NEAR_STRENGTH
    paint.strokes(near, NEAR_STROKE[shape] * scale, mixed(strength))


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
    if grip == "angle_tip":  # the angle at a tip, with the arc it opens along
        tip = at(0.0, 6.5)
        segments += [(tip, at(-5.0, -3.5)), (tip, at(5.0, -3.5))]
        angles = (math.radians(angle) for angle in range(-125, -54, 10))
        arc = [at(10.5 * math.cos(a), 6.5 + 10.5 * math.sin(a)) for a in angles]
        return segments + list(zip(arc, arc[1:], strict=False))
    if grip.startswith("angle"):  # the sign of an angle, opening as that corner of a triangle
        way = 1 if grip == "angle_left" else -1

        def corner(x, y):
            return at(way * x, y)

        vertex = corner(-5.5, -4.5)
        segments += [(vertex, corner(6.0, -4.5)), (vertex, corner(2.0, 6.0))]
        angles = (math.radians(angle) for angle in range(0, 55, 9))
        arc = [corner(-5.5 + 7.0 * math.cos(a), -4.5 + 7.0 * math.sin(a)) for a in angles]
        return segments + list(zip(arc, arc[1:], strict=False))
    if grip == "size":  # two arrows on the diagonal, the way a whole volume grows
        for way in (1, -1):
            tip = at(5.0 * way, 5.0 * way)
            segments.append((at(1.5 * way, 1.5 * way), tip))
            segments += screen.chevron(tip, toward((0.7071, 0.7071), way), 3.0 * growth)
        return segments
    if grip == "isosceles":  # a triangle, its two equal sides ticked as in geometry
        tip, left, right = at(0.0, 5.0), at(-4.4, -3.8), at(4.4, -3.8)
        segments += [(tip, left), (tip, right), (left, right)]
        for way in (1, -1):
            segments.append((at(0.6 * way, -0.2), at(3.8 * way, 1.4)))
        return segments
    if grip == "recenter":  # a sight: four ticks around a gap
        for way in (1, -1):
            segments.append((at(2.0 * way), at(5.0 * way)))
            segments.append((at(0.0, 2.0 * way), at(0.0, 5.0 * way)))
        return segments
    if grip == "flip":  # two opposite arrows: swap sides
        for way in (1, -1):
            tip = at(3.8 * way, 2.4 * way)
            segments.append((at(-3.8 * way, 2.4 * way), tip))
            segments += screen.chevron(tip, toward(along, way), 2.2 * growth)
        return segments
    reach = 6.0 if grip == "corner" else 7.0  # a corner is the smaller grip
    for way in (1, -1):
        if grip in ("end", "bar", "corner"):
            tip = at(reach * way)
            segments += screen.chevron(tip, toward(along, way), 3.2 * growth)
            if grip == "bar":  # shafts make the four arrows a "move" sign
                segments.append((center, tip))
        if grip in ("bound", "bar", "corner"):
            tip = at(0.0, reach * way)
            segments += screen.chevron(tip, toward(across, way), 3.2 * growth)
            if grip == "bar":
                segments.append((center, tip))
    return segments


def _targets(context, guide, sight):
    """The anchors of the other guides seen from the same side as the dragged one."""
    targets = []
    for other in context.scene.proportion_guide.guides:
        if other.as_pointer() == guide.as_pointer():
            continue
        seen = viewports.sight(context, other)
        if seen and seen.side == sight.side:
            targets.extend(kinds.of(other).anchors(other, seen))
    return targets


class PROPORTIONGUIDE_OT_handle_drag(bpy.types.Operator):
    """Drag a handle of the active guide. Right click or Esc cancels"""

    bl_idname = "proportion_guide.handle_drag"
    bl_label = "Move Guide Handle"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    handle: EnumProperty(
        name="Handle", items=tuple((key, key.title(), "") for key in kinds.handle_keys())
    )

    @classmethod
    def description(cls, context, properties):
        text = kinds.describe_handle(properties.handle)
        guide = context.scene.proportion_guide.active_guide
        if guide is not None and kinds.of(guide).key_turn_step:
            text += f". {shortcuts.TURN.label} while dragging: turn"
        return f"{text}. Right click or {shortcuts.CANCEL.label} cancels"

    def invoke(self, context, event):
        guide = context.scene.proportion_guide.active_guide
        if guide is None or context.region_data is None:
            return {"CANCELLED"}
        self._kind = kinds.of(guide)
        self._sight = viewports.sight(context, guide)
        points = self._kind.handles(guide, self._sight) if self._sight else {}
        if self.handle not in points:
            return {"CANCELLED"}
        self._anchor = Vector(points[self.handle])
        self._plane = self._kind.drag_plane(guide, self._sight, self._anchor)
        self._saved = self._kind.snapshot(guide)
        self._started = self._ray(context, event)
        self._grabbed = self._under_mouse(context, event)
        if self._grabbed is None:
            return {"CANCELLED"}
        self._axis = None  # the axis of the world the drag is held to, if any
        self._turning = None  # where the guide is turned from, while it is
        # What the handle can catch on. Stepped handles keep to their steps instead.
        catches = self._kind.uses_anchors and self.handle not in self._kind.snapped_handles
        self._targets = _targets(context, guide, self._sight) if catches else []
        self._reach = self._snap_reach(context)
        # The object the handle catches on, if the guide is set to and the handle can.
        self._surface = (
            guide.target
            if guide.snap != "NONE" and self.handle in self._kind.snap_handles
            else None
        )
        self._volume = guide.snap == "VOLUME"
        self._announce(context, event)
        _dragged[context.region.as_pointer()] = self.handle
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        guide = context.scene.proportion_guide.active_guide
        if event.type == "MOUSEMOVE":
            self._move(context, event, guide)
        elif event.type in shortcuts.AXES and event.value == "PRESS" and self._can_hold_to_axis():
            # As Blender does: the key of an axis holds the move to it, and the same key frees it.
            axis = shortcuts.AXES[event.type]
            self._axis = None if self._axis == axis else axis
            self._announce(context, event)
            self._move(context, event, guide)
        elif shortcuts.TURN.pressed(event) and self._kind.key_turn_step:
            # From where the mouse is; the same key goes back to moving the handle.
            under = self._under_mouse(context, event)
            self._turning = under if self._turning is None else None
            self._announce(context, event)
            self._move(context, event, guide)
        elif self._changes_with(event):
            # Pressed or released: what the key changes applies at once, where the mouse is.
            self._announce(context, event)
            self._move(context, event, guide)
        elif shortcuts.CONFIRM.released(event):
            self._announce(context, event, done=True)
            _dragged.pop(context.region.as_pointer(), None)
            redraw_views()
            return {"FINISHED"}
        elif event.type in shortcuts.CANCEL.events:
            self._kind.restore(guide, self._saved)
            self._announce(context, event, done=True)
            _dragged.pop(context.region.as_pointer(), None)
            redraw_views()
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}

    def _changes_with(self, event):
        """Whether an event is a modifier that changes this drag."""
        if event.type in shortcuts.FINE.events:
            stepped = self.handle in self._kind.snapped_handles
            caught = bool(self._targets) or self._surface is not None
            return stepped or caught or self._turning is not None
        return event.type in shortcuts.FREE.events and self.handle in self._kind.free_handles

    def _can_hold_to_axis(self):
        return self.handle in self._kind.axis_handles

    def _is_free(self, event):
        """Whether the handle is moved free of the symmetry of the guide."""
        return shortcuts.FREE.held(event) and self.handle in self._kind.free_handles

    def _announce(self, context, event, done=False):
        """Say in the header of the area how the handle is moved, while it is."""
        if context.area is None:
            return
        context.area.header_text_set(None if done else self._help(event))

    def _help(self, event):
        """What the header says of the drag, None for nothing."""
        free = self._is_free(event)
        return shortcuts.drag_help(
            fine=shortcuts.FINE.held(event),
            free=free,
            step=self._kind.step_of(self.handle, free),
            freeing=self._kind.free_handles.get(self.handle),
            turn_step=self._kind.key_turn_step,
            turning=self._turning is not None,
            can_hold=self._can_hold_to_axis(),
            axis=self._axis,
            catching=bool(self._targets) or self._surface is not None,
        )

    def _move(self, context, event, guide):
        fine = shortcuts.FINE.held(event)
        if self._turning is not None:
            under = self._under_mouse(context, event)
            if under is not None:
                self._kind.turn(
                    guide,
                    self._sight,
                    self._saved,
                    tuple(self._turning),
                    tuple(under),
                    2 * self._reach,  # twice the reach of snapping still counts as the center
                    fine,
                )
                redraw_views()
            return
        moved = self._moved(context, event)
        if self._surface is not None and self._axis is None and not fine:
            # On the object where the mouse is over it, otherwise where the mouse is.
            point = self._on_surface(context, event)
            if point is not None:
                moved = tuple(point - self._anchor)
        if moved is not None:
            if self._targets and not fine:
                moved = self._kind.attract(
                    guide,
                    self._sight,
                    self.handle,
                    self._saved,
                    moved,
                    self._targets,
                    self._reach,
                    self._axis,
                )
            free = self._is_free(event)
            drag = self._kind.drag_free if free else self._kind.drag
            drag(guide, self._sight, self.handle, self._saved, moved)
            if self._kind.step_of(self.handle, free) and not fine:
                self._kind.snap(guide, self._sight, self.handle, free)
            redraw_views()

    def _moved(self, context, event):
        """How far the mouse took the handle from where it was grabbed, as a world vector."""
        if self._axis is None:
            under = self._under_mouse(context, event)
            return None if under is None else tuple(under - self._grabbed)
        axis = tuple(1.0 if i == self._axis else 0.0 for i in range(3))
        # Where the mouse comes closest to the line of the axis through the handle, from the start.
        before = geometry.along_line(*self._started, self._anchor, axis)
        now = geometry.along_line(*self._ray(context, event), self._anchor, axis)
        if before is None or now is None:
            return None
        return tuple(a * (now - before) for a in axis)

    def _on_surface(self, context, event):
        """Where the line of sight through the mouse meets the target object: its surface, or the
        middle of the volume. None if it misses it."""
        depsgraph = context.evaluated_depsgraph_get()
        evaluated = self._surface.evaluated_get(depsgraph)
        matrix = evaluated.matrix_world
        inverse = matrix.inverted_safe()
        # To start again just past a surface: a ten-thousandth of the object.
        step = evaluated.dimensions.length * 1e-4

        def cast(origin, direction):
            # In the space of the object, which the ray is cast in.
            start = inverse @ Vector(origin)
            sense = (inverse.to_3x3() @ Vector(direction)).normalized()
            try:
                found, location, *_rest = evaluated.ray_cast(start, sense, depsgraph=depsgraph)
            except RuntimeError:  # an object without a mesh
                return None
            return tuple(matrix @ location) if found else None

        origin, direction = self._ray(context, event)
        point = geometry.surface_point(cast, origin, direction, self._volume, step)
        return None if point is None else Vector(point)

    def _snap_reach(self, context):
        """`SNAP_PIXELS` as a world distance, at the depth of the dragged handle."""
        region, region_3d = context.region, context.region_data
        at = location_3d_to_region_2d(region, region_3d, self._anchor)
        if at is None:
            return 0.0
        here, there = (
            region_2d_to_location_3d(region, region_3d, point, self._anchor)
            for point in (at, at + Vector((1.0, 0.0)))
        )
        return SNAP_PIXELS * context.preferences.system.ui_scale * (there - here).length

    def _ray(self, context, event):
        """The line of sight through the mouse: (origin, direction)."""
        region, region_3d = context.region, context.region_data
        mouse = (event.mouse_region_x, event.mouse_region_y)
        return (
            tuple(region_2d_to_origin_3d(region, region_3d, mouse)),
            tuple(region_2d_to_vector_3d(region, region_3d, mouse)),
        )

    def _under_mouse(self, context, event):
        """World position under the mouse in the plane of the handle, maybe seen askew."""
        point = geometry.on_plane_through(
            *self._ray(context, event),
            *self._plane,
            forward_only=context.region_data.is_perspective,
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
    bl_label = "Sculpt Guides Handles"
    bl_space_type = "VIEW_3D"
    bl_region_type = "WINDOW"
    bl_options = {"PERSISTENT", "SHOW_MODAL_ALL"}  # a 2D group: positions are in pixels

    @classmethod
    def poll(cls, context):
        guide = context.scene.proportion_guide.active_guide
        return guide is not None and not guide.locked

    def setup(self, context):
        self._handles = {}
        for key in GRIP_OF:
            gizmo = self.gizmos.new(PROPORTIONGUIDE_GT_handle.bl_idname)
            if key == "FLIP":
                gizmo.target_set_operator("proportion_guide.guide_bar").side = "OTHER"
            elif key == "RECENTER":
                gizmo.target_set_operator("proportion_guide.guide_center")
            elif key == "BACK":
                gizmo.target_set_operator("proportion_guide.guide_fade_back")
            elif key == "ISOSCELES":
                gizmo.target_set_operator("proportion_guide.guide_isosceles")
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
    _dragged.clear()
