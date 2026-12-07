# SPDX-License-Identifier: GPL-3.0-or-later
"""The crosses of older files: the "Line" guide with two lines to begin with. Plain Python: no
Blender dependency. All it does is in `pivots.py`.

It only differs from the one of `tilts.py` by the setting counting its lines, whose default is two:
nothing rewrites the data of a file, so a saved cross needs a kind that reads as one.
"""

from .base import register
from .pivots import PivotKind


@register
class Cross(PivotKind):
    id = "CROSS"
    description = "Crossing lines, as the crosses of older versions"
    family = "cross"
    addable = False
    retired = True
    lines_field = "cross_line_count"
