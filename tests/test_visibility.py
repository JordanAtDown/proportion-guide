import sys
import tempfile
import unittest
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import proportion_guide  # noqa: E402
from proportion_guide import viewports  # noqa: E402
from proportion_guide.core.visibility import ViewVisibility  # noqa: E402

ops = bpy.ops.proportion_guide


def window():
    return bpy.context.window_manager.windows[0]


class ViewVisibilityTest(unittest.TestCase):
    def test_a_view_that_chose_nothing_follows_the_guide(self):
        view = ViewVisibility()
        self.assertEqual((view.shows("a", True), view.shows("a", False)), (True, False))

    def test_a_guide_set_alone_leaves_the_others(self):
        view = ViewVisibility()
        view.set("a", False)
        self.assertEqual((view.shows("a", True), view.shows("b", True)), (False, True))

    def test_hiding_all_holds_for_the_guides_to_come(self):
        view = ViewVisibility(overrides={"a": True})
        view.set_all(False)
        self.assertEqual((view.shows("a", True), view.shows("new", True)), (False, False))
        view.set_all(True)
        self.assertTrue(view.shows("a", False))

    def test_saved_as_plain_data(self):
        view = ViewVisibility(False, {"a": True})
        restored = ViewVisibility.from_data(view.to_data())
        self.assertEqual((restored.default, restored.overrides), (False, {"a": True}))


class ViewportsTest(unittest.TestCase):
    def setUp(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        proportion_guide.register()
        self.addCleanup(proportion_guide.unregister)
        # A second 3D view, as when the user splits the screen.
        next(area for area in window().screen.areas if area.type == "OUTLINER").type = "VIEW_3D"

    @property
    def guides(self):
        return bpy.context.scene.proportion_guide.guides

    def areas(self):
        return [area for area in window().screen.areas if area.type == "VIEW_3D"]

    def run_in(self, area, operator, **arguments):
        """Run an operator as a button of the sidebar of a 3D view would."""
        with bpy.context.temp_override(window=window(), area=area):
            return operator(**arguments)

    def click_eye(self, area, index):
        """Toggle the eye of a guide in the list of a 3D view."""
        with bpy.context.temp_override(window=window(), area=area):
            guide = self.guides[index]
            guide.shown_here = not guide.shown_here

    def shown(self):
        """What each of the two views shows: for each, a flag by guide."""
        return [
            [viewports.shows(area.spaces.active, guide) for guide in self.guides]
            for area in self.areas()
        ]

    def test_hiding_all_applies_to_one_view(self):
        ops.guide_add(kind="HALF")
        clean, _other = self.areas()
        self.run_in(clean, ops.set_all_visible, visible=False)
        self.assertEqual(self.shown(), [[False], [True]])
        self.assertTrue(self.guides[0].visible)

    def test_a_new_guide_shows_where_it_is_added_but_not_in_a_clean_view(self):
        ops.guide_add(kind="HALF")
        clean, other = self.areas()
        self.run_in(clean, ops.set_all_visible, visible=False)
        self.run_in(other, ops.guide_add, kind="THIRDS")
        self.assertEqual(self.shown(), [[False, False], [True, True]])
        self.run_in(clean, ops.guide_add, kind="LINE")
        # New guides go on top of the list.
        self.assertEqual(self.shown(), [[True, False, False], [True, True, True]])

    def test_the_eye_applies_to_one_view(self):
        ops.guide_add(kind="HALF")
        first, _second = self.areas()
        self.click_eye(first, 0)
        self.assertEqual(self.shown(), [[False], [True]])
        self.click_eye(first, 0)
        self.assertEqual(self.shown(), [[True], [True]])

    def test_a_hidden_guide_of_an_older_file_can_be_shown_in_one_view(self):
        ops.guide_add(kind="HALF")
        guide = self.guides[0]
        guide.uid, guide.visible = "", False
        self.assertEqual(self.shown(), [[False], [False]])
        first, _second = self.areas()
        self.click_eye(first, 0)
        self.assertEqual(self.shown(), [[True], [False]])
        self.assertTrue(guide.uid)

    def test_undo_restores_what_a_view_showed(self):
        ops.guide_add(kind="HALF")
        clean, _other = self.areas()
        bpy.ops.ed.undo_push(message="Shown")
        self.run_in(clean, ops.set_all_visible, visible=False)
        bpy.ops.ed.undo_push(message="Hidden")
        bpy.ops.ed.undo()
        self.assertEqual(self.shown(), [[True], [True]])

    def test_each_view_is_saved_with_the_blend_file(self):
        ops.guide_add(kind="HALF")
        ops.guide_add(kind="THIRDS")
        clean, other = self.areas()
        self.run_in(clean, ops.set_all_visible, visible=False)
        self.click_eye(other, 1)
        expected = [[False, False], [True, False]]
        self.assertEqual(self.shown(), expected)
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "views.blend")
            bpy.ops.wm.save_as_mainfile(filepath=path)
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.wm.open_mainfile(filepath=path)
            self.assertEqual(self.shown(), expected)


if __name__ == "__main__":
    unittest.main()
