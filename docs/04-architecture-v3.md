# Architecture v3 (Draft for Phases 1 and 2)

As of: 2026-10-10. Builds on `02-target-v3.md`; makes groups, attribute contract and modifier UI concrete.

**Priority change after consultation:** The main reason for the tool is clean mesh topology and usable UVs
for text. Therefore Phase 1 is the group `ET Text Mesh` (implemented, see `src/easytext_build/groups/et_text_mesh.py`);
animation (selectors/animators) follows afterwards. Sections 2 to 4 still describe the target vision for the animation phase.

## 0. Implemented: ET Text Mesh (Phase 1)

```
Join lines (.ET Lines Join) → String to Curves → store instance index → Realize
→ Set Spline Resolution → Resample (Evaluated) → delete collinear and duplicate points
→ store contour length (et_u), loop length (et_loop_len) and the widest bevel per point (et_bevel_limit)
→ Fill Curve (Mode/Fill Rule) → normals to +Z → Front Material → fetch attributes via Sample Nearest
→ back side (Flip) + Extrude (Faces) → Join → Merge by Distance   [et_face_group: 0 side, 1 front, 2 back, 3 bevel]
→ Mesh Bevel on face-group boundary edges, front loop then back loop, with the edge profile (.ET Profile);
   offset per edge end = max(min(radius, et_bevel_limit), radius / 20) → new faces = group 3
→ UVMap (Face Corner, 2D): cap faces planar from XY, band from U = et_u (unfolded by loop length at the seam quad)
   and V(z) = arc length across back bevel, side, front bevel; scaling normalized to the text box or in meters
→ Side/Bevel materials via selection → Shade Smooth + hard edges by angle → remove et_* attributes (optional)
→ Warning nodes (empty text, bevel clamped)
```

Bevel limit (3.0.4): Mesh Bevel has no clamp, so `.ET Outline Clean` works out per outline point how wide a
bevel fits and `.ET Bevel` narrows the bevel there. Three limits, the smallest wins: the corner itself (the two
edges at a convex corner must not be used up), the stroke (rays across to the opposite outline, less than half
the way), and notches (a sharp inner corner facing another one, measured with rays along and ahead). The bevel
therefore tapers towards tight spots instead of folding. Since 3.0.5 both bevel passes (front and back loop)
and every edge profile use that width (`corner_width` in `et_bevel.py`), and `.ET Text UV` measures in it.

Clearance (3.0.11): the three limits look along a few fixed directions and missed what lies between them: the
outer corner of an E (both rays run along a stroke), a bowl that meets a stem, shallow notches. A wide bevel
cut through itself there. The fourth limit asks the question itself: the bevel's inner edge sits at the point
moved inwards by the width w (at a corner by w · run along the bisector), and that place must stay nearer to
its own point than to any other part of the outline (w away from its own edges, at an inner corner w · run
from the corner). Two insets that each stay with their own point cannot cross. The widest such w is searched
from above in six rounds of Geometry Proximity against the outline's edges of the same letter: a place that is
blocked gives, in closed form, the width at which it just touches what blocks it. The middle of every edge is
searched too, for both of its ends (a long straight edge has no point where the stroke is thinnest). Nine
tenths of the result is the limit. The search starts from the three older limits and runs only with the
bevel on (group input Bevel of `.ET Outline Clean`, behind a Switch that asks only for the side it passes).

Known limits: measured on the built-in font, each character alone, as pairs of faces that cut through each
other (`verify.cutting_pairs`, Depth 0.6, Segments 8, `dist/test-3.0.10/bevel`): up to 3.0.10 one character
cut at Bevel Width 0.01 (the euro sign), 4 at 0.02 (`!`, `?`, `r`), 21 at 0.04, 45 at 0.1 and 52 of 102 at 0.2.
Since 3.0.11 only the euro sign and three face pairs on `@` at every width (a thin cap face next to a narrowed
corner folds over the bevel's inner ring). Still open: letters that touch at a corner are joined in that
vertex by the common fill and get a sliver there ("www" in the built-in font), and where two outlines meet in
a point the limit is below the narrowest width (the `k` of Times New Roman); channel order 9. The euro sign of the built-in font is three
overlapping outlines: with Fill Rule Even-Odd its mesh is not closed (order 3: 8 non-manifold edges, 152 with
Bevel Width 0.01; the XOR of crossing outlines meets itself at touch vertices, and extruded those give edges in four
faces, inherent to Even-Odd), with Non-Zero it is closed (verify: every edge in two faces, no doubles, with and
without bevel). The default fill rule is the owner's decision (docs/08 §4, no. 10); verify reports the Even-Odd
euro cases as open and requires the Non-Zero ones closed. Overlapping glyphs fill each other out (Even-Odd); true quad cap faces are not included.

## 1. Pipeline

```
Text (String, "\n" allowed)  ──► ET Text Source ──► character instances (curves) + attributes
                                                      │
                                     ET Glyph Mesh:   │  Realize → Fill Curve → Extrude → Mesh Bevel
                                                      │  → Split to Instances (et_char_index)
                                                      ▼
                        character instances (meshes, pivot known) ──► selectors (write et_weight)
                                                      │               ──► animators (read et_weight)
                                                      ▼
                                     Realize → materials → Shade Smooth → output
```

Why Realize before the Fill and Split again afterwards: `Fill Curve` and `Extrude Mesh` work on the
realized mesh in one go (fast, one thread pool), and `Split to Instances` (4.1) restores the
per-character instances via the previously stored `et_char_index`. Instance attributes survive
`Realize Instances` as point attributes, so pivot and indices are preserved. Only at the very end is the
final realize done. This replaces the three Realize steps and the Instance/Realize switch from v2.1.

## 2. Attribute contract

All attributes live on the instance domain of the character instances (after the Fill on the point domain
and after the Split on instances again).

| Attribute | Type | Source | Purpose |
|---|---|---|---|
| `et_char_index` | int | Index of the glyph instance (spaces create no instance) | Basis of every selection, split key |
| `et_word_index` | int | String to Curves "Word" | Selection by words |
| `et_line_index` | int | String to Curves "Line" | Selection by lines |
| `et_char_in_word` | int | Accumulate Field (Leading, Group ID = word) | Stagger within a word |
| `et_char_in_line` | int | Accumulate Field (Leading, Group ID = line) | Stagger within a line |
| `et_char_count`, `et_word_count`, `et_line_count` | int (uniform) | Attribute Statistic (Max + 1) | Percent units in selectors |
| `et_pivot` | vector | instance Position + String to Curves "Pivot Point" | Rotation/scale around the glyph pivot (built) |
| `et_weight` | float 0..1 | Selectors | Strength of the animation per element; default 1 |
| `et_time` | float | ET Time | local, normalized time 0..1 per element |

The Python shaping path (v3.1) delivers the same attributes plus `et_glyph_id`; the animators
remain unchanged.

## 3. Group inventory

| Group | Catalog | Phase | Content |
|---|---|---|---|
| `Easy Text` | Easy Text | 1 (built) | Control panel in the node editor, the v3 of the v2.1 GUI: four settings nodes with every control as a widget (Text Lines, Text Settings, Mesh Generation, Animation) on cards (Text Input, Font Settings, Mesh Settings, Animation, Result), an Export note and a Tips card; layout and colours in `05-node-layout.md`. |
| `ET Text Mesh` | Text | 1 (built) | Main modifier for the properties editor: inputs as panels (Text, Typography, Outline, Shape, Material, UV, Output); inside the same three nodes as the panel. From Phase 2 an animation panel with preset menu. |
| `.ET Mesh Generation` | internal | 1 (built) | "Mesh Generation" on the panel: curves → mesh through Outline Clean, Solid, Bevel, Text UV, Finish, Plate, Layers; inputs in panels (Shape with Bevel switch, Material, UV switch, Plate, Layers, Outline). |
| `.ET Text Source` | internal | 1 (built) | "Text Settings" on the panel: String to Curves with the options in panels (Font, Alignment, Spacing, Text Box, Number: Source, From, To, Start Frame, Number Duration, Decimals, Rounding, Format, Prefix, Suffix), `et_char_index`, "No text" warning. |
| `.ET Lines Join` | internal | 1 (built) | 4 string inputs → one string with Line Break, empty lines skipped. |
| `.ET Outline Clean` | internal | 1 (built) | Spline resolution, resample, collinear/duplicate point removal, `et_u` and `et_loop_len`; with the input Bevel on, `et_bevel_limit`, the widest bevel that does not fold at each point (corner, stroke and notch limits, and the clearance to the rest of the outline). |
| `.ET Solid` | internal | 1 (built) | Fill (Mode/Fill Rule) → front material → attribute transfer → back copy + extrude → merge; `et_face_group`. |
| `.ET Profile` | internal | 3 (built) | Edge profile of the bevel as a curve in the unit square: Round (Mesh Bevel's own arc, no curve), Chamfer, Cove, Ogee, Step, Double Step or a Custom curve object; also its mirror for the back loop, its length and the segment count (rounded up for the step presets). |
| `.ET Bevel` | internal | 1 (built) | Radius clamped to half the depth and, per edge end, to the width of its vertex (`corner_width`: the radius or `et_bevel_limit`, never below a twentieth of the radius); two Mesh Bevel passes on the face-set boundary edges, front loop and back loop (mirrored profile), with the profile from `.ET Profile`; bevel face group, "limited" warning. |
| `.ET Text UV` | internal | 1 (built) | `UVMap`: planar caps, continuous band for sides and bevel (U = contour length, V = arc length along the edge profile). Positions are measured in the bevel width of each vertex, so every ring stays one V line where the bevel is narrowed; bypass toggle. |
| `.ET Finish` | internal | 1 (built) | Side/bevel materials, Shade Smooth by Angle. |
| `.ET Plate` | internal | 2 (built) | "Plate" panel: rounded base plate sized from the text (or by hand), thickness, bevelled top rim, optional relief around the letters (Geometry Proximity on an even grid; a band of triangles joins the grid to the rim, and the rim itself stays flat), own planar UVMap, material; face group 4, character index -1 so the animation leaves it. Replaces the v2.1 proximity grid. Order 3: the material goes on each part before any join and the relief grid is Curve to Mesh (no empty material slot); the rim edge between the top plane and the bevel is sharp (Face Set Boundaries), top and relief shade smoothly. 318 nodes. |
| `.ET Layers` | internal | 3 (prototype, branch `claude/proto-layers`) | "Layers" panel: eight fixed material slots, each with material, face targets (front, back, side, bevel, plate), a rule (Every Letter / Every Nth Letter, Word, Line / Letter Range / Word Range / Random) and its parameters; one Set Material per slot, higher slot wins; rule and colour per slot from `.ET Letter Rule` and `.ET Layer Color`; `et_layer` on faces (1..8, -1 none). Runs after the plate join, before the animation. Order 3: a disabled slot's Set Material is switched out (it appended an empty material slot). 482 nodes. |
| `.ET Levels` | internal | 3 (built, 3.0.20) | "Levels" panel: five fixed slots and Level Count; per slot Offset and Round Corners (read by the add-on's bake), Shift, Depth, Scale, Material. Reads the baked outlines from a helper object (Level Outlines), makes all levels with one `.ET Solid` and one `.ET Finish`, `et_face_group` 5. Runs after Finish, before the plate. Second output: the outline probe for the bake. |
| `.ET Select` | internal | 2 (built; order 26) | The shared "which elements" answer of the effect stage: Basis (Letters/Words/Lines), Rule (Every Element / Every Nth / Range / Random) with N, Shift, Range Start/End, Shape, Share and Select Seed, Face Side, Invert, and a falloff from an Origin object; range from `.ET Range Shape`, falloff from `.ET Falloff`. 61 nodes. |
| `.ET Bounds` | internal | 1 (built) | Min, Max, Center and Size of a geometry; used by `.ET Plate` (fit) and `ET Light Rig` (target). 10 nodes. |
| `.ET Ease` | internal | 1 (built) | The sixteen easing families (Linear, Sine, Smooth, Quad, Cubic, Quart, Expo, Back, Elastic, Bounce, Spring, Steps, the three Material curves and Custom Curve) with Ease Direction In/Out/In-Out, Spring Bounce and Steps; Factor in, Eased out; holds the Float Curve of the Custom Curve. Used by `.ET Animation`. 146 nodes. |
| `.ET Falloff` | internal | 1 (built) | Falloff None/Linear/Sphere/Box/Noise from an Origin object with Radius, Feather and Seed; outputs Weight and Active. Used by `.ET Animation` and `.ET Select`. 58 nodes. |
| `.ET Range Shape` | internal | 1 (built) | Weight of a 0..1 position inside Start..End with the shapes Square, Ramp Up, Ramp Down, Triangle, Round, Smooth. Used by `.ET Animation` (Selector) and `.ET Select` (Range). 32 nodes. |
| `.ET Letter Rule` | internal | 1 (built) | The layer rule Every Letter / Every Nth Letter / Every Nth Word / Every Nth Line / Letter Range / Word Range / Random as one Picked boolean. Used eight times by `.ET Layers`. 32 nodes. |
| `.ET Layer Color` | internal | 1 (built) | The layer's colour mode Material / Color / Gradient / Random Hue as Face Color and Material Mode. Used eight times by `.ET Layers`. 11 nodes. |
| `.ET Animation` | internal | 2 (built; engine 2026-12-29) | "Animation" on the panel, the animation engine (concept §3d ideas 1–5): rank per letter/word/line from Order (Left to Right, Right to Left, Center Out, Edges In, Random with Seed, From Object), delay from Stagger Mode (Frames per Element, Total Frames, Fraction of Duration), local progress from the scene frame with Loop (Once, Loop, Ping-Pong); one easing family (Linear, Sine, Smooth, Quad, Cubic, Quart, Expo, Back, Elastic, Bounce, Spring, Steps, three Material 3 curves, Custom Curve) with Ease Direction In/Out/In-Out; Direction In, Out or In and Out (the same motion reversed from Out Start, Out Length as a factor); a range Selector (Range Start/End/Offset, Shape Square/Ramp Up/Ramp Down/Triangle/Round/Smooth, Amount) and a Falloff from the Origin object (Linear along its X, Sphere, Box, Noise; Radius, Feather; Feather 0 is a hard edge at the Radius) combined by Multiply/Add/Subtract; `value = start offset × time weight × element weight`, move/rotate/scale around the glyph, word, line or text pivot; `et_weight` stores the weight; Hide Before Start (and after the exit); Bounce wobble; removes the `et_*` helpers unless kept. One Menu Switch per menu input; 278 nodes. |
| `ET Time` | Animators | 2 | Frame (default input SCENE_FRAME), Start, Duration, Stagger, Order (Index/Random/Reverse/From Center), Easing menu, Loop/Ping-Pong → `et_time`. |
| `ET Select Range` | Selectors | 2 | AE model: Start/End/Offset, Unit (Percent/Index), Basis (Character/Word/Line), Shape, Ease, Random + Seed, Mode → `et_weight`. |
| `ET Select Transition` | Selectors | 2 | Cavalry model: Completion 0..1 + Width + Direction → `et_weight`. Centerpiece of the reveals. |
| `ET Select Field` | Selectors | 2 | Falloff around object (Box/Sphere/Linear), Invert, Strength. |
| `ET Select Noise` | Selectors | 2 | Time/space-dependent noise weight (Wiggly Selector). |
| `ET Select Sound` | Selectors | 2 | Sample Sound Frequencies → weight per band or index. |
| `ET Animate Transform` | Animators | 2 | Position/Rotation/Scale × `et_weight` around `et_pivot`, pivot mode (Character/Word/Line/All). |
| `ET Animate Visibility` | Animators | 2 | Alpha attribute (`et_alpha`) for material, optional Delete Geometry at 0. |
| `ET Animate Tracking` | Animators | 2 | Animated character/line spacing (displacement along the baseline). |
| `ET Typewriter` | Animators | 2 | Visible character count from `et_time`; cursor optional. |
| `ET Scramble` | Animators | 2 | Replace characters with random characters before fading in (string nodes, Index Switch). |
| `ET Plate` (SDF halo) | Mesh | 5 | Optional later variant: plate outline following the letters via Mesh to SDF Grid → Grid to Mesh with offset threshold. |
| `ET Outline` | Mesh | 5 | Outline via Curve to Mesh (profile) or SDF. |
| `ET Light Rig` | Scene | 3 (built) | Modifier for an Empty: instances of key, fill and rim light objects on a sphere around the target's bounds, aimed at the centre; angle, elevation, distance and a switch per light. 91 nodes. |
| camera orbit | Scene | 3 (built, Python) | `rigs.add_camera_orbit`: poly-curve arc around the target, Follow Path (fixed location, keyframed offset) + Track To. Plain Blender, no node asset needed; the extension calls the same function. |
| `ET Fit Camera` | Scene | 4 | Operator in the extension: `camera_fit_coords` on the text bounds. |

Presets in `ET Text` are fixed combinations: a preset menu (Menu Switch) selects selector + animator parameters.
Users with a node editor assemble the groups directly.

## 3b. Add-on (Phase 4, built)

| Part | Content |
|---|---|
| `easy_text/ui.py` | Sidebar tab "Easy Text": main panel drawn from the node group interface (panels, toggles, menus as dropdowns, ID searches), font row, presets, camera and light, export. For a text on the `Easy Text` control panel the same drawing runs over the panel's four group nodes (one section per card, values are the node sockets). |
| `easy_text/ops.py` | Operators: create_text, set_font (search popup over system fonts), load_font, preset, set_menu/open_menu, add_light_rig, add_camera_orbit, fit_camera, apply_mesh. |
| `easy_text/fonts.py` | Font folders per OS plus Blender's own, cached list, load with `bpy.data.fonts.load`. |
| `easy_text/assets.py` | Append node groups from the bundled `assets/easytext_v3.blend` on first use and share what comes in with the file's own data (sub-groups of the same version, materials, font, notes); raises `OtherVersion` instead of mixing versions. Version helpers: `built` (the group carries the socket map), `group_version`, `is_outdated`. |
| `easy_text/update.py` | Update path for files made with an older version: `update_file` replaces the file's Easy Text groups (built by Easy Text, under their own names) with the bundled ones and carries the values over by name (modifier inputs, control-panel nodes); materials stay in their places, fonts stay, a note the user wrote into is kept as a text. Stops before the first change when keyframes or drivers use Easy Text inputs. Operator `easytext.update_groups`, offered in the sidebar when the groups of the active text are older. |
| `easy_text/rigs.py` | Camera orbit, camera fit, light rig objects, modifier input helpers; also used by the demo build. |
| `blender_manifest.toml` | Extension manifest (5.2, GPL-3.0-or-later for code and assets, files permission for fonts). |

## 4. Modifier UI of `ET Text Mesh` (Phase 1, as built)

```
Text
  Text, Line 2 … Line 4      (String; the extension writes multi-line text with "\n" into Text)
Typography
  Font (font socket), Size, Align X (menu), Align Y (menu), Pivot (menu)
  Character Spacing, Word Spacing, Line Spacing
  Text Box: Box Width, Box Height, Overflow (menu)         [subpanel, closed by default]
Outline
  Resolution, Simplify, Fill Mode, Fill Rule
Shape
  Depth (planned: linear gizmo)
  Bevel [panel toggle]: Bevel Width, Segments, Profile, Profile Type, Profile Curve
  Smooth Angle
Material
  Front Material, Side Material, Bevel Material
UV
  UV, Normalize to Text, UV Scale
Output
  Keep Helper Attributes                                    [closed by default]
```

Warnings via `Warning` node: empty text, bevel larger than half the depth (planned: more than 2000 characters).

## 5. Open implementation questions

1. Characters without geometry (spaces): The index runs only over glyphs. For the typewriter the
   extension counts the characters in the string, the group maps via `et_char_index`. To be checked whether 5.2
   really delivers no instance for spaces.
2. Pivot after Split to Instances: the instance origin is then at the world origin; `ET Animate Transform`
   computes rotation/scale explicitly around `et_pivot` (translate → rotate → translate back) via
   Set Instance Transform with matrix nodes.
3. Fill Curve over all glyphs at once: overlapping glyphs (negative tracking) fill each other out with
   Even-Odd. Option: Fill inside a For Each zone per instance (slower) as a switch "Allow overlap".
4. Materials belong as assets in the same .blend (Front/Side/Bevel with Attribute node for `et_alpha`
   and color gradient by `et_char_index`).
