# SPDX-License-Identifier: GPL-3.0-or-later
"""Which guides the filters of a 3D view keep. Plain Python: no Blender dependency.

The view neither lists nor shows the guides they leave out.
"""

from . import geometry

# The button choosing no view: every guide is kept. It is never saved as a filter.
ALL = "ALL"
# In the order of their buttons.
FILTERS = (*geometry.ALL_VIEWS, ALL)


def matches(guide, uses_views, filters):
    """Whether the views chosen keep a guide: any of them is enough, none keeps all.

    `uses_views` is False for a guide seen from everywhere, as a volume: it is only kept with every
    view chosen, or none.
    """
    if not filters:
        return True
    if not uses_views:
        return set(filters) >= set(geometry.ALL_VIEWS)
    return any(geometry.shown(guide, view) for view in filters)


def clicked(filters, name):
    """The views chosen after a click on a button: that view added to the others or taken out, or
    none of them for `ALL`."""
    return frozenset() if name == ALL else frozenset(filters) ^ {name}


def neighbour(listed, index, step):
    """The next listed guide from `index`, going by `step` (1 or -1). None past the last one."""
    index += step
    while 0 <= index < len(listed):
        if listed[index]:
            return index
        index += step
    return None


def nearest(listed, index):
    """The listed guide closest to `index`, itself first. None if none is listed."""
    found = (at for at, is_listed in enumerate(listed) if is_listed)
    return min(found, key=lambda at: (abs(at - index), at < index), default=None)


def row_flags(listed, named, inverted, flipped, shown):
    """The flags Blender takes for the rows of the list: `shown` on those to draw.

    `listed` is what the filters keep. `named` holds the flags of the search by name, empty without
    one, and `inverted` says to keep what it does not find: never what the filters leave out.
    `flipped` says Blender then flips every flag given, which is undone here.
    """
    found = [bool(flag) != inverted for flag in named] if named else [True] * len(listed)
    return [
        shown if (kept and match) != flipped else 0
        for kept, match in zip(listed, found, strict=True)
    ]
