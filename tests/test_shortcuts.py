import math
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import bpy  # noqa: F401  (must be loaded before the extension)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from proportion_guide import kinds  # noqa: E402
from proportion_guide.core import shortcuts  # noqa: E402
from proportion_guide.kinds import base, rounds  # noqa: E402


def labels(declares):
    """The labels of the guides whose kind `declares` something, once each."""
    return sorted({kind.label for kind in kinds.all_kinds() if declares(kind)})


class KeyTest(unittest.TestCase):
    def test_a_key_is_read_from_an_event(self):
        pressed = SimpleNamespace(type="R", value="PRESS", shift=True, ctrl=False)
        self.assertTrue(shortcuts.TURN.pressed(pressed))
        self.assertFalse(shortcuts.TURN.released(pressed))
        self.assertTrue(shortcuts.FINE.held(pressed))
        self.assertFalse(shortcuts.FREE.held(pressed))

    def test_the_header_says_what_the_keys_do_for_a_drag(self):
        self.assertIsNone(shortcuts.drag_help())
        self.assertEqual(shortcuts.drag_help(step="5°"), "Steps of 5°  |  Shift: fine")
        self.assertEqual(
            shortcuts.drag_help(step="5°", fine=True, freeing=("alone", "both"), turn_step="5°"),
            "Ctrl: alone  |  Fine, free of steps  |  release Shift: steps of 5°  |  R: turn",
        )
        self.assertEqual(
            shortcuts.drag_help(freeing=("alone", "both"), free=True, catching=True),
            "Release Ctrl: both  |  Shift: no snapping",
        )
        self.assertEqual(
            shortcuts.drag_help(can_hold=True, axis=2),
            "Move along Z  |  Z: free, X, Y, Z: other axis",
        )
        self.assertEqual(
            shortcuts.drag_help(turning=True, turn_step="5°", catching=True),
            "Turn  |  Steps of 5°  |  Shift: fine  |  R: back to the handle",
        )


class UniformTest(unittest.TestCase):
    """What keeps one key for one action across the guides."""

    def test_no_module_names_a_key_but_the_one_of_the_shortcuts(self):
        named = re.compile(
            r"event\.(shift|ctrl|alt|oskey)\b"
            r"|[\"'](LEFT_SHIFT|RIGHT_SHIFT|LEFT_CTRL|RIGHT_CTRL|LEFT_ALT|RIGHT_ALT|ESC"
            r"|LEFTMOUSE|RIGHTMOUSE)[\"']"
        )
        for module in (ROOT / "proportion_guide").rglob("*.py"):
            if module.name != "shortcuts.py":
                with self.subTest(module=module.name):
                    self.assertIsNone(named.search(module.read_text(encoding="utf-8")))

    def test_the_documentation_lists_the_guides_using_each_key(self):
        rows = {}
        for line in (ROOT / "docs" / "shortcuts.md").read_text(encoding="utf-8").splitlines():
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if len(cells) == 4:
                rows[cells[0]] = sorted(cells[3].split(", "))
        self.assertEqual(rows["`Ctrl`"], labels(lambda kind: kind.free_handles))
        self.assertEqual(rows["`R`"], labels(lambda kind: kind.key_turn_step))
        self.assertEqual(rows["`X`, `Y`, `Z`"], labels(lambda kind: kind.axis_handles))

    def test_every_guide_turning_does_it_the_same_way_and_has_no_handle_for_it(self):
        for kind in kinds.all_kinds():
            if kind.key_turn_step:
                with self.subTest(kind=kind.id):
                    self.assertIs(type(kind).turn, rounds.TurnMixin.turn)
                    self.assertEqual(kind.key_turn_step, f"{math.degrees(rounds.ANGLE_STEP):g}°")
                    self.assertNotIn("turn", " ".join(kind.handle_help.values()).lower())
            else:
                self.assertIs(type(kind).turn, base.GuideKind.turn)

    def test_what_ctrl_frees_is_a_handle_with_two_things_to_say(self):
        for kind in kinds.all_kinds():
            with self.subTest(kind=kind.id):
                self.assertLessEqual(set(kind.free_handles), set(kind.handle_help))
                self.assertTrue(all(len(said) == 2 for said in kind.free_handles.values()))


if __name__ == "__main__":
    unittest.main()
