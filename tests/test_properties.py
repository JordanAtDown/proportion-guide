import sys
import tempfile
import unittest
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import proportion_guide  # noqa: E402
from proportion_guide import properties  # noqa: E402

ops = bpy.ops.proportion_guide


class GuideTest(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        proportion_guide.register()
        self.addCleanup(proportion_guide.unregister)

    @property
    def settings(self):
        return bpy.context.scene.proportion_guide

    def names(self):
        return [guide.name for guide in self.settings.guides]

    def add_cube(self):
        # Spans x -1..3, y -3..3, z 0..4.
        bpy.ops.mesh.primitive_cube_add(size=2.0, location=(1.0, 0.0, 2.0), scale=(2.0, 3.0, 2.0))

    def assert_vector(self, value, expected):
        for got, wanted in zip(value, expected, strict=True):
            self.assertAlmostEqual(got, wanted, places=5)

    def test_guide_fits_the_active_object(self):
        self.add_cube()
        ops.guide_add(axis="HEIGHT", kind="THIRDS")
        guide = self.settings.active_guide
        self.assert_vector((guide.start, guide.end), (0.0, 4.0))
        self.assert_vector(guide.extent_min, (-1.4, -3.6, -0.4))
        self.assert_vector(guide.extent_max, (3.4, 3.6, 4.4))
        shown = (guide.show_front, guide.show_back, guide.show_right, guide.show_left)
        self.assertEqual(shown, (True,) * 4)
        self.assert_vector(guide.box_min, (-1.0, -3.0, 0.0))
        self.assert_vector(guide.box_max, (3.0, 3.0, 4.0))
        self.assertFalse(guide.free_view)

    def test_guide_without_object_stands_on_the_cursor(self):
        bpy.context.scene.cursor.location = (0.0, 0.0, 3.0)
        ops.guide_add(axis="WIDTH", kind="LINE")
        guide = self.settings.active_guide
        self.assertAlmostEqual(guide.start, 0.0)
        self.assertEqual((guide.show_front, guide.show_back, guide.show_top), (True, True, False))
        self.assertEqual({"CANCELLED"}, ops.guide_fit())

    def test_new_guides_go_on_top_and_can_be_reordered(self):
        ops.guide_add(axis="HEIGHT", kind="HALF")
        ops.guide_add(axis="HEIGHT", kind="THIRDS")
        ops.guide_add(axis="HEIGHT", kind="HALF")
        self.assertEqual(self.names(), ["Height Half.001", "Height Thirds", "Height Half"])
        colors = {tuple(guide.color) for guide in self.settings.guides}
        self.assertEqual(len(colors), 3)

        self.assertEqual({"CANCELLED"}, ops.guide_move(direction="UP"))
        ops.guide_move(direction="DOWN")
        self.assertEqual(self.names(), ["Height Thirds", "Height Half.001", "Height Half"])
        self.assertEqual(self.settings.active_guide.name, "Height Half.001")

        ops.set_all_visible(visible=False)
        self.assertFalse(any(guide.visible for guide in self.settings.guides))
        for _ in range(3):
            ops.guide_remove()
        self.assertIsNone(self.settings.active_guide)
        self.assertFalse(ops.guide_remove.poll())

    def test_bars_of_successive_guides_do_not_overlap(self):
        self.add_cube()
        for kind in ("HALF", "LINE", "THIRDS"):
            ops.guide_add(axis="HEIGHT", kind=kind)
        thirds, line, half = self.settings.guides
        self.assertEqual({half.bar, thirds.bar}, {"MAX"})
        self.assertAlmostEqual(line.extent_max[0], half.extent_max[0])
        # A quarter of the cube's width further out.
        self.assertAlmostEqual(thirds.extent_max[0] - half.extent_max[0], 1.0, places=5)
        ops.guide_add(axis="WIDTH", kind="THIRDS")
        self.assertEqual(self.settings.active_guide.bar, "MIN")

    def test_guide_in_parts_has_between_two_and_six(self):
        ops.guide_add(axis="WIDTH", kind="PARTS")
        guide = self.settings.active_guide
        self.assertEqual((guide.name, guide.parts, guide.bar), ("Width Parts", 4, "MIN"))
        guide.parts = 40
        self.assertEqual(guide.parts, 6)
        guide.parts = 0
        self.assertEqual(guide.parts, 2)

    def test_default_name_follows_the_kind(self):
        ops.guide_add(axis="DEPTH", kind="HALF")
        guide = self.settings.active_guide
        guide.kind = "THIRDS"
        self.assertEqual(guide.name, "Depth Thirds")
        guide.name = "Face"
        guide.kind = "LINE"
        self.assertEqual(guide.name, "Face")

    def test_guides_of_an_older_file_keep_showing_in_the_same_views(self):
        guide = self.settings.guides.add()
        # All that version 1.1 wrote about the views.
        guide.show_front, guide.show_side, guide.show_top = False, True, False
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "older.blend")
            bpy.ops.wm.save_as_mainfile(filepath=path)
            bpy.ops.wm.open_mainfile(filepath=path)
        guide = self.settings.guides[0]
        shown = (guide.show_back, guide.show_right, guide.show_left, guide.show_bottom)
        self.assertEqual(shown, (False, True, True, False))
        # What has been chosen since is left alone.
        guide.show_left = False
        properties.upgrade(bpy.context.scene)
        self.assertFalse(guide.show_left)

    def test_saved_with_the_blend_file(self):
        ops.guide_add(axis="HEIGHT", kind="HALF")
        guide = self.settings.active_guide
        guide.label_first = "Eyeline"
        guide.color = (0.25, 0.5, 0.75)
        guide.end = 2.5
        guide.part_text = "one eye"
        ops.guide_add(axis="WIDTH", kind="PARTS")
        self.settings.active_guide.parts = 5
        self.settings.active_guide.label_fourth = "Ear"
        self.settings.active_guide_index = 1
        self.assertEqual(self.settings.text_background, 0.0)
        self.settings.text_size = 18
        self.settings.text_background = 0.5
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "guides.blend")
            bpy.ops.wm.save_as_mainfile(filepath=path)
            bpy.ops.wm.read_factory_settings(use_empty=True)
            self.assertEqual(len(self.settings.guides), 0)
            bpy.ops.wm.open_mainfile(filepath=path)
            guide = self.settings.active_guide
            self.assertEqual((guide.kind, guide.label_first), ("HALF", "Eyeline"))
            self.assertEqual(guide.part_text, "one eye")
            parts = self.settings.guides[0]
            self.assertEqual((parts.kind, parts.parts, parts.label_fourth), ("PARTS", 5, "Ear"))
            self.assertAlmostEqual(guide.end, 2.5)
            self.assertEqual((self.settings.text_size, self.settings.text_background), (18, 0.5))
            self.assert_vector(guide.color, (0.25, 0.5, 0.75))
        self.assertEqual(len(bpy.context.scene.objects), 0)


if __name__ == "__main__":
    unittest.main()
