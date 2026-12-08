# SPDX-License-Identifier: GPL-3.0-or-later
"""What differs between the versions of Blender supported.

`Blender` says what the rest of the extension asks for; a class for each generation answers it,
inheriting from the one before and overriding only what changed. `blender` is the one running: no
other module looks at the version.
"""

from abc import ABC, abstractmethod

import bpy


class Blender(ABC):
    # The first version a class is for.
    since: tuple

    @abstractmethod
    def hinted_field(self, layout, data, name, hint):
        """A text field showing `hint` while empty, where Blender can."""

    @abstractmethod
    def titled_fields(self, column, data, heading, fields):
        """Text fields in a column headed `heading`, told apart by their titles: (name, title)."""

    @abstractmethod
    def flips_list_flags(self, inverted):
        """Whether Blender flips the flags a list filters its rows with, its search being
        `inverted` or not."""


class Blender36(Blender):
    """Text fields have no hint inside them: titles are written beside them."""

    since = (3, 6, 0)
    # Of the width: Blender would leave a label too little room in a narrow sidebar.
    LABEL_WIDTH = 0.35

    def hinted_field(self, layout, data, name, hint):
        layout.prop(data, name, text="")

    def titled_fields(self, column, data, heading, fields):
        # A field alone under a heading saying the same needs no label.
        labelled = [title for _name, title in fields] != [heading]
        for name, title in fields:
            row = column
            if labelled:
                row = column.split(factor=self.LABEL_WIDTH, align=True)
                row.label(text=title)
            row.prop(data, name, text="")

    def flips_list_flags(self, inverted):
        return inverted


class Blender41(Blender36):
    """Text fields show a hint while empty."""

    since = (4, 1, 0)

    def hinted_field(self, layout, data, name, hint):
        layout.prop(data, name, text="", placeholder=hint)

    def titled_fields(self, column, data, heading, fields):
        for name, title in fields:
            self.hinted_field(column, data, name, title)


class Blender45(Blender41):
    """A list filtering its rows inverts its search by itself."""

    since = (4, 5, 0)

    def flips_list_flags(self, inverted):
        return False


# Newest first.
GENERATIONS = (Blender45, Blender41, Blender36)


def for_version(version):
    """The implementation for a version of Blender."""
    return next(generation for generation in GENERATIONS if version >= generation.since)()


blender = for_version(bpy.app.version)
