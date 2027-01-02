# Changelog

Easy Text v3, a Geometry Nodes text tool for Blender 5.3 and newer (up to 3.0.18: Blender 5.2 LTS and newer). The last number counts up by one with
every version (rule in `CLAUDE.md`). A release is the tag `v<version>`; its notes are the section below.

## 3.0.32 - 2027-01-02

### Added

- **Any number of lines**: the sidebar shows the text in one box in place of the four line fields. Shift
  Enter starts a line, Enter ends the edit, Escape drops it; a pasted text keeps its lines, and an empty
  line stays as a gap. It is Blender's own multi-line text box (new in 5.3): drag its lower edge for more
  rows. The lines are kept in the four fields the node groups have (the first three lines a field each, the
  rest in the last), so the node groups, presets, variants and the update are unchanged, and a text of an
  older version shows its lines in the box as it is. Measured: 400 lines, each with its own line index for
  Layers and Levels. Create Text keeps every line of its text.

### Known limits

- A text on the control panel holds about 4000 characters (its four fields keep 1023 bytes each). Past
  that the box says "Too long for the control panel" and the text stays as it was. A text on the modifier
  has no such limit.
- More than four lines are edited in the sidebar's box: the modifier in the Properties editor and the
  node of the control panel show the four fields, the last one with the rest of the lines in one row.
- A text whose object or control panel is linked from another file, or is an override, keeps its four
  fields in the sidebar: Blender does not save what is written into linked data.

## 3.0.31 - 2027-01-02

### Added

- **Freeze for Playback** (sidebar, under the font): bakes the finished, still text. While a text is frozen a
  frame costs the motion only. Measured with Blender 5.3.1 per frame, bevel and entrance on, open against
  frozen: "Easy Text" 39 and 1.5 ms; 132 letters 59 and 2.0 ms; 528 letters 68 and 3.4 ms; 132 letters with
  Fill Mode Grid 552 and 3.7 ms; 132 letters with three levels 271 and 3.7 ms. A text that changes releases
  its freeze by itself (the text, a size, the font, a level, a value on the control panel); a change of the
  animation keeps it. **Release** ends it by hand. A frozen text renders from its bake too. The button is
  off, with the reason as its tooltip, where a freeze would show a wrong text: Source = Number (the text
  itself runs), a keyframe or a driver on an input of the still text, a hidden or linked text. The bake is
  stored in the file: 132 letters with bevel add 6 MB (1.3 MB in a compressed file). Update Groups releases
  a frozen text first.

### Changed

- Speed: a level builds every different glyph once, as the text does since 3.0.29. Measured with Blender
  5.3.1, per change of a value: a credits block of 132 letters with one level 200 ms before, 72 ms now; with
  three levels 469 ms before, 135 ms now; the demo text with three levels 134 ms before, 113 ms now. A text
  that repeats no glyph takes the time it took. Fill Mode Grid keeps the old way. The levels of a file from
  before keep their mesh until their outlines are baked again, which the add-on does once with the next
  change of the text; from then on a level's letter that overlaps its neighbour is built without the
  neighbour, as the letters of the text are: its bevel is no longer narrowed there (up to 0.013 at size 1).
- Speed: the bevel uses all cores. Each body of a text is bevelled by itself, side by side (Blender's Mesh
  Bevel works on one core). Measured with Blender 5.3.1, per change of a value, 3.0.30 against now: two lines
  with eight bevel segments 87 and 74 ms; letters and digits (62 different glyphs) with three segments 168
  and 138 ms, with eight 297 and 192 ms; 132 letters with Fill Mode Grid 513 and 332 ms. A short text with
  three segments takes the time it took (34 ms). The shape is the same; the order of the faces in the mesh
  is not.
- Internal: the easing, the falloff, the range shapes, the bounds, the letter rule and the layer colour are
  node groups of their own (function library, order 28 of the cloud session). No result changes.

### Fixed

- Number text: the duration of the number works. Since 3.0.25 the number ran over the Duration of the
  animation and its own Duration did nothing, because both inputs had one name. The input in the panel
  Number is now **Number Duration**. Update Groups keeps what a text showed: a Number text takes the
  animation's Duration, with its keyframes or driver, as its Number Duration. The presets Count Up and
  Countdown set Number Duration; on a text that is not updated yet they ask for the update first.

### Known limits

- A bake made with Blender's own button in the modifier shows as frozen, but a change does not release it.
- Update Groups stops when a Number text has keyframes or a driver on the old Duration of the panel Number
  (they did nothing): delete them first.

## 3.0.30 - 2027-01-01

### Changed

- Fill Mode Grid is faster: the cap goes to the bevel as triangles, and one dense fill serves the front and
  the back cap. Measured with Blender 5.3.1 on the PC, Grid Cells 48, bevel on: "Easy Text" 90 to 57 ms
  (Bevel Width 0.01) and 83 to 51 ms (0.03); 132 letters 870 to 490 ms and 800 to 434 ms. N-gons for
  comparison: 32 ms and 51 ms. The grid keeps a few more cells at the outline than before.

### Added

- Effects, Scatter: input **Object**. The effect puts your own object on the text instead of the small
  spheres; the object's rotation and scale are kept, its origin lies on the surface.

## 3.0.29 - 2027-01-01

3.0.28 was no build: the number went to the owner's cleaned demo file.

### Changed

- Speed: the text builds every different glyph once and puts it on every letter. Measured with Blender 5.3.1,
  per change of a value, bevel on: a credits block of 132 letters 181 ms before, 53 ms now; 528 letters
  620 ms before, 64 ms now; with six bevel segments 1240 ms before, 96 ms now. A text that repeats no glyph
  takes the time it took. Fill Mode Grid keeps the old way (one grid over the whole text). The levels are
  still built for the whole text: with levels on they set the time, as before (the demo text with three
  levels: 129 ms before, 134 ms now; without levels 116 ms before, 83 ms now).
- A letter is the same wherever it stands. Where letters overlap (tight Character Spacing, script fonts) the
  neighbour no longer narrows the bevel of a letter. Letters that do not overlap are built as before.
- Smooth Angle: an edge at the angle is smooth, with one degree to spare. The default bevel turns by exactly
  the default 30 degrees from strip to strip, and rounding decided edge by edge which strips were sharp
  ("Easy Text" with the default bevel: 1203 sharp edges before, 384 now, the same on every build).

### Added

- Variants: Remove Variants takes away the variants of the active text, with their level helpers and their
  own copies of the control panel; it asks once. Variants of other texts stay.

### Fixed

- Update Groups stopped on a file whose text has an effect ("'Socket_0' object has no attribute 'value'").
  Nothing had changed in such a file; it updates now, with every value of the effect kept.
- Update Groups left the modules of an effect twice in the file (`FN Deform.001`). They keep their plain names
  now. A module your own node trees still use stays as it is, and a group of your own that only has the name
  of a module is never touched. Keyframes or drivers inside a module stop the update before anything changes,
  as they do inside the Easy Text groups.
- Update Groups: an input switched to an attribute stays switched to that attribute (it fell back to its
  value when the input's place in the group had changed between versions).

### Internal

- Function library: `.ET Range Shape` (the six range shapes, once for `.ET Animation` and `.ET Select`) beside
  `.ET Falloff`; results equal in 936 compared cases.
- Check `shape_check`: 44 texts compared by shape with a recorded build, whatever the order of the points.

## 3.0.27 - 2027-01-01

### Added

- Effects: every effect is its own modifier `ET Effect` after the text, any number of them, in any order.
  Deform (bend, twist, taper or stretch every letter about its own pivot), Displace (a noise on the surface)
  and Scatter (small spheres on the surface) run the owner's modules FN Deform, FN Displace and FN Scatter. Every effect has its own selection (letters, words or lines: every Nth, a range with a ramp,
  random, a falloff, a face side), a Strength, and Follow Animation, which lets the effect arrive with its
  letter.
- Sidebar panel Effects: Add Effect (Deform, Displace, Scatter) and, per effect, the eye, up, down, remove and
  only the inputs that effect uses.
- Fill Mode Grid: the caps as a grid of quads behind the bevel, at any Bevel Width and with the same cell on
  long lines (Grid Cells per line height, at most 200,000 cells in the whole text). Displace needs it to move
  the caps.

### Changed

- The text's output keeps its letter data as attributes (et_char_index, et_letter_index, et_word_index,
  et_line_index, et_pivot, et_face_group, et_weight, et_color, et_layer) for the effects and for your own
  nodes; et_pivot is where the letter is now. Keep Helper Attributes holds only the helpers of the mesh build.
  The export copy keeps et_color alone.

## 3.0.26 - 2027-01-01

### Added

- Join Letters per level: the offset outlines of a word's letters become one rim without faces inside each
  other; the rim moves with the word's first letter in a per-letter animation.

## 3.0.25 - 2027-01-01

### Added

- Number text: with Source = Number the text is a value that runs from From to To over Duration frames, shown as
  a number, a percent or a timecode (mm:ss, hh:mm:ss:ff), between Prefix and Suffix. Rounding is Nearest, Down
  or Up.
- Presets Count Up (0 to 100) and Countdown (10 to 0, every number for its whole second, 0 when the time is up)
  in a new group "Number".

## 3.0.24 - 2027-01-01

The first release since 3.0.6. New since then, each with its own section below: the animation engine (3.0.8),
Layers and colour layers (3.0.14, 3.0.16), fifteen more motion presets (3.0.15), the material library and the
GPL-3.0-or-later licence (3.0.17), exact loops (3.0.18), Blender 5.3 as the minimum (3.0.19), Levels with bevel
and UV (3.0.20, 3.0.22), My Presets and Variants (3.0.21), the update for copies of the control panel (3.0.23).

### Added

- Fourteen named edge profiles (Flat Chamfer, Faceted, Cavetto, Scotia, Fillet and Cove, Double Cove, Reverse
  Ogee, Roman Ogee, Bullnose, Thumbnail, Bead, Double Bead, Triple Step, Stair Round); their shoulders stay
  sharp at any Segments.

### Fixed

- A profile with a shoulder along the wall put its rings on the bevel's boundary plane, where the UV band took
  the wall's value: the band now follows such profiles too.

## 3.0.23 - 2027-01-01

### Added

- Update Node Groups also updates the copies of the control panel ("Easy Text.001") that variants of a
  control-panel text use: each copy becomes the new panel under its own name, with its values, keyframes and
  drivers. The Info line counts them.
- A copy you changed in the node editor (a node added, removed or muted, a link changed, another group on a
  node) is left as it is and named with the reason; its text keeps its mesh. A copy that is already current,
  or comes from a newer version, is not touched.
- An update that fails before the old groups are removed puts the file back as it was and says so. Later than
  that the message names Undo (Ctrl+Z), which takes the whole update back.

### Fixed

- A control panel and a copy that share one action no longer stop the update or mix their keyframes: the panel
  that moves gets its own copy of the action, the one that stays keeps its animation.

### Known limits

- Custom properties you added to a copy of the control panel are not carried over.
- A level with the text's bevel costs about as much as the bevel of the text: on a text of 27 letters with
  three levels one change of a level takes about half a second (3.0.21, flat levels: a quarter). Bevel off
  while setting the levels up keeps it fast.

## 3.0.22 - 2027-01-01

### Added

- A level has the text's bevel and UV map (same width, profile and segments), with a depth of its own. The
  arrows in a level's row move it towards the text or away from it; a narrow sidebar leaves them out.

### Fixed

- A driver on the control panel kept its old path after an update when an input in front of it had moved.
- Levels follow playback also when a Scene Time node or a driver elsewhere moves the text.
- The Levels panel says when a modifier after Easy Text removes the outlines, shows a wired field as wired
  and is read-only on a linked text or an override.
- The control panel's Mesh Generation node hides Level Count and Level Outlines.

## 3.0.21 - 2027-01-01

### Added

- My Presets, first in the Presets panel: Save Preset keeps the look of the text, its motion or both under a
  name; a click on the name applies it to any other text, in any file. A preset is one small JSON file in the
  presets folder of Easy Text (Open Presets Folder in the menu beside the button), so it can be copied to
  another computer. The words and the font of a text are never part of a preset. A material is stored by name:
  one of the bundled library is fetched when the file lacks it, any other missing one is skipped and counted
  in the Info line.
- Variants, a new panel. Make Variant puts an independent copy of the active text beside it, in the collection
  "Easy Text Variants": its values, keyframes and levels are its own, so changing one text leaves the other
  alone. It takes the first free spot beside the original.
- Variations makes a grid of such copies (2 to 24, in up to 8 columns) and varies the look preset, the depth
  and the bevel width, on request the font among those loaded in the file. The same seed gives the same grid.
  The rows go up from the original's row, a second grid starts above the first, and no two texts overlap. The
  motion of the text and every keyed or driven input stay as the original has them.

### Known limits

- A preset names materials, it does not carry them: an own material that the other file lacks is skipped.
- A variant of a text with the control panel in the node editor gets its own copy of that panel
  ("Easy Text.001").

## 3.0.20 - 2027-01-01

### Added

- Levels: up to five stacked copies of the text inside the same object, in the new Levels panel of the sidebar.
  A level has an Offset (its outline wider or narrower than the text's), Round Corners, a Shift along the
  depth, a Depth, a Scale from the centre of the text and a Material (with the library button). Add Level puts
  a wider step behind the last one; the presets are Outline, Frame, Steps and Inlay. New levels and presets
  are measured in the text's Size and get one colour that darkens from level to level. The row of a level
  shows the preview of its material and its offset; Refresh Outlines and Remove All Levels are in the menu
  beside the stack. A level moves with its letter in every animation, a fitted plate encloses the levels,
  and layers leave them alone.
- The offset outlines are made by the add-on with pyclipper 1.4.0 (MIT, bundled as wheels for Windows, Linux
  x86-64 and macOS) whenever the text or an Offset changes, and are saved with the file. A text made with an
  earlier version gets the Levels panel after Update.

### Fixed

- The footer of the control panel names Blender 5.3 and GPL-3.0-or-later (it still said 5.2 LTS and CC0).

### Known limits

- A level has no bevel and no UV map; its own profile and image are not built yet.
- Outlines are offset letter by letter: the levels of two letters overlap where they meet instead of merging.
- In a render a level keeps the outlines of its last bake: a keyframed Offset, Size, font or spacing moves the
  levels in the viewport only.
- Linux on ARM has no bundled pyclipper: the Levels panel says so there.
- The levels follow a text that changes through keyframes or drivers; a text fed by a Scene Time node
  without either follows only after another change. A modifier behind Easy Text that realizes instances
  stops the levels from following.

## 3.0.19 - 2027-01-01

### Changed

- Blender 5.3 is the minimum (owner's decision): the assets are built and saved with Blender 5.3.1 and the add-on
  needs 5.3.0 or newer. 3.0.18 is the last version for Blender 5.2 LTS.
- Texts made with an earlier version update as before (Update in the sidebar).

## 3.0.18 - 2026-12-31

### Changed

- Loop and Ping-Pong are exact loops: the animation is the same at frame f and one period later (Duration for
  Loop, twice the Duration for Ping-Pong). Delayed letters no longer stand still before their start; they keep
  their phase in every cycle, so a text made with 3.0.17 or earlier that uses Loop moves differently in its first
  cycle. Hide Before Start hides a letter until its start, as before.

## 3.0.17 - 2026-12-31

### Added

- Material library: 35 materials come with the add-on (metals, paints, glass, glow, plastics, stylized). The
  library button beside a material field, in every layer and at the base materials, lists them by category and
  appends the chosen one. Sources and licences: `assets/materials/CREDITS.md`.

### Changed

- Licence: from this version the node assets are GPL-3.0-or-later like the code (owner's decision); the assets of
  the versions up to 3.0.16 stay CC0. The bundled materials keep their own licences (CC0 1.0, MIT, GPL-3.0).

## 3.0.16 - 2026-12-31

### Added

- Colour layers: a layer's Mode is Material, Color, Gradient or Random Hue; the colour modes paint with the shared
  material ET Tint, which reads the face attribute et_color the layer stores; the gradient runs along the letters;
  presets Sunset Gradient and Confetti.

### Changed

- Every Nth Letter and Letter Range count letters without spaces (et_letter_index); the Layer slots are hidden in
  the modifier panel, the sidebar and the node editor show them.

### Known limits

- In Solid view a colour layer shows the grey of ET Tint unless Viewport Shading → Color is Attribute.

## 3.0.15 - 2026-12-31

### Added

- Fifteen more motion presets: Rise, Slide In, Line Reveal, Word Pop, Elastic Pop, Spring Up, Flip, Door, Spin In,
  Scatter In, Close In, Wave, Pulse, Untype, Sink Out. The Presets panel shows two groups, Look and Motion.

### Fixed

- Every motion preset sets the centre of rotation and scale, so Reveal does not keep "Word" after Word Pop.

## 3.0.14 - 2026-12-31

### Added

- **Layers** in the sidebar: a stack of up to eight material layers for a text. Add Layer puts a layer with a
  material of its own on top. Every layer has an eye, its material, the faces it paints (Front, Back, Side,
  Bevel, Plate), a rule (every letter, every Nth letter, word or line, a range, random) and only the parameters
  that rule uses; the arrows move it, and the upper layer wins. Presets: Two-Tone Words, Alternating Letters,
  Random Accents, Gold Rim, Rainbow. For both kinds of text; the stack is the layer inputs of the node groups,
  so the node editor shows the same layers.

### Known limits

- Keyframes and drivers on a layer's inputs stay on their slot when a layer is moved or removed. "Every Nth
  Letter" counts spaces.

## 3.0.13 - 2026-12-29

Channel order 9 of the cloud session, merged on the owner's PC, rebuilt with Blender 5.2.0 LTS and checked
there in 5.2.0 and 5.3.1.

Fixed

- Letters that touch or overlap are separate solids. Before, all letters were filled at once: neighbours whose
  corners coincide ("www" in the built-in font) were joined in that point and the bevel made a sliver there,
  and letters that overlap (a script font, tight spacing) got a hole where they overlap. "www.wxyz.vw" with
  Bevel Width 0.02: 574 pairs of faces that cut through each other before, none now. Segoe Script "Easy Text":
  the black wedge between x and t and the holes at the joins are gone. A text whose letters neither touch nor
  overlap is unchanged (panel text in the built-in font, Arial, Times New Roman, Impact: same vertices, same
  face counts) and takes the same time.
- A text of one single letter in a TrueType font (Arial, Times New Roman, DejaVu) lost that letter's holes
  with Fill Mode N-gons in Blender 5.2.0: "O", "B" or "8" alone came out as one closed face with loose edges.
  The outline group now turns such glyphs round, and the holes stay. Texts of two or more letters were not
  affected, and Blender 5.3.1 was not affected at all. Measured on the owner's PC and in the cloud session's
  container with the same result (`tools/fill_probe.py` shows Blender's own behaviour without Easy Text).

Changed

- `verify`: new cases for touching letters and for holes with a font from Blender's datafiles; faces that cut
  through each other are counted within one letter; the UV band's seam check compares a quad's span with its
  share of the outline loop.

Known limits

- The gaps in the carry-over of keyframes and drivers on update, as in 3.0.12 (channel order 10).
- A thin cap face next to a hole can fold over the bevel (b, d, p, q of some fonts from Bevel Width 0.02; `@`),
  and hairline spots where two strokes meet in a point (Times New Roman: 7 / 17 / 17 pairs for the panel text
  at 0.02 / 0.05 / 0.2). Cause and smallest case are in channel order 9; not visible at normal size.
- The euro sign of the built-in font with Fill Rule Even-Odd, as before.

## 3.0.12 - 2026-12-29

Three orders of the cloud session (channel orders 7, 2 and 8), merged on the owner's PC, rebuilt with Blender
5.2.0 LTS and checked there in 5.2.0 and 5.3.1.

Added

- The Update button carries keyframes and drivers over. Inputs that are keyed (in the object's action, in an
  NLA strip, inside a meta strip, in an action without a user) or driven, and drivers that read an input, keep
  working after the update; the control panel's own animation moves to the new panel. Before, any keyframe or
  driver on an Easy Text input stopped the update. It still stops, with the reason, for an animated input
  whose name no longer exists, for a meta or transition strip on the control panel's own animation, and for
  animation inside another Easy Text group.

Fixed

- With Relief on, the underside of the plate is flat (it carried the relief shape).
- The Selector shape Smooth selects the letter at Range Start when Range Start = Range End, as Triangle and
  Round do (it selected nothing); unchanged for any wider range.

Changed

- `verify` checks the plate's underside on every plate case; on the euro cases only the non-manifold finding
  is open, everything else fails. `smoke` checks the six selector shapes at zero width. `update_check` runs
  the animation cases for every old version.

Known limits

- Letters that touch at a corner ("www" in the built-in font) and hairline spots under a wide bevel, as in
  3.0.11 (channel order 9). The euro sign of the built-in font with Fill Rule Even-Odd, as before.
- The carry-over of keyframes and drivers has gaps, found by a review after the merge and confirmed in Blender
  5.2.0 and 5.3.1 (`tools/carry_probe.py`, channel order 10). In each of them the update reports success:
  a driver on a control-panel input whose position moved since the file's version then drives another input
  (Margin X of a 3.0.4 file: the Plate toggle); a driver that reads one component of a vector input of a
  modifier is not carried; a keyed menu input keeps its number, not its option (Easing "Ease In" becomes
  "Sine"); an action shared with a text on a numbered copy of the groups is rewritten for both; on the control
  panel's own NLA, keyed strip influence, the NLA's on/off switch and a solo track are not carried, and two
  strips that meet at a fractional frame stop the update halfway (Undo brings the file back). Not affected:
  keyframes on inputs of the modifier or the control panel and drivers on modifier inputs, which is what the
  checks cover; a file whose version has the same inputs as the installed one (3.0.11 to 3.0.12) for the
  first four.

## 3.0.11 - 2026-12-29

A wide bevel no longer tears the letters. Found by the owner in the running Blender (Depth 0.6, Bevel Width
0.2, Segments 8); fixed and checked on the owner's PC with Blender 5.2.0 LTS and 5.3.1.

Fixed

- A bevel wider than the strokes cut through itself: at corners where two strokes meet (the outer corners of
  an E), where a bowl joins a stem (a, d) and in shallow notches (m, r) the bevel's inner edge passed the
  outline on the other side. The limit of each outline point (`et_bevel_limit`) now also holds the clearance:
  the place the bevel's inner edge moves to must stay nearer to its own point than to any other part of the
  outline. Measured with Depth 0.6 and Segments 8 as pairs of faces that cut through each other, panel text
  "Easy Text / Geometry Node v3", Bevel Width 0.02 / 0.05 / 0.1 / 0.2: 4 / 143 / 530 / 712 before, 0 at every
  width now; Arial 14 / 420 / 1082 / 1497 before, 0 now; Impact 165 / 1504 / 3191 / 3419 before, 0 now. Each
  of the 102 characters of the built-in font alone: 4 / 21 / 45 / 52 characters cut at 0.02 / 0.04 / 0.1 / 0.2
  before, now only the euro sign (its outlines cross) and three face pairs on `@`.
- The narrowest width a limited corner keeps is a twentieth of the Bevel Width as before, but never more than
  0.001 (its value at the default width): with a wide bevel that floor was wider than thin strokes.

Changed

- `verify` counts pairs of faces that cut through each other (every case with a bevel, and three new cases
  with Depth 0.6 and Bevel Width 0.05, 0.1 and 0.2); on the 3.0.10 assets it fails on those three.
- Without the bevel the limit is not worked out any more (`.ET Outline Clean` has the input Bevel): a text
  without bevel evaluates a little faster than in 3.0.10, one with bevel a little slower (panel text, 5.2.0:
  0.04 s → 0.03 s without, 0.09 s → 0.12 s with).
- The look at the default Bevel Width 0.02 stays: 45 of the 503 outline points of the default text get a
  narrower bevel than in 3.0.10, none a wider one (mean width 0.0190 → 0.0187).

Known limits

- Letters that touch at a corner are joined there, and the bevel makes a sliver at that point: "www" in the
  built-in font, whose neighbours meet at the top corners. Old, not from this version; channel order 9.
- Hairline spots: where two outlines meet in a point (the `k` of Times New Roman) the limit is below the
  narrowest width, and a few faces of a thousandth still cross there; a thin cap face next to a narrowed
  corner can fold over the bevel's inner ring (`@`). Times New Roman, panel text: 380 / 1751 / 2207 / 3982
  before, 7 / 17 / 17 / 17 now. Not visible at normal size; channel order 9 looks at them.
- The euro sign of the built-in font with Fill Rule Even-Odd, the plate's underside with Relief (order 7) and
  the selector shape Smooth at zero width (order 8) as in 3.0.10; both fixed in 3.0.12.

## 3.0.10 - 2026-12-29

The falloff's hard edge (channel order 6). Fixed by the cloud session, rebuilt with Blender 5.2.0 LTS on the
owner's PC and checked there in 5.2.0 and 5.3.1.

Fixed

- Falloff with Feather 0 is a hard edge: full weight inside the Radius, none outside (Linear, Sphere, Box).
  Before, Feather 0 switched the falloff off and every letter moved.

Changed

- `smoke` checks the falloff (three shapes, with a feather and with Feather 0), Order "From Object" and
  "Edges In", Stagger Mode "Fraction of Duration" and the three Combine modes.

Known limits

- Selector with Range Start = Range End: the shape Smooth selects nothing, where Triangle and Round select the
  letter at that position.
- With Relief on, the underside of the plate carries the relief shape (channel order 7: it becomes flat).
- The euro sign with Fill Rule Even-Odd is not closed; the default fill rule is an open decision of the owner.
- Otherwise as in 3.0.9.

## 3.0.9 - 2026-12-29

Three defects in the node groups (channel order 3). Fixed by the cloud session, rebuilt with Blender 5.2.0
LTS on the owner's PC and checked there in 5.2.0 and 5.3.1.

Fixed

- Every text carried an empty material slot: a layer that is off still added one. Texts with a plate had a
  second source of it (the plate's parts were joined before the material was set; the relief grid's mesh
  primitive brought one of its own).
- The flat top of the plate shades evenly under glossy light. The rim edge is sharp; the rim bevel and the
  relief stay smooth.

Changed

- The relief grid of the plate is built with Curve to Mesh: the same mesh, without an empty slot.
- `verify` checks every case for empty material slots, the plate's top normals, and the euro sign with both
  fill rules.

Known limits

- The euro sign of the built-in font is not closed with Fill Rule Even-Odd (8 edges, inherent to the rule on
  crossing outlines); with Non-Zero it is closed. The default fill rule is an open decision of the owner
  (`docs/08-concept-upgrades.md` §4, no. 10).
- With Relief on, the underside of the plate carries the relief shape (channel order 7: it becomes flat).
- Falloff with Feather 0 has no effect; use a small Feather such as 0.001 (channel order 6).
- Otherwise as in 3.0.8.

## 3.0.8 - 2026-12-29

The animation engine. Built by the cloud session (channel order 5), rebuilt with Blender 5.2.0 LTS on the
owner's PC and checked there in 5.2.0 and 5.3.1.

Added

- Animation engine in `.ET Animation` ("Animation" on the panel):
  - Stagger Mode: Frames per Element, Total Frames, Fraction of Duration.
  - Order: Edges In and From Object (the distance to an Origin object), next to the old ones.
  - 16 easing families (Linear, Sine, Smooth, Quad, Cubic, Quart, Expo, Back, Elastic, Bounce, Spring, Steps,
    three Material curves, Custom Curve) with Ease Direction (In, Out, In-Out); Spring Bounce and Steps.
  - Direction In and Out: the letters leave again, from Out Start over Out Length.
  - Selector (Range Start, Range End, Range Offset, Shape, Amount) and Falloff from the Origin (Linear, Sphere,
    Box, Noise; Radius, Feather) with Combine.
- Presets Drop, Pop, In and Out.
- Update: a menu option that a later version renamed is carried over. A file made with 3.0.7 or older keeps
  its motion: Ease In, Ease Out, Ease In-Out and Overshoot become Quad + In, Quad + Out, Smooth + In-Out and
  Back + Out, which are the same curves.

Changed

- Easing is a family menu with its own Ease Direction. The default is Quad + Out, the old Ease Out.
- The Animation card of the control panel is taller.

Fixed

- Presets on a text that is not updated yet: a preset that uses an option of the new version (Reveal, Drop,
  Pop, In and Out) ended in a Python error and left the text half set. It now changes nothing and says
  "Update this text first"; Headline, Sign, Typewriter and Bounce still apply on such a text.
- Builder: a panel named like a menu socket broke the menu defaults.

Known limits

- Falloff and Order "From Object" need an object as Origin; the Noise falloff uses Seed.
- Falloff with Feather 0 has no effect (every letter moves); use a small Feather such as 0.001 for a hard
  edge. Found after the merge, with the cloud session as order 6 of the channel.
- Random order spaces the letters at random, it is not a shuffle. The Material curves are five-point
  approximations, Spring is a closed form of our own, the Custom Curve is edited inside the group.
- Basis "Letters" counts spaces.
- Otherwise as in 3.0.6.

## 3.0.7 - 2026-12-29

A fix for the presets. Built with Blender 5.2.0 LTS, checked in 5.2.0 and 5.3.1.

Fixed

- Presets: the plate of the Sign preset stayed when Reveal, Typewriter or Bounce was chosen after it; only
  Headline removed it. The plate belongs to Sign now: every other preset switches it off. Reveal, Typewriter
  and Bounce still animate the letters as they are and leave size, depth and bevel alone.

Known limits

- As in 3.0.6.

## 3.0.6 - 2026-12-29

A file made with an older version can be brought to the installed one. Built with Blender 5.2.0 LTS, checked in
5.2.0 and 5.3.1.

Added

- **Update** in the sidebar. A text whose node groups come from an older version shows a box with the button
  "Update to <version>". It replaces the Easy Text node groups of the file with the ones of the installed
  add-on. Texts, values and fonts stay: values are carried over by input name, on the modifier and on the
  control panel; inputs that are new start at their defaults. Your materials stay in their places, also under
  a new name. A note you wrote into is kept as a text with the suffix ".old" (Text Editor). One step of Undo
  brings the old state back.
- Every node group carries the version that built it (`et_version`), every note text the digest of its
  wording (`et_digest`). Groups from before 3.0.6 have no such mark and count as older.

Changed

- Create Text and Add Light Rig share the node groups, materials, font and notes that the file already has,
  without numbered copies. Groups are shared only between the same version: in a file with older Easy Text
  groups a text of a kind the file does not have yet is refused with the hint to update first. Before, the new
  control panel was wired to the old sub-groups and gave an empty text.

Known limits

- The update does not start when keyframes or drivers use Easy Text inputs: on an input or reading one, also
  in an NLA strip or in an action that is not assigned. It says so and changes nothing. Such a file cannot get
  a text of a kind it does not have yet either, because that needs the update first.
- A bundled material that you removed from the file comes back with the new groups.
- Only node groups that the Easy Text build made are updated, under the names it gave them. A node tree of
  your own that contains Easy Text groups keeps the old groups, renamed with ".old"; copies with a numbered
  name are named in the report and left as they are.
- A note from before 3.0.6 carries no digest: where this version words it differently, the old one is kept as
  a ".old" text like an edited one.
- Changes made inside the Easy Text groups themselves are replaced with the groups.
- A file with node groups of a newer Easy Text is left alone: install that version.
- Otherwise as in 3.0.5: marks at very wide bevels, the euro sign, the plate's shading, the empty material slot,
  the material slots of a text, the layers shown as plain inputs.

## 3.0.5 - 2026-12-29

The main line and the released line in one version. Built with Blender 5.2.0 LTS, checked in 5.2.0 and 5.3.1.

Added

- Edge profiles for the bevel: Profile Type with Round, Chamfer, Cove, Ogee, Step, Double Step and Custom
  (a curve object as Profile Curve). The UV band follows the profile.
- Layers: eight material layers, each with a material, the faces it paints (front, back, side, bevel, plate)
  and a rule for the letters (every letter; every Nth letter, word or line; a letter or word range; random).

Changed

- The bevel limit of 3.0.4 works with every edge profile and on both bevels, front and back. The fold counts
  of 3.0.4 hold for all six presets: 1 of 102 characters at Bevel Width 0.01, 4 at 0.02.
- The UV band is exact where the bevel is narrowed: every ring of the bevel is one V line along the contour.

Fixed

- A sidebar section whose switch is fed by a node wire keeps its title.
- Setting an unknown input on a text raises an error instead of writing into the nodes of another tree.
- `tools/blender_run.py` ends with exit code 1 when a module failed.

Known limits

- As in 3.0.4: marks at very wide bevels, the euro sign, the plate's shading, the empty material slot, and old
  files keep their old node groups.
- The material slots of a text object are filled when the text is made. A material changed later reaches the
  evaluated mesh, but the object's slot list still shows the first one.
- Layers: the eight slots show as plain inputs (no layer editor yet); the letter count includes spaces.

## 3.0.4 - 2026-12-29

First published release. Built with Blender 5.2.0 LTS, checked in 5.2.0 and 5.3.1.

Fixed

- The bevel no longer folds at sharp corners and in narrow strokes: its width is limited corner by corner
  (attribute `et_bevel_limit`). Of the 102 characters of the built-in font, 1 instead of 17 still shows a fold
  at Bevel Width 0.01, and 4 instead of 35 at 0.02.
- The plate rim is clean with Relief on: the plate top is an even grid inside a flat band.

Known limits

- Very wide bevels still leave marks on some characters (at 0.02 on `!`, `?` and `r`, more from 0.04 on).
- The euro sign of the built-in font is closed only with Fill Rule "Non-Zero".
- The plate's smooth shading shows near the rim under glossy light.
- The mesh carries an empty, unused material slot between "ET Bevel" and "ET Plate".
- A file made with an older version keeps its old node groups; the add-on does not update them yet.

## 3.0.3 - 2026-12-28

- The sidebar tab shows a text on the `Easy Text` control panel as four cards (Text Input, Font Settings, Mesh
  Settings, Animation) with the same values as the node editor. Presets and the font picker work on it too.

## 3.0.2 - 2026-12-28

- First build of the new control panel from the sources; a tip that was cut off in the demo view is shorter.
- `tools/blender_run.py` builds, checks and packages with an installed Blender, without a Python setup.

## 3.0.1 - 2026-12-28

- Control panel in the node editor: new colours, the steps as cards on one grid, an Export note and a Tips card.
- A new text carries its four materials as slots, so the Shader Editor shows them, each with a short note.

## 3.0.0

- Node asset library (13 groups), demo scene and the add-on with the sidebar tab "Easy Text".
