# SPDX-License-Identifier: GPL-3.0-or-later
"""The keys of the extension, what each one does, and what is said about them. Plain Python: no
Blender dependency.

All of them work while a handle is dragged, never outside, where keys are Blender's. This is the
only module naming a key: read `docs/shortcuts.md` before using one or adding one. Searching for
`shortcuts.TURN`, `shortcuts.FINE`... finds all the code of a key.
"""

from typing import NamedTuple


class Key(NamedTuple):
    """A key or a mouse button, by the event types Blender gives it. A modifier is also read on
    any event, by the name of its flag there."""

    label: str  # as it is said
    events: tuple
    modifier: str = ""

    def pressed(self, event):
        """Whether an event is this key being pressed."""
        return event.type in self.events and event.value == "PRESS"

    def released(self, event):
        """Whether an event is this key being let go."""
        return event.type in self.events and event.value == "RELEASE"

    def held(self, event):
        """Whether this modifier is down during an event."""
        return getattr(event, self.modifier)


# Free of the steps of a handle, and of the snapping to the other guides.
FINE = Key("Shift", ("LEFT_SHIFT", "RIGHT_SHIFT"), "shift")
# Free of a symmetry: see `GuideKind.free_handles`.
FREE = Key("Ctrl", ("LEFT_CTRL", "RIGHT_CTRL"), "ctrl")
# Turn the guide, as in Blender, and back: see `GuideKind.key_turn_step`.
TURN = Key("R", ("R",))
# Hold a move to an axis of the world, as in Blender: see `GuideKind.axis_handles`.
AXES = {"X": 0, "Y": 1, "Z": 2}
# End a drag, keeping it or not.
CONFIRM = Key("Left click", ("LEFTMOUSE",))
CANCEL = Key("Esc", ("ESC", "RIGHTMOUSE"))


def _steps(step, fine):
    if fine:
        return f"Fine, free of steps  |  release {FINE.label}: steps of {step}"
    return f"Steps of {step}  |  {FINE.label}: fine"


def drag_help(
    *,
    fine=False,
    free=False,
    step=None,
    freeing=None,
    turn_step="",
    turning=False,
    can_hold=False,
    axis=None,
    catching=False,
):
    """What the header says of a drag: what the keys do for it. None for nothing.

    `fine` and `free` are the modifiers held. The handle moves by a `step`, if any; `freeing` is
    what `FREE` does while held and once let go. The guide turns with `TURN` by `turn_step`, and is
    doing so while `turning`. The move can be held to an `axis` if `can_hold`, and catches on the
    other guides if `catching`.
    """
    if turning:
        return f"Turn  |  {_steps(turn_step, fine)}  |  {TURN.label}: back to the handle"
    parts = []
    if freeing:
        held, let_go = freeing
        parts.append(f"Release {FREE.label}: {let_go}" if free else f"{FREE.label}: {held}")
    if step:
        parts.append(_steps(step, fine))
    else:
        keys = ", ".join(AXES)
        if can_hold and axis is None:
            parts.append(f"Move freely  |  {keys}: hold to an axis")
        elif can_hold:
            name = list(AXES)[axis]
            parts.append(f"Move along {name}  |  {name}: free, {keys}: other axis")
        if catching:
            said = f"Release {FINE.label}: snap to guides" if fine else f"{FINE.label}: no snapping"
            parts.append(said)
    if turn_step:
        parts.append(f"{TURN.label}: turn")
    return "  |  ".join(parts) or None
