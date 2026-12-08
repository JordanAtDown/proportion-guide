import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide.core import geometry, listing  # noqa: E402


def guide(*views, axis="HEIGHT"):
    shown = {f"show_{view.lower()}": view in views for view in geometry.ALL_VIEWS}
    return SimpleNamespace(axis=axis, **shown)


class MatchesTest(unittest.TestCase):
    def test_without_a_view_chosen_every_guide_is_kept(self):
        self.assertTrue(listing.matches(guide(), True, ()))

    def test_a_view_keeps_the_2d_guides_shown_in_it(self):
        front = guide("FRONT")
        self.assertTrue(listing.matches(front, True, {"FRONT"}))
        self.assertFalse(listing.matches(front, True, {"TOP"}))

    def test_several_views_add_up(self):
        self.assertTrue(listing.matches(guide("FRONT"), True, {"TOP", "FRONT"}))
        self.assertTrue(listing.matches(guide("TOP"), True, {"TOP", "FRONT"}))

    def test_a_volume_is_only_kept_with_every_view_chosen_or_none(self):
        self.assertTrue(listing.matches(guide(), False, ()))
        self.assertFalse(listing.matches(guide(), False, {"FRONT"}))
        self.assertFalse(listing.matches(guide(), False, set(geometry.ALL_VIEWS) - {"TOP"}))
        self.assertTrue(listing.matches(guide(), False, set(geometry.ALL_VIEWS)))

    def test_a_view_the_axis_of_a_guide_cannot_be_seen_from_does_not_keep_it(self):
        depth = guide(*geometry.ALL_VIEWS, axis="DEPTH")
        self.assertFalse(listing.matches(depth, True, {"FRONT"}))


class ClickTest(unittest.TestCase):
    def test_a_click_adds_a_view_or_takes_it_out(self):
        self.assertEqual(listing.clicked((), "TOP"), {"TOP"})
        self.assertEqual(listing.clicked({"TOP"}, "BACK"), {"TOP", "BACK"})
        self.assertEqual(listing.clicked({"TOP", "BACK"}, "TOP"), {"BACK"})
        self.assertEqual(listing.clicked({"TOP"}, "TOP"), set())

    def test_all_takes_every_view_out(self):
        self.assertEqual(listing.clicked({"TOP", "BACK"}, "ALL"), set())


class RowsTest(unittest.TestCase):
    def test_neighbours_skip_the_guides_left_out(self):
        listed = [True, False, True]
        self.assertEqual(listing.neighbour(listed, 0, 1), 2)
        self.assertEqual(listing.neighbour(listed, 2, -1), 0)
        self.assertIsNone(listing.neighbour(listed, 2, 1))

    def test_the_nearest_listed_guide(self):
        self.assertEqual(listing.nearest([True, True, True], 1), 1)
        self.assertEqual(listing.nearest([True, False, False, True], 2), 3)
        self.assertEqual(listing.nearest([True, True], 2), 1)
        self.assertIsNone(listing.nearest([False], 0))

    def test_inverting_the_search_by_name_keeps_the_filters(self):
        listed = [True, True, False]
        found = [4, 0, 0]
        self.assertEqual(listing.row_flags(listed, [], False, False, 4), [4, 4, 0])
        self.assertEqual(listing.row_flags(listed, found, False, False, 4), [4, 0, 0])
        # Whether Blender flips the flags after or not, the same rows are drawn.
        for named, drawn in (([], [True, True, False]), (found, [False, True, False])):
            for flipped in (False, True):
                flags = listing.row_flags(listed, named, True, flipped, 4)
                self.assertEqual([bool(flag) != flipped for flag in flags], drawn)


if __name__ == "__main__":
    unittest.main()
