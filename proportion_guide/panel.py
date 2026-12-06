# SPDX-License-Identifier: GPL-3.0-or-later
"""The "Proportion Guide" tab of the 3D view sidebar."""

import bpy
import bpy.utils.previews

from . import geometry, pictograms, view
from .properties import KINDS, ORIENTATIONS

BOUND_NAMES = {"HEIGHT": ("Bottom", "Top"), "WIDTH": ("Left", "Right"), "DEPTH": ("Front", "Back")}

ICON_PIXELS = 32
ICON_SCALE = 2.0  # how much wider than high a button showing only its icon is

# The icons of the buttons, drawn when registering.
_icons = []


def _inner_line_names(parts):
    if parts == 2:
        return ("Middle",)
    return tuple(f"{index}/{parts}" for index in range(1, parts))


def _titled(layout, title):
    """A column of settings under their title, as in Blender's own popovers."""
    column = layout.column(align=True)
    column.label(text=title)
    return column


def _icon(name):
    return _icons[0][name].icon_id


def _icon_row(layout):
    """A row of buttons showing only their icon, as Blender's selection modes."""
    row = layout.row(align=True)
    row.scale_x, row.scale_y = ICON_SCALE, 1.4
    return row


class PROPORTIONGUIDE_UL_guides(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_property):
        row = layout.row(align=True)
        swatch = row.row()
        swatch.ui_units_x = 1.0
        swatch.prop(item, "color", text="")
        row.prop(item, "name", text="", emboss=False)
        lock = "DECORATE_LOCKED" if item.locked else "DECORATE_UNLOCKED"
        row.prop(item, "locked", text="", icon=lock, emboss=False)
        eye = "HIDE_OFF" if item.visible else "HIDE_ON"
        row.prop(item, "visible", text="", icon=eye, emboss=False)


class _SidebarPanel:
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Proportion Guide"


class PROPORTIONGUIDE_PT_guides(_SidebarPanel, bpy.types.Panel):
    bl_label = "Guides"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.proportion_guide

        row = _icon_row(layout)
        for kind, _label, _description in KINDS:
            icon = _icon(f"kind.{kind}")
            row.operator("proportion_guide.guide_add", text="", icon_value=icon).kind = kind

        if not settings.guides:
            return
        row = layout.row()
        row.template_list(
            "PROPORTIONGUIDE_UL_guides",
            "",
            settings,
            "guides",
            settings,
            "active_guide_index",
            rows=5,
        )
        buttons = row.column(align=True)
        buttons.operator("proportion_guide.guide_remove", text="", icon="REMOVE")
        buttons.separator()
        buttons.operator("proportion_guide.guide_move", text="", icon="TRIA_UP").direction = "UP"
        move_down = buttons.operator("proportion_guide.guide_move", text="", icon="TRIA_DOWN")
        move_down.direction = "DOWN"

        row = layout.row(align=True)
        row.operator("proportion_guide.set_all_visible", text="Show All").visible = True
        row.operator("proportion_guide.set_all_visible", text="Hide All").visible = False


class _ActiveGuidePanel(_SidebarPanel):
    bl_parent_id = "PROPORTIONGUIDE_PT_guides"

    @classmethod
    def poll(cls, context):
        return context.scene.proportion_guide.active_guide is not None


class PROPORTIONGUIDE_PT_guide(_ActiveGuidePanel, bpy.types.Panel):
    bl_label = "Active Guide"

    def draw(self, context):
        layout = self.layout
        guide = context.scene.proportion_guide.active_guide

        column = _titled(layout, "Type")
        row = _icon_row(column)
        for kind, _label, _description in KINDS:
            operator = row.operator(
                "proportion_guide.guide_kind",
                text="",
                icon_value=_icon(f"kind.{kind}"),
                depress=guide.kind == kind,
            )
            operator.kind = kind
        if guide.kind == "PARTS":
            # As wide as the icons above: the count reads as part of the Custom type.
            below = column.row(align=True)
            below.alignment = "LEFT"
            field = below.row(align=True)
            field.ui_units_x = ICON_SCALE * len(KINDS)
            field.prop(guide, "parts")

        row = _icon_row(_titled(layout, "Shown In"))
        for side in geometry.VIEWS[guide.axis]:
            icon = _icon(f"view.{side}")
            row.prop(guide, f"show_{side.lower()}", text="", icon_value=icon, toggle=True)

        # Guides of the depth only, from older files, run one way or the other with the view.
        seen = view.side(view.direction(context.space_data.region_3d))
        lines = geometry.orientation_in(guide.axis, seen)
        row = _icon_row(_titled(layout, "Direction"))
        for orientation, _label, _description in ORIENTATIONS:
            operator = row.operator(
                "proportion_guide.guide_direction",
                text="",
                icon_value=_icon(f"direction.{orientation}"),
                depress=lines == orientation,
            )
            operator.orientation = orientation

        if guide.kind != "LINE":
            row = _icon_row(_titled(layout, "Bar"))
            for side in ("MIN", "MAX", "NONE"):
                operator = row.operator(
                    "proportion_guide.guide_bar",
                    text="",
                    icon_value=_icon(f"bar.{lines}.{side}"),
                    depress=guide.bar == side,
                )
                operator.side = side

        column = _titled(layout, "View")
        column.row(align=True).prop(guide, "view_mode", expand=True)
        if guide.free_view:
            column.prop(guide, "free_angle", text="Angle")
            column.prop(guide, "free_distance", text="Distance")

        _titled(layout, "Target Object").prop(guide, "target", text="")


class PROPORTIONGUIDE_PT_texts(_ActiveGuidePanel, bpy.types.Panel):
    bl_label = "Texts"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        guide = context.scene.proportion_guide.active_guide
        layout.prop(guide, "text_size", text="Size")
        # The texts of the parts are written along the bar.
        if guide.kind != "LINE" and guide.bar != "NONE":
            column = _titled(layout, "Part Label")
            column.prop(guide, "part_text", text="", placeholder="Replaces the fraction")
            row = layout.row()
            row.active = not guide.part_text
            row.prop(guide, "show_fractions")

        parts = geometry.part_count(guide)
        fields = geometry.label_fields(parts)
        if guide.kind == "LINE":
            titles = ("Line",)
        else:
            start_name, end_name = BOUND_NAMES[guide.axis]
            titles = (start_name, *_inner_line_names(parts), end_name)
        column = _titled(layout, "Line Names")
        # Listed from the end to the start: for heights, the order seen on screen.
        for field, title in reversed(list(zip(fields, titles, strict=True))):
            column.prop(guide, field, text="", placeholder=title)


class PROPORTIONGUIDE_PT_appearance(_ActiveGuidePanel, bpy.types.Panel):
    bl_label = "Appearance"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        settings = context.scene.proportion_guide
        guide = settings.active_guide

        column = layout.column(align=True)
        column.prop(guide, "line_width")
        column.prop(guide, "opacity")

        layout.label(text="Text of all guides:")
        layout.prop(settings, "text_shadow")
        column = layout.column(align=True)
        column.prop(settings, "text_background")
        if settings.text_background > 0:
            column.prop(settings, "text_background_color", text="Color")


# A parent panel must be registered before its sub-panels.
CLASSES = (
    PROPORTIONGUIDE_UL_guides,
    PROPORTIONGUIDE_PT_guides,
    PROPORTIONGUIDE_PT_guide,
    PROPORTIONGUIDE_PT_texts,
    PROPORTIONGUIDE_PT_appearance,
)


def register():
    icons = bpy.utils.previews.new()
    for name, shapes in pictograms.ICONS.items():
        icon = icons.new(name)
        icon.icon_size = (ICON_PIXELS, ICON_PIXELS)
        icon.icon_pixels_float = pictograms.raster(shapes, ICON_PIXELS)
    _icons.append(icons)
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
    while _icons:
        bpy.utils.previews.remove(_icons.pop())
