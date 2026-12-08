# SPDX-License-Identifier: GPL-3.0-or-later
"""The circle, and what the round guides share. Plain Python: no Blender dependency.

A circle is a center and a radius, in world space. It lies in a plane facing a view, as the lines of
the other flat guides do, and shows the same disc from every view it is turned on for. It can be cut
by horizontal lines across it, or crossed, and have concentric rings. The sphere, a volume, is in
`spheres.py`; it takes from here its medians and its sides, and the maths of its outline.
"""

import math
from abc import abstractmethod

from ..core import geometry
from ..core.geometry import MARGIN, NORMAL_INDEX
from .base import Curve, Drawing, FlatKind, MedianSetting, Segment, Text, register
from .lines import INNER_LABEL_FIELDS

MIN_RINGS, MAX_RINGS = 1, 6
# What the medians of a sphere cut it into: the slices of each choice, as a count.
MEDIAN_PARTS = {"NONE": 0, "HALF": 2, "THIRDS": 3, "CUSTOM": None}
MEDIANS = (
    ("NONE", "None", "No median: a sphere in one piece"),
    ("HALF", "Half", "The median cutting the sphere in two slices of equal height"),
    ("THIRDS", "Thirds", "The two medians cutting the sphere in three slices of equal height"),
    ("CUSTOM", "Custom", "Medians cutting the sphere in a chosen number of slices"),
)
# What can be done to the sides of a sphere: cut off by two planes, as Loomis cuts a head.
SIDES = (
    ("NONE", "None", "The sides are left round"),
    ("LOOMIS", "Loomis", "Two vertical planes cutting the sides off, as in the method of Loomis"),
)
MIN_SIDE_CUT, MAX_SIDE_CUT, SIDE_CUT = 0.2, 0.95, 0.75  # how far the planes stand, by radius
# What can be inside a circle: where the horizontal lines across it stand, as fractions of the
# radius from the center. A cross has a vertical line through the center, too.
INNER_CHORDS = {"NONE": (), "HALF": (0.0,), "THIRDS": (-1 / 3, 1 / 3), "CROSS": (0.0,)}
INNERS = (
    ("NONE", "None", "Only the circle"),
    ("HALF", "Half", "The line across the middle of the circle"),
    ("THIRDS", "Thirds", "The two lines cutting the circle in three bands of equal height"),
    ("CROSS", "Cross", "Two lines crossing at the center of the circle"),
)
MIN_RADIUS = 1e-3
ANGLE_STEP = math.radians(5)  # angles go by steps of this, unless Shift is held
STEPS = 64  # corners of the polyline standing for a circle


def _sub(a, b):
    return tuple(x - y for x, y in zip(a, b, strict=True))


def _add(a, b):
    return tuple(x + y for x, y in zip(a, b, strict=True))


def _times(a, factor):
    return tuple(x * factor for x in a)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _unit(a):
    length = math.sqrt(_dot(a, a))
    return _times(a, 1 / length) if length else a


def _level(vector):
    """The horizontal direction of a vector, along X when it stands upright."""
    flat = (vector[0], vector[1], 0.0)
    length = math.sqrt(_dot(flat, flat))
    return _times(flat, 1 / length) if length > 1e-6 else (1.0, 0.0, 0.0)


def radii(radius, rings):
    """The radius of each ring of a round guide, the inner ones first, the outline last."""
    return [radius * index / rings for index in range(1, rings + 1)]


def circle(center, radius, first, second, steps=STEPS):
    """The corners of a circle in the plane of two unit vectors, as a closed curve."""
    points = []
    for step in range(steps):
        angle = 2 * math.pi * step / steps
        points.append(
            tuple(
                c + radius * (math.cos(angle) * f + math.sin(angle) * s)
                for c, f, s in zip(center, first, second, strict=True)
            )
        )
    return Curve(tuple(points), closed=True)


def screen_basis(direction):
    """Unit vectors going right and up the screen of a view looking along `direction`.

    The world's up, as for the six views; the other way round when looking along it.
    """
    towards = _unit(direction)
    up = (0.0, 0.0, 1.0)
    if abs(towards[2]) > 0.99:
        up = (0.0, math.copysign(1.0, towards[2]), 0.0)
    right = _unit(_cross(up, towards))
    return right, _cross(towards, right)


def silhouette(center, radius, sight):
    """The circle where the lines of sight touch a sphere: (center, radius, unit normal).

    None if the viewer is inside the sphere. In an orthographic view it is a great circle; in a
    perspective one it is a smaller circle, nearer to the viewer.
    """
    if sight.eye is None:
        return center, radius, _unit(sight.direction)
    gap = _sub(sight.eye, center)
    distance = math.sqrt(_dot(gap, gap))
    if distance <= radius:
        return None
    normal = _times(gap, 1 / distance)
    return (
        _add(center, _times(normal, radius * radius / distance)),
        radius * math.sqrt(1 - (radius / distance) ** 2),
        normal,
    )


def _basis(normal):
    """Two unit vectors completing a unit vector into a frame."""
    helper = (1.0, 0.0, 0.0) if abs(normal[0]) < 0.9 else (0.0, 1.0, 0.0)
    first = _unit(_cross(normal, helper))
    return first, _cross(normal, first)


class CenteredMixin:
    """What the guides with a center and a size share: how they are stored, placed and followed."""

    names_title = "Name"
    handle_help = {
        "CENTER": "Drag to move the guide",
        "RADIUS": "Drag to change the size of the guide",
    }

    def frame(self, guide, guides, box):
        low, high = geometry.thick(*box)
        guide.center = [(a + b) / 2 for a, b in zip(low, high, strict=True)]
        self._fit(guide, low, high)

    def _fit(self, guide, low, high):
        """Size a guide to a box, once it is centered on it."""
        size = max(b - a for a, b in zip(low, high, strict=True)) / 2 * (1 + MARGIN)
        guide.radius = guide.radius_up = size

    def recenter(self, guide, box):
        low, high = geometry.thick(*box)
        guide.center = [(a + b) / 2 for a, b in zip(low, high, strict=True)]

    def follow(self, guide, before, after):
        moved, scales = geometry.rescale(before, after)
        guide.center = [moved(i, value) for i, value in enumerate(guide.center)]
        guide.box_min = [moved(i, value) for i, value in enumerate(guide.box_min)]
        guide.box_max = [moved(i, value) for i, value in enumerate(guide.box_max)]
        self._scale(guide, scales)

    def _scale(self, guide, scales):
        """Resize a guide as the dimensions of its object did: a scale for each, None if flat."""
        # The size follows the dimensions of the object that changed, on average.
        kept = [scale for scale in scales if scale is not None]
        if kept:
            factor = sum(kept) / len(kept)
            guide.radius *= factor
            guide.radius_up *= factor

    def label_fields(self, guide):
        return ("label_start",)

    def label_titles(self, guide):
        return ("Name",)

    def snapshot(self, guide):
        return tuple(guide.center), guide.radius, guide.radius_up

    def restore(self, guide, saved):
        center, guide.radius, guide.radius_up = saved
        guide.center = list(center)


class PlaneMixin(CenteredMixin):
    """A guide with a center lying in the plane facing each view it is shown in."""

    def _depth(self, guide, view):
        """Where the guide stands along the axis a view looks along."""
        if guide.free_view:
            size = max(guide.radius, guide.radius_up)
            reach = (_sub(guide.center, (size,) * 3), _add(guide.center, (size,) * 3))
            return geometry.free_plane(guide, view, reach)
        return guide.center[NORMAL_INDEX[view]]

    def _point(self, guide, view, right, up):
        """The point `right` and `up` the screen from the center, in the plane of the guide."""
        (right_index, right_sense), (up_index, up_sense) = geometry.screen_axes(view)
        point = list(guide.center)
        point[NORMAL_INDEX[view]] = self._depth(guide, view)
        point[right_index] += right_sense * right
        point[up_index] += up_sense * up
        return tuple(point)

    def _gap(self, guide, view, point):
        """How far a world point is from the center, on the screen: (right, up)."""
        gap = _sub(point, self._point(guide, view, 0.0, 0.0))
        return tuple(sense * gap[index] for index, sense in geometry.screen_axes(view))

    def _name(self, guide, view, top):
        """The text of the name, written above `top` above the center."""
        if not guide.label_start:
            return ()
        center = self._point(guide, view, 0.0, 0.0)
        return (Text(guide.label_start, True, self._point(guide, view, 0.0, top), center),)

    def anchors(self, guide, sight):
        return (*super().anchors(guide, sight), self._point(guide, sight.side, 0.0, 0.0))

    def placed(self, guide, sight, handle):
        # Moved as a whole, any of its anchors can catch.
        if handle == "CENTER":
            return self.anchors(guide, sight)
        return super().placed(guide, sight, handle)

    def drag_plane(self, guide, sight, anchor):
        normal = [0.0, 0.0, 0.0]
        normal[NORMAL_INDEX[sight.side]] = 1.0
        return anchor, tuple(normal)

    def drag(self, guide, sight, handle, saved, moved):
        self.restore(guide, saved)
        # A guide moves in its plane: how far it stands from the model is its own setting.
        moved = list(moved)
        moved[NORMAL_INDEX[sight.side]] = 0.0
        if handle == "CENTER":
            guide.center = list(_add(guide.center, moved))
        else:
            self._resize(guide, sight, handle, moved)

    @abstractmethod
    def _resize(self, guide, sight, handle, moved):
        """Change the size of a guide by dragging the grip `handle` by `moved`, in its plane."""


class TurnMixin:
    """A guide of `PlaneMixin` which R turns about its center, while any of its handles is dragged.
    Its `angle` is counted on the screen, counter-clockwise."""

    key_turn_step = "5°"  # `ANGLE_STEP`, as said

    def head_angle(self, guide):
        """The way on the screen of what goes to the mouse, when it turns from the center."""
        return guide.angle

    def turn(self, guide, sight, saved, start, now, near, fine):
        self.restore(guide, saved)
        first, aimed = (self._gap(guide, sight.side, point) for point in (start, now))
        if math.hypot(*aimed) <= MIN_RADIUS:
            return
        # From the center there is no way to turn from: the head goes to the mouse.
        if math.hypot(*first) > near:
            origin = math.atan2(first[1], first[0])
        else:
            origin = self.head_angle(guide)
        angle = guide.angle + math.atan2(aimed[1], aimed[0]) - origin
        if not fine:
            angle = round(angle / ANGLE_STEP) * ANGLE_STEP
        guide.angle = math.remainder(angle, 2 * math.pi)


def side_cuts(center, half, fraction):
    """The two sections where planes cut the sides off an ellipsoid, as closed curves.

    The planes are square to X, and stand at `fraction` of the half width from the center: each
    section is an ellipse of the Y and Z half sizes, shrunk to fit the ellipsoid there.
    """
    shrink = math.sqrt(1 - fraction**2)
    return [
        circle(
            (center[0] + way * fraction * half[0], center[1], center[2]),
            1.0,
            (0.0, half[1] * shrink, 0.0),
            (0.0, 0.0, half[2] * shrink),
        )
        for way in (-1, 1)
    ]


class SidesMixin:
    """The sides of a volume, which two vertical planes can cut off."""

    uses_sides = True

    def has_side_cut(self, guide):
        return guide.sides != "NONE"

    def side_curves(self, guide, center, half):
        """The sections of the side planes, none when the sides are left round."""
        return side_cuts(center, half, guide.side_cut) if self.has_side_cut(guide) else []


def median_count(median, parts):
    """How many slices a choice of `MEDIANS` cuts into, `parts` being the count of a custom one."""
    return parts if median == "CUSTOM" else MEDIAN_PARTS[median]


def median_titles(count):
    """What each of the medians cutting into `count` slices is called."""
    return ("Median",) if count == 2 else tuple(f"{i}/{count}" for i in range(1, count))


class MedianMixin:
    """The medians of a volume: horizontal cuts into slices of equal height, each with its name."""

    uses_median = True

    def slice_count(self, guide):
        """How many slices of equal height a guide is cut into, none without medians."""
        return median_count(guide.median, guide.parts)

    def has_parts_field(self, guide):
        return guide.median == "CUSTOM"

    def median_settings(self, guide):
        return (MedianSetting("Median", "median", "parts" if self.has_parts_field(guide) else ""),)

    def label_fields(self, guide):
        # The medians from the bottom up, then the name: listed from the top, as seen on screen.
        return (*INNER_LABEL_FIELDS[: max(self.slice_count(guide) - 1, 0)], "label_start")

    def label_titles(self, guide):
        return (*median_titles(self.slice_count(guide)), "Name")


@register
class Circle(PlaneMixin, FlatKind):
    """A circle, which can have lines inside it: a half, thirds or a cross."""

    id = "CIRCLE"
    label = "Circle"
    description = "A circle around the model, turned towards each view"
    family = "circle"
    uses_rings = True
    uses_inner = True

    def drawing(self, guide, sight):
        view = sight.side
        index = NORMAL_INDEX[view]
        first, second = (i for i in range(3) if i != index)
        center = self._point(guide, view, 0.0, 0.0)
        axes = [tuple(1.0 if i == j else 0.0 for j in range(3)) for i in range(3)]
        curves = tuple(
            circle(center, radius, axes[first], axes[second])
            for radius in radii(guide.radius, guide.rings)
        )
        segments = []
        for fraction in INNER_CHORDS[guide.inner]:
            height = fraction * guide.radius
            half = math.sqrt(guide.radius**2 - height**2)
            segments.append(
                Segment(
                    self._point(guide, view, -half, height), self._point(guide, view, half, height)
                )
            )
        if guide.inner == "CROSS":
            segments.append(
                Segment(
                    self._point(guide, view, 0.0, -guide.radius),
                    self._point(guide, view, 0.0, guide.radius),
                )
            )
        return Drawing(tuple(segments), curves, self._name(guide, view, guide.radius))

    def anchors(self, guide, sight):
        # The left, right, bottom and top of each ring.
        edges = (
            self._point(guide, sight.side, right * radius, up * radius)
            for radius in radii(guide.radius, guide.rings)
            for right, up in ((-1, 0), (1, 0), (0, -1), (0, 1))
        )
        return (*super().anchors(guide, sight), *edges)

    def attract(self, guide, sight, handle, saved, moved, targets, reach, held=None):
        if handle != "RADIUS":
            return super().attract(guide, sight, handle, saved, moved, targets, reach, held)
        self.drag(guide, sight, handle, saved, moved)
        center = self._point(guide, sight.side, 0.0, 0.0)
        (right, sense), (up, _sense) = geometry.screen_axes(sight.side)
        # The radius that would take an edge of the circle onto a target.
        radii_caught = [
            abs(point[index] - center[index]) for point in targets for index in (right, up)
        ]
        gap = geometry.pull(
            [guide.radius], [size for size in radii_caught if size > MIN_RADIUS], reach
        )
        if not gap:
            return moved
        _center, radius, _radius_up = saved
        bent = [0.0, 0.0, 0.0]
        bent[right] = sense * (guide.radius + gap - radius)
        return tuple(bent)

    def handles(self, guide, sight):
        view = sight.side
        return {
            "CENTER": self._point(guide, view, 0.0, 0.0),
            "RADIUS": self._point(guide, view, guide.radius, 0.0),
        }

    def _resize(self, guide, sight, handle, moved):
        gap = _sub(_add(self.handles(guide, sight)["RADIUS"], moved), guide.center)
        gap = list(gap)
        gap[NORMAL_INDEX[sight.side]] = 0.0
        guide.radius = max(MIN_RADIUS, math.sqrt(_dot(gap, gap)))
