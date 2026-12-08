import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide import kinds  # noqa: E402
from proportion_guide.core.view import Sight  # noqa: E402
from proportion_guide.kinds import rounds, triangles  # noqa: E402

FRONT = Sight("FRONT", (0, -1, 0), None)
BACK = Sight("BACK", (0, 1, 0), None)
KIND = kinds.get("TRIANGLE")


def guide(**values):
    defaults = dict(
        kind="TRIANGLE",
        axis="HEIGHT",
        visible=True,
        show_front=True,
        show_back=True,
        free_view=False,
        box_min=[0.0, 0.0, 0.0],
        box_max=[0.0, 0.0, 0.0],
        center=[1.0, 2.0, 3.0],
        radius=2.0,
        radius_up=2.0,
        angle=0.0,
        spread_left=math.radians(30),
        spread_right=math.radians(30),
        closed=True,
        locked=True,
        label_start="",
    )
    return SimpleNamespace(**(defaults | values))


HEIGHT = 2.0 * math.cos(math.radians(30))
TIP = (1.0, 2.0, 3.0 + HEIGHT / 2)
LEFT = (0.0, 2.0, 3.0 - HEIGHT / 2)
RIGHT = (2.0, 2.0, 3.0 - HEIGHT / 2)


def dragged(item, handle, to, free=False, sight=FRONT):
    """The guide once `handle` is dragged to the world point `to`."""
    saved = KIND.snapshot(item)
    start = KIND.handles(item, sight)[handle]
    moved = tuple(b - a for a, b in zip(start, to, strict=True))
    drag = KIND.drag_free if free else KIND.drag
    drag(item, sight, handle, saved, moved)
    return item


class TriangleTest(unittest.TestCase):
    def assert_point(self, point, wanted):
        for value, expected in zip(point, wanted, strict=True):
            self.assertAlmostEqual(value, expected, places=6)

    def assert_points(self, item, tip, left, right, sight=FRONT):
        handles = KIND.handles(item, sight)
        self.assert_point(handles["TIP"], tip)
        self.assert_point(handles["LEFT_END"], left)
        self.assert_point(handles["RIGHT_END"], right)

    def test_it_is_a_flat_guide_alone_in_its_family(self):
        self.assertTrue(KIND.uses_views and KIND.uses_closed and KIND.uses_anchors)
        self.assertEqual(KIND.siblings(), [KIND])

    def test_it_stands_on_its_base_with_its_center_halfway_up(self):
        self.assert_points(guide(), TIP, LEFT, RIGHT)
        self.assert_point(KIND.handles(guide(), FRONT)["CENTER"], (1.0, 2.0, 3.0))
        self.assert_point(KIND.handles(guide(), FRONT)["SIZE"], (1.0, 2.0, 3.0 - HEIGHT / 2))

    def test_it_looks_the_same_from_the_other_side(self):
        # The left of the screen is the other end of the X axis there.
        self.assert_points(guide(), TIP, RIGHT, LEFT, sight=BACK)

    def test_it_can_be_left_open_at_its_base(self):
        closed = KIND.drawing(guide(), FRONT).segments
        self.assertEqual(len(closed), 3)
        self.assert_point(closed[2].start, LEFT)
        self.assert_point(closed[2].end, RIGHT)
        self.assertEqual(KIND.drawing(guide(closed=False), FRONT).segments, closed[:2])

    def test_dragging_an_end_moves_both_sides_alike_and_not_the_tip(self):
        item = guide(radius=1.0, spread_left=math.radians(10))
        tip = KIND.handles(item, FRONT)["TIP"]
        reach = 3.0 * math.sqrt(0.5)  # three along a side at 45 degrees
        to = (tip[0] + reach, 2.0, tip[2] - reach)
        dragged(item, "RIGHT_END", to)
        self.assertAlmostEqual(item.radius, 3.0)
        self.assertAlmostEqual(item.radius_up, 3.0)
        self.assertAlmostEqual(item.spread_left, math.radians(45))
        self.assertAlmostEqual(item.spread_right, math.radians(45))
        self.assert_point(KIND.handles(item, FRONT)["TIP"], tip)
        self.assert_point(KIND.handles(item, FRONT)["RIGHT_END"], to)

    def test_with_ctrl_an_end_moves_its_side_alone(self):
        to = (TIP[0] - 4.0, 2.0, TIP[2] - 3.0)
        item = dragged(guide(), "LEFT_END", to, free=True)
        self.assertAlmostEqual(item.radius, 5.0)
        self.assertAlmostEqual(item.spread_left, math.atan2(4.0, 3.0))
        self.assertEqual((item.radius_up, item.spread_right), (2.0, math.radians(30)))
        self.assert_point(KIND.handles(item, FRONT)["TIP"], TIP)
        self.assert_point(KIND.handles(item, FRONT)["LEFT_END"], to)
        self.assert_point(KIND.handles(item, FRONT)["RIGHT_END"], RIGHT)

    def test_an_end_cannot_close_or_flatten_the_triangle(self):
        past_the_axis = (TIP[0] - 1.0, 2.0, TIP[2] - 1.0)
        item = dragged(guide(), "RIGHT_END", past_the_axis)
        self.assertAlmostEqual(item.spread_right, triangles.MIN_SPREAD)
        item = dragged(guide(), "RIGHT_END", (TIP[0] + 1.0, 2.0, TIP[2] + 1.0))
        self.assertAlmostEqual(item.spread_right, triangles.MAX_SPREAD)
        item = dragged(guide(), "RIGHT_END", TIP)
        self.assertEqual((item.radius_up, item.spread_right), (rounds.MIN_RADIUS, math.radians(30)))

    def test_the_tip_raises_over_the_middle_of_the_base_which_stays(self):
        item = dragged(guide(), "TIP", (4.0, 2.0, LEFT[2] + 1.0))  # what goes across does not count
        self.assert_points(item, (1.0, 2.0, LEFT[2] + 1.0), LEFT, RIGHT)
        self.assertAlmostEqual(item.spread_left, math.radians(45))
        self.assertAlmostEqual(item.spread_right, math.radians(45))
        self.assertAlmostEqual(item.angle, 0.0)
        item = dragged(guide(), "TIP", (1.0, 2.0, -9.0))  # it cannot cross the base
        self.assertAlmostEqual(item.spread_left, triangles.MAX_SPREAD)
        self.assert_point(KIND.handles(item, FRONT)["LEFT_END"], LEFT)

    def test_with_ctrl_the_tip_goes_anywhere_over_the_base(self):
        to = (3.0, 2.0, LEFT[2] + 1.0)  # past the right end
        item = dragged(guide(), "TIP", to, free=True)
        self.assert_points(item, to, LEFT, RIGHT)
        self.assertLess(item.spread_right, 0.0)  # the side leans past the axis
        self.assertAlmostEqual(
            item.spread_left + item.spread_right, math.atan(3.0) - math.atan(1.0)
        )

    def test_dragging_the_tip_of_a_lopsided_triangle_makes_it_isosceles_on_its_base(self):
        item = guide(radius=3.0, spread_left=math.radians(50))
        left, right = (KIND.handles(item, FRONT)[key] for key in triangles.ENDS)
        tip = KIND.handles(item, FRONT)["TIP"]
        dragged(item, "TIP", tip)
        self.assertAlmostEqual(item.radius, item.radius_up)
        self.assert_point(KIND.handles(item, FRONT)["LEFT_END"], left)
        self.assert_point(KIND.handles(item, FRONT)["RIGHT_END"], right)

    def test_the_angle_at_the_tip_dragged_goes_by_steps_with_the_base_staying(self):
        item = guide(spread_left=math.radians(26), spread_right=math.radians(26))
        left, right = (KIND.handles(item, FRONT)[key] for key in triangles.ENDS)
        KIND.snap(item, FRONT, "TIP")
        self.assertAlmostEqual(item.spread_left + item.spread_right, math.radians(50))
        self.assert_point(KIND.handles(item, FRONT)["LEFT_END"], left)
        self.assert_point(KIND.handles(item, FRONT)["RIGHT_END"], right)
        # Moved anywhere, it has no angle to step.
        self.assertIsNone(KIND.step_of("TIP", free=True))
        self.assertEqual(KIND.step_of("RIGHT_END", free=True), "5°")
        before = KIND.snapshot(item)
        KIND.snap(item, FRONT, "TIP", free=True)
        self.assertEqual(KIND.snapshot(item), before)

    def test_r_turns_it_about_its_center_with_the_tip_going_to_the_mouse(self):
        item = guide()
        center = (1.0, 2.0, 3.0)
        KIND.turn(item, FRONT, KIND.snapshot(item), center, (-4.0, 2.0, 3.0), 0.1, False)
        self.assertAlmostEqual(item.angle, math.pi / 2)
        self.assertEqual((item.radius, item.center), (2.0, [1.0, 2.0, 3.0]))
        self.assert_point(KIND.handles(item, FRONT)["TIP"], (1.0 - HEIGHT / 2, 2.0, 3.0))

    def test_the_angle_at_the_tip_goes_by_steps_and_the_tip_stays(self):
        item = guide(spread_left=math.radians(26), spread_right=math.radians(26))
        tip = KIND.handles(item, FRONT)["TIP"]
        KIND.snap(item, FRONT, "RIGHT_END")
        self.assertAlmostEqual(item.spread_left, math.radians(25))
        self.assertAlmostEqual(item.spread_right, math.radians(25))
        self.assertEqual((item.radius, item.radius_up), (2.0, 2.0))
        self.assert_point(KIND.handles(item, FRONT)["TIP"], tip)
        # Half of a step on each side: the tip goes from 50 to 55 degrees.
        item.spread_left = item.spread_right = math.radians(27)
        KIND.snap(item, FRONT, "LEFT_END")
        self.assertAlmostEqual(item.spread_left, math.radians(27.5))

    def test_a_side_moved_alone_makes_up_the_step_on_its_own(self):
        item = guide(radius=3.0, spread_left=math.radians(33), spread_right=math.radians(41))
        KIND.snap(item, FRONT, "RIGHT_END", free=True)
        self.assertEqual((item.radius, item.spread_left), (3.0, math.radians(33)))
        self.assertAlmostEqual(item.spread_right, math.radians(42))  # 75 degrees at the tip
        # On its own it can go past the axis to make up the step, never meeting the other one.
        item = guide(spread_left=math.radians(13), spread_right=triangles.MIN_SPREAD)
        KIND.snap(item, FRONT, "RIGHT_END", free=True)
        self.assertAlmostEqual(item.spread_right, math.radians(2))
        past_the_axis = (TIP[0] - 0.5, 2.0, TIP[2] - 2.0)
        item = dragged(guide(), "RIGHT_END", past_the_axis, free=True)
        self.assert_point(KIND.handles(item, FRONT)["RIGHT_END"], past_the_axis)

    def test_it_can_be_made_isosceles_again_without_moving_its_tip_or_height(self):
        item = guide(radius=3.0, spread_left=math.radians(70), angle=1.0, closed=False)
        tip = KIND.handles(item, FRONT)["TIP"]
        height = triangles._height(item)
        KIND.make_isosceles(item)
        self.assertEqual((item.spread_left, item.spread_right), (triangles.SPREAD,) * 2)
        self.assertEqual(item.radius, item.radius_up)
        self.assertAlmostEqual(triangles._height(item), height)
        self.assertEqual((item.angle, item.closed), (1.0, False))
        self.assert_point(KIND.handles(item, FRONT)["TIP"], tip)

    def test_turned_it_still_stretches_along_its_own_axis(self):
        item = guide(angle=math.pi)  # the tip down
        self.assert_point(KIND.handles(item, FRONT)["TIP"], (1.0, 2.0, 3.0 - HEIGHT / 2))
        tip = KIND.handles(item, FRONT)["TIP"]
        dragged(item, "RIGHT_END", (tip[0] - 3.0, 2.0, tip[2] + 4.0))
        self.assertAlmostEqual(item.radius, 5.0)
        self.assertAlmostEqual(item.spread_right, math.atan2(3.0, 4.0))

    def test_the_grip_on_the_base_resizes_it_without_changing_its_shape(self):
        item = guide(radius=1.0, spread_left=math.radians(10))
        middle = KIND.handles(item, FRONT)["SIZE"]
        twice = tuple(c + 2 * (m - c) for m, c in zip(middle, item.center, strict=True))
        dragged(item, "SIZE", twice)
        self.assertAlmostEqual(item.radius, 2.0)
        self.assertAlmostEqual(item.radius_up, 4.0)
        self.assertEqual((item.spread_left, item.center), (math.radians(10), [1.0, 2.0, 3.0]))
        dragged(item, "SIZE", TIP)  # past the center
        self.assertGreaterEqual(item.radius, rounds.MIN_RADIUS - 1e-12)

    def test_its_size_grip_catches_a_corner_on_a_target(self):
        item = guide()
        saved = KIND.snapshot(item)
        # The tip is short of the target by less than the reach.
        target = (1.0, 2.0, TIP[2] + 0.55)
        start = KIND.handles(item, FRONT)["SIZE"]
        moved = (0.0, 0.0, -0.5)
        moved = KIND.attract(item, FRONT, "SIZE", saved, moved, [target], 0.1)
        KIND.drag(item, FRONT, "SIZE", saved, moved)
        self.assertAlmostEqual(KIND.handles(item, FRONT)["TIP"][2], target[2])
        self.assertLess(KIND.handles(item, FRONT)["SIZE"][2], start[2])

    def test_its_center_moves_it_in_its_plane(self):
        item = dragged(guide(), "CENTER", (2.0, 9.0, 5.0))
        self.assertEqual(item.center, [2.0, 2.0, 5.0])

    def test_it_is_framed_over_the_box_keeping_its_shape(self):
        item = guide(radius=1.0, spread_left=math.radians(10))
        KIND.frame(item, [], ((0.0, 0.0, 0.0), (2.0, 2.0, 4.0)))
        self.assertEqual(item.center, [1.0, 1.0, 2.0])
        self.assertAlmostEqual(item.radius_up, 2 * item.radius)
        tip, left, right = (KIND.handles(item, FRONT)[key] for key in ("TIP", *triangles.ENDS))
        self.assertAlmostEqual(tip[2] - (left[2] + right[2]) / 2, 4.0 * 1.1)

    def test_it_follows_its_object_and_a_drag_can_be_cancelled(self):
        item = guide()
        KIND.follow(item, ((0, 0, 0), (2, 2, 2)), ((0, 0, 0), (4, 4, 4)))
        self.assertEqual((item.radius, item.radius_up), (4.0, 4.0))
        saved = KIND.snapshot(item)
        dragged(item, "RIGHT_END", (9.0, 2.0, 0.0), free=True)
        item.angle = 1.0
        KIND.restore(item, saved)
        self.assertEqual(KIND.snapshot(item), saved)

    def test_its_angles_are_written_while_it_is_unlocked(self):
        def written(**values):
            return [text.text for text in KIND.drawing(guide(**values), FRONT).texts]

        self.assertEqual(written(), [])
        self.assertEqual(written(locked=False), ["60°", "60°", "60°"])
        self.assertEqual(written(locked=False, closed=False), ["60°"])
        isosceles = dict(spread_left=triangles.SPREAD, spread_right=triangles.SPREAD)
        self.assertEqual(written(locked=False, **isosceles), ["50°", "65°", "65°"])

    def test_its_name_is_written_above_it_and_with_the_angle_of_a_high_tip(self):
        def written(**values):
            return [text.text for text in KIND.drawing(guide(**values), FRONT).texts]

        self.assertEqual(written(label_start="Nose"), ["Nose"])
        self.assertEqual(written(label_start="Nose", locked=False), ["Nose 60°", "60°", "60°"])
        down = written(label_start="Nose", locked=False, angle=math.pi)
        self.assertEqual(down, ["Nose", "60°", "60°", "60°"])


if __name__ == "__main__":
    unittest.main()
