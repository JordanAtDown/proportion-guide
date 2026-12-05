import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide import geometry  # noqa: E402


def guide(**values):
    defaults = dict(
        axis="HEIGHT",
        kind="THIRDS",
        visible=True,
        show_front=True,
        show_side=True,
        show_top=True,
        color=(1.0, 0.0, 0.0),
        start=0.0,
        end=3.0,
        extent_min=[-1.0, -2.0, 0.0],
        extent_max=[1.0, 4.0, 6.0],
        label_start="Chin",
        label_first="Nose",
        label_second="Brows",
        label_end="Hairline",
        bar="NONE",
        show_fractions=True,
    )
    return SimpleNamespace(**(defaults | values))


class PositionTest(unittest.TestCase):
    def test_bounds_are_lines_too(self):
        self.assertEqual(geometry.positions("LINE", 1.0, 3.0), [1.0])
        self.assertEqual(geometry.positions("HALF", 1.0, 3.0), [1.0, 2.0, 3.0])
        self.assertEqual(geometry.positions("THIRDS", 0.0, 3.0), [0.0, 1.0, 2.0, 3.0])

    def test_bounds_given_backwards_keep_their_order(self):
        self.assertEqual(geometry.positions("HALF", 3.0, 1.0), [3.0, 2.0, 1.0])


class LineTest(unittest.TestCase):
    def test_heights_show_in_front_and_side_views(self):
        front = geometry.guide_lines(guide(), "FRONT")
        self.assertEqual([line.name for line in front], ["Chin", "Nose", "Brows", "Hairline"])
        self.assertEqual((front[1].start, front[1].end), ((-1.0, 1.0, 1.0), (1.0, 1.0, 1.0)))
        side = geometry.guide_lines(guide(), "SIDE")
        self.assertEqual((side[1].start, side[1].end), ((0.0, -2.0, 1.0), (0.0, 4.0, 1.0)))
        self.assertEqual(geometry.guide_lines(guide(), "TOP"), [])

    def test_width_lines_run_up_in_front_and_back_from_the_top(self):
        width = guide(axis="WIDTH", kind="LINE", start=0.5)
        (front,) = geometry.guide_lines(width, "FRONT")
        self.assertEqual((front.start, front.end), ((0.5, 1.0, 0.0), (0.5, 1.0, 6.0)))
        (top,) = geometry.guide_lines(width, "TOP")
        self.assertEqual((top.start, top.end), ((0.5, -2.0, 3.0), (0.5, 4.0, 3.0)))
        self.assertEqual(geometry.guide_lines(width, "SIDE"), [])

    def test_hidden_guide_or_view(self):
        self.assertEqual(geometry.guide_lines(guide(visible=False), "FRONT"), [])
        self.assertEqual(geometry.guide_lines(guide(show_side=False), "SIDE"), [])


class FitTest(unittest.TestCase):
    def test_bounds_follow_the_box_and_lines_reach_past_it(self):
        start, end, low, high = geometry.fit("THIRDS", "HEIGHT", (-1, -2, 0), (1, 2, 10))
        self.assertEqual((start, end), (0, 10))
        self.assertEqual((low, high), ((-1.2, -2.4, -1.0), (1.2, 2.4, 11.0)))

    def test_a_single_line_goes_to_the_middle(self):
        start, _end, _low, _high = geometry.fit("LINE", "WIDTH", (2, 0, 0), (4, 1, 1))
        self.assertEqual(start, 3)

    def test_flat_dimension_gets_a_default_size(self):
        start, end, _low, _high = geometry.fit("HALF", "DEPTH", (0, 5, 0), (1, 5, 1))
        self.assertAlmostEqual(end - start, geometry.DEFAULT_SIZE[1])


class HandleTest(unittest.TestCase):
    def test_a_line_has_no_end_bound(self):
        line = guide(kind="LINE")
        self.assertEqual(set(geometry.handles(guide(), "FRONT")), {"START", "END", "MIN", "MAX"})
        self.assertEqual(set(geometry.handles(line, "FRONT")), {"START", "MIN", "MAX"})
        self.assertEqual(geometry.handles(guide(), "TOP"), {})

    def dragged(self, handle, moved, view="FRONT", **values):
        target = guide(**values)
        geometry.drag(target, view, handle, geometry.snapshot(target), moved)
        return target

    def test_bounds_move_along_the_guide_axis(self):
        target = self.dragged("END", (5.0, 5.0, 6.0), view="SIDE")
        self.assertEqual((target.start, target.end), (0.0, 9.0))

    def test_line_ends_move_in_the_viewed_direction_without_crossing(self):
        target = self.dragged("MAX", (0.0, 4.0, 1.0), view="SIDE")
        self.assertEqual(target.extent_max, [1.0, 8.0, 6.0])
        target = self.dragged("MIN", (9.0, 0.0, 0.0))
        self.assertEqual(target.extent_min, [1.0, -2.0, 0.0])

    def test_drags_are_measured_from_where_they_started_and_can_be_cancelled(self):
        target = guide()
        saved = geometry.snapshot(target)
        for height in (1.0, 2.0):
            geometry.drag(target, "FRONT", "END", saved, (0.0, 0.0, height))
        self.assertEqual(target.end, 5.0)
        geometry.restore(target, saved)
        self.assertEqual(geometry.snapshot(target), saved)


class BarTest(unittest.TestCase):
    dragged = HandleTest.dragged

    def test_the_bar_joins_the_bounds_at_one_end_of_the_lines(self):
        self.assertEqual(
            geometry.bar_segment(guide(bar="MAX"), "FRONT"), ((1.0, 1.0, 0.0), (1.0, 1.0, 3.0))
        )
        self.assertEqual(geometry.handles(guide(bar="MIN"), "FRONT")["BAR"], (-1.0, 1.0, 1.5))
        self.assertIsNone(geometry.bar_segment(guide(bar="NONE"), "FRONT"))
        self.assertIsNone(geometry.bar_segment(guide(bar="MAX", kind="LINE"), "FRONT"))

    def test_the_corner_on_the_bar_side_has_no_grip(self):
        self.assertEqual(
            set(geometry.handles(guide(bar="MAX"), "FRONT")), {"START", "END", "MIN", "BAR"}
        )
        self.assertEqual(
            set(geometry.handles(guide(bar="MIN"), "FRONT")), {"START", "END", "MAX", "BAR"}
        )

    def test_a_fraction_beside_each_part(self):
        texts = geometry.fractions(guide(bar="MAX"), "FRONT")
        self.assertEqual([text for text, _on_bar, _across in texts], ["1/3"] * 3)
        self.assertEqual(texts[0][1:], ((1.0, 1.0, 0.5), (-1.0, 1.0, 0.5)))
        self.assertEqual(geometry.fractions(guide(bar="MAX", show_fractions=False), "FRONT"), [])

    def test_dragging_the_bar_along_it_moves_the_whole_guide(self):
        target = self.dragged("BAR", (0.2, 0.0, 2.0), bar="MAX")
        self.assertEqual((target.start, target.end), (2.0, 5.0))
        self.assertEqual(target.extent_max, [1.0, 4.0, 6.0])

    def test_dragging_the_bar_away_changes_its_distance_only(self):
        target = self.dragged("BAR", (2.0, 0.0, 0.2), bar="MAX")
        self.assertEqual((target.start, target.end), (0.0, 3.0))
        self.assertEqual(target.extent_max, [3.0, 4.0, 6.0])
        target = self.dragged("BAR", (-2.0, 0.0, 0.0), bar="MIN")
        self.assertEqual(target.extent_min, [-3.0, -2.0, 0.0])

    def test_changing_sides_mirrors_the_lines_about_the_model(self):
        box = ((-0.5, -1.0, 0.0), (1.5, 1.0, 3.0))
        target = guide(bar="MAX", extent_min=[-1.0, -2.0, 0.0], extent_max=[4.0, 2.0, 6.0])
        geometry.set_bar(target, "OTHER", box)
        self.assertEqual(target.bar, "MIN")
        self.assertEqual(target.extent_min, [-3.0, -2.0, 0.0])
        self.assertEqual(target.extent_max, [2.0, 2.0, 6.0])
        geometry.set_bar(target, "MAX", box)
        self.assertEqual((target.bar, target.extent_max), ("MAX", [4.0, 2.0, 6.0]))

    def test_lines_stay_when_the_side_does_not_change_or_the_model_is_elsewhere(self):
        elsewhere = ((10.0, 10.0, 0.0), (11.0, 11.0, 1.0))
        for before, side, box in (
            ("MAX", "MAX", ((0, 0, 0), (3, 3, 3))),
            ("NONE", "MIN", ((0, 0, 0), (3, 3, 3))),
            ("MAX", "NONE", ((0, 0, 0), (3, 3, 3))),
            ("MAX", "MIN", elsewhere),
            ("MAX", "MIN", None),
        ):
            target = guide(bar=before)
            geometry.set_bar(target, side, box)
            self.assertEqual(target.bar, side)
            self.assertEqual(list(target.extent_min), [-1.0, -2.0, 0.0])
            self.assertEqual(list(target.extent_max), [1.0, 4.0, 6.0])

    def test_staggered_bars_go_further_out_across_the_axis(self):
        low, high = geometry.stagger("HEIGHT", (-6, -6, -6), (6, 6, 6), "MAX", 2)
        self.assertEqual((low, high), ((-6, -6, -6), (11.0, 11.0, 6)))


if __name__ == "__main__":
    unittest.main()
