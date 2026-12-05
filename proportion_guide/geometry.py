# SPDX-License-Identifier: GPL-3.0-or-later
"""Where the lines of a guide are. Plain Python: no Blender dependency.

A guide cuts the span between two bounds of one world axis into equal parts, and draws a line at
each cut and at both bounds. A bar can join those lines at one of their ends. A guide of kind "LINE"
is a single line, at its start.

Lines lie in a plane facing the view: through the middle of their reach, or, for a guide persisting
in free views, in front of the face of the model that the view looks at.
"""

from typing import NamedTuple

# World axis along which the lines of a guide are stacked.
AXIS_INDEX = {"HEIGHT": 2, "WIDTH": 0, "DEPTH": 1}
# World axis a view looks along, and the side of that axis the viewer stands on.
NORMAL_INDEX = {"FRONT": 1, "BACK": 1, "RIGHT": 0, "LEFT": 0, "TOP": 2, "BOTTOM": 2}
VIEWER_SIDE = {"FRONT": -1, "BACK": 1, "RIGHT": 1, "LEFT": -1, "TOP": 1, "BOTTOM": -1}
# The views that can see a guide of each axis, and those a new guide is shown in.
VIEWS = {
    "HEIGHT": ("FRONT", "BACK", "RIGHT", "LEFT"),
    "WIDTH": ("FRONT", "BACK", "TOP", "BOTTOM"),
    "DEPTH": ("RIGHT", "LEFT", "TOP", "BOTTOM"),
}
DEFAULT_VIEWS = {
    "HEIGHT": VIEWS["HEIGHT"],
    "WIDTH": ("FRONT", "BACK"),
    "DEPTH": ("RIGHT", "LEFT"),
}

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
    low, high = guide.box_min, guide.box_max
    if tuple(low) == tuple(high):  # a guide not fitted since the model's box is kept
        low, high = guide.extent_min, guide.extent_max
    side = VIEWER_SIDE[view]
    face = high[index] if side > 0 else low[index]
    # The distance is counted towards the viewer.
    return face + side * getattr(guide, f"offset_{view.lower()}")


def on_plane(origin, direction, index, value, forward_only=False):
    """Where a ray meets the plane at `value` along a world axis; None if it does not."""
    if abs(direction[index]) <= _FLAT:
        return None
    distance = (value - origin[index]) / direction[index]
    if forward_only and distance < 0:
        return None
    return tuple(o + d * distance for o, d in zip(origin, direction, strict=True))


def segment(guide, view, position):
    """Both ends of the line at `position`, as drawn in a view."""
    along, across, depth = AXIS_INDEX[guide.axis], cross_index(guide.axis, view), NORMAL_INDEX[view]
    ends = []
    for reach in (guide.extent_min[across], guide.extent_max[across]):
        point = [0.0, 0.0, 0.0]
        point[along] = position
        point[across] = reach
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
            label_fields(parts), positions(parts, guide.start, guide.end), strict=True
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
    return tuple(segment(guide, view, bound)[index] for bound in (guide.start, guide.end))


def fractions(guide, view):
    """A text for each part of a guide: (text, point on the bar, point across from it).

    The text is the fraction a part stands for, unless the guide has a text of its own.
    """
    index = bar_end(guide)
    if index is None or not guide.show_fractions or not shown(guide, view):
        return []
    parts = part_count(guide)
    cuts = positions(parts, guide.start, guide.end)
    text = guide.part_text or f"1/{parts}"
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
    low, high = list(box_min), list(box_max)
    for i in range(3):
        if high[i] - low[i] <= _FLAT:
            low[i] -= DEFAULT_SIZE[i] / 2
            high[i] += DEFAULT_SIZE[i] / 2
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
    low, high = segment(guide, view, guide.start)
    points = {"START": _middle(low, high), "MIN": low, "MAX": high}
    if guide.kind != "LINE":
        points["END"] = _middle(*segment(guide, view, guide.end))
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
    along, across = AXIS_INDEX[guide.axis], cross_index(guide.axis, view)
    if handle == "START":
        guide.start += moved[along]
    elif handle == "END":
        guide.end += moved[along]
    elif handle in ("MIN", "MAX"):
        _move_reach(guide, handle, across, moved[across])
    elif abs(moved[along]) >= abs(moved[across]):
        # The bar either carries the whole guide or changes its distance, following the main
        # direction of the drag: moving a guide does not disturb how far its bar is.
        guide.start += moved[along]
        guide.end += moved[along]
    else:
        _move_reach(guide, guide.bar, across, moved[across])


def _move_reach(guide, side, across, distance):
    low, high = guide.extent_min[across], guide.extent_max[across]
    # The two ends of a line cannot pass each other.
    if side == "MIN":
        guide.extent_min[across] = min(low + distance, high)
    else:
        guide.extent_max[across] = max(high + distance, low)


def _middle(first, second):
    return tuple((a + b) / 2 for a, b in zip(first, second, strict=True))
