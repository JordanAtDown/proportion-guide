import math
import sys
import tempfile
import unittest
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import proportion_guide  # noqa: E402
from proportion_guide import kinds, operators  # noqa: E402
from proportion_guide.core import geometry  # noqa: E402
from proportion_guide.core.view import Sight  # noqa: E402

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
        self.assertEqual(guide.target, bpy.context.active_object)
        self.assertTrue(guide.free_view)
        self.assertAlmostEqual(guide.free_distance, 0.2)
        self.assertAlmostEqual(math.degrees(guide.free_angle), 90, places=4)

    def test_guide_without_object_stands_on_the_cursor(self):
        bpy.context.scene.cursor.location = (0.0, 0.0, 3.0)
        ops.guide_add(axis="WIDTH", kind="LINE")
        guide = self.settings.active_guide
        self.assertAlmostEqual(guide.start, 0.0)
        self.assertEqual((guide.show_front, guide.show_right, guide.show_top), (True, True, False))
        self.assertIsNone(guide.target)

    def test_new_guides_go_on_top_and_can_be_reordered(self):
        ops.guide_add(axis="HEIGHT", kind="HALF")
        ops.guide_add(axis="HEIGHT", kind="THIRDS")
        ops.guide_add(axis="HEIGHT", kind="HALF")
        self.assertEqual(
            self.names(), ["Horizontal Half.001", "Horizontal Thirds", "Horizontal Half"]
        )
        colors = {tuple(guide.color) for guide in self.settings.guides}
        self.assertEqual(len(colors), 3)

        self.assertEqual({"CANCELLED"}, ops.guide_move(direction="UP"))
        ops.guide_move(direction="DOWN")
        self.assertEqual(
            self.names(), ["Horizontal Thirds", "Horizontal Half.001", "Horizontal Half"]
        )
        self.assertEqual(self.settings.active_guide.name, "Horizontal Half.001")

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
        self.assertEqual((guide.name, guide.parts, guide.bar), ("Vertical Custom", 4, "MIN"))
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

    def test_view_mode_is_chosen_as_one_setting(self):
        ops.guide_add(axis="HEIGHT", kind="HALF")
        guide = self.settings.active_guide
        self.assertEqual(guide.view_mode, "FREE")
        guide.view_mode = "FIXED"
        self.assertFalse(guide.free_view)

    def test_new_volumes_fade_their_far_side_and_those_of_older_files_do_not(self):
        ops.guide_add(kind="SPHERE")
        self.assertTrue(self.settings.active_guide.fade_back)
        self.assertFalse(self.settings.guides.add().fade_back)

    def test_fading_the_far_side_is_switched_without_losing_its_opacity(self):
        ops.guide_add(kind="CUBE")
        guide = self.settings.active_guide
        guide.back_opacity = 0.5
        ops.guide_fade_back()
        self.assertFalse(guide.fade_back)
        ops.guide_fade_back()
        self.assertTrue(guide.fade_back)
        self.assertEqual(guide.back_opacity, 0.5)

    def test_a_flat_guide_has_no_far_side_to_fade(self):
        ops.guide_add(kind="CIRCLE")
        self.assertFalse(self.settings.active_guide.fade_back)
        with self.assertRaises(RuntimeError):
            ops.guide_fade_back()

    def test_new_guides_are_unlocked_and_those_of_older_files_locked(self):
        ops.guide_add(axis="HEIGHT", kind="HALF")
        self.assertFalse(self.settings.active_guide.locked)
        self.assertTrue(self.settings.guides.add().locked)

    def test_a_guide_follows_its_object(self):
        self.add_cube()
        cube = bpy.context.active_object
        ops.guide_add(axis="HEIGHT", kind="THIRDS")
        guide = self.settings.active_guide
        self.assertEqual(guide.target, cube)
        guide.start = 1.0  # a quarter of the way up the cube, set by hand
        cube.location.x += 10.0
        cube.scale.z *= 2.0  # now spans z -2..6
        bpy.context.view_layer.update()
        self.assert_vector((guide.start, guide.end), (0.0, 6.0))
        self.assert_vector(guide.extent_min, (8.6, -3.6, -2.8))

        # Without a target, it stays where it is.
        guide.target = None
        cube.location.x = 0.0
        bpy.context.view_layer.update()
        self.assertAlmostEqual(guide.extent_min[0], 8.6, places=5)

    def test_reshaping_an_object_leaves_its_guides_in_place(self):
        self.add_cube()
        cube = bpy.context.active_object
        ops.guide_add(axis="HEIGHT", kind="THIRDS")
        guide = self.settings.active_guide
        guide.start = 1.0
        for vertex in cube.data.vertices:  # as sculpting would: now spans z -2..6
            vertex.co.z *= 2.0
        cube.data.update()
        bpy.context.view_layer.update()
        self.assert_vector((guide.start, guide.end), (1.0, 4.0))
        self.assert_vector(guide.box_max, (3.0, 3.0, 4.0))

        cube.location.z += 10.0  # moving it still takes the guide along
        bpy.context.view_layer.update()
        self.assert_vector((guide.start, guide.end), (11.0, 14.0))

    def test_applying_a_transform_leaves_the_guides_in_place(self):
        self.add_cube()
        ops.guide_add(axis="HEIGHT", kind="THIRDS")
        guide = self.settings.active_guide
        guide.start = 1.0
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bpy.context.view_layer.update()
        self.assert_vector((guide.start, guide.end), (1.0, 4.0))
        self.assert_vector(guide.extent_min, (-1.4, -3.6, -0.4))

    def test_choosing_another_object_places_the_guide_around_it(self):
        ops.guide_add(axis="HEIGHT", kind="HALF")
        guide = self.settings.active_guide
        self.add_cube()
        cube = bpy.context.active_object
        guide.target = cube
        self.assert_vector((guide.start, guide.end), (0.0, 4.0))
        bpy.data.objects.remove(cube)
        bpy.context.view_layer.update()
        self.assertIsNone(guide.target)
        self.assert_vector((guide.start, guide.end), (0.0, 4.0))

    def test_choosing_a_new_object_after_another_places_the_guide_around_it(self):
        self.add_cube()
        ops.guide_add(axis="HEIGHT", kind="THIRDS")
        guide = self.settings.active_guide
        bpy.ops.mesh.primitive_cube_add(size=2.0, location=(10.0, 0.0, 5.0), scale=(1.0, 1.0, 5.0))
        guide.target = bpy.context.active_object  # spans x 9..11, y -1..1, z 0..10
        self.assert_vector(guide.box_min, (9.0, -1.0, 0.0))
        self.assert_vector(guide.box_max, (11.0, 1.0, 10.0))
        self.assert_vector((guide.start, guide.end), (0.0, 10.0))
        bpy.context.view_layer.update()
        self.assert_vector(guide.box_max, (11.0, 1.0, 10.0))

    def test_changing_direction_places_the_guide_around_its_model_again(self):
        self.add_cube()
        ops.guide_add(axis="HEIGHT", kind="THIRDS")
        bpy.ops.object.delete()
        guide = self.settings.active_guide
        self.assertEqual({"CANCELLED"}, ops.guide_direction(orientation="HORIZONTAL"))
        ops.guide_direction(orientation="VERTICAL")
        self.assertEqual((guide.name, guide.bar), ("Vertical Thirds", "MIN"))
        self.assert_vector((guide.start, guide.end), (-1.0, 3.0))
        guide.name, guide.bar, guide.show_back = "Eyes", "NONE", False
        ops.guide_direction(orientation="HORIZONTAL")
        self.assertEqual((guide.name, guide.bar, guide.show_back), ("Eyes", "NONE", False))
        self.assert_vector((guide.start, guide.end), (0.0, 4.0))

    def test_a_new_guide_is_horizontal_and_shows_from_the_front_back_and_sides(self):
        def shown(guide):
            return tuple(getattr(guide, f"show_{view.lower()}") for view in geometry.ALL_VIEWS)

        ops.guide_add(kind="HALF", view="RIGHT")
        guide = self.settings.active_guide
        self.assertEqual((guide.axis, guide.name), ("HEIGHT", "Horizontal Half"))
        self.assertEqual(shown(guide), (True, True, True, True, False, False))
        # Made from above, it also shows there rather than nowhere in sight.
        ops.guide_add(kind="HALF", view="TOP")
        self.assertEqual(shown(self.settings.active_guide), (True,) * 6)

    def test_a_circle_is_placed_around_the_active_object(self):
        self.add_cube()
        ops.guide_add(kind="CIRCLE")
        guide = self.settings.active_guide
        self.assertEqual((guide.name, guide.kind, guide.rings), ("Circle", "CIRCLE", 1))
        self.assert_vector(guide.center, (1.0, 0.0, 2.0))
        self.assertAlmostEqual(guide.radius, 3.0 * 1.1, places=5)
        self.assertEqual(guide.target, bpy.context.active_object)
        # As the other flat guides: shown in views, persisting in free ones.
        self.assertTrue(guide.free_view)
        self.assertTrue(guide.show_front and guide.show_right and not guide.show_top)

    def test_a_sphere_is_a_volume_without_views(self):
        self.add_cube()
        ops.guide_add(kind="SPHERE")
        guide = self.settings.active_guide
        self.assertEqual((guide.name, guide.kind), ("Sphere", "SPHERE"))
        self.assert_vector(guide.center, (1.0, 0.0, 2.0))
        self.assert_vector(guide.half_size, (3.3, 3.3, 3.3))  # round, whatever the box
        self.assertFalse(guide.free_view)
        ops.guide_add(kind="SPHERE")
        self.assertEqual(self.names(), ["Sphere.001", "Sphere"])

    def test_the_sides_of_a_sphere_start_in_a_color_unlike_that_of_the_guide(self):
        for _ in range(len(operators.PALETTE)):
            ops.guide_add(kind="SPHERE")
            guide = self.settings.active_guide
            self.assertNotEqual(tuple(guide.side_color), tuple(guide.color))
            gap = sum((a - b) ** 2 for a, b in zip(guide.side_color, guide.color, strict=True))
            self.assertGreater(gap, 0.3)

    def test_choosing_the_sphere_shape_makes_a_stretched_sphere_round(self):
        ops.guide_add(kind="SPHERE")
        guide = self.settings.active_guide
        self.assertEqual(guide.shape, "SPHERE")  # a sphere to begin with
        guide.shape = "ELLIPSOID"
        guide.half_size = [2.0, 4.0, 6.0]
        self.assert_vector(guide.half_size, (2.0, 4.0, 6.0))  # stretching it is left to the user
        guide.shape = "SPHERE"
        self.assert_vector(guide.half_size, (4.0, 4.0, 4.0))

    def test_round_guides_have_no_direction_nor_bar_and_keep_to_their_family(self):
        ops.guide_add(kind="CIRCLE")
        self.assertFalse(ops.guide_direction.poll())
        self.assertFalse(ops.guide_bar.poll())
        self.assertEqual({"CANCELLED"}, ops.guide_kind(kind="THIRDS"))
        self.assertEqual({"CANCELLED"}, ops.guide_kind(kind="SPHERE"))
        self.assertEqual(self.settings.active_guide.kind, "CIRCLE")
        ops.guide_add(kind="HALF")
        self.assertTrue(ops.guide_direction.poll())
        self.assertEqual({"CANCELLED"}, ops.guide_kind(kind="CIRCLE"))
        self.assertEqual({"FINISHED"}, ops.guide_kind(kind="THIRDS"))

    def test_a_circle_has_between_one_and_six_rings(self):
        ops.guide_add(kind="CIRCLE")
        guide = self.settings.active_guide
        guide.rings = 40
        self.assertEqual(guide.rings, 6)
        guide.rings = 0
        self.assertEqual(guide.rings, 1)

    def test_a_sphere_is_cut_by_its_medians(self):
        ops.guide_add(kind="SPHERE")
        guide = self.settings.active_guide
        self.assertEqual((guide.name, guide.median, guide.parts), ("Sphere", "NONE", 4))
        for median in ("HALF", "THIRDS", "CUSTOM", "NONE"):
            guide.median = median
            self.assertEqual(guide.median, median)
        guide.parts = 40
        self.assertEqual(guide.parts, 6)
        self.assertEqual({"CANCELLED"}, ops.guide_kind(kind="CIRCLE"))

    def test_the_sides_of_a_sphere_can_be_cut_off_at_a_chosen_distance(self):
        ops.guide_add(kind="SPHERE")
        guide = self.settings.active_guide
        self.assertEqual((guide.sides, guide.side_cut), ("NONE", 0.75))
        guide.sides = "LOOMIS"
        self.assertEqual(guide.sides, "LOOMIS")
        guide.side_cut = 2.0
        self.assertAlmostEqual(guide.side_cut, 0.95, places=5)
        guide.side_cut = 0.0
        self.assertAlmostEqual(guide.side_cut, 0.2, places=5)

    def test_a_circle_has_its_lines_inside_chosen_by_a_setting(self):
        ops.guide_add(kind="CIRCLE")
        guide = self.settings.active_guide
        self.assertEqual(guide.inner, "NONE")
        for inner in ("HALF", "THIRDS", "CROSS", "NONE"):
            guide.inner = inner
            self.assertEqual(guide.inner, inner)
        self.assertEqual({"CANCELLED"}, ops.guide_kind(kind="CROSS"))

    def test_a_cube_is_a_volume_sized_by_its_three_dimensions(self):
        self.add_cube()
        ops.guide_add(kind="CUBE")
        guide = self.settings.active_guide
        self.assertEqual((guide.name, guide.kind, guide.median), ("Cube", "CUBE", "NONE"))
        self.assert_vector(guide.center, (1.0, 0.0, 2.0))
        self.assert_vector(guide.half_size, (2.2, 3.3, 2.2))
        self.assertFalse(guide.free_view)
        self.assertFalse(ops.guide_direction.poll() or ops.guide_bar.poll())
        self.assertEqual({"CANCELLED"}, ops.guide_kind(kind="SPHERE"))
        guide.half_size = [0.0, 0.0, 0.0]
        self.assertTrue(all(size > 0 for size in guide.half_size))

    def test_the_medians_of_a_cube_are_switched_on_by_their_buttons(self):
        ops.guide_add(kind="CUBE")
        guide = self.settings.active_guide
        switches = ("medians_horizontal", "medians_front", "medians_side")
        self.assertEqual([getattr(guide, name) for name in switches], [False] * 3)
        # A cube of an older file saved its horizontal medians only: they are on.
        guide.median = "THIRDS"
        self.assertEqual([getattr(guide, name) for name in switches], [True, False, False])
        guide.medians_side = True
        self.assertEqual((guide.median_side, guide.median_front), ("HALF", "NONE"))
        guide.medians_horizontal = False
        drawing = kinds.of(guide).drawing(guide, Sight(None, (0, -1, 0), None))
        self.assertEqual([curve.tag for curve in drawing.curves], ["cut_y"])
        guide.medians_horizontal = True
        self.assertEqual(guide.median, "THIRDS")

    def test_the_medians_keep_the_color_of_the_guide_until_one_is_chosen(self):
        ops.guide_add(kind="CUBE")
        guide = self.settings.active_guide
        guide.color = (0.25, 0.5, 0.75)
        self.assert_vector(guide.median_color, (0.25, 0.5, 0.75))
        guide.median_color = (1.0, 0.5, 0.0)
        guide.color = (0.0, 0.0, 0.0)
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "cube.blend")
            bpy.ops.wm.save_as_mainfile(filepath=path)
            bpy.ops.wm.open_mainfile(filepath=path)
            self.assert_vector(self.settings.active_guide.median_color, (1.0, 0.5, 0.0))

    def test_a_quad_is_added_facing_the_view_it_is_added_from_and_keeps_its_corners(self):
        self.add_cube()  # spans x -1..3, y -3..3, z 0..4
        ops.guide_add(kind="QUAD", view="RIGHT")
        guide = self.settings.active_guide
        self.assertEqual((guide.name, guide.fade_back), ("Quad", True))
        corners = [tuple(guide.quad_points[i : i + 3]) for i in range(0, 12, 3)]
        self.assertEqual(len(corners), 4)
        for corner in corners:
            self.assertAlmostEqual(corner[0], 1.0, places=5)  # through the middle, facing the right
        depth = [corner[1] for corner in corners]
        self.assertAlmostEqual(max(depth) - min(depth), 6.6, places=5)
        kind = kinds.of(guide)
        kind.drag(guide, None, "CORNER_2", kind.snapshot(guide), (0.5, 0.0, 1.0))
        moved = tuple(guide.quad_points)
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "quad.blend")
            bpy.ops.wm.save_as_mainfile(filepath=path)
            bpy.ops.wm.open_mainfile(filepath=path)
            self.assert_vector(self.settings.active_guide.quad_points, moved)

    def test_a_quad_is_lightly_filled_and_does_not_snap_until_asked(self):
        self.add_cube()
        ops.guide_add(kind="QUAD")
        guide = self.settings.active_guide
        self.assertEqual((guide.snap, round(guide.fill, 6)), ("NONE", 0.25))
        guide.snap, guide.fill = "VOLUME", 0.6
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "quad.blend")
            bpy.ops.wm.save_as_mainfile(filepath=path)
            bpy.ops.wm.open_mainfile(filepath=path)
            guide = self.settings.active_guide
            self.assertEqual((guide.snap, round(guide.fill, 6)), ("VOLUME", 0.6))

    def test_the_other_guides_are_not_turned_when_added_from_a_view(self):
        self.add_cube()
        ops.guide_add(kind="CUBE", view="RIGHT")
        self.assertEqual(tuple(self.settings.active_guide.quad_points), (0.0,) * 12)

    def test_a_line_is_a_flat_guide_with_up_to_four_lines(self):
        self.add_cube()
        ops.guide_add(kind="TILT")
        guide = self.settings.active_guide
        self.assertEqual((guide.name, guide.kind, guide.angle), ("Line", "TILT", 0.0))
        self.assertEqual((guide.line_count, guide.cross_line_count), (1, 2))
        guide.line_count = 9
        self.assertEqual(guide.line_count, 4)
        guide.line_count = 0
        self.assertEqual(guide.line_count, 1)
        self.assert_vector(guide.center, (1.0, 0.0, 2.0))
        self.assertTrue(guide.free_view and guide.show_front)
        self.assertFalse(ops.guide_direction.poll() or ops.guide_bar.poll())
        self.assertEqual({"CANCELLED"}, ops.guide_kind(kind="CROSS"))
        guide.angle = 10.0
        self.assertAlmostEqual(guide.angle, 3.14159, places=5)  # at most half a turn

    def test_a_triangle_is_added_closed_and_isosceles(self):
        self.add_cube()
        ops.guide_add(kind="TRIANGLE")
        guide = self.settings.active_guide
        self.assertEqual((guide.name, guide.kind, guide.closed), ("Triangle", "TRIANGLE", True))
        self.assertAlmostEqual(guide.spread_left, guide.spread_right)
        self.assertAlmostEqual(guide.radius, guide.radius_up)
        self.assert_vector(guide.center, (1.0, 0.0, 2.0))
        self.assertTrue(guide.free_view and guide.show_front)
        self.assertFalse(ops.guide_direction.poll() or ops.guide_bar.poll())

    def test_a_triangle_can_be_made_isosceles_again(self):
        ops.guide_add(kind="TRIANGLE")
        guide = self.settings.active_guide
        first = guide.spread_left
        guide.spread_left = 1.0
        guide.radius = 3.0
        self.assertEqual({"FINISHED"}, ops.guide_isosceles())
        self.assertAlmostEqual(guide.spread_left, first)
        self.assertAlmostEqual(guide.spread_right, first)
        self.assertAlmostEqual(guide.radius, guide.radius_up)
        ops.guide_add(kind="CIRCLE")
        self.assertFalse(ops.guide_isosceles.poll())

    def test_a_flat_guide_can_be_shown_in_every_view_at_once(self):
        ops.guide_add(kind="CIRCLE")
        guide = self.settings.active_guide
        guide.show_front = False
        self.assertEqual({"FINISHED"}, ops.guide_all_views())
        self.assertTrue(all(geometry.shown(guide, view) for view in geometry.ALL_VIEWS))
        # Clicking it again takes no view away.
        ops.guide_all_views()
        self.assertTrue(all(geometry.shown(guide, view) for view in geometry.ALL_VIEWS))
        ops.guide_add(kind="CUBE")  # seen from everywhere: it has no views to choose
        self.assertFalse(ops.guide_all_views.poll())

    def test_a_cross_is_a_flat_guide_with_two_arms(self):
        self.add_cube()
        ops.guide_add(kind="CROSS")
        guide = self.settings.active_guide
        self.assertEqual((guide.name, guide.kind, guide.cross_line_count), ("Line", "CROSS", 2))
        self.assertAlmostEqual(guide.radius, guide.radius_up)
        self.assert_vector(guide.center, (1.0, 0.0, 2.0))
        self.assertTrue(guide.free_view and guide.show_front)
        self.assertFalse(ops.guide_direction.poll() or ops.guide_bar.poll())

    def test_every_guide_can_be_centered_on_its_model(self):
        self.add_cube()
        for kind in ("LINE", "THIRDS", "CIRCLE", "CROSS", "TILT", "TRIANGLE", "SPHERE", "CUBE"):
            ops.guide_add(kind=kind)
        for guide in self.settings.guides:
            if guide.kind in ("LINE", "THIRDS"):
                guide.start += 1.5
                guide.end += 1.5
            else:
                guide.center = [9.0, 9.0, 9.0]
        for index, guide in enumerate(self.settings.guides):
            self.settings.active_guide_index = index
            ops.guide_center()
            with self.subTest(kind=guide.kind):
                if guide.kind == "LINE":
                    self.assertAlmostEqual(guide.start, 2.0, places=5)
                elif guide.kind == "THIRDS":
                    self.assertAlmostEqual((guide.start + guide.end) / 2, 2.0, places=5)
                    self.assertAlmostEqual(guide.end - guide.start, 4.0, places=5)
                else:
                    self.assert_vector(guide.center, (1.0, 0.0, 2.0))

    def test_centering_follows_the_model_the_guide_was_placed_around(self):
        self.add_cube()
        ops.guide_add(kind="SPHERE")
        guide = self.settings.active_guide
        bpy.ops.object.delete()  # the model is gone, its box stays
        guide.center = [5.0, 5.0, 5.0]
        ops.guide_center()
        self.assert_vector(guide.center, (1.0, 0.0, 2.0))

    def test_a_round_guide_follows_its_object(self):
        self.add_cube()
        cube = bpy.context.active_object
        ops.guide_add(kind="SPHERE")
        guide = self.settings.active_guide
        cube.location.z += 10.0
        bpy.context.view_layer.update()
        self.assert_vector(guide.center, (1.0, 0.0, 12.0))
        cube.scale = (2.0, 2.0, 2.0)  # twice as large along every axis
        bpy.context.view_layer.update()
        self.assert_vector(guide.half_size, (3.3 * 2.0,) * 3)

    def test_type_is_chosen_with_its_button(self):
        ops.guide_add(kind="HALF")
        self.assertEqual({"CANCELLED"}, ops.guide_kind(kind="HALF"))
        ops.guide_kind(kind="PARTS")
        self.assertEqual(self.settings.active_guide.name, "Horizontal Custom")

    def test_default_names_stay_apart(self):
        ops.guide_add(axis="HEIGHT", kind="HALF")
        ops.guide_add(axis="HEIGHT", kind="HALF")
        self.settings.active_guide.kind = "THIRDS"
        self.settings.active_guide.kind = "HALF"
        self.assertEqual(self.names(), ["Horizontal Half.001", "Horizontal Half"])

    def test_a_former_default_name_still_follows_the_kind(self):
        ops.guide_add(axis="HEIGHT", kind="HALF")
        guide = self.settings.active_guide
        guide.name = "Height Half"
        guide.kind = "THIRDS"
        self.assertEqual(guide.name, "Horizontal Thirds")

    def test_each_guide_has_its_own_free_view_angle_and_distance(self):
        ops.guide_add(axis="HEIGHT", kind="HALF")
        ops.guide_add(axis="WIDTH", kind="LINE")
        first, second = self.settings.guides
        first.free_distance, first.free_angle = 0.5, 1.0
        self.assertAlmostEqual(second.free_distance, 0.2)
        self.assertAlmostEqual(math.degrees(second.free_angle), 90, places=4)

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
        self.settings.guides[0].text_size = 18
        self.settings.text_background = 0.5
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "guides.blend")
            bpy.ops.wm.save_as_mainfile(filepath=path)
            bpy.ops.wm.read_factory_settings(use_empty=True)
            self.assertEqual(len(self.settings.guides), 0)
            bpy.ops.wm.open_mainfile(filepath=path)
            guide = self.settings.active_guide
            self.assertEqual((guide.kind, guide.label_first), ("HALF", "Eyeline"))
            self.assertEqual((guide.part_text, guide.locked), ("one eye", False))
            parts = self.settings.guides[0]
            self.assertEqual((parts.kind, parts.parts, parts.label_fourth), ("PARTS", 5, "Ear"))
            self.assertAlmostEqual(guide.end, 2.5)
            self.assertEqual((parts.text_size, guide.text_size), (18, 11))
            self.assertEqual(self.settings.text_background, 0.5)
            self.assert_vector(guide.color, (0.25, 0.5, 0.75))
        self.assertEqual(len(bpy.context.scene.objects), 0)


if __name__ == "__main__":
    unittest.main()
