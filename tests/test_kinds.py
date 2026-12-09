import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide import kinds  # noqa: E402
from proportion_guide.core import pictograms  # noqa: E402
from proportion_guide.kinds import Dimension, base  # noqa: E402
from proportion_guide.ui import handles  # noqa: E402


class RegistryTest(unittest.TestCase):
    def test_kinds_keep_the_order_saved_files_rely_on(self):
        # The enum is stored as numbers: only ever add to the end of this list.
        ids = [kind.id for kind in kinds.all_kinds()]
        self.assertEqual(
            ids,
            [
                "LINE",
                "HALF",
                "THIRDS",
                "PARTS",
                "CIRCLE",
                "SPHERE",
                "CROSS",
                "CUBE",
                "TILT",
                "TRIANGLE",
                "QUAD",
            ],
        )

    def test_every_kind_has_what_the_sidebar_needs(self):
        for kind in kinds.all_kinds():
            with self.subTest(kind=kind.id):
                self.assertIn(f"kind.{kind.id}", pictograms.ICONS)
                self.assertTrue(kind.label and kind.description)
                self.assertIs(kinds.get(kind.id), kind)
                self.assertIn(kind, kind.siblings())
                for key in kind.handle_help:
                    self.assertIn(key, handles.GRIP_OF)

    def test_kinds_are_found_from_their_guide(self):
        self.assertIs(kinds.of(SimpleNamespace(kind="THIRDS")), kinds.get("THIRDS"))

    def test_each_dimension_has_its_row_of_buttons_with_the_line_first(self):
        rows = {
            dimension: [kind.id for kind in kinds.buttons(dimension)] for dimension in Dimension
        }
        self.assertEqual(
            rows,
            {
                Dimension.FLAT: ["TILT", "HALF", "THIRDS", "PARTS", "CIRCLE", "TRIANGLE"],
                Dimension.VOLUME: ["SPHERE", "CUBE", "QUAD"],
            },
        )
        for dimension, group in kinds.by_dimension():
            self.assertTrue(all(kind.dimension is dimension for kind in group))
            self.assertCountEqual(
                kinds.buttons(dimension), [kind for kind in group if kind.addable]
            )

    def test_only_kinds_stored_alike_can_be_turned_into_each_other(self):
        for kind in kinds.all_kinds():
            with self.subTest(kind=kind.id):
                family = [other for other in kinds.all_kinds() if other.family == kind.family]
                offered = [other for other in family if other is kind or not other.retired]
                self.assertEqual(kind.siblings(), offered)
        for alone in ("CIRCLE", "CROSS", "TILT", "TRIANGLE", "SPHERE", "CUBE", "QUAD"):
            self.assertEqual(kinds.get(alone).siblings(), [kinds.get(alone)])

    def test_the_kinds_of_older_files_are_no_longer_offered(self):
        self.assertEqual([kind.id for kind in kinds.all_kinds() if kind.retired], ["LINE", "CROSS"])
        self.assertFalse(kinds.get("LINE").addable or kinds.get("CROSS").addable)
        self.assertEqual(
            [kind.id for kind in kinds.get("HALF").siblings()], ["HALF", "THIRDS", "PARTS"]
        )
        # A guide that is a single horizontal or vertical line can still become a division.
        self.assertEqual(
            [kind.id for kind in kinds.get("LINE").siblings()], ["LINE", "HALF", "THIRDS", "PARTS"]
        )

    def test_the_line_and_the_crosses_of_older_files_count_their_lines_apart(self):
        fields = {kind.id: kind.lines_field for kind in kinds.all_kinds() if kind.lines_field}
        self.assertEqual(fields, {"TILT": "line_count", "CROSS": "cross_line_count"})

    def test_what_the_sidebar_offers_follows_the_kind(self):
        def offers(kind):
            return tuple(
                name
                for name in (
                    "views",
                    "direction",
                    "bar",
                    "parts",
                    "rings",
                    "inner",
                    "closed",
                    "isosceles",
                    "median",
                    "sides",
                    "back",
                )
                if getattr(kind, f"uses_{name}")
            )

        lines = ("views", "direction", "bar")
        expected = {
            "LINE": ("views", "direction"),
            "HALF": lines,
            "THIRDS": lines,
            "PARTS": (*lines, "parts"),
            "CIRCLE": ("views", "rings", "inner"),
            "CROSS": ("views",),
            "TILT": ("views",),
            "TRIANGLE": ("views", "closed", "isosceles"),
            "SPHERE": ("median", "sides", "back"),
            "CUBE": ("median", "back"),
            "QUAD": ("back",),
        }
        self.assertEqual({kind.id: offers(kind) for kind in kinds.all_kinds()}, expected)

    def test_a_kind_with_a_far_side_says_which_volume_its_button_shows(self):
        signs = {kind.id: kind.back_sign for kind in kinds.all_kinds() if kind.uses_back}
        self.assertEqual(signs, {"SPHERE": "ball", "CUBE": "box", "QUAD": "quad"})

    def test_the_centers_of_volumes_crosses_and_triangles_can_be_moved_along_an_axis(self):
        # A volume has no plane of its own; the other 2D guides are moved in theirs.
        for kind in kinds.all_kinds():
            with self.subTest(kind=kind.id):
                flat = ("CROSS", "TILT", "TRIANGLE")
                held = kind.dimension is Dimension.VOLUME or kind.id in flat
                wanted = {"CENTER"} if held else set()
                if kind.id == "QUAD":  # its corners go anywhere in space
                    wanted |= {"CORNER_1", "CORNER_2", "CORNER_3", "CORNER_4"}
                self.assertEqual(set(kind.axis_handles), wanted)
                self.assertLessEqual(set(kind.axis_handles), set(kind.handle_help))

    def test_only_the_grips_that_set_an_angle_go_by_steps(self):
        for kind in kinds.all_kinds():
            with self.subTest(kind=kind.id):
                ends = ("LEFT_END", "RIGHT_END", "TIP")
                wanted = dict.fromkeys(ends, "5°") if kind.id == "TRIANGLE" else {}
                self.assertEqual(kind.snapped_handles, wanted)
                self.assertLessEqual(set(kind.snapped_handles), set(kind.handle_help))

    def test_only_the_corners_of_a_triangle_and_the_sides_of_a_volume_can_be_freed(self):
        freed = {kind.id: set(kind.free_handles) for kind in kinds.all_kinds() if kind.free_handles}
        sides = {f"{size}{end}" for size in ("WIDTH", "DEPTH", "HEIGHT") for end in ("", "_LOW")}
        self.assertEqual(
            freed,
            {"TRIANGLE": {"LEFT_END", "RIGHT_END", "TIP"}, "SPHERE": sides, "CUBE": sides},
        )

    def test_default_names(self):
        self.assertEqual(kinds.get("THIRDS").default_name("Horizontal"), "Horizontal Thirds")
        self.assertEqual(kinds.get("CIRCLE").default_name("Horizontal"), "Circle")
        self.assertEqual(kinds.get("SPHERE").default_name("Vertical"), "Sphere")
        self.assertEqual(kinds.get("CUBE").default_name("Vertical"), "Cube")
        self.assertEqual(kinds.get("QUAD").default_name("Vertical"), "Quad")
        self.assertEqual(kinds.get("TILT").default_name("Vertical"), "Line")

    def test_handle_keys_are_listed_once_with_their_help(self):
        keys = kinds.handle_keys()
        self.assertEqual(
            keys,
            (
                "START",
                "END",
                "MIN",
                "MAX",
                "BAR",
                "CENTER",
                "RADIUS",
                "WIDTH",
                "WIDTH_LOW",
                "DEPTH",
                "DEPTH_LOW",
                "HEIGHT",
                "HEIGHT_LOW",
                "SIZE",
                "LENGTH",
                "TOP",
                "LEFT_END",
                "RIGHT_END",
                "TIP",
                "CORNER_1",
                "CORNER_2",
                "CORNER_3",
                "CORNER_4",
            ),
        )
        for key in keys:
            self.assertTrue(kinds.describe_handle(key))


class StressedLinesTest(unittest.TestCase):
    def test_a_drawing_is_split_into_the_lines_a_handle_changes_and_the_others(self):
        point = (0.0, 0.0, 0.0)
        drawing = base.Drawing(
            (base.Segment(point, point, tag="a"), base.Segment(point, point, tag="b")),
            (base.Curve((point,), True, "a"), base.Curve((point,), True, "")),
        )
        linked, others = drawing.stressed(frozenset({"a"}))
        self.assertEqual([line.tag for line in linked.segments + linked.curves], ["a", "a"])
        self.assertEqual([line.tag for line in others.segments + others.curves], ["b", ""])
        linked, others = drawing.stressed(frozenset({base.ALL}))
        self.assertEqual((len(linked.segments), len(linked.curves)), (2, 2))
        self.assertEqual((others.segments, others.curves), ((), ()))

    def test_a_handle_changes_every_line_unless_its_kind_says_otherwise(self):
        for kind in kinds.all_kinds():
            with self.subTest(kind=kind.id):
                self.assertLessEqual(set(kind.handle_lines), set(kind.handle_help))
                for key in kind.handle_help:
                    wanted = kind.handle_lines.get(key, {base.ALL})
                    self.assertEqual(kind.lines_of(key), wanted)
                    self.assertTrue(kind.lines_of(key))


class NewKindTest(unittest.TestCase):
    """A kind is added by writing a class and registering it: nothing else needs to know."""

    def test_a_new_kind_joins_the_registry_with_its_dimension(self):
        class Pyramid(kinds.VolumeKind):
            id = "PYRAMID"
            label = "Pyramid"
            description = "A pyramid"
            family = "pyramid"
            handle_help = {"CENTER": "Move"}

            def frame(self, guide, guides, box): ...
            def follow(self, guide, before, after): ...
            def drawing(self, guide, sight):
                return kinds.Drawing()

            def label_fields(self, guide):
                return ()

            def label_titles(self, guide):
                return ()

            def handles(self, guide, sight):
                return {}

            def recenter(self, guide, box): ...
            def snapshot(self, guide): ...
            def restore(self, guide, saved): ...
            def drag_plane(self, guide, sight, anchor): ...
            def drag(self, guide, sight, handle, saved, moved): ...
            def in_front(self, guide, sight, point, tag):
                return True

        kinds.register(Pyramid)
        self.addCleanup(base._REGISTRY.pop, "PYRAMID")
        self.assertIs(kinds.get("PYRAMID").dimension, Dimension.VOLUME)
        self.assertEqual(kinds.by_dimension()[1][1][-1].id, "PYRAMID")
        self.assertIsNotNone(
            kinds.get("PYRAMID").sight(SimpleNamespace(visible=True), (0, 1, 0), None)
        )
        with self.assertRaises(ValueError):
            kinds.register(Pyramid)


if __name__ == "__main__":
    unittest.main()
