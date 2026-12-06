# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the guides over the 3D views: nothing is added to the scene, nothing is selectable.

Everything is drawn in screen space, on top of the model, so that thin lines stay sharp.
"""

import blf
import bpy
import gpu
from bpy_extras.view3d_utils import location_3d_to_region_2d

from . import geometry, handles, paint, screen, view
from .properties import redraw_views

# Sizes are in pixels, before the interface scale.
SHADOW_PIXELS = 1  # around lines, to hold on light and dark backgrounds
SHADOW_ALPHA = 0.4
TEXT_PADDING = (5.0, 3.0)
BACKGROUND_RADIUS = 4.0
LABEL_GAP = 16.0  # clear of the handle in the middle of a bar
FRACTION_SCALE = 0.88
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
    """Each guide shown here, in drawing order: (guide, view it is drawn as, lines)."""
    drawn = []
    # The first guide of the list is drawn last, over the others.
    for guide in reversed(context.scene.proportion_guide.guides):
        side = view.of_region(guide, context.region_data)
        if side:
            drawn.append((guide, side, geometry.guide_lines(guide, side)))
    return drawn


def _line_width(guide, scale):
    """Whole pixels, so that lines stay sharp."""
    return max(1, round(guide.line_width * scale))


def _segments(guide, lines, side, project, width):
    """The segments of a guide on screen: its lines, then its bar."""
    index = geometry.bar_end(guide)
    # Half a width more where a line meets the bar: both then stop on the same pixel.
    join = width / 2
    segments = []
    for line in lines:
        ends = [project(line.start), project(line.end)]
        if None in ends:  # behind the viewer in perspective
            continue
        if index is not None:
            ends = screen.extend(*ends, **{("before", "after")[index]: join})
        segments.append(tuple(ends))
    bar = geometry.bar_segment(guide, side)
    if bar:
        ends = [project(point) for point in bar]
        if None not in ends:
            segments.append(screen.extend(*ends, before=join, after=join))
    return segments


def _paint_line(segment, width, grow, color):
    """A line `width` pixels wide, enlarged by `grow` pixels: sharp when straight, else smooth."""
    if screen.straight(*segment):
        paint.fill(screen.stroke(*segment, width, grow), color)
    else:  # seen askew, in a free view
        paint.strokes([screen.extend(*segment, grow, grow)], width + 2 * grow, color)


def _draw_guide_lines(segments, guide, width, scale):
    grow = max(1, round(SHADOW_PIXELS * scale))
    shadow = (0.0, 0.0, 0.0, SHADOW_ALPHA * guide.opacity)
    color = (*guide.color, guide.opacity)
    # Every shadow first, so that none of them cuts across a line of the same guide.
    for segment in segments:
        _paint_line(segment, width, grow, shadow)
    for segment in segments:
        _paint_line(segment, width, 0, color)


def _label_corner(anchor, other, width, height, gap):
    """Bottom left corner of a label written past `anchor`, going away from `other`."""
    if abs(anchor[0] - other[0]) >= abs(anchor[1] - other[1]):
        x = anchor[0] + gap if anchor[0] >= other[0] else anchor[0] - gap - width
        return x, anchor[1] - height / 2
    y = anchor[1] + gap if anchor[1] >= other[1] else anchor[1] - gap - height
    return anchor[0] - width / 2, y


def _texts(guide, lines, side, project):
    """What is written for a guide: (text, is a name, point to write past, point opposite)."""
    index = geometry.bar_end(guide)
    for line in lines:
        if not line.name:
            continue
        ends = [project(line.start), project(line.end)]
        if None in ends:
            continue
        if index is None:
            # Without a bar: past the right end of a line, or above the top one.
            horizontal = abs(ends[1][0] - ends[0][0]) >= abs(ends[1][1] - ends[0][1])
            ends.sort(key=lambda point: point[0 if horizontal else 1], reverse=True)
        elif index:
            ends.reverse()
        yield line.name, True, *ends
    for text, on_bar, across in geometry.fractions(guide, side):
        ends = [project(on_bar), project(across)]
        if None not in ends:
            yield text, False, *ends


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

    # All the lines before all the texts: no line crosses a name.
    for guide, side, lines in drawn:
        width = _line_width(guide, scale)
        segments = _segments(guide, lines, side, project, width)
        _draw_guide_lines(segments, guide, width, scale)
    for guide, side, lines in drawn:
        for text in _texts(guide, lines, side, project):
            _draw_text(context.scene.proportion_guide, guide, *text, scale)
    handles.paint_handles(context)

    gpu.state.blend_set(previous_blend)


def register():
    handle = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL")
    _handles.append(handle)
    redraw_views()


def unregister():
    while _handles:
        bpy.types.SpaceView3D.draw_handler_remove(_handles.pop(), "WINDOW")
    _sides.clear()
    redraw_views()
