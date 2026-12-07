# Sculpt Guides

<img src="marketplace/icon.png" alt="Sculpt Guides logo" width="128">

[![CI](https://github.com/JordanAtDown/proportion-guide/actions/workflows/ci.yml/badge.svg)](https://github.com/JordanAtDown/proportion-guide/actions/workflows/ci.yml)
[![Blender Extensions: awaiting review](https://img.shields.io/badge/Blender_Extensions-awaiting_review-orange?logo=blender&logoColor=white)](https://extensions.blender.org/approval-queue/proportion-guide/#about)

A Blender extension that draws sculpt guides over the 3D view, for sculpting an object.

A guide is a line, a division into equal parts between two bounds, a circle, a cross, a tilted line, a sphere (which stretches into an ellipsoid), or a cube.
Guides stack like layers, each with its own color, and are adjusted with the mouse right on the model. They show in
the views facing the object, and can persist while you turn around it, without adding anything to the
scene.

![Adding line guides on a cube, adjusting them with their handles, then turning the view](marketplace/demo.gif)

## Requirements

Blender 3.6 LTS or newer.

## Installation

Sculpt Guides has been submitted to Blender Extensions, where it is
[awaiting review](https://extensions.blender.org/approval-queue/proportion-guide/#about). Until it
is approved, install it from GitHub.

### Blender 4.2 and newer

1. Download `sculpt-guides-X.Y.Z.zip` from the
   [latest release](https://github.com/JordanAtDown/proportion-guide/releases/latest).
2. In Blender, open *Edit › Preferences › Get Extensions*.
3. In the *⌄* menu at the top right, choose *Install from Disk* and select the zip.

### Blender 3.6 to 4.1

1. Download `legacy-sculpt-guides-X.Y.Z.zip` from the same release.
2. In Blender, open *Edit › Preferences › Add-ons*.
3. Click *Install*, select the zip, then enable *Sculpt Guides*.

To update the extension, install the zip of the new version the same way.

## Getting started

1. Select the object and switch to the front view (`Numpad 1`).
2. Open the sidebar of the 3D view (`N`), *Sculpt Guides* tab, and add a guide.
3. Adjust it with its handles; close its padlock in the list to go back to sculpting.

Hover over a button or a handle to see what it does.

## What's new

See the [changelog](CHANGELOG.md) or the
[releases](https://github.com/JordanAtDown/proportion-guide/releases).

## Contributing

Setup, tests and releases are described in [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[GPL-3.0-or-later](LICENSE).
