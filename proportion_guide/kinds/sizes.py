# SPDX-License-Identifier: GPL-3.0-or-later
"""What the volumes sized by a width, a depth and a height share: a cube and a sphere. Plain Python:
no Blender dependency.

Such a volume is a center and three half sizes, along the axes of the world. It has a handle on
each of its six sides, which stretches its dimension alone, on both sides of the center or, with
Ctrl, on that side only; and one on a point of its outline, which resizes the whole volume. They
are dragged in the plane facing the view.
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

# The handle of each side: the axis of the world it is on, and which way from the center. The names
# without `_LOW` are the sides towards the positive end of their axis.
HANDLE_SIDES = {
    "WIDTH": (0, 1),
    "WIDTH_LOW": (0, -1),
    "DEPTH": (1, 1),
    "DEPTH_LOW": (1, -1),
    "HEIGHT": (2, 1),
    "HEIGHT_LOW": (2, -1),
}
# A handle on an axis this close to the line of sight would sit on the center: it is not shown.
ALONG_SIGHT = 0.9


def diagonal(sight):
    """The direction, in the world, that goes up and to the right as the viewer sees it."""
    right, up = screen_basis(sight.direction)
    return _unit(_add(right, up))


def _dimension(handle):
    """The dimension the handle of a side changes: "WIDTH", "DEPTH" or "HEIGHT"."""
    return handle.removesuffix("_LOW")


def _axis(index):
    return tuple(1.0 if i == index else 0.0 for i in range(3))


def per_side(by_dimension):
    """What is said for each dimension, said for the handles of both its sides."""
    return {key: by_dimension[_dimension(key)] for key in HANDLE_SIDES}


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
        **{
            key: f"Drag to change the {_dimension(key).lower()} of the guide. Ctrl: this side only"
            for key in HANDLE_SIDES
        },
        "SIZE": "Drag to resize the whole guide",
    }
    free_handles = dict.fromkeys(HANDLE_SIDES, ("this side only", "both sides"))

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
        for key, (index, way) in HANDLE_SIDES.items():
            axis = _axis(index)
            if abs(_dot(axis, towards)) < ALONG_SIGHT:
                found[key] = _add(center, _times(axis, way * half[index]))
        anchor = self.size_anchor(guide, sight)
        if anchor is not None:
            found["SIZE"] = anchor
        return found

    def vertical_grips(self, guide, sight):
        right, up = screen_basis(sight.direction)
        return frozenset(
            key
            for key, (index, _way) in HANDLE_SIDES.items()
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
        index, way = HANDLE_SIDES[handle]
        self._stretch(guide, index, way * moved[index])

    def drag_free(self, guide, sight, handle, saved, moved):
        self.restore(guide, saved)
        index, way = HANDLE_SIDES[handle]
        before = guide.half_size[index]
        self._stretch(guide, index, way * moved[index] / 2)
        # The center goes with the side dragged, so that the opposite one stays where it is.
        center = list(guide.center)
        center[index] += way * (guide.half_size[index] - before)
        guide.center = center

    def _stretch(self, guide, index, more):
        half = list(guide.half_size)
        half[index] = max(MIN_RADIUS, half[index] + more)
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
