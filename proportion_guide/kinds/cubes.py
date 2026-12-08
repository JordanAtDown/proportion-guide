# SPDX-License-Identifier: GPL-3.0-or-later
"""The cube: a box around a model, with its faces square to the axes of the world. Plain Python:
no Blender dependency.

It is a volume, seen alike from every direction: its twelve edges are drawn, and its medians cut it
in slices of equal size. Its width, depth and height are its own, so that it can be a box as well as
a cube.

It has three families of medians, each switched on and off on its own and going all around the box.
The horizontal ones cut its height, as those of a sphere do. The vertical ones of the front and back
cut across its width, and those of the sides across its depth.

A family switched off keeps its choice, to be found again when switched back on.
"""

import math
from typing import NamedTuple

from .base import Curve, Drawing, MedianSetting, Segment, Text, VolumeKind, register
from .rounds import (
    INNER_LABEL_FIELDS,
    CenteredMixin,
    MedianMixin,
    _times,
    _unit,
    median_count,
    median_titles,
    screen_basis,
)
from .sizes import ALONG_SIGHT, ThreeSizesMixin, diagonal, farthest, per_side

# The choices of `MEDIANS` for the vertical medians, told for them.
VERTICAL_MEDIANS = (
    ("NONE", "None", "No median on these faces"),
    ("HALF", "Half", "The median cutting these faces in two slices of equal width"),
    ("THIRDS", "Thirds", "The two medians cutting these faces in three slices of equal width"),
    ("CUSTOM", "Custom", "Medians cutting these faces in a chosen number of slices"),
)


class MedianCut(NamedTuple):
    """A family of medians: planes square to an axis of the world."""

    title: str  # in the sidebar
    short: str  # before the title of each of its names
    axis: int
    median: str  # the setting that holds the choice
    parts: str  # the setting counting its parts, when custom
    off: str  # the setting set when the family is switched off
    switch: str  # the setting of its button: on or off
    icon: str
    labels: tuple  # the settings holding the name of each median, from the low end of the axis
    tag: str


def _labels(face):
    return tuple(field.replace("label_", f"label_{face}_") for field in INNER_LABEL_FIELDS)


HORIZONTAL = MedianCut(
    title="Horizontal",
    short="",
    axis=2,
    median="median",
    parts="parts",
    off="off_horizontal",
    switch="medians_horizontal",
    icon="direction.HORIZONTAL",
    labels=INNER_LABEL_FIELDS,
    tag="cut",
)
FRONT = MedianCut(
    title="Front / Back",
    short="Front",
    axis=0,
    median="median_front",
    parts="parts_front",
    off="off_front",
    switch="medians_front",
    icon="view.FRONT",
    labels=_labels("front"),
    tag="cut_x",
)
SIDE = MedianCut(
    title="Sides",
    short="Side",
    axis=1,
    median="median_side",
    parts="parts_side",
    off="off_side",
    switch="medians_side",
    icon="view.RIGHT",
    labels=_labels("side"),
    tag="cut_y",
)
VERTICAL_CUTS = (FRONT, SIDE)
CUTS = (HORIZONTAL, *VERTICAL_CUTS)


def cut_count(guide, cut):
    """How many slices a family of medians cuts a cube into, none when switched off."""
    if getattr(guide, cut.off):
        return 0
    return median_count(getattr(guide, cut.median), getattr(guide, cut.parts))


def is_on(guide, cut):
    return cut_count(guide, cut) > 0


def switch(guide, cut, on):
    """Switch a family of medians on or off. A family with no choice yet is cut in half."""
    setattr(guide, cut.off, not on)
    if on and getattr(guide, cut.median) == "NONE":
        setattr(guide, cut.median, "HALF")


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


def section(center, half, axis, at):
    """The four corners, in order, of the cut of a box by the plane square to `axis` at `at`."""
    first, second = (index for index in range(3) if index != axis)
    points = []
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        point = list(center)
        point[axis] = at
        point[first] += a * half[first]
        point[second] += b * half[second]
        points.append(tuple(point))
    return points


def positions(center, half, axis, count):
    """Where the medians cutting a box in `count` slices along `axis` stand, from its low end."""
    return [center[axis] + half[axis] * (2 * index / count - 1) for index in range(1, count)]


def edges(points):
    """The twelve edges between the corners of `corners`: pairs of corners one step apart."""
    return [
        (points[low], points[low | bit]) for low in range(8) for bit in (1, 2, 4) if not low & bit
    ]


@register
class Cube(MedianMixin, ThreeSizesMixin, CenteredMixin, VolumeKind):
    """A cube or box, which can be cut into slices by its three families of medians."""

    id = "CUBE"
    label = "Cube"
    description = "A cube around the model, aligned with the axes and seen from every direction"
    family = "cube"
    back_sign = "box"
    uses_median_color = True
    accent_colors = dict.fromkeys((cut.tag for cut in CUTS), "median_color")
    # The edges that run along a dimension are the ones that grow with it. The medians cutting a
    # dimension move with it; the others only grow.
    handle_lines = per_side(
        {
            "WIDTH": frozenset({"x", "cut_x"}),
            "DEPTH": frozenset({"y", "cut_y"}),
            "HEIGHT": frozenset({"z", "cut"}),
        }
    )

    def slice_count(self, guide):
        return cut_count(guide, HORIZONTAL)

    def has_parts_field(self, guide):
        return not guide.off_horizontal and super().has_parts_field(guide)

    def median_settings(self, guide):
        return tuple(
            MedianSetting(
                cut.title,
                cut.median,
                cut.parts if getattr(guide, cut.median) == "CUSTOM" else "",
                cut.switch,
                cut.icon,
            )
            for cut in CUTS
        )

    def _named(self, guide):
        """The name field and title of each median. The sidebar lists them from the end: so the
        vertical ones are given from the high end of their axis, to be listed from the low one."""
        named = []
        for cut in reversed(VERTICAL_CUTS):
            count = cut_count(guide, cut)
            if count:
                titles = (f"{cut.short} {title}" for title in median_titles(count))
                named += reversed(list(zip(cut.labels, titles, strict=False)))
        return (*named, *zip(super().label_fields(guide), super().label_titles(guide), strict=True))

    def label_fields(self, guide):
        return tuple(field for field, _title in self._named(guide))

    def label_titles(self, guide):
        return tuple(title for _field, title in self._named(guide))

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
        heights = positions(center, half, HORIZONTAL.axis, count)
        for height, field in zip(heights, HORIZONTAL.labels, strict=False):
            level = (center[0], center[1], height)
            cut = section(center, half, HORIZONTAL.axis, height)
            curves.append(Curve(tuple(cut), closed=True, tag=HORIZONTAL.tag))
            if getattr(guide, field):
                # Written past the right side of the cut, as seen from the viewer.
                texts.append(Text(getattr(guide, field), True, farthest(cut, right), level))
        towards = _unit(sight.direction)
        for vertical in VERTICAL_CUTS:
            count = cut_count(guide, vertical)
            if not count:
                continue
            axis = vertical.axis
            # Past the lower end of the line, or its left end when it runs across the screen: the
            # name of the box is above.
            end = _times(right if abs(up[axis]) > abs(right[axis]) else up, -1)
            # Seen face on, a cut is on the outline of the box: its name would point at nothing.
            face_on = abs(towards[axis]) >= ALONG_SIGHT
            places = positions(center, half, axis, count)
            for at, field in zip(places, vertical.labels, strict=False):
                cut = section(center, half, axis, at)
                curves.append(Curve(tuple(cut), closed=True, tag=vertical.tag))
                if getattr(guide, field) and not face_on:
                    middle = tuple(at if i == axis else c for i, c in enumerate(center))
                    texts.append(Text(getattr(guide, field), True, farthest(cut, end), middle))
        if guide.label_start:
            texts.append(Text(guide.label_start, True, farthest(points, up), center))
        return Drawing(segments, tuple(curves), tuple(texts))
