# SPDX-License-Identifier: GPL-3.0-or-later
"""The tilted line: one line at an angle, to follow a slope of the model. Plain Python: no Blender
dependency.

It lies in the plane facing each view it is shown in, like a circle. Its angle is counted on the
screen, from the line running across it, in every view; the line has a center and a half length,
and a grip at one end turns and lengthens it.
"""

import math

from ..core import geometry
from .base import Drawing, FlatKind, Segment, Text, register
from .rounds import MIN_RADIUS, PlaneMixin, _add, _sub


def folded(angle):
    """The angle of a line in degrees, from just above -90 up to 90: a line has no direction."""
    degrees = math.degrees(angle) % 180.0
    return degrees - 180.0 if degrees > 90.0 else degrees


def angle_text(angle):
    """The angle of a line as written beside it, `15°`."""
    return f"{round(folded(angle), 1) + 0.0:g}°"


ANGLE_STEP = math.radians(5)  # the line turns by steps of this, unless Shift is held


@register
class Tilt(PlaneMixin, FlatKind):
    id = "TILT"
    label = "Tilted Line"
    description = "A line at an angle, to follow a slope of the model"
    family = "tilt"
    uses_angle = True
    handle_help = {
        "CENTER": "Drag to move the guide",
        "TILT": "Drag to turn and lengthen the line",
    }
    axis_handles = frozenset({"CENTER"})
    snapped_handles = {"TILT": "5°"}

    def snap(self, guide, handle):
        guide.angle = round(guide.angle / ANGLE_STEP) * ANGLE_STEP

    def _end(self, guide, view, way):
        """One end of the line, `way` being 1 for the one the grip is at and -1 for the other."""
        reach = way * guide.radius
        return self._point(
            guide, view, reach * math.cos(guide.angle), reach * math.sin(guide.angle)
        )

    def drawing(self, guide, sight):
        view = sight.side
        start, end = self._end(guide, view, -1), self._end(guide, view, 1)
        text = " ".join(part for part in (guide.label_start, angle_text(guide.angle)) if part)
        # Past the right end of the line, or its top one when it runs upright.
        return Drawing((Segment(start, end),), (), (Text(text, True, end, start, by_screen=True),))

    def handles(self, guide, sight):
        view = sight.side
        return {"CENTER": self._point(guide, view, 0.0, 0.0), "TILT": self._end(guide, view, 1)}

    def vertical_grips(self, guide, sight):
        upright = abs(math.sin(guide.angle)) > abs(math.cos(guide.angle))
        return frozenset({"TILT"}) if upright else frozenset()

    def snapshot(self, guide):
        return (*super().snapshot(guide), guide.angle)

    def restore(self, guide, saved):
        *rest, guide.angle = saved
        super().restore(guide, tuple(rest))

    def _resize(self, guide, sight, handle, moved):
        view = sight.side
        (right_index, right_sense), (up_index, up_sense) = geometry.screen_axes(view)
        gap = _sub(_add(self.handles(guide, sight)["TILT"], moved), self._point(guide, view, 0, 0))
        right, up = right_sense * gap[right_index], up_sense * gap[up_index]
        length = math.hypot(right, up)
        # Onto the center there is no angle to read: the line keeps the one it had.
        if length > MIN_RADIUS:
            guide.angle = math.atan2(up, right)
        guide.radius = max(MIN_RADIUS, length)
