# SPDX-License-Identifier: GPL-3.0-or-later
"""The "Line" guide: one to four lines through a center, turned together. Plain Python: no Blender
dependency.

The main line is at any angle. The second one crosses it square, making a cross; the next two come
at 45 degrees, one on each side. The guide lies in the plane facing each view it is shown in, like a
circle, and its angle is counted on the screen, from the line running across it, in every view. A
grip at one end of the main line turns and stretches the whole guide; another, on the second line,
sets the length of all but the main one.

Nothing is registered here: the two kinds of this guide are in `tilts.py` and `crosses.py`.
"""

import math

from ..core import geometry
from .base import Drawing, FlatKind, Segment, Text
from .rounds import MIN_RADIUS, PlaneMixin, _add, _sub

# The turn from the main line to each line crossing it, in the order they are added.
TURNS = (math.pi / 2, math.pi / 4, 3 * math.pi / 4)
MAX_LINES = 1 + len(TURNS)  # the main one counts
SQUARE = TURNS[0]
ANGLE_STEP = math.radians(5)  # a guide turns by steps of this, unless Shift is held


def folded(angle):
    """The angle of a line in degrees, from just above -90 up to 90: a line has no direction."""
    degrees = math.degrees(angle) % 180.0
    return degrees - 180.0 if degrees > 90.0 else degrees


def angle_text(angle):
    """The angle of a line as written beside it, `15°`."""
    return f"{round(folded(angle), 1) + 0.0:g}°"


class PivotKind(PlaneMixin, FlatKind):
    label = "Line"
    handle_help = {
        "CENTER": "Drag to move the guide",
        "TILT": "Drag to turn and stretch the guide",
        "TOP": "Drag to change the length of the lines crossing the main one",
    }
    handle_lines = {"TOP": frozenset({"crossing"})}
    axis_handles = frozenset({"CENTER"})
    snapped_handles = {"TILT": "5°"}

    def _turns(self, guide):
        """The turn from the main line of each line crossing it."""
        return TURNS[: getattr(guide, self.lines_field) - 1]

    def snap(self, guide, handle):
        guide.angle = round(guide.angle / ANGLE_STEP) * ANGLE_STEP

    def _end(self, guide, view, angle, reach):
        """The point at `reach` from the center, towards an angle on the screen."""
        return self._point(guide, view, reach * math.cos(angle), reach * math.sin(angle))

    def drawing(self, guide, sight):
        view = sight.side
        turns = self._turns(guide)
        arms = [(guide.angle, guide.radius, "main")]
        arms += [(guide.angle + turn, guide.radius_up, "crossing") for turn in turns]
        segments = tuple(
            Segment(
                self._end(guide, view, angle, -reach),
                self._end(guide, view, angle, reach),
                tag=tag,
            )
            for angle, reach, tag in arms
        )
        return Drawing(segments, (), self._texts(guide, view, arms, segments[0]))

    def _texts(self, guide, view, arms, main):
        """The name of a guide, and its angle past the grip turning it while it is unlocked."""
        name = guide.label_start
        # A locked guide has no grips: its angle is only written while it can be turned.
        angle = "" if guide.locked else angle_text(guide.angle)
        both = " ".join(part for part in (name, angle) if part)
        at_grip = (Text(both, True, main.end, main.start),) if angle else ()
        if len(arms) == 1:
            if angle or not name:
                return at_grip
            # Past the right end of a line alone, or its top one when upright.
            return (Text(name, True, main.end, main.start, by_screen=True),)
        # With several lines, the name is written above the highest end.
        top = max(reach * abs(math.sin(heading)) for heading, reach, _tag in arms)
        above = self._name(guide, view, top)
        if not angle:
            return above
        # Where the grip is the highest end, one text holds both, not to write over each other.
        if not name or guide.radius * math.sin(guide.angle) >= top - MIN_RADIUS:
            return at_grip
        return (*above, Text(angle, True, main.end, main.start))

    def handles(self, guide, sight):
        view = sight.side
        points = {
            "CENTER": self._point(guide, view, 0.0, 0.0),
            "TILT": self._end(guide, view, guide.angle, guide.radius),
        }
        if self._turns(guide):
            points["TOP"] = self._end(guide, view, guide.angle + SQUARE, guide.radius_up)
        return points

    def vertical_grips(self, guide, sight):
        # Whether the main line runs more up the screen than across it, the first segment square.
        if abs(math.sin(guide.angle)) > abs(math.cos(guide.angle)):
            return frozenset({"TILT"})
        return frozenset({"TOP"}) if self._turns(guide) else frozenset()

    def snapshot(self, guide):
        return (*super().snapshot(guide), guide.angle)

    def restore(self, guide, saved):
        *rest, guide.angle = saved
        super().restore(guide, tuple(rest))

    def _resize(self, guide, sight, handle, moved):
        view = sight.side
        (right_index, right_sense), (up_index, up_sense) = geometry.screen_axes(view)
        gap = _sub(_add(self.handles(guide, sight)[handle], moved), self._point(guide, view, 0, 0))
        right, up = right_sense * gap[right_index], up_sense * gap[up_index]
        if handle == "TOP":
            # Only what goes along that line counts: this grip does not turn the guide.
            angle = guide.angle + SQUARE
            guide.radius_up = max(MIN_RADIUS, right * math.cos(angle) + up * math.sin(angle))
            return
        length = math.hypot(right, up)
        # Onto the center there is no angle to read: the guide keeps the one it had.
        if length > MIN_RADIUS:
            guide.angle = math.atan2(up, right)
        length = max(MIN_RADIUS, length)
        # The crossing lines stretch as the main one does, keeping their length compared with it.
        # Without any, those added later start as long as it is.
        stretch = length / guide.radius
        guide.radius_up = (
            max(MIN_RADIUS, guide.radius_up * stretch) if self._turns(guide) else length
        )
        guide.radius = length

    def attract(self, guide, sight, handle, saved, moved, targets, reach, held=None):
        if handle != "TOP":
            return super().attract(guide, sight, handle, saved, moved, targets, reach, held)
        self.drag(guide, sight, handle, saved, moved)
        end = self.handles(guide, sight)[handle]
        center = self._point(guide, sight.side, 0.0, 0.0)
        way = [(a - b) / guide.radius_up for a, b in zip(end, center, strict=True)]
        # How much longer the line gets for its end to line up with a target, each way across the
        # screen. Not along a way it barely goes, where it would jump far.
        pulls = [
            geometry.pull([end[index]], [point[index] for point in targets], reach) / way[index]
            for index, _sense in geometry.screen_axes(sight.side)
            if abs(way[index]) >= 0.5
        ]
        longer = min((pull for pull in pulls if pull), key=abs, default=0.0)
        return tuple(value + longer * step for value, step in zip(moved, way, strict=True))
