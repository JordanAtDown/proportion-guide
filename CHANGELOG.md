# Changelog

What is new in each version of Sculpt Guides. Pending changes go under "Unreleased", in the
`### Added`, `### Changed`, `### Fixed` or `### Removed` subsections.

## [Unreleased]

## [1.2.0] - 2026-12-06

### Added

- *Target Object*: each guide is placed around an object, the active one when the guide is added or
  another picked with the eyedropper, and follows it when it is moved, turned or resized as an
  object. Sculpting or editing its shape leaves the guide where it is.
- *Custom* guides, divided into 2 to 6 equal parts, each line with its own name.
- *Part Label*: a text of your own, such as *one eye*, written beside each part of a divided guide
  instead of its fraction.
- *Free* view mode: a guide stays in front of the model while the view is turned away from one
  of its views, and can still be edited there. Each guide has its own angle it stays up to and its
  own distance from the model; new guides start in this mode, 0.2 m away and up to 90 degrees.

### Changed

- The extension is renamed *Sculpt Guides*, and so is its sidebar tab. Guides of existing files are
  untouched.
- Back, bottom, right and left views each have their own toggle; *Front* also covered the back view,
  *Top* the bottom view and *Side* both sides. Guides of existing files show where they did.
- Guides are added with four icons, *Line*, *Half*, *Thirds* and *Custom*, with horizontal lines.
- *Direction* makes the lines horizontal or vertical, in every view. A guide divides what the view
  shows: horizontal lines the height, or the depth from above; vertical lines the width, or the depth
  from the side, with the same proportions of the model. Any view can be turned on; new guides show
  from the front, the back and the sides. Guides formerly named *Height* and *Width* are now
  *Horizontal* and *Vertical*; *Depth* guides of existing files still work.
- A guide in *Fixed* view mode, as all guides of existing files, only shows in orthographic views
  looking straight at it; it no longer shows in a perspective view that happens to face them.
- The bar stays on the side chosen as you see it: *Right* is on the right of the screen from every
  view. From the back and the left, the lines are mirrored about the model.
- Each guide has a padlock in the list, replacing *Edit in View*: while it is open, the active guide
  shows its handles. New guides are unlocked, those of existing files locked.
- The active guide starts with *Type*, *Shown In*, *Direction* and *Bar*, chosen with
  icons.
- The text size is chosen for each guide, in *Texts*; guides of existing files keep theirs.
- A shorter sidebar: settings without effect are hidden, the texts of a guide (*Part Label*,
  *Fraction*, formerly *Fractions*, and *Line Names*) are gathered in *Texts*, and the look of the
  lines and texts in *Appearance*; both start closed.

### Removed

- The *Fit to Active Object* button, replaced by *Target Object*.
- The sidebar fields for the bounds and the line length: adjust them with the handles in the view.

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
