# Test guide (Blender 5.3)

Everything below was verified here with Blender 5.3.1 (the bpy 5.3.1 wheel headless, Cycles renders, and real
windows on a virtual display); on the PC the same checks run with the installed Blender 5.3.1 and nodebpy 530.0.3 in
`dist/build-deps-53` (`tools/blender_run.py`). What cannot be checked here: the feel on your monitor, your system
fonts, EEVEE in the viewport, and the K-Cycles build. That is what this round is for.

## What to download

| File | Where | What for |
|---|---|---|
| `easytext_v3_demo.blend` | repo `assets/` or CI artifact `easytext_v3-assets` | Opens in the workspace "Easy Text": camera view, control panel, light rig, orbit. |
| `easytext_v3.blend` | same | Asset library with every node group; append or register as asset library. |
| `easy_text-<version>.zip` | CI artifact `easy_text-addon` or `python -m easytext_build.package` | The add-on: Preferences → Get Extensions → ⌄ → Install from Disk. |

## 1. Demo file (5 minutes)

1. Open `easytext_v3_demo.blend`. Expected: workspace "Easy Text", camera view on top with the text on a plate,
   the control panel below, properties on the modifier tab, nothing selected.
2. Press Space. Expected: the letters rise and turn into place one after the other, the camera travels around
   the text, the plate stays put. Frame range 1–120.
3. In the control panel, type into **1. Text Input**, change the font in **2. Font Settings** (the font picker is
   the "F" field), Depth and Bevel in **3. Mesh Settings**, Order and Easing in **4. Animation**.
4. Switch the viewport to Material Preview and Rendered (EEVEE and Cycles). Expected: three lights from the rig,
   the plate dark, the letters light, the bevel golden.
5. **4. Animation**, the engine: set Order to Center Out and Stagger Mode to Total Frames with Stagger 40.
   Loop: with Stagger 3 and Duration 10, frame 2 and frame 12 look the same; delayed letters move from frame 1
   on (Hide Before Start hides them until their start).
   Expected: the middle letters arrive first, the outer ones last, all within 40 frames. Try Easing Bounce,
   Back, Elastic and Spring (Ease Direction Out); Spring Bounce 0 and 1. Open the Selector sub-panel, switch
   it on, Range End 0.5, Shape Ramp Up: only the first half of the letters moves, fading in strength towards
   the middle; drag Range Offset to sweep the range. Add an Empty, set it as Origin, Order From Object: the
   letters nearest the Empty start first; Falloff Sphere with Radius 1 limits the motion to letters near it.
   Feather 0 is a hard edge: letters within the Radius move fully, letters beyond it not at all (Linear, Sphere, Box).
   Direction In and Out with Out Start 72: the letters leave again from frame 72, reversed.

Tell me: zoom level and node widths at opening, readability of the ASCII headings, anything that feels in the
wrong place.

## 2. Mesh quality (10 minutes)

1. Select the text, Tab into Edit Mode on a mesh copy (sidebar → Export → Mesh Copy for Export, or apply the
   modifier on a duplicate). Expected: closed manifold, quads on sides and bevel, n-gon caps, no doubles
   (Select → Select All by Trait → Non Manifold finds nothing).
2. UV Editor with the copy. Expected: planar caps in 0..1 and one continuous band for sides and bevel; no
   stretching along the contour. Try "Normalize to Text" off and UV Scale 2.
3. Bevel Width larger than half the Depth. Expected: the bevel is capped and the modifier shows an info note.
   Bevel Width far wider than the strokes (Depth 0.6, Bevel Width 0.2, Segments 8). Expected: every letter
   keeps its shape, the bevel meets in a ridge along the middle of each stroke, no torn or dark faces.
   Profile Type through the mouldings (Flat Chamfer, Faceted, Cavetto, Scotia, Fillet and Cove, Double Cove,
   Reverse Ogee, Roman Ogee, Bullnose, Thumbnail, Bead, Double Bead, Triple Step, Stair Round) at Segments 3 and
   8. Expected: the shoulders stay sharp at any Segments (the group rounds the count up to the profile's
   multiple), the shape reads as its name on the front and the back cap alike, the UV band stays one piece.
4. Empty text. Expected: a warning on the modifier, no crash.
5. Your own fonts: load a heavy script font and a thin one, Resolution 6 and 24, Simplify 0 and 2. Expected:
   clean fills even with overlapping outlines (Fill Rule Even-Odd vs Non-Zero).
6. Fill Mode Grid, Grid Cells 48, with the bevel on at Bevel Width 0.01 and at 0.03, on "Easy Text" and on a
   line of 30 letters (order 26). Expected: the flat cap behind the bevel is filled with small cells up to one
   cell from the bevel's edge, whatever the width; narrow strips show short triangles with points inside them,
   no long diagonals across a stroke; the 30-letter line gets the same cell as "Easy Text" (the cell follows
   Grid Cells and the line height alone); still manifold and without doubles, the front material covers the
   cap. Grid Cells 200 on the long line: the cells grow until the whole text holds 200,000 of them (the
   tooltip says so) and the evaluation takes a few seconds. Grid Cells 16 on a thin font: only the ring of
   triangles remains, still closed.

## 3. Add-on (10 minutes)

1. Install the zip, enable it, open the sidebar (N) → tab **Easy Text**.
2. **Create Text**. Expected: an upright text at the cursor, the panel fills with Text, Typography, Shape,
   Material, UV, Plate, Animate, Outline, Output. Menus are dropdowns, materials and fonts are pickers.
3. **System Font** → search popup lists your installed fonts; pick one. **Load Font File** for a file.
4. **Presets**: Headline, Sign, Reveal, Typewriter, Bounce, Drop, Pop, In and Out, and the group Number with
   Count Up and Countdown. Play after Reveal,
   Typewriter, Drop (letters fall from the middle outwards and bounce), Pop (letters grow with an overshoot)
   and In and Out (words rise in, hold, sink out from frame 72). Expected: only Sign has the plate; choose any
   other preset after Sign and the plate is gone. The animation presets keep the depth and the bevel the
   letters have.
4a. **Number text**: preset Count Up, play. Expected: the text counts 0 to 100 over frames 1 to 101 and then
   holds; the fields From, To, Start Frame, Number Duration, Decimals, Rounding, Format, Prefix, Suffix appear in the
   main panel only while Source is Number (panel Number, folded, at the end). Format Timecode mm:ss with From 90, To 0,
   Number Duration 2160 is a 90-second countdown at 24 fps; hh:mm:ss:ff adds the frame part; Prefix and Suffix frame
   the number. Source back to Text shows the typed lines again.
5. **Camera and Light**: Add Light Rig, Add Camera Orbit, then Fit Camera to Text on a camera without an orbit.
6. **Export**: Mesh Copy for Export, then File → Export → glTF. Expected: UVMap and material slots in the export.
6a. **Layers**: Add Layer, set its Mode to Gradient. Expected: the letters run from red to blue in Material
   Preview (Solid view shows the grey of ET Tint unless Viewport Shading → Color is Attribute); Random Hue gives
   every letter its own hue; the presets Sunset Gradient and Confetti do the same in one click. Every Nth Letter
   and Letter Range count letters without the spaces. The modifier panel shows no Layer slots any more; the
   node editor and the sidebar still do.
6b. **Levels**: open the Levels panel, Add Level. Expected: an amber rim behind every letter, a little wider than
   the letter; a second Add Level puts a wider, darker step behind it; the presets Outline, Frame, Steps and
   Inlay do it in one
   click. Change the text, its size or a level's Offset: the levels follow a moment later. A negative Offset
   makes a level narrower than the letter; play an animation: a level moves with its letter. With Bevel on,
   the levels are bevelled like the text (same width, profile and segments) and carry the UV map; a level's
   Depth is its own. The arrows in a level's row move it towards the text or away from it. A text whose level
   inputs are wired in the node editor (control panel) shows those fields as wired; a modifier after Easy Text
   that realizes instances gets a note in the panel (the levels lose their outlines); a linked text or a
   library override shows its levels read-only.
6c. **Join Letters**: on a level, Offset 0.12 and Join Letters on. Expected: the letters of a word share one
   rim with no faces inside each other (a wide outset without the switch shows the letter rims cutting through
   each other); with a staggered animation (Reveal) the rim moves with the first letter of its word; off: one
   rim per letter as before. A text of an older version shows the row after the Update button.
6d. **Effects** (order 26): open the Effects panel, **Add Effect**. Expected: a modifier "Effect" after the
   text, its kind None, the text unchanged; Effect → Deform, Twist, Amount 90: every letter twists about its
   own upright; Displace with Fill Mode Grid: the caps bulge (n-gons only at the rim); Scatter, Amount 300:
   small spheres on the selected faces; pick a cube object in **Object** (order 27): cubes instead of spheres,
   standing on the surface with the cube's rotation and scale towards the text, wherever the cube itself is.
   The Selection panel of the effect narrows it (Every Nth, N 2: every second letter). A second Add Effect stacks after the first; the arrows reorder, never before the text; X
   removes; the eye mutes. With the preset Reveal and **Follow Animation** on, the effect runs in with its
   letter. A level under an effect keeps working (its outline probe rides through). The mesh copy of Export
   carries the effect and no et_* attribute but et_color.
7. Select the demo text (the one on the control panel). Expected: the panel shows the cards 1. Text Input,
   2. Font Settings, 3. Mesh Settings, 4. Animation; a value changed here changes on the node and the other way
   round; System Font and the presets work on it.

8. Open a file made with an older version and select its text. Expected: a box "Older node groups" (or
   "Node groups from <version>") with the button **Update to <version>**. After a click the box is gone, the
   text looks as before, every value in the sidebar is the one you had set, your materials are still on the
   text, and the new inputs of this version are there. Ctrl+Z brings the old groups back. A keyframed or
   driven input of that text (also on the control panel, in an NLA strip, or read by a driver elsewhere)
   animates after the update exactly as before.

9. **Lines** (3.0.32): select a text; under Text the sidebar shows one box with its lines. Click into it,
   type, Shift Enter for a new line, Enter to finish. Expected: the text follows after Enter, with as many
   lines as you typed (an empty line is a gap); Escape drops the edit; Ctrl+Z brings the old lines back;
   a pasted list of names keeps its lines. On the control panel text a very long list (over about 4000
   characters) is refused with "Too long for the control panel".

Tell me: missing controls, wrong order, labels you would name differently, anything that needs a tooltip.

## 4. Known limits in this round

- No kerning or OpenType shaping beyond what Blender's String to Curves does (planned as v3.1 with Python
  shaping).
- An effect is a modifier after the text and sees the text as it leaves ET Text Mesh: Displace bends a Grid
  cap and only the rim of an n-gon cap; the text's output carries its letter data (et_* attributes) for that,
  except the mesh helpers, which Keep Helper Attributes holds.
- The light rig instances share one light data-block per role (key, fill, rim); colour and power are set on
  those three source lights in the hidden collection "Easy Text Light Sources".
- A camera that follows the orbit cannot be fitted; remove the Orbit constraint first.
- The bevel narrows towards tight spots (sharp corners, thin strokes, notches, where strokes meet) instead of
  folding, at every Bevel Width (3.0.11; before, a bevel wider than the strokes tore the letters). Still open:
  letters that touch at a corner get a sliver at that point ("www" in the built-in font), and hairline spots
  in fonts with very thin joins keep a few crossing faces of a thousandth (channel order 9).
- The euro sign of the built-in font needs Fill Rule "Non-Zero"; with "Even-Odd" its mesh is not closed (8 edges
  in four faces where the three crossing outlines touch; inherent to Even-Odd). Whether Non-Zero becomes the
  default is the owner's decision (docs/08 §4, no. 10).
- The material slots of a text object are filled when the text is made. A material changed later (modifier,
  sidebar or node editor) reaches the evaluated mesh and the mesh copy of Export, but the object's own slot
  list still shows the first one.
- Fixed with order 3 (to be seen under glossy light at the merge): the flat top of the plate shades evenly, the
  rim edge is sharp, the rim bevel and the relief stay smooth; no text carries an empty material slot any more.
- Update of an older file: keyframes and drivers on Easy Text inputs come along (on the modifier's inputs and
  on the control panel, in NLA strips and meta strips of a text, in actions without a user, drivers that read an
  input). It does not start, says so and changes nothing when an animated input's name is gone in the new
  version, when a meta or transition strip sits on the control panel's own animation (split it in the NLA
  editor first) or when a node tree of your own still uses an animated control panel; a node tree of your own
  that contains Easy Text groups keeps the old groups, renamed with ".old"; numbered copies of Easy Text groups
  are left as they are; a note you wrote into, or an old note with a new wording, stays as a ".old" text;
  changes made inside the Easy Text groups are replaced with them.
- In a file with older Easy Text groups, Create Text for a kind of text the file does not have yet (the control
  panel next to a modifier text, or the other way round) is refused until the groups are updated.
- The control-panel tree has no modifier inputs by design: its values sit on the panel's nodes, so all texts
  that use the panel share one set of values (also for presets and fonts from the sidebar). A text made with
  **Create Text** has its own values.

## How to report

A screenshot and one line per finding is enough. For mesh issues the text and font name; for add-on issues the
line from Window → Toggle System Console (Windows) or the terminal.
