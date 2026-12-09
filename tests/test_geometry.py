import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from proportion_guide.core import geometry  # noqa: E402
from proportion_guide.kinds import lines  # noqa: E402


def guide(**values):
    defaults = dict(
        axis="HEIGHT",
        kind="THIRDS",
        parts=4,
        visible=True,
        show_front=True,
        show_back=True,
        show_right=True,
        show_left=True,
        show_top=True,
        show_bottom=True,
        free_view=False,
        free_distance=0.0,
        box_min=(0.0, 0.0, 0.0),
        box_max=(0.0, 0.0, 0.0),
        color=(1.0, 0.0, 0.0),
        start=0.0,
        end=3.0,
        extent_min=[-1.0, -2.0, 0.0],
        extent_max=[1.0, 4.0, 6.0],
        label_start="Chin",
        label_first="Nose",
        label_second="Brows",
        label_third="",
        label_fourth="",
        label_fifth="",
        label_end="Hairline",
        bar="NONE",
        show_fractions=True,
        part_text="",
    )
    return SimpleNamespace(**(defaults | values))


class PositionTest(unittest.TestCase):
    def test_bounds_are_lines_too(self):
        self.assertEqual(lines.positions(0, 1.0, 3.0), [1.0])
        self.assertEqual(lines.positions(2, 1.0, 3.0), [1.0, 2.0, 3.0])
        self.assertEqual(lines.positions(3, 0.0, 3.0), [0.0, 1.0, 2.0, 3.0])

    def test_bounds_given_backwards_keep_their_order(self):
        self.assertEqual(lines.positions(2, 3.0, 1.0), [3.0, 2.0, 1.0])

    def test_only_the_parts_kind_takes_the_count_of_the_guide(self):
        fixed = ("LINE", "HALF", "THIRDS")
        counts = [lines.part_count(guide(kind=kind, parts=5)) for kind in fixed]
        self.assertEqual(counts, [0, 2, 3])
        self.assertEqual(lines.part_count(guide(kind="PARTS", parts=5)), 5)


class LineTest(unittest.TestCase):
    def test_heights_show_in_front_and_side_views(self):
        front = lines.guide_lines(guide(), "FRONT")
        self.assertEqual([line.name for line in front], ["Chin", "Nose", "Brows", "Hairline"])
        self.assertEqual((front[1].start, front[1].end), ((-1.0, 1.0, 1.0), (1.0, 1.0, 1.0)))
        side = lines.guide_lines(guide(), "RIGHT")
        self.assertEqual((side[1].start, side[1].end), ((0.0, -2.0, 1.0), (0.0, 4.0, 1.0)))
        self.assertEqual(len(lines.guide_lines(guide(), "TOP")), 4)

    def test_width_lines_run_up_in_front_and_back_from_the_top(self):
        width = guide(axis="WIDTH", kind="LINE", start=0.5)
        (front,) = lines.guide_lines(width, "FRONT")
        self.assertEqual((front.start, front.end), ((0.5, 1.0, 0.0), (0.5, 1.0, 6.0)))
        (top,) = lines.guide_lines(width, "TOP")
        self.assertEqual((top.start, top.end), ((0.5, -2.0, 3.0), (0.5, 4.0, 3.0)))
        self.assertEqual(lines.guide_lines(guide(axis="DEPTH"), "FRONT"), [])

    def test_every_line_of_a_guide_in_parts_has_its_name(self):
        target = guide(kind="PARTS", parts=6, end=6.0, label_third="Mouth", label_fifth="Eyes")
        found = lines.guide_lines(target, "FRONT")
        self.assertEqual([line.start[2] for line in found], [0, 1, 2, 3, 4, 5, 6])
        self.assertEqual(
            [line.name for line in found],
            ["Chin", "Nose", "Brows", "Mouth", "", "Eyes", "Hairline"],
        )

    def test_hidden_view(self):
        self.assertEqual(lines.guide_lines(guide(show_right=False), "RIGHT"), [])


class MeasureTest(unittest.TestCase):
    def test_a_guide_keeps_its_direction_and_divides_what_the_view_shows(self):
        expected = {
            "FRONT": ("HEIGHT", "WIDTH"),
            "BACK": ("HEIGHT", "WIDTH"),
            "RIGHT": ("HEIGHT", "DEPTH"),
            "LEFT": ("HEIGHT", "DEPTH"),
            "TOP": ("DEPTH", "WIDTH"),
            "BOTTOM": ("DEPTH", "WIDTH"),
        }
        for view, axes in expected.items():
            with self.subTest(view=view):
                found = tuple(geometry.view_axis(axis, view) for axis in ("HEIGHT", "WIDTH"))
                self.assertEqual(found, axes)
                for axis, way in (("HEIGHT", "HORIZONTAL"), ("WIDTH", "VERTICAL")):
                    self.assertEqual(geometry.orientation_in(axis, view), way)
                    target = guide(axis=axis, box_max=(2.0, 4.0, 8.0))
                    low, high = lines.segment(target, view, 0.0)
                    changed = [i for i in range(3) if low[i] != high[i]]
                    self.assertEqual(changed, [geometry.cross_index(found[axis == "WIDTH"], view)])

    def test_guides_of_the_depth_only_run_differently_from_above(self):
        self.assertEqual(geometry.orientation_in("DEPTH", "RIGHT"), "VERTICAL")
        self.assertEqual(geometry.orientation_in("DEPTH", "TOP"), "HORIZONTAL")
        self.assertEqual(lines.guide_lines(guide(axis="DEPTH"), "FRONT"), [])


class LinkedTest(unittest.TestCase):
    """The same proportions of a model 2 wide, 4 deep and 8 tall."""

    def placed(self, **values):
        defaults = dict(
            box_min=(0.0, 0.0, 0.0),
            box_max=(2.0, 4.0, 8.0),
            extent_min=[-0.2, -0.4, -0.8],
            extent_max=[2.2, 4.4, 8.8],
        )
        return guide(**(defaults | values))

    def assert_values(self, got, expected):
        for value, wanted in zip(got, expected, strict=True):
            self.assertAlmostEqual(value, wanted)

    def test_a_vertical_guide_takes_the_same_place_through_the_depth(self):
        target = self.placed(axis="WIDTH", start=0.5, end=1.5)  # a quarter and three quarters
        self.assert_values(lines.bounds(target, "FRONT"), (0.5, 1.5))
        self.assert_values(lines.bounds(target, "RIGHT"), (1.0, 3.0))
        self.assert_values(lines.reach(target, "RIGHT"), (-0.8, 8.8))
        self.assert_values(lines.bounds(target, "TOP"), (0.5, 1.5))
        self.assert_values(lines.reach(target, "TOP"), (-0.4, 4.4))

    def test_a_horizontal_guide_divides_the_depth_from_above(self):
        target = self.placed(start=2.0, end=6.0)
        self.assert_values(lines.bounds(target, "RIGHT"), (2.0, 6.0))
        self.assert_values(lines.reach(target, "RIGHT"), (-0.4, 4.4))
        self.assert_values(lines.bounds(target, "TOP"), (1.0, 3.0))
        self.assert_values(lines.reach(target, "TOP"), (-0.2, 2.2))

    def test_what_is_dragged_in_one_view_moves_in_the_others(self):
        target = self.placed(axis="WIDTH", start=0.5, end=1.5, bar="MIN")
        lines.drag(target, "RIGHT", "END", lines.snapshot(target), (0.0, 1.0, 0.0))
        self.assert_values(lines.bounds(target, "FRONT"), (0.5, 2.0))
        self.assert_values(lines.bounds(target, "RIGHT"), (1.0, 4.0))
        lines.drag(target, "TOP", "MIN", lines.snapshot(target), (0.0, -1.0, 0.0))
        self.assert_values(lines.reach(target, "TOP"), (-1.4, 4.4))
        self.assert_values(lines.reach(target, "FRONT"), (-2.8, 8.8))


class FollowTest(unittest.TestCase):
    def placed(self):
        return guide(start=1.0, end=3.0, box_min=(-1.0, -2.0, 0.0), box_max=(1.0, 2.0, 4.0))

    def test_a_guide_keeps_its_place_relative_to_the_box(self):
        target = self.placed()
        # Twice as tall and moved 10 along X.
        before = target.box_min, target.box_max
        lines.follow(target, before, ((9.0, -2.0, 0.0), (11.0, 2.0, 8.0)))
        self.assertEqual((target.start, target.end), (2.0, 6.0))
        self.assertEqual(target.extent_min, [9.0, -2.0, 0.0])
        self.assertEqual(target.extent_max, [11.0, 4.0, 12.0])
        self.assertEqual((target.box_min, target.box_max), ([9.0, -2.0, 0.0], [11.0, 2.0, 8.0]))

    def test_a_guide_placed_around_a_former_shape_goes_along(self):
        target = self.placed()
        # The object was made twice as tall by sculpting, then moved 10 along X.
        before = (-1.0, -2.0, 0.0), (1.0, 2.0, 8.0)
        lines.follow(target, before, ((9.0, -2.0, 0.0), (11.0, 2.0, 8.0)))
        self.assertEqual((target.start, target.end), (1.0, 3.0))
        self.assertEqual((target.box_min, target.box_max), ([9.0, -2.0, 0.0], [11.0, 2.0, 4.0]))

    def test_a_box_gone_flat_and_back_does_not_lose_the_size_of_the_guide(self):
        target = self.placed()
        tall, flat = ((-1.0, -2.0, 0.0), (1.0, 2.0, 4.0)), ((-1.0, -2.0, 5.0), (1.0, 2.0, 5.0))
        lines.follow(target, tall, flat)
        self.assertEqual((target.start, target.end), (4.0, 6.0))
        lines.follow(target, flat, tall)
        self.assertEqual((target.start, target.end), (1.0, 3.0))

    def test_storage_precision_is_not_a_change(self):
        box = ((0.0, 0.0, 100.0), (1.0, 1.0, 101.0))
        self.assertTrue(geometry.same_box(box, ((0.0000001, 0.0, 100.0000076), box[1])))
        self.assertFalse(geometry.same_box(box, ((0.001, 0.0, 100.0), box[1])))


class PlaneTest(unittest.TestCase):
    def depths(self, **values):
        target = guide(box_min=(-0.5, -1.0, 0.0), box_max=(0.5, 3.0, 3.0), **values)
        return [lines.segment(target, view, 0.0)[0] for view in ("FRONT", "BACK", "LEFT")]

    def test_lines_cross_the_middle_of_their_reach(self):
        front, back, left = self.depths()
        self.assertEqual((front[1], back[1], left[0]), (1.0, 1.0, 0.0))

    def test_persisting_lines_stand_in_front_of_the_face_looked_at(self):
        front, back, left = self.depths(free_view=True)
        self.assertEqual((front[1], back[1], left[0]), (-1.0, 3.0, -0.5))

    def test_the_distance_is_counted_towards_the_viewer(self):
        front, back, left = self.depths(free_view=True, free_distance=0.25)
        self.assertEqual((front[1], back[1], left[0]), (-1.25, 3.25, -0.75))

    def test_without_a_box_the_reach_of_the_lines_stands_for_it(self):
        target = guide(free_view=True)
        self.assertEqual(lines.plane(target, "FRONT"), -2.0)
        self.assertEqual(lines.plane(target, "BACK"), 4.0)

    def test_a_ray_meets_the_plane_of_the_lines_askew(self):
        origin, direction = (0.0, -4.0, 0.0), (1.0, 2.0, 0.5)
        self.assertEqual(geometry.on_plane(origin, direction, 1, 0.0), (2.0, 0.0, 1.0))
        self.assertIsNone(geometry.on_plane(origin, (1.0, 0.0, 0.0), 1, 0.0))
        self.assertIsNone(geometry.on_plane(origin, (1.0, 0.1, 0.0), 1, 0.0))  # grazing
        self.assertIsNone(geometry.on_plane(origin, direction, 1, -6.0, forward_only=True))
        self.assertEqual(geometry.on_plane(origin, direction, 1, -6.0), (-1.0, -6.0, -0.5))


class AlongLineTest(unittest.TestCase):
    """Holding a move to an axis: where the mouse ray comes closest to the line of the axis."""

    def test_a_straight_ray_reads_the_position_across_the_line(self):
        x_axis = (1.0, 0.0, 0.0)
        self.assertAlmostEqual(
            geometry.along_line((3.0, -10.0, 5.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0), x_axis), 2.0
        )

    def test_a_ray_from_a_perspective_view_is_followed_along_the_line(self):
        # Meets the line y = 0, z = 0 at x = 10.
        along = geometry.along_line(
            (0.0, -10.0, 0.0), (1.0, 1.0, 0.0), (4.0, 0.0, 0.0), (1.0, 0.0, 0.0)
        )
        self.assertAlmostEqual(along, 6.0)
        # The length of the direction does not matter.
        along = geometry.along_line(
            (0.0, -10.0, 0.0), (5.0, 5.0, 0.0), (4.0, 0.0, 0.0), (1.0, 0.0, 0.0)
        )
        self.assertAlmostEqual(along, 6.0)

    def test_there_is_nothing_to_read_when_looking_along_the_line(self):
        self.assertIsNone(
            geometry.along_line((0.0, 0.0, -5.0), (0.0, 0.0, 1.0), (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
        )
        # Nearly along it.
        self.assertIsNone(
            geometry.along_line(
                (0.0, 0.0, -5.0), (0.05, 0.0, 1.0), (0.0, 0.0, 0.0), (0.0, 0.0, 1.0)
            )
        )


class FitTest(unittest.TestCase):
    def test_bounds_follow_the_box_and_lines_reach_past_it(self):
        start, end, low, high = lines.fit("THIRDS", "HEIGHT", (-1, -2, 0), (1, 2, 10))
        self.assertEqual((start, end), (0, 10))
        self.assertEqual((low, high), ((-1.2, -2.4, -1.0), (1.2, 2.4, 11.0)))

    def test_a_single_line_goes_to_the_middle(self):
        start, _end, _low, _high = lines.fit("LINE", "WIDTH", (2, 0, 0), (4, 1, 1))
        self.assertEqual(start, 3)

    def test_flat_dimension_gets_a_default_size(self):
        start, end, _low, _high = lines.fit("HALF", "DEPTH", (0, 5, 0), (1, 5, 1))
        self.assertAlmostEqual(end - start, geometry.DEFAULT_SIZE[1])


class ScreenSideTest(unittest.TestCase):
    BOX = {"box_min": (0.0, 0.0, 0.0), "box_max": (2.0, 2.0, 2.0)}
    REACH = {"extent_min": [-1.0, -1.0, -1.0], "extent_max": [5.0, 5.0, 5.0]}

    def bar_at(self, axis, view, bar):
        """Where the bar is along the axis the lines run along."""
        target = guide(axis=axis, bar=bar, **self.BOX, **self.REACH)
        across = geometry.cross_index(geometry.view_axis(axis, view), view)
        return lines.bar_segment(target, view)[0][across]

    def test_the_bar_chosen_on_the_right_is_on_the_right_of_every_view(self):
        # Right of the screen: +X seen from the front, -X from the back, +Y right, -Y left.
        found = [self.bar_at("HEIGHT", view, "MAX") for view in geometry.VIEWS["HEIGHT"]]
        self.assertEqual(found, [5.0, -3.0, 5.0, -3.0, 5.0, 5.0])

    def test_the_bar_chosen_at_the_bottom_is_at_the_bottom_of_every_view(self):
        # Seen from below, +Y goes down the screen.
        found = [self.bar_at("WIDTH", view, "MIN") for view in geometry.VIEWS["WIDTH"]]
        self.assertEqual(found, [-1.0, -1.0, -1.0, -1.0, -1.0, 3.0])

    def test_ends_dragged_from_the_other_side_follow_the_mouse(self):
        target = guide(bar="MAX", **self.BOX, **self.REACH)
        before = lines.handles(target, "BACK")["BAR"]
        lines.drag(target, "BACK", "BAR", lines.snapshot(target), (-1.0, 0.0, 0.0))
        self.assertEqual(lines.handles(target, "BACK")["BAR"][0], before[0] - 1.0)
        self.assertEqual(lines.handles(target, "FRONT")["BAR"][0], 6.0)


class HandleTest(unittest.TestCase):
    def test_a_line_has_no_end_bound(self):
        line = guide(kind="LINE")
        self.assertEqual(set(lines.handles(guide(), "FRONT")), {"START", "END", "MIN", "MAX"})
        self.assertEqual(set(lines.handles(line, "FRONT")), {"START", "MIN", "MAX"})
        self.assertEqual(lines.handles(guide(axis="DEPTH"), "FRONT"), {})

    def dragged(self, handle, moved, view="FRONT", **values):
        target = guide(**values)
        lines.drag(target, view, handle, lines.snapshot(target), moved)
        return target

    def test_bounds_move_along_the_guide_axis(self):
        target = self.dragged("END", (5.0, 5.0, 6.0), view="RIGHT")
        self.assertEqual((target.start, target.end), (0.0, 9.0))

    def test_line_ends_move_in_the_viewed_direction_without_crossing(self):
        cube = {"box_min": (0.0, 0.0, 0.0), "box_max": (2.0, 2.0, 2.0)}
        target = self.dragged("MAX", (0.0, 4.0, 1.0), view="RIGHT", **cube)
        self.assertEqual(target.extent_max, [5.0, 4.0, 6.0])
        target = self.dragged("MIN", (9.0, 0.0, 0.0))
        self.assertEqual(target.extent_min, [1.0, -2.0, 0.0])

    def test_drags_are_measured_from_where_they_started_and_can_be_cancelled(self):
        target = guide()
        saved = lines.snapshot(target)
        for height in (1.0, 2.0):
            lines.drag(target, "FRONT", "END", saved, (0.0, 0.0, height))
        self.assertEqual(target.end, 5.0)
        lines.restore(target, saved)
        self.assertEqual(lines.snapshot(target), saved)


class BarTest(unittest.TestCase):
    dragged = HandleTest.dragged

    def test_the_bar_joins_the_bounds_at_one_end_of_the_lines(self):
        self.assertEqual(
            lines.bar_segment(guide(bar="MAX"), "FRONT"), ((1.0, 1.0, 0.0), (1.0, 1.0, 3.0))
        )
        self.assertEqual(lines.handles(guide(bar="MIN"), "FRONT")["BAR"], (-1.0, 1.0, 1.5))
        self.assertIsNone(lines.bar_segment(guide(bar="NONE"), "FRONT"))
        self.assertIsNone(lines.bar_segment(guide(bar="MAX", kind="LINE"), "FRONT"))

    def test_the_corner_on_the_bar_side_has_no_grip(self):
        self.assertEqual(
            set(lines.handles(guide(bar="MAX"), "FRONT")), {"START", "END", "MIN", "BAR"}
        )
        self.assertEqual(
            set(lines.handles(guide(bar="MIN"), "FRONT")), {"START", "END", "MAX", "BAR"}
        )

    def test_a_fraction_beside_each_part(self):
        texts = lines.fractions(guide(bar="MAX"), "FRONT")
        self.assertEqual([text for text, _on_bar, _across in texts], ["1/3"] * 3)
        self.assertEqual(texts[0][1:], ((1.0, 1.0, 0.5), (-1.0, 1.0, 0.5)))
        self.assertEqual(lines.fractions(guide(bar="MAX", show_fractions=False), "FRONT"), [])

    def test_a_label_replaces_the_fractions(self):
        for asked_for in (True, False):
            target = guide(kind="PARTS", parts=5, bar="MAX", show_fractions=asked_for)
            target.part_text = "one eye"
            texts = [text for text, _on_bar, _across in lines.fractions(target, "FRONT")]
            self.assertEqual(texts, ["one eye"] * 5)

    def test_dragging_the_bar_along_it_moves_the_whole_guide(self):
        target = self.dragged("BAR", (0.2, 0.0, 2.0), bar="MAX")
        self.assertEqual((target.start, target.end), (2.0, 5.0))
        self.assertEqual(target.extent_max, [1.0, 4.0, 6.0])

    def test_dragging_the_bar_away_changes_its_distance_only(self):
        target = self.dragged("BAR", (2.0, 0.0, 0.2), bar="MAX")
        self.assertEqual((target.start, target.end), (0.0, 3.0))
        self.assertEqual(target.extent_max, [3.0, 4.0, 6.0])
        target = self.dragged("BAR", (-2.0, 0.0, 0.0), bar="MIN")
        self.assertEqual(target.extent_min, [-3.0, -2.0, 0.0])

    def test_changing_sides_mirrors_the_lines_about_the_model(self):
        box = ((-0.5, -1.0, 0.0), (1.5, 1.0, 3.0))
        target = guide(bar="MAX", extent_min=[-1.0, -2.0, 0.0], extent_max=[4.0, 2.0, 6.0])
        lines.set_bar(target, "OTHER", box)
        self.assertEqual(target.bar, "MIN")
        self.assertEqual(target.extent_min, [-3.0, -2.0, 0.0])
        self.assertEqual(target.extent_max, [2.0, 2.0, 6.0])
        lines.set_bar(target, "MAX", box)
        self.assertEqual((target.bar, target.extent_max), ("MAX", [4.0, 2.0, 6.0]))

    def test_lines_stay_when_the_side_does_not_change_or_the_model_is_elsewhere(self):
        elsewhere = ((10.0, 10.0, 0.0), (11.0, 11.0, 1.0))
        for before, side, box in (
            ("MAX", "MAX", ((0, 0, 0), (3, 3, 3))),
            ("NONE", "MIN", ((0, 0, 0), (3, 3, 3))),
            ("MAX", "NONE", ((0, 0, 0), (3, 3, 3))),
            ("MAX", "MIN", elsewhere),
            ("MAX", "MIN", None),
        ):
            target = guide(bar=before)
            lines.set_bar(target, side, box)
            self.assertEqual(target.bar, side)
            self.assertEqual(list(target.extent_min), [-1.0, -2.0, 0.0])
            self.assertEqual(list(target.extent_max), [1.0, 4.0, 6.0])

    def test_staggered_bars_go_further_out_across_the_axis(self):
        low, high = lines.stagger("HEIGHT", (-6, -6, -6), (6, 6, 6), "MAX", 2)
        self.assertEqual((low, high), ((-6, -6, -6), (11.0, 11.0, 6)))


class SurfaceTest(unittest.TestCase):
    @staticmethod
    def sphere(origin, direction):
        """The first surface of the unit sphere a line meets ahead of it, from outside or inside."""
        b = sum(o * o_d for o, o_d in zip(origin, direction, strict=True))
        c = sum(o * o for o in origin) - 1.0
        under = b * b - c
        if under < 0:
            return None
        ahead = [t for t in (-b - under**0.5, -b + under**0.5) if t > 0]
        if not ahead:
            return None
        return tuple(o + ahead[0] * d for o, d in zip(origin, direction, strict=True))

    def test_a_line_meets_the_first_surface_or_the_middle_of_the_volume(self):
        origin, direction = (0.0, -5.0, 0.0), (0.0, 1.0, 0.0)
        face = geometry.surface_point(self.sphere, origin, direction, False, 1e-4)
        self.assertEqual(tuple(round(v, 9) for v in face), (0.0, -1.0, 0.0))
        # In and out of the unit sphere: its middle is the center on a line through it.
        middle = geometry.surface_point(self.sphere, origin, direction, True, 1e-4)
        self.assertEqual(tuple(round(v, 9) for v in middle), (0.0, 0.0, 0.0))
        # Off center, the middle of the chord is nearer the line through the center.
        off = geometry.surface_point(self.sphere, (0.6, -5.0, 0.0), direction, True, 1e-4)
        self.assertEqual(tuple(round(v, 9) for v in off), (0.6, 0.0, 0.0))

    def test_a_line_that_misses_the_object_catches_nothing(self):
        origin, direction = (3.0, -5.0, 0.0), (0.0, 1.0, 0.0)
        for volume in (False, True):
            self.assertIsNone(geometry.surface_point(self.sphere, origin, direction, volume, 1e-4))

    def test_a_volume_met_once_falls_back_on_its_surface(self):
        # The line starts past the entry and does not come out again: only the surface is known.
        def once(origin, direction):
            return (0.0, 1.0, 0.0) if origin[1] < 1.0 else None

        point = geometry.surface_point(once, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0), True, 1e-4)
        self.assertEqual(point, (0.0, 1.0, 0.0))


if __name__ == "__main__":
    unittest.main()
