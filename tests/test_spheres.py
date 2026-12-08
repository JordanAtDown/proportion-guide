import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide import kinds  # noqa: E402
from proportion_guide.core.view import Sight  # noqa: E402
from proportion_guide.kinds import rounds, spheres  # noqa: E402

CENTER = (1.0, 2.0, 3.0)
HALF = (4.0, 2.0, 3.0)
FRONT = Sight(None, (0, -1, 0), None)
RIGHT = Sight(None, (1, 0, 0), None)


def guide(**values):
    defaults = dict(
        kind="SPHERE",
        visible=True,
        center=list(CENTER),
        half_size=list(HALF),
        shape="ELLIPSOID",
        box_min=[0.0, 0.0, 0.0],
        box_max=[0.0, 0.0, 0.0],
        parts=4,
        median="NONE",
        sides="NONE",
        side_cut=0.75,
        label_first="",
        label_second="",
        label_third="",
        label_fourth="",
        label_fifth="",
        label_start="",
    )
    return SimpleNamespace(**(defaults | values))


def on_ellipsoid(point):
    """How far a point is from the surface of the ellipsoid, as a gap to 1."""
    return math.sqrt(sum(((p - c) / h) ** 2 for p, c, h in zip(point, CENTER, HALF, strict=True)))


class SphereTest(unittest.TestCase):
    kind = kinds.get("SPHERE")

    def drawn(self, sight=FRONT, **values):
        return self.kind.drawing(guide(**values), sight)

    def test_it_is_a_volume_with_medians_and_sides_alone_in_its_family(self):
        self.assertTrue(self.kind.uses_median and self.kind.uses_sides)
        self.assertFalse(self.kind.uses_views)
        self.assertEqual(self.kind.siblings(), [self.kind])
        self.assertEqual(self.kind.axis_handles, {"CENTER"})

    def test_it_is_shown_from_everywhere(self):
        for direction in ((0, -1, 0), (0.3, 0.5, -0.8), (0, 0, 1)):
            sight = self.kind.sight(guide(), direction, None)
            self.assertEqual((sight.side, sight.direction), (None, direction))

    def test_seen_straight_its_outline_is_its_section_across_the_view(self):
        seen = self.drawn().curves[0]
        self.assertTrue(seen.closed)
        for point in seen.points:
            self.assertAlmostEqual(point[1], CENTER[1])  # in the plane across the view
            self.assertAlmostEqual(on_ellipsoid(point), 1.0)
        self.assertAlmostEqual(max(p[0] for p in seen.points), CENTER[0] + HALF[0])
        self.assertAlmostEqual(max(p[2] for p in seen.points), CENTER[2] + HALF[2])
        # From the side it is the other way round.
        side = self.drawn(RIGHT).curves[0]
        self.assertAlmostEqual(max(p[1] for p in side.points), CENTER[1] + HALF[1])

    def test_seen_from_near_its_outline_touches_it(self):
        eye = (6.0, -9.0, 5.0)
        seen = self.drawn(Sight(None, (0, -1, 0), eye)).curves[0]
        for point in seen.points:
            self.assertAlmostEqual(on_ellipsoid(point), 1.0)
            # The line of sight is tangent there: square to the normal of the surface.
            normal = [(p - c) / h**2 for p, c, h in zip(point, CENTER, HALF, strict=True)]
            to_eye = [e - p for e, p in zip(eye, point, strict=True)]
            self.assertAlmostEqual(sum(n * t for n, t in zip(normal, to_eye, strict=True)), 0.0)

    def test_the_viewer_inside_sees_no_outline(self):
        self.assertIsNone(spheres.outline(CENTER, HALF, Sight(None, (0, -1, 0), (2.0, 2.5, 3.0))))
        sight = Sight(None, (0, -1, 0), (2.0, 2.5, 3.0))
        self.assertEqual(len(self.drawn(sight).curves), 2)  # the meridian and the equator

    def test_it_draws_an_outline_a_meridian_and_an_equator(self):
        outline, meridian, equator = self.drawn().curves
        self.assertEqual({round(p[2], 9) for p in equator.points}, {CENTER[2]})
        self.assertAlmostEqual(max(p[0] for p in equator.points), CENTER[0] + HALF[0])
        self.assertAlmostEqual(max(p[1] for p in equator.points), CENTER[1] + HALF[1])
        for point in meridian.points + equator.points:
            self.assertAlmostEqual(on_ellipsoid(point), 1.0)
        self.assertAlmostEqual(max(p[2] for p in meridian.points), CENTER[2] + HALF[2])

    def test_the_medians_cut_it_in_slices_of_equal_height(self):
        for median, count in (("HALF", 2), ("THIRDS", 3), ("CUSTOM", 5)):
            with self.subTest(median=median):
                _outline, _meridian, *cuts = self.drawn(median=median, parts=5).curves
                heights = [round(cut.points[0][2], 9) for cut in cuts]
                wanted = [
                    round(CENTER[2] + HALF[2] * (2 * i / count - 1), 9) for i in range(1, count)
                ]
                self.assertEqual(heights, wanted)
                for cut in cuts:
                    for point in cut.points:
                        self.assertAlmostEqual(on_ellipsoid(point), 1.0)

    def test_each_median_has_a_name_at_its_right_end(self):
        drawing = self.drawn(median="HALF", label_first="Brow")
        (text,) = drawing.texts
        # From the front the right of the screen is +X: the end of the cut is its widest point.
        self.assertEqual(text.text, "Brow")
        self.assertAlmostEqual(text.anchor[0], CENTER[0] + HALF[0])
        self.assertAlmostEqual(text.anchor[1], CENTER[1])
        self.assertEqual(text.other, (CENTER[0], CENTER[1], CENTER[2]))
        # Seen from the side it is the end along Y.
        (text,) = self.drawn(Sight(None, (-1, 0, 0), None), median="HALF", label_first="Brow").texts
        self.assertAlmostEqual(abs(text.anchor[1] - CENTER[1]), HALF[1])

    def test_a_name_far_from_the_axes_stays_on_the_cut(self):
        sight = Sight(None, (-0.6, -0.8, 0.0), None)
        (text,) = self.drawn(sight, median="THIRDS", label_first="Low", label_second="").texts
        self.assertAlmostEqual(on_ellipsoid(text.anchor), 1.0)
        self.assertAlmostEqual(text.anchor[2], CENTER[2] - HALF[2] / 3)

    def test_the_name_of_the_guide_is_written_above_its_outline(self):
        (text,) = self.drawn(label_start="Skull").texts
        self.assertAlmostEqual(text.anchor[2], CENTER[2] + HALF[2])
        self.assertEqual(text.other, CENTER)

    def test_the_sides_are_cut_off_by_planes_at_the_ends_of_the_width(self):
        drawing = self.drawn(sides="LOOMIS", side_cut=0.5)
        self.assertEqual(len(drawing.curves), 5)
        west, east = drawing.curves[-2:]
        for cut, plane in ((west, CENTER[0] - 2.0), (east, CENTER[0] + 2.0)):
            self.assertEqual({round(p[0], 9) for p in cut.points}, {round(plane, 9)})
            for point in cut.points:
                self.assertAlmostEqual(on_ellipsoid(point), 1.0)

    def test_its_handles_are_those_of_a_box(self):
        handles = self.kind.handles(guide(), Sight(None, (-0.5, -1, -0.3), None))
        self.assertEqual(handles["WIDTH"], (5.0, 2.0, 3.0))
        self.assertEqual(handles["DEPTH"], (1.0, 4.0, 3.0))
        self.assertEqual(handles["HEIGHT"], (1.0, 2.0, 6.0))
        # In front the depth is along the line of sight: its handle would be on the center.
        self.assertEqual(handles["WIDTH_LOW"], (-3.0, 2.0, 3.0))
        self.assertEqual(
            set(self.kind.handles(guide(), FRONT)),
            {"CENTER", "WIDTH", "WIDTH_LOW", "HEIGHT", "HEIGHT_LOW", "SIZE"},
        )

    def test_a_handle_changes_only_its_dimension_and_the_drag_can_be_cancelled(self):
        target = guide()
        saved = self.kind.snapshot(target)
        self.kind.drag(target, FRONT, "DEPTH", saved, (3.0, 0.5, 9.0))
        self.assertEqual(target.half_size, [4.0, 2.5, 3.0])
        self.kind.drag(target, FRONT, "CENTER", saved, (1.0, 0.0, -1.0))
        self.assertEqual((target.center, target.half_size), ([2.0, 2.0, 2.0], [4.0, 2.0, 3.0]))
        self.kind.restore(target, saved)
        self.assertEqual(self.kind.snapshot(target), saved)

    def test_it_starts_round_and_is_recentered_and_followed_like_a_cube(self):
        target = guide()
        self.kind.frame(target, [], ((-1.0, -2.0, 0.0), (1.0, 2.0, 10.0)))
        self.assertEqual(target.center, [0.0, 0.0, 5.0])
        # Whatever the proportions of its box, it is a sphere: its largest side, with the margin.
        for size in target.half_size:
            self.assertAlmostEqual(size, 5.0 * 1.1)
        self.kind.recenter(target, ((9.0, 9.0, 9.0), (11.0, 11.0, 13.0)))
        self.assertEqual(target.center, [10.0, 10.0, 11.0])
        self.assertAlmostEqual(target.half_size[0], 5.5)

    def test_a_flat_box_gets_a_default_size(self):
        target = guide()
        self.kind.frame(target, [], ((0.0, 0.0, 5.0), (1.0, 1.0, 5.0)))
        self.assertAlmostEqual(target.center[2], 5.0)
        self.assertAlmostEqual(target.half_size[0], 0.5 * 1.1)

    def test_it_follows_its_object_dimension_by_dimension(self):
        target = guide(
            center=[0.0, 0.0, 1.0],
            half_size=[1.0, 1.0, 1.0],
            box_min=[-1.0, -1.0, 0.0],
            box_max=[1.0, 1.0, 2.0],
        )
        before = (-1.0, -1.0, 0.0), (1.0, 1.0, 2.0)
        # Twice as wide, three times as deep, as high, and moved 10 along X.
        self.kind.follow(target, before, ((9.0, -3.0, 0.0), (13.0, 3.0, 2.0)))
        self.assertEqual(target.center, [11.0, 0.0, 1.0])
        self.assertEqual(target.half_size, [2.0, 3.0, 1.0])

    def test_a_stretched_sphere_can_be_made_round(self):
        target = guide(half_size=[4.0, 2.0, 3.0])
        self.kind.make_round(target)
        self.assertEqual(target.half_size, [3.0, 3.0, 3.0])

    def test_as_a_sphere_it_has_a_single_size_handle_on_the_outline_up_and_to_the_right(self):
        target = guide(shape="SPHERE", half_size=[2.0, 2.0, 2.0])
        handles = self.kind.handles(target, FRONT)
        self.assertEqual(set(handles), {"CENTER", "SIZE"})
        reach = 2.0 * math.sqrt(0.5)
        for a, b in zip(handles["SIZE"], (CENTER[0] + reach, 2.0, CENTER[2] + reach), strict=True):
            self.assertAlmostEqual(a, b)
        # In perspective it stays on the outline, which is on the sphere.
        eye = (1.0, -8.0, 3.0)
        near = self.kind.handles(target, Sight(None, (0, -1, 0), eye))["SIZE"]
        self.assertAlmostEqual(math.dist(near, CENTER), 2.0)
        # From inside there is no outline to grab.
        inside = Sight(None, (0, -1, 0), (1.0, 2.5, 3.0))
        self.assertEqual(set(self.kind.handles(target, inside)), {"CENTER"})
        # It is round whatever the way its object is resized.
        resized = guide(
            shape="SPHERE", half_size=[1.0, 1.0, 1.0], box_min=[0, 0, 0], box_max=[1, 1, 1]
        )
        before, after = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0)), ((0.0, 0.0, 0.0), (2.0, 4.0, 3.0))
        self.kind.follow(resized, before, after)
        self.assertEqual(len(set(resized.half_size)), 1)
        self.assertAlmostEqual(resized.half_size[0], 3.0)

    def test_dragging_the_size_handle_scales_all_three_sizes_together(self):
        target = guide()
        saved = self.kind.snapshot(target)
        anchor = self.kind.handles(target, FRONT)["SIZE"]
        gap = math.dist(anchor, CENTER)
        self.kind.drag(target, FRONT, "SIZE", saved, (0.0, 0.0, 0.0))
        self.assertEqual(target.half_size, [4.0, 2.0, 3.0])
        # Twice as far from the center, in the plane facing the view.
        away = tuple(a - c for a, c in zip(anchor, CENTER, strict=True))
        self.kind.drag(target, FRONT, "SIZE", saved, away)
        for size, was in zip(target.half_size, HALF, strict=True):
            self.assertAlmostEqual(size, was * 2.0)
        # Measured from where it started, and it cannot go through the center.
        self.kind.drag(target, FRONT, "SIZE", saved, tuple(-a for a in away))
        self.assertAlmostEqual(min(target.half_size), rounds.MIN_RADIUS)
        self.kind.restore(target, saved)
        self.assertEqual(target.half_size, [4.0, 2.0, 3.0])
        self.assertGreater(gap, 0.0)

    def test_it_is_dragged_in_the_plane_of_the_view(self):
        target = guide()
        _point, normal = self.kind.drag_plane(target, FRONT, (2.0, 2.0, 3.0))
        self.assertEqual(normal, (0.0, -1.0, 0.0))

    def test_the_names_are_listed_from_the_top_with_the_name_of_the_sphere_last(self):
        self.assertEqual(
            (self.kind.label_fields(guide()), self.kind.label_titles(guide())),
            (("label_start",), ("Name",)),
        )
        half = guide(median="HALF")
        self.assertEqual(self.kind.label_fields(half), ("label_first", "label_start"))
        self.assertEqual(self.kind.label_titles(half), ("Median", "Name"))
        self.assertEqual(self.kind.label_titles(guide(median="THIRDS")), ("1/3", "2/3", "Name"))
        self.assertEqual(self.kind.slice_count(guide(median="CUSTOM", parts=5)), 5)
        self.assertTrue(self.kind.has_parts_field(guide(median="CUSTOM")))
        self.assertFalse(self.kind.has_parts_field(guide(median="HALF")))

    def test_a_round_sphere_draws_the_circles_of_a_sphere(self):
        target = guide(half_size=[2.0, 2.0, 2.0])
        outline, meridian, equator = self.kind.drawing(target, FRONT).curves
        self.assertAlmostEqual(max(p[2] for p in outline.points), 3.0 + 2.0)
        self.assertAlmostEqual(max(p[2] for p in meridian.points), 3.0 + 2.0)
        self.assertEqual({round(p[2], 9) for p in equator.points}, {3.0})
        for point in outline.points + meridian.points + equator.points:
            self.assertAlmostEqual(math.dist(point, CENTER), 2.0)

    # The lines a handle changes are stressed in the view.

    def test_the_lines_are_tagged(self):
        tags = [curve.tag for curve in self.drawn(median="THIRDS", sides="LOOMIS").curves]
        self.assertEqual(tags, ["outline", "meridian", "cut", "cut", "side", "side"])
        tags = [curve.tag for curve in self.drawn().curves]
        self.assertEqual(tags, ["outline", "meridian", "ring"])

    def test_the_cuts_of_the_sides_have_a_color_of_their_own(self):
        self.assertEqual(self.kind.accent_colors, {"side": "side_color"})
        drawing = self.drawn(median="HALF", sides="LOOMIS")
        sides, rest = drawing.stressed(frozenset({"side"}))
        self.assertEqual([curve.tag for curve in sides.curves], ["side", "side"])
        self.assertEqual([curve.tag for curve in rest.curves], ["outline", "meridian", "cut"])

    def test_the_width_and_the_depth_stress_the_ring_and_the_outline(self):
        drawing = self.drawn()
        for handle in ("WIDTH", "WIDTH_LOW", "DEPTH", "DEPTH_LOW"):
            linked, _others = drawing.stressed(self.kind.lines_of(handle))
            self.assertEqual([curve.tag for curve in linked.curves], ["outline", "ring"])
        for handle in ("SIZE", "CENTER"):
            self.assertEqual(self.kind.lines_of(handle), {"*"})

    def test_the_height_stresses_everything_but_the_ring(self):
        drawing = self.drawn(median="HALF", sides="LOOMIS")
        linked, others = drawing.stressed(self.kind.lines_of("HEIGHT"))
        self.assertEqual(len(linked.curves), len(drawing.curves))
        self.assertEqual(others.curves, ())
        drawing = self.drawn()
        linked, others = drawing.stressed(self.kind.lines_of("HEIGHT"))
        self.assertEqual([curve.tag for curve in others.curves], ["ring"])

    def split(self, sight, **values):
        ball = guide(**values)
        return self.kind.split_back(ball, sight, self.kind.drawing(ball, sight))

    def tags(self, drawing):
        return {curve.tag for curve in drawing.curves}

    def test_seen_straight_the_far_half_of_the_ring_is_at_the_back(self):
        front, back = self.split(FRONT)
        # The outline and the meridian, which is edge on there, stay in front.
        self.assertEqual(self.tags(back), {"ring"})
        self.assertEqual(self.tags(front), {"outline", "meridian", "ring"})
        self.assertEqual(len(back.curves), rounds.STEPS // 2)
        for curve in back.curves:  # away from a viewer standing towards -Y
            self.assertGreater(sum(point[1] for point in curve.points) / 2, CENTER[1])

    def test_seen_askew_every_line_but_the_outline_goes_round_the_back(self):
        sight = Sight(None, (1, -1, 1), None)
        front, back = self.split(sight, median="HALF", sides="LOOMIS")
        self.assertEqual(self.tags(back), {"meridian", "cut", "side"})
        self.assertEqual(self.tags(front), {"outline", "meridian", "cut", "side"})
        drawn = self.drawn(sight, median="HALF", sides="LOOMIS")
        self.assertEqual(len(front.curves) + len(back.curves), len(drawn.curves) * rounds.STEPS)

    def test_in_perspective_what_lies_just_behind_the_outline_is_at_the_back(self):
        eye = (CENTER[0], CENTER[1] - 20.0, CENTER[2])
        front, back = self.split(Sight(None, (0, -1, 0), eye))
        self.assertNotIn("meridian", self.tags(front))
        self.assertIn("meridian", self.tags(back))
        self.assertIn("outline", self.tags(front))

    def test_from_inside_everything_is_in_front(self):
        _front, back = self.split(Sight(None, (0, -1, 0), CENTER), median="HALF")
        self.assertEqual(back.curves, ())


if __name__ == "__main__":
    unittest.main()
