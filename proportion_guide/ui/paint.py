# SPDX-License-Identifier: GPL-3.0-or-later
"""Paint shapes in region pixels, with Blender's own shaders: they get the colors right. `strokes`
also takes points of the world."""

import gpu
from gpu_extras.batch import batch_for_shader

from ..core import screen

# Rings of a soft shadow: (how far past the shape, opacity).
_SHADOW = ((3.5, 0.07), (2.5, 0.11), (1.5, 0.16))


def fill(corners, color):
    """A convex polygon."""
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    indices = [(0, i, i + 1) for i in range(1, len(corners) - 1)]
    batch = batch_for_shader(shader, "TRIS", {"pos": corners}, indices=indices)
    gpu.state.blend_set("ALPHA")
    shader.bind()
    shader.uniform_float("color", color)
    batch.draw(shader)


def strokes(segments, width, color):
    """Smoothed line segments, slanted or curved."""
    shader = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    # A point of the screen lies flat; one of the world keeps its three coordinates.
    points = [(*point, 0.0)[:3] for segment in segments for point in segment]
    batch = batch_for_shader(shader, "LINES", {"pos": points})
    viewport = gpu.state.viewport_get()
    gpu.state.blend_set("ALPHA")
    shader.bind()
    shader.uniform_float("viewportSize", (viewport[2], viewport[3]))
    shader.uniform_float("lineWidth", width)
    shader.uniform_float("color", color)
    batch.draw(shader)


def box(center, size, radius, color):
    """A rectangle with rounded corners: a circle when `radius` is half of a square's side."""
    x, y = center[0] - size[0] / 2, center[1] - size[1] / 2
    fill(screen.rounded_rectangle(x, y, *size, radius), color)


def button(center, size, radius, color, edge, border, scale):
    """A rounded box standing out from the view, with a shadow and a smooth border."""
    for reach, alpha in _SHADOW:
        grown = (size[0] + 2 * reach * scale, size[1] + 2 * reach * scale)
        box((center[0], center[1] - scale), grown, radius + reach * scale, (0, 0, 0, alpha))
    x, y = center[0] - size[0] / 2, center[1] - size[1] / 2
    outline = screen.rounded_rectangle(x, y, *size, radius)
    fill(outline, color)
    # The smoothed border also hides the jagged edge of the filling.
    strokes(list(zip(outline, outline[1:] + outline[:1], strict=True)), border, edge)
