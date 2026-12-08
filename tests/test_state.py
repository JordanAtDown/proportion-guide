import re
import sys
import unittest
from pathlib import Path

import bpy  # noqa: F401  (must be loaded before the extension)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from proportion_guide.core.choices import ViewChoices  # noqa: E402
from proportion_guide.properties import ProportionGuideSettings  # noqa: E402


def listed(heading):
    """The names in the first column of the table under a heading of `docs/state.md`."""
    text = (ROOT / "docs" / "state.md").read_text(encoding="utf-8")
    table = text.split(heading, 1)[1].split("\n\n")[1]
    return set(re.findall(r"^\| `(\w+)`", table, re.MULTILINE))


class DocumentationTest(unittest.TestCase):
    """What keeps the scope of every setting written down."""

    def test_every_field_of_the_scene_is_listed(self):
        self.assertEqual(listed("**The scene** ("), set(ProportionGuideSettings.__annotations__))

    def test_every_key_of_a_view_is_listed(self):
        self.assertEqual(listed("**A 3D view** ("), set(ViewChoices().to_data()))


if __name__ == "__main__":
    unittest.main()
