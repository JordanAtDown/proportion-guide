# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the lines of a guide are. Plain Python: no Blender dependency.

A guide cuts the span between two bounds into equal parts, and draws a line at each cut and at both
bounds. A bar can join those lines at one of their ends. A guide of kind "LINE" is a single line, at
its start.

The lines of a guide are horizontal or vertical in every view, and divide what the view shows:
horizontal ones the height, or the depth seen from above; vertical ones the width, or the depth seen
from the side. Bounds and line ends are stored along the height or the width, and take the same
place through the depth of the model.

Lines lie in a plane facing the view: through the middle of their reach, or, for a guide persisting
in free views, in front of the face of the model that the view looks at.

The two ends of the lines, "MIN" and "MAX", are the left and right ones on screen, or the bottom and
top ones, in every view: from the other side, lines are mirrored about the model. Their reach is
stored as seen from the front, the right and above.
"""

import math
from typing import NamedTuple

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

# How many parts the kinds with a fixed count have; "PARTS" takes the count of the guide.
FIXED_PARTS = {"LINE": 0, "HALF": 2, "THIRDS": 3}
MIN_PARTS, MAX_PARTS = 2, 6
# The guide fields naming the lines between the bounds, from the start to the end.
INNER_LABEL_FIELDS = (
    "label_first",
    "label_second",
    "label_third",
    "label_fourth",
    "label_fifth",
)

# Draggable points: both bounds, both ends of the lines, and the bar joining them.
HANDLES = ("START", "END", "MIN", "MAX", "BAR")
# The end of the lines a bar sits on, by index in a segment.
BAR_ENDS = {"MIN": 0, "MAX": 1}
OPPOSITE = {"MIN": "MAX", "MAX": "MIN"}
BAR_STEP = 0.25  # between the bars of successive guides, as a fraction of the object's size

DEFAULT_SIZE = (0.75, 0.9, 1.0)  # along X, Y and Z, without an object to fit
MARGIN = 0.1  # how far lines reach past the object, as a fraction of its size

_FLAT = 1e-6
_GRAZING = 0.15  # a ray closer to a plane than this sine, about 9 degrees, only grazes it


class Line(NamedTuple):
    name: str
    color: tuple
    start: tuple
    end: tuple


def part_count(guide):
    """How many equal parts a guide is cut into, none for a single line."""
    return FIXED_PARTS.get(guide.kind, guide.parts)


def label_fields(parts):
    """The guide fields naming each line of a guide of `parts` parts, from the start to the end."""
    if not parts:
        return ("label_start",)
    return ("label_start", *INNER_LABEL_FIELDS[: parts - 1], "label_end")


def positions(parts, start, end):
    """Where the lines of a guide are along its axis, from the start to the end."""
    if not parts:
        return [start]
    return [start + (end - start) * index / parts for index in range(parts + 1)]


def shown(guide, view):
    return guide.visible and view in VIEWS[guide.axis] and getattr(guide, f"show_{view.lower()}")


def cross_index(axis, view):
    """World axis the lines run along, as seen in a view."""
    return 3 - AXIS_INDEX[axis] - NORMAL_INDEX[view]


def plane(guide, view):
    """Where the lines of a guide are along the axis a view looks along."""
    index = NORMAL_INDEX[view]
    if not guide.free_view:
        return (guide.extent_min[index] + guide.extent_max[index]) / 2
    low, high = _model_box(guide)
    side = VIEWER_SIDE[view]
    face = high[index] if side > 0 else low[index]
    # The distance is counted towards the viewer.
    return face + side * guide.free_distance


def on_plane(origin, direction, index, value, forward_only=False):
    """Where a ray meets the plane at `value` along a world axis.

    None if it does not, or at so flat an angle that a small move of the mouse would go far.
    """
    if abs(direction[index]) <= _GRAZING * math.hypot(*direction):
        return None
    distance = (value - origin[index]) / direction[index]
    if forward_only and distance < 0:
        return None
    return tuple(o + d * distance for o, d in zip(origin, direction, strict=True))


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


def _axes(guide, view):
    """World axes of a guide, as (stored, seen in a view): what it divides, and where lines run."""
    seen = view_axis(guide.axis, view)
    across = cross_index(seen, view)
    return (AXIS_INDEX[guide.axis], AXIS_INDEX[seen]), (HOME_CROSS.get(guide.axis, across), across)


def _model_box(guide):
    low, high = guide.box_min, guide.box_max
    if tuple(low) == tuple(high):  # a guide not fitted since the model's box is kept
        return guide.extent_min, guide.extent_max
    return low, high


def _thick(low, high):
    """A box with a default size along the dimensions where it is flat."""
    low, high = list(low), list(high)
    for i in range(3):
        if high[i] - low[i] <= _FLAT:
            low[i] -= DEFAULT_SIZE[i] / 2
            high[i] += DEFAULT_SIZE[i] / 2
    return low, high


def _scale(guide, source, target):
    """How much longer the model is along the axis `target` than along `source`."""
    low, high = _thick(*_model_box(guide))
    return (high[target] - low[target]) / (high[source] - low[source])


def _carried(guide, value, source, target):
    """The coordinate along `target` as far through the model as `value` along `source`."""
    if source == target:
        return value
    low, _high = _thick(*_model_box(guide))
    return low[target] + (value - low[source]) * _scale(guide, source, target)


def bounds(guide, view):
    """The start and end of a guide along what it divides in a view."""
    (home, seen), _across = _axes(guide, view)
    return tuple(_carried(guide, value, home, seen) for value in (guide.start, guide.end))


def reach(guide, view):
    """Where the lines of a view end along their axis: at the "MIN" end, then at the "MAX" one."""
    _along, (home, across) = _axes(guide, view)
    ends = tuple(
        _carried(guide, extent[home], home, across)
        for extent in (guide.extent_min, guide.extent_max)
    )
    if not mirrored(view_axis(guide.axis, view), view):
        return ends
    low, high = _model_box(guide)
    return tuple(low[across] + high[across] - end for end in ends)


def segment(guide, view, position):
    """Both ends of the line at `position`, as drawn in a view: "MIN" first."""
    (_home, along), (_stored, across) = _axes(guide, view)
    depth = NORMAL_INDEX[view]
    ends = []
    for end in reach(guide, view):
        point = [0.0, 0.0, 0.0]
        point[along] = position
        point[across] = end
        point[depth] = plane(guide, view)
        ends.append(tuple(point))
    return tuple(ends)


def guide_lines(guide, view):
    """The lines of a guide in a view, none if the guide is not shown there."""
    if not shown(guide, view):
        return []
    parts = part_count(guide)
    return [
        Line(getattr(guide, field), tuple(guide.color), *segment(guide, view, position))
        for field, position in zip(
            label_fields(parts), positions(parts, *bounds(guide, view)), strict=True
        )
    ]


def bar_end(guide):
    """Index of the line end the bar sits on, or None for a guide without a bar."""
    if guide.kind == "LINE":
        return None
    return BAR_ENDS.get(guide.bar)


def bar_segment(guide, view):
    """Both ends of the bar, from the start bound to the end bound; None without a bar."""
    index = bar_end(guide)
    if index is None or not shown(guide, view):
        return None
    return tuple(segment(guide, view, bound)[index] for bound in bounds(guide, view))


def fractions(guide, view):
    """A text for each part of a guide: (text, point on the bar, point across from it).

    The text is the label of the guide, or else, if asked for, the fraction a part stands for.
    """
    index = bar_end(guide)
    if index is None or not shown(guide, view):
        return []
    parts = part_count(guide)
    text = guide.part_text or (f"1/{parts}" if guide.show_fractions else "")
    if not text:
        return []
    cuts = positions(parts, *bounds(guide, view))
    texts = []
    for low, high in zip(cuts, cuts[1:], strict=False):
        ends = segment(guide, view, (low + high) / 2)
        texts.append((text, ends[index], ends[1 - index]))
    return texts


def default_box(center):
    """The box guides are fitted to without an object: standing on `center`."""
    width, depth, height = DEFAULT_SIZE
    return (
        (center[0] - width / 2, center[1] - depth / 2, center[2]),
        (center[0] + width / 2, center[1] + depth / 2, center[2] + height),
    )


def fit(kind, axis, box_min, box_max):
    """Start, end and reach of a guide framing a world-space box."""
    low, high = _thick(box_min, box_max)
    along = AXIS_INDEX[axis]
    start, end = low[along], high[along]
    if kind == "LINE":
        start = (start + end) / 2
    margins = [(high[i] - low[i]) * MARGIN for i in range(3)]
    return (
        start,
        end,
        tuple(low[i] - margins[i] for i in range(3)),
        tuple(high[i] + margins[i] for i in range(3)),
    )


def same_values(first, second):
    """Whether two lists of numbers only differ by the precision they are stored with."""
    return all(abs(a - b) <= 1e-5 * max(1.0, abs(a)) for a, b in zip(first, second, strict=True))


def same_box(first, second):
    return all(same_values(corner, other) for corner, other in zip(first, second, strict=True))


def follow(guide, before, after):
    """Move and resize a guide as the box of its object went from `before` to `after`.

    The guide keeps its place relative to the box. Along a dimension where the box is or becomes
    flat, it is only moved: there is no proportion to keep, and its size would be lost.
    """
    (old_low, old_high), (new_low, new_high) = before, after

    def moved(i, value):
        before, after = old_high[i] - old_low[i], new_high[i] - new_low[i]
        scale = after / before if before > _FLAT and after > _FLAT else 1.0
        return (new_low[i] + new_high[i]) / 2 + (value - (old_low[i] + old_high[i]) / 2) * scale

    along = AXIS_INDEX[guide.axis]
    guide.start, guide.end = moved(along, guide.start), moved(along, guide.end)
    guide.extent_min = [moved(i, value) for i, value in enumerate(guide.extent_min)]
    guide.extent_max = [moved(i, value) for i, value in enumerate(guide.extent_max)]
    # The box the guide was placed around goes along, even if the object was reshaped since.
    guide.box_min = [moved(i, value) for i, value in enumerate(guide.box_min)]
    guide.box_max = [moved(i, value) for i, value in enumerate(guide.box_max)]


def stagger(axis, extent_min, extent_max, bar, count):
    """Reach of a fitted guide whose bar goes past those of `count` other guides."""
    low, high = list(extent_min), list(extent_max)
    for i in range(3):
        if i == AXIS_INDEX[axis]:
            continue
        step = count * BAR_STEP * (extent_max[i] - extent_min[i]) / (1 + 2 * MARGIN)
        if bar == "MIN":
            low[i] -= step
        else:
            high[i] += step
    return tuple(low), tuple(high)


def set_bar(guide, side, box=None):
    """Put the bar of a guide on a side, "OTHER" being the one opposite.

    Changing sides mirrors the lines about a world-space box they reach: the bar keeps its distance
    from the model, on its other side.
    """
    if side == "OTHER":
        side = OPPOSITE.get(guide.bar, guide.bar)
    mirrored = box is not None and OPPOSITE.get(guide.bar) == side
    guide.bar = side
    if not mirrored:
        return
    low, high = list(guide.extent_min), list(guide.extent_max)
    for i in range(3):
        first, last = guide.extent_min[i], guide.extent_max[i]
        if i == AXIS_INDEX[guide.axis] or first > box[1][i] or last < box[0][i]:
            continue
        twice_center = box[0][i] + box[1][i]
        low[i], high[i] = twice_center - last, twice_center - first
    guide.extent_min, guide.extent_max = low, high


def handles(guide, view):
    """Position of each draggable point of a guide in a view."""
    if not shown(guide, view):
        return {}
    start, end = bounds(guide, view)
    low, high = segment(guide, view, start)
    points = {"START": _middle(low, high), "MIN": low, "MAX": high}
    if guide.kind != "LINE":
        points["END"] = _middle(*segment(guide, view, end))
    bar = bar_segment(guide, view)
    if bar:
        points["BAR"] = _middle(*bar)
        del points[guide.bar]  # the corner needs no grip: dragging the bar sideways does the same
    return points


def snapshot(guide):
    """Everything a drag can change, to measure it from and to cancel it."""
    return guide.start, guide.end, tuple(guide.extent_min), tuple(guide.extent_max)


def restore(guide, saved):
    guide.start, guide.end, low, high = saved
    guide.extent_min, guide.extent_max = list(low), list(high)


def drag(guide, view, handle, saved, moved):
    """Apply to a guide the drag of a handle by the world vector `moved`, from `saved`."""
    restore(guide, saved)
    (home_along, along), (home_across, across) = _axes(guide, view)
    # The move, as bounds and line ends are stored.
    ahead = moved[along] / _scale(guide, home_along, along)
    aside = moved[across] / _scale(guide, home_across, across)
    if mirrored(view_axis(guide.axis, view), view):
        aside = -aside
    if handle == "START":
        guide.start += ahead
    elif handle == "END":
        guide.end += ahead
    elif handle in ("MIN", "MAX"):
        _move_reach(guide, handle, home_across, aside)
    elif abs(moved[along]) >= abs(moved[across]):
        # The bar either carries the whole guide or changes its distance, following the main
        # direction of the drag: moving a guide does not disturb how far its bar is.
        guide.start += ahead
        guide.end += ahead
    else:
        _move_reach(guide, guide.bar, home_across, aside)


def _move_reach(guide, side, across, distance):
    low, high = guide.extent_min[across], guide.extent_max[across]
    # The two ends of a line cannot pass each other.
    if side == "MIN":
        guide.extent_min[across] = min(low + distance, high)
    else:
        guide.extent_max[across] = max(high + distance, low)


def _middle(first, second):
    return tuple((a + b) / 2 for a, b in zip(first, second, strict=True))
