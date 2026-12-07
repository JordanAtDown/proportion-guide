"""Build the add-on zip for the Blender versions without extensions, older than 4.2.

legacy_zip.py OUTPUT.zip

Such a zip holds the folder of the package, which describes itself with a `bl_info` rather than a
manifest. It is written here, so that the sources stay those of an extension.
"""

import ast
import sys
import tomllib
import zipfile
from pathlib import Path

SOURCE = Path("proportion_guide")
MANIFEST = SOURCE / "blender_manifest.toml"
OLDEST = (3, 6, 0)


def bl_info(manifest):
    """The `bl_info` statement matching a manifest."""
    info = {
        "name": manifest["name"],
        "description": manifest["tagline"],
        "author": manifest["maintainer"],
        "version": tuple(int(part) for part in manifest["version"].split(".")),
        "blender": OLDEST,
        "location": "3D View > Sidebar > Sculpt Guides",
        "category": "3D View",
    }
    # Blender reads it from its first line to the first blank one.
    entries = "".join(f"    {key!r}: {value!r},\n" for key, value in info.items())
    return f"bl_info = {{\n{entries}}}\n"


def with_bl_info(source, manifest):
    """The source of `__init__.py` with a `bl_info` after its docstring."""
    lines = source.splitlines(keepends=True)
    end = ast.parse(source).body[0].end_lineno
    return "".join([*lines[:end], "\n", bl_info(manifest), *lines[end:]])


def build(output):
    manifest = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(SOURCE.rglob("*.py")):
            source = path.read_text(encoding="utf-8")
            if path == SOURCE / "__init__.py":
                source = with_bl_info(source, manifest)
            archive.writestr(path.as_posix(), source)
    print(f"Legacy add-on built: {output}")


if __name__ == "__main__":
    build(sys.argv[1])
