# SPDX-License-Identifier: GPL-3.0-or-later
"""The kinds of guides: see `base` for what a kind is and how to add one, and `/docs`.

Importing a module registers the kinds it defines. The order below is the order of the buttons, and
of the `kind` enum stored in .blend files: add new kinds at the end.
"""

# One import after the other: importing a module registers its kinds, and this is their order.
from . import lines  # noqa: F401  # isort: skip
from . import rounds  # noqa: F401  # isort: skip
from . import spheres  # noqa: F401  # isort: skip
from . import crosses  # noqa: F401  # isort: skip
from . import cubes  # noqa: F401  # isort: skip
from . import tilts  # noqa: F401  # isort: skip
from . import triangles  # noqa: F401  # isort: skip
from . import quads  # noqa: F401  # isort: skip
from .base import (  # noqa: F401
    SWITCHED_MEDIANS,
    Curve,
    Dimension,
    Drawing,
    FlatKind,
    GuideKind,
    Segment,
    Sight,
    Text,
    VolumeKind,
    all_kinds,
    buttons,
    by_dimension,
    describe_handle,
    get,
    handle_keys,
    of,
    register,
    sight_of_region,
)
