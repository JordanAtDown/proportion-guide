import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide import kinds  # noqa: E402
from proportion_guide.core.view import Sight  # noqa: E402
from proportion_guide.kinds import pivots, rounds  # noqa: E402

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
        line_count=1,
        cross_line_count=2,
        locked=True,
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

    def test_it_is_a_flat_guide_alone_in_its_family(self):
        self.assertTrue(self.kind.uses_views)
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

    def test_while_unlocked_its_angle_is_written_past_its_grip_with_its_name(self):
        turned = math.radians(12.5)
        (text,) = self.kind.drawing(guide(locked=False, angle=turned), FRONT).texts
        self.assertEqual((text.text, text.is_name, text.by_screen), ("12.5°", True, False))
        wanted = (1.0 + 2.0 * math.cos(turned), 2.0, 3.0 + 2.0 * math.sin(turned))
        self.assertTrue(close(text.anchor, wanted))
        (text,) = self.kind.drawing(guide(locked=False, label_start="Eyes"), FRONT).texts
        self.assertEqual(text.text, "Eyes 0°")
        # Turned past the upright, the grip is on the left: the angle goes there with it.
        target = guide(locked=False, angle=math.radians(180))
        (text,) = self.kind.drawing(target, FRONT).texts
        self.assertTrue(close(text.anchor, self.kind.handles(target, FRONT)["LENGTH"]))

    def test_locked_only_its_name_is_written_past_its_right_or_top_end(self):
        self.assertEqual(self.kind.drawing(guide(angle=1.0), FRONT).texts, ())
        (text,) = self.kind.drawing(guide(label_start="Eyes"), FRONT).texts
        self.assertEqual((text.text, text.by_screen), ("Eyes", True))

    def test_the_angle_written_is_that_of_a_line_which_has_no_direction(self):
        for degrees, wanted in ((0, "0°"), (90, "90°"), (-90, "90°"), (135, "-45°"), (-135, "45°")):
            with self.subTest(degrees=degrees):
                self.assertEqual(pivots.angle_text(math.radians(degrees)), wanted)
        self.assertEqual(pivots.angle_text(-1e-9), "0°")

    def test_its_grip_is_at_the_end_and_turns_to_stay_upright(self):
        handles = self.kind.handles(guide(angle=math.radians(90)), FRONT)
        self.assertTrue(close(handles["CENTER"], (1.0, 2.0, 3.0)))
        self.assertTrue(close(handles["LENGTH"], (1.0, 2.0, 5.0)))
        upright = guide(angle=math.radians(80))
        self.assertEqual(self.kind.vertical_grips(upright, FRONT), {"LENGTH"})
        self.assertEqual(self.kind.vertical_grips(guide(angle=math.radians(10)), FRONT), set())
        upright = guide(angle=math.radians(-100))
        self.assertEqual(self.kind.vertical_grips(upright, FRONT), {"LENGTH"})

    def turned(self, target, start, now, near=0.1, fine=False):
        """The guide once R turns it, the mouse going from `start` to `now`, on screen from it."""
        points = [(1.0 + right, 2.0, 3.0 + up) for right, up in (start, now)]
        saved = self.kind.snapshot(target)
        self.kind.turn(target, FRONT, saved, *points, near, fine)
        return target

    def test_dragging_its_grip_only_lengthens_the_line(self):
        target = guide()
        saved = self.kind.snapshot(target)
        # What goes across the line does not count.
        self.kind.drag(target, FRONT, "LENGTH", saved, (1.0, 7.0, 2.0))
        self.assertEqual((target.angle, target.radius), (0.0, 3.0))
        # Measured from where it started, not from the last move.
        self.kind.drag(target, FRONT, "LENGTH", saved, (-9.0, 0.0, 0.0))
        self.assertEqual((target.angle, target.radius), (0.0, rounds.MIN_RADIUS))
        self.assertEqual(self.kind.snapped_handles, {})

    def test_r_turns_it_as_far_as_the_mouse_goes_round_its_center(self):
        target = self.turned(guide(), (2.0, 0.0), (0.0, 5.0))
        self.assertAlmostEqual(target.angle, math.pi / 2)
        self.assertEqual((target.radius, target.center), (2.0, [1.0, 2.0, 3.0]))
        target = self.turned(guide(angle=math.radians(20)), (0.0, 1.0), (-1.0, 0.0))
        self.assertAlmostEqual(target.angle, math.radians(110))

    def test_r_turns_by_steps_of_5_degrees_unless_fine(self):
        angle = math.radians(27.4)
        to = (math.cos(angle), math.sin(angle))
        self.assertAlmostEqual(self.turned(guide(), (1.0, 0.0), to).angle, math.radians(25))
        self.assertAlmostEqual(self.turned(guide(), (1.0, 0.0), to, fine=True).angle, angle)

    def test_r_from_its_center_points_the_main_line_at_the_mouse(self):
        target = self.turned(guide(angle=1.0), (0.01, 0.0), (0.0, -3.0))
        self.assertAlmostEqual(target.angle, -math.pi / 2)
        # Onto the center there is no way to read: the guide keeps the angle it had.
        self.assertEqual(self.turned(guide(angle=1.0), (2.0, 0.0), (0.0, 0.0)).angle, 1.0)

    def test_it_moves_in_its_plane_and_the_drag_can_be_cancelled(self):
        target = guide(angle=math.radians(20))
        saved = self.kind.snapshot(target)
        self.kind.drag(target, FRONT, "CENTER", saved, (1.0, 5.0, 2.0))
        self.assertEqual(target.center, [2.0, 2.0, 5.0])
        self.assertAlmostEqual(target.angle, math.radians(20))
        self.kind.drag(target, FRONT, "LENGTH", saved, (3.0, 0.0, 3.0))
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


class LineCountTest(unittest.TestCase):
    kind = kinds.get("TILT")

    def crossed(self, count, **values):
        return guide(line_count=count, radius_up=1.0, **values)

    def headings(self, target):
        """The angle on the screen of each line drawn, in degrees from 0 to 180."""
        return [
            round(math.degrees(math.atan2(b.end[2] - 3.0, b.end[0] - 1.0)), 6) % 180
            for b in self.kind.drawing(target, FRONT).segments
        ]

    def test_they_cross_square_then_at_45_degrees_on_one_side_and_the_other(self):
        for count, wanted in enumerate(([0], [0, 90], [0, 90, 45], [0, 90, 45, 135]), start=1):
            with self.subTest(count=count):
                self.assertEqual(self.headings(self.crossed(count)), wanted)
        self.assertEqual(self.headings(self.crossed(2, angle=math.radians(30))), [30, 120])

    def test_the_crossing_lines_have_a_length_of_their_own(self):
        main, *others = self.kind.drawing(self.crossed(4), FRONT).segments
        self.assertAlmostEqual(math.dist(main.start, main.end), 4.0)
        for line in others:
            self.assertAlmostEqual(math.dist(line.start, line.end), 2.0)
            self.assertEqual(line.tag, "crossing")

    def test_the_grip_of_the_line_stretches_all_of_it_whatever_the_count(self):
        for count in range(1, 5):
            with self.subTest(count=count):
                target = self.crossed(count)
                saved = self.kind.snapshot(target)
                self.kind.drag(target, FRONT, "LENGTH", saved, (1.0, 0.0, 3.0))
                self.assertEqual((target.angle, target.radius), (0.0, 3.0))
                # Crossing lines stretch with the main one, staying half as long; without any,
                # the length they will have is that of the main one.
                self.assertAlmostEqual(target.radius_up, 1.5 if count > 1 else 3.0)
                self.kind.restore(target, saved)
                self.assertEqual(self.kind.snapshot(target), saved)

    def test_the_end_of_the_main_line_catches_on_a_target(self):
        target = self.crossed(2, angle=math.radians(30))
        saved = self.kind.snapshot(target)
        side = self.kind.handles(target, FRONT)["LENGTH"][0] + 0.5
        moved = self.kind.attract(
            target, FRONT, "LENGTH", saved, (0.55, 0.0, 0.3), [(side, 2.0, 9.0)], 0.1
        )
        self.kind.drag(target, FRONT, "LENGTH", saved, moved)
        self.assertAlmostEqual(self.kind.handles(target, FRONT)["LENGTH"][0], side)
        self.assertEqual(target.angle, math.radians(30))

    def test_the_grip_of_the_crossing_lines_only_stretches_them(self):
        self.assertNotIn("TOP", self.kind.handles(self.crossed(1), FRONT))
        target = self.crossed(3, angle=math.radians(90))
        # Turned a quarter, the second line goes to the left: what goes up does not count.
        self.kind.drag(target, FRONT, "TOP", self.kind.snapshot(target), (-3.0, 0.0, 5.0))
        self.assertAlmostEqual(target.radius_up, 4.0)
        self.assertEqual((target.angle, target.radius), (math.radians(90), 2.0))

    def test_turned_its_crossing_lines_still_catch(self):
        target = self.crossed(2, angle=math.radians(30))
        saved = self.kind.snapshot(target)
        height = self.kind.handles(target, FRONT)["TOP"][2] + 0.5
        moved = self.kind.attract(
            target, FRONT, "TOP", saved, (0.0, 0.0, 0.55), [(9.0, 2.0, height)], 0.1
        )
        self.kind.drag(target, FRONT, "TOP", saved, moved)
        self.assertAlmostEqual(self.kind.handles(target, FRONT)["TOP"][2], height)
        self.assertEqual(target.angle, math.radians(30))

    def test_with_several_lines_a_locked_guide_only_writes_its_name_above(self):
        self.assertEqual(self.kind.drawing(self.crossed(2, angle=1.0), FRONT).texts, ())
        (text,) = self.kind.drawing(self.crossed(2, label_start="Eyes"), FRONT).texts
        self.assertEqual(text.text, "Eyes")
        self.assertTrue(close(text.anchor, (1.0, 2.0, 4.0)))

    def test_unlocked_the_angle_is_written_past_the_grip_whatever_the_count(self):
        for count in range(1, 5):
            with self.subTest(count=count):
                target = self.crossed(count, locked=False, angle=math.radians(10))
                (text,) = self.kind.drawing(target, FRONT).texts
                self.assertEqual(text.text, "10°")
                self.assertTrue(close(text.anchor, self.kind.handles(target, FRONT)["LENGTH"]))

    def test_unlocked_a_name_stays_above_unless_the_grip_is_up_there(self):
        target = self.crossed(2, locked=False, label_start="Eyes")
        name, angle = self.kind.drawing(target, FRONT).texts
        self.assertEqual((name.text, angle.text), ("Eyes", "0°"))
        self.assertTrue(close(name.anchor, (1.0, 2.0, 4.0)))
        target.angle = math.radians(90)  # the grip is at the top
        (text,) = self.kind.drawing(target, FRONT).texts
        self.assertEqual(text.text, "Eyes 90°")
        self.assertTrue(close(text.anchor, (1.0, 2.0, 5.0)))


if __name__ == "__main__":
    unittest.main()
