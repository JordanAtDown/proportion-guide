# Changelog

What is new in each version of Sculpt Guides. Pending changes go under "Unreleased", in the
`### Added`, `### Changed`, `### Fixed` or `### Removed` subsections.

## [Unreleased]

## [1.9.0] - 2026-12-11

### Added

- A *Quad* guide, in the *3D* row: four corners joined by four lines, which you place anywhere in
  space. It is added as a rectangle through the middle of the model, facing the view you add it from.
  Drag a corner in the plane of the screen, or hold X, Y or Z to move it along an axis; the grip in
  the middle moves all four. Like a volume, it can fade where the model covers it. Its plane is
  filled with the color of the guide (*Fill* in *Appearance*, 25 % by default, none at zero), and
  *Snap To Target* makes the corners catch on the *Face* of the target object, or in the middle of
  its *Volume*, as Blender's own snapping does; hold Shift to move freely.
- A button after the views of *Shown In*, with the icon of the *All* filter: it shows a 2D guide in
  every view at once.
- Vertical medians on a cube, for the front and back and for the sides. Each of the three families
  of medians (*Horizontal*, *Front / Back*, *Sides*) has a button that switches it on and off, and its
  own choice of *Half*, *Thirds* or *Custom*. Every line can be named in *Texts*.
- A color for the medians of a cube, to tell them from its edges. They keep the color of the guide
  until you choose one.

### Changed

- The *Volume* row of the sidebar is now called *3D*.
- A cube, and a sphere shaped as an ellipsoid, have a grip on each of their six sides. Dragging one
  changes both opposite sides, as before; hold Ctrl to move that side alone, the opposite one staying
  where it is.

## [1.8.0] - 2026-12-08

### Added

- Filters beside the list of guides, one for each view: a 3D view then only lists and shows the 2D
  guides of the views you tick. Tick several to add them up. Volumes come back with all six views
  ticked, or with *All*, which is ticked to start with and shows every guide. Each 3D view has its
  own filters.
- A *Triangle* guide, in the *2D* row. It is added isosceles and closed; untick *Closed* to leave it
  open at its base. A grip at the end of each side changes the angle and length of both sides, or of
  that side alone while you hold Ctrl until you release the mouse. A grip at the tip raises or lowers
  it, or moves it anywhere with Ctrl. The angle at the tip goes by steps of 5°; hold Shift for fine
  adjustments. Another grip on the base resizes the triangle, and a button beside the recentering one
  makes it isosceles again, with the angles it was added with. Its angles are written while it is
  unlocked.

### Changed

- To turn a *Line* or a *Triangle* guide, press R while dragging any of its grips: it turns by steps
  of 5°, finely with Shift, and R again goes back to the grip.
- The grip at the end of the first line of a *Line* guide now only stretches the guide, and snaps to
  the other guides.

## [1.7.0] - 2026-12-08

### Changed

- Showing and hiding guides applies to one 3D view only: the eye of a guide, *Show All* and *Hide
  All* change the view whose sidebar you use, and the other views keep their guides. It is saved in
  the .blend file. A view just split off, or opened in a new window, starts with the guides shown.

## [1.6.0] - 2026-12-07

### Changed

- The *2D* guides are added from a single row of buttons.
- *Cross* and *Tilted Line* guides are replaced by one *Line* guide, the first of those buttons. It
  has one line, or up to four with its *Line* setting: the second crosses the first square, and the
  next two come at 45°, one on each side. A new grip at the end of the first line turns and
  stretches the whole guide, and another sets the length of the other lines alone. The *Angle* field
  is gone from the panel: the angle is written beside the grip while the guide is unlocked. Crosses
  and tilted lines of older files keep their shape, without the angle while locked.
- On a cross, the grip at the end of the first line now turns the guide too, by steps of 5°, and no
  longer snaps to the other guides.

### Removed

- The button adding a single horizontal or vertical line: use the *Line* guide, turned as you like.
  Such lines in existing files still work as before.

## [1.5.0] - 2026-12-07

### Added

- While you drag a handle of a 2D guide, it snaps to the lines, ends and centers of the other 2D
  guides in the view, to align them exactly. Hold Shift to place it freely. The grip that turns a
  tilted line keeps its 5° steps instead.
- Spheres and cubes fade the lines of their far side where the model covers them. A button beside
  the grip that recenters them, or *Fade Back* under *Appearance*, turns this on or off, and *Back
  Opacity* sets how much of the covered lines stays visible. Guides of older files stay as they
  were.

## [1.4.1] - 2026-12-07

### Changed

- The tooltip of the tilted line speaks of a slope of the model rather than of the face.

### Removed

- Guides saved by version 1.1 or older are no longer converted when their file is opened: check the
  views they show in and their text size.

## [1.4.0] - 2026-12-07

### Added

- Support for Blender 3.6 LTS and newer, instead of 4.5. Blender 3.6 to 4.1 install the
  `legacy-sculpt-guides` zip of the GitHub release; there, the line names are labels beside their
  fields rather than hints inside them.

## [1.3.0] - 2026-12-06

### Added

- *Circle* guides, in the *2D* buttons: a circle around the model that shows in the views you turn on,
  with its center and radius to drag, 1 to 6 concentric *Rings*, and a name. Its *Inside* setting,
  *Half*, *Thirds* or *Cross*, adds the lines across it.
- *Cross* guides: two lines crossing at a center, each with its own length to drag.
- *Tilted Line* guides: a line at an *Angle*, turned and lengthened by a grip at its end, with its angle
  written beside it. The grip turns it by steps of 5°, or finely while Shift is held.
- *Sphere* guides, in a new *Volume* block: the outline, a meridian and the equator of a sphere, seen
  alike from every direction and in perspective. Its *Shape* setting is *Sphere*, resized by a single
  handle on its outline, or *Ellipsoid*, stretched by a handle for each of its width, depth and height;
  choosing *Sphere* makes it round again. Its *Median* setting, *Half*, *Thirds* or *Custom*,
  cuts it into 2 to 6 horizontal slices, each median with a name of its own.
- *Cube* guides, in the *Volume* block: a box around the model, aligned with the axes and seen from every
  direction, with a handle for each of its width, depth and height. It has the same *Median* setting as
  the sphere.
- A handle on the outline of a sphere, an ellipsoid or a cube, with its own icon of two diagonal arrows,
  resizes the whole volume at once.
- Dragging the center of a sphere, a cube, a cross or a tilted line moves it freely in the view; press X, Y or Z while
  dragging to hold the move to that axis, and the same key again to free it.
- *Sides* setting of the sphere, *Loomis*: two vertical planes cut its sides off, as in Loomis's method
  for the head, with a *Cut* slider for how far from the center they stand, and a *Color* of their own
  to tell them from the medians.
- A grip beside the others in the view centers a guide on its model, keeping its size.
- Hovering or dragging a handle stresses the lines it changes, in white with a halo of the color of the
  guide, and fades the other lines of the guide while it is dragged.

### Changed

- The zip is now named `sculpt-guides-X.Y.Z.zip`, and the extension is described as "Sculpt guides over
  the 3D view".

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
