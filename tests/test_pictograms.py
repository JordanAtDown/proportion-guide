import sys
import unittest
from pathlib import Path

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide.core import geometry, listing, pictograms  # noqa: E402


class RasterTest(unittest.TestCase):
    def test_pixels_are_covered_as_much_as_the_shapes_reach_into_them(self):
        # Two pixels a side: the bottom left one filled, half of the one to its right.
        square = [([(0, 0), (12, 0), (12, 8), (0, 8)], 0.5)]
        values = pictograms.raster(square, 2)
        self.assertEqual(values[:8], [0.5, 0.5, 0.5, 1.0, 0.25, 0.25, 0.25, 0.5])
        self.assertEqual(values[8:], [0.0] * 8)

    def test_every_button_has_an_icon_of_its_own_within_the_square(self):
        for name, shapes in pictograms.ICONS.items():
            with self.subTest(icon=name):
                for corners, _grey in shapes:
                    for point in corners:
                        self.assertTrue(all(0 <= value <= pictograms.GRID for value in point))
        drawn = {tuple(pictograms.raster(shapes, 16)) for shapes in pictograms.ICONS.values()}
        self.assertEqual(len(drawn), len(pictograms.ICONS))
        for view in geometry.NORMAL_INDEX:
            self.assertIn(f"view.{view}", pictograms.ICONS)
        for name in listing.FILTERS:
            self.assertIn(f"view.{name}", pictograms.ICONS)


if __name__ == "__main__":
    unittest.main()
