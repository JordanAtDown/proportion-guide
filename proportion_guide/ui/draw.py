# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the guides over the 3D views: nothing is added to the scene, nothing is selectable.

Lines are drawn in screen space, on top of the model, so that thin lines stay sharp. Only the far
side of a volume, when it is faded, is drawn in the scene: the depth there tells where the model
covers it.
"""

import blf
import bpy
import gpu
from bpy_extras.view3d_utils import location_3d_to_region_2d

from .. import kinds, viewports
from ..core import screen, view
from ..kinds.base import Drawing
from ..properties import redraw_views
from . import handles, paint

# Sizes are in pixels, before the interface scale.
SHADOW_PIXELS = 1  # around lines, to hold on light and dark backgrounds
SHADOW_ALPHA = 0.4
TEXT_PADDING = (5.0, 3.0)
BACKGROUND_RADIUS = 4.0
LABEL_GAP = 16.0  # clear of the handle in the middle of a bar
FRACTION_SCALE = 0.88
# A handle hovered or dragged stresses the lines it changes: a white core in a halo of the color of
# the guide, which the other lines of the guide give way to while it is dragged.
STRESS_HALO = 3  # pixels around the lines
STRESS_HALO_ALPHA = 0.5
DRAG_FADE = 0.4  # what is left of the opacity of the other lines
FONT = 0
TEXT_SHADOW_BLUR = 5

_handles = []
# The side each 3D view was last seen from, by region.
_sides = {}


def _follow_side(context):
    """Redraw the sidebar when the view reaches another side: its direction buttons follow."""
    key = context.region.as_pointer()
    seen = view.side(view.direction(context.region_data))
    if _sides.get(key) == seen:
        return
    _sides[key] = seen
    for region in context.area.regions:
        if region.type == "UI":
            region.tag_redraw()


def _guides_in_view(context):
    """Each guide shown here, in drawing order: (guide, what it draws on top, its far side where it
    is faded)."""
    drawn = []
    # The first guide of the list is drawn last, over the others.
    for guide in reversed(context.scene.proportion_guide.guides):
        kind = kinds.of(guide)
        sight = viewports.sight(context, guide)
        if sight:
            drawing, back = kind.drawing(guide, sight), Drawing()
            if guide.fade_back:
                drawing, back = kind.split_back(guide, sight, drawing)
            drawn.append((guide, drawing, back))
    return drawn


def _fill_color(guide, strength=1.0):
    return (*guide.color, guide.fill * guide.opacity * strength)


def _filled(guide):
    """The triangles a guide fills, in world space: none if it fills nothing."""
    kind = kinds.of(guide)
    return kind.fill_triangles(guide) if kind.uses_fill and guide.fill > 0 else ()


def _line_width(guide, scale):
    """Whole pixels, so that lines stay sharp."""
    return max(1, round(guide.line_width * scale))


def _strokes(drawing, project, width):
    """The strokes of a drawing on screen: (straight segments, pieces of curves)."""
    # Half a width more where a segment meets the one it joins: both then stop on the same pixel.
    join = width / 2
    segments, pieces = [], []
    for segment in drawing.segments:
        ends = [project(segment.start), project(segment.end)]
        if None in ends:  # behind the viewer in perspective
            continue
        if segment.before or segment.after:
            ends = screen.extend(
                *ends, before=join if segment.before else 0.0, after=join if segment.after else 0.0
            )
        segments.append(tuple(ends))
    for curve in drawing.curves:
        points = [project(point) for point in curve.points]
        if curve.closed:
            points.append(points[0])
        pieces += [
            (start, end)
            for start, end in zip(points, points[1:], strict=False)
            if start is not None and end is not None
        ]
    return segments, pieces


def _world_strokes(drawing):
    """The strokes of a far side, left in world space. Its curves are the pieces `split` made."""
    segments = [(segment.start, segment.end) for segment in drawing.segments]
    return [], segments + [curve.points for curve in drawing.curves]


def _paint_line(segment, width, grow, color):
    """A line `width` pixels wide, enlarged by `grow` pixels: sharp when straight, else smooth."""
    if screen.straight(*segment):
        paint.fill(screen.stroke(*segment, width, grow), color)
    else:  # seen askew, in a free view
        paint.strokes([screen.extend(*segment, grow, grow)], width + 2 * grow, color)


def _draw_guide_lines(strokes, guide, color, width, scale, fade=1.0):
    segments, pieces = strokes
    grow = max(1, round(SHADOW_PIXELS * scale))
    shadow = (0.0, 0.0, 0.0, SHADOW_ALPHA * guide.opacity * fade)
    color = (*color, guide.opacity * fade)
    # Every shadow first, so that none of them cuts across a line of the same guide.
    for segment in segments:
        _paint_line(segment, width, grow, shadow)
    if pieces:
        paint.strokes(pieces, width + 2 * grow, shadow)
    for segment in segments:
        _paint_line(segment, width, 0, color)
    if pieces:
        paint.strokes(pieces, width, color)


def _draw_stressed_lines(strokes, guide, color, width, scale, fade=1.0):
    """The lines a handle changes: a halo of their color around a white core."""
    segments, pieces = strokes
    halo = max(1, round(STRESS_HALO * scale))
    core = width + max(1, round(scale))
    halo_color = (*color, STRESS_HALO_ALPHA * guide.opacity * fade)
    white = (1.0, 1.0, 1.0, guide.opacity * fade)
    for segment in segments:
        _paint_line(segment, core, halo, halo_color)
    if pieces:
        paint.strokes(pieces, core + 2 * halo, halo_color)
    for segment in segments:
        _paint_line(segment, core, 0, white)
    if pieces:
        paint.strokes(pieces, core, white)


def _draw_drawing(context, guide, drawing, strokes_of, scale, strength=1.0):
    """The lines of a drawing of a guide, with those a handle changes stressed. `strokes_of` turns
    a part of it into strokes, and `strength` is what is left of its opacity."""
    kind = kinds.of(guide)
    width = _line_width(guide, scale)
    handle, dragging = handles.stressed_handle(context)
    stressed = None
    if handle is not None:
        if guide.as_pointer() == context.scene.proportion_guide.active_guide.as_pointer():
            stressed = kind.lines_of(handle)
    fade = strength * (DRAG_FADE if dragging else 1.0)
    for part, color in kind.colored_parts(guide, drawing):
        if stressed is None:
            _draw_guide_lines(strokes_of(part, width), guide, color, width, scale, strength)
            continue
        linked, others = part.stressed(stressed)
        _draw_guide_lines(strokes_of(others, width), guide, color, width, scale, fade)
        _draw_stressed_lines(strokes_of(linked, width), guide, color, width, scale, strength)


def _label_corner(anchor, other, width, height, gap):
    """Bottom left corner of a label written past `anchor`, going away from `other`."""
    if abs(anchor[0] - other[0]) >= abs(anchor[1] - other[1]):
        x = anchor[0] + gap if anchor[0] >= other[0] else anchor[0] - gap - width
        return x, anchor[1] - height / 2
    y = anchor[1] + gap if anchor[1] >= other[1] else anchor[1] - gap - height
    return anchor[0] - width / 2, y


def _texts(drawing, project):
    """What is written for a guide: (text, is a name, point to write past, point opposite)."""
    for text in drawing.texts:
        ends = [project(text.anchor), project(text.other)]
        if None in ends:
            continue
        if text.by_screen:
            # Past the right end of a line, or above the top one.
            horizontal = abs(ends[1][0] - ends[0][0]) >= abs(ends[1][1] - ends[0][1])
            ends.sort(key=lambda point: point[0 if horizontal else 1], reverse=True)
        yield text.text, text.is_name, *ends


def _draw_text(settings, guide, text, is_name, anchor, other, scale):
    """A name, or a slightly smaller part text, in the size of the guide and the shared style."""
    blf.size(FONT, guide.text_size * scale * (1.0 if is_name else FRACTION_SCALE))
    # Measured on fixed letters, so that every label has the same height and baseline.
    text_height = blf.dimensions(FONT, "H")[1]
    pad_x, pad_y = (padding * scale for padding in TEXT_PADDING)
    width = blf.dimensions(FONT, text)[0] + 2 * pad_x
    descent = text_height * 0.3
    height = text_height + descent + 2 * pad_y
    x, y = _label_corner(anchor, other, width, height, LABEL_GAP * scale)
    x, y = round(x), round(y)

    if settings.text_background:
        color = (*settings.text_background_color, settings.text_background * guide.opacity)
        center = (x + width / 2, y + height / 2)
        paint.box(center, (width, height), BACKGROUND_RADIUS * scale, color)
    if settings.text_shadow:
        blf.enable(FONT, blf.SHADOW)
        blf.shadow(FONT, TEXT_SHADOW_BLUR, 0.0, 0.0, 0.0, guide.opacity)
        blf.shadow_offset(FONT, 0, 0)
    blf.position(FONT, x + pad_x, y + pad_y + descent, 0)
    blf.color(FONT, *guide.color, guide.opacity)
    blf.draw(FONT, text)
    blf.disable(FONT, blf.SHADOW)


def _draw():
    context = bpy.context
    region, region_3d = context.region, context.region_data
    _follow_side(context)
    drawn = _guides_in_view(context)
    if not drawn:  # without lines there are no handles either
        return
    scale = context.preferences.system.ui_scale
    previous_blend = gpu.state.blend_get()

    def project(point):
        position = location_3d_to_region_2d(region, region_3d, point)
        return None if position is None else (position.x, position.y)

    def strokes_of(drawing, width):
        return _strokes(drawing, project, width)

    # The fills under all the lines. Where a guide is faded, its fill is at the back, in the scene.
    for guide, _drawing, _back in drawn:
        if not guide.fade_back:
            for triangle in _filled(guide):
                points = [project(point) for point in triangle]
                if None not in points:
                    paint.fill(points, _fill_color(guide))
    # All the lines before all the texts: no line crosses a name.
    for guide, drawing, _back in drawn:
        _draw_drawing(context, guide, drawing, strokes_of, scale)
    for guide, drawing, _back in drawn:
        for text in _texts(drawing, project):
            _draw_text(context.scene.proportion_guide, guide, *text, scale)
    handles.paint_handles(context)

    gpu.state.blend_set(previous_blend)


def _draw_far_sides():
    """The faded far sides, drawn in the scene before everything else: in full where the model does
    not cover them, faded where it does."""
    context = bpy.context
    drawn = [
        (guide, back, _filled(guide) if guide.fade_back else ())
        for guide, _front, back in _guides_in_view(context)
    ]
    drawn = [item for item in drawn if item[1].segments or item[1].curves or item[2]]
    if not drawn:
        return
    scale = context.preferences.system.ui_scale
    previous = gpu.state.blend_get(), gpu.state.depth_test_get(), gpu.state.depth_mask_get()
    gpu.state.depth_mask_set(False)  # the lines are cut by the model, not by each other

    def strokes_of(drawing, _width):
        return _world_strokes(drawing)

    for guide, back, fills in drawn:
        for depth_test, strength in (("LESS_EQUAL", 1.0), ("GREATER", guide.back_opacity)):
            gpu.state.depth_test_set(depth_test)
            for triangle in fills:
                paint.fill(triangle, _fill_color(guide, strength))
            _draw_drawing(context, guide, back, strokes_of, scale, strength)

    blend, depth_test, depth_mask = previous
    gpu.state.blend_set(blend)
    gpu.state.depth_test_set(depth_test)
    gpu.state.depth_mask_set(depth_mask)


def register():
    for callback, stage in ((_draw_far_sides, "POST_VIEW"), (_draw, "POST_PIXEL")):
        handle = bpy.types.SpaceView3D.draw_handler_add(callback, (), "WINDOW", stage)
        _handles.append(handle)
    redraw_views()


def unregister():
    while _handles:
        bpy.types.SpaceView3D.draw_handler_remove(_handles.pop(), "WINDOW")
    _sides.clear()
    redraw_views()
