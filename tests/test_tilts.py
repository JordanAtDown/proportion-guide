import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide import kinds  # noqa: E402
from proportion_guide.core.view import Sight  # noqa: E402
from proportion_guide.kinds import rounds, tilts  # noqa: E402

FRONT = Sight("FRONT", (0, -1, 0), None)


def guide(**values):
    defaults = dict(
        kind="TILT",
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
        box_min=[0.0, 0.0, 0.0],
        box_max=[0.0, 0.0, 0.0],
        center=[1.0, 2.0, 3.0],
        radius=2.0,
        radius_up=2.0,
        angle=0.0,
        label_start="",
    )
    return SimpleNamespace(**(defaults | values))


def close(first, second):
    return all(math.isclose(a, b, abs_tol=1e-9) for a, b in zip(first, second, strict=True))


class TiltTest(unittest.TestCase):
    kind = kinds.get("TILT")

    def line(self, sight=FRONT, **values):
        (segment,) = self.kind.drawing(guide(**values), sight).segments
        return segment.start, segment.end

    def test_it_is_a_flat_guide_alone_in_its_family_with_an_angle(self):
        self.assertTrue(self.kind.uses_views and self.kind.uses_angle)
        self.assertEqual(self.kind.siblings(), [self.kind])

    def test_at_no_angle_it_runs_across_the_screen(self):
        start, end = self.line()
        self.assertTrue(close(start, (-1.0, 2.0, 3.0)) and close(end, (3.0, 2.0, 3.0)))

    def test_it_is_turned_counter_clockwise_on_the_screen(self):
        start, end = self.line(angle=math.radians(90))
        self.assertTrue(close(start, (1.0, 2.0, 1.0)) and close(end, (1.0, 2.0, 5.0)))
        start, end = self.line(angle=math.radians(45))
        reach = 2.0 * math.sqrt(0.5)
        self.assertTrue(close(end, (1.0 + reach, 2.0, 3.0 + reach)))
        self.assertTrue(close(start, (1.0 - reach, 2.0, 3.0 - reach)))

    def test_it_lies_in_the_plane_facing_each_view_and_is_turned_the_same_on_each(self):
        # From the right the screen runs along -Y... and its angle is counted on the screen.
        for view, depth_axis, depth in (("FRONT", 1, 2.0), ("RIGHT", 0, 1.0), ("TOP", 2, 3.0)):
            with self.subTest(view=view):
                start, end = self.line(Sight(view, (0, 0, 1), None), angle=math.radians(30))
                self.assertAlmostEqual(start[depth_axis], depth)
                self.assertAlmostEqual(end[depth_axis], depth)
                self.assertAlmostEqual(math.dist(start, end), 4.0)

    def test_a_persisting_line_stands_in_front_of_the_model(self):
        model = {"box_min": [-1.0, -1.0, 0.0], "box_max": [1.0, 3.0, 4.0]}
        start, end = self.line(free_view=True, free_distance=0.5, **model)
        self.assertEqual((round(start[1], 9), round(end[1], 9)), (-1.5, -1.5))

    def test_its_angle_is_written_at_its_end_with_its_name(self):
        (text,) = self.kind.drawing(guide(angle=math.radians(12.5)), FRONT).texts
        self.assertEqual((text.text, text.is_name, text.by_screen), ("12.5°", True, True))
        turned = math.radians(12.5)
        wanted = (1.0 + 2.0 * math.cos(turned), 2.0, 3.0 + 2.0 * math.sin(turned))
        self.assertTrue(close(text.anchor, wanted))
        (text,) = self.kind.drawing(guide(label_start="Eyes"), FRONT).texts
        self.assertEqual(text.text, "Eyes 0°")

    def test_the_angle_written_is_that_of_a_line_which_has_no_direction(self):
        for degrees, wanted in ((0, "0°"), (90, "90°"), (-90, "90°"), (135, "-45°"), (-135, "45°")):
            with self.subTest(degrees=degrees):
                self.assertEqual(tilts.angle_text(math.radians(degrees)), wanted)
        self.assertEqual(tilts.angle_text(-1e-9), "0°")

    def test_its_grip_is_at_the_end_and_turns_to_stay_upright(self):
        handles = self.kind.handles(guide(angle=math.radians(90)), FRONT)
        self.assertTrue(close(handles["CENTER"], (1.0, 2.0, 3.0)))
        self.assertTrue(close(handles["TILT"], (1.0, 2.0, 5.0)))
        self.assertEqual(self.kind.vertical_grips(guide(angle=math.radians(80)), FRONT), {"TILT"})
        self.assertEqual(self.kind.vertical_grips(guide(angle=math.radians(10)), FRONT), set())
        self.assertEqual(self.kind.vertical_grips(guide(angle=math.radians(-100)), FRONT), {"TILT"})

    def test_dragging_the_grip_turns_and_lengthens_the_line(self):
        target = guide()
        saved = self.kind.snapshot(target)
        # From (3, 3) to (3, 5): 2 across and 2 up from the center.
        self.kind.drag(target, FRONT, "TILT", saved, (0.0, 7.0, 2.0))
        self.assertAlmostEqual(target.angle, math.radians(45))
        self.assertAlmostEqual(target.radius, 2.0 * math.sqrt(2.0))
        # Measured from where it started, not from the last move.
        self.kind.drag(target, FRONT, "TILT", saved, (-2.0, 0.0, 0.0))
        self.assertEqual(target.angle, 0.0)  # onto the center: the angle it had
        self.assertEqual(target.radius, rounds.MIN_RADIUS)

    def test_the_angle_goes_by_steps_of_5_degrees_unless_it_is_dragged_fine(self):
        self.assertEqual(self.kind.snapped_handles, {"TILT": "5°"})
        target = guide(angle=math.radians(27.4))
        self.kind.snap(target, "TILT")
        self.assertAlmostEqual(target.angle, math.radians(25))
        target.angle = math.radians(-12.6)
        self.kind.snap(target, "TILT")
        self.assertAlmostEqual(target.angle, math.radians(-15))
        # The center and the length are not stepped: only the angle is, and only when asked.
        target = guide(angle=math.radians(27.4), radius=1.37)
        self.kind.snap(target, "TILT")
        self.assertEqual(target.radius, 1.37)

    def test_the_grip_can_go_all_the_way_round(self):
        target = guide()
        saved = self.kind.snapshot(target)
        self.kind.drag(target, FRONT, "TILT", saved, (-4.0, 0.0, 0.0))
        self.assertAlmostEqual(abs(target.angle), math.pi)
        self.assertAlmostEqual(target.radius, 2.0)

    def test_it_moves_in_its_plane_and_the_drag_can_be_cancelled(self):
        target = guide(angle=math.radians(20))
        saved = self.kind.snapshot(target)
        self.kind.drag(target, FRONT, "CENTER", saved, (1.0, 5.0, 2.0))
        self.assertEqual(target.center, [2.0, 2.0, 5.0])
        self.assertAlmostEqual(target.angle, math.radians(20))
        self.kind.drag(target, FRONT, "TILT", saved, (3.0, 0.0, 3.0))
        self.kind.restore(target, saved)
        self.assertEqual(self.kind.snapshot(target), saved)
        self.assertAlmostEqual(target.angle, math.radians(20))

    def test_it_frames_a_box_and_follows_its_object_keeping_its_angle(self):
        target = guide(angle=math.radians(30))
        self.kind.frame(target, [], ((-1.0, -2.0, 0.0), (1.0, 2.0, 10.0)))
        self.assertEqual(target.center, [0.0, 0.0, 5.0])
        self.assertAlmostEqual(target.radius, 5.0 * 1.1)
        target.box_min, target.box_max = [-1.0, -2.0, 0.0], [1.0, 2.0, 10.0]
        self.kind.follow(
            target, ((-1.0, -2.0, 0.0), (1.0, 2.0, 10.0)), ((9.0, -4.0, 0.0), (13.0, 4.0, 20.0))
        )
        self.assertAlmostEqual(target.angle, math.radians(30))
        self.assertGreater(target.radius, 5.5)


if __name__ == "__main__":
    unittest.main()
