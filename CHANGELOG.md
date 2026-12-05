# Changelog

What is new in each version of Proportion Guide. Pending changes go under "Unreleased", in the
`### Added`, `### Changed`, `### Fixed` or `### Removed` subsections.

## [Unreleased]

### Added

- *Parts* guides, divided into 2 to 6 equal parts, each line with its own name.
- *Part Text*: a text of your own, such as *one eye*, written beside each part of a divided guide
  instead of its fraction.
- *Persist in Free View*: a guide stays in front of the model while the view is turned away from one
  of its views, up to an angle shared by all the guides, and can still be edited there. Its distance
  from the model is adjusted for each view.

### Changed

- Back, bottom, right and left views each have their own toggle; *Front* also covered the back view,
  *Top* the bottom view and *Side* both sides. Guides of existing files show where they did.

## [1.1.0] - 2026-12-05

### Changed

- Works with Blender 4.5 LTS and newer; Blender 5.3 was required before.

## [1.0.1] - 2026-12-05

### Changed

- Clearer description in Blender's extension list, with a link to the project and the *3D View*
  and *Sculpt* tags.

## [1.0.0] - 2026-12-05

### Added

- First version of the extension, for Blender 5.3.
- Proportion guides drawn in front of the model without adding anything to the scene, including in
  Sculpt Mode, and shown only in front, side and top views.
- Single line, half and thirds guides, for height, width or depth.
- Guides stacked like layers, each with its own color, visibility, order, line width, opacity and
  line names.
- Text settings shared by all guides: size, shadow and background.
- A bar joining the lines of a half or thirds guide, with the fractions, to move the whole guide or
  take it further from the model, and to put it on the other side (left or right, bottom or top).
- Bounds and line length adjusted with the mouse (*Edit in View*) or in the sidebar.
