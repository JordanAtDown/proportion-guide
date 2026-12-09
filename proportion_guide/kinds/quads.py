# SPDX-License-Identifier: GPL-3.0-or-later
"""The "Quad" guide: four corners placed anywhere in space, and the four lines joining them. Plain
Python: no Blender dependency.

It is seen alike from every direction, as a volume is, and is not bound to a plane: each corner
goes where it is dragged, in the plane facing the view, along an axis of the world with X, Y or Z
held, or onto its target object if the guide is set to snap to it. So the four corners need not lie
in a plane. A grip at the middle of the corners moves them all. The plane between the corners is
filled, lightly by default.

It is added as a rectangle through the middle of its model, facing the view it is added from. None
of its lines is in front: where it is faded, the model alone decides what covers it.
"""

from ..core import geometry
from ..core.geometry import MARGIN
from .base import Drawing, Segment, Text, VolumeKind, register
from .rounds import _add, _sub, _unit, screen_basis
from .sizes import farthest

# The handle of each corner. They go round the quad, from the bottom left as seen when it is added.
CORNERS = ("CORNER_1", "CORNER_2", "CORNER_3", "CORNER_4")
# What `rectangle` puts at each corner: how far right, then up, in half sizes.
_AT = ((-1, -1), (1, -1), (1, 1), (-1, 1))
VALUES = 3 * len(CORNERS)


def rectangle(box, side):
    """The four corners of a rectangle through the middle of a box and facing a view, a margin
    larger than the box: bottom left, bottom right, top right, top left as that view sees them."""
    low, high = geometry.thick(*box)
    center = [(a + b) / 2 for a, b in zip(low, high, strict=True)]
    half = [(b - a) / 2 * (1 + MARGIN) for a, b in zip(low, high, strict=True)]
    (right, right_sense), (up, up_sense) = geometry.screen_axes(side)
    corners = []
    for across, high_up in _AT:
        corner = list(center)
        corner[right] += right_sense * across * half[right]
        corner[up] += up_sense * high_up * half[up]
        corners.append(tuple(corner))
    return corners


def centroid(points):
    """The middle of some points."""
    return tuple(sum(values) / len(points) for values in zip(*points, strict=True))


def corners_of(guide):
    """The four corners of a guide, as points."""
    values = tuple(guide.quad_points)
    return [values[index : index + 3] for index in range(0, VALUES, 3)]


def _store(guide, points):
    guide.quad_points = [value for point in points for value in point]


@register
class Quad(VolumeKind):
    """Four corners joined by four lines, each corner placed anywhere in space."""

    id = "QUAD"
    label = "Quad"
    description = "Four corners placed anywhere in space, joined by lines, seen from everywhere"
    family = "quad"
    back_sign = "quad"
    names_title = "Name"
    handle_help = {
        "CENTER": "Drag to move the guide",
        **dict.fromkeys(CORNERS, "Drag to move this corner"),
    }
    axis_handles = frozenset({"CENTER", *CORNERS})
    uses_snap = True
    snap_handles = frozenset(CORNERS)
    uses_fill = True
    # A corner changes the two lines that meet there; the line `eN` joins corner N and the next.
    handle_lines = {
        corner: frozenset({f"e{number}", f"e{(number - 2) % len(CORNERS) + 1}"})
        for number, corner in enumerate(CORNERS, start=1)
    }

    def frame(self, guide, guides, box):
        _store(guide, rectangle(box, "FRONT"))

    def face_view(self, guide, side):
        _store(guide, rectangle((tuple(guide.box_min), tuple(guide.box_max)), side))

    def follow(self, guide, before, after):
        moved, _scales = geometry.rescale(before, after)
        _store(guide, [[moved(i, value) for i, value in enumerate(p)] for p in corners_of(guide)])
        guide.box_min = [moved(i, value) for i, value in enumerate(guide.box_min)]
        guide.box_max = [moved(i, value) for i, value in enumerate(guide.box_max)]

    def recenter(self, guide, box):
        low, high = geometry.thick(*box)
        points = corners_of(guide)
        shift = _sub([(a + b) / 2 for a, b in zip(low, high, strict=True)], centroid(points))
        _store(guide, [_add(point, shift) for point in points])

    def drawing(self, guide, sight):
        points = corners_of(guide)
        segments = tuple(
            Segment(point, points[(index + 1) % len(points)], tag=f"e{index + 1}")
            for index, point in enumerate(points)
        )
        texts = ()
        if guide.label_start:
            _right, up = screen_basis(sight.direction)
            texts = (Text(guide.label_start, True, farthest(points, up), centroid(points)),)
        return Drawing(segments, (), texts)

    def fill_triangles(self, guide):
        first, second, third, fourth = corners_of(guide)
        # Two triangles, so that corners out of a plane still make a surface.
        return ((first, second, third), (first, third, fourth))

    def in_front(self, guide, sight, point, tag):
        return False

    def label_fields(self, guide):
        return ("label_start",)

    def label_titles(self, guide):
        return ("Name",)

    def handles(self, guide, sight):
        points = corners_of(guide)
        return {"CENTER": centroid(points), **dict(zip(CORNERS, points, strict=True))}

    def snapshot(self, guide):
        return tuple(guide.quad_points)

    def restore(self, guide, saved):
        guide.quad_points = list(saved)

    def drag_plane(self, guide, sight, anchor):
        return anchor, _unit(sight.direction)

    def drag(self, guide, sight, handle, saved, moved):
        self.restore(guide, saved)
        points = corners_of(guide)
        if handle == "CENTER":
            _store(guide, [_add(point, moved) for point in points])
            return
        index = CORNERS.index(handle)
        points[index] = _add(points[index], moved)
        _store(guide, points)
