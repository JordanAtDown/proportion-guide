import sys
import unittest
from pathlib import Path

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import proportion_guide  # noqa: E402


class RegistrationTest(unittest.TestCase):
    def test_register_unregister_twice(self):
        for _ in range(2):
            proportion_guide.register()
            proportion_guide.unregister()


if __name__ == "__main__":
    unittest.main()
