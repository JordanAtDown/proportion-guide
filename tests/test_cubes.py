import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide import kinds  # noqa: E402
from proportion_guide.core.view import Sight  # noqa: E402
from proportion_guide.kinds import cubes, rounds, sizes  # noqa: E402

FRONT = Sight(None, (0, -1, 0), None)
TOP = Sight(None, (0, 0, -1), None)


def guide(**values):
    defaults = dict(
        kind="CUBE",
        visible=True,
        center=[1.0, 2.0, 3.0],
        half_size=[1.0, 2.0, 3.0],
        box_min=[0.0, 0.0, 0.0],
        box_max=[0.0, 0.0, 0.0],
        parts=4,
        median="NONE",
        label_first="",
        label_second="",
        label_third="",
        label_fourth="",
        label_fifth="",
        label_start="",
    )
    return SimpleNamespace(**(defaults | values))


class CubeTest(unittest.TestCase):
    kind = kinds.get("CUBE")

    def split(self, sight, **values):
        box = guide(**values)
        return self.kind.split_back(box, sight, self.kind.drawing(box, sight))

    def test_seen_from_a_corner_the_three_edges_meeting_behind_are_at_the_back(self):
        front, back = self.split(Sight(None, (1, -1, 1), None))
        self.assertEqual((len(front.segments), len(back.segments)), (9, 3))
        hidden = (0.0, 4.0, 0.0)  # the corner away from the viewer
        for edge in back.segments:
            self.assertIn(hidden, (edge.start, edge.end))

    def test_a_median_is_in_front_on_the_faces_seen(self):
        front, back = self.split(Sight(None, (1, -1, 1), None), median="HALF")
        self.assertEqual((len(front.curves), len(back.curves)), (2, 2))
        self.assertEqual({curve.tag for curve in back.curves}, {"cut"})

    def test_seen_in_perspective_from_the_front_only_the_front_face_is_in_front(self):
        front, back = self.split(Sight(None, (0, -1, 0), (1.0, -20.0, 3.0)))
        self.assertEqual((len(front.segments), len(back.segments)), (4, 8))

    def test_from_inside_everything_is_in_front(self):
        _front, back = self.split(Sight(None, (0, -1, 0), (1.0, 2.0, 3.0)), median="HALF")
        self.assertEqual((back.segments, back.curves), ((), ()))

    def test_it_is_shown_from_everywhere(self):
        for direction in ((0, -1, 0), (0.3, 0.5, -0.8), (0, 0, 1)):
            for eye in (None, (0, 0, 9)):
                sight = self.kind.sight(guide(), direction, eye)
                self.assertEqual((sight.side, sight.direction, sight.eye), (None, direction, eye))

    def test_it_draws_the_twelve_edges_of_its_box(self):
        drawing = self.kind.drawing(guide(), FRONT)
        self.assertEqual((len(drawing.segments), drawing.curves), (12, ()))
        points = {point for segment in drawing.segments for point in (segment.start, segment.end)}
        self.assertEqual(len(points), 8)
        for x, y, z in points:
            self.assertIn(x, (0.0, 2.0))
            self.assertIn(y, (0.0, 4.0))
            self.assertIn(z, (0.0, 6.0))
        for segment in drawing.segments:
            # An edge runs along one axis only.
            differing = sum(a != b for a, b in zip(segment.start, segment.end, strict=True))
            self.assertEqual(differing, 1)

    def test_the_medians_cut_it_in_slices_of_equal_height(self):
        for median, count in (("HALF", 2), ("THIRDS", 3), ("CUSTOM", 5)):
            with self.subTest(median=median):
                cuts = self.kind.drawing(guide(median=median, parts=5), FRONT).curves
                heights = [round(cut.points[0][2], 9) for cut in cuts]
                wanted = [round(3.0 + 3.0 * (2 * i / count - 1), 9) for i in range(1, count)]
                self.assertEqual(heights, wanted)
                for cut in cuts:
                    self.assertTrue(cut.closed)
                    self.assertEqual(
                        {point[:2] for point in cut.points},
                        {(0.0, 0.0), (2.0, 0.0), (2.0, 4.0), (0.0, 4.0)},
                    )

    def test_it_has_the_same_medians_and_names_as_a_sphere(self):
        sphere = kinds.get("SPHERE")
        for median in ("NONE", "HALF", "THIRDS", "CUSTOM"):
            target = guide(median=median, parts=5)
            self.assertEqual(self.kind.slice_count(target), sphere.slice_count(target))
            self.assertEqual(self.kind.label_fields(target), sphere.label_fields(target))
            self.assertEqual(self.kind.label_titles(target), sphere.label_titles(target))

    def test_each_median_has_a_name_written_past_its_right_side(self):
        drawing = self.kind.drawing(guide(median="HALF", label_first="Brow"), FRONT)
        (text,) = drawing.texts
        # Seen from the front, the right of the screen is +X.
        self.assertEqual((text.text, text.anchor[0], text.anchor[2]), ("Brow", 2.0, 3.0))
        self.assertEqual(text.other, (1.0, 2.0, 3.0))

    def test_its_name_is_written_above_its_top(self):
        (text,) = self.kind.drawing(guide(label_start="Skull"), FRONT).texts
        self.assertEqual(text.anchor, (1.0, 2.0, 6.0))
        # From above, its top is the side of the screen's top.
        (text,) = self.kind.drawing(guide(label_start="Skull"), TOP).texts
        self.assertEqual(text.other, (1.0, 2.0, 3.0))
        self.assertNotEqual(text.anchor[:2], (1.0, 2.0))

    def test_its_handles_are_on_the_faces(self):
        handles = self.kind.handles(guide(), Sight(None, (-0.5, -1, -0.3), None))
        self.assertEqual(handles["CENTER"], (1.0, 2.0, 3.0))
        self.assertEqual(handles["WIDTH"], (2.0, 2.0, 3.0))
        self.assertEqual(handles["DEPTH"], (1.0, 4.0, 3.0))
        self.assertEqual(handles["HEIGHT"], (1.0, 2.0, 6.0))
        self.assertEqual(handles["WIDTH_LOW"], (0.0, 2.0, 3.0))
        self.assertEqual(handles["DEPTH_LOW"], (1.0, 0.0, 3.0))
        self.assertEqual(handles["HEIGHT_LOW"], (1.0, 2.0, 0.0))

    def test_a_dimension_along_the_line_of_sight_has_no_handle(self):
        widths = {"CENTER", "WIDTH", "WIDTH_LOW", "SIZE"}
        self.assertEqual(set(self.kind.handles(guide(), FRONT)), widths | {"HEIGHT", "HEIGHT_LOW"})
        self.assertEqual(set(self.kind.handles(guide(), TOP)), widths | {"DEPTH", "DEPTH_LOW"})

    def test_the_size_handle_is_a_corner_up_and_to_the_right_and_resizes_the_whole_box(self):
        target = guide()
        center, half = target.center, target.half_size
        corner = self.kind.handles(target, FRONT)["SIZE"]
        # Seen from the front: the upper right corner, the front and back ones being one.
        self.assertEqual(corner, (center[0] + half[0], center[1], center[2] + half[2]))
        saved = self.kind.snapshot(target)
        away = tuple(c - m for c, m in zip(corner, center, strict=True))
        self.kind.drag(target, FRONT, "SIZE", saved, away)
        for size, was in zip(target.half_size, half, strict=True):
            self.assertAlmostEqual(size, was * 2.0)
        self.kind.restore(target, saved)
        self.assertEqual(self.kind.snapshot(target), saved)

    def test_the_arrows_of_the_handles_follow_the_screen(self):
        self.assertEqual(self.kind.vertical_grips(guide(), FRONT), {"HEIGHT", "HEIGHT_LOW"})
        # From above, the depth runs up the screen.
        self.assertEqual(self.kind.vertical_grips(guide(), TOP), {"DEPTH", "DEPTH_LOW"})

    def test_it_is_dragged_in_the_plane_of_the_view(self):
        target = guide()
        _point, normal = self.kind.drag_plane(target, FRONT, (2.0, 2.0, 3.0))
        self.assertEqual(normal, (0.0, -1.0, 0.0))
        saved = self.kind.snapshot(target)
        self.kind.drag(target, FRONT, "CENTER", saved, (1.0, 0.0, -1.0))
        self.assertEqual(target.center, [2.0, 2.0, 2.0])
        self.assertEqual(target.half_size, [1.0, 2.0, 3.0])

    def test_a_handle_changes_only_its_dimension_and_the_drag_can_be_cancelled(self):
        target = guide()
        saved = self.kind.snapshot(target)
        self.kind.drag(target, FRONT, "WIDTH", saved, (0.5, 0.0, 9.0))
        self.assertEqual(target.half_size, [1.5, 2.0, 3.0])
        # Measured from where it started, not from the last move.
        self.kind.drag(target, FRONT, "WIDTH", saved, (1.0, 0.0, 0.0))
        self.assertEqual(target.half_size, [2.0, 2.0, 3.0])
        self.kind.drag(target, FRONT, "HEIGHT", saved, (0.0, 0.0, -100.0))
        self.assertEqual(target.half_size[2], rounds.MIN_RADIUS)
        self.kind.restore(target, saved)
        self.assertEqual((target.center, target.half_size), ([1.0, 2.0, 3.0], [1.0, 2.0, 3.0]))

    def test_a_low_side_dragged_outwards_widens_both_sides(self):
        target = guide()
        self.kind.drag(target, FRONT, "WIDTH_LOW", self.kind.snapshot(target), (-0.5, 0.0, 9.0))
        self.assertEqual((target.center, target.half_size), ([1.0, 2.0, 3.0], [1.5, 2.0, 3.0]))

    def test_ctrl_moves_a_side_alone_and_the_opposite_one_stays(self):
        target = guide()
        saved = self.kind.snapshot(target)
        for handle in sizes.HANDLE_SIDES:
            axis, way = sizes.HANDLE_SIDES[handle]
            moved = tuple(way * 1.0 if i == axis else 9.0 for i in range(3))
            with self.subTest(handle=handle):
                self.kind.drag_free(target, FRONT, handle, saved, moved)
                center, half = target.center, target.half_size
                was_center, was_half = saved
                opposite = center[axis] - way * half[axis]
                self.assertEqual(opposite, was_center[axis] - way * was_half[axis])
                grabbed = center[axis] + way * half[axis]
                self.assertEqual(grabbed, was_center[axis] + way * (was_half[axis] + 1.0))
                for other in {0, 1, 2} - {axis}:
                    self.assertEqual(
                        (center[other], half[other]), (was_center[other], was_half[other])
                    )

    def test_a_side_moved_alone_stops_short_of_the_opposite_one(self):
        target = guide()
        saved = self.kind.snapshot(target)
        self.kind.drag_free(target, FRONT, "HEIGHT", saved, (0.0, 0.0, -100.0))
        self.assertEqual(target.half_size[2], rounds.MIN_RADIUS)
        self.assertAlmostEqual(target.center[2] - target.half_size[2], 0.0)
        self.kind.restore(target, saved)
        self.assertEqual(self.kind.snapshot(target), saved)

    def test_every_side_can_be_freed_of_the_symmetry(self):
        self.assertEqual(set(self.kind.free_handles), set(sizes.HANDLE_SIDES))
        self.assertEqual(kinds.get("SPHERE").free_handles, self.kind.free_handles)


class CubePlacementTest(unittest.TestCase):
    kind = kinds.get("CUBE")

    def test_it_frames_the_box_with_a_margin_on_each_dimension(self):
        target = guide()
        self.kind.frame(target, [], ((-1.0, -2.0, 0.0), (1.0, 2.0, 10.0)))
        self.assertEqual(target.center, [0.0, 0.0, 5.0])
        for size, wanted in zip(target.half_size, (1.0, 2.0, 5.0), strict=True):
            self.assertAlmostEqual(size, wanted * 1.1)

    def test_a_flat_box_gets_a_default_size(self):
        target = guide()
        self.kind.frame(target, [], ((0.0, 0.0, 5.0), (1.0, 1.0, 5.0)))
        self.assertAlmostEqual(target.center[2], 5.0)
        self.assertTrue(all(size > 0 for size in target.half_size))

    def test_it_follows_its_object_dimension_by_dimension(self):
        target = guide(
            center=[0.0, 0.0, 1.0],
            half_size=[1.0, 1.0, 1.0],
            box_min=[-1.0, -1.0, 0.0],
            box_max=[1.0, 1.0, 2.0],
        )
        before = (-1.0, -1.0, 0.0), (1.0, 1.0, 2.0)
        # Twice as wide, three times as deep, as high, and moved 10 along X.
        self.kind.follow(target, before, ((9.0, -3.0, 0.0), (13.0, 3.0, 2.0)))
        self.assertEqual(target.center, [11.0, 0.0, 1.0])
        self.assertEqual(target.half_size, [2.0, 3.0, 1.0])
        self.assertEqual(target.box_min, [9.0, -3.0, 0.0])

    def test_it_keeps_a_dimension_that_becomes_flat(self):
        target = guide(
            center=[0.0, 0.0, 1.0], half_size=[1.0, 1.0, 1.0], box_min=[0, 0, 0], box_max=[2, 2, 2]
        )
        self.kind.follow(
            target, ((0.0, 0.0, 0.0), (2.0, 2.0, 2.0)), ((0.0, 0.0, 5.0), (2.0, 2.0, 5.0))
        )
        self.assertEqual(target.center, [0.0, 0.0, 5.0])
        self.assertEqual(target.half_size, [1.0, 1.0, 1.0])

    def test_it_is_recentered_on_a_box_and_keeps_its_size(self):
        target = guide()
        self.kind.recenter(target, ((-1.0, -1.0, 0.0), (1.0, 1.0, 4.0)))
        self.assertEqual(target.center, [0.0, 0.0, 2.0])
        self.assertEqual(target.half_size, [1.0, 2.0, 3.0])


class StressedLinesTest(unittest.TestCase):
    kind = kinds.get("CUBE")

    def test_the_edges_are_tagged_by_the_dimension_they_run_along(self):
        drawing = self.kind.drawing(guide(median="HALF"), FRONT)
        for axis in "xyz":
            self.assertEqual([s.tag for s in drawing.segments].count(axis), 4)
        for segment in drawing.segments:
            along = "xyz".index(segment.tag)
            gap = [abs(a - b) for a, b in zip(segment.start, segment.end, strict=True)]
            self.assertGreater(gap[along], 0.0)
            self.assertEqual(sum(1 for value in gap if value > 1e-9), 1)
        self.assertEqual([curve.tag for curve in drawing.curves], ["cut"])

    def test_a_dimension_stresses_its_edges_and_the_height_also_its_slices(self):
        drawing = self.kind.drawing(guide(median="HALF"), FRONT)
        linked, others = drawing.stressed(self.kind.lines_of("WIDTH"))
        self.assertEqual({s.tag for s in linked.segments}, {"x"})
        self.assertEqual(len(linked.curves), 0)
        self.assertEqual({s.tag for s in others.segments}, {"y", "z"})
        linked, _others = drawing.stressed(self.kind.lines_of("HEIGHT"))
        self.assertEqual(({s.tag for s in linked.segments}, len(linked.curves)), ({"z"}, 1))
        linked, _others = drawing.stressed(self.kind.lines_of("CENTER"))
        self.assertEqual(len(linked.segments), 12)


class GeometryTest(unittest.TestCase):
    def test_edges_join_corners_one_step_apart(self):
        points = cubes.corners((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
        self.assertEqual(len(cubes.edges(points)), 12)
        for start, end in cubes.edges(points):
            self.assertAlmostEqual(math.dist(start, end), 2.0)

    def test_the_furthest_points_are_averaged(self):
        points = cubes.corners((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
        self.assertEqual(sizes.farthest(points, (1.0, 0.0, 0.0)), (1.0, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
