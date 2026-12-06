# SPDX-License-Identifier: GPL-3.0-or-later
"""The icons of the sidebar buttons, drawn in two shades of grey. Plain Python: no Blender
dependency.

A pictogram is a list of polygons on a square of 16 units, painted in order: (corners, grey).
"""

import math

GRID = 16
LIGHT, DIM = 0.95, 0.52


def _box(left, bottom, right, top, grey):
    return ([(left, bottom), (right, bottom), (right, top), (left, top)], grey)


def _transposed(shapes):
    return [([(y, x) for x, y in corners], grey) for corners, grey in shapes]


# The kinds of guides, as blocks: the more of them, the more parts.
_KINDS = {
    "LINE": [_box(2, 2, 14, 7, DIM), _box(2, 9, 14, 14, DIM), _box(1, 7, 15, 9, LIGHT)],
    "HALF": [_box(2, 9, 14, 15, LIGHT), _box(2, 1, 14, 7, DIM)],
    "THIRDS": [_box(2, 11, 14, 15, LIGHT), _box(2, 6, 14, 10, DIM), _box(2, 1, 14, 5, LIGHT)],
    "PARTS": [_box(2, 11, 14, 15, DIM), _box(2, 1, 14, 5, DIM)]
    + [_box(left, 7, left + 2, 9, LIGHT) for left in (3, 7, 11)],
}


def _lines(left, right):
    return [_box(left, bottom, right, bottom + 1.4, DIM) for bottom in (2, 7.3, 12.6)]


# The way the lines of a guide run: three of them in a frame; transposed for vertical lines.
_DIRECTION = [
    _box(0, 0, 16, 1.3, DIM),
    _box(0, 14.7, 16, 16, DIM),
    _box(0, 0, 1.3, 16, DIM),
    _box(14.7, 0, 16, 16, DIM),
] + [_box(3.2, middle - 0.65, 12.8, middle + 0.65, LIGHT) for middle in (3.9, 8, 12.1)]


# Horizontal lines and the bar joining them; transposed for vertical lines.
_BARS = {
    "MIN": _lines(2, 15) + [_box(1, 2, 3, 14, LIGHT)],
    "MAX": _lines(1, 14) + [_box(13, 2, 15, 14, LIGHT)],
    "NONE": _lines(1, 15),
}

# A cube seen from the front, the right and above. Its faces: (world axis, side).
_FACES = {
    "FRONT": (1, 0),
    "BACK": (1, 1),
    "RIGHT": (0, 1),
    "LEFT": (0, 0),
    "TOP": (2, 1),
    "BOTTOM": (2, 0),
}
_SEEN = ("TOP", "FRONT", "RIGHT")  # the others are seen inside the cube, open like a box
_UNLIT = {"TOP": 0.47, "BOTTOM": 0.47, "FRONT": 0.40, "BACK": 0.40, "RIGHT": 0.34, "LEFT": 0.34}
_LIT = 0.97


def _project(x, y, z):
    across = (x + y) * math.cos(math.radians(30))
    up = (y - x) / 2 + z + 0.5
    return 1.4 + across * 7.6, 0.4 + up * 7.6


def _face(name):
    """The corners of a face of the unit cube."""
    axis, side = _FACES[name]
    first, second = (index for index in range(3) if index != axis)
    corners = []
    for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
        point = [side, side, side]
        point[first], point[second] = a, b
        corners.append(_project(*point))
    return corners


def _shrunk(corners, factor):
    """A polygon pulled towards its center, leaving a gap around it."""
    center = [sum(corner[i] for corner in corners) / len(corners) for i in (0, 1)]
    return [tuple(c + (v - c) * factor for v, c in zip(p, center, strict=True)) for p in corners]


def _view_cube(view):
    """A cube with the face a view looks at lit up."""
    faces = _SEEN if view in _SEEN else tuple(name for name in _FACES if name not in _SEEN)
    return [(_shrunk(_face(name), 0.84), _LIT if name == view else _UNLIT[name]) for name in faces]


ICONS = {
    **{f"kind.{kind}": shapes for kind, shapes in _KINDS.items()},
    "direction.HORIZONTAL": _DIRECTION,
    "direction.VERTICAL": _transposed(_DIRECTION),
    **{f"view.{view}": _view_cube(view) for view in _FACES},
    **{f"bar.HORIZONTAL.{side}": shapes for side, shapes in _BARS.items()},
    **{f"bar.VERTICAL.{side}": _transposed(shapes) for side, shapes in _BARS.items()},
}


def raster(shapes, pixels, samples=4):
    """The pixels of a pictogram, as RGBA values by rows from the bottom up.

    Edges are smoothed with `samples` by `samples` points a pixel. Colors are multiplied by
    their opacity, as Blender takes them.
    """
    side = pixels * samples
    unit = GRID / side
    points = [None] * (side * side)
    for corners, grey in shapes:
        edges = list(zip(corners, corners[1:] + corners[:1], strict=True))
        for row in range(side):
            y = (row + 0.5) * unit
            crossings = sorted(
                x0 + (y - y0) * (x1 - x0) / (y1 - y0)
                for (x0, y0), (x1, y1) in edges
                if (y0 > y) != (y1 > y)
            )
            for low, high in zip(crossings[::2], crossings[1::2], strict=True):
                first = max(0, math.ceil(low / unit - 0.5))
                last = min(side, math.ceil(high / unit - 0.5))
                if last > first:
                    points[row * side + first : row * side + last] = [grey] * (last - first)

    values = []
    count = samples * samples
    for y in range(pixels):
        for x in range(pixels):
            block = []
            for row in range(y * samples, (y + 1) * samples):
                block += points[row * side + x * samples : row * side + (x + 1) * samples]
            painted = [grey for grey in block if grey is not None]
            color = sum(painted) / count
            values += (color, color, color, len(painted) / count)
    return values
