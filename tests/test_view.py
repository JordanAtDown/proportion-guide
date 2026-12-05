import math
import sys
import unittest
from pathlib import Path

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide import view  # noqa: E402

# For each view: the axis it looks along, and a direction lying in its plane.
AXES = {
    "FRONT": ((0, 1, 0), (1, 0, 0)),
    "SIDE": ((1, 0, 0), (0, 0, 1)),
    "TOP": ((0, 0, 1), (0, 1, 0)),
}


def tilted(normal, across, degrees, side):
    angle = math.radians(degrees)
    return tuple(side * normal[i] * math.cos(angle) + across[i] * math.sin(angle) for i in range(3))


class FacingTest(unittest.TestCase):
    def test_from_both_sides_within_the_tolerance(self):
        for name, (normal, across) in AXES.items():
            for side in (1, -1):
                for degrees, expected in ((0.0, name), (0.9, name), (1.1, None), (45.0, None)):
                    with self.subTest(view=name, side=side, degrees=degrees):
                        direction = tilted(normal, across, degrees, side)
                        self.assertEqual(view.facing(direction), expected)


if __name__ == "__main__":
    unittest.main()
