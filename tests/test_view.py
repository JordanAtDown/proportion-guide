import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide.core import geometry, view  # noqa: E402

# For each view: the direction towards its viewer, and one lying in its plane.
DIRECTIONS = {
    "FRONT": ((0, -1, 0), (1, 0, 0)),
    "BACK": ((0, 1, 0), (1, 0, 0)),
    "RIGHT": ((1, 0, 0), (0, 0, 1)),
    "LEFT": ((-1, 0, 0), (0, 0, 1)),
    "TOP": ((0, 0, 1), (0, 1, 0)),
    "BOTTOM": ((0, 0, -1), (0, 1, 0)),
}


def tilted(name, degrees):
    normal, across = DIRECTIONS[name]
    angle = math.radians(degrees)
    return tuple(normal[i] * math.cos(angle) + across[i] * math.sin(angle) for i in range(3))


def guide(**values):
    shown = {f"show_{name.lower()}": True for name in DIRECTIONS}
    defaults = dict(axis="HEIGHT", visible=True, free_view=False, free_angle=math.radians(30))
    return SimpleNamespace(**(shown | defaults | values))


class FacingTest(unittest.TestCase):
    def test_each_view_within_the_tolerance(self):
        for name in DIRECTIONS:
            for degrees, expected in ((0.0, name), (0.9, name), (1.1, None), (45.5, None)):
                with self.subTest(view=name, degrees=degrees):
                    self.assertEqual(view.facing(tilted(name, degrees), DIRECTIONS), expected)

    def test_the_closest_view_wins(self):
        self.assertEqual(view.facing(tilted("FRONT", 40), DIRECTIONS, 60), "FRONT")
        self.assertEqual(view.facing(tilted("FRONT", 50), DIRECTIONS, 60), "RIGHT")
        self.assertIsNone(view.facing(tilted("FRONT", 0), ()))


class GuideViewTest(unittest.TestCase):
    def test_a_guide_shows_in_the_views_of_its_axis_that_are_on(self):
        self.assertEqual(view.of_guide(guide(), tilted("BACK", 0)), "BACK")
        self.assertIsNone(view.of_guide(guide(axis="DEPTH"), tilted("FRONT", 0)))
        self.assertIsNone(view.of_guide(guide(show_back=False), tilted("BACK", 0)))
        self.assertIsNone(view.of_guide(guide(visible=False), tilted("BACK", 0)))

    def test_only_a_persisting_guide_stays_in_a_turned_view(self):
        turned = tilted("FRONT", 25)
        self.assertIsNone(view.of_guide(guide(), turned))
        self.assertEqual(view.of_guide(guide(free_view=True), turned), "FRONT")
        narrow = guide(free_view=True, free_angle=math.radians(20))
        self.assertIsNone(view.of_guide(narrow, turned))

    def test_a_fixed_guide_only_shows_in_orthographic_views(self):
        straight = tilted("FRONT", 0)
        self.assertEqual(view.of_guide(guide(), straight, perspective=False), "FRONT")
        self.assertIsNone(view.of_guide(guide(), straight, perspective=True))
        self.assertEqual(view.of_guide(guide(free_view=True), straight, perspective=True), "FRONT")

    def test_it_stays_by_a_view_that_is_on_even_if_another_is_closer(self):
        only_front = guide(free_view=True, free_angle=math.radians(60), show_right=False)
        self.assertEqual(view.of_guide(only_front, tilted("FRONT", 50)), "FRONT")

    def test_a_guide_never_shows_edge_on(self):
        only_front = guide(free_view=True, free_angle=math.radians(90))
        only_front.show_back = only_front.show_right = only_front.show_left = False
        self.assertEqual(view.of_guide(only_front, tilted("FRONT", 88)), "FRONT")
        self.assertIsNone(view.of_guide(only_front, tilted("FRONT", 90)))

    def test_every_view_of_an_axis_has_a_direction(self):
        self.assertEqual(set(geometry.NORMAL_INDEX), set(DIRECTIONS))


if __name__ == "__main__":
    unittest.main()
