import sys
import unittest
from pathlib import Path

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide.core import screen  # noqa: E402


class StrokeTest(unittest.TestCase):
    def test_straight_lines_fill_whole_pixels(self):
        self.assertEqual(
            screen.stroke((10.2, 5.4), (90.7, 5.6), 1),
            [(10, 5), (91, 5), (91, 6), (10, 6)],
        )
        self.assertEqual(
            screen.stroke((5.5, 90.0), (5.5, 10.0), 1),
            [(5, 10), (5, 90), (6, 90), (6, 10)],
        )

    def test_a_slanted_segment_is_not_straight(self):
        self.assertTrue(screen.straight((0, 5.0), (90, 5.2)))
        self.assertTrue(screen.straight((5, 0), (5, 90)))
        self.assertFalse(screen.straight((0, 0), (90, 4)))

    def test_shadow_goes_around_the_line(self):
        self.assertEqual(
            screen.stroke((10, 5.5), (90, 5.5), 1, grow=1),
            [(9, 4), (91, 4), (91, 7), (9, 7)],
        )

    def test_slanted_line_keeps_its_width(self):
        corners = screen.stroke((0.0, 0.0), (30.0, 40.0), 5)
        first, last = corners[0], corners[3]
        self.assertAlmostEqual(((first[0] - last[0]) ** 2 + (first[1] - last[1]) ** 2) ** 0.5, 5)

    def test_line_and_bar_stop_on_the_same_pixel(self):
        # A line ending on a bar, both lengthened by half their width.
        for width in (1, 2, 3):
            for x, y in ((90.0, 50.0), (90.3, 50.7), (90.5, 50.5)):
                with self.subTest(width=width, corner=(x, y)):
                    line = screen.stroke(*screen.extend((10.0, y), (x, y), after=width / 2), width)
                    bar = screen.stroke(*screen.extend((x, 10.0), (x, y), after=width / 2), width)
                    self.assertEqual(max(px for px, _py in line), max(px for px, _py in bar))
                    self.assertEqual(max(py for _px, py in line), max(py for _px, py in bar))


class ShapeTest(unittest.TestCase):
    def test_extend_past_either_end(self):
        self.assertEqual(screen.extend((0, 0), (10, 0), after=5), ((0, 0), (15, 0)))
        self.assertEqual(screen.extend((0, 0), (0, 10), before=2), ((0, -2), (0, 10)))

    def test_beside_goes_right_or_up_along_a_segment(self):
        self.assertEqual(screen.beside((5, 5), (10, 0), (0, 0), 2), (7, 5))
        self.assertEqual(screen.beside((5, 5), (0, 10), (0, 0), 2), (5, 7))
        self.assertEqual(screen.beside((5, 5), (1, 1), (1, 1), 2), (7, 5))

    def test_rounded_rectangle_stays_inside_its_box(self):
        points = screen.rounded_rectangle(10, 20, 40, 16, 5)
        self.assertAlmostEqual(min(x for x, _y in points), 10)
        self.assertAlmostEqual(max(x for x, _y in points), 50)
        self.assertAlmostEqual(min(y for _x, y in points), 20)
        self.assertAlmostEqual(max(y for _x, y in points), 36)

    def test_chevron_points_where_asked(self):
        first, second = screen.chevron((10, 20), (0, 1), 3)
        self.assertEqual((first[1], second[0]), ((10, 20), (10, 20)))
        self.assertEqual({first[0], second[1]}, {(7, 17), (13, 17)})


if __name__ == "__main__":
    unittest.main()
