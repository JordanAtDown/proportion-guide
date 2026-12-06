# SPDX-License-Identifier: GPL-3.0-or-later
"""Put guides around objects, and keep them there as the objects are moved and resized."""

import bpy
from bpy.app.handlers import persistent
from mathutils import Vector

from . import geometry

# Objects without a surface or bones: there is nothing to place a guide around.
_SHAPELESS = {"EMPTY", "CAMERA", "LIGHT", "LIGHT_PROBE", "SPEAKER"}


def can_target(obj):
    return obj.type not in _SHAPELESS


def object_box(obj, depsgraph):
    """World-space bounding box of an object, or None if there is none or it has no extent."""
    if obj is None or not can_target(obj):
        return None
    evaluated = obj.evaluated_get(depsgraph)
    corners = [evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box]
    box_min = tuple(min(corner[i] for corner in corners) for i in range(3))
    box_max = tuple(max(corner[i] for corner in corners) for i in range(3))
    if all(high - low <= 1e-6 for low, high in zip(box_min, box_max, strict=True)):
        return None
    return box_min, box_max


def object_matrix(obj, depsgraph):
    """Where an object stands, how it is turned and its scale, as 16 numbers."""
    return tuple(value for row in obj.evaluated_get(depsgraph).matrix_world for value in row)


def frame(guide, guides, box):
    """Set the bounds and line length of a guide to frame a world-space box."""
    # The target is remembered first: writing the guide dirties the depsgraph, and its next
    # evaluation would have `follow_targets` move the guide again from the previous target's box.
    if guide.target:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        seen = object_box(guide.target, depsgraph)
        if seen:
            _remember(guide, object_matrix(guide.target, depsgraph), seen)
    # Older guides are lower in the list: each bar goes a step past theirs, not to hide them.
    position = next(i for i, other in enumerate(guides) if other.as_pointer() == guide.as_pointer())
    neighbors = sum(
        other.axis == guide.axis and other.bar == guide.bar and other.kind != "LINE"
        for other in list(guides)[position + 1 :]
    )
    guide.box_min, guide.box_max = box
    guide.start, guide.end, low, high = geometry.fit(guide.kind, guide.axis, *box)
    if guide.kind != "LINE" and guide.bar != "NONE":
        low, high = geometry.stagger(guide.axis, low, high, guide.bar, neighbors)
    guide.extent_min, guide.extent_max = low, high


def _remember(guide, matrix, box):
    """Keep the transform and box of the target, to measure its next move from."""
    guide.target_matrix = matrix
    guide.target_min, guide.target_max = box


@persistent
def follow_targets(scene, depsgraph):
    """Move and resize the guides whose object was.

    A change of shape alone, as by sculpting, leaves their bounds where they were put.
    """
    # Nothing is written while rendering, nor in a linked scene, which cannot be saved.
    if scene.library is not None or bpy.app.is_job_running("RENDER"):
        return
    for guide in scene.proportion_guide.guides:
        box = object_box(guide.target, depsgraph)
        if not box:
            continue
        matrix = object_matrix(guide.target, depsgraph)
        seen = tuple(guide.target_min), tuple(guide.target_max)
        moved = not geometry.same_values(guide.target_matrix, matrix)
        if not moved and geometry.same_box(seen, box):
            continue
        if moved and seen[0] != seen[1]:  # never seen yet: nothing to measure from
            # Applying a transform changes the matrix but not the box: nothing then moves.
            geometry.follow(guide, seen, box)
        _remember(guide, matrix, box)


def register():
    bpy.app.handlers.depsgraph_update_post.append(follow_targets)


def unregister():
    bpy.app.handlers.depsgraph_update_post.remove(follow_targets)
