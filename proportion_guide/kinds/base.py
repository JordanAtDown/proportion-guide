# SPDX-License-Identifier: GPL-3.0-or-later
"""The kinds of guides, each one an object that knows how to place, draw and move its guides.

Plain Python: no Blender dependency. A guide stored in the scene is only data; everything it does
is asked of its kind, found with `of(guide)`. The rest of the extension never tests which kind a
guide is: it reads the capabilities below, and calls the methods.

    GuideKind
    ├── FlatKind          2D guides, lying in a plane facing one of the six views
    │   ├── LineKind      lines, and divisions between two bounds        (lines.py)
    │   ├── Circle                                                       (rounds.py)
    │   ├── Triangle                                                     (triangles.py)
    │   └── PivotKind     "Line": lines through a center                 (pivots.py)
    │       ├── Tilt      as added                                       (tilts.py)
    │       └── Cross     the crosses of older files                     (crosses.py)
    └── VolumeKind        3D guides, seen alike from every direction
        ├── Sphere                                                       (spheres.py)
        ├── Cube                                                         (cubes.py)
        └── Quad              four corners placed anywhere in space      (quads.py)

To add a kind of guide:

1. Write a class deriving from `FlatKind` or `VolumeKind` (or from an existing kind), give it an
   `id`, a `label` and a `description`, and implement its abstract methods.
2. Decorate it with `@register`, and import its module in `kinds/__init__.py`. The order of the
   imports there is the order of the buttons, and of the `kind` enum saved in .blend files: only
   add at the end.
3. Add its pictogram, `kind.<ID>`, to `pictograms.py`.

A property it needs and no kind has yet goes in `properties.py`, with a default that older files
can take.
"""

import enum
from abc import ABC, abstractmethod
from typing import NamedTuple

from ..core import geometry, view
from ..core.view import Sight

_REGISTRY = {}


class Dimension(enum.Enum):
    """Flat guides lie in a plane; the others are placed in space."""

    FLAT = "2D"
    VOLUME = "3D"


# The tag of the lines that dragging a handle changes, when it changes every one of them.
ALL = "*"


class Segment(NamedTuple):
    """A straight stroke between two world points. It is lengthened on screen where `before` or
    `after` is set, so that it meets the stroke it joins on the same pixel. Its `tag` names what it
    is, so that a handle can say which lines it changes (see `GuideKind.handle_lines`)."""

    start: tuple
    end: tuple
    before: bool = False
    after: bool = False
    tag: str = ""


class Curve(NamedTuple):
    """A polyline through world points, closed on itself if asked, with a `tag` like a segment."""

    points: tuple
    closed: bool = False
    tag: str = ""


class Text(NamedTuple):
    """A text written past `anchor`, going away from `other`, both world points.

    With `by_screen`, the one of the two points further right, or higher, is the anchor.
    """

    text: str
    is_name: bool
    anchor: tuple
    other: tuple
    by_screen: bool = False


# The choices offered for medians that have a switch of their own, which stands for "NONE".
SWITCHED_MEDIANS = ("HALF", "THIRDS", "CUSTOM")


class MedianSetting(NamedTuple):
    """A choice of medians in the sidebar."""

    title: str
    median: str  # the setting that holds the choice
    parts: str = ""  # the setting counting its parts, "" if it is not asked
    # The setting turning these medians on and off, and the name of the icon of its button. Without
    # one, they are always listed, with "NONE" among the choices.
    switch: str = ""
    icon: str = ""


def _middle(start, end):
    return tuple((a + b) / 2 for a, b in zip(start, end, strict=True))


class Drawing(NamedTuple):
    """What a guide draws in a view, in world space."""

    segments: tuple = ()
    curves: tuple = ()
    texts: tuple = ()

    def stressed(self, tags):
        """Split the lines in those with one of the `tags` (all of them for `ALL`) and the others,
        as two drawings without texts."""

        def linked(line):
            return ALL in tags or line.tag in tags

        def part(wanted):
            return Drawing(
                tuple(line for line in self.segments if linked(line) is wanted),
                tuple(line for line in self.curves if linked(line) is wanted),
            )

        return part(True), part(False)

    def split(self, is_front):
        """Split the lines in those in front and those at the back, as two drawings. A segment, and
        each piece of a curve, is judged by `is_front(its middle, its tag)`; the curves of the two
        drawings are those pieces. The texts stay in front."""
        segments, curves = {True: [], False: []}, {True: [], False: []}
        for line in self.segments:
            segments[is_front(_middle(line.start, line.end), line.tag)].append(line)
        for line in self.curves:
            points = tuple(line.points)
            if line.closed:
                points += points[:1]
            for start, end in zip(points, points[1:], strict=False):
                piece = Curve((start, end), tag=line.tag)
                curves[is_front(_middle(start, end), line.tag)].append(piece)
        front = Drawing(tuple(segments[True]), tuple(curves[True]), self.texts)
        return front, Drawing(tuple(segments[False]), tuple(curves[False]))


class GuideKind(ABC):
    """A kind of guide. Subclasses are registered once, and hold no state: guides are the data."""

    id: str
    label: str
    description: str
    dimension: Dimension
    # Kinds of one family can be turned into each other: they store their guides the same way.
    family: str
    # Whether the sidebar has a button to add it, and whether that button leads those of its
    # dimension.
    addable = True
    first_button = False
    # Kept for the guides of existing files: the others of its family cannot be turned into it.
    retired = False

    # What the sidebar offers, and the operators accept, for a guide of this kind.
    uses_views = False  # where it is shown, and whether it persists in free views
    uses_direction = False  # horizontal or vertical
    uses_bar = False  # a bar joining its lines
    uses_parts = False  # a count of equal parts chosen by the user
    uses_rings = False  # a count of concentric rings chosen by the user
    uses_closed = False  # a base closing its two sides, which can be left out
    uses_isosceles = False  # a button in the view putting its two sides back as when added
    uses_inner = False  # lines inside it, chosen among a few: none, half, thirds or a cross
    uses_median = False  # medians cutting it in slices, none, half, thirds or a chosen count
    uses_median_color = False  # a color for its medians, that of the guide until chosen
    uses_shape = False  # a shape chosen between a sphere and an ellipsoid
    uses_sides = False  # its sides cut off by two planes, as in the method of Loomis
    uses_back = False  # a far side, which can be faded
    uses_snap = False  # its `snap_handles` catch on the surface or the volume of its target object
    uses_fill = False  # a plane filled with its color, as opaque as its `fill`
    uses_anchors = False  # its handles catch on the anchors of the other guides
    # The setting counting its lines through a center, chosen by the user: "" without any.
    lines_field = ""
    # The volume drawn on the button that fades it: "ball" or "box".
    back_sign = ""

    # Its handles, by key, with what each one does.
    handle_help: dict = {}
    # The handles whose arrows point up and down, whatever way the rest of the guide runs.
    vertical_handles: frozenset = frozenset()
    # The handles that can also be dragged along one axis of the world, chosen with its key.
    axis_handles: frozenset = frozenset()
    # The handles Ctrl frees from a symmetry of the guide, with what is said it does while held and
    # once let go: see `drag_free`.
    free_handles: dict = {}
    # The step R turns the guide by while a handle is dragged, as it is said: "" if it cannot.
    key_turn_step = ""
    # The lines a handle changes, by tag, for the handles that do not change all of them.
    handle_lines: dict = {}
    # The lines drawn in a color of their own: their tag, and the setting that holds their color.
    accent_colors: dict = {}
    # The handles that catch on the target object when the guide is set to, see `uses_snap`.
    snap_handles: frozenset = frozenset()
    # The handles that move by steps, with the size of a step as it is said, unless Shift is held.
    snapped_handles: dict = {}
    # The handle the grip recentering the guide sits beside.
    recenter_anchor = "CENTER"

    # What the names written at the guide are called in the sidebar.
    names_title = "Names"

    def colored_parts(self, guide, drawing):
        """The lines of a drawing by color: the parts with a color of their own (`accent_colors`),
        then those left in the color of the guide, as [(drawing, color), ...]."""
        main = tuple(guide.color)
        tags = {}
        for tag, field in self.accent_colors.items():
            color = tuple(getattr(guide, field))
            # A color of the guide is painted with the rest, so that no shadow cuts across it.
            if color != main:
                tags.setdefault(color, set()).add(tag)
        parts = []
        for color, tagged in tags.items():
            accent, drawing = drawing.stressed(frozenset(tagged))
            parts.append((accent, color))
        return [*parts, (drawing, main)]

    def siblings(self):
        """The kinds a guide of this kind can be turned into, itself included."""
        return [
            kind
            for kind in all_kinds()
            if kind.family == self.family and (kind is self or not kind.retired)
        ]

    def default_name(self, axis_label):
        """The name a new guide gets, before it is made unique."""
        return self.label

    def has_parts_field(self, guide):
        """Whether the sidebar asks for a count of parts, for this guide."""
        return self.uses_parts

    def median_settings(self, guide):
        """The choices of medians the sidebar offers for this guide: `MedianSetting`s."""
        return ()

    def has_side_cut(self, guide):
        """Whether the sidebar asks how far its side planes stand, for this guide."""
        return False

    def has_fractions(self, guide):
        """Whether the guide writes a text for each of its parts."""
        return False

    # Where a guide is seen from.
    @abstractmethod
    def sight(self, guide, direction, eye):
        """The `Sight` of a guide from a viewer, None if it is not shown there."""

    # Placing it around a model.
    @abstractmethod
    def frame(self, guide, guides, box):
        """Place a guide around a world-space box, `guides` being all those of the scene."""

    @abstractmethod
    def follow(self, guide, before, after):
        """Move and resize a guide as the box of its object went from `before` to `after`."""

    # Drawing it.
    @abstractmethod
    def drawing(self, guide, sight):
        """The `Drawing` of a guide, nothing if it is not shown."""

    def split_back(self, guide, sight, drawing):
        """A `Drawing` of a guide in two: what is in front, and what is on its far side, hidden by
        the guide itself if it were solid. All of it is in front by default."""
        return drawing, Drawing()

    def fill_triangles(self, guide):
        """The triangles of the plane a guide fills, in world space: none by default. It is painted
        at the back, with the lines there, where the guide is faded."""
        return ()

    @abstractmethod
    def label_fields(self, guide):
        """The guide fields holding its names, in the order they are listed."""

    @abstractmethod
    def label_titles(self, guide):
        """What each of those fields is for, for the placeholder of its text field."""

    @abstractmethod
    def recenter(self, guide, box):
        """Move a guide to the middle of a world-space box, keeping its size."""

    # Moving it by its handles.
    @abstractmethod
    def handles(self, guide, sight):
        """Position of each draggable point of a guide, by key of `handle_help`."""

    @abstractmethod
    def snapshot(self, guide):
        """Everything a drag can change, to measure it from and to cancel it."""

    @abstractmethod
    def restore(self, guide, saved):
        """Put back what `snapshot` returned."""

    @abstractmethod
    def drag_plane(self, guide, sight, anchor):
        """The plane a handle at `anchor` slides in: (point on it, normal)."""

    @abstractmethod
    def drag(self, guide, sight, handle, saved, moved):
        """Apply to a guide the drag of a handle by the world vector `moved`, from `saved`."""

    def drag_free(self, guide, sight, handle, saved, moved):
        """Like `drag`, for a handle of `free_handles` moved free of the symmetry."""
        self.drag(guide, sight, handle, saved, moved)

    def turn(self, guide, sight, saved, start, now, near, fine):
        """For a guide with `key_turn_step`: turn it from `saved` as the mouse goes from `start` to
        `now`, two world points of its plane, by steps unless `fine`. Closer than `near`, a world
        distance, `start` is at its center."""
        return None

    def step_of(self, handle, free=False):
        """The step a handle moves by, as it is said, None without steps."""
        return self.snapped_handles.get(handle)

    def vertical_grips(self, guide, sight):
        """The keys of the handles whose arrows point up and down, as the guide is seen."""
        return self.vertical_handles

    def lines_of(self, handle):
        """The tags of the lines of its drawing that dragging a handle changes, `ALL` if it changes
        them all. The view stresses them while the handle is hovered or dragged."""
        return self.handle_lines.get(handle, frozenset({ALL}))

    def face_view(self, guide, side):
        """Turn a guide just placed to face a view, "FRONT" to "BOTTOM". Nothing by default."""
        return None

    def make_round(self, guide):
        """Give a guide its round shape. Nothing by default."""
        return None

    def make_isosceles(self, guide):
        """Give its two sides the angles of a new guide. Nothing by default."""
        return None

    def snap(self, guide, sight, handle, free=False):
        """Round to its steps what a drag of a stepped handle set, `free` if it was moved with
        `drag_free`. Nothing by default."""
        return None

    # Catching on the other guides.
    def anchors(self, guide, sight):
        """The world points of a guide that the handles of the others catch on. None by default."""
        return ()

    def attract(self, guide, sight, handle, saved, moved, targets, reach, held=None):
        """The move `moved` of a handle, bent so that what it places catches on one of the `targets`
        closer than `reach`, a world distance. `held` is the world axis the move is held to, if any.
        It may change the guide on the way: `drag` is to be called with the result."""
        return moved

    def main_segment(self, guide, sight):
        """Two world points along the way the guide runs, to turn its grips: None if it has none."""
        return None

    def bar_segment(self, guide, sight):
        """Both ends of the bar of a guide, None if it has none."""
        return None


class FlatKind(GuideKind, ABC):
    """A guide lying in a plane facing one of the six views, shown in those it is turned on for."""

    dimension = Dimension.FLAT
    uses_views = True
    uses_anchors = True

    def sight(self, guide, direction, eye):
        side = view.of_guide(guide, direction, eye is not None)
        return Sight(side, direction, eye) if side else None

    def anchors(self, guide, sight):
        # The ends of its straight lines: across a view, each gives a height and a side position.
        segments = self.drawing(guide, sight).segments
        return tuple(point for segment in segments for point in (segment.start, segment.end))

    def placed(self, guide, sight, handle):
        """The points a drag of a handle places, which can catch: that of the handle by default."""
        return (self.handles(guide, sight)[handle],)

    def attract(self, guide, sight, handle, saved, moved, targets, reach, held=None):
        self.drag(guide, sight, handle, saved, moved)
        placed = self.placed(guide, sight, handle)
        bent = list(moved)
        # Each way across the screen catches on its own.
        for index, _sense in geometry.screen_axes(sight.side):
            if held in (None, index):
                bent[index] += geometry.pull(
                    [point[index] for point in placed], [point[index] for point in targets], reach
                )
        return tuple(bent)


class VolumeKind(GuideKind, ABC):
    """A guide placed in space, such as a volume: it looks the same from everywhere, so it is shown
    whenever it is visible, in any view and any projection."""

    dimension = Dimension.VOLUME
    # Seen from everywhere, a volume has no plane of its own to be moved in: it can also be moved
    # along an axis.
    axis_handles = frozenset({"CENTER"})
    uses_back = True

    def sight(self, guide, direction, eye):
        return Sight(None, direction, eye)

    def split_back(self, guide, sight, drawing):
        return drawing.split(lambda point, tag: self.in_front(guide, sight, point, tag))

    @abstractmethod
    def in_front(self, guide, sight, point, tag):
        """Whether a point of the lines with a `tag` is on the side of the volume facing the viewer.
        Everything is when the viewer is inside."""


def register(cls):
    """Add a kind of guide, once. Use as a class decorator."""
    if cls.id in _REGISTRY:
        raise ValueError(f"The kind {cls.id} is already registered")
    _REGISTRY[cls.id] = cls()
    return cls


def all_kinds():
    """Every kind, in the order they were registered."""
    return tuple(_REGISTRY.values())


def get(identifier):
    """The kind with an identifier, as stored in the `kind` of a guide."""
    all_kinds()
    return _REGISTRY[identifier]


def of(guide):
    """The kind of a guide."""
    return get(guide.kind)


def by_dimension():
    """The kinds of each dimension, in order: [(dimension, [kind, ...]), ...]."""
    return [
        (dimension, [kind for kind in all_kinds() if kind.dimension is dimension])
        for dimension in Dimension
    ]


def buttons(dimension):
    """The kinds of a dimension that have a button to add them, in the order of the buttons: that of
    registration, after those that lead."""
    kinds = [kind for kind in all_kinds() if kind.dimension is dimension and kind.addable]
    return sorted(kinds, key=lambda kind: not kind.first_button)


def handle_keys():
    """The key of every handle any kind has, once each."""
    return tuple(dict.fromkeys(key for kind in all_kinds() for key in kind.handle_help))


def describe_handle(key):
    """What dragging a handle does, for its tooltip."""
    return next((kind.handle_help[key] for kind in all_kinds() if key in kind.handle_help), "")


def sight_of_region(guide, region_3d):
    """What a `RegionView3D` sees of a guide, None if it is not shown there."""
    return of(guide).sight(guide, view.direction(region_3d), view.eye(region_3d))
