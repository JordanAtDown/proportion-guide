# SPDX-License-Identifier: GPL-3.0-or-later
"""The "Triangle" guide: two sides from a tip, and the base closing them. Plain Python: no Blender
dependency.

Each side has its own length and its own angle with the axis of the triangle, so that any triangle
can be made; it is added isosceles and closed, and its base can be left out. The guide lies in the
plane facing each view it is shown in, like a circle, and is turned on the screen, its tip up at no
angle, in every view. Its center is halfway up along its axis.

A grip on each corner shapes it. At the end of a side, it opens and lengthens both sides alike, or
that side alone while Ctrl is held; the tip stays where it is. At the tip, it raises or lowers it
over the middle of the base, or moves it anywhere while Ctrl is held; the base stays. The angle at
the tip goes by steps. Another grip on the base resizes it without changing its shape, R turns it,
and a button puts the angles back as they were when it was added.
"""

import math

from ..core import geometry
from ..core.geometry import MARGIN, NORMAL_INDEX
from .base import Drawing, FlatKind, Segment, Text, register
from .rounds import ANGLE_STEP, MIN_RADIUS, PlaneMixin, TurnMixin, _add, _sub

# The angle between a side and the axis of the triangle: half of the angle at the tip. Only a side
# moved on its own can cross the axis, its angle then negative.
SPREAD = math.radians(25)
MIN_SPREAD, MAX_SPREAD = math.radians(1), math.radians(89)
# The handle at the end of each side, and the way that side goes from the axis.
ENDS = {"LEFT_END": -1, "RIGHT_END": 1}
_BOTH_SIDES = ("this side alone", "both sides")
_END_HELP = "Drag to change the angle and length of both sides. Ctrl: this side alone"


def _degrees_text(angle):
    """An angle as written at a corner, `65°`."""
    return f"{round(math.degrees(angle), 1):g}°"


def _turned(point, angle):
    """A point of the screen turned counter-clockwise about the origin."""
    x, y = point
    cos, sin = math.cos(angle), math.sin(angle)
    return x * cos - y * sin, x * sin + y * cos


def _between(corner, first, second):
    """The angle of a triangle at one of its corners."""
    a = (first[0] - corner[0], first[1] - corner[1])
    b = (second[0] - corner[0], second[1] - corner[1])
    return math.atan2(abs(a[0] * b[1] - a[1] * b[0]), a[0] * b[0] + a[1] * b[1])


def _sides(guide):
    """The length and spread of the left side, then of the right one."""
    return (guide.radius, guide.spread_left), (guide.radius_up, guide.spread_right)


def _height(guide):
    """How far down the axis the ends of the sides are from the tip, on average."""
    return sum(length * math.cos(spread) for length, spread in _sides(guide)) / 2


def _corners(guide):
    """The tip, left end and right end, on the screen from the center: (right, up) of each."""
    top = _height(guide) / 2
    points = [(0.0, top)]
    for way, (length, spread) in zip(ENDS.values(), _sides(guide), strict=True):
        points.append((way * length * math.sin(spread), top - length * math.cos(spread)))
    return tuple(_turned(point, guide.angle) for point in points)


def _base(guide):
    """The base on the screen: its middle from the center, half its length, and the unit vectors
    along it and from it towards the tip."""
    _tip, left, right = _corners(guide)
    middle = tuple((a + b) / 2 for a, b in zip(left, right, strict=True))
    half = math.dist(left, right) / 2
    along = tuple((b - a) / (2 * half) for a, b in zip(left, right, strict=True))
    return middle, half, along, (-along[1], along[0])


@register
class Triangle(TurnMixin, PlaneMixin, FlatKind):
    id = "TRIANGLE"
    label = "Triangle"
    description = "A triangle with adjustable angles, which can be left open at its base"
    family = "triangle"
    uses_closed = True
    uses_isosceles = True
    handle_help = {
        "CENTER": "Drag to move the guide",
        "LEFT_END": _END_HELP,
        "RIGHT_END": _END_HELP,
        "TIP": "Drag to raise or lower the tip. Ctrl: move it anywhere",
        "SIZE": "Drag to resize the whole guide",
    }
    free_handles = {
        "LEFT_END": _BOTH_SIDES,
        "RIGHT_END": _BOTH_SIDES,
        "TIP": ("move the tip anywhere", "stay isosceles"),
    }
    axis_handles = frozenset({"CENTER"})
    snapped_handles = {"LEFT_END": "5°", "RIGHT_END": "5°", "TIP": "5°"}

    def head_angle(self, guide):
        return guide.angle + math.pi / 2  # the tip

    def step_of(self, handle, free=False):
        # Moved anywhere, the tip has no angle to step.
        return None if free and handle == "TIP" else super().step_of(handle, free)

    def _world(self, guide, view):
        """The tip, left end and right end in world space."""
        return tuple(self._point(guide, view, *corner) for corner in _corners(guide))

    def drawing(self, guide, sight):
        view = sight.side
        tip, left, right = self._world(guide, view)
        segments = [Segment(tip, left), Segment(tip, right)]
        if guide.closed:
            segments.append(Segment(left, right))
        return Drawing(tuple(segments), (), self._texts(guide, view))

    def _texts(self, guide, view):
        """The name of a guide, and the angles of its corners while it is unlocked."""
        corners = _corners(guide)
        top = max(up for _right, up in corners)
        # A locked guide has no grips: its angles are only written while they can be changed.
        if guide.locked:
            return self._name(guide, view, top)
        tip, left, right = corners
        center = self._point(guide, view, 0.0, 0.0)
        at_tip = _degrees_text(guide.spread_left + guide.spread_right)
        named = self._name(guide, view, top)
        # Where the tip is the highest corner, one text holds both, not to write over each other.
        if named and tip[1] >= top - MIN_RADIUS:
            at_tip, named = f"{guide.label_start} {at_tip}", ()
        written = [(at_tip, tip)]
        if guide.closed:
            written.append((_degrees_text(_between(left, tip, right)), left))
            written.append((_degrees_text(_between(right, tip, left)), right))
        texts = (Text(text, True, self._point(guide, view, *at), center) for text, at in written)
        return (*named, *texts)

    def handles(self, guide, sight):
        view = sight.side
        tip, left, right = self._world(guide, view)
        middle = tuple((a + b) / 2 for a, b in zip(left, right, strict=True))
        return {
            "CENTER": self._point(guide, view, 0.0, 0.0),
            "LEFT_END": left,
            "RIGHT_END": right,
            "TIP": tip,
            "SIZE": middle,
        }

    def _fit(self, guide, low, high):
        # Both sides scaled alike to reach over the box, keeping the shape of the guide.
        size = max(b - a for a, b in zip(low, high, strict=True)) * (1 + MARGIN)
        factor = size / _height(guide)
        guide.radius *= factor
        guide.radius_up *= factor

    def snapshot(self, guide):
        return (*super().snapshot(guide), guide.angle, guide.spread_left, guide.spread_right)

    def restore(self, guide, saved):
        *rest, guide.angle, guide.spread_left, guide.spread_right = saved
        super().restore(guide, tuple(rest))

    def make_isosceles(self, guide):
        # At the same height, so that neither the tip nor the base moves along the axis.
        length = _height(guide) / math.cos(SPREAD)
        guide.radius = guide.radius_up = length
        guide.spread_left = guide.spread_right = SPREAD

    def _resize(self, guide, sight, handle, moved):
        self._shape(guide, sight, handle, moved, free=False)

    def drag_free(self, guide, sight, handle, saved, moved):
        self.restore(guide, saved)
        moved = list(moved)
        moved[NORMAL_INDEX[sight.side]] = 0.0
        self._shape(guide, sight, handle, moved, free=True)

    def _shape(self, guide, sight, handle, moved, free):
        """Take a handle `moved` from where it is, `free` of the symmetry of the guide or not."""
        view = sight.side
        aimed = self._gap(guide, view, _add(self.handles(guide, sight)[handle], moved))
        if handle in ENDS:
            self._move_end(guide, view, handle, aimed, free)
        elif handle == "TIP":
            middle, _half, along, up = _base(guide)
            away = (aimed[0] - middle[0], aimed[1] - middle[1])
            offset = away[0] * along[0] + away[1] * along[1] if free else 0.0
            self._set_tip(guide, view, offset, away[0] * up[0] + away[1] * up[1])
        else:
            self._scale_to(guide, aimed)

    def _move_end(self, guide, view, handle, aimed, free):
        """Take the end of a side to `aimed`, on the screen from the center, the tip staying."""
        corner = _corners(guide)[0]
        x, y = _turned((aimed[0] - corner[0], aimed[1] - corner[1]), -guide.angle)
        way = ENDS[handle]
        length = math.hypot(x, y)
        spread = guide.spread_left if way < 0 else guide.spread_right
        # Onto the tip there is no angle to read: the side keeps the one it had.
        if length > MIN_RADIUS:
            spread = math.atan2(way * x, -y)
        self._set_side(guide, view, way, max(MIN_RADIUS, length), spread, free)

    def _set_side(self, guide, view, way, length, spread, free):
        """Give the side going `way` its length and spread, and the other one too unless `free`,
        the tip staying where it is."""
        tip = self._world(guide, view)[0]
        other = guide.spread_right if way < 0 else guide.spread_left
        # On its own, a side can go past the axis, as long as it does not meet the other one.
        low = max(-MAX_SPREAD, MIN_SPREAD - other) if free else MIN_SPREAD
        spread = min(MAX_SPREAD, max(low, spread))
        if way < 0 or not free:
            guide.radius, guide.spread_left = length, spread
        if way > 0 or not free:
            guide.radius_up, guide.spread_right = length, spread
        # The center is halfway up: it follows, so that the tip does not move.
        shift = list(_sub(tip, self._world(guide, view)[0]))
        shift[NORMAL_INDEX[view]] = 0.0
        guide.center = list(_add(guide.center, shift))

    def _set_tip(self, guide, view, offset, height):
        """Put the tip `height` over the base and `offset` along it from its middle, the base
        staying where it is. The axis then stands square to the base."""
        middle, half, along, up = _base(guide)
        # Neither may a side lie flat, nor the angle between them close.
        height = max(height, (abs(offset) + half) / math.tan(MAX_SPREAD))
        height = min(height, half / math.tan(MIN_SPREAD))
        center = tuple(
            m + a * offset + u * height / 2 for m, a, u in zip(middle, along, up, strict=True)
        )
        shift = list(_sub(self._point(guide, view, *center), self._point(guide, view, 0.0, 0.0)))
        shift[NORMAL_INDEX[view]] = 0.0
        left, right = (half - way * offset for way in ENDS.values())
        guide.radius, guide.spread_left = math.hypot(left, height), math.atan2(left, height)
        guide.radius_up, guide.spread_right = math.hypot(right, height), math.atan2(right, height)
        guide.angle = math.remainder(math.atan2(up[1], up[0]) - math.pi / 2, 2 * math.pi)
        guide.center = list(_add(guide.center, shift))

    def snap(self, guide, sight, handle, free=False):
        if self.step_of(handle, free) is None:
            return
        # The angle at the tip, between the two sides, goes by steps.
        opening = round((guide.spread_left + guide.spread_right) / ANGLE_STEP) * ANGLE_STEP
        opening = min(math.pi - ANGLE_STEP, max(ANGLE_STEP, opening))
        if handle == "TIP":
            self._set_tip(guide, sight.side, 0.0, _base(guide)[1] / math.tan(opening / 2))
            return
        way = ENDS[handle]
        if free:  # the other side keeps its angle: only this one makes up the step
            spread = opening - (guide.spread_right if way < 0 else guide.spread_left)
            if spread > MAX_SPREAD:
                spread -= ANGLE_STEP
            elif spread < -MAX_SPREAD:
                spread += ANGLE_STEP
        else:
            spread = opening / 2
        length = guide.radius if way < 0 else guide.radius_up
        self._set_side(guide, sight.side, way, length, spread, free)

    def _scale_to(self, guide, aimed):
        """Resize the guide about its center for the middle of the base to reach `aimed`."""
        middle = _base(guide)[0]
        # Only what goes away from the center counts: this grip does not turn the guide.
        factor = (aimed[0] * middle[0] + aimed[1] * middle[1]) / (middle[0] ** 2 + middle[1] ** 2)
        factor = max(factor, MIN_RADIUS / min(guide.radius, guide.radius_up))
        guide.radius *= factor
        guide.radius_up *= factor

    def attract(self, guide, sight, handle, saved, moved, targets, reach, held=None):
        if handle != "SIZE":
            return super().attract(guide, sight, handle, saved, moved, targets, reach, held)
        self.drag(guide, sight, handle, saved, moved)
        view = sight.side
        center = self._point(guide, view, 0.0, 0.0)
        pulls = []
        # How much more the guide grows for one of its corners to line up with a target, each way
        # across the screen. Not along a way it barely goes, where it would jump far.
        for corner in self._world(guide, view):
            away = _sub(corner, center)
            for index, _sense in geometry.screen_axes(view):
                if abs(away[index]) < 0.5 * math.dist(corner, center):
                    continue
                gap = geometry.pull([corner[index]], [point[index] for point in targets], reach)
                if gap:
                    pulls.append((abs(gap), gap / away[index]))
        if not pulls:
            return moved
        growth = min(pulls)[1]
        to_handle = _sub(self.handles(guide, sight)["SIZE"], center)
        return tuple(value + growth * step for value, step in zip(moved, to_handle, strict=True))
