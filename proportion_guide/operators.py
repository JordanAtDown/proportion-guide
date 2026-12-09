# SPDX-License-Identifier: GPL-3.0-or-later
"""Create, order and turn guides."""

import bpy
from bpy.props import BoolProperty, EnumProperty

from . import kinds, placement, viewports
from .core import geometry, listing
from .core.view import direction, side
from .kinds import lines
from .properties import (
    AXES,
    BARS,
    KINDS,
    ORIENTATIONS,
    default_name,
    has_default_name,
    redraw_views,
    rename_after_settings,
    unique_name,
)

PALETTE = (
    (0.97, 0.44, 0.44),  # red
    (0.38, 0.65, 0.98),  # blue
    (0.29, 0.87, 0.50),  # green
    (0.96, 0.45, 0.71),  # pink
    (0.98, 0.57, 0.24),  # orange
    (0.98, 0.80, 0.08),  # yellow
)


# The buttons of the filters: (key, name, what it does).
FILTERS = tuple(
    (
        key,
        key.title(),
        "Show all the guides"
        if key == listing.ALL
        else f"Show the 2D guides of the {key.lower()} view. Click again to remove this view",
    )
    for key in listing.FILTERS
)


def _contrasting(color):
    """The color of the palette furthest from `color`, for lines that must stand out of it."""

    def gap(other):
        return sum((a - b) ** 2 for a, b in zip(color, other, strict=True))

    return max(PALETTE, key=gap)


def _active_object_box(context):
    return placement.object_box(context.active_object, context.evaluated_depsgraph_get())


def _view_3d(context):
    """The 3D view an operator is run from, None from a script run elsewhere."""
    space = context.space_data
    return space if space is not None and space.type == "VIEW_3D" else None


def _guide_box(guide, context):
    """The box the guide is placed around; for guides of older files, that of the active object."""
    box = (tuple(guide.box_min), tuple(guide.box_max))
    return _active_object_box(context) if box[0] == box[1] else box


# The view an operator works from, given by scripts; else the one the user is looking from.
VIEWS = (("CURRENT", "Current", ""), *((view, view.title(), "") for view in geometry.NORMAL_INDEX))


def _seen_view(context, chosen):
    """The side the user looks from, unless a script chose one."""
    if chosen != "CURRENT":
        return chosen
    space = _view_3d(context)
    if space is None:
        return "FRONT"
    return side(direction(space.region_3d))


def _view_choice():
    options = {"HIDDEN", "SKIP_SAVE"}
    return EnumProperty(name="View", items=VIEWS, default="CURRENT", options=options)


def _usual_bar(axis):
    # Heights are joined on the right, widths and depths below.
    return "MAX" if axis == "HEIGHT" else "MIN"


def _show_usual_views(guide, seen):
    """Show a guide from the front, back and sides, and where it is made from if elsewhere."""
    wanted = (*geometry.DEFAULT_VIEWS, seen, geometry.OPPOSITE_VIEW[seen])
    for view in geometry.ALL_VIEWS:
        setattr(guide, f"show_{view.lower()}", view in wanted)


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

    axis: EnumProperty(name="Direction", items=AXES, default="HEIGHT", options={"SKIP_SAVE"})
    kind: EnumProperty(name="Type", items=KINDS, default="THIRDS")
    view: _view_choice()

    @classmethod
    def description(cls, context, properties):
        label = kinds.get(properties.kind).label
        return f"Add a {label} guide in front of the active object, or at the 3D cursor without one"

    def execute(self, context):
        settings = context.scene.proportion_guide
        box = _active_object_box(context)
        target = context.active_object if box else None
        seen = _seen_view(context, self.view)
        kind = kinds.get(self.kind)
        name = unique_name(default_name(self.axis, self.kind), settings.guides)
        color = PALETTE[len(settings.guides) % len(PALETTE)]

        settings.guides.add()
        # At the top of the list, so drawn over the others.
        settings.guides.move(len(settings.guides) - 1, 0)
        settings.active_guide_index = 0
        guide = settings.active_guide
        guide.axis = self.axis
        guide.kind = self.kind
        guide.name = name
        guide.color = color
        guide.side_color = _contrasting(color)
        if kind.uses_bar:
            guide.bar = _usual_bar(self.axis)
        # Set here and not as the default, which guides of older files would take.
        guide.free_view = kind.uses_views
        guide.fade_back = kind.uses_back
        guide.locked = False  # to be placed right away
        guide.target = target
        box = box or geometry.default_box(context.scene.cursor.location)
        if kind.uses_views:
            _show_usual_views(guide, seen)
        placement.frame(guide, settings.guides, box)
        kind.face_view(guide, seen)
        viewports.identify(guide)
        space = _view_3d(context)
        if space:  # even where all the others were hidden
            viewports.show(space, guide, True)
            # A new guide is never left out of the list it was added from.
            if not viewports.listed(space, settings)[0]:
                viewports.set_filters(space, settings, ())
        redraw_views()
        return {"FINISHED"}


class _LinesOperator(_ActiveGuideOperator):
    """For the guides made of lines, which run one way or the other and can have a bar."""

    @classmethod
    def poll(cls, context):
        guide = context.scene.proportion_guide.active_guide
        return guide is not None and kinds.of(guide).uses_direction


class PROPORTIONGUIDE_OT_guide_direction(_LinesOperator, bpy.types.Operator):
    """Make the lines of the active guide horizontal or vertical"""

    bl_idname = "proportion_guide.guide_direction"
    bl_label = "Set Direction"

    orientation: EnumProperty(name="Direction", items=ORIENTATIONS, default="HORIZONTAL")

    @classmethod
    def description(cls, context, properties):
        text = next(text for key, _label, text in ORIENTATIONS if key == properties.orientation)
        return f"{text}. Changing places the guide around its model again"

    def execute(self, context):
        settings = context.scene.proportion_guide
        guide = settings.active_guide
        axis = geometry.ORIENTATION_AXIS[self.orientation]
        if guide.axis == axis:  # nothing to place again
            return {"CANCELLED"}
        # Around the same model, whatever is active now.
        box = _guide_box(guide, context) or geometry.default_box(context.scene.cursor.location)
        follows = has_default_name(guide)
        # A guide of the depth only, from an older file, was not shown from the front.
        former = guide.axis == "DEPTH"
        guide.axis = axis
        if guide.bar != "NONE":
            guide.bar = _usual_bar(axis)
        if former:
            _show_usual_views(guide, _seen_view(context, "CURRENT"))
        placement.frame(guide, settings.guides, box)
        if follows:
            rename_after_settings(guide)
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_guide_kind(_ActiveGuideOperator, bpy.types.Operator):
    """Choose the type of the active guide"""

    bl_idname = "proportion_guide.guide_kind"
    bl_label = "Set Type"

    kind: EnumProperty(name="Type", items=KINDS, default="THIRDS")

    @classmethod
    def description(cls, context, properties):
        label, text = next((name, text) for key, name, text in KINDS if key == properties.kind)
        return f"{label}: {text.lower()}"

    def execute(self, context):
        guide = context.scene.proportion_guide.active_guide
        # Only into a kind that stores its guides the same way.
        if guide.kind == self.kind or kinds.get(self.kind) not in kinds.of(guide).siblings():
            return {"CANCELLED"}
        guide.kind = self.kind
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
        near = listing.nearest(viewports.listed(_view_3d(context), settings), index)
        if near is None:
            near = max(0, min(index, len(settings.guides) - 1))
        settings.active_guide_index = near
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
        # Past the guides the list leaves out: the move is seen in the list.
        listed = viewports.listed(_view_3d(context), settings)
        target = listing.neighbour(listed, index, -1 if self.direction == "UP" else 1)
        if target is None:
            return {"CANCELLED"}
        settings.guides.move(index, target)
        settings.active_guide_index = target
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_guide_bar(_LinesOperator, bpy.types.Operator):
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
        lines.set_bar(guide, self.side, _guide_box(guide, context))
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_guide_center(_ActiveGuideOperator, bpy.types.Operator):
    """Center the guide on its model, keeping its size"""

    bl_idname = "proportion_guide.guide_center"
    bl_label = "Center Guide"

    def execute(self, context):
        guide = context.scene.proportion_guide.active_guide
        box = _guide_box(guide, context) or geometry.default_box(context.scene.cursor.location)
        kinds.of(guide).recenter(guide, box)
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_guide_fade_back(_ActiveGuideOperator, bpy.types.Operator):
    """Fade the far side of the guide where the model covers it, or draw all of it on top"""

    bl_idname = "proportion_guide.guide_fade_back"
    bl_label = "Fade Back"

    @classmethod
    def poll(cls, context):
        guide = context.scene.proportion_guide.active_guide
        return guide is not None and kinds.of(guide).uses_back

    def execute(self, context):
        guide = context.scene.proportion_guide.active_guide
        guide.fade_back = not guide.fade_back
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_guide_isosceles(_ActiveGuideOperator, bpy.types.Operator):
    """Put the angles of the guide back as when it was added: isosceles"""

    bl_idname = "proportion_guide.guide_isosceles"
    bl_label = "Make Isosceles"

    @classmethod
    def poll(cls, context):
        guide = context.scene.proportion_guide.active_guide
        return guide is not None and kinds.of(guide).uses_isosceles

    def execute(self, context):
        guide = context.scene.proportion_guide.active_guide
        kinds.of(guide).make_isosceles(guide)
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_guide_all_views(_ActiveGuideOperator, bpy.types.Operator):
    """Show the guide in every view"""

    bl_idname = "proportion_guide.guide_all_views"
    bl_label = "All Views"

    @classmethod
    def poll(cls, context):
        guide = context.scene.proportion_guide.active_guide
        return guide is not None and kinds.of(guide).uses_views

    def execute(self, context):
        guide = context.scene.proportion_guide.active_guide
        for view in geometry.VIEWS[guide.axis]:
            setattr(guide, f"show_{view.lower()}", True)
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_set_all_visible(_ActiveGuideOperator, bpy.types.Operator):
    """Show or hide every guide in this 3D view"""

    bl_idname = "proportion_guide.set_all_visible"
    bl_label = "Show or Hide All"

    visible: BoolProperty(name="Visible", default=True)

    def execute(self, context):
        space = _view_3d(context)
        if space:
            viewports.show_all(space, context.scene.proportion_guide, self.visible)
        else:  # from a script: what the views that chose nothing follow
            for guide in context.scene.proportion_guide.guides:
                guide.visible = self.visible
        redraw_views()
        return {"FINISHED"}


class PROPORTIONGUIDE_OT_list_filter(bpy.types.Operator):
    """Show only the guides of some views, in this 3D view"""

    bl_idname = "proportion_guide.list_filter"
    bl_label = "Filter Guides"
    bl_options = {"UNDO"}

    view_filter: EnumProperty(name="Filter", items=FILTERS)

    @classmethod
    def poll(cls, context):
        return _view_3d(context) is not None

    @classmethod
    def description(cls, context, properties):
        return next(text for key, _label, text in FILTERS if key == properties.view_filter)

    def execute(self, context):
        space = _view_3d(context)
        settings = context.scene.proportion_guide
        chosen = viewports.filters(space, settings)
        viewports.set_filters(space, settings, listing.clicked(chosen, self.view_filter))
        # The settings shown below the list are those of a guide it has.
        listed = viewports.listed(space, settings)
        index = settings.active_guide_index
        if any(listed) and not (settings.active_guide and listed[index]):
            settings.active_guide_index = listed.index(True)
        redraw_views()
        return {"FINISHED"}


CLASSES = (
    PROPORTIONGUIDE_OT_guide_add,
    PROPORTIONGUIDE_OT_guide_direction,
    PROPORTIONGUIDE_OT_guide_kind,
    PROPORTIONGUIDE_OT_guide_remove,
    PROPORTIONGUIDE_OT_guide_move,
    PROPORTIONGUIDE_OT_guide_bar,
    PROPORTIONGUIDE_OT_guide_center,
    PROPORTIONGUIDE_OT_guide_fade_back,
    PROPORTIONGUIDE_OT_guide_isosceles,
    PROPORTIONGUIDE_OT_guide_all_views,
    PROPORTIONGUIDE_OT_set_all_visible,
    PROPORTIONGUIDE_OT_list_filter,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
