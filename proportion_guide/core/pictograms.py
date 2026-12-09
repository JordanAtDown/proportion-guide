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


def _ellipse(center, radius, squash, steps=40):
    """The corners of an ellipse: a circle of `radius` squashed by `squash` along x and y."""
    return [
        (
            center[0] + radius * squash[0] * math.cos(2 * math.pi * step / steps),
            center[1] + radius * squash[1] * math.sin(2 * math.pi * step / steps),
        )
        for step in range(steps)
    ]


def _ring(center, radius, thickness, grey, squash=(1.0, 1.0)):
    """A ring, or an ellipse ring: one polygon, whose two edges are joined by a slit."""
    outer = _ellipse(center, radius, squash)
    inner = _ellipse(center, radius - thickness, squash)
    # Round the outer edge and back to its start, then in and round the inner one the other way.
    return (outer + outer[:1] + inner[:1] + inner[::-1], grey)


def _disc(center, radius, grey):
    return (_ellipse(center, radius, (1.0, 1.0)), grey)


def _sphere(*cuts):
    return [_disc((8, 8), 6.6, DIM), _ring((8, 8), 7.2, 1.5, LIGHT), *cuts]


def _bar(center, length, thickness, angle, grey):
    """A bar of a given length and thickness, turned by `angle` radians about its center."""
    cos, sin = math.cos(angle), math.sin(angle)
    return (
        [
            (center[0] + x * cos - y * sin, center[1] + x * sin + y * cos)
            for x, y in (
                (-length / 2, -thickness / 2),
                (length / 2, -thickness / 2),
                (length / 2, thickness / 2),
                (-length / 2, thickness / 2),
            )
        ],
        grey,
    )


def _dotted_square(low, high, thickness, dash, count, grey):
    """The outline of a square made of `count` dashes a side, one at each corner."""
    gap = ((high - low) - count * dash) / (count - 1)
    sides = []
    for index in range(count):
        begin = low + index * (dash + gap)
        end = begin + dash
        sides.append(_box(begin, low, end, low + thickness, grey))
        sides.append(_box(begin, high - thickness, end, high, grey))
        sides.append(_box(low, begin, low + thickness, end, grey))
        sides.append(_box(high - thickness, begin, high, end, grey))
    return sides


def _cube():
    """A white square, a cube seen from the front, with two grey medians across it."""
    low, high, edge = 1.0, 15.0, 1.8
    frame = [
        _box(low, low, high, low + edge, LIGHT),
        _box(low, high - edge, high, high, LIGHT),
        _box(low, low + edge, low + edge, high - edge, LIGHT),
        _box(high - edge, low + edge, high, high - edge, LIGHT),
    ]
    medians = [
        _box(low + edge, middle - 0.9, high - edge, middle + 0.9, DIM)
        for middle in (low + (high - low) / 3, low + (high - low) * 2 / 3)
    ]
    return [*medians, *frame]


def _line(start, end, thickness, grey):
    """A bar from one point to another."""
    middle = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    return _bar(middle, math.dist(start, end), thickness, angle, grey)


def _quad():
    """A skew quadrilateral, its sides grey, with a light dot at each of its corners."""
    corners = [(3.2, 4.0), (12.4, 3.0), (13.2, 12.2), (4.2, 13.4)]
    sides = [
        _line(start, end, 1.7, DIM)
        for start, end in zip(corners, corners[1:] + corners[:1], strict=True)
    ]
    return [*sides, *(_disc(corner, 2.1, LIGHT) for corner in corners)]


def _circle(*lines):
    return [_ring((8, 8), 7, 1.5, LIGHT), *lines]


# The kinds of guides, as blocks: the more of them, the more parts.
_KINDS = {
    "LINE": [_box(2, 2, 14, 7, DIM), _box(2, 9, 14, 14, DIM), _box(1, 7, 15, 9, LIGHT)],
    "HALF": [_box(2, 9, 14, 15, LIGHT), _box(2, 1, 14, 7, DIM)],
    "THIRDS": [_box(2, 11, 14, 15, LIGHT), _box(2, 6, 14, 10, DIM), _box(2, 1, 14, 5, LIGHT)],
    "PARTS": [_box(2, 11, 14, 15, DIM), _box(2, 1, 14, 5, DIM)]
    + [_box(left, 7, left + 2, 9, LIGHT) for left in (3, 7, 11)],
    # The round guides: a circle, cut by lines, around a model; a sphere.
    "CIRCLE": _circle(_ring((8, 8), 3.6, 1.2, DIM)),
    # Two lines of different lengths and greys, the short light one over the long grey one, standing
    # in a dotted square: the lines are drawn inside a volume, as on a cube.
    "CROSS": [
        *_dotted_square(1.0, 15.0, 1.2, 2.0, 4, DIM),
        _box(7.0, 3.0, 9.0, 13.0, DIM),
        _box(4.0, 7.0, 12.0, 9.0, LIGHT),
    ],
    # A bold slanted line over a grey cross, in the dotted square of the cross: a line at any angle,
    # which others can cross.
    "TILT": [
        *_dotted_square(1.0, 15.0, 1.2, 2.0, 4, DIM),
        _box(7.4, 3.2, 8.6, 12.8, DIM),
        _box(3.2, 7.4, 12.8, 8.6, DIM),
        _bar((8, 8), 12.5, 2.4, math.radians(45), LIGHT),
    ],
    # Two light sides from a tip, over the grey base which can close them.
    "TRIANGLE": [
        _box(2.4, 2.0, 13.6, 4.0, DIM),
        _bar((5.0, 8.4), 13.0, 2.2, math.atan2(11.2, 6.0), LIGHT),
        _bar((11.0, 8.4), 13.0, 2.2, math.atan2(11.2, -6.0), LIGHT),
    ],
    "SPHERE": _sphere(_ring((8, 8), 6.2, 1.1, LIGHT, (0.4, 1.0))),
    "CUBE": _cube(),
    "QUAD": _quad(),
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
    # Seen from everywhere: every face of the cube lit.
    "view.ALL": [(_shrunk(_face(name), 0.84), _LIT) for name in _SEEN],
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
