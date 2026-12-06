# SPDX-License-Identifier: GPL-3.0-or-later
"""The cross: two lines crossing at a center. Plain Python: no Blender dependency.

It lies in the plane facing each view it is shown in, like a circle. One line runs across the
screen and the other up it, in every view; each has its own length, from the center to its ends.
"""

from ..core import geometry
from .base import Drawing, FlatKind, Segment, register
from .rounds import MIN_RADIUS, PlaneMixin


@register
class Cross(PlaneMixin, FlatKind):
    id = "CROSS"
    label = "Cross"
    description = "Two lines crossing at a center, to point at it"
    family = "cross"
    handle_help = {
        "CENTER": "Drag to move the guide",
        "RADIUS": "Drag to change the length of the horizontal line",
        "TOP": "Drag to change the length of the vertical line",
    }
    vertical_handles = frozenset({"TOP"})
    axis_handles = frozenset({"CENTER"})
    handle_lines = {"RADIUS": frozenset({"across"}), "TOP": frozenset({"up"})}

    def drawing(self, guide, sight):
        view = sight.side
        across = Segment(
            self._point(guide, view, -guide.radius, 0.0),
            self._point(guide, view, guide.radius, 0.0),
            tag="across",
        )
        up = Segment(
            self._point(guide, view, 0.0, -guide.radius_up),
            self._point(guide, view, 0.0, guide.radius_up),
            tag="up",
        )
        return Drawing((across, up), (), self._name(guide, view, guide.radius_up))

    def handles(self, guide, sight):
        view = sight.side
        return {
            "CENTER": self._point(guide, view, 0.0, 0.0),
            "RADIUS": self._point(guide, view, guide.radius, 0.0),
            "TOP": self._point(guide, view, 0.0, guide.radius_up),
        }

    def _resize(self, guide, sight, handle, moved):
        (right_index, right_sense), (up_index, up_sense) = geometry.screen_axes(sight.side)
        if handle == "RADIUS":
            guide.radius = max(MIN_RADIUS, guide.radius + right_sense * moved[right_index])
        else:
            guide.radius_up = max(MIN_RADIUS, guide.radius_up + up_sense * moved[up_index])
