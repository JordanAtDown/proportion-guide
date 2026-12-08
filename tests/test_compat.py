import sys
import unittest
from pathlib import Path

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide.ui import compat  # noqa: E402


class Layout:
    """Records what would be drawn, whatever the Blender running the tests."""

    def __init__(self, drawn=None):
        self.drawn = [] if drawn is None else drawn

    def split(self, **_options):
        return Layout(self.drawn)

    def label(self, text):
        self.drawn.append(("label", text))

    def prop(self, data, name, **options):
        self.drawn.append((name, options.get("placeholder")))


def drawn(version, heading, fields):
    layout = Layout()
    compat.for_version(version).titled_fields(layout, None, heading, fields)
    return layout.drawn


LINES = [("label_end", "Top"), ("label_start", "Bottom")]
NAME = [("label_start", "Name")]


class CompatTest(unittest.TestCase):
    def test_each_version_gets_the_newest_generation_it_reaches(self):
        for version, generation in (
            ((3, 6, 0), compat.Blender36),
            ((4, 0, 2), compat.Blender36),
            ((4, 1, 0), compat.Blender41),
            ((4, 4, 3), compat.Blender41),
            ((4, 5, 0), compat.Blender45),
            ((5, 3, 0), compat.Blender45),
        ):
            self.assertIs(type(compat.for_version(version)), generation, version)

    def test_blender_flips_the_rows_of_an_inverted_search_before_4_5(self):
        for version, flips in (((3, 6, 0), True), ((4, 2, 0), True), ((4, 5, 0), False)):
            blender = compat.for_version(version)
            self.assertEqual(blender.flips_list_flags(True), flips, version)
            self.assertFalse(blender.flips_list_flags(False), version)

    def test_titles_are_hints_where_blender_has_them(self):
        self.assertEqual(
            drawn((4, 1, 0), "Line Names", LINES), [("label_end", "Top"), ("label_start", "Bottom")]
        )

    def test_titles_are_labels_before_that(self):
        self.assertEqual(
            drawn((3, 6, 0), "Line Names", LINES),
            [("label", "Top"), ("label_end", None), ("label", "Bottom"), ("label_start", None)],
        )

    def test_a_field_named_as_its_heading_has_no_label(self):
        self.assertEqual(drawn((3, 6, 0), "Name", NAME), [("label_start", None)])


if __name__ == "__main__":
    unittest.main()
