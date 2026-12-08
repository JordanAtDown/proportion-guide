# SPDX-License-Identifier: GPL-3.0-or-later
"""What each 3D view does of the guides, apart from the other views.

What a view chose is a `core.choices.ViewChoices`, kept by `view_store`.
"""

from . import kinds, view_store
from .core import listing


def identify(guide):
    """The uid of a guide, given to it if it has none yet, as those of older files."""
    if not guide.uid:
        guide.uid = view_store.new_id()
    return guide.uid


def eye(space, guide):
    """Whether the eye of a guide is open in a 3D view."""
    chosen = view_store.read(space, guide.id_data.proportion_guide)
    return chosen.visibility.shows(guide.uid, guide.visible)


def shows(space, guide):
    """Whether a 3D view shows a guide: its eye is open, and the filters keep it."""
    chosen = view_store.read(space, guide.id_data.proportion_guide)
    return chosen.visibility.shows(guide.uid, guide.visible) and listing.matches(
        guide, kinds.of(guide).uses_views, chosen.filters
    )


def show(space, guide, shown):
    settings = guide.id_data.proportion_guide
    chosen = view_store.read(space, settings)
    chosen.visibility.set(identify(guide), shown)
    view_store.write(space, settings, chosen)


def show_all(space, settings, shown):
    chosen = view_store.read(space, settings)
    chosen.visibility.set_all(shown)
    view_store.write(space, settings, chosen)


def filters(space, settings):
    """The views whose guides a 3D view keeps, none for all of them."""
    return view_store.read(space, settings).filters


def set_filters(space, settings, chosen_filters):
    chosen = view_store.read(space, settings)
    chosen.filters = frozenset(chosen_filters)
    view_store.write(space, settings, chosen)


def listed(space, settings):
    """For each guide, whether the filters of a 3D view keep it in its list. All without a view."""
    chosen = filters(space, settings) if space else ()
    return [listing.matches(guide, kinds.of(guide).uses_views, chosen) for guide in settings.guides]


def sight(context, guide):
    """What the current region sees of a guide, None if it is not shown there."""
    if not shows(context.space_data, guide):
        return None
    return kinds.sight_of_region(guide, context.region_data)
