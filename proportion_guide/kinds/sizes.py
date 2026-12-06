# SPDX-License-Identifier: GPL-3.0-or-later
"""What the volumes sized by a width, a depth and a height share: a cube and a sphere. Plain Python:
no Blender dependency.

Such a volume is a center and three half sizes, along the axes of the world. It has a handle on
each dimension, which stretches only that one, and one on a point of its outline, which resizes
the whole volume. They are dragged in the plane facing the view.
"""

import math

from ..core.geometry import MARGIN
from .rounds import (
    MIN_RADIUS,
    _add,
    _dot,
    _sub,
    _times,
    _unit,
    screen_basis,
)

# The handle of each dimension, and the axis of the world it is on.
HANDLE_AXES = {"WIDTH": 0, "DEPTH": 1, "HEIGHT": 2}
# A handle on an axis this close to the line of sight would sit on the center: it is not shown.
ALONG_SIGHT = 0.9


def diagonal(sight):
    """The direction, in the world, that goes up and to the right as the viewer sees it."""
    right, up = screen_basis(sight.direction)
    return _unit(_add(right, up))


def _axis(index):
    return tuple(1.0 if i == index else 0.0 for i in range(3))


def farthest(points, direction):
    """The middle of the points the furthest along a direction: a corner, or an edge seen end on."""
    reach = [_dot(point, direction) for point in points]
    best = max(reach)
    tied = [point for point, value in zip(points, reach, strict=True) if value >= best - 1e-9]
    return tuple(sum(values) / len(tied) for values in zip(*tied, strict=True))


class ThreeSizesMixin:
    """A volume sized by a half width, depth and height: how it is placed, followed and dragged."""

    handle_help = {
        "CENTER": "Drag to move the guide",
        "WIDTH": "Drag to change the width of the guide",
        "DEPTH": "Drag to change the depth of the guide",
        "HEIGHT": "Drag to change the height of the guide",
        "SIZE": "Drag to resize the whole guide",
    }

    def size_anchor(self, guide, sight):
        """Where the handle of the whole size is: a point of the volume seen up and to the right of
        its center, or None if there is none to grab. Each volume says where."""
        raise NotImplementedError

    def _fit(self, guide, low, high):
        guide.half_size = [(b - a) / 2 * (1 + MARGIN) for a, b in zip(low, high, strict=True)]

    def _scale(self, guide, scales):
        guide.half_size = [
            size * (scale or 1.0) for size, scale in zip(guide.half_size, scales, strict=True)
        ]

    def snapshot(self, guide):
        return tuple(guide.center), tuple(guide.half_size)

    def restore(self, guide, saved):
        center, half = saved
        guide.center, guide.half_size = list(center), list(half)

    def handles(self, guide, sight):
        center, half = tuple(guide.center), tuple(guide.half_size)
        towards = _unit(sight.direction)
        found = {"CENTER": center}
        for key, index in HANDLE_AXES.items():
            axis = _axis(index)
            if abs(_dot(axis, towards)) < ALONG_SIGHT:
                found[key] = _add(center, _times(axis, half[index]))
        anchor = self.size_anchor(guide, sight)
        if anchor is not None:
            found["SIZE"] = anchor
        return found

    def vertical_grips(self, guide, sight):
        right, up = screen_basis(sight.direction)
        return frozenset(
            key
            for key, index in HANDLE_AXES.items()
            if abs(_dot(_axis(index), up)) > abs(_dot(_axis(index), right))
        )

    def drag_plane(self, guide, sight, anchor):
        return anchor, _unit(sight.direction)

    def drag(self, guide, sight, handle, saved, moved):
        self.restore(guide, saved)
        if handle == "CENTER":
            guide.center = list(_add(guide.center, moved))
            return
        if handle == "SIZE":
            self._resize(guide, sight, moved)
            return
        index = HANDLE_AXES[handle]
        half = list(guide.half_size)
        half[index] = max(MIN_RADIUS, half[index] + moved[index])
        guide.half_size = half

    def _resize(self, guide, sight, moved):
        """Scale the three sizes together by how far the handle went from the center, in the plane
        facing the view."""
        anchor = self.handles(guide, sight)["SIZE"]
        towards = _unit(sight.direction)

        def reach(point):
            gap = _sub(point, guide.center)
            flat = _sub(gap, _times(towards, _dot(gap, towards)))
            return math.sqrt(_dot(flat, flat))

        before = reach(anchor)
        factor = reach(_add(anchor, moved)) / before if before > MIN_RADIUS else 1.0
        factor = max(factor, MIN_RADIUS / min(guide.half_size))
        guide.half_size = [size * factor for size in guide.half_size]
