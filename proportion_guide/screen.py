# SPDX-License-Identifier: GPL-3.0-or-later
"""Shapes drawn on screen, in region pixels. Plain Python: no Blender dependency."""

import math

_STRAIGHT = 0.5  # a line drifting less than this is drawn along the pixel grid


def _snap(value):
    return math.floor(value + 0.5)


def extend(start, end, before=0.0, after=0.0):
    """A segment lengthened past its start and past its end."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy)
    if not length:
        return start, end
    ux, uy = dx / length, dy / length
    return (
        (start[0] - ux * before, start[1] - uy * before),
        (end[0] + ux * after, end[1] + uy * after),
    )


def beside(point, start, end, distance):
    """The point `distance` pixels from `point`, parallel to a segment, going right or up."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy)
    if not length:
        return point[0] + distance, point[1]
    if (dx if abs(dx) >= abs(dy) else dy) < 0:
        distance = -distance
    return point[0] + dx / length * distance, point[1] + dy / length * distance


def straight(start, end):
    """Whether a segment runs along the pixel grid, horizontally or vertically."""
    return any(abs(end[i] - start[i]) < _STRAIGHT for i in (0, 1))


def stroke(start, end, width, grow=0):
    """Corners of a line `width` pixels wide, enlarged by `grow` pixels all around.

    Horizontal and vertical lines are aligned on whole pixels, so that thin lines stay sharp.
    """
    for along, across in ((0, 1), (1, 0)):
        if abs(end[across] - start[across]) < _STRAIGHT:
            low, high = sorted((_snap(start[along]), _snap(end[along])))
            edge = _snap((start[across] + end[across]) / 2 - width / 2)
            corners = []
            for a, c in ((0, 0), (1, 0), (1, 1), (0, 1)):
                point = [0, 0]
                point[along] = (low - grow, high + grow)[a]
                point[across] = (edge - grow, edge + width + grow)[c]
                corners.append(tuple(point))
            return corners
    start, end = extend(start, end, grow, grow)
    dx, dy = end[0] - start[0], end[1] - start[1]
    half = (width / 2 + grow) / math.hypot(dx, dy)
    nx, ny = -dy * half, dx * half
    return [
        (start[0] - nx, start[1] - ny),
        (end[0] - nx, end[1] - ny),
        (end[0] + nx, end[1] + ny),
        (start[0] + nx, start[1] + ny),
    ]


def rounded_rectangle(x, y, width, height, radius, steps=8):
    """Outline of a rectangle with rounded corners, counterclockwise."""
    radius = min(radius, width / 2, height / 2)
    corners = (
        (x + width - radius, y + radius, -90),
        (x + width - radius, y + height - radius, 0),
        (x + radius, y + height - radius, 90),
        (x + radius, y + radius, 180),
    )
    points = []
    for cx, cy, first in corners:
        for step in range(steps + 1):
            angle = math.radians(first + 90 * step / steps)
            points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return points


def chevron(tip, direction, size):
    """The two strokes of an arrow head pointing along the unit vector `direction`."""
    (x, y), (dx, dy) = tip, direction
    back_x, back_y = x - dx * size, y - dy * size
    return [
        ((back_x - dy * size, back_y + dx * size), tip),
        (tip, (back_x + dy * size, back_y - dx * size)),
    ]
