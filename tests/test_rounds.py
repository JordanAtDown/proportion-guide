import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide import kinds  # noqa: E402
from proportion_guide.core.view import Sight  # noqa: E402
from proportion_guide.kinds import rounds  # noqa: E402


def guide(**values):
    defaults = dict(
        kind="CIRCLE",
        axis="HEIGHT",
        visible=True,
        show_front=True,
        show_back=True,
        show_right=True,
        show_left=True,
        show_top=True,
        show_bottom=True,
        free_view=False,
        free_distance=0.0,
        free_angle=math.radians(30),
        box_min=(0.0, 0.0, 0.0),
        box_max=(0.0, 0.0, 0.0),
        center=[1.0, 2.0, 3.0],
        radius=2.0,
        radius_up=1.5,
        angle=0.0,
        line_count=1,
        cross_line_count=2,
        locked=True,
        parts=4,
        rings=1,
        median="NONE",
        sides="NONE",
        side_cut=0.75,
        inner="NONE",
        label_first="",
        label_second="",
        label_third="",
        label_fourth="",
        label_fifth="",
        label_start="Skull",
    )
    return SimpleNamespace(**(defaults | values))


def distance(first, second):
    return math.dist(first, second)


class CircleTest(unittest.TestCase):
    kind = kinds.get("CIRCLE")

    def curves(self, view, **values):
        target = guide(**values)
        return self.kind.drawing(target, Sight(view, (0, 0, 1), None)).curves

    def test_it_lies_in_the_plane_facing_each_view(self):
        for view, axis, depth in (("FRONT", 1, 2.0), ("RIGHT", 0, 1.0), ("TOP", 2, 3.0)):
            with self.subTest(view=view):
                (curve,) = self.curves(view)
                self.assertTrue(curve.closed)
                self.assertEqual({round(point[axis], 9) for point in curve.points}, {depth})
                for point in curve.points:
                    self.assertAlmostEqual(distance(point, (1.0, 2.0, 3.0)), 2.0)

    def test_each_ring_is_a_step_of_the_radius(self):
        curves = self.curves("FRONT", rings=4)
        found = [
            max(distance(point, (1.0, 2.0, 3.0)) for point in curve.points) for curve in curves
        ]
        for radius, wanted in zip(found, (0.5, 1.0, 1.5, 2.0), strict=True):
            self.assertAlmostEqual(radius, wanted)

    def test_a_persisting_circle_stands_in_front_of_the_model(self):
        model = {"box_min": (-1.0, -1.0, 0.0), "box_max": (1.0, 3.0, 4.0)}
        (front,) = self.curves("FRONT", free_view=True, free_distance=0.5, **model)
        self.assertEqual({round(point[1], 9) for point in front.points}, {-1.5})
        (back,) = self.curves("BACK", free_view=True, free_distance=0.5, **model)
        self.assertEqual({round(point[1], 9) for point in back.points}, {3.5})

    def test_the_name_is_written_above_the_circle(self):
        drawing = self.kind.drawing(guide(), Sight("FRONT", (0, -1, 0), None))
        (text,) = drawing.texts
        self.assertEqual((text.text, text.is_name), ("Skull", True))
        self.assertEqual((text.anchor, text.other), ((1.0, 2.0, 5.0), (1.0, 2.0, 3.0)))
        self.assertEqual(
            self.kind.drawing(guide(label_start=""), Sight("FRONT", (0, -1, 0), None)).texts, ()
        )

    def test_its_radius_is_on_the_right_of_every_view(self):
        for view, wanted in (("FRONT", (3.0, 2.0, 3.0)), ("BACK", (-1.0, 2.0, 3.0))):
            handles = self.kind.handles(guide(), Sight(view, (0, 0, 1), None))
            self.assertEqual(handles["CENTER"], (1.0, 2.0, 3.0))
            self.assertEqual(handles["RADIUS"], wanted)

    def test_it_is_dragged_in_its_plane_and_the_drag_can_be_cancelled(self):
        target, sight = guide(), Sight("FRONT", (0, -1, 0), None)
        saved = self.kind.snapshot(target)
        self.kind.drag(target, sight, "CENTER", saved, (1.0, 5.0, 2.0))
        self.assertEqual(target.center, [2.0, 2.0, 5.0])
        self.kind.drag(target, sight, "RADIUS", saved, (1.0, 5.0, 0.0))
        self.assertAlmostEqual(target.radius, 3.0)
        self.assertEqual(target.center, [1.0, 2.0, 3.0])
        self.kind.drag(target, sight, "RADIUS", saved, (-2.0, 0.0, 0.0))  # onto the center
        self.assertEqual(target.radius, rounds.MIN_RADIUS)
        self.kind.restore(target, saved)
        self.assertEqual(self.kind.snapshot(target), saved)

    def test_the_plane_of_a_drag_faces_the_view(self):
        _point, normal = self.kind.drag_plane(guide(), Sight("RIGHT", (1, 0, 0), None), (0, 0, 0))
        self.assertEqual(normal, (1.0, 0.0, 0.0))

    def test_it_is_shown_in_the_views_it_is_turned_on_for(self):
        direction = (0, -1, 0)
        self.assertEqual(self.kind.sight(guide(), direction, None).side, "FRONT")
        self.assertIsNone(self.kind.sight(guide(show_front=False), direction, None))
        self.assertIsNone(self.kind.sight(guide(visible=False), direction, None))
        # Fixed in a perspective view: it only shows looking straight, in an orthographic one.
        self.assertIsNone(self.kind.sight(guide(), direction, (0, -9, 0)))
        self.assertEqual(
            self.kind.sight(guide(free_view=True), direction, (0, -9, 0)).side, "FRONT"
        )


class CircleLinesTest(unittest.TestCase):
    kind = kinds.get("CIRCLE")

    def drawing(self, inner, **values):
        target = guide(inner=inner, **values)
        return self.kind.drawing(target, Sight("FRONT", (0, -1, 0), None))

    def test_a_plain_circle_has_no_line(self):
        self.assertEqual(self.drawing("NONE").segments, ())

    def test_a_half_has_the_line_across_the_middle(self):
        (line,) = self.drawing("HALF").segments
        self.assertEqual((line.start, line.end), ((-1.0, 2.0, 3.0), (3.0, 2.0, 3.0)))

    def test_thirds_cut_the_disc_in_bands_of_equal_height(self):
        low, high = self.drawing("THIRDS").segments
        self.assertAlmostEqual(low.start[2], 3.0 - 2.0 / 3)
        self.assertAlmostEqual(high.start[2], 3.0 + 2.0 / 3)
        # Chords: shorter than the diameter, and ending on the circle.
        half = math.sqrt(2.0**2 - (2.0 / 3) ** 2)
        self.assertAlmostEqual(high.end[0] - high.start[0], 2 * half)
        self.assertAlmostEqual(distance(high.end, (1.0, 2.0, 3.0)), 2.0)

    def test_a_cross_has_two_diameters(self):
        across, up = self.drawing("CROSS").segments
        self.assertEqual((across.start, across.end), ((-1.0, 2.0, 3.0), (3.0, 2.0, 3.0)))
        self.assertEqual((up.start, up.end), ((1.0, 2.0, 1.0), (1.0, 2.0, 5.0)))

    def test_the_lines_stay_horizontal_seen_from_the_back(self):
        drawing = self.kind.drawing(guide(inner="HALF"), Sight("BACK", (0, 1, 0), None))
        (line,) = drawing.segments
        self.assertEqual({line.start[2], line.end[2]}, {3.0})

    def test_rings_apply_with_lines_inside_too(self):
        self.assertEqual(len(self.drawing("CROSS", rings=3).curves), 3)


class CrossTest(unittest.TestCase):
    kind = kinds.get("CROSS")
    sight = Sight("FRONT", (0, -1, 0), None)

    def test_it_is_two_lines_across_and_up_the_screen(self):
        # As crosses of older files were drawn: they have no angle, nor a count of segments.
        across, up = self.kind.drawing(guide(kind="CROSS"), self.sight).segments
        self.assert_points((across.start, across.end), ((-1.0, 2.0, 3.0), (3.0, 2.0, 3.0)))
        self.assert_points((up.start, up.end), ((1.0, 2.0, 1.5), (1.0, 2.0, 4.5)))

    def assert_points(self, found, wanted):
        for point, other in zip(found, wanted, strict=True):
            for value, expected in zip(point, other, strict=True):
                self.assertAlmostEqual(value, expected)

    def test_it_is_shown_in_the_views_it_is_turned_on_for(self):
        self.assertEqual(self.kind.sight(guide(kind="CROSS"), (0, -1, 0), None).side, "FRONT")
        self.assertIsNone(self.kind.sight(guide(show_front=False), (0, -1, 0), None))

    def test_each_arm_has_its_own_grip_and_length(self):
        target = guide(kind="CROSS")
        handles = self.kind.handles(target, self.sight)
        self.assert_points((handles["TILT"], handles["TOP"]), ((3.0, 2.0, 3.0), (1.0, 2.0, 4.5)))
        saved = self.kind.snapshot(target)
        self.kind.drag(target, self.sight, "TILT", saved, (1.0, 7.0, 0.0))
        self.assertEqual((target.radius, target.radius_up, target.angle), (3.0, 2.25, 0.0))
        self.kind.drag(target, self.sight, "TOP", saved, (1.0, 7.0, 4.0))
        self.assertEqual(target.radius, 2.0)
        self.assertAlmostEqual(target.radius_up, 5.5)
        self.kind.drag(target, self.sight, "TOP", saved, (0.0, 0.0, -9.0))
        self.assertEqual(target.radius_up, rounds.MIN_RADIUS)
        self.kind.restore(target, saved)
        self.assertEqual(self.kind.snapshot(target), saved)

    def test_an_arm_seen_from_the_back_grows_towards_the_right_of_the_screen(self):
        target = guide(kind="CROSS")
        back = Sight("BACK", (0, 1, 0), None)
        self.assert_points((self.kind.handles(target, back)["TILT"],), ((-1.0, 2.0, 3.0),))
        self.kind.drag(target, back, "TILT", self.kind.snapshot(target), (-1.0, 0.0, 0.0))
        self.assertEqual((target.radius, target.angle), (3.0, 0.0))

    def test_it_is_framed_with_equal_arms(self):
        target = guide(kind="CROSS")
        self.kind.frame(target, [], ((-1.0, -2.0, 0.0), (1.0, 2.0, 10.0)))
        self.assertEqual((target.radius, target.radius_up), (5.5, 5.5))
        self.assertEqual(target.center, [0.0, 0.0, 5.0])


class RecenterTest(unittest.TestCase):
    BOX = ((0.0, 0.0, 0.0), (2.0, 4.0, 10.0))

    def test_round_guides_go_to_the_middle_of_the_box_and_keep_their_size(self):
        for kind in ("CIRCLE", "CROSS"):
            with self.subTest(kind=kind):
                target = guide(kind=kind)
                kinds.get(kind).recenter(target, self.BOX)
                self.assertEqual(target.center, [1.0, 2.0, 5.0])
                self.assertEqual((target.radius, target.radius_up), (2.0, 1.5))

    def test_a_flat_box_gets_a_default_thickness(self):
        target = guide()
        kinds.get("CIRCLE").recenter(target, ((0.0, 0.0, 5.0), (2.0, 2.0, 5.0)))
        self.assertEqual(target.center, [1.0, 1.0, 5.0])


class SilhouetteTest(unittest.TestCase):
    """The curve where the lines of sight touch a sphere."""

    def test_the_outline_seen_straight_is_a_great_circle(self):
        sight = Sight(None, (0, -1, 0), None)
        center, radius, normal = rounds.silhouette((1.0, 2.0, 3.0), 2.0, sight)
        self.assertEqual((center, radius, normal), ((1.0, 2.0, 3.0), 2.0, (0.0, -1.0, 0.0)))

    def test_the_outline_seen_from_near_touches_the_sphere(self):
        eye = (1.0, -8.0, 3.0)
        sight = Sight(None, (0, -1, 0), eye)
        center, radius, normal = rounds.silhouette((1.0, 2.0, 3.0), 2.0, sight)
        self.assertLess(radius, 2.0)
        self.assertLess(center[1], 2.0)  # towards the viewer
        first, second = rounds._basis(normal)
        for point in rounds.circle(center, radius, first, second).points:
            # On the sphere, and the line of sight there is tangent: it is square to the radius.
            self.assertAlmostEqual(distance(point, (1.0, 2.0, 3.0)), 2.0)
            to_center = [c - p for c, p in zip((1.0, 2.0, 3.0), point, strict=True)]
            to_eye = [e - p for e, p in zip(eye, point, strict=True)]
            self.assertAlmostEqual(sum(a * b for a, b in zip(to_center, to_eye, strict=True)), 0.0)

    def test_there_is_no_outline_from_inside(self):
        sight = Sight(None, (0, -1, 0), (1.0, 2.5, 3.0))
        self.assertIsNone(rounds.silhouette((1.0, 2.0, 3.0), 2.0, sight))


class SideCutsTest(unittest.TestCase):
    def test_the_sections_of_an_ellipsoid_are_ellipses(self):
        west, east = rounds.side_cuts((0.0, 0.0, 0.0), (4.0, 2.0, 1.0), 0.5)
        shrink = math.sqrt(1 - 0.25)
        for cut, plane in ((west, -2.0), (east, 2.0)):
            self.assertEqual({round(point[0], 9) for point in cut.points}, {plane})
            self.assertAlmostEqual(max(point[1] for point in cut.points), 2.0 * shrink)
            self.assertAlmostEqual(max(point[2] for point in cut.points), 1.0 * shrink)

    def test_the_sides_are_left_round_by_default(self):
        class Side(rounds.SidesMixin):
            pass

        self.assertEqual(Side().side_curves(guide(sides="NONE"), (0.0, 0.0, 0.0), (1.0,) * 3), [])
        self.assertFalse(Side().has_side_cut(guide(sides="NONE")))
        self.assertTrue(Side().has_side_cut(guide(sides="LOOMIS")))


class PlacementTest(unittest.TestCase):
    def test_a_round_guide_frames_the_box_with_a_margin(self):
        target = guide()
        kinds.get("CIRCLE").frame(target, [], ((-1.0, -2.0, 0.0), (1.0, 2.0, 10.0)))
        self.assertEqual(target.center, [0.0, 0.0, 5.0])
        self.assertAlmostEqual(target.radius, 5.0 * 1.1)

    def test_a_flat_box_gets_a_default_size(self):
        target = guide()
        kinds.get("CIRCLE").frame(target, [], ((0.0, 0.0, 5.0), (1.0, 1.0, 5.0)))
        self.assertAlmostEqual(target.center[2], 5.0)
        self.assertAlmostEqual(target.radius, 0.5 * 1.1)

    def test_it_follows_its_object(self):
        target = guide(
            center=[0.0, 0.0, 1.0], radius=1.0, box_min=[-1.0, -1.0, 0.0], box_max=[1.0, 1.0, 2.0]
        )
        before = (-1.0, -1.0, 0.0), (1.0, 1.0, 2.0)
        # Twice as large, and moved 10 along X.
        kinds.get("CIRCLE").follow(target, before, ((9.0, -2.0, 0.0), (13.0, 2.0, 4.0)))
        self.assertEqual(target.center, [11.0, 0.0, 2.0])
        self.assertAlmostEqual(target.radius, 2.0)
        self.assertEqual(target.box_min, [9.0, -2.0, 0.0])

    def test_it_is_only_moved_along_a_dimension_that_is_flat(self):
        target = guide(center=[0.0, 0.0, 1.0], radius=1.0, box_min=[0, 0, 0], box_max=[2, 2, 2])
        before = (0.0, 0.0, 0.0), (2.0, 2.0, 2.0)
        kinds.get("CIRCLE").follow(target, before, ((0.0, 0.0, 5.0), (2.0, 2.0, 5.0)))
        self.assertEqual(target.center, [0.0, 0.0, 5.0])
        self.assertEqual(target.radius, 1.0)


if __name__ == "__main__":
    unittest.main()
