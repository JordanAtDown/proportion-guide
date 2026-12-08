# SPDX-License-Identifier: GPL-3.0-or-later
"""The cube: a box around a model, with its faces square to the axes of the world. Plain Python:
no Blender dependency.

It is a volume, seen alike from every direction: its twelve edges are drawn, and its horizontal
medians cut it in slices of equal height, as those of a sphere do. Its width, depth and height are
its own, so that it can be a box as well as a cube.
"""

import math

from .base import Curve, Drawing, Segment, Text, VolumeKind, register
from .rounds import INNER_LABEL_FIELDS, CenteredMixin, MedianMixin, _unit, screen_basis
from .sizes import ThreeSizesMixin, diagonal, farthest, per_side


def facing_faces(center, half, sight):
    """The faces of a box the viewer sees, as (axis, way): none from inside, and not those seen
    edge on."""
    faces = [(axis, way) for axis in range(3) for way in (-1, 1)]
    if sight.eye is None:
        towards = _unit(sight.direction)
        return [(axis, way) for axis, way in faces if way * towards[axis] > 1e-4]
    return [
        (axis, way) for axis, way in faces if way * (sight.eye[axis] - center[axis]) > half[axis]
    ]


def corners(center, half):
    """The eight corners of a box, the low side first along X, then Y, then Z."""
    return [
        (
            center[0] + sx * half[0],
            center[1] + sy * half[1],
            center[2] + sz * half[2],
        )
        for sz in (-1, 1)
        for sy in (-1, 1)
        for sx in (-1, 1)
    ]


# The axis each edge of `edges` runs along, which says what lengthens when that dimension does.
EDGE_AXES = tuple(
    "xyz"[bit.bit_length() - 1] for low in range(8) for bit in (1, 2, 4) if not low & bit
)


def edges(points):
    """The twelve edges between the corners of `corners`: pairs of corners one step apart."""
    return [
        (points[low], points[low | bit]) for low in range(8) for bit in (1, 2, 4) if not low & bit
    ]


@register
class Cube(MedianMixin, ThreeSizesMixin, CenteredMixin, VolumeKind):
    """A cube or box, which can be cut into horizontal slices by its medians."""

    id = "CUBE"
    label = "Cube"
    description = "A cube around the model, aligned with the axes and seen from every direction"
    family = "cube"
    back_sign = "box"
    # The edges that run along a dimension are the ones that grow with it. The slices only grow
    # with the width and the depth, but move with the height.
    handle_lines = per_side(
        {
            "WIDTH": frozenset({"x"}),
            "DEPTH": frozenset({"y"}),
            "HEIGHT": frozenset({"z", "cut"}),
        }
    )

    def in_front(self, guide, sight, point, tag):
        center, half = tuple(guide.center), tuple(guide.half_size)
        seen = facing_faces(center, half, sight)
        # An edge is in front with either of its two faces, a side of a median with its only one.
        return not seen or any(
            math.isclose(way * (point[axis] - center[axis]), half[axis], rel_tol=1e-6)
            for axis, way in seen
        )

    def size_anchor(self, guide, sight):
        points = corners(tuple(guide.center), tuple(guide.half_size))
        return farthest(points, diagonal(sight))

    def drawing(self, guide, sight):
        center, half = tuple(guide.center), tuple(guide.half_size)
        right, up = screen_basis(sight.direction)
        points = corners(center, half)
        segments = tuple(
            Segment(start, end, tag=axis)
            for (start, end), axis in zip(edges(points), EDGE_AXES, strict=True)
        )
        curves, texts = [], []
        count = self.slice_count(guide)
        for index, field in zip(range(1, count), INNER_LABEL_FIELDS, strict=False):
            height = half[2] * (2 * index / count - 1)
            level = (center[0], center[1], center[2] + height)
            cut = [
                (center[0] + sx * half[0], center[1] + sy * half[1], level[2])
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ]
            curves.append(Curve(tuple(cut), closed=True, tag="cut"))
            if getattr(guide, field):
                # Written past the right side of the cut, as seen from the viewer.
                texts.append(Text(getattr(guide, field), True, farthest(cut, right), level))
        if guide.label_start:
            texts.append(Text(guide.label_start, True, farthest(points, up), center))
        return Drawing(segments, tuple(curves), tuple(texts))
