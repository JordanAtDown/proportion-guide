# SPDX-License-Identifier: GPL-3.0-or-later
"""What every kind of guide shares in world space. Plain Python: no Blender dependency.

The world has six views, one for each face of a box: the axis a view looks along, the side of it the
viewer stands on, and the axes going up and right on its screen. A guide lies in a plane facing the
view: through the middle of its reach, or, for a guide persisting in free views, in front of the
face of the model that the view looks at.

What each kind draws from there is in its own module: `lines` for the guides made of lines, `rounds`
for the circle and the sphere.
"""

import math

# World axis along which the lines of a guide are stacked.
AXIS_INDEX = {"HEIGHT": 2, "WIDTH": 0, "DEPTH": 1}
# World axis a view looks along, and the side of that axis the viewer stands on.
NORMAL_INDEX = {"FRONT": 1, "BACK": 1, "RIGHT": 0, "LEFT": 0, "TOP": 2, "BOTTOM": 2}
VIEWER_SIDE = {"FRONT": -1, "BACK": 1, "RIGHT": 1, "LEFT": -1, "TOP": 1, "BOTTOM": -1}
# The world axis going up the screen in each view.
UP_INDEX = {"FRONT": 2, "BACK": 2, "RIGHT": 2, "LEFT": 2, "TOP": 1, "BOTTOM": 1}
# Whether the world axis going right, or up, the screen of a view does so towards its positive end.
RIGHT_SENSE = {"FRONT": 1, "BACK": -1, "RIGHT": 1, "LEFT": -1, "TOP": 1, "BOTTOM": 1}
UP_SENSE = {"FRONT": 1, "BACK": 1, "RIGHT": 1, "LEFT": 1, "TOP": 1, "BOTTOM": -1}
OPPOSITE_VIEW = {
    "FRONT": "BACK",
    "BACK": "FRONT",
    "RIGHT": "LEFT",
    "LEFT": "RIGHT",
    "TOP": "BOTTOM",
    "BOTTOM": "TOP",
}
# The axis of a guide: "HEIGHT" for horizontal lines, "WIDTH" for vertical ones. "DEPTH" guides,
# made by older versions, only divide the depth.
ORIENTATION_AXIS = {"HORIZONTAL": "HEIGHT", "VERTICAL": "WIDTH"}
# The views from which a guide divides the depth instead.
DEPTH_VIEWS = {"HEIGHT": ("TOP", "BOTTOM"), "WIDTH": ("RIGHT", "LEFT")}
# The world axis the lines of a guide are stored as running along.
HOME_CROSS = {"HEIGHT": 0, "WIDTH": 2}
# The views that can see a guide of each axis, and those a new guide is shown in.
ALL_VIEWS = ("FRONT", "BACK", "RIGHT", "LEFT", "TOP", "BOTTOM")
VIEWS = {"HEIGHT": ALL_VIEWS, "WIDTH": ALL_VIEWS, "DEPTH": ("RIGHT", "LEFT", "TOP", "BOTTOM")}
DEFAULT_VIEWS = ("FRONT", "BACK", "RIGHT", "LEFT")

DEFAULT_SIZE = (0.75, 0.9, 1.0)  # along X, Y and Z, without an object to fit
MARGIN = 0.1  # how far a guide reaches past the object, as a fraction of its size

_FLAT = 1e-6
_GRAZING = 0.15  # a ray closer to a plane than this sine, about 9 degrees, only grazes it


def shown(guide, view):
    return view in VIEWS[guide.axis] and getattr(guide, f"show_{view.lower()}")


def cross_index(axis, view):
    """World axis the lines run along, as seen in a view."""
    return 3 - AXIS_INDEX[axis] - NORMAL_INDEX[view]


def screen_axes(view):
    """The world axes going right and up the screen of a view, with the sense each goes in."""
    right = 3 - NORMAL_INDEX[view] - UP_INDEX[view]
    return (right, RIGHT_SENSE[view]), (UP_INDEX[view], UP_SENSE[view])


def model_box(guide, fallback):
    """The box of the model a guide was placed around, or `fallback` if it was not fitted yet."""
    low, high = guide.box_min, guide.box_max
    if tuple(low) == tuple(high):
        return fallback
    return low, high


def free_plane(guide, view, fallback):
    """Where a guide persisting in free views stands along the axis a view looks along."""
    index = NORMAL_INDEX[view]
    low, high = model_box(guide, fallback)
    side = VIEWER_SIDE[view]
    face = high[index] if side > 0 else low[index]
    # The distance is counted towards the viewer.
    return face + side * guide.free_distance


def on_plane_through(origin, direction, point, normal, forward_only=False):
    """Where a ray meets the plane through `point` of the given normal.

    None if it does not, or at so flat an angle that a small move of the mouse would go far.
    """
    slope = sum(d * n for d, n in zip(direction, normal, strict=True))
    if abs(slope) <= _GRAZING * math.hypot(*direction) * math.hypot(*normal):
        return None
    gap = sum((p - o) * n for p, o, n in zip(point, origin, normal, strict=True))
    distance = gap / slope
    if forward_only and distance < 0:
        return None
    return tuple(o + d * distance for o, d in zip(origin, direction, strict=True))


def along_line(origin, direction, point, axis):
    """How far along a line the mouse ray comes closest to it: the line goes through `point`
    towards the unit vector `axis`, and the result is a distance from `point`.

    None if the ray runs alongside the line, where a small move of the mouse would go far.
    """
    reach = sum((p - o) * d for p, o, d in zip(point, origin, direction, strict=True))
    slope = sum(a * d for a, d in zip(axis, direction, strict=True))
    length = sum(d * d for d in direction)
    behind = sum((p - o) * a for p, o, a in zip(point, origin, axis, strict=True))
    apart = length - slope * slope
    if apart <= _GRAZING**2 * length:
        return None
    return (slope * reach - length * behind) / apart


def on_plane(origin, direction, index, value, forward_only=False):
    """Where a ray meets the plane at `value` along a world axis."""
    point = [0.0, 0.0, 0.0]
    point[index] = value
    normal = [0.0, 0.0, 0.0]
    normal[index] = 1.0
    return on_plane_through(origin, direction, point, normal, forward_only)


def pull(places, targets, reach):
    """The shortest way along an axis from one of `places` to one of `targets`, if it is within
    `reach`; 0 otherwise."""
    gaps = (target - place for place in places for target in targets)
    return min((gap for gap in gaps if abs(gap) <= reach), key=abs, default=0.0)


def surface_point(cast, origin, direction, volume, step):
    """Where a line of sight meets an object, as Blender's snapping does: the first surface it
    crosses, or if `volume`, the middle of what it crosses of the object, from where it comes in to
    where it goes out. `cast(origin, direction)` gives the point where a line first meets the
    object, or None; `step` is how far past a surface the line starts again. None for a miss."""
    entry = cast(origin, direction)
    if entry is None or not volume:
        return entry
    inside = tuple(a + step * b for a, b in zip(entry, direction, strict=True))
    out = cast(inside, direction)
    if out is None:
        return entry
    return tuple((a + b) / 2 for a, b in zip(entry, out, strict=True))


def view_axis(axis, view):
    """What a guide of an axis divides in a view."""
    return "DEPTH" if view in DEPTH_VIEWS.get(axis, ()) else axis


def orientation_in(axis, view):
    """The way the lines of a guide run in a view: "HORIZONTAL" or "VERTICAL"."""
    if axis == "DEPTH":
        return "HORIZONTAL" if view in ("TOP", "BOTTOM") else "VERTICAL"
    return "HORIZONTAL" if axis == "HEIGHT" else "VERTICAL"


def mirrored(axis, view):
    """Whether the ends of the lines dividing an axis are the other way round than as stored."""
    sense = UP_SENSE if cross_index(axis, view) == UP_INDEX[view] else RIGHT_SENSE
    return sense[view] < 0


def thick(low, high):
    """A box with a default size along the dimensions where it is flat."""
    low, high = list(low), list(high)
    for i in range(3):
        if high[i] - low[i] <= _FLAT:
            low[i] -= DEFAULT_SIZE[i] / 2
            high[i] += DEFAULT_SIZE[i] / 2
    return low, high


def default_box(center):
    """The box guides are fitted to without an object: standing on `center`."""
    width, depth, height = DEFAULT_SIZE
    return (
        (center[0] - width / 2, center[1] - depth / 2, center[2]),
        (center[0] + width / 2, center[1] + depth / 2, center[2] + height),
    )


def same_values(first, second):
    """Whether two lists of numbers only differ by the precision they are stored with."""
    return all(abs(a - b) <= 1e-5 * max(1.0, abs(a)) for a, b in zip(first, second, strict=True))


def same_box(first, second):
    return all(same_values(corner, other) for corner, other in zip(first, second, strict=True))


def rescale(before, after):
    """How a box going from `before` to `after` carries what is placed relative to it.

    Returns `moved(i, value)`, the new coordinate along axis `i` of what was at `value`, and the
    scale along each axis, None where the box is or becomes flat: there is no proportion to keep
    then, and what is placed in it is only moved, so that its size is not lost.
    """
    (old_low, old_high), (new_low, new_high) = before, after
    scales = []
    for i in range(3):
        old, new = old_high[i] - old_low[i], new_high[i] - new_low[i]
        scales.append(new / old if old > _FLAT and new > _FLAT else None)

    def moved(i, value):
        scale = scales[i] or 1.0
        return (new_low[i] + new_high[i]) / 2 + (value - (old_low[i] + old_high[i]) / 2) * scale

    return moved, scales
