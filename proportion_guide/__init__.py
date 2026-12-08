# SPDX-License-Identifier: GPL-3.0-or-later
"""Sculpt Guides extension for Blender."""

from . import operators, placement, properties, view_store
from .ui import draw, handles, panel

# The data first: the other modules rely on it.
_MODULES = (properties, view_store, placement, operators, handles, panel, draw)


def register():
    """Register the extension's Blender classes."""
    for module in _MODULES:
        module.register()


def unregister():
    """Unregister them, in reverse order."""
    for module in reversed(_MODULES):
        module.unregister()
