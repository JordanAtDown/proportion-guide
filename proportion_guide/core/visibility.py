# SPDX-License-Identifier: GPL-3.0-or-later
"""Which guides one 3D view shows. Plain Python: no Blender dependency."""


class ViewVisibility:
    """What was chosen in a 3D view. The guides it says nothing of are shown as they are saved.

    `visible` is the saved flag of a guide, and `uid` what tells it from the others.
    """

    def __init__(self, default=None, overrides=None):
        # After showing or hiding all, whether the guides added later show; None before that.
        self.default = default
        # The guides set one by one since: {uid: shown}.
        self.overrides = dict(overrides or {})

    def shows(self, uid, visible):
        usual = visible if self.default is None else self.default
        return self.overrides.get(uid, usual)

    def set(self, uid, shown):
        self.overrides[uid] = shown

    def set_all(self, shown):
        self.default = shown
        self.overrides.clear()

    def to_data(self):
        """What to save, as plain data."""
        return {"default": self.default, "guides": self.overrides}

    @classmethod
    def from_data(cls, data):
        return cls(data["default"], data["guides"])
