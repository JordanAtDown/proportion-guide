---
name: check-in-blender
description: Check Sculpt Guides in a running Blender window (drawing, handles, sidebar panel), with temporary preferences. Use after changing what shows on screen, before reporting a visual change, or to check a Blender version.
---

# Checking in a running Blender

Never use the user's real preferences. The installed Blender is `BLENDER` in the git-ignored
`local.mk`; other versions are beside it, managed by Blender Launcher. It may be a Windows
`blender.exe` called from WSL.

```bash
make build
B=/path/to/blender
export BLENDER_USER_RESOURCES=$(mktemp -d)        # temporary preferences
export WSLENV=BLENDER_USER_RESOURCES/p            # only for a Windows blender.exe from WSL
```

1. Install the extension.
   - 4.2 and newer:
     `"$B" --command extension install-file --repo user_default --enable dist/sculpt-guides-*.zip`,
     module `bl_ext.user_default.proportion_guide`.
   - 3.6 to 4.1: from a `--background` script, `bpy.ops.preferences.addon_install` of
     `dist/legacy-sculpt-guides-*.zip` then `addon_enable`; module `proportion_guide`.
2. In a `--background` script, set `preferences.filepaths.temporary_directory` to a temporary
   folder, `preferences.view.show_splash = False`, then `bpy.ops.wm.save_userpref()`. Without that
   folder, quitting overwrites the user's `quit.blend`.
3. Run the scenario: `"$B" --enable-event-simulate --python script.py`.

## Writing the scenario

- Drive the window from `bpy.app.timers` with `window.event_simulate`. Leave a timer tick between
  mouse move, press and release, or clicks get lost. End with `bpy.ops.wm.quit_blender()`, and
  start Blender under `timeout`: a failing script leaves the window open.
- Capture with `bpy.ops.screen.screenshot_area`. If captures come out black or grips do not answer,
  run again and compare with `bpy.ops.screen.screenshot` before blaming the extension.
- To show the Sculpt Guides sidebar tab, click it with `event_simulate`. Removing Blender's own
  panels instead makes its add-ons fail as it quits.
- With a Windows `blender.exe`, convert every file path with `wslpath -w`.

Look at the captures before reporting, and say which versions and captures were looked at.
