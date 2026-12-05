# SPDX-License-Identifier: GPL-3.0-or-later
"""Which side a 3D view faces. Plain Python: no Blender dependency."""

import math

from .geometry import NORMAL_INDEX

TOLERANCE_DEGREES = 1.0


def facing(view_direction, tolerance_degrees=TOLERANCE_DEGREES):
    """ "FRONT", "SIDE" or "TOP" when looking straight along an axis, either way; else None."""
    length = math.sqrt(sum(component * component for component in view_direction))
    if not length:
        return None
    threshold = math.cos(math.radians(tolerance_degrees))
    for view, index in NORMAL_INDEX.items():
        if abs(view_direction[index]) / length >= threshold:
            return view
    return None


def of_region(region_3d):
    """The side a `RegionView3D` faces."""
    # The third row of the view matrix points from the scene towards the viewer. Unlike
    # `view_rotation`, it also holds when looking through a camera.
    return facing(region_3d.view_matrix[2][:3])
