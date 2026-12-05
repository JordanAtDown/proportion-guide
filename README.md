# Proportion Guide

[![CI](https://github.com/JordanAtDown/proportion-guide/actions/workflows/ci.yml/badge.svg)](https://github.com/JordanAtDown/proportion-guide/actions/workflows/ci.yml)

A Blender extension that draws highly readable proportion guides over the 3D view, for sculpting a
head.

A guide is a single line, or a division into equal parts between two bounds. Guides stack like
layers, each with its own color, and are adjusted with the mouse right on the model. They show in
the views facing the head, and can persist while you turn around it, without adding anything to the
scene.

## Requirements

Blender 4.5 LTS or newer.

## Installation

Proportion Guide has been submitted to Blender Extensions, where it is
[awaiting review](https://extensions.blender.org/approval-queue/proportion-guide/#about). Until it
is approved, install it from GitHub:

1. Download `proportion_guide-X.Y.Z.zip` from the
   [latest release](https://github.com/JordanAtDown/proportion-guide/releases/latest).
2. In Blender, open *Edit › Preferences › Get Extensions*.
3. In the *⌄* menu at the top right, choose *Install from Disk* and select the zip.

To update the extension, install the zip of the new version the same way.

## Getting started

1. Select the head and switch to the front view (`Numpad 1`).
2. Open the sidebar of the 3D view (`N`), *Proportion Guide* tab, and add a guide.
3. Turn on *Edit in View* to adjust it with the handles; turn it off to go back to sculpting.

Hover over a button or a handle to see what it does.

## What's new

See the [changelog](CHANGELOG.md) or the
[releases](https://github.com/JordanAtDown/proportion-guide/releases).

## Contributing

Setup, tests and releases are described in [CONTRIBUTING.md](CONTRIBUTING.md) (in French).

## License

[GPL-3.0-or-later](LICENSE).
