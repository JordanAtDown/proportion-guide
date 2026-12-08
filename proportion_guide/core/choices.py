# SPDX-License-Identifier: GPL-3.0-or-later
"""Everything one 3D view keeps for itself. Plain Python: no Blender dependency.

A new setting of a 3D view is a part of `ViewChoices`, and of nothing else: read `docs/state.md`.
"""

from .visibility import ViewVisibility


class ViewChoices:
    """What was chosen in one 3D view, saved as plain data.

    A choice added later reads as not made from the data saved before it: files of older versions
    are never rewritten.
    """

    def __init__(self, visibility=None, filters=()):
        # Which guides the view shows.
        self.visibility = visibility or ViewVisibility()
        # The views whose guides it keeps, none for all of them: see `listing`.
        self.filters = frozenset(filters)

    def to_data(self):
        return {**self.visibility.to_data(), "filters": sorted(self.filters)}

    @classmethod
    def from_data(cls, data):
        return cls(ViewVisibility.from_data(data), data.get("filters", ()))
