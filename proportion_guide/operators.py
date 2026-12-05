# SPDX-License-Identifier: GPL-3.0-or-later
"""Create, order and fit guides."""

import bpy
from bpy.props import BoolProperty, EnumProperty
from mathutils import Vector

from . import geometry
from .properties import AXES, BARS, KINDS, default_name, redraw_views

PALETTE = (
    (0.97, 0.44, 0.44),  # red
    (0.38, 0.65, 0.98),  # blue
    (0.29, 0.87, 0.50),  # green
    (0.96, 0.45, 0.71),  # pink
    (0.98, 0.57, 0.24),  # orange
    (0.98, 0.80, 0.08),  # yellow
)


def _unique_name(base, items):
    taken = {item.name for item in items}
    name, number = base, 1
    while name in taken:
        name = f"{base}.{number:03d}"
        number += 1
    return name


def _active_object_box(context):
    """World-space bounding box of the active object, or None if it has no extent."""
    obj = context.active_object
    if obj is None:
        return None
    evaluated = obj.evaluated_get(context.evaluated_depsgraph_get())
    corners = [evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]
    box_min = tuple(min(corner[i] for corner in corners) for i in range(3))
    box_max = tuple(max(corner[i] for corner in corners) for i in range(3))
    if all(high - low <= 1e-6 for low, high in zip(box_min, box_max, strict=True)):
        return None
    return box_min, box_max


def _fit(guide, box):
    guide.box_min, guide.box_max = box
    guide.start, guide.end, guide.extent_min, guide.extent_max = geometry.fit(
        guide.kind, guide.axis, *box
    )


class _ActiveGuideOperator:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene.proportion_guide.active_guide is not None


class PROPORTIONGUIDE_OT_guide_add(bpy.types.Operator):
    """Add a guide framing the active object, or at the 3D cursor without one"""

    bl_idname = "proportion_guide.guide_add"
    bl_label = "Add Guide"
    bl_options = {"REGISTER", "UNDO"}

    axis: EnumProperty(name="Axis", items=AXES, default="HEIGHT")
    kind: EnumProperty(name="Type", items=KINDS, default="THIRDS")

    def execute(self, context):
        settings = context.scene.proportion_guide
        box = _active_object_box(context) or geometry.default_box(context.scene.cursor.location)
        name = _unique_name(default_name(self.axis, self.kind), settings.guides)
        color = PALETTE[len(settings.guides) % len(PALETTE)]
        # Heights are joined on the right, widths and depths below.
        bar = "MAX" if self.axis == "HEIGHT" else "MIN"
        neighbors = sum(
            other.axis == self.axis and other.bar == bar and other.kind != "LINE"
            for other in settings.guides
        )

        guide = settings.guides.add()
        guide.axis = self.axis
        guide.kind = self.kind
        guide.name = name
        guide.color = color
        for view in geometry.VIEWS[self.axis]:
            setattr(guide, f"show_{view.lower()}", view in geometry.DEFAULT_VIEWS[self.axis])
        guide.bar = bar
        _fit(guide, box)
        if self.kind != "LINE":
            # Each bar a step further out, so that they do not hide one another.
            guide.extent_min, guide.extent_max = geometry.stagger(
                self.axis, guide.extent_min, guide.extent_max, bar, neighbors
            )

        # At the top of the list, so drawn over the others.
        settings.guides.move(len(settings.guides) - 1, 0)
        settings.active_guide_index = 0
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_guide_remove(_ActiveGuideOperator, bpy.types.Operator):
    """Delete the active guide"""

    bl_idname = "proportion_guide.guide_remove"
    bl_label = "Delete Guide"

    def execute(self, context):
        settings = context.scene.proportion_guide
        index = settings.active_guide_index
        settings.guides.remove(index)
        settings.active_guide_index = max(0, min(index, len(settings.guides) - 1))
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_guide_move(_ActiveGuideOperator, bpy.types.Operator):
    """Move the active guide layer: a guide is drawn over those below it in the list"""

    bl_idname = "proportion_guide.guide_move"
    bl_label = "Move Guide"

    direction: EnumProperty(
        name="Direction", items=(("UP", "Up", ""), ("DOWN", "Down", "")), default="UP"
    )

    def execute(self, context):
        settings = context.scene.proportion_guide
        index = settings.active_guide_index
        target = index + (-1 if self.direction == "UP" else 1)
        if not 0 <= target < len(settings.guides):
            return {"CANCELLED"}
        settings.guides.move(index, target)
        settings.active_guide_index = target
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_guide_fit(_ActiveGuideOperator, bpy.types.Operator):
    """Set the bounds and line length of the active guide to frame the active object"""

    bl_idname = "proportion_guide.guide_fit"
    bl_label = "Fit to Active Object"

    def execute(self, context):
        box = _active_object_box(context)
        if box is None:
            self.report({"WARNING"}, "No active object with a size to fit to")
            return {"CANCELLED"}
        _fit(context.scene.proportion_guide.active_guide, box)
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_guide_bar(_ActiveGuideOperator, bpy.types.Operator):
    """Choose the side of the bar joining the lines of the active guide"""

    bl_idname = "proportion_guide.guide_bar"
    bl_label = "Set Bar Side"

    side: EnumProperty(name="Side", items=(*BARS, ("OTHER", "Other Side", "")), default="OTHER")

    @classmethod
    def description(cls, context, properties):
        if properties.side == "OTHER":
            return "Put the bar and its texts on the other side of the lines"
        return next(text for side, _label, text in BARS if side == properties.side)

    def execute(self, context):
        guide = context.scene.proportion_guide.active_guide
        geometry.set_bar(guide, self.side, _active_object_box(context))
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_set_all_visible(_ActiveGuideOperator, bpy.types.Operator):
    """Show or hide every guide"""

    bl_idname = "proportion_guide.set_all_visible"
    bl_label = "Show or Hide All"

    visible: BoolProperty(name="Visible", default=True)

    def execute(self, context):
        for guide in context.scene.proportion_guide.guides:
            guide.visible = self.visible
        redraw_views()
        return {"FINISHED"}


CLASSES = (
    PROPORTIONGUIDE_OT_guide_add,
    PROPORTIONGUIDE_OT_guide_remove,
    PROPORTIONGUIDE_OT_guide_move,
    PROPORTIONGUIDE_OT_guide_fit,
    PROPORTIONGUIDE_OT_guide_bar,
    PROPORTIONGUIDE_OT_set_all_visible,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
