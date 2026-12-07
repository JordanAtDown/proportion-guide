import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide import kinds  # noqa: E402
from proportion_guide.core import geometry  # noqa: E402
from proportion_guide.core.view import Sight  # noqa: E402

FRONT = Sight("FRONT", (0, -1, 0), None)
BACK = Sight("BACK", (0, 1, 0), None)
REACH = 0.1


def guide(kind, **values):
    defaults = dict(
        kind=kind,
        axis="HEIGHT",
        visible=True,
        show_front=True,
        show_back=True,
        free_view=False,
        box_min=[-1.0, -1.0, 0.0],
        box_max=[1.0, 1.0, 3.0],
        color=(1.0, 1.0, 1.0),
        # Lines.
        start=0.0,
        end=3.0,
        extent_min=[-1.2, -1.2, 0.0],
        extent_max=[1.2, 1.2, 3.0],
        bar="MAX",
        parts=3,
        part_text="",
        show_fractions=False,
        # Guides with a center.
        center=[0.0, 0.0, 1.0],
        radius=0.5,
        radius_up=0.5,
        rings=1,
        inner="NONE",
        angle=0.0,
        line_count=1,
        cross_line_count=2,
        locked=True,
        label_start="",
        label_first="",
        label_second="",
        label_end="",
    )
    return SimpleNamespace(**(defaults | values))


def dragged(item, handle, moved, targets, sight=FRONT, held=None):
    """The guide once `handle` is dragged by `moved` with `targets` to catch on."""
    kind = kinds.of(item)
    saved = kind.snapshot(item)
    moved = kind.attract(item, sight, handle, saved, moved, targets, REACH, held)
    kind.drag(item, sight, handle, saved, moved)
    return item


def anchors(item, sight=FRONT):
    return kinds.of(item).anchors(item, sight)


class PullTest(unittest.TestCase):
    def test_the_closest_pair_within_reach_wins(self):
        self.assertAlmostEqual(geometry.pull([0.0, 1.0], [0.08, 0.97], 0.1), -0.03)

    def test_nothing_within_reach_does_not_pull(self):
        self.assertEqual(geometry.pull([0.0], [0.2], 0.1), 0.0)
        self.assertEqual(geometry.pull([0.0], [], 0.1), 0.0)


class AnchorsTest(unittest.TestCase):
    def test_lines_give_every_line_and_its_ends(self):
        points = anchors(guide("HALF"))
        self.assertEqual({point[2] for point in points}, {0.0, 1.5, 3.0})
        self.assertEqual({point[0] for point in points}, {-1.2, 1.2})

    def test_a_circle_gives_its_center_and_edges(self):
        points = anchors(guide("CIRCLE"))
        self.assertEqual({point[0] for point in points}, {-0.5, 0.0, 0.5})
        self.assertEqual({point[2] for point in points}, {0.5, 1.0, 1.5})

    def test_a_cross_and_a_tilted_line_give_their_center_and_ends(self):
        for kind in ("CROSS", "TILT"):
            with self.subTest(kind=kind):
                points = anchors(guide(kind))
                self.assertIn((0.0, 0.0, 1.0), points)
                self.assertIn((0.5, 0.0, 1.0), points)

    def test_volumes_neither_give_anchors_nor_catch(self):
        for kind in ("SPHERE", "CUBE"):
            with self.subTest(kind=kind):
                self.assertFalse(kinds.get(kind).uses_anchors)
                self.assertEqual(anchors(guide(kind)), ())


class LinesSnappingTest(unittest.TestCase):
    middle = anchors(guide("HALF"))  # lines at 0, 1.5 and 3, from -1.2 to 1.2

    def test_a_bound_catches_on_a_line_of_another_guide(self):
        thirds = dragged(guide("THIRDS"), "END", (0.0, 0.0, -1.44), self.middle)
        self.assertAlmostEqual(thirds.end, 1.5)
        self.assertEqual(thirds.start, 0.0)

    def test_a_bound_too_far_stays_under_the_mouse(self):
        thirds = dragged(guide("THIRDS"), "END", (0.0, 0.0, -1.2), self.middle)
        self.assertAlmostEqual(thirds.end, 1.8)

    def test_the_end_of_the_lines_catches_on_the_end_of_others(self):
        thirds = guide("THIRDS", bar="NONE", extent_max=[2.0, 2.0, 3.0])
        dragged(thirds, "MAX", (-0.75, 0.0, 0.0), self.middle)
        self.assertAlmostEqual(thirds.extent_max[0], 1.2)

    def test_the_bar_carries_any_line_of_the_guide_onto_another(self):
        # The first third, at 1, comes close to the middle line, at 1.5.
        thirds = dragged(guide("THIRDS"), "BAR", (0.02, 0.0, 0.46), self.middle)
        self.assertAlmostEqual(thirds.start, 0.5)
        self.assertAlmostEqual(thirds.end, 3.5)
        self.assertAlmostEqual(thirds.extent_max[0], 1.2)

    def test_the_bar_moved_across_catches_on_another_bar(self):
        thirds = guide("THIRDS", extent_max=[2.0, 2.0, 3.0])
        dragged(thirds, "BAR", (-0.75, 0.0, 0.01), self.middle)
        self.assertAlmostEqual(thirds.extent_max[0], 1.2)
        self.assertEqual((thirds.start, thirds.end), (0.0, 3.0))

    def test_from_behind_it_catches_on_what_is_seen(self):
        targets = anchors(guide("HALF"), BACK)
        thirds = guide("THIRDS", bar="NONE", extent_max=[2.0, 2.0, 3.0])
        # From the back the lines are mirrored: their stored "MAX" end is the "MIN" one on screen.
        dragged(thirds, "MIN", (0.0, 0.0, 0.0), targets, BACK)
        self.assertAlmostEqual(thirds.extent_min[0], -1.2)


class CenteredSnappingTest(unittest.TestCase):
    middle = anchors(guide("HALF"))

    def test_the_center_catches_in_each_direction_on_its_own(self):
        cross = dragged(guide("CROSS"), "CENTER", (0.0, 0.0, 0.47), [(0.04, 5.0, 1.5)])
        self.assertAlmostEqual(cross.center[0], 0.04)
        self.assertAlmostEqual(cross.center[2], 1.5)
        self.assertEqual(cross.center[1], 0.0)

    def test_the_edge_of_a_circle_catches_as_it_is_moved(self):
        circle = dragged(guide("CIRCLE"), "CENTER", (0.0, 0.0, -0.46), self.middle)
        self.assertAlmostEqual(circle.center[2], 0.5)  # its bottom on the line at 0

    def test_a_move_held_to_an_axis_only_catches_along_it(self):
        cross = guide("CROSS")
        dragged(cross, "CENTER", (0.0, 0.0, 0.47), [(0.04, 0.0, 1.5)], held=2)
        self.assertEqual(cross.center[0], 0.0)
        self.assertAlmostEqual(cross.center[2], 1.5)

    def test_the_radius_catches_even_with_the_mouse_off_its_axis(self):
        circle = dragged(guide("CIRCLE"), "RADIUS", (0.68, 0.0, 0.2), self.middle)
        self.assertAlmostEqual(circle.radius, 1.2)
        self.assertEqual(circle.center, [0.0, 0.0, 1.0])

    def test_the_length_of_a_cross_catches(self):
        cross = dragged(guide("CROSS"), "TOP", (0.0, 0.0, -0.03), [(9.0, 0.0, 1.45)])
        self.assertAlmostEqual(cross.radius_up, 0.45)


if __name__ == "__main__":
    unittest.main()
