"""Run Blender's own extension tool (build, validate) as shipped in the `bpy` package."""

import subprocess
import sys
from pathlib import Path

import bpy

tool = Path(bpy.utils.system_resource("SCRIPTS")) / "addons_core/bl_pkg/cli/blender_ext.py"
sys.exit(subprocess.call([sys.executable, str(tool), *sys.argv[1:]]))
