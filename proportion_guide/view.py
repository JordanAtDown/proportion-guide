# SPDX-License-Identifier: GPL-3.0-or-later
"""Which view of a guide a 3D view stands for. Plain Python: no Blender dependency."""

import math

from . import geometry

ALIGNED_DEGREES = 1.0  # within this angle, a view looks straight along an axis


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


def of_guide(guide, direction, free_angle):
    """The view a guide is drawn as when looked at from `direction`, None if it is not shown.

    A guide persisting in free views stays until `free_angle` degrees away from one of its views.
    """
    views = [view for view in geometry.VIEWS[guide.axis] if geometry.shown(guide, view)]
    tolerance = max(free_angle, ALIGNED_DEGREES) if guide.free_view else ALIGNED_DEGREES
    return facing(direction, views, tolerance)


def direction(region_3d):
    """The direction from the scene to the viewer of a `RegionView3D`."""
    # The third row of the view matrix. Unlike `view_rotation`, it also holds through a camera.
    return tuple(region_3d.view_matrix[2][:3])
