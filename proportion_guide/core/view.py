# SPDX-License-Identifier: GPL-3.0-or-later
"""Which view of a guide a 3D view stands for. Plain Python: no Blender dependency."""

import math
from typing import NamedTuple

from . import geometry

ALIGNED_DEGREES = 1.0  # within this angle, a view looks straight along an axis


class Sight(NamedTuple):
    """What a 3D view sees of a guide: the view it is drawn as, and where it is looked from."""

    # The view of a flat guide, "FRONT" to "BOTTOM"; None for a volume, seen alike from everywhere.
    side: str | None
    # From the scene to the viewer, and the position of the viewer, None in an orthographic view.
    direction: tuple
    eye: tuple | None


def deviation(direction, view):
    """Degrees between `direction`, from the scene to the viewer, and that of a view."""
    length = math.sqrt(sum(component * component for component in direction))
    if not length:
        return 180.0
    cosine = direction[geometry.NORMAL_INDEX[view]] * geometry.VIEWER_SIDE[view] / length
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def facing(direction, views, tolerance=ALIGNED_DEGREES):
    """The view among `views` closest to `direction`, None if all are past the tolerance."""
    angle, view = min(((deviation(direction, view), view) for view in views), default=(0, None))
    return view if view and angle <= tolerance else None


def side(direction):
    """The side looked from: the closest of the six, however far the view is turned."""
    return facing(direction, geometry.NORMAL_INDEX, 180.0)


def of_guide(guide, direction, perspective=False):
    """The view a guide is drawn as when looked at from `direction`, None if it is not shown.

    A fixed guide only shows in orthographic views looking straight at it. A guide persisting in
    free views stays, in any projection, until its own angle away from one of its views.
    """
    if perspective and not guide.free_view:
        return None
    views = [view for view in geometry.VIEWS[guide.axis] if geometry.shown(guide, view)]
    tolerance = ALIGNED_DEGREES
    if guide.free_view:
        # Seen from its side, a plane of lines is a single line: never quite that far.
        tolerance = min(max(math.degrees(guide.free_angle), tolerance), 90 - ALIGNED_DEGREES)
    return facing(direction, views, tolerance)


def direction(region_3d):
    """The direction from the scene to the viewer of a `RegionView3D`."""
    # The third row of the view matrix. Unlike `view_rotation`, it also holds through a camera.
    return tuple(region_3d.view_matrix[2][:3])


def eye(region_3d):
    """Where the viewer of a `RegionView3D` stands, None if the view is orthographic."""
    if not region_3d.is_perspective:
        return None
    return tuple(region_3d.view_matrix.inverted().translation)
