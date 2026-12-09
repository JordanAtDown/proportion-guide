# SPDX-License-Identifier: GPL-3.0-or-later
"""The "Sculpt Guides" tab of the 3D view sidebar."""

import bpy
import bpy.utils.previews

from .. import kinds, viewports
from ..core import geometry, listing, pictograms, view
from ..properties import ORIENTATIONS
from .compat import blender

ICON_PIXELS = 32
ICON_SCALE = 2.0  # how much wider than high a button showing only its icon is

# The icons of the buttons, drawn when registering.
_icons = []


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


def _median_choice(layout, guide, setting):
    """A choice of medians: under its title, or under the button switching them on and off."""
    column = layout.column(align=True)
    if not setting.switch:
        column.label(text=setting.title)
        column.row(align=True).prop(guide, setting.median, expand=True)
    else:
        row = column.row(align=True)
        button = row.row(align=True)
        button.scale_x = ICON_SCALE
        icon = _icon(setting.icon)
        button.prop(guide, setting.switch, text="", icon_value=icon, toggle=True)
        row.label(text=setting.title)
        if not getattr(guide, setting.switch):
            return
        choices = column.row(align=True)
        for choice in kinds.SWITCHED_MEDIANS:
            choices.prop_enum(guide, setting.median, choice)
    if setting.parts:
        column.prop(guide, setting.parts)


class PROPORTIONGUIDE_UL_guides(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_property):
        row = layout.row(align=True)
        swatch = row.row()
        swatch.ui_units_x = 1.0
        swatch.prop(item, "color", text="")
        row.prop(item, "name", text="", emboss=False)
        lock = "DECORATE_LOCKED" if item.locked else "DECORATE_UNLOCKED"
        row.prop(item, "locked", text="", icon=lock, emboss=False)
        eye = "HIDE_OFF" if item.shown_here else "HIDE_ON"
        row.prop(item, "shown_here", text="", icon=eye, emboss=False)

    def filter_items(self, context, data, propname):
        """The filters of this 3D view, with Blender's own search and sorting by name."""
        guides = getattr(data, propname)
        helper = bpy.types.UI_UL_list
        shown = self.bitflag_filter_item
        named = helper.filter_items_by_name(self.filter_name, shown, guides)
        flags = []  # all the rows
        if named or viewports.filters(context.space_data, data):
            listed = viewports.listed(context.space_data, data)
            inverted = self.use_filter_invert
            flipped = blender.flips_list_flags(inverted)
            flags = listing.row_flags(listed, named, inverted, flipped, shown)
        order = helper.sort_items_by_name(guides) if self.use_filter_sort_alpha else []
        return flags, order


class _SidebarPanel:
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Sculpt Guides"


class PROPORTIONGUIDE_PT_guides(_SidebarPanel, bpy.types.Panel):
    bl_label = "Guides"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.proportion_guide

        # A titled row of buttons for each dimension of guides.
        for dimension in kinds.Dimension:
            row = _icon_row(_titled(layout, dimension.value))
            for kind in kinds.buttons(dimension):
                icon = _icon(f"kind.{kind.id}")
                add = row.operator("proportion_guide.guide_add", text="", icon_value=icon)
                add.kind = kind.id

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
            rows=10,  # as high as the buttons beside
        )
        buttons = row.column(align=True)
        actions = buttons.column(align=True)
        # Not on a guide the list leaves out.
        listed = viewports.listed(context.space_data, settings)
        active = settings.active_guide_index
        actions.enabled = settings.active_guide is not None and listed[active]
        actions.operator("proportion_guide.guide_remove", text="", icon="REMOVE")
        actions.separator()
        actions.operator("proportion_guide.guide_move", text="", icon="TRIA_UP").direction = "UP"
        move_down = actions.operator("proportion_guide.guide_move", text="", icon="TRIA_DOWN")
        move_down.direction = "DOWN"

        buttons.separator()
        chosen = viewports.filters(context.space_data, settings)
        for name in listing.FILTERS:
            button = buttons.operator(
                "proportion_guide.list_filter",
                text="",
                icon_value=_icon(f"view.{name}"),
                depress=name in chosen if chosen else name == listing.ALL,
            )
            button.view_filter = name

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

        kind = kinds.of(guide)
        siblings = kind.siblings()
        if len(siblings) > 1:
            column = _titled(layout, "Type")
            row = _icon_row(column)
            for sibling in siblings:
                operator = row.operator(
                    "proportion_guide.guide_kind",
                    text="",
                    icon_value=_icon(f"kind.{sibling.id}"),
                    depress=guide.kind == sibling.id,
                )
                operator.kind = sibling.id
            if kind.has_parts_field(guide):
                # As wide as the icons above: the count reads as part of the Custom type.
                below = column.row(align=True)
                below.alignment = "LEFT"
                field = below.row(align=True)
                field.ui_units_x = ICON_SCALE * len(siblings)
                field.prop(guide, "parts")

        if kind.uses_rings:
            layout.prop(guide, "rings")

        if kind.lines_field:
            layout.prop(guide, kind.lines_field)

        if kind.uses_closed:
            layout.prop(guide, "closed")

        if kind.uses_inner:
            _titled(layout, "Inside").row(align=True).prop(guide, "inner", expand=True)

        if kind.uses_shape:
            _titled(layout, "Shape").row(align=True).prop(guide, "shape", expand=True)

        if kind.uses_median:
            if kind.uses_median_color:
                row = layout.row()
                row.label(text="Medians")
                row.prop(guide, "median_color", text="Color")
            for setting in kind.median_settings(guide):
                _median_choice(layout, guide, setting)

        if kind.uses_sides:
            column = _titled(layout, "Sides")
            column.row(align=True).prop(guide, "sides", expand=True)
            if kind.has_side_cut(guide):
                column.prop(guide, "side_cut")
                column.prop(guide, "side_color", text="Color")

        if kind.uses_views:
            row = _icon_row(_titled(layout, "Shown In"))
            for side in geometry.VIEWS[guide.axis]:
                icon = _icon(f"view.{side}")
                row.prop(guide, f"show_{side.lower()}", text="", icon_value=icon, toggle=True)
            row.operator(
                "proportion_guide.guide_all_views",
                text="",
                icon_value=_icon(f"view.{listing.ALL}"),
                depress=all(geometry.shown(guide, side) for side in geometry.VIEWS[guide.axis]),
            )

        # Guides of the depth only, from older files, run one way or the other with the view.
        seen = view.side(view.direction(context.space_data.region_3d))
        lines = geometry.orientation_in(guide.axis, seen)
        if kind.uses_direction:
            row = _icon_row(_titled(layout, "Direction"))
            for orientation, _label, _description in ORIENTATIONS:
                operator = row.operator(
                    "proportion_guide.guide_direction",
                    text="",
                    icon_value=_icon(f"direction.{orientation}"),
                    depress=lines == orientation,
                )
                operator.orientation = orientation

        if kind.uses_bar:
            row = _icon_row(_titled(layout, "Bar"))
            for side in ("MIN", "MAX", "NONE"):
                operator = row.operator(
                    "proportion_guide.guide_bar",
                    text="",
                    icon_value=_icon(f"bar.{lines}.{side}"),
                    depress=guide.bar == side,
                )
                operator.side = side

        if kind.uses_views:
            column = _titled(layout, "View")
            column.row(align=True).prop(guide, "view_mode", expand=True)
            if guide.free_view:
                column.prop(guide, "free_angle", text="Angle")
                column.prop(guide, "free_distance", text="Distance")

        _titled(layout, "Target Object").prop(guide, "target", text="")
        if kind.uses_snap:
            # Corners catch only on the target object.
            row = _titled(layout, "Snap To Target").row(align=True)
            row.active = guide.target is not None
            row.prop(guide, "snap", expand=True)


class PROPORTIONGUIDE_PT_texts(_ActiveGuidePanel, bpy.types.Panel):
    bl_label = "Texts"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        guide = context.scene.proportion_guide.active_guide
        layout.prop(guide, "text_size", text="Size")
        kind = kinds.of(guide)
        # The texts of the parts are written along the bar.
        if kind.has_fractions(guide):
            column = _titled(layout, "Part Label")
            blender.hinted_field(column, guide, "part_text", "Replaces the fraction")
            row = layout.row()
            row.active = not guide.part_text
            row.prop(guide, "show_fractions")

        fields, titles = kind.label_fields(guide), kind.label_titles(guide)
        column = _titled(layout, kind.names_title)
        # Listed from the end to the start: for heights, the order seen on screen.
        named = list(reversed(list(zip(fields, titles, strict=True))))
        blender.titled_fields(column, guide, kind.names_title, named)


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
        if kinds.of(guide).uses_fill:
            column.prop(guide, "fill")
        if kinds.of(guide).uses_back:
            layout.prop(guide, "fade_back")
            row = layout.row()
            row.active = guide.fade_back
            row.prop(guide, "back_opacity")

        layout.separator()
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
