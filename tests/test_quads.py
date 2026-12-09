import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide import kinds  # noqa: E402
from proportion_guide.core import geometry  # noqa: E402
from proportion_guide.core.view import Sight  # noqa: E402
from proportion_guide.kinds import quads  # noqa: E402

FRONT = Sight(None, (0, -1, 0), None)
TOP = Sight(None, (0, 0, -1), None)
BOX = ((-1.0, -2.0, 0.0), (1.0, 2.0, 10.0))
# A skew quad, its corners in no plane.
SKEW = [[0.0, 0.0, 0.0], [4.0, 0.0, 1.0], [4.0, 3.0, 5.0], [0.0, 2.0, 4.0]]


def guide(points=SKEW, **values):
    defaults = dict(
        kind="QUAD",
        visible=True,
        quad_points=[value for point in points for value in point],
        box_min=[0.0, 0.0, 0.0],
        box_max=[0.0, 0.0, 0.0],
        label_start="",
    )
    return SimpleNamespace(**(defaults | values))


def points_of(target):
    return [tuple(point) for point in quads.corners_of(target)]


class QuadTest(unittest.TestCase):
    kind = kinds.get("QUAD")

    def test_it_is_a_guide_of_the_3d_row_seen_from_everywhere(self):
        self.assertIs(self.kind.dimension, kinds.Dimension.VOLUME)
        self.assertEqual(kinds.Dimension.VOLUME.value, "3D")
        for direction in ((0, -1, 0), (0.3, 0.5, -0.8)):
            for eye in (None, (0, 0, 9)):
                sight = self.kind.sight(guide(), direction, eye)
                self.assertEqual((sight.side, sight.direction, sight.eye), (None, direction, eye))

    def test_it_draws_four_lines_round_its_corners_and_each_names_the_corners_it_joins(self):
        drawing = self.kind.drawing(guide(), FRONT)
        self.assertEqual((len(drawing.segments), drawing.curves, drawing.texts), (4, (), ()))
        corners = points_of(guide())
        for number, segment in enumerate(drawing.segments, start=1):
            self.assertEqual(segment.tag, f"e{number}")
            self.assertEqual(segment.start, corners[number - 1])
            self.assertEqual(segment.end, corners[number % 4])

    def test_its_name_is_written_past_the_highest_corner_seen_on_the_screen(self):
        target = guide(label_start="Plane")
        (text,) = self.kind.drawing(target, FRONT).texts
        self.assertEqual((text.text, text.anchor), ("Plane", (4.0, 3.0, 5.0)))
        self.assertEqual(text.other, (2.0, 1.25, 2.5))

    def test_it_has_a_handle_on_each_corner_and_one_in_the_middle_of_them(self):
        handles = self.kind.handles(guide(), FRONT)
        self.assertEqual(handles["CENTER"], (2.0, 1.25, 2.5))
        for key, corner in zip(quads.CORNERS, SKEW, strict=True):
            self.assertEqual(handles[key], tuple(corner))
        self.assertEqual(set(handles), {"CENTER", *quads.CORNERS})

    def test_a_corner_moves_alone_in_the_plane_facing_the_view_and_the_drag_can_be_cancelled(self):
        target = guide()
        saved = self.kind.snapshot(target)
        _point, normal = self.kind.drag_plane(target, FRONT, (4.0, 3.0, 5.0))
        self.assertEqual(normal, (0.0, -1.0, 0.0))
        self.kind.drag(target, FRONT, "CORNER_3", saved, (1.0, 0.0, -2.0))
        self.assertEqual(points_of(target)[2], (5.0, 3.0, 3.0))
        untouched = points_of(target)[:2] + points_of(target)[3:]
        self.assertEqual(untouched, [tuple(p) for p in SKEW[:2] + SKEW[3:]])
        # Measured from where it started, not from the last move.
        self.kind.drag(target, FRONT, "CORNER_3", saved, (0.0, 2.0, 0.0))
        self.assertEqual(points_of(target)[2], (4.0, 5.0, 5.0))
        self.kind.restore(target, saved)
        self.assertEqual(self.kind.snapshot(target), saved)
        self.assertEqual(points_of(target), [tuple(p) for p in SKEW])

    def test_the_middle_one_moves_all_four_corners(self):
        target = guide()
        self.kind.drag(target, FRONT, "CENTER", self.kind.snapshot(target), (1.0, 2.0, 3.0))
        moved = [(x + 1.0, y + 2.0, z + 3.0) for x, y, z in SKEW]
        self.assertEqual(points_of(target), moved)

    def test_a_corner_can_be_held_to_an_axis_like_the_center_of_a_volume(self):
        self.assertEqual(self.kind.axis_handles, {"CENTER", *quads.CORNERS})
        self.assertLessEqual(self.kind.axis_handles, set(self.kind.handle_help))

    def test_a_corner_stresses_the_two_lines_that_meet_there(self):
        drawing = self.kind.drawing(guide(), FRONT)
        wanted = {
            "CORNER_1": {"e1", "e4"},
            "CORNER_2": {"e1", "e2"},
            "CORNER_3": {"e2", "e3"},
            "CORNER_4": {"e3", "e4"},
        }
        for key, tags in wanted.items():
            with self.subTest(handle=key):
                linked, others = drawing.stressed(self.kind.lines_of(key))
                self.assertEqual({line.tag for line in linked.segments}, tags)
                self.assertEqual(len(others.segments), 2)
        linked, _others = drawing.stressed(self.kind.lines_of("CENTER"))
        self.assertEqual(len(linked.segments), 4)

    def test_none_of_its_lines_is_in_front_so_the_model_alone_hides_them(self):
        target = guide()
        for sight in (FRONT, TOP, Sight(None, (0, -1, 0), (1.0, -20.0, 3.0))):
            with self.subTest(sight=sight):
                front, back = self.kind.split_back(target, sight, self.kind.drawing(target, sight))
                self.assertEqual((len(front.segments), len(back.segments)), (0, 4))

    def test_it_has_a_name_and_nothing_else_to_write(self):
        self.assertEqual(self.kind.label_fields(guide()), ("label_start",))
        self.assertEqual(self.kind.label_titles(guide()), ("Name",))


class QuadPlacementTest(unittest.TestCase):
    kind = kinds.get("QUAD")

    def test_it_is_a_rectangle_through_the_middle_of_the_box_facing_a_view(self):
        wide = [1.0 * 1.1, 2.0 * 1.1, 5.0 * 1.1]  # half sizes, with the margin
        middle = (0.0, 0.0, 5.0)
        for view in geometry.ALL_VIEWS:
            with self.subTest(view=view):
                corners = quads.rectangle(BOX, view)
                depth = geometry.NORMAL_INDEX[view]
                for corner in corners:
                    self.assertAlmostEqual(corner[depth], middle[depth])
                    for axis in range(3):
                        if axis != depth:
                            self.assertAlmostEqual(abs(corner[axis] - middle[axis]), wide[axis])
                # Bottom left first, then round: as the view sees it.
                (right, sense), (up, up_sense) = geometry.screen_axes(view)
                low, high = corners[0], corners[2]
                self.assertLess(sense * low[right], sense * high[right])
                self.assertLess(up_sense * low[up], up_sense * high[up])
                self.assertEqual(corners[1][up], low[up])
                self.assertEqual(corners[3][right], low[right])

    def test_it_is_framed_facing_the_front_and_can_then_be_turned_to_face_another_view(self):
        target = guide(box_min=list(BOX[0]), box_max=list(BOX[1]))
        self.kind.frame(target, [], BOX)
        self.assertEqual({point[1] for point in points_of(target)}, {0.0})
        self.kind.face_view(target, "RIGHT")
        self.assertEqual({point[0] for point in points_of(target)}, {0.0})
        self.assertEqual(points_of(target), [tuple(p) for p in quads.rectangle(BOX, "RIGHT")])

    def test_a_flat_box_gets_a_default_size(self):
        corners = quads.rectangle(((0.0, 0.0, 5.0), (1.0, 1.0, 5.0)), "TOP")
        self.assertEqual({corner[2] for corner in corners}, {5.0})
        self.assertGreater(len({corner[:2] for corner in corners}), 3)

    def test_the_other_kinds_are_not_turned(self):
        target = SimpleNamespace(kind="CUBE")
        self.assertIsNone(kinds.get("CUBE").face_view(target, "RIGHT"))

    def test_it_follows_its_object_axis_by_axis(self):
        target = guide(
            [[-1.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 0.0, 2.0], [-1.0, 0.0, 2.0]],
            box_min=[-1.0, -1.0, 0.0],
            box_max=[1.0, 1.0, 2.0],
        )
        before = (-1.0, -1.0, 0.0), (1.0, 1.0, 2.0)
        # Twice as wide, as deep, three times as high, and moved 10 along X.
        self.kind.follow(target, before, ((9.0, -1.0, 0.0), (13.0, 1.0, 6.0)))
        self.assertEqual(
            points_of(target),
            [(9.0, 0.0, 0.0), (13.0, 0.0, 0.0), (13.0, 0.0, 6.0), (9.0, 0.0, 6.0)],
        )
        self.assertEqual(target.box_min, [9.0, -1.0, 0.0])

    def test_it_is_recentered_on_a_box_and_keeps_its_shape(self):
        target = guide()
        self.kind.recenter(target, ((-1.0, -1.0, 0.0), (1.0, 1.0, 4.0)))
        self.assertEqual(quads.centroid(points_of(target)), (0.0, 0.0, 2.0))
        # Every corner has moved by the same vector.
        gaps = {
            tuple(round(a - b, 9) for a, b in zip(now, was, strict=True))
            for now, was in zip(points_of(target), SKEW, strict=True)
        }
        self.assertEqual(len(gaps), 1)

    def test_its_plane_is_filled_as_two_triangles_even_when_it_is_skew(self):
        self.assertTrue(self.kind.uses_fill)
        first, second = self.kind.fill_triangles(guide())
        corners = [tuple(point) for point in SKEW]
        self.assertEqual(first, tuple(corners[:3]))
        self.assertEqual(second, (corners[0], corners[2], corners[3]))

    def test_only_its_corners_catch_on_the_target_object(self):
        self.assertTrue(self.kind.uses_snap)
        self.assertEqual(self.kind.snap_handles, frozenset(quads.CORNERS))

    def test_the_other_kinds_snap_and_fill_nothing(self):
        for kind in kinds.all_kinds():
            if kind.id != "QUAD":
                self.assertFalse(kind.uses_snap or kind.uses_fill, kind.id)
                self.assertEqual((kind.snap_handles, kind.fill_triangles(None)), (frozenset(), ()))


if __name__ == "__main__":
    unittest.main()
