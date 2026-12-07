# SPDX-License-Identifier: GPL-3.0-or-later
"""The guides made of lines: where they are, and how they are moved. Plain Python: no Blender
dependency.

A guide cuts the span between two bounds into equal parts, and draws a line at each cut and at both
bounds. A bar can join those lines at one of their ends. A guide of the kind "LINE" is a single
line, at its start: it is only kept for existing files, the single line added now being that of
`tilts.py`.

The lines of a guide are horizontal or vertical in every view, and divide what the view shows:
horizontal ones the height, or the depth seen from above; vertical ones the width, or the depth seen
from the side. Bounds and line ends are stored along the height or the width, and take the same
place through the depth of the model.

The two ends of the lines, "MIN" and "MAX", are the left and right ones on screen, or the bottom and
top ones, in every view: from the other side, lines are mirrored about the model. Their reach is
stored as seen from the front, the right and above.
"""

from typing import NamedTuple

from ..core import geometry
from ..core.geometry import (
    AXIS_INDEX,
    HOME_CROSS,
    MARGIN,
    NORMAL_INDEX,
    cross_index,
    mirrored,
    shown,
    thick,
    view_axis,
)
from .base import Drawing, FlatKind, Segment, Text, get, of, register

MIN_PARTS, MAX_PARTS = 2, 6
# The guide fields naming the lines between the bounds, from the start to the end.
INNER_LABEL_FIELDS = (
    "label_first",
    "label_second",
    "label_third",
    "label_fourth",
    "label_fifth",
)

# The end of the lines a bar sits on, by index in a segment.
BAR_ENDS = {"MIN": 0, "MAX": 1}
OPPOSITE = {"MIN": "MAX", "MAX": "MIN"}
BAR_STEP = 0.25  # between the bars of successive guides, as a fraction of the object's size

# What the bounds of each axis are called.
BOUND_NAMES = {"HEIGHT": ("Bottom", "Top"), "WIDTH": ("Left", "Right"), "DEPTH": ("Front", "Back")}


class Line(NamedTuple):
    name: str
    color: tuple
    start: tuple
    end: tuple


def part_count(guide):
    """How many equal parts a guide is cut into, none for a single line."""
    return of(guide).part_count(guide)


def label_fields(parts):
    """The guide fields naming each line of a guide of `parts` parts, from the start to the end."""
    if not parts:
        return ("label_start",)
    return ("label_start", *INNER_LABEL_FIELDS[: parts - 1], "label_end")


def inner_line_names(parts):
    if parts == 2:
        return ("Middle",)
    return tuple(f"{index}/{parts}" for index in range(1, parts))


def positions(parts, start, end):
    """Where the lines of a guide are along its axis, from the start to the end."""
    if not parts:
        return [start]
    return [start + (end - start) * index / parts for index in range(parts + 1)]


def _model_box(guide):
    return geometry.model_box(guide, (guide.extent_min, guide.extent_max))


def plane(guide, view):
    """Where the lines of a guide are along the axis a view looks along."""
    if not guide.free_view:
        index = NORMAL_INDEX[view]
        return (guide.extent_min[index] + guide.extent_max[index]) / 2
    return geometry.free_plane(guide, view, (guide.extent_min, guide.extent_max))


def _axes(guide, view):
    """World axes of a guide, as (stored, seen in a view): what it divides, and where lines run."""
    seen = view_axis(guide.axis, view)
    across = cross_index(seen, view)
    return (AXIS_INDEX[guide.axis], AXIS_INDEX[seen]), (HOME_CROSS.get(guide.axis, across), across)


def _scale(guide, source, target):
    """How much longer the model is along the axis `target` than along `source`."""
    low, high = thick(*_model_box(guide))
    return (high[target] - low[target]) / (high[source] - low[source])


def _carried(guide, value, source, target):
    """The coordinate along `target` as far through the model as `value` along `source`."""
    if source == target:
        return value
    low, _high = thick(*_model_box(guide))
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
    if not part_count(guide):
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


def fit(kind, axis, box_min, box_max):
    """Start, end and reach of a guide framing a world-space box."""
    low, high = thick(box_min, box_max)
    along = AXIS_INDEX[axis]
    start, end = low[along], high[along]
    if get(kind).fixed_parts == 0:
        start = (start + end) / 2
    margins = [(high[i] - low[i]) * MARGIN for i in range(3)]
    return (
        start,
        end,
        tuple(low[i] - margins[i] for i in range(3)),
        tuple(high[i] + margins[i] for i in range(3)),
    )


def follow(guide, before, after):
    """Move and resize a guide as the box of its object went from `before` to `after`.

    The guide keeps its place relative to the box. Along a dimension where the box is or becomes
    flat, it is only moved: there is no proportion to keep, and its size would be lost.
    """
    moved, _scales = geometry.rescale(before, after)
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
    if part_count(guide):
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


class LineKind(FlatKind):
    """Lines: a single one, or the lines dividing the span between two bounds into equal parts."""

    family = "lines"
    uses_direction = True
    names_title = "Line Names"
    recenter_anchor = "START"
    handle_help = {
        "START": "Drag to move this bound: the lines in between follow",
        "END": "Drag to move this bound: the lines in between follow",
        "MIN": "Drag to change the length of the lines",
        "MAX": "Drag to change the length of the lines",
        "BAR": "Drag along the bar to move the whole guide, across it to move the bar",
    }
    # The bar is only changed by its own handle: the others change the lines.
    handle_lines = {key: frozenset({"line"}) for key in ("START", "END", "MIN", "MAX")}
    # How many parts the guide has: fixed, or None for the count chosen by the user.
    fixed_parts = None

    @property
    def uses_bar(self):
        return self.fixed_parts != 0

    @property
    def uses_parts(self):
        return self.fixed_parts is None

    def part_count(self, guide):
        return guide.parts if self.fixed_parts is None else self.fixed_parts

    def default_name(self, axis_label):
        return f"{axis_label} {self.label}"

    def has_fractions(self, guide):
        return self.uses_bar and guide.bar != "NONE"

    def frame(self, guide, guides, box):
        # Older guides are lower in the list: each bar goes a step past theirs, not to hide them.
        position = next(
            i for i, other in enumerate(guides) if other.as_pointer() == guide.as_pointer()
        )
        neighbors = sum(
            of(other).uses_bar and other.axis == guide.axis and other.bar == guide.bar
            for other in list(guides)[position + 1 :]
        )
        guide.start, guide.end, low, high = fit(guide.kind, guide.axis, *box)
        if self.uses_bar and guide.bar != "NONE":
            low, high = stagger(guide.axis, low, high, guide.bar, neighbors)
        guide.extent_min, guide.extent_max = low, high

    def follow(self, guide, before, after):
        follow(guide, before, after)

    def recenter(self, guide, box):
        low, high = thick(*box)
        along = AXIS_INDEX[guide.axis]
        middle = (low[along] + high[along]) / 2
        current = (guide.start + guide.end) / 2 if part_count(guide) else guide.start
        guide.start += middle - current
        guide.end += middle - current

    def drawing(self, guide, sight):
        view = sight.side
        index = bar_end(guide)
        segments, texts = [], []
        for line in guide_lines(guide, view):
            # Half a width more where a line meets the bar: both then stop on the same pixel.
            segments.append(Segment(line.start, line.end, index == 0, index == 1, "line"))
            if not line.name:
                continue
            if index is None:
                # Without a bar: past the right end of a line, or above the top one.
                texts.append(Text(line.name, True, line.start, line.end, by_screen=True))
            else:
                ends = (line.start, line.end)
                texts.append(Text(line.name, True, ends[index], ends[1 - index]))
        bar = bar_segment(guide, view)
        if bar:
            segments.append(Segment(*bar, before=True, after=True, tag="bar"))
        texts.extend(
            Text(text, False, on_bar, across) for text, on_bar, across in fractions(guide, view)
        )
        return Drawing(tuple(segments), (), tuple(texts))

    def label_fields(self, guide):
        return label_fields(part_count(guide))

    def label_titles(self, guide):
        parts = part_count(guide)
        if not parts:
            return ("Line",)
        start_name, end_name = BOUND_NAMES[guide.axis]
        return (start_name, *inner_line_names(parts), end_name)

    def handles(self, guide, sight):
        return handles(guide, sight.side)

    def snapshot(self, guide):
        return snapshot(guide)

    def restore(self, guide, saved):
        restore(guide, saved)

    def drag_plane(self, guide, sight, anchor):
        index = NORMAL_INDEX[sight.side]
        normal = [0.0, 0.0, 0.0]
        normal[index] = 1.0
        return anchor, tuple(normal)

    def drag(self, guide, sight, handle, saved, moved):
        drag(guide, sight.side, handle, saved, moved)

    def attract(self, guide, sight, handle, saved, moved, targets, reach, held=None):
        if handle != "BAR":
            return super().attract(guide, sight, handle, saved, moved, targets, reach, held)
        (_home, along), (_stored, across) = _axes(guide, sight.side)
        # The bar goes one way only, the main one of the drag: it must stay so once bent.
        main = along if abs(moved[along]) >= abs(moved[across]) else across
        self.drag(guide, sight, handle, saved, moved)
        # Carrying the whole guide, any of its lines can catch; else only the bar itself.
        placed = self.anchors(guide, sight) if main == along else self.placed(guide, sight, handle)
        bent = [0.0, 0.0, 0.0]
        bent[main] = moved[main] + geometry.pull(
            [point[main] for point in placed], [point[main] for point in targets], reach
        )
        return tuple(bent)

    def main_segment(self, guide, sight):
        start, _end = bounds(guide, sight.side)
        return segment(guide, sight.side, start)

    def bar_segment(self, guide, sight):
        return bar_segment(guide, sight.side)


@register
class SingleLine(LineKind):
    id = "LINE"
    label = "Line"
    description = "A single horizontal or vertical line"
    fixed_parts = 0
    addable = False
    retired = True


@register
class Half(LineKind):
    id = "HALF"
    label = "Half"
    description = "Two bounds and the line in the middle"
    fixed_parts = 2


@register
class Thirds(LineKind):
    id = "THIRDS"
    label = "Thirds"
    description = "Two bounds and the two lines cutting them into three equal parts"
    fixed_parts = 3


@register
class Custom(LineKind):
    id = "PARTS"
    label = "Custom"
    description = "Two bounds and lines cutting them into a chosen number of equal parts"
