"""Check that a built zip can be imported, registered and unregistered by Blender."""

import sys
import tempfile
import zipfile
from pathlib import Path

import bpy  # (must be loaded before the extension)

sys.dont_write_bytecode = True

with tempfile.TemporaryDirectory() as directory:
    with zipfile.ZipFile(sys.argv[1]) as archive:
        # An extension zip holds the files of the package, a legacy add-on zip its folder.
        legacy = "proportion_guide/__init__.py" in archive.namelist()
        archive.extractall(directory if legacy else Path(directory) / "proportion_guide")
    sys.path.insert(0, directory)

    import proportion_guide

    if legacy and proportion_guide.bl_info["blender"] > bpy.app.version:
        sys.exit(f"bl_info refuses Blender {bpy.app.version_string}")

    # Two cycles: the second one catches an incomplete unregistration.
    for _ in range(2):
        proportion_guide.register()
        proportion_guide.unregister()

print(f"Package OK: {sys.argv[1]}")
