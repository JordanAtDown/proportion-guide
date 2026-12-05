# SPDX-License-Identifier: GPL-3.0-or-later
"""The "Proportion Guide" tab of the 3D view sidebar."""

import bpy

from . import geometry
from .properties import AXES, KIND_LABELS, KINDS

BOUND_NAMES = {"HEIGHT": ("Bottom", "Top"), "WIDTH": ("Left", "Right"), "DEPTH": ("Front", "Back")}
BAR_SIDE_NAMES = {
    "HEIGHT": ("Left", "Right"),
    "WIDTH": ("Bottom", "Top"),
    "DEPTH": ("Bottom", "Top"),
}


def _inner_line_names(parts):
    if parts == 2:
        return ("Middle",)
    return tuple(f"{index}/{parts}" for index in range(1, parts))


class PROPORTIONGUIDE_UL_guides(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_property):
        split = layout.split(factor=0.65, align=True)
        left = split.row(align=True)
        swatch = left.row()
        swatch.ui_units_x = 1.0
        swatch.prop(item, "color", text="")
        left.prop(item, "name", text="", emboss=False)
        right = split.row(align=True)
        right.label(text=KIND_LABELS[item.kind])
        eye = "HIDE_OFF" if item.visible else "HIDE_ON"
        right.prop(item, "visible", text="", icon=eye, emboss=False)


class _SidebarPanel:
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Proportion Guide"


class PROPORTIONGUIDE_PT_guides(_SidebarPanel, bpy.types.Panel):
    bl_label = "Guides"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.proportion_guide

        column = layout.column(align=True)
        for axis, axis_label, _description in AXES:
            split = column.split(factor=0.22, align=True)
            split.label(text=axis_label)
            row = split.row(align=True)
            for kind, kind_label, _description in KINDS:
                operator = row.operator("proportion_guide.guide_add", text=kind_label)
                operator.axis = axis
                operator.kind = kind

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

        window_manager = context.window_manager
        layout.prop(window_manager, "proportion_guide_edit", toggle=True, icon="EMPTY_ARROWS")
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
        start_name, end_name = BOUND_NAMES[guide.axis]

        layout.row().prop(guide, "kind", expand=True)
        if guide.kind == "PARTS":
            layout.prop(guide, "parts")
        layout.label(text="Shown in:")
        grid = layout.grid_flow(row_major=True, columns=2, even_columns=True, align=True)
        for side in geometry.VIEWS[guide.axis]:
            grid.prop(guide, f"show_{side.lower()}", toggle=True)

        column = layout.column(align=True)
        if guide.kind == "LINE":
            column.prop(guide, "start", text="Position")
        else:
            column.prop(guide, "end", text=end_name)
            column.prop(guide, "start", text=start_name)

            low_side, high_side = BAR_SIDE_NAMES[guide.axis]
            row = layout.row(align=True)
            row.label(text="Bar:")
            for side, text in (("MIN", low_side), ("MAX", high_side), ("NONE", "None")):
                operator = row.operator(
                    "proportion_guide.guide_bar", text=text, depress=guide.bar == side
                )
                operator.side = side
            row = layout.row()
            row.enabled = guide.bar != "NONE"
            row.prop(guide, "show_fractions")
            row = layout.row()
            row.enabled = guide.bar != "NONE" and guide.show_fractions
            row.prop(guide, "part_text")
        layout.operator("proportion_guide.guide_fit", icon="OBJECT_DATA")


class PROPORTIONGUIDE_PT_free_view(_ActiveGuidePanel, bpy.types.Panel):
    bl_label = "Free View"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        settings = context.scene.proportion_guide
        guide = settings.active_guide

        layout.prop(guide, "free_view")
        column = layout.column()
        column.active = guide.free_view
        column.prop(settings, "free_angle", text="Shared Angle")
        offsets = column.column(align=True)
        offsets.label(text="Distance from Model:")
        for side in geometry.VIEWS[guide.axis]:
            if getattr(guide, f"show_{side.lower()}"):
                offsets.prop(guide, f"offset_{side.lower()}")


class PROPORTIONGUIDE_PT_names(_ActiveGuidePanel, bpy.types.Panel):
    bl_label = "Line Names"

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        guide = context.scene.proportion_guide.active_guide
        parts = geometry.part_count(guide)
        fields = geometry.label_fields(parts)
        if guide.kind == "LINE":
            titles = ("Line",)
        else:
            start_name, end_name = BOUND_NAMES[guide.axis]
            titles = (start_name, *_inner_line_names(parts), end_name)

        column = layout.column(align=True)
        # Listed from the end to the start: for heights, the order seen on screen.
        for field, title in reversed(list(zip(fields, titles, strict=True))):
            column.prop(guide, field, text=title)


class PROPORTIONGUIDE_PT_length(_ActiveGuidePanel, bpy.types.Panel):
    bl_label = "Line Length"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        guide = context.scene.proportion_guide.active_guide
        # Opposite views share their lines' length: one entry for each direction lines run in.
        lengths = {}
        for side in geometry.VIEWS[guide.axis]:
            lengths.setdefault(geometry.cross_index(guide.axis, side), []).append(side.title())
        for across, sides in lengths.items():
            column = layout.column(align=True)
            column.label(text=f"{' and '.join(sides)} views ({'XYZ'[across]})")
            row = column.row(align=True)
            row.prop(guide, "extent_min", index=across, text="From")
            row.prop(guide, "extent_max", index=across, text="To")


class PROPORTIONGUIDE_PT_display(_ActiveGuidePanel, bpy.types.Panel):
    bl_label = "Display"

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        guide = context.scene.proportion_guide.active_guide

        column = layout.column(align=True)
        column.prop(guide, "line_width")
        column.prop(guide, "opacity")


class PROPORTIONGUIDE_PT_text(_SidebarPanel, bpy.types.Panel):
    bl_label = "Text"
    bl_parent_id = "PROPORTIONGUIDE_PT_guides"

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        settings = context.scene.proportion_guide

        layout.prop(settings, "text_size")
        layout.prop(settings, "text_shadow")
        column = layout.column(align=True)
        column.prop(settings, "text_background")
        color = column.row()
        color.enabled = settings.text_background > 0
        color.prop(settings, "text_background_color", text="Color")


# A parent panel must be registered before its sub-panels.
CLASSES = (
    PROPORTIONGUIDE_UL_guides,
    PROPORTIONGUIDE_PT_guides,
    PROPORTIONGUIDE_PT_guide,
    PROPORTIONGUIDE_PT_free_view,
    PROPORTIONGUIDE_PT_names,
    PROPORTIONGUIDE_PT_length,
    PROPORTIONGUIDE_PT_display,
    PROPORTIONGUIDE_PT_text,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
