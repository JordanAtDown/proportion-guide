# SPDX-License-Identifier: GPL-3.0-or-later
"""The sphere, which can be stretched into an ellipsoid. Plain Python: no Blender dependency.

It is a volume, seen alike from every direction. Its shape is either a sphere, with a single
handle that resizes it, or an ellipsoid, with a handle on each of its six sides that stretches its
width, depth or height alone; choosing the sphere makes it round again. Its outline is the exact
curve where the lines of sight touch it; its medians cut it in slices of equal height and its sides
can be cut off.
"""

import math

from ..core.geometry import MARGIN
from ..core.view import Sight
from .base import Curve, Drawing, Text, VolumeKind, register
from .rounds import (
    INNER_LABEL_FIELDS,
    CenteredMixin,
    MedianMixin,
    SidesMixin,
    _basis,
    _dot,
    _level,
    _unit,
    circle,
    screen_basis,
    silhouette,
)
from .sizes import ThreeSizesMixin, diagonal, farthest, per_side

SHAPES = (
    ("SPHERE", "Sphere", "A sphere, resized as a whole by a single handle"),
    ("ELLIPSOID", "Ellipsoid", "A sphere stretched by a handle for each of its dimensions"),
)


# The cosine under which a line seen edge on is still in front, whatever the rounding.
EDGE_ON = 1e-4


def ellipse(center, first, second):
    """The corners of an ellipse in the plane of two vectors, which are its half axes."""
    return circle(center, 1.0, first, second)


def outline(center, half, sight):
    """The curve where the lines of sight touch an ellipsoid, None if the viewer is inside it.

    The ellipsoid is a unit sphere stretched by its half sizes: the lines of sight are brought into
    the space of that sphere, where `silhouette` gives a circle, and the circle is stretched back.
    """
    stretch = [1.0 / size for size in half]
    direction = tuple(d * k for d, k in zip(sight.direction, stretch, strict=True))
    eye = None
    if sight.eye is not None:
        eye = tuple((e - c) * k for e, c, k in zip(sight.eye, center, stretch, strict=True))
    found = silhouette((0.0, 0.0, 0.0), 1.0, Sight(None, direction, eye))
    if found is None:
        return None
    middle, radius, normal = found
    first, second = _basis(normal)
    points = tuple(
        tuple(c + size * p for c, size, p in zip(center, half, point, strict=True))
        for point in circle(middle, radius, first, second).points
    )
    return Curve(points, closed=True)


@register
class Sphere(MedianMixin, SidesMixin, ThreeSizesMixin, CenteredMixin, VolumeKind):
    """A sphere, stretched into an ellipsoid by its handles, cut into slices by its medians and
    with its sides cut off by planes."""

    id = "SPHERE"
    label = "Sphere"
    description = (
        "A sphere around the model, seen alike from every direction, which can be stretched"
    )
    family = "sphere"
    back_sign = "ball"
    uses_shape = True
    accent_colors = {"side": "side_color"}
    # The width and the depth are the ring and the outline, which pass through their handles; the
    # slices only grow with them. Raising the height changes everything but the widest ring.
    handle_lines = per_side(
        {
            "WIDTH": frozenset({"ring", "outline"}),
            "DEPTH": frozenset({"ring", "outline"}),
            "HEIGHT": frozenset({"outline", "meridian", "cut", "side"}),
        }
    )

    def _fit(self, guide, low, high):
        # Round, whatever the proportions of the object: stretching it is up to the user.
        size = max(b - a for a, b in zip(low, high, strict=True)) / 2 * (1 + MARGIN)
        guide.half_size = [size, size, size]

    def _scale(self, guide, scales):
        if guide.shape == "SPHERE":
            # A sphere stays round, however its object is resized.
            mean = sum(scale or 1.0 for scale in scales) / len(scales)
            scales = (mean,) * len(scales)
        super()._scale(guide, scales)

    def make_round(self, guide):
        guide.half_size = [sum(guide.half_size) / 3] * 3

    def drawing(self, guide, sight):
        center, half = tuple(guide.center), tuple(guide.half_size)
        right, up = screen_basis(sight.direction)
        curves, texts = [], []
        seen = outline(center, half, sight)
        if seen:
            curves.append(seen._replace(tag="outline"))
        # The meridian that opens most towards the viewer.
        across = 0 if abs(sight.direction[0]) >= abs(sight.direction[1]) else 1
        first = tuple(half[1 - across] if i == 1 - across else 0.0 for i in range(3))
        curves.append(ellipse(center, first, (0.0, 0.0, half[2]))._replace(tag="meridian"))
        count = self.slice_count(guide)
        if not count:
            ring = ellipse(center, (half[0], 0.0, 0.0), (0.0, half[1], 0.0))
            curves.append(ring._replace(tag="ring"))
        along = _level(right)
        for index, field in zip(range(1, count), INNER_LABEL_FIELDS, strict=False):
            height = 2 * index / count - 1
            level = (center[0], center[1], center[2] + half[2] * height)
            shrink = math.sqrt(1 - height**2)
            reach = (half[0] * shrink, half[1] * shrink)
            cut = ellipse(level, (reach[0], 0.0, 0.0), (0.0, reach[1], 0.0))
            curves.append(cut._replace(tag="cut"))
            if getattr(guide, field):
                # The point of the cut furthest to the right as seen from the viewer.
                gap = math.hypot(reach[0] * along[0], reach[1] * along[1])
                end = (
                    level[0] + reach[0] ** 2 * along[0] / gap,
                    level[1] + reach[1] ** 2 * along[1] / gap,
                    level[2],
                )
                texts.append(Text(getattr(guide, field), True, end, level))
        curves += [side._replace(tag="side") for side in self.side_curves(guide, center, half)]
        if guide.label_start and seen:
            texts.append(Text(guide.label_start, True, farthest(seen.points, up), center))
        return Drawing((), tuple(curves), tuple(texts))

    def in_front(self, guide, sight, point, tag):
        if tag == "outline":
            return True
        center, half = tuple(guide.center), tuple(guide.half_size)
        if sight.eye is None:
            towards = sight.direction
        else:
            gap = ((e - c) / h for e, c, h in zip(sight.eye, center, half, strict=True))
            if sum(g * g for g in gap) <= 1:  # the viewer is inside
                return True
            towards = tuple(e - p for e, p in zip(sight.eye, point, strict=True))
        # The way out of the ellipsoid at this point: towards the viewer on the near side.
        normal = tuple((p - c) / h**2 for p, c, h in zip(point, center, half, strict=True))
        return _dot(_unit(normal), _unit(towards)) > -EDGE_ON

    def size_anchor(self, guide, sight):
        seen = outline(tuple(guide.center), tuple(guide.half_size), sight)
        return farthest(seen.points, diagonal(sight)) if seen else None

    def handles(self, guide, sight):
        found = super().handles(guide, sight)
        if guide.shape == "SPHERE":
            # A sphere is only moved and resized as a whole.
            found = {key: found[key] for key in ("CENTER", "SIZE") if key in found}
        return found
