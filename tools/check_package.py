"""Check that a built zip can be imported, registered and unregistered by Blender."""

import sys
import tempfile
import zipfile
from pathlib import Path

import bpy  # noqa: F401  (must be loaded before the extension)

sys.dont_write_bytecode = True

with tempfile.TemporaryDirectory() as directory:
    package = Path(directory) / "proportion_guide"
    with zipfile.ZipFile(sys.argv[1]) as archive:
        archive.extractall(package)
    sys.path.insert(0, directory)

    import proportion_guide

    # Two cycles: the second one catches an incomplete unregistration.
    for _ in range(2):
        proportion_guide.register()
        proportion_guide.unregister()

print(f"Package OK: {sys.argv[1]}")
