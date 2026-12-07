# SPDX-License-Identifier: GPL-3.0-or-later
"""The "Line" guide as added: with one line until more are asked for. Plain Python: no Blender
dependency. All it does is in `pivots.py`.
"""

from .base import register
from .pivots import PivotKind


@register
class Tilt(PivotKind):
    id = "TILT"
    description = "A line at any angle, which others can cross at its center"
    family = "tilt"
    first_button = True
    lines_field = "line_count"
