# Test guide (Blender 5.3)

Everything below is verified with Blender 5.3.1: in the container with the `bpy==5.3.1` wheel and `nodebpy
530.0.3` (headless builds, smoke, verify, update and add-on checks), on the PC with the installed Blender 5.3.1
and `dist/build-deps-53` (`tools/blender_run.py`). The first round ran on Blender 5.2.0 (headless builds, Cycles
renders, and real windows on a virtual display); 5.3.0 is the minimum since 3.0.19. What cannot be checked here: the feel on your monitor, your system fonts, EEVEE in the
viewport, and the K-Cycles build. That is what this round is for.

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
4. Empty text. Expected: a warning on the modifier, no crash.
5. Your own fonts: load a heavy script font and a thin one, Resolution 6 and 24, Simplify 0 and 2. Expected:
   clean fills even with overlapping outlines (Fill Rule Even-Odd vs Non-Zero).

## 3. Add-on (10 minutes)

1. Install the zip, enable it, open the sidebar (N) → tab **Easy Text**.
2. **Create Text**. Expected: an upright text at the cursor, the panel fills with Text, Typography, Shape,
   Material, UV, Plate, Animate, Outline, Output. Menus are dropdowns, materials and fonts are pickers.
3. **System Font** → search popup lists your installed fonts; pick one. **Load Font File** for a file.
4. **Presets**: Headline, Sign, Reveal, Typewriter, Bounce, Drop, Pop, In and Out. Play after Reveal,
   Typewriter, Drop (letters fall from the middle outwards and bounce), Pop (letters grow with an overshoot)
   and In and Out (words rise in, hold, sink out from frame 72). Expected: only Sign has the plate; choose any
   other preset after Sign and the plate is gone. The animation presets keep the depth and the bevel the
   letters have.
5. **Camera and Light**: Add Light Rig, Add Camera Orbit, then Fit Camera to Text on a camera without an orbit.
6. **Export**: Mesh Copy for Export, then File → Export → glTF. Expected: UVMap and material slots in the export.
6a. **Layers**: Add Layer, set its Mode to Gradient. Expected: the letters run from red to blue in Material
   Preview (Solid view shows the grey of ET Tint unless Viewport Shading → Color is Attribute); Random Hue gives
   every letter its own hue; the presets Sunset Gradient and Confetti do the same in one click. Every Nth Letter
   and Letter Range count letters without the spaces. The modifier panel shows no Layer slots any more; the
   node editor and the sidebar still do.
6b. **Levels**: Add Level twice. Expected: two copies of the text appear behind it, each one depth further
   back and a little wider than the one before, the lower one darker (materials "Text Level 1" and "Text Level
   2"); the panel lists them top level first. Set Offset of level 1 to -0.02: the copy shrinks inside the
   letters' outline, thin strokes vanish without a self-cut. Drag Offset: the outline bakes as you release (the
   object's own mesh holds it). Change the text: the levels follow. Scale 1.2 on a level grows it from the
   centre of the text block; the eye hides it. The modifier panel shows no Level slots; the node editor and the
   sidebar do. A text whose object has its own mesh (not created by Easy Text) shows the reason instead of the
   button.
7. Select the demo text (the one on the control panel). Expected: the panel shows the cards 1. Text Input,
   2. Font Settings, 3. Mesh Settings, 4. Animation; a value changed here changes on the node and the other way
   round; System Font and the presets work on it.

8. Open a file made with an older version and select its text. Expected: a box "Older node groups" (or
   "Node groups from <version>") with the button **Update to <version>**. After a click the box is gone, the
   text looks as before, every value in the sidebar is the one you had set, your materials are still on the
   text, and the new inputs of this version are there. Ctrl+Z brings the old groups back. A keyframed or
   driven input of that text (also on the control panel, in an NLA strip, or read by a driver elsewhere)
   animates after the update exactly as before.

Tell me: missing controls, wrong order, labels you would name differently, anything that needs a tooltip.

## 4. Known limits in this round

- No kerning or OpenType shaping beyond what Blender's String to Curves does (planned as v3.1 with Python
  shaping).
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
