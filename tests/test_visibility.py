import sys
import tempfile
import unittest
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import proportion_guide  # noqa: E402
from proportion_guide import viewports  # noqa: E402
from proportion_guide.core.choices import ViewChoices  # noqa: E402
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


class ViewChoicesTest(unittest.TestCase):
    def test_saved_as_plain_data(self):
        choices = ViewChoices(ViewVisibility(False, {"a": True}), {"TOP", "BACK"})
        restored = ViewChoices.from_data(choices.to_data())
        self.assertEqual(restored.filters, {"TOP", "BACK"})
        self.assertEqual(restored.visibility.overrides, {"a": True})

    def test_data_saved_before_the_filters_reads_as_none_chosen(self):
        restored = ViewChoices.from_data({"default": False, "guides": {"a": True}})
        self.assertEqual(restored.filters, frozenset())
        self.assertFalse(restored.visibility.default)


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

    def listed(self):
        """What the list of each of the two views has: for each, the kinds of its guides."""
        settings = bpy.context.scene.proportion_guide
        return [
            [
                guide.kind
                for guide, kept in zip(
                    self.guides, viewports.listed(area.spaces.active, settings), strict=True
                )
                if kept
            ]
            for area in self.areas()
        ]

    def add_for_filters(self):
        """A guide of the front, a volume, and a guide of the top: the last added comes first."""
        ops.guide_add(kind="HALF", view="FRONT")
        ops.guide_add(kind="SPHERE")
        ops.guide_add(kind="THIRDS", view="TOP")
        # Added from above, it is on in all six views.
        top = self.guides[0]
        top.show_front = top.show_back = top.show_right = top.show_left = False

    @property
    def active(self):
        return bpy.context.scene.proportion_guide.active_guide.kind

    def test_a_filter_lists_and_shows_less_in_one_view_only(self):
        self.add_for_filters()
        first, _second = self.areas()
        every = ["THIRDS", "SPHERE", "HALF"]
        self.run_in(first, ops.list_filter, view_filter="TOP")
        self.assertEqual(self.listed(), [["THIRDS"], every])
        self.assertEqual(self.shown(), [[True, False, False], [True, True, True]])
        self.run_in(first, ops.list_filter, view_filter="FRONT")
        self.assertEqual(self.listed(), [["THIRDS", "HALF"], every])
        self.run_in(first, ops.list_filter, view_filter="TOP")
        self.assertEqual(self.listed(), [["HALF"], every])
        self.run_in(first, ops.list_filter, view_filter="ALL")
        self.assertEqual(self.listed(), [every, every])
        self.assertEqual(self.shown(), [[True] * 3, [True] * 3])

    def test_the_six_views_together_bring_the_volumes_back(self):
        self.add_for_filters()
        first, _second = self.areas()
        for view in ("FRONT", "BACK", "RIGHT", "LEFT", "TOP"):
            self.run_in(first, ops.list_filter, view_filter=view)
        self.assertEqual(self.listed()[0], ["THIRDS", "HALF"])
        self.run_in(first, ops.list_filter, view_filter="BOTTOM")
        self.assertEqual(self.listed()[0], ["THIRDS", "SPHERE", "HALF"])

    def test_a_filter_leaves_the_eyes_as_they_are(self):
        self.add_for_filters()
        first, _second = self.areas()
        self.click_eye(first, 1)
        self.run_in(first, ops.list_filter, view_filter="TOP")
        with bpy.context.temp_override(window=window(), area=first):
            self.assertEqual([guide.shown_here for guide in self.guides], [True, False, True])
        self.run_in(first, ops.list_filter, view_filter="ALL")
        self.assertEqual(self.shown()[0], [True, False, True])

    def test_the_active_guide_left_out_gives_way_to_the_first_listed(self):
        self.add_for_filters()
        first, _second = self.areas()
        self.assertEqual(self.active, "THIRDS")
        self.run_in(first, ops.list_filter, view_filter="FRONT")
        self.assertEqual(self.active, "HALF")
        # Listed still: it stays active.
        self.run_in(first, ops.list_filter, view_filter="TOP")
        self.assertEqual(self.active, "HALF")

    def test_a_guide_added_out_of_the_filters_removes_them(self):
        self.add_for_filters()
        first, _second = self.areas()
        self.run_in(first, ops.list_filter, view_filter="FRONT")
        self.run_in(first, ops.guide_add, kind="LINE", view="FRONT")  # kept: the filters stay
        self.assertEqual(self.listed()[0], ["LINE", "HALF"])
        self.run_in(first, ops.guide_add, kind="CUBE")  # a volume is not: they go
        self.assertEqual(len(self.listed()[0]), 5)

    def test_moving_and_deleting_go_by_the_listed_guides(self):
        # Two guides of the front around one of the top.
        ops.guide_add(kind="HALF", view="FRONT")
        ops.guide_add(kind="CIRCLE", view="TOP")
        top = self.guides[0]
        top.show_front = top.show_back = top.show_right = top.show_left = False
        ops.guide_add(kind="THIRDS", view="FRONT")
        first, _second = self.areas()
        self.run_in(first, ops.list_filter, view_filter="FRONT")
        self.run_in(first, ops.guide_move, direction="DOWN")
        self.assertEqual([guide.kind for guide in self.guides], ["CIRCLE", "HALF", "THIRDS"])
        self.assertEqual(self.active, "THIRDS")
        self.assertEqual(self.run_in(first, ops.guide_move, direction="DOWN"), {"CANCELLED"})
        self.run_in(first, ops.guide_remove)
        self.assertEqual(self.active, "HALF")

    def test_undo_restores_the_filters(self):
        self.add_for_filters()
        first, _second = self.areas()
        bpy.ops.ed.undo_push(message="Listed")
        self.run_in(first, ops.list_filter, view_filter="FRONT")
        bpy.ops.ed.undo_push(message="Filtered")
        bpy.ops.ed.undo()
        self.assertEqual(len(self.listed()[0]), 3)

    def test_the_filters_are_saved_with_the_blend_file(self):
        self.add_for_filters()
        first, _second = self.areas()
        self.run_in(first, ops.list_filter, view_filter="FRONT")
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "filters.blend")
            bpy.ops.wm.save_as_mainfile(filepath=path)
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.wm.open_mainfile(filepath=path)
            self.assertEqual(self.listed(), [["HALF"], ["THIRDS", "SPHERE", "HALF"]])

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
