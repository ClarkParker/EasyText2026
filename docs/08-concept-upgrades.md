# Concept: upgrades after the first test round (v3.1 – v3.3)

Research method (2026-12-28): five buckets, one agent each, ten candidates per bucket with build path, effort,
value and sources; the five reports are kept under `docs/reference/research-upgrades/`. From each bucket the five
best were chosen below. Two facts the reports hinged on were re-measured here with bpy 5.2.0:

- Mesh Bevel has a geometry input **Profile** next to Shape (verified 5.2.0). `.ET Bevel` wires only Shape today,
  so custom edge profiles are a node change, not a new algorithm.
- Kerning in String to Curves **works** for the builtin font and for a loaded font (Inter): the gap of the pair
  "AV" is clearly smaller than "AH" (measured). What is missing is OpenType shaping: ligatures, Arabic joining,
  Indic reordering, right-to-left order (agent measurement, 5.2.6 and 5.3.1). Missing glyphs: 5.2 drops them
  silently, 5.3 falls back to other fonts.

Everything here is a proposal; nothing is built yet. Blender 5.2 LTS stays the target, 5.3 is covered.

## 1. The 25 picks

### Bucket 1 — Automation

| # | Pick | What the user gets | How | Effort |
|---|---|---|---|---|
| A1 | Live counter / timer text | Count-up, countdown, timecode, percent, price that animate themselves | GN: Text Source menu "Number"; Scene Time → Map Range → Value to String / Format String → String to Curves | M |
| A2 | CSV/JSON import | One styled text per data row (name tags, lower thirds, credits), same look | Add-on: ImportHelper, copy of the active text per row, inputs set by column name | M |
| A3 | Variant render queue | One button renders a still or animation per row/variant, files named after the row | Add-on: modal loop over variants, set inputs, render, restore | M |
| A4 | User presets | Save, load, share own looks and animations; scopes All / Look / Animation | Add-on: JSON of all inputs by name (`et_sockets`), presets folder in `extension_path_user`, UI list | S |
| A5 | Keyframe and driver helpers | Key any input from the sidebar; "Start = current frame"; one controller drives many texts | Add-on: `keyframe_insert('modifiers[..].properties.inputs.<id>.value')`, `driver_add`; string inputs cannot be driven | S |

Dropped: text list for subtitles (niche), batch stagger and text formatting nodes (fold into A4/A1), text along a
curve (taken as B5-3).

### Bucket 2 — Font control, selection, search

| # | Pick | What the user gets | How | Effort |
|---|---|---|---|---|
| F1 | Visual font browser | Thumbnails of every installed font, ideally with the own text, in a grid | Add-on: `blf` + `blf.bind_imbuf` renders previews without GPU, PNG cache by path+mtime, `bpy.utils.previews`, `template_icon_view`, lazy via timer | M |
| F2 | Family/style index with filters | "Inter → Bold Italic", filter serif/sans/mono, weight, language coverage | fontTools (MIT, pure-Python wheel) name IDs 16/17, OS/2 weight/class, PANOSE, cmap; cached JSON index | M |
| F3 | Favourites, recent, own folders | The fonts in use are one click away; extra font folders in preferences | Add-on preferences + JSON in `extension_path_user`, star toggle, previous/next buttons | S |
| F4 | Missing-glyph warning, pack and licence check | Letters no longer vanish silently; .blend opens on another PC; embedding limits visible | fontTools cmap vs text; `VectorFont.pack()`; OS/2 fsType and licence name ID 13; warn, never block | S |
| F5 | OpenType shaping pipeline (stretch) | Ligatures, Arabic, Hebrew, Indic correct | uharfbuzz (Apache-2.0, abi3 wheels) shapes, fontTools pens give outlines, written as curves + et_* attributes by the add-on (baked, not live in the modifier); existing mesh stages consume them | L |

Dropped: variable-font sliders (static instances via fontTools later), per-word bold/italic (needs F5 to be
correct), Google Fonts download (network permission, API key, upkeep).

### Bucket 3 — Variants and edge profiles

| # | Pick | What the user gets | How | Effort |
|---|---|---|---|---|
| P1 | Edge profile presets | Chamfer, round, cove, step, double step, plus "from curve object" | New `.ET Profile`: preset curves built in nodes, Menu Switch into Mesh Bevel **Profile**; UV band V follows the profile's arc length. Prototype on branch `claude/proto-profiles` (see docs/03-development.md "Edge profiles") | M |
| P2 | Profile editor in the sidebar | Draw any edge profile by hand, like the Bevel modifier's widget | Hidden helper object with a Bevel modifier (`profile_type` CUSTOM) as host for `template_curveprofile`; "Apply" samples the curve into a poly curve read by Object Info | M |
| P3 | Separate front and back bevel | Rich front edge, small or no back edge | Boundary selection split by position Z; two Mesh Bevel nodes; face groups and UV adapted | M |
| V1 | "Make Variant" button | One click: independent second text next to the original, same node group | Add-on: `object.copy()` (inputs stay independent), "Variants" collection, placed beside via bounds | S |
| V2 | Variations generator | A grid of N variants with font, size, depth, bevel, preset, materials varied, reproducible by seed | Add-on operator with redo panel: count, columns, seed, per-parameter ranges; `random.Random(seed)` | M |

Dropped: contact sheet and variant manager (after V2), array copies inside one object (an effect, later).

**Added 2026-12-28 on the owner's wish, P4 "Levels"**: stacked copies of the text inside one object. Each level
is an inset or outset of the outline (e.g. innermost smallest, growing outward, or the reverse), shifted in depth
(forward or back), scaled from a common centre, with its own edge profile, material and optional image/texture;
a large profile library and the profile editor (P1/P2) serve every level. The hard part is a clean 2D outline
offset (self-intersections, corners); candidates are a polygon-offset library as a wheel (Clipper-type), the SDF
route in nodes, or a native curve-offset node if 5.2/5.3 has one. Research round 2 settles which (bucket 3).
Benchmarks: Element 3D "bevel copies" (up to five per shape, own material each), C4D MoText caps.

### Bucket 4 — Multi-material layer system

| # | Pick | What the user gets | How | Effort |
|---|---|---|---|---|
| L1 | Layer engine `.ET Layers` | Up to 8 rule-based materials on top of front/side/bevel/plate, top layer wins | Fixed 8 slots (enabled, material, face targets, rule, parameters), one Set Material per layer; placed before `.ET Animation` while et_* attributes exist; inputs hidden from the modifier panel | M |
| L2 | Layer stack UI | Add, remove, reorder, toggle, name layers like material slots, with one help line per rule | `Object.easytext.layers` CollectionProperty + UIList (eye, material picker, summary), +/−/up/down/duplicate; update callbacks write the slot inputs | M |
| L3 | Rules | Letter / word / line / range / every Nth / random with seed; face targets front, back, side, bevel, plate | Named Attribute + Menu Switch + modulo/Compare, Random Value with ID and seed; evaluated on faces | S |
| L4 | Colour and gradient layer | Endless per-letter colours with one material: gradient along the text, random hue, two-tone | Store `et_color` per face (kept through cleanup), material "ET Tint" reads it via the Attribute node; Color Ramp for gradients | M |
| L5 | Layer presets | Gold rim, Two-tone words, Rainbow, Alternating: one click, teaches the system | JSON of the layer collection; materials appended by name from the asset file; reuses the presets panel | S |

Dropped: glyph rule "all A" (fragile index mapping), front inlay (new geometry, L), click picking (later).

### Bucket 5 — Motion and quality (benchmarks: MoText, After Effects, Houdini, Element 3D)

| # | Pick | What the user gets | How | Effort |
|---|---|---|---|---|
| M1 | Fade and colour per letter | Opacity and colour follow the letter's own time; the most basic title effect still missing | `.ET Animation` stores `et_alpha` / `et_color` from the existing weight; materials read them (Attribute node → Alpha / Base Color); test EEVEE and Cycles transparency | S |
| M2 | Selectors | Range (start/end/offset/shape), Field (falloff around an Empty), Wiggly (noise over time) decide which letters move and how much | New `.ET Selectors`: one weight per element multiplied into the transform; plain nodes (Map Range, distance to object, Noise Texture) | M |
| M3 | Text on path | Letters follow a curve object with per-letter orientation, animatable offset, "keep upright" | Object input "Path": per glyph pivot x + offset → Sample Curve → rigid rotate around pivot; plate off or following | M |
| M4 | Kinetic preset library | Pick finished motions from thumbnails: In + Hold + Out together, spring/back easings | Second timing block in `.ET Animation` (In and Out at once), presets as JSON with preview icons rendered at build time, "Save preset" (shares A4) | M |
| M5 | Draft mode and benchmarks | Smooth playback with paragraphs | "Viewport Quality" switch (Is Viewport → lower resolution and segments), Bake node before animation with bake/clear operators, timing benchmark in `verify` (100/500/2000 characters) | S/M |

Dropped: typewriter cursor and scramble (fold into M4 presets later), stroke/outline/shadow geometry (overlaps
L1, true offset is hard), animated glTF/FBX export (later), one-click studio (partly exists).

Cross-cutting, before any public release: **update path for node assets in users' files** (version property per
group, "Update Easy Text in this file" operator: append new groups, `user_remap`, restore inputs by name, backup
first).

## 2. Release plan

| Release | Theme | Content | Why first |
|---|---|---|---|
| v3.1 Look | materials, edges, variants | L1–L5, P1–P3, V1–V2, M1, A4 | the owner's explicit wishes (layer system, profile editor, copies), all reachable with existing nodes |
| v3.1b Design | how it is operated | Easy Mode dock in the current window (§3d idea 7), tiles for fonts and presets, slim sidebar, then node-editor preview; a second Studio window stays an option (see 3b) | the owner's verdict on the sidebar; previews are the biggest visible gain |
| v3.2 Motion and flow | animation and data | animation engine with selectors and In/Loop/Out (§3d ideas 1–5), the 29-preset library, M2–M5, A1–A3, A5, CSV list → batch render with format presets and draft/final (§3d idea 8) | turns fixed presets into a system, closes the gap to MoText and After Effects; batch render is the studios' first need |
| v3.3 Type | fonts | F1–F4, then F5 as a prototype; update path | browser and index are add-on work; shaping is the one item with real risk |

Rough effort: v3.1 ≈ 9 medium + 4 small items, v3.2 ≈ 7 medium + 2 small, v3.3 ≈ 2 medium + 2 small + 1 large.

## 3. What changes in the architecture

- New groups: `.ET Layers` (8 slots), `.ET Profile` (preset curves → Mesh Bevel Profile), `.ET Selectors`
  (range/field/wiggle weight), `.ET Text Path` (optional stage before Mesh Generation).
- `.ET Animation` gains outputs `et_alpha`, `et_color`, an In+Hold+Out timing block and spring/back easings.
- New attributes in the contract: `et_alpha` (float), `et_color` (colour), `et_layer` (int, which layer won).
- Add-on data model: `Object.easytext` PropertyGroup (layers, profile points, variant seed, presets in use),
  mirrored into hidden modifier inputs so the node assets stay self-contained and the panel-tree users keep
  working without the add-on.
- Materials: "ET Tint" (reads `et_color`/`et_alpha`), layer preset materials, all CC0 in the asset file.
- Extension: fontTools (MIT) and later uharfbuzz (Apache-2.0) as wheels; still no network permission.
- Sidebar: new panels "Material Layers" (UIList), "Edge Profile", "Variants", "Fonts" (browser grid); the main
  panel keeps drawing the node group inputs automatically.

- **Wheels in the extension** (round 2): pyclipper for Levels (and possibly skia-pathops) ship as platform wheels in
  `blender_manifest.toml`; keep every engine behind one function so it can be swapped.

## 3b. Design track: how the tool is operated (decided 2026-12-28, alternatives kept for discussion)

The owner's judgement: the sidebar looks cheap; the v2.1 way (a clean, well-arranged node tree as the control
panel) is the heart, and the main settings deserve a proper dialog with graphics and previews. What Blender 5.2
allows, measured against that wish:

**Not possible in Blender's UI**: a live 3D viewport inside a popup dialog; HTML-like layouts; free placement of
images; custom fonts or colours beyond the theme. Dialogs (props dialog, popover, menu) take the same widgets as
panels: sliders, fields, dropdowns, icon grids, and images as rendered previews.

**Decided direction (we follow this first)**

1. **Node-editor control panel stays the main UI** (v2.1 principle, already built): sections as frames, settings as
   group-node panels, ASCII headings. It gains a **live preview image** drawn into the node editor by a draw
   handler (precedent: the "Node Preview" add-on paints thumbnails above shader nodes), re-rendered when inputs
   change.
2. **"Easy Text Studio" window**: one button opens a second Blender window with its own screen: a real 3D viewport
   (material or rendered shading, framed on the text) next to the settings. A living viewport instead of a
   pre-render, built from the same workspace tooling as the demo layout (`demo_ui.py`).
3. **Image tiles instead of lists** everywhere a choice is visual: fonts (rendered with the user's own text),
   presets, material layer styles, edge profiles. Drawn as icon grids like Blender's Matcap/HDRI pickers
   (`template_icon_view`, `bpy.utils.previews`), usable in the Studio window, in popups and in the node-editor
   preview. Fed by a small **preview render service** in the add-on: background timer, EEVEE or viewport render
   of a tiny scene per tile, PNG cache on disk keyed by inputs, so every picker shows the same tiles.
4. **Sidebar shrinks to essentials** (owner's rule): at the top one big button that opens the Studio; below it
   only deep configuration that changes the workflow, not the look (folders, preview quality, render depth,
   defaults), everything collapsed and explained in plain text. The work itself (style, font, levels, copies,
   materials, animation) lives in the Studio surface with a big preview and big, complete controls. Blender's
   native widgets cannot be restyled per add-on (not a switch anyone turned off: the theme is global by design),
   which is why they are kept for the deep settings only.

Order inside the design track (between v3.1 and v3.2): tiles for fonts and presets + Studio window first, then
the node-editor preview, gizmos last.

**Easy Mode (the owner's words for it, 2026-12-29).** The node panel is the deep interface. Beside it a **big
button "Easy Mode"** opens a real overlay painted by the add-on (gpu/blf, see branding below): large controls
for a beginner, previews for every setting that has a look (tiles with rendered thumbnails), curves and diagrams
where a number is hard to picture (easing curves, timing of the letters, edge profiles), and rendered previews
of the result. The Studio window above and this overlay are one thing: the painted surface, shown over a 3D
viewport area. Settled 2026-12-29: first as a dock in the current window (research round 3, bucket 5); the
second window stays an option. The owner asked for this earlier in chat and it had not
been written down in these words; this paragraph is the record. Research round 3, bucket 5, collects the UI
patterns it follows.

**Branding and a custom look: what Blender really allows (owner's question, 2026-12-28)**

Blender's standard widgets cannot be restyled per add-on (no colours, fonts, borders or textures beyond the user's
theme). But an add-on may **paint its own interface** into any editor region with the `gpu` module and `blf`:
images and textures (`gpu.texture.from_image`), rounded panels, gradients, lines, and text in **its own font,
size and colour** (`blf.load` of a bundled TTF). Interaction comes from a **modal operator** that receives mouse
and keyboard events and hit-tests the painted widgets. This is proven ground: BlenderKit's asset bar, several
hard-surface add-ons' HUDs and the GPL widget library `bl_ui_widgets` (buttons, sliders, panels, text boxes,
drag) are built exactly this way. The cost is a small widget toolkit of our own (hover, drag, text input,
tooltips, DPI scaling via `preferences.system.ui_scale`, redraw tags), roughly 2–3k lines, or that library as a
base.

Where that leads for the Studio window: a 3D viewport area with headers, gizmos and overlays switched off, and
our **branded panel painted on top** (logo, own typeface, colour system, textured backgrounds, tile grids with
rendered previews, rounded sliders). The Blender window chrome stays Blender's; everything inside the area is
ours. The same painter can put a logo, status and a preview image into the node editor on top of the control
panel. Custom icons in ordinary buttons are also possible (`bpy.utils.previews`), including the sidebar tab icon.

Not sensible: changing Blender's C++ UI (a private build like K-Cycles could, but then the tool lives only in that
build); a shipped theme (changes the user's whole Blender; at most an optional preset); Qt/PySide windows (huge
platform wheels, event-loop glue, review risk) or a browser UI (a local web server, out of place in an extension).
Decision for now: standard widgets for the long tail of settings, the painted branded surface for the Studio
window and the tile pickers; the painter is an item of the design track after the tiles exist.

**Alternatives kept for discussion (not chosen now)**

- *Viewport gizmos*: interactive handles on the text itself (depth, bevel, spacing, plate margin dragged in 3D),
  Blender's own tool-gizmo API (`Gizmo`/`GizmoGroup`). Highest perceived quality, highest effort; candidate for
  after the design track.
- *Asset Shelf (5.2)* at the bottom of the viewport: presets and layer styles as tiles directly in the viewport.
  Cheap once the tiles exist; needs the presets to be assets.
- *Pure popup dialogs* for the main settings (props dialog with tiles and sliders, no viewport): simpler than the
  Studio window, but no live view; could serve as the quick-edit path from the sidebar.
- *Properties-editor panel* under the modifier (same drawing as the sidebar): free, conventional, no gain in look.
- *Node-editor only* (no add-on UI at all beyond the node panel): possible for the node-only deliverable; the
  add-on then adds only pickers and the Studio window.
- *Custom overlay HUD in the viewport* (draw handler with sliders painted by hand): possible, but reimplements
  widgets and breaks with themes; not recommended.

## 3c. Research round 2: reuse, not reinvent (2026-12-28)

Five buckets, ten distinct hits each, by five agents; full reports with licences, dates and 5.x status under
`docs/reference/research-round2/`. Fifty hits, no duplicates across buckets, so no repeat round was needed. The
ten we take, one line each (licence; how we use it):

| # | Pick | Licence | Use |
|---|------|---------|-----|
| 1 | **pyclipper** (Clipper polygon offset, wheels for Python 3.13 on all platforms; measured here: 17 glyph contours offset in under 4 ms in bpy 5.2) | MIT / BSL | engine for the **Levels** inset/outset, baked by the add-on into level curves; the nodes keep fill, depth, profile, material live |
| 2 | **bl_ui_widgets** (GPL widget set drawn with gpu/blf: panel, button, slider, textbox, checkbox, tooltip, follows ui_scale) | GPL-3 | seed of our painted Studio surface; port to 5.x (no `bgl`, sRGB image shader) |
| 3 | **BlenderKit asset bar** (image grid, thumbnail strip, tooltips, path→GPUTexture cache) | GPL-2+ (confirm) | image tiles in the Studio surface |
| 4 | **TextHelper** font thumbnails (`imbuf` + `blf.bind_imbuf`, user sample text, PNG cache, timer queue; 5.2) | GPL-3 | font tiles with the user's own text |
| 5 | **Node Peek** (persistent `blender -b` worker, JSON jobs, content-hash PNG cache, node-editor draw handler; v0.7, Dec 2026) | GPL-3 | preset/style tiles and the live preview image |
| 6 | **Blender CurveProfile** (Bevel modifier's profile widget, `template_curveprofile`, presets) | part of Blender | profile **editor** on a hidden host modifier with Apply; presets read at runtime, never copied |
| 7 | **Classical moulding canon + BOSL2 patterns** (ovolo, cavetto, cyma, scotia, torus, bead, chamfer, step, ogee) | PD / BSD pattern | our own **CC0 profile library** generated from code, 24–30 profiles with thumbnails |
| 8 | **generic_ui_list.draw_ui_list** + material-slot UI pattern | part of Blender | layer stack list (add, remove, reorder, enable) for the deep-settings side |
| 9 | **K-Tools preset manager pattern** (JSON import/export, safe attribute traversal, no exec) | GPL-3 | versioned JSON presets with PNG previews and migration chain |
| 10 | **Asset Shelf API** (`bpy.types.AssetShelf`, pose library as reference) | part of Blender | later: looks shipped as real assets with catalogs, tiles in the viewport |

Checked and set aside (with reason): Shapely/GEOS (works, heavier, LGPL part), skia-pathops (good for overlap
cleanup of variable fonts, keep in mind), SDF offset in nodes (live but round-only and dense; optional "soft"
style or preview), straight-skeleton libraries (robustness on dense glyphs unproven), Blender's `.py` presets
(executable, unsafe to share), third-party moulding catalogues (no CC0 licence), commercial profile packs
(benchmark only), Qt/browser UIs (out of place in an extension).

Measured in this round (bpy 5.2.0 and 5.3.1): no native curve-offset node in 5.2 or 5.3; Grid to Mesh
`Threshold` must be 0.0 after an SDF offset or the result is empty; SDF offset of a word costs 0.5 s at voxel
0.01 and 3–4 s at 0.005 with 70k–460k faces.

Consequence for the plan: **Levels become a baked add-on feature** (offset sliders re-run a millisecond bake,
not keyframe-live) sitting on the existing node stages; the painted UI starts from bl_ui_widgets plus
BlenderKit tiles; previews follow the Node Peek worker pattern; profiles are our own CC0 set edited with
Blender's own widget. Benchmarks kept in view: Element 3D (bevel copies with Z offset, 30 bevel presets),
Cinema 4D MoText caps, 3ds Max profile list.

## 3d. Research round 3: the market, the workflows, the Easy Mode (2026-12-29)

Owner's question: what do 3D text tools outside Blender do, how do they work, which effects and workflow needs
do production companies have, what makes it faster and better; we need many more animations, styles, presets and
settings, behind a beginner-friendly surface. Six buckets, six workers (Sonnet), reports under
`docs/reference/research-round3/` (bucket1 DCC tools, bucket2 mograph plugins, bucket3 Blender add-ons,
bucket4 production workflows, bucket5 beginner UI patterns, bucket6 animation vocabulary).

**Overlap check (the tree step).** 97 hits in all. Cross-bucket duplicates: Cinema 4D MoText/MoGraph/Fields (4
buckets), Apple Motion (3), After Effects animators and selectors (3), MOPs (3), Fusion Text3D/Text+ (3), Unreal
Text 3D (2), Canva (2), easings.net (2), plus GSAP and Lottie twice inside bucket 6. About 14 duplicate
appearances against about 83 distinct sources: far more distinct than equal, so no repeat round under the
owner's rule. Evidence gaps instead of duplicates: Superhive, extensions.blender.org, Adobe Help, aescripts and
Motion Array refused fetches (facts there rest on search extracts, marked in the reports); no sales ranking of
preset packs was obtainable; no neon, liquid or glass title case study and no job posting was read. Those gaps
are what a round 3b would target, if wanted.

**The best ideas overall (each with the buckets that carry it)**

1. **One animation engine for everything** (B1, B2, B6): `value = offset × weight(i) × (1 − ease(progress(i, t)))`
   with `progress = clamp((t − delay_i) / duration)`. Order (who goes when: First, Last, Center, Edges, Random
   with seed, Index origin, Spatial from an Empty) kept separate from the selector (how much each letter is
   affected). Unit: Letter, Letter without spaces, Word, Line. Stagger in three modes: Step, Total, Overlap ratio
   (Manim's `min(4/n, 0.2)`). Every DCC uses either the simple "progress + stagger" model or the stackable
   "effector × falloff" model; this engine serves both. `.ET Animation` already has timing, order and easing;
   the selector, the unit switch and the stagger modes are the extension. **Built 2026-12-29** on
   `claude/cloud-anim-engine` (channel order 5): ideas 1 to 5 as one `.ET Animation` group; the preset library
   (idea 3) still to come.
2. **In / Loop / Out slots** (B2, B6): every preset works as entrance, as loop (once, repeat, ping-pong) and as
   exit (reversed progress, accelerating ease, about 30 % shorter). Packs sell "4000 presets" that are largely
   unit × direction × property combinations; a few orthogonal settings give the same range.
3. **A named preset library of 29 animations** (B6 table; vocabulary confirmed by B1 and B2): Typewriter,
   Untype, Fade In, Rise, Slide In, Line Reveal Up, Cascade Drop, Scale Pop, Elastic Pop, Spring Up, Flip X,
   Door Flip Y, Spin In, Extrude Grow, Wave Loop, Pulse Loop, Wiggle, Scramble Decode, Glitch, Explode,
   Assemble, Counter Roll, Wipe Reveal, Radial Reveal, Write On, Path Ride, Tracking In, Squash Bounce,
   Morph/Liquid (high risk). Grouped by unit and by In/Loop/Out, tagged by mood (Subtle, Energetic) and use
   (lower third, sale, cinematic). Highest risk in Geometry Nodes: per-letter opacity and blur (need a shader
   attribute), morph (needs matched topology).
4. **Easing set** (B6): Linear; Sine, Quad, Cubic, Quart, Expo in In/Out/InOut; Back, Elastic, Bounce (Penner
   constants verified in the easings.net source, maths only, the repository is GPL); Material 3 tokens
   (standard 0.2,0,0,1; emphasized decelerate 0.05,0.7,0.1,1; emphasized accelerate 0.3,0,0.8,0.15); Steps(n);
   Spring(duration, bounce) in closed form after Apple's WWDC23 model; Custom Float Curve.
5. **Selector and falloff model** (B1, B6): Lottie's range selector (Start, End, Offset, six shapes, Ease
   High/Low, Smoothness, Amount, random order; formulas readable in lottie-web) plus spatial falloffs (Linear,
   Sphere, Box, Noise) with a remap curve, combined by Add/Subtract/Multiply, plus an open Weight field. This is
   the Cinema 4D Fields / MOPs idea in node terms.
6. **Look presets and a gallery** (B1, B2, B5): one tile sets bevel profile + materials per zone + light rig +
   camera together. Most DCCs offer only bevel presets; Apple Motion is the one tool with full one-click looks,
   so a gallery of looks is the clearest way to stand out. Materials per zone (front, bevel, side, back, plate)
   are already ours through the layers. **Preset browser (owner's addition, 2026-12-29):** the gallery is one
   browser component with previews that opens at the fitting place with the fitting presets, through an icon
   next to the setting: fonts next to the text field, looks at the top of the Easy Mode dock, profiles next
   to the bevel, materials next to each layer, motion next to the animation, light and camera in Render. The
   same browser also opens from the node-editor panel and the sidebar (icon buttons), so every surface
   reaches the same presets with the same thumbnails. Previews are **animated where the preset moves** (motion,
   camera, light sweeps) and need not be rendered: a wireframe or solid-shaded strip from the viewport is
   enough, which keeps the shipped tiles small and lets the add-on make new ones on the PC in seconds
   (owner, 2026-12-29).
7. **Easy Mode overlay, concrete** (B5, matches §3b): a dock on the right, about 360 px at UI scale 1, so the
   live viewport stays the big preview; header with text field, Undo, Close; five sections visited in any
   order: Style (look tiles 156 × 110, two per row), Shape (depth, profile tiles 72 × 72 drawn as cross
   sections), Material (swatches ≥ 40 px, rendered tiles), Motion (None/In/Loop/Out tiles, hovered tile plays,
   speed slider, in/hold/out timing bar, easing tiles with curve, custom curve behind "More"), Render (camera
   and light tiles, preview render, export). Gallery first, parameters second; try before keep (hover
   previews, Esc restores the state before opening, one undo step per apply); at most four sliders per section,
   None and Reset in each; Easy and expert panel write the same modifier inputs. Live: text, depth, bevel,
   colour, font, playback. Pre-rendered at build time and shipped: style, material and light thumbnails, frame
   strips of 12 to 24 frames for motion tiles. Drawn: easing curves, profiles, timing bar. Open before building:
   the 5.2 facts for modal gpu/blf drawing, image loading, UI scale and undo grouping (skill `blender-source`).
8. **Production features for the add-on** (B4): text change never breaks animation or layout; a name list or
   CSV feeds a batch render with automatic file names (real jobs: 60 to 600 names); templates with few exposed
   fields plus variants; draft/final switch; output format presets 16:9, 1:1, 9:16 with safe areas; auto-fit of
   long names; language-independent data binding. "Faster" means no retyping, unattended rendering, no rebuild
   after client notes, and seeing the result before the render.
9. **Font handling** (B3, B1): a font picker that renders the typeface with the user's own text, arrow-key
   stepping through fonts, and a font picker on node inputs; Motion's glyph weight and inside-corner style as
   later extras. Users of the existing Blender font add-ons asked for exactly this.
10. **Generators and layouts** (B1, B2, B6): Counter/Timer, Scramble/Decode and Write-On via the outline as
    text generators; text on path, box text and fit-to-width as layouts; shallow, clean, readable looks must be
    as easy as deep shiny ones (B4: flat competes with 3D in daily broadcast work).

**What the Blender market confirms** (B3): no existing hit combines robust bevel profiles, materials, per-letter
animation, plate and light rig in one node-only file; bevel quality across arbitrary fonts is still a live pain
(our core); complaints about the established tools are render crashes and bake lock-in, install trouble, weak
alignment, mixed-language labels. Price band USD 4 to 45; the best-selling text animation add-on (Text Effects,
700+ sales) is a Python panel with savable presets and a live preview.

**The name** (B3, settled by the owner 2026-12-29): Superhive sells an add-on called "Easy Text" (USD 15, GPL,
Blender 4.2 to 5.2: letter splitting, typewriter, scramble), and an older "Easy Text Animation" exists. The
owner's own "Easy Text Geometry Node" has been public on BlenderKit since 17 July 2022
(https://www.blenderkit.com/asset-gallery-detail/3e1f4b49-54ac-446d-bf22-77bf70fa2d31/, author Clark Parker,
free, tags "text generation" and "geometry nodes"; its description already names up to four lines of text,
UV-friendly topology, animation parameters, material channels and font options; patch note for 2.1). The owner
had the name first; it stays. The BlenderKit page is also the place where v3 should appear as the successor.

**Where the ideas land in the release plan**: 6 and 9 in v3.1 Look; 7 in v3.1b Design; 1 to 5, 8 and 10 in v3.2
Motion and flow (CSV batch render moves up from "later" to v3.2 because B4 ranks it first among studio needs).

## 3e. Research round 4: update check when Blender starts (2026-12-29, order 4)

**Question (owner's wish, ledger in docs/09).** When Blender starts, check whether a newer Easy Text is on GitHub and
offer it, from the release zip, with a key; at first only for the owner; the key stays on the PC. Which way does
that with the least of our own code in Blender 5.2 LTS?

**Method.** Six buckets, each by its own worker on a cheap model: 1 Blender's remote extension repositories, 2 the
extension rules (manifest permissions, Allow Online Access), 3 existing updater libraries, 4 GitHub release data and
API, 5 where a key can live and who can read it, 6 what the owner sees (update UX). Hits: 20 / 19 / 25 / 17 / 26 / 23
= 130, of which 92 distinct and 38 duplicates (a hit counts as a duplicate when its main source was already
counted), so the rule did not call for a second round; counted by shared sources it is 68 shared against 62 not,
borderline. No second round was run: every point left open needs a live Blender, not more pages. Reports:
`docs/reference/research-round4/bucket1..6*.md`, cross-bucket comparison `comparison.md`. Facts about Blender come
from the 5.2 manual and from `scripts/addons_core/bl_pkg/` and `source/blender/` at tag v5.2.0 (paths below).

**Three ways.**

- **A. Blender's own remote repository.** An `index.json` (made by `blender --command extension server-generate
  --repo-dir=DIR`) is attached to every GitHub release next to the zip; the owner adds the repository URL
  `https://github.com/ClarkParker/EasyText2026/releases/latest/download/index.json` once in Preferences → Get
  Extensions and ticks "Check for Updates on Startup". Blender checks, shows the count in the status bar, verifies
  size and SHA-256 and installs.
- **B. Own check in the add-on.** About 100 lines: a timer, a thread with a timeout against the GitHub releases
  API, a notice in the panel, install through `bpy.ops.extensions.package_install_files` into a local repository.
- **C. An updater library** (in practice the CG Cookie `addon_updater` module). Needs `bl_info`, which extensions
  do not have; GitHub tokens are not supported; GPL-3.0; a patched fork to maintain.

| Criterion | A: remote repository | B: own check | C: library |
|---|---|---|---|
| 5.2.0 and 5.3.1 | Same code in both by diff (`bl_pkg`); untested live, no release has an index yet | Python 3.13 in both; install operator read for 5.2; untested | No: `bl_info` removed for extensions; open 4.3 error |
| Extension rules | No `network` permission of ours (Easy Text opens no connection); Blender skips remote repos while online access is off | Needs `network = "..."` in the manifest and a check of `bpy.app.online_access`; own updaters are rejected on extensions.blender.org | As B, plus patching the module for it |
| Key | Public repository: none. Private: the repository's "Access Token", stored as plain text in `userpref.blend`, readable by every add-on, passed on the sync subprocess command line | Public: none. Private: our own field, plain text too; `Authorization` must be stripped on redirect | No GitHub token support |
| Owner, once | Allow Online Access; add the repository (or drag a link); tick the startup check (off by default in the dialog); reinstall from the repository (a disk install gets no updates) | Install the zip once; allow online access | Install; set preferences |
| Owner, each update | Status bar icon → Update | Our notice → install | Install → "Restart Blender" |
| GitHub unreachable | Startup errors become status text; offline icon; Blender works | What we write: timeout, silent; a thread left running can crash Blender | Library behaviour, unverified |
| Our code | 0 lines in the add-on; a few CI lines | ~100 lines + tests, re-tested per Blender version | Vendored module patched in three places |

**Facts with sources** (details and hit numbers in `comparison.md` §3).

- Static repository = `index.json` from `server-generate`; download URLs end in `.zip`; relative `./file` resolves
  next to the index; size and SHA-256 are verified (manual 5.2 `advanced/extensions/creating_repository/static_repository`;
  `bl_pkg/cli/blender_ext.py`).
- "Check for Updates on Startup" and "Access Token" are per repository; an extension installed from disk gets no
  updates (manual 5.2 `editors/preferences/extensions`). The startup tick is off by default in the Add Repository
  dialog (`editors/space_userpref/userpref_ops.cc`, `scripts/startup/bl_ui/space_userpref.py`).
- The startup check runs only outside background mode, with "Extensions Updates" allowed, for an enabled remote
  repository with an installed package, and fetches at most every 24 hours (`bl_pkg/__init__.py`,
  `bl_extension_utils.py`). "Outdated" means the version differs, not "is greater"
  (`bl_pkg/bl_extension_ops.py`, `editors/interface/templates/interface_template_status.cc`).
- Offline: only `file://` repositories; connection and HTTP errors at startup become status text
  (`bl_pkg/bl_extension_notify.py`, `cli/blender_ext.py`). Online access is off by default and add-ons must check
  `bpy.app.online_access` (`makesdna/DNA_userdef_types.h`; manual 5.2 `advanced/extensions/addons`).
- The token is sent as `Authorization: Bearer` (`cli/blender_ext.py`), stored as a plain string
  (`blenkernel/intern/preferences.cc`, `blenloader/intern/writefile.cc`, `makesrna/intern/rna_userdef.cc`) and
  passed on the sync subprocess command line (`bl_pkg/bl_extension_utils.py`).
- `package_install_files(filepath, repo, enable_on_install)` installs into a local repository (API docs 5.2
  `bpy.ops.extensions`). `requests` 2.32.3 is a bundled build dependency in 5.2.0 and 5.3.1
  (`build_files/build_environment/cmake/versions.cmake`); CPython's urllib keeps `Authorization` across redirects.
- Add-ons listed on extensions.blender.org may not ship their own updater (developer.blender.org, extensions
  moderation guidelines).

**Recommendation: way A**, Blender's own remote repository with `index.json` attached to every GitHub release, no
key while the repository is public. Reasons: no add-on code and no new permission; Blender already checks,
notifies, verifies the hash and installs; nothing can leak when there is no token; B costs about 100 lines to keep
and C does not fit extensions. Price: a status bar icon instead of a pop-up offer, a check at most once a day, and
the owner reinstalls once from the repository.

**What would have to be built or set up.**

| Item | Where |
|---|---|
| Release job runs `server-generate` on `dist/` and uploads `index.json` with the zip | CI (`.github/workflows`) |
| Make the generator available in CI: Blender, or `blender_ext.py` with plain Python (bucket 1 ran it that way) | CI |
| Only real releases become "latest"; test copies never | Release rule |
| README and release notes: the repository URL and the one-drag link | Repository |
| Check that nothing in the add-on relies on the module path, which changes on reinstall | Add-on code (check) |
| Back up preferences, remove the disk-installed copy, add the repository, tick the startup check, install from it | Owner's PC, once |
| Live test in 5.2.0 and 5.3.1: add, install, publish a higher version, see the notice, update; also offline | Owner's PC (local session) |

Fallbacks: if only the URL fails (redirect or relative path), host `index.json` at a stable address (GitHub Pages or
a raw branch file) with an absolute `archive_url`, still no add-on code. If Blender's mechanism itself fails, way B
with `urllib`, a 10 s timeout, the online-access guard, the `network` permission and `package_install_files`.

**Open decisions for the owner (questions).**

1. "At first only for me": public repository and only you add the URL (no cost; anyone who knows the URL can use
   it), or a private repository with a read-only token (token in Blender's preferences, plain text, readable by
   other add-ons, renewal; the private host is untested), or a local switch in the add-on (way B only)?
2. Is the status bar icon enough as the "offer", or do you want a visible note at start (own code, `network`
   permission, not listable on extensions.blender.org)?
3. Reinstall once from the repository (updates work; carried-over settings unverified), or keep the disk install
   (then only way B remains)?
4. Should test versions reach you through the same path (a second test repository and index), or only releases?
5. Is a listing on extensions.blender.org planned? Yes keeps A as the only option; no keeps B open.

Not closed by any bucket: a live test in 5.2.0 and 5.3.1; updating an enabled add-on in a running session;
whether CI can run the generator; whether GitHub's `latest` skips pre-releases as the API does.

## 3f. Research round 5: the owner's recreation guide, checked and extended (2026-12-29)

**Question (owner's ask, ledger in docs/09).** The owner's file `docs/reference/owner/blender-technical-recreation-guide.md`
(829 lines, 8 chapters: text looks, textures, structures, motion maths, particles, destruction, audio and lights,
node architecture) proposes features and techniques. Which hold for Blender 5.2 LTS, what is incomplete or
outdated, and which ideas of the same kind fit Easy Text better?

**Method.** Six buckets, each by its own worker on a cheap model from one brief: 1 text geometry, bevel and fill;
2 text reveals and presets; 3 looks and materials; 4 motion maths and audio; 5 scene dressing, lights, camera and
finish; 6 node architecture and the add-on. Hits 13 / 20 / 22 / 18 / 23 / 19 = 115 from 156 distinct URLs; 2 URLs
appear in two buckets, so the rule (search again when duplicates outnumber distinct hits) did not call for a second
round. 45 sections of the guide were checked against the 5.2 manual and the Blender source at tag v5.2.0 (paths in
the reports). Reports: `docs/reference/research-round5/bucket1..6*.md`, cross-bucket comparison `comparison.md`.
developer.blender.org, projects.blender.org and Superhive refused every fetch (403); nothing was run in Blender.

**The guide, checked (45 sections).** About a third is right as written, half is right but incomplete for 5.2 or
for a live node tree, and six points are outdated or wrong:

- Wrong or outdated: 1.3 "Blender 5.0 Array Node" (Array is an Essentials node-group asset and modifier, not a
  node); 1.4 bevel by curve normals (5.2 has Mesh Bevel; the method has no overlap limit); 2.4 reading an
  instance attribute in the shader (needs type Instancer, or Realize); 4.5 hex tiles by Triangulate plus Dual
  Mesh (skewed hexagons; shift every other row first); 7.1 and 7.2 audio by baked F-curves and legacy particles
  (5.2 has Sample Sound Frequencies); 8.3 "For Each Element processes islands in parallel" (the manual says it
  is slower for small elements) and a feature list that stops at 5.0.
- Incomplete, with the missing piece found: 1.2 starter rig lacks Fill Curve `Group ID` (letters that touch
  weld); 1.5 distance-to-outline ridges need vertices on the medial axis; 1.7 and 1.12 morphing needs equal
  point counts over all curves of a word, not per spline, and Distribute Points on Faces has no count input;
  1.9 LED ticker lacks pitch snapping; 1.1 and 1.10 glow and chrome need the 5.x compositor Glare and a view
  transform other than AgX, and anisotropy is Cycles only; 2.1 and 2.3 textures must use a stored rest position
  and a named attribute, not Object coordinates or Object Info colour; 2.9 edge damage by Boolean would destroy
  the quad bevel and UV band; 4.3, 4.6, 4.7 loops need whole cycles; 4.8 Float Curve starts clipped to 0..1;
  4.11 plexus is O(N²) (use Index of Nearest); 5.5 SDF Grid Boolean has no smooth radius input (use Fillet);
  7.3 light nodes are Cycles only and `use_nodes` is obsolete; 1.8 and 3.11 Remesh or SDF destroy the text's
  topology and UVs.
- Right as written: 1.6 (manual clean-up, not transferable to nodes), 1.11, 1.13, 2.2, 2.5, 4.1, 4.2, 4.4, 4.9,
  5.1 to 5.3, 5.6, 5.7, 6.1 to 6.3, 6.5, 6.6, 6.8, 6.9, 8.1. Low value for a title tool: 5.4 crowds CSV, 6.4
  bullet holes, 2.8 knitting, 6.7 cloth tearing (unverified).

**Findings about the repository itself (all six reports were asked to look).**

- `.ET Animation` removes every `et_*` attribute at the end unless Keep Helper Attributes is on, so a material
  that reads letter index, face group or weight gets zeros. This blocks the layer system (L1 to L5) and every
  weight-driven look. Fix: names outside the wildcard (`etm_*`) or a narrower removal (bucket 3, bucket 4).
- Engine: Loop mode clamps time at 0 before Fraction, so delayed letters stand still in the first cycle; Bounce
  loops only when speed × length is whole; Random order draws one float per letter, which gives uneven gaps
  (bucket 4). Fixes are a day's work each and belong to the next engine order.
- Fill Curve has a `Group ID` input that `.ET Solid` did not use, so letters that touch at a point welded into
  one solid (buckets 1 and 6). Fixed the same day in order 9 (`et_solid.py`: Group ID = `et_char_index`, weld
  per letter, attributes read by index), together with the contour orientation that N-gons mode needs.
- `rigs.py` and `et_light_rig.py` use fixed watts and distances (bucket 5); docs/03 still shows the old
  `p['value']` access for modifier inputs (bucket 6, 5.2: `modifier.properties.inputs.<identifier>.value`).

**Patterns across the buckets (the tree).** 1 The letter stays known through the whole pipeline, mesh and shader.
2 Stateless motion first; simulation is a separate class with a bake flag. 3 A look is zones × layers plus the
scene's finish (compositor, view transform, render settings). 4 Everything scales from the text's bounds. 5 EEVEE
and Cycles differ on the showpiece features, so presets carry an engine badge and a fallback. 6 The UI moves into
the node group (gizmos, greyed inputs, warnings, multi-line text field). 7 No CC0 text-specific assets exist;
Easy Text builds its presets and takes only numbers and images from CC0. 8 Volumes and remeshing are optional
looks with a cross-fade back to the built mesh, never the modelling path.

**Best ideas overall**, ranked by value against effort (S a day, M a week, L a release; buckets in brackets):

| # | Idea | Effort | Goes to |
|---|---|---|---|
| 1 | Fill Curve `Group ID` per letter, letter-aware weld, contour orientation (done, order 9) | S | 3.0.x |
| 2 | Look attribute contract outside `et_*`: zone, letter, word, line, 0..1 along word and up letter, weight, rest position, edge and cavity masks; four packed attributes plus zone and UVMap, under EEVEE's limit of 14 [3] | S | base of the layer system, v3.3 |
| 3 | Stateless preset class: 16 reveal and exit presets that only consume the weight (typewriter, write-on outline, wipe, dissolve with glowing edge, flip, scramble, scatter, pixel build, echo trail, word morph, melt, shatter, liquid reveal, roots growth, LED ticker, puff), batch-render safe [2]; a second class "needs bake" (embers, sand, springs, vacuum wrap) with a Bake button [2, 4] | S to M each | the 29-preset library, v3.2 |
| 4 | Engine: exact loops and the Loop-mode fix, retiming block (hold, stutter, strobe, ping-pong, speed), true random order by rank, follow-through by evaluating the easing at t − lag per channel [4] | S | next engine order |
| 5 | Audio drive by Sample Sound Frequencies: band by rank, time cascade, no baking [4, 6] | M | v3.2 or later (decision 4) |
| 6 | Finish presets: colour mode switch (AgX / PBR Neutral / Standard), transparent overlay with the glow in alpha, viewport compositor on when a glow preset is applied, Draft / Final quality [5] | S each | v3.1 |
| 7 | Studio that scales from the text: rig distance and watts from the bounds, cyclorama, key-to-fill ratio as one slider, reflection cards camera-invisible and linked to the text [5] | M | v3.1 |
| 8 | UI from the node group: gizmo handles for Depth, Bevel Width, plate margin and falloff; sidebar greys idle inputs by `is_input_used` and lists node warnings; `UILayout.textbox` for the headline field [6] | S to M | design track §3b |
| 9 | Word morph by sampling all curves of a word (`use_all_curves`), growth by Shortest Edge Paths Total Cost [2] | M | preset library |
| 10 | Rest-position texturing and weight-driven materials: emissive rim = bevel zone × weight, neon ignite with per-letter flicker, two-tone tube, one "ET Tint" material with a colour mode menu [3] | M | layer system |
| 11 | Levels: Repeat Zone of extrude-and-inset rings with width per vertex from `et_bevel_limit`; copies as followers at t − k·lag [1, 4] | M | Levels (owner's wish) |
| 12 | Measure `execution_time` in smoke; only if the mesh stage dominates, move clean, limit and bevel before Realize Glyphs so repeated letters cost once [1, 6] | S, then M to L | after measuring |
| 13 | Camera move set: push-in, pull-out, orbit loop, dolly zoom, parallax, rack focus, one lens field and one duration [5] | M | rigs |
| 14 | Circular and path text in nodes (rigid or bend) with a looping offset [2, 5] | M | layout |

Parked: SDF "soft" and liquid looks (destroy topology; optional only), plexus and cymatics (looks with a point
budget), XPBD cloth and collisions, knitting, fuzz with real fibres, bullet holes, crowds. Not adopted: anything
GPL or paid as code; the guide's Remesh steps on the text.

**What happens with the guide.** It stays as the owner's reference under `docs/reference/owner/`. Its sound
recipes feed the preset library through the table above; its corrected sections are listed here, not edited in
the file (the owner's copy on the PC is the original).

**Open decisions for the owner (questions).**

1. Look attributes: rename to `etm_*` so they survive the cleanup, or keep `et_*` and narrow the removal to the
   engine's helpers? (Either is a small change; it decides the layer system's data contract.)
2. Two preset classes, stateless and "needs bake", with the second hidden from the CSV batch render unless baked:
   acceptable?
3. A second pass on the thin spots (audio-driven text in nodes, gizmo nodes in shipped tools, handwriting with
   single-line fonts): now, or when those features are scheduled?
4. Audio drive in v3.2 with the preset library, or later?

## 4. Decisions for the owner

1. Layer system with a fixed maximum of 8 layers in the nodes (more needs 5.3 lists, which 5.2 LTS lacks): OK?
2. OpenType shaping as a baked pipeline (the add-on writes the curves; changing the text re-bakes): acceptable
   for complex scripts, or skip F5?
3. Variable fonts: needed in v3.3 or later?
4. Google Fonts download inside Blender (network permission, API key): wanted or not?
5. Release order as above, v3.1 Look first, then the design track (v3.1b)?
6. Design track: Studio window with a live viewport as the main dialog (decided for now); gizmos and Asset Shelf
   stay open for discussion.
7. (from round 3) Name: settled. The owner published "Easy Text Geometry Node" on BlenderKit in July 2022, before
   the Superhive add-on of the same name; the name stays (§3d).
8. (from round 3) Easy Mode form: settled 2026-12-29. A dock in the current window first (the viewport stays the
   preview); the second "Studio" window stays an option for later.
9. (from round 3) Scope of v3.2: settled 2026-12-29. The 29-preset library and the CSV batch render both go into
   v3.2, batch render as the add-on half.
10. (from order 3, unit 2) Default Fill Rule: Non-Zero or Even-Odd? Non-Zero closes every glyph whose outlines
    cross (the euro sign of the built-in font, the same rule font rasterizers use) and is what verify requires
    for the euro; Even-Odd lets overlapping letters cut each other out and leaves the euro open at 8 edges.
    Proposal: Non-Zero as the default, Even-Odd stays as the option. Costlier alternative: fill each glyph with
    Non-Zero and cut only between glyphs (two fills and a per-glyph area test).
11. (from order 4) Update check when Blender starts: the five questions at the end of §3e. The first one
    decides the rest: Blender's own remote repository (way A, recommended) or an own check in the add-on.
