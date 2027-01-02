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
- Materials: "ET Tint" (reads `et_color`/`et_alpha`), layer preset materials, all in the asset file.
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

**Best ideas overall**, ranked by value against effort (S a day, M a week, L a release; buckets in brackets).
Superseded: the one ranked list of rounds 5 and 6 together stands in §3g; this table stays as round 5's record.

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

## 3g. Research round 6: the second version of the guide, checked and extended (2026-12-31)

**Question (channel order 14, owner's ask in the ledger).** The owner's second version of the guide
(`docs/reference/owner/blender-technical-recreation-guide-v2.md`, 1099 lines) adds 22 sections and changes 3
(1.14, 1.15, 2.8, 2.10, 2.11, 3.10, 3.10B, 3.12 to 3.20, 4.3B, 4.12, 4.13, 5.8, 5.9, 6.6, 6.11, 7.4, 8.4). Which
hold for Blender 5.2 LTS, what is wrong or incomplete, what does each give Easy Text, which sources fit better?

**Method.** Six buckets, each by its own worker on a cheap model from one brief: 1 reveals and transitions; 2 looks
on the letters and the plate; 3 motion maths, selectors, wires and bolts; 4 volume grids; 5 far sections (shader
zones, 5.3-only nodes, eye, vines, slime mold); 6 a source audit of every node, socket and property the 25
sections name (115 claims). Hits 14 / 26 / 18 / 18 / 13 / 15 = 104 from 89 distinct web URLs, no URL in two
buckets, 26 duplicates of round 5, the guide or each other: in every bucket the distinct hits outnumber the
duplicates, so no second round was needed. Every node fact was checked in the Blender source at tag `v5.2.0`
(paths in the reports; the facts that matter are in docs/03). Reports: `docs/reference/research-round6/bucket1..6*.md`,
`comparison.md`. Nothing was run in Blender; the same fetch limits as in round 5 (403 from developer.blender.org,
projects.blender.org, Superhive; YouTube pages give no method).

**The guide, checked (25 sections): holds 12, corrected 12, outside 5.2 1.** The methods hold; the names do not.
Of 115 named claims, 85 are present as written; the rest are socket and menu names, and three things that do
not exist (Mesh Bevel "Width" and "Clamp Overlap", "SDF Grid Filter").

- Holds: 2.8 (Trim Curve reveal: Start and End are per-curve fields, so a write-on is End = w), 2.11 (Set Position
  moves points, UVs stay), 3.14 (smoke, a simulation, far from a text tool), 3.16 (vines; sample the face index
  with the nearest point or corners stretch), 3.17 (slime mold, "needs bake" only), 4.12 (modulo selections;
  `.ET Layers` already has Step and Offset), 4.13 (tiles; Split Edges breaks the letter solid's weld, so plate
  only), 5.8 (Grid Curl exists; noise into a Vector socket), 6.6 (Grid Gradient has no Z socket; advection in a
  zone is stateful), 6.11 (press is stateless with Raycast or Geometry Proximity), 7.4 (lightning geometry),
  8.4 (repeat zone; the sag itself is a closed form).
- Corrected: 1.14 (import is "SVG as Curves"; the shader reads a mask only as a stored attribute; Glare is a
  compositor step), 1.15 (no node clips lines to a filled glyph; about 100 lines per letter), 2.10 (shader repeat
  zones exist in 5.2.0 as the geometry Repeat pair in the shader Utilities menu, constant iterations, Int /
  Float / Bool / RGBA / Vector items only; no "Exponential" Map Range mode; not for Easy Text), 3.10 (Interior
  Band Width; Volume Displace modifier still exists), 3.10B (no Curl Noise node, no Expand; Mesh to SDF Grid
  gives an SDF grid), 3.13 (Mode, not Method; Spacing is a vector), 3.15 (Circle "Resolution"; Matrix nodes
  exist; the eye is not for Easy Text), 3.18 (Transmission Weight, no Subsurface Color; a look, not a reveal),
  3.19 (Boolean solvers Exact, Float, Manifold, Float default; Surface Deform and Shrinkwrap are modifiers),
  3.20 (Mesh Bevel: Offset not Width, no Clamp Overlap; Miter and Spread change the corner fill only; the kernel
  never sets `limit_offset`, so the node has no clamp at all), 4.3B (Fraction is floor-based, negative time
  already wraps; the Floored Modulo advice is for Modulo), 5.9 (SDF Grid Mean, Median, Laplacian, Mean
  Curvature, Fillet; no Gaussian).
- Outside 5.2: 3.12 (`GeometryNodeRasterizePoints` is in 5.3.0, not 5.2.0; 5.2 has Points to Volume, Points to
  SDF Grid, Mesh to Volume). Flips to "holds" if the target moves to 5.3 (question 8).
- Far from a text tool, one line each: 3.10 clouds (the letters vanish in the cloud), 3.13 foliage (no text in the
  result; the dust look stays), 3.14 smoke (the emitter is not the letters; stateful), 3.15 eyeball (a model),
  3.17 slime mold live (per-frame state), 5.8 streamlines (vortex lines, no letters; the particle push stays),
  5.9 molecules (atoms, not text; the SDF join stays).

**Two answers the orders were waiting for.** Order 13: Mesh Bevel offers no clamp; Miter is per corner and fills
outer corners with a patch and inner corners with an arc, Spread moves the arc's bound vertices only. Neither
bears on a thin cap face or a hairline spot. `.ET Bevel`'s per-vertex width limit stays the only guard, and the
hairline spots are a PC test (the suspected place: where a hole rim meets the front cap and the offset exceeds
half the strip). Order 18: everything the guide names is in 5.2.0 without a flag except Rasterize Points.

**Patterns across the buckets (the tree).** 1 Stateless first, bake second: write-on, press, plate tiles, melt by
backward sampling, dust, growth by a fixed count are functions of the weight; drips, springs, agents and grid
advection are the bake class. 2 Volume and SDF detours stay looks with a cross-fade (Grid to Mesh returns no UVs
or attributes). 3 The per-letter weight carries every reveal at glyph resolution; an edge through a letter, a path
text per point and growth along the outline all want one per-vertex front value the engine does not write yet.
4 Mesh Bevel has no clamp anywhere; the per-vertex limit is the right shape. 5 Loops are a periodic phase with a
floor-based wrap; a clamp before the wrap breaks the period. 6 Nothing in 5.2.0 sits behind a flag; shader
repeat zones exist. 7 The guide's methods hold, its names need the source.

**The engine's Loop finding, closed form (bucket 3).** With `u = (frame - Start - delay) / Duration`, the engine
computes `FRACT(MAX(u, 0))`; a letter in its first cycle stands still while the same letter one period later
moves, so frame f and frame f + D differ and the loop jumps. Exact: `FRACT(u)` on the unclamped time (Fraction
is `x - floor(x)`, valid for negative input), `PINGPONG(u, 1)` for Ping-Pong, the clamp only for Once. The
delay becomes a phase offset; letters move before their start. If the owner wants them still, that is Hide
Before Start, not the loop (question 5). Effort S, with a headless check that frame f and f + D give the same
positions for a delayed letter.

**The one ranked list (rounds 5 and 6; replaces the table in §3f).** Value against effort; "3f" gives the old
number, "R6" marks what round 6 adds.

| # | Idea | 3f | Effort | Goes to |
|---|---|---|---|---|
| 1 | Fill Curve Group ID per letter, letter-aware weld, contour orientation (done, order 9) | 1 | S | done |
| 2 | Engine: exact loops by the closed form above (R6), retiming block, true random order by rank, follow-through; pattern selector with Width, Mirror and row parity on the Step and Offset rule (R6) | 4 | S | next engine order |
| 3 | Look attribute contract outside `et_*` or a narrower removal (order 15 already keeps `et_color`); decides the layer system's data | 2 | S | base of layers |
| 4 | Stateless preset class: the 16 of round 5, with write-on now concrete (Trim Curve End = w on the outlines before the fill), plus press exit (Origin object as collider, penetration pushed along the normal × w), dust exit (curl push of points sampled on the letter volume), plate tiles (R6); "needs bake" class adds the slime-mold trail (R6) | 3 | S to M each | preset library |
| 5 | Mesh Bevel facts in docs/03, order 13 as a PC test, Miter no fix (R6, done in this round) | new | S | done |
| 6 | Finish presets (view transform, transparent overlay, viewport compositor) plus an edge-glow option: stored mask into an Attribute node, two Color Ramps, Emission Strength, Glare Fog Glow render-only (R6) | 6 | S | v3.1 |
| 7 | One Matrix per letter: Combine Transform feeding Transform Point in place of separate chains, for flip and spin (R6) | new | S | engine |
| 8 | UI from the node group: gizmos, `is_input_used`, warnings, textbox | 8 | S to M | design track §3b |
| 9 | Plate perforation: hex or square hole grid (row pitch × √3/2, alternate rows offset by half), faces deleted on the plate grid so every remaining face stays a quad, margin to the rim, letters masked out by distance to the outline; the Boolean route (Manifold solver) only after a PC test (R6) | new | M | `.ET Plate` |
| 10 | Wires and bolts for the neon sign without a zone: parabola sag from Frame's formula between letter pivots, Points to Curves per wire, Curve to Mesh tube; bolts along the mesh by Shortest Edge Paths and Edge Paths to Curves or as a 2 to 3 generation repeat zone, strike by Trim Curve (R6) | new | M | neon sign (ledger) |
| 11 | Word morph by `use_all_curves`; growth along the letters by Shortest Edge Paths Total Cost or a fixed-count repeat zone on the outline (R6 confirms both) | 9 | M | preset library |
| 12 | Rest-position texturing and weight-driven materials; a front-cap displacement look after `.ET Text UV` with its own rest store, so UVs stay planar (R6) | 10 | M | layer system |
| 13 | Per-vertex front attribute from the Origin distance: an edge and a glow band through one letter, path text per point, growth along the outline share it (R6) | new | M | engine output |
| 14 | Studio that scales from the text | 7 | M | v3.1 |
| 15 | Levels: repeat zone of extrude-and-inset rings, copies as followers | 11 | M | Levels (owner's wish) |
| 16 | Circular and path text (Points, Factor = Fraction(index / N + t), Sample Curve, Set Spline Cyclic, Align Rotation to Vector) and surface text (Sample Nearest Surface with the face index, Sample Index) (R6) | 14 | M | layout |
| 17 | Camera move set | 13 | M | rigs |
| 18 | Audio drive by Sample Sound Frequencies | 5 | M | decision 4 |
| 19 | Measure `execution_time` in smoke before moving stages before Realize Glyphs | 12 | S, then M to L | after measuring |
| 20 | Volume looks with a cross-fade: stateless melt by sampling the letters' SDF at a backward-moved position, liquid join between words by SDF Union and Fillet (R6) | parked in 3f | M | optional looks |

Parked: the stitch look (about 40 000 vertices per letter at 0.002 m pitch; only with a thread count the user
sets, or render-only), tile build on the letter solid (needs a reweld and a bevel rebuild per frame), shader
repeat-zone looks (a compile-time measurement on the PC first), Rasterize Points (5.3 only), and the far
sections above. Not adopted: anything GPL or paid as code (the licence is decided since 2026-12-31, ledger: the whole tool is GPL-3.0-or-later from 3.0.17, so GPL sources may be used from now on).

**What to check on the PC (one test each, not orders yet).** The hairline spots of order 13 where a hole rim meets
the cap; the Volume submenu visible in 5.3 and in bpy 5.2.0 as the source says; the compile time of a shader
repeat zone with 8 constant iterations.

**Open decisions for the owner (questions 5 to 9, beside 1 to 4 in §3f).**

5. Decided by the owner (cloud chat, 2026-12-31): the periodic form, "Loop periodisch". Delayed letters move
   before their start; Hide Before Start stays the switch for a still start. Goes into the next engine order.
   The question as asked: delayed letters move before their start (the periodic form, an exact loop; recommended), or stand
   still (the hold form, which is not a loop; Hide Before Start already gives that look)?
6. Edge glow: render-only through the compositor's Glare, or also live in the viewport (then the shader band
   alone, without the glow halo)?
7. Neon wires: parabola (sag below an eighth of the span, a dozen Math nodes; recommended) or the exact catenary
   (a Newton solve, unrolled or in a zone)?
8. Target: stay on 5.2 LTS (3.12 stays outside, the checks keep bpy 5.2.0), or move to 5.3 as the local session
   reports the owner leans (next LTS 5.5, about November 2027)? The verdicts above are for 5.2; only 3.12 flips.
9. The stitch look: a thread-count setting, render-only, or dropped?

## 3h. The owner's 61 node modules, tested on a real text (2027-01-01)

**Question (owner, local chat, 01-01).** Which of the 61 node groups "FN ..." of the owner's collection
(`modules/free`, CC0, read at 6c8a183) have real added value for Easy Text? The first answer named four picks
from reading; the owner: "du hast nur ein paar Sachen rausgepickt.. so sieht auch unser Tool aktuell aus
anstatt universell zu sein".

**Method.** Every module ran in Blender 5.3.1 on the output of `ET Text Mesh` ("Easy", Depth 0.2, bevel) or on
the outlines of `.ET Text Source`: 109 cases, each computed, timed, read back and rendered (Workbench; the
shader modules in EEVEE and Cycles). No case gave an error or a node warning. Scripts, results and nine
picture sheets: `dist/collection-check/` on the PC (not in the repository). Values were set by hand once or
twice per case, so a "no" means "not as it comes".

**Criterion.** Added value = on a real text the module gives a result Easy Text cannot give today, clean, at
interactive speed (the text alone: 22 ms). A = adds, works as it comes (16). B = adds, but only after a
change in Easy Text (8). C = Easy Text has it (12). H = helper without an effect of its own
(15). D = nothing for a text tool (10).

| Module | Verdict | Evidence (case) |
|---|---|---|
| FN Ease | C | the engine has 16 curves; missing there: Quintic, Circular, Smootherstep, direction Out-In (G06) |
| FN Remap | H | value mapping inside FN Falloff and FN Stagger (F05) |
| FN Falloff | C | the engine's Distance has Linear, Sphere, Box, Noise, but only for the animation; new: Cylinder, Geometry (G01) |
| FN Select | C | Every Nth, Range, Random exist twice (layer rules, the engine's Selector); new: Normal (K03, N02) and Box (G03, R07) |
| FN Stagger | C | the engine's Timing; driven by `et_char_index` it steps the letters the same way (R10, G05) |
| FN Noise | H | field source for FN Displace (K06) |
| FN Curl Noise | B | swirl offset, only on a dense mesh (G04) |
| FN Align Rotation | B | instances turn to a point (F01, cones); letters would have to be rigid parts; not tested on letters |
| FN Bounds | H | bounds and relative position (F03, A04, O05) |
| FN Coordinates | H | cylinder and sphere conversion; the wrap did not show with my set-up (F02): not judged |
| FN Index | C | Easy Text writes letter, word and line index (F06, R09) |
| FN Random Transform | B | random offset, turn, size per instance (F04); the engine has no random amount per letter; letters as rigid parts needed |
| FN Transfer | H | nearest and raycast transfer (F05) |
| FN Curve Offset | C | clean at +0.04 (C01), crosses itself and fills wrongly at ±0.15 (C02, C03); the baked offset of Levels is exact |
| FN Curve Resample | A | Trim draws the outlines on (C04, R12); Easy Text has no write-on of outlines |
| FN Loft | D | pairs splines in order, one spline per letter only (C06, C07) |
| FN Revolve | D | turns the first curve (C05) |
| FN Curve to Mesh | A | outlines as tubes or bands: wire and neon text (K01, K02, R12; 0.6 ms) |
| FN Displace | B | no effect on the text as it comes (K04); works on a dense mesh (K05, K06) |
| FN Extrude | C | Depth, Layers and Levels cover it; the inset is uneven on the n-gon fronts (K03, G02) |
| FN Mirror | D | a reflection copy (K07); Blender's Mirror modifier after the text does it |
| FN Boolean | A | cuts the text (W01 54 ms, Bisect W02 94 ms); a text cut out of or sunk into a plate works (X01 117 ms, X02 72 ms; rough shading at the y) |
| FN Fracture | D | face shards with fans, no solid pieces (W03) |
| FN Primitive | C | the plate is a rounded box already; capsule, ring, torus, tube would be new plate shapes (W09, W10) |
| FN Remesh | H | Voxel is dense but drops UV and material (R07); Subdivide keeps them and fans the caps (R08); Subdivision Surface destroys the letters in 7.4 s (W06) |
| FN UV | C | Easy Text writes its own UV (W08) |
| FN Grass | A | blades on the letters, with FN Select only on top (N01, N02; 25 ms) |
| FN Rock | D | a prop; works as a scatter object (N03) |
| FN Terrain | D | a ground to project onto (N04) |
| FN Tree | D | a prop (N05) |
| FN Array | A | Linear, Radial, Grid of the whole text (O06 to O08); Curve mode needs the axis adapter (O09, R06) |
| FN Curve Deform | B | text along a curve: mirrored as it comes (O16, O17), right with Twist 180° or a stood-up text (R03, R05); the caps need a dense fill |
| FN Deform | B | Twist, Taper, Stretch work on the whole text (O02 to O04) and by letter mask (R11), in the text's space, not the letter's; Bend gave nothing usable in nine tries (O01, R01, R02) |
| FN Project | A | the text lies on a wavy surface and keeps its thickness (O15, N04); To Sphere flattens the depth (O14) |
| FN Scatter | A | objects on faces, Random and Poisson, and along outlines (O10 to O12, N03, C08) |
| FN Smooth | B | clay letters, only after Voxel (O13, 69 ms) |
| FN Spring | C | the engine has Spring and Bounce without a simulation zone; no lag showed with my set-up (S01): not judged |
| FN Wave | B | rings on a plate (S02); on letters only with a dense fill |
| FN Particles | A | points leave the letters, fall and bounce (S03, S04); a simulation zone, so it plays from the first frame only |
| FN Collide | H | the floor for FN Particles (S04) |
| FN Velocity | H | speed of moving points, exact (S05) |
| FN Freeze | H | holds a state from a frame on (S07) |
| FN Accumulate | H | a mask that stays where something passed (S06) |
| FN Rope | A | a sign on two ropes, a cable (A01, R12) |
| FN Pipe | A | outlines as pipes with flanges (A02) |
| FN Fence | A | posts and a rail along the outlines (A03); a look, minor |
| FN Floor | D | a prop: planks as a back wall (A04) |
| FN Wall | D | a prop (A05) |
| FN Stairs | D | a prop (A06) |
| FN Shader Mapping | H | turn, polar, tile for the patterns (H01, H02) |
| FN Shader Pattern | A | stripes, dots, bricks on the letters, the same in EEVEE and Cycles (H01, H06, H07) |
| FN Shader Mask | C | layers have Gradient; new: Radial, Box, Ring (H03, H05) |
| FN Shader Noise | A | cells and fractal as colour (H08); minor |
| FN Shader Color Adjust | H | hue and contrast of another module (H09) |
| FN Shader Posterize | H | steps (H10) |
| FN Shader Random | C | layers have Random Hue in both engines; the Island source here is grey in EEVEE (H11) |
| FN Shader Rim | A | rim light as emission, both engines (H12) |
| FN Shader Edge Wear | A | worn edges in Cycles, nothing in EEVEE (H13) |
| FN Shader Pixelate | H | a pixel raster for another module (H14) |
| FN Shader Halftone | A | a gradient as dot raster, both engines (H15) |
| FN Shader Remap | H | steps and easing of a gradient (H04) |

**What the test shows beyond the single verdicts.**

1. Nothing fails technically: every module computes on Easy Text's mesh and takes a field as mask. With `Keep
   Helper Attributes` the mesh carries letter, word and line index and the pivot (R09), and a module driven by
   `et_char_index` acts letter by letter (R10, R11). What is missing is a place in Easy Text to put an operator.
2. Three gaps in Easy Text decide every B. Fill: the caps are n-gons or triangles with long edges, so nothing
   bends or displaces them (K04), and FN Remesh is no cure (see its row); Easy Text needs a dense even fill of
   its own. Axes: the modules assume Z up, a text lies in XY with its depth in Z (Curve Deform mirrored, Array
   on a curve edge-on). Letter space: deformers work in the bounds of the whole text; per letter they need the
   letter's own frame.
3. Easy Text today, measured on `ET Text Mesh`: 268 inputs, 171 of them in fixed slots (8 layers × 17, 5
   levels × 7). "Which letters" is answered twice with different inputs (7 per layer; Selector and Distance, 10,
   in the animation). Easing, stagger and falloff exist only inside the animation, which can move, rotate and
   scale letters and nothing else. That is the "picked together" the owner means.
4. Direction (the local session's, put to the cloud as order 25): one selection that layers, levels, the
   animation and effects share, and one effect stage after the mesh (operator × selection × strength, the
   strength optionally from the engine's timing), so the 16 A and the 8 B are operators to plug in, not 24
   features to build one by one.

## 3i. One selection, one effect stage (order 25, 2027-01-01)

**Built** on `claude/cloud-effect-stage` (order 25 as a prototype, order 26 as the product shape; nothing merged
before the owner has seen it). The checks are `verify` (four grid cases), `proto_check` (a CI step: selection,
the grid acceptance of order 26, the effects) and `addon_check` (the Effects panel's operators). Numbers below
are from bpy 5.3.1 in the container.

**(a) Selection: `.ET Select`** (139 nodes, 16 inputs, outputs `Weight` 0..1 and `Selected`). It answers "which
letters" once, as a field any caller evaluates on its own geometry: Basis (Letters, Words, Lines), Rule (Every
Element; Every Nth with N and Shift; Range with Start, End and a Shape: Square, Ramp Up, Ramp Down, Triangle,
Round, Smooth; Random with Share and Seed), Falloff by distance from an Origin object (None, Linear, Sphere,
Box, Noise; Radius, Feather), Face Side (All, Caps, Front, Back, Sides, Bevel) and Invert, multiplied into one
weight. It reads only the letter data the mesh carries (c), so layers, levels, the animation and the effects
can share it; today the layers ask with 7 inputs each and the animation with 10 (§3h point 3).

**(b) Effect: `ET Effect`** (123 nodes, 28 inputs), since order 26 **a modifier of its own** after the text
(way B) instead of slots inside `ET Text Mesh` (way A): any number of effects, in any order, on the object's
modifier stack; mute, reorder and remove are Blender's own; not one input more in the text's panel. The
sidebar's panel **Effects** adds one after the last, moves it (never before the text), removes it and draws its
inputs from the group interface (`extension/easy_text/effects.py`). Why B: the owner's criticism was the fixed
slots (171 of 268 inputs), and what B needs the text gives anyway (c): the letter data on its output and a
pivot that moved with its letter. Cost: a modifier after the text; the levels' probe rides through untouched,
because only the mesh meets the operator and instances, curves and points pass by. Inputs: Effect menu (None,
Deform, Displace, Scatter, Custom), Strength, **Follow Animation** (× how far the letter has arrived, 1 −
`et_weight`, so the effect appears with its letter, same stagger and easing; a text without animation counts
as arrived: §4 item 18), the operator's own parameters (Deform Mode, Axis, Letter Frame, Amount, Scale, Seed,
Object, Source) and the 15 selection inputs. **Object** (order 27 b): a modifier cannot take a geometry, so the
Scatter effect places an object of the owner's: Object Info, Relative, As Instance, moved back by its location,
so the object's rotation and scale towards the text are kept and its origin is what lands on the surface;
empty, Source (as a node) or the small sphere. The sidebar shows Object for Scatter and Custom and never Source
(`effects.shown`). What FN Scatter offers that the wrapper fixes: On (Faces, Edges, Volume: Faces), Method
(Random, Poisson with Distance Min: Random), Align to Normal (on), Random Rotation (the module's default, a
spin of up to 180° about the instance's Z), Scale Min/Max (both = Scale, no size variation), Realize (on, so
a later effect sees a mesh) and the Points, Normal, Rotation and Scale outputs. Recommendation, the owner's
call (§4 item 22): show **Align to Normal**, a **Size Variation** (0..1: Scale Min = Scale × (1 − it)) and a
**Spin** (the random rotation about Z in degrees) in that order; leave On, Method, Distance Min and Realize
fixed (Poisson trades density for spacing and costs more, Edges and Volume are other effects). Every operator is a closure (Blender 5.3, docs/03 "Open-ended stack") of
one signature, the **operator contract**:

    Geometry, Weight (0..1 per element), Strength, Amount, Scale, Seed, Source  ->  Geometry

One Menu Switch of type Closure picks the operator, one Evaluate Closure runs it. The per-element strength is
Strength × Weight (× how far the letter has arrived, with Follow Animation). **The operators are the owner's modules**
(`assets/modules/`, CC0), appended from their files unchanged and **without their asset mark** (order 26 b:
`modules.ensure` clears it on the copy, Easy Text's asset browser stays as it is, the files in `assets/modules/`
stay untouched) and each wrapped in a closure zone of 8 to 12 nodes: FN Deform (per letter in the letter's frame, see c), FN Displace (noise along
the normal) and FN Scatter (Source or a small sphere on the selected faces, Amount per area). Custom takes a
closure linked from outside (node users; the modifier panel cannot set one and hides the socket, docs/03).
**What a module needs to be an operator**: a geometry input and output, a boolean Selection field (gets Weight > 0) and one float that
scales its effect (FN Deform's Mask, FN Displace's Mask and Strength, FN Scatter's Density Factor: gets
Strength × Weight). Its other inputs are its own parameters, set in the wrapper or read from the stage's
inputs. Of §3h, FN Smooth, FN Wave, FN Curl Noise, FN Random Transform, FN Project and FN Array have that
shape as they come; FN Curve Deform needs the axis turn of (c).

**(c) What Easy Text hands out.**
- *Letter data, the fixed contract, on the text's output by default* (order 26): per point `et_char_index`,
  `et_letter_index`, `et_word_index`, `et_line_index` (int), `et_pivot` (vector: the letter's own origin, where
  the letter is now; `.ET Animation` moves it with the letter), `et_weight` (0..1, how far the letter still is
  from its rest pose: 1 before an In starts, 0 at rest, 1 after an Out; absent without Animate); per face `et_face_group` (0 side, 1 front, 2 back, 3 bevel, 4 plate, 5 level),
  `et_layer`, `et_color`. Only the helpers of the mesh build (`et_u`, `et_loop_len`, `et_bevel_limit`) leave
  with the output unless Keep Helper Attributes holds them; the export copy (sidebar, Export) strips every
  `et_*` but `et_color`, which ET Tint reads.
- *Fill Mode Grid* (order 26 a; `.ET Solid` cuts, `.ET Dense Caps` with `.ET Dense Fill` fills, 286 nodes;
  input `Grid Cells`, default 48): the flat cap behind the bevel as even small quads with a ring of short
  triangles to its edge, whatever the Bevel Width. Cell = line height / Grid Cells alone, capped by 200,000
  cells for the whole text (`MAX_CELLS`, said in the input's description; at 200 cells a 30-letter line hits
  it). How: `.ET Solid` subdivides the outline to the cell for Grid only and keeps its cut points out of each
  convex corner's reach (Bevel Width × |tan(turn / 2)| × 1.05, limited by `et_bevel_limit`), because Mesh
  Bevel does not clamp and folds the cap's edge back over a point inside that reach (the E's counters were
  covered at Bevel Width 0.03); the dense fill runs after the bevel on the front and the back cap it leaves
  (per level too); a cell stays when five samples (corners and centre) lie on the cap and half a cell from its
  edge (the edge midpoints added no coverage: order 27); lone grid points inside strips too narrow for a cell go into Fill Curve as one-point
  curves, so those strips get short triangles with points inside instead of long diagonals; the ring is
  lifted to the cap's plane (Fill Curve writes z = 0) and the cap's extent comes from the positions (Bound Box
  on curves adds the point radius). Numbers (bpy 5.3.1; front faces / quads / longest edge in cells / share of
  the cap's area in faces with an edge over 2.5 cells; the order's measurement on the PC in brackets):

  | Case | fd7f170 (PC) | order 26 |
  | --- | --- | --- |
  | "Easy Text", Grid 48, no bevel | 3164 / 847 / 3.3 / 2 % | 3542 / 985 / 2.6 / 0.7 % |
  | same, Bevel Width 0.01 (default) | 1318 / 30 / 4.2 / 85 % | 2996 / 521 / 2.3 / 0.0 % |
  | same, Bevel Width 0.03 | 678 / 0 / 5.3 / 76 % | 1980 / 30 / 3.3 / 1.2 % |
  | 30 letters, Grid 48, Bevel Width 0.01 | 2653 / 0 / 2.7 / 1 % (cell 18 per height) | 11697 / 1914 / 2.6 / 0.0 % (cell 48) |
  | "Easy Text", Grid 96, Bevel Width 0.01 | 2668 / 524 / 5.8 / 42 % (cell 71 per height) | 9221 / 4114 / 3.3 / 0.1 % (cell 96) |
  | 30 letters, Grid 200, Bevel Width 0.01 | — | cap of 200,000 cells binds: 42219 / 20027 / 8.5 / 25 %, 4.8 s |

  Evaluation 0.2 to 1.2 s at 48 cells. `proto_check` prints the three acceptance cases of the order (at most
  10 % long-face area; FN Displace moves vertices inside every letter) and `verify` passes grid, grid with
  bevel, holes and touching letters (manifold, no doubles, no cutting bevel, no empty slot). Limits: at Bevel
  Width 0.03 the built-in font's strokes hold few whole cells (30 quads), so the cap is mostly short triangles
  with interior points; the ring stays triangles (quads there would need a quad remesh, which Geometry Nodes
  lacks).
  **Speed (order 27 a).** The PC measured "Easy Text" at 8 ms with N-gons and 90 ms with Grid (Blender 5.3.1,
  window, the modifier's `execution_time`). The stage times in the container (bpy 5.3.1, least of seven) said
  where: the bevel stage cost 29 ms with N-gons and 115 ms with Grid, the dense caps 114 ms. The bevel: Mesh
  Bevel's cost grows with the square of a bevelled face's corner count (docs/03, order 27 item 11), and the cut
  makes a letter's cap a 100..300-gon. Fix: `.ET Solid` fills the Grid cap with triangles before the bevel
  (`.ET Dense Caps` rebuilds it anyway): bevel stage 31 ms, the same as N-gons. The dense caps: only the front
  cap is filled, the back cap is the front cap moved down and turned over (both insets are alike); five samples
  per cell instead of nine (the edge-midpoint pass was a third of the Proximity reads); one Sample Nearest per
  vertex for the letter data instead of eight Sample Nearest Surface; one weld in `.ET Dense Caps` instead of
  three: 51 ms. Container totals, "Easy Text" Grid 48 Bevel Width 0.01: 264 ms → 142 ms, N-gons 76..98 ms
  (the container's noise); the outline stage (String to Curves, 30 ms here, 3 on the PC) is the same in both
  modes. The PC's numbers after the rebuild stand in docs/10 under order 27 (Grid 90 → 57 ms, N-gons with
  bevel 32 ms: the order's "8 ms with N-gons" was a time without the bevel). What is left for Grid over N-gons
  is the size: 14,500 faces against 3,500 through UV, Finish and the weld, and the cut itself (+9 ms here).
- *Axes*: text space is X along the line, Y up, Z the depth, as Blender's text object has it. A module's Z-up is
  a choice of its Axis menu: the stage exposes FN Deform's Axis with default Y, so Twist turns about the
  letter's upright. Displacement along the normal and a scatter on faces have no axis. A module with a fixed Z
  (FN Curve Deform, FN Array on a curve) gets a wrapper that turns the text into Z-up and back (not built).
- *Letter frame*: `et_pivot`. The Deform wrapper moves every letter so its pivot sits at the origin, runs FN
  Deform with Pivot "Origin" and moves it back: identical letters deform identically (the two l of "ll" agree
  to 4 decimals), Strength 0.5 gives half the move, an unselected letter does not move. Letter Frame off
  deforms the whole text about its centre, as the module does on its own.

**Old files keep their look.** Fill Mode stays N-gons by default and Grid Cells matters for Grid only; an
effect is a separate asset a text gets only when the panel or the user adds one; the update check passes for
the old versions. **Input count**: `ET Text Mesh` 274 (Grid Cells; order 26 adds none). **Shipping**: the
build appends FN Deform, FN Displace and FN Scatter from `FN-Operatoren.blend` and `FN-Mesh-Kurve.blend` into
`easytext_v3.blend`, unmarked; the zip carries that one file as today and none of the ten module files, which
stay the source of truth in `assets/modules/`.

**Of §4 items 12 to 18**: 12, 13, 15, 16 and 18 are settled by order 26 (see there); 14 is superseded by the
grid of order 26 a; 17 waits until the owner has tried the effects.

## 3j. The core before more features: compute once, one stack, text from data (2027-01-01)

**The owner's ask (local chat, 01-01):** a clean concept before anything else is built. Shared maths and shared
data computed once; what has been collected; what is a single effect and what a group; what combines into one
system; how to improve each; what else to build; what professionals need; whether four lines are enough and
whether the opening of a cinema film could be made with it. Measured in Blender 5.3.1 on the PC with add-on
3.0.27; scripts, research reports and their comparison are in `docs/reference/research-round7/`. Times are
medians; the long cases move by about 10 ms between runs.

### (a) What was measured

**Structure.** 23 node groups, 2,495 nodes. One text with all groups unfolded: **9,087 nodes**, 274 inputs.
6,962 of them (77 %) are five copies of the chain Outline Clean, Solid, Bevel, Caps, UV, Finish, one per
level; the text itself is the sixth copy. 585 nodes (23 %) repeat maths that exists elsewhere: a 286-node part
twice in `.ET Outline Clean`, the easing four times (61 nodes each) in `.ET Animation`, the letter rule (27)
and the colour mix (10) eight times each in `.ET Layers`, the falloffs once in `.ET Animation` and once in
`.ET Select`, bounds maths in `.ET Plate` and `ET Light Rig`. "Which letters" is answered in four places:
layers, animation, `.ET Select`, the FN modules. (Checked in order 28: the "easing four times" is one 61-node
argument read by four Float Curve nodes, which the inventory counts once per reader; the true repeats were the
falloff, the selector shape, the letter rule and the colour mix, about 300 nodes. After the library the
inventory reports 454 loose repeats, 286 × 2 of them the Outline Clean part; the rest is same-typed maths on
different inputs, not copies. Answer to order 28 in docs/10.)

Corrected 2027-01-01, after the first piece of the library was built: the easing is no repeat. What the
inventory saw as four equal graphs are four Float Curve nodes fed by one argument; it does not read curve
points and counted the nodes before them four times, so the 585 is too high by that part. Built: one
`.ET Falloff` for `.ET Animation` (240 to 212 own nodes) and `.ET Select` (83 to 55), results equal.

**Time of one text** ("Easy Text", 8 letters; a credits block of 132 letters in 12 lines with 22 different
glyphs):

| Case | 8 letters | 132 letters |
|---|---|---|
| as created, no bevel | 7 ms | 29 ms |
| bevel on | 29 ms | 172 to 184 ms |
| bevel, Fill Mode Grid | 85 ms | 805 ms |
| bevel, plate or three layers | 30 ms | 180 ms |
| bevel, one level / three levels | 30 / 33 ms | 203 to 237 / 233 to 238 ms |
| three levels, no bevel | 7 ms | 33 ms |
| bevel, **nothing animated, the frame changes** | 30 ms | 175 to 191 ms |
| bevel, Reveal playing, per frame | 30 ms | 177 to 188 ms |

Stage by stage for the 132 letters with the bevel: source 2 ms, Outline Clean 40, Solid 22, **Bevel 106 to
116**, caps and UV 8, Finish 3; levels, plate and layers switched off: 0, inside the noise. Without the bevel
the Solid stage is nearly the whole cost (23 of 29 ms).

**How Blender evaluates** (test trees with 490,000 points, a real font for the glyph rows):

| Question | Measured | Rule |
|---|---|---|
| A field read by two nodes | 8.3 ms read once; 16.6 wired into two; 16.4 built twice; 17.5 as a group used twice | every reader computes the field again; a shared wire or a group saves nothing |
| The field kept once | 8.8 ms with Capture Attribute; 8.7 stored and read by name | keep it once, read the kept value |
| A geometry read by six nodes | 55 ms built once; 101 to 106 built six times; 120 in a Repeat zone of six different rounds | built once per output; copies and loops pay per copy |
| Switch with a plain on or off | 1.2 against 124 ms (geometry), 5.2 against 14.4 (field) | the unused side is skipped |
| Switch with a condition per point | 12.1 against 4.8 ms | both sides are computed |
| The frame changes, the heavy part does not depend on it | 55 to 61 ms per frame; 0.1 ms behind a Bake node (still, packed) or read from a kept mesh; the move behind it still plays | nothing is kept between frames unless it is baked |
| 132 letters, 22 glyphs: fill and extrude | 33 ms every letter; 1.8 ms each glyph once | equal instances are processed once (18 times faster) |
| the same with a subdivision | 248 against 25 ms; 1,320 letters: 2,661 against 84 ms | 10 to 32 times |
| 1,320 letters moving per frame | 2,686 ms realized first; 83 ms realized last; 8 ms left as instances | move instances, not points |
| Pair kerning | "AV" sits where "AA" sits (Arial has the pair) | String to Curves applies none |
| Export of a text with bevel, a level and Bounce, 12 frames | USD: mesh, 4 materials, UV, all `et_*` attributes, motion. Alembic: mesh, UV, motion; no materials or attributes. glTF: materials, UV, triangles; no motion | USD is the exchange format |

### (b) What this says about "the same groups again and again make it slow"

The copies are there, but they are not where the time goes: a switched-off copy costs nothing, and a group
used twice costs what two hand-built copies cost. The time goes to four things.

1. Every letter is built on its own, although a text has few different glyphs (22 of 132).
2. The whole text is rebuilt on every frame, also when nothing moves; the animation moves the finished mesh
   (it sits behind `.ET Mesh Generation`).
3. The bevel is 60 % of a bevelled text; Fill Mode Grid costs four times the rest.
4. A field is computed again by every node that reads it.

The copies cost elsewhere: 274 inputs, four answers to "which letters", every fix six times, 17 minutes for
the build and check chain.

### (c) The core: five parts

| # | Part | What it is | What it replaces | Check |
|---|---|---|---|---|
| C1 | Letter table | one record per letter, made once behind the layout and carried on the instances: index and count, line, word, index in line and word, glyph, box, pivot, random, position 0..1 | the `et_*` attributes written per point on the finished mesh (44,104 values for 132 letters; 626 Store and 431 read nodes in one text) | 132 values; every "which letters" reads the same record |
| C2 | Glyph cache | Outline Clean, Solid, Bevel, caps and the local UV run on the instances of String to Curves; realized last | every letter through the whole chain | 132 letters with bevel under 40 ms (172 to 184 now); 1,320 letters workable; the regression set shows the same picture |
| C3 | Still and moving apart | the animation moves the instances before they are realized; a Bake node behind the build as "Freeze for playback" | the animation on the finished mesh, the rebuild per frame | a frame costs the move only; 0.1 ms measured on the test tree with a bake |
| C4 | Function library | easing, falloff, bounds, remap and colour mix as shared groups, built once in `src/easytext_build` | 585 repeated nodes | same results, one behaviour, a shorter build; no gain in evaluation time (measured) |
| C5 | One stack, three hooks | every change to a text is an entry: what (operator), where (`.ET Select`), when (timing), how much. An entry sits on the outline, on the letters or on the mesh | five systems with their own inputs: layers 8 × 16, levels 5 × 7, animation 38, plate, effects | a new effect is an entry, not a feature; a preset is a saved stack |

To be proven in the C2 prototype, because it differs between two equal letters today: Fill Rule Even-Odd
across overlapping letters and Join Letters (both need the outlines of the whole text and keep a per-text
path), the overflow scaling of the text box, UV normalised to the text and the material per letter (both cheap
fields behind the realize).

The three hooks. **Outline** (curves, before the solid): levels, plate, neon tube, rope, pipe, fence, cut-outs.
**Letters** (instances, behind the build): move, rotate, scale, reveal, stagger, text on a curve, per word and
line. **Mesh** (points, behind the realize): deform, displace, wave, scatter, dissolve, material layers. The
shape is the one Cinema 4D's Fields and Cavalry's Behaviours use: a unit with an index, a weight 0..1, an
operator, an ordered stack with named blend modes (round 7, bucket 4). Open, to be answered by a prototype:
each entry as a modifier of its own (as `ET Effect` today: any number, the panel lists them, and the text
modifier splits into outline and solid) or slots inside one tree (as layers and levels today).

### (d) What we have, and where each thing belongs

Inventory: 23 node groups; 25 presets (21 motion, 2 number, Headline, Sign); 7 layer and 4 level presets; 35
materials in 6 groups; 3 effects; 10 module files with the owner's 61 modules, 13 of which add as they come
and 8 after a change (§3h); two recreation guides checked in §3f and §3g; seven research rounds.

The rule: it is **core** when every text needs it or other parts read it. It is a **stack entry** when a text
works without it; the hook follows from what it needs (outline, letters, points). A **preset** is a saved
stack, never a feature of its own.

| Where | In Easy Text today | From the collection (§3h) | Asked for outside (round 7) |
|---|---|---|---|
| Source and layout | four line fields, text box, number text | | text from a table, any number of lines, columns, pair kerning, word wrap, text on a curve |
| Outline hook | levels, plate, Join Letters | Curve Resample, Curve to Mesh (neon), Rope, Pipe, Fence | write-on, cut out of a plate |
| Letters hook | animation: move, rotate, scale, reveal, bounce | Random Transform, Align Rotation, Array | word and line units, stretch, glitch steps |
| Mesh hook | Deform, Displace, Scatter, layers | Curl Noise, Wave, Smooth, Curve Deform, Boolean, Project, Grass, Particles | dissolve, melt, shatter, inflate (need a bake path), reaction to an object |
| Look | 35 materials, layer and level presets | Shader Pattern, Shader Noise | bevel with preview and render quality, a saved brand kit |

### (e) Better, system by system

| System | Finding | Change |
|---|---|---|
| Outline Clean | 481 nodes, a 286-node part twice; 40 ms of 172 with the bevel, 1 ms without | the part once; per glyph (C2) |
| Solid | 22 ms; nearly the whole cost without a bevel | per glyph |
| Bevel | 106 to 116 ms, 60 % | per glyph; Segments for the viewport and for the render apart |
| Fill Mode Grid | 805 ms for 132 letters | per glyph; order 27 measures its stages |
| Levels | five copies, 6,962 nodes; 30 to 60 ms more per text | entries on the outline hook; a loop costs what copies cost, the gain is size, not time |
| Layers | letter rule and colour mix eight times | `.ET Select` (§4 item 17) and the library |
| Animation | moves the finished mesh; one fixed set of inputs; the easing four times | on the instances; several entries; letter, word and line as units (String to Curves gives Line and Word) |
| Plate | own bounds maths | reads the letter table |
| Effects | mesh hook only | outline and letters hooks; an object input (order 27) |
| Panel | 274 inputs | lists the stack's entries |

### (f) What professionals need, and the opening of a film

Four lines are enough for a title card and not for credits. The limit is the panel: the first field takes any
number of lines already (12 measured). What stops a long text today is the time: 172 ms per change for 132
letters with a bevel, and the same again on every frame. (3.0.32: the sidebar takes any number of lines in one
box, `extension/easy_text/lines.py`.)

| Step of a title designer | With Easy Text 3.0.27 | Missing |
|---|---|---|
| Look and style frames | presets, 35 materials, levels, layers | |
| Main title card in 3D with look and motion | works; this is what the tool does | pair kerning ("AV"), tracking per range |
| 15 to 30 opening credit cards in one style, timed to the cut | each card its own text, by hand | cards from a table, one style for all, a time per card (EDL or OTIO) |
| Type to the standard of print | Character, Word and Line Spacing for the whole text | kerning from the font, small caps and tabular figures (OpenType), role and name in two columns, variable axes, a font preview |
| Placing against the picture | Fit Camera | a title-safe guide with the margin set by the user |
| Late changes of names and order | retyped per text | the table as the source: a change reaches every card |
| Versions: textless, languages | by hand | one source, several versions, a batch render |
| Delivery | Blender renders sequences with alpha; USD carries mesh, materials, UV, attributes and motion (tested) | a batch per card |
| End roll | not realistic: thousands of letters, rebuilt per frame | C2 and C3 first; speed in whole pixels per frame |

So: the main title yes, the opening as a whole not yet. The missing half is data, type and versions, not more
effects. Libraries the research names for it (none is installed; each needs the owner's yes): fontTools (MIT)
for kerning pairs and variable axes, uharfbuzz (Apache-2.0) for OpenType features, OpenTimelineIO (Apache-2.0)
and pysubs2 (MIT) for the timing.

### (g) Order of work

1. **C1 and C2**, local session, inside today's interface so that old files update: letter table, glyph cache.
2. **C3**: the animation on the instances; Freeze as an option.
3. **C4** and the one selection (§4 item 17): cloud session in parallel, in other files (animation, select,
   layers, plate). Order 28.
4. **C5** as a prototype by the cloud, then the owner's decision on its form.
5. **Text from data**: any number of lines, cards from a table, kerning.
6. Then features, each as a stack entry; text on a curve and word and line units first (named most often in
   round 7).

**Not verified:** guild rules for the size and time of credits, the DCP and IMF pages, sales figures of text
add-ons (pages refused), the cost of one Store Named Attribute, whether the GPL node packs named in bucket 5
can replace own maths, ProRes output from Blender 5.3.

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
12. (from order 25) Which modules ship inside Easy Text: settled 2027-01-01 (local session, order 26 d): only
    the operators the stage uses (three today, appended at build); the collection is its own product.
13. (from order 25) The appended FN groups and the asset browser: settled 2027-01-01 (local session, order 26
    b): the copies in the build file lose their asset mark, Easy Text's asset browser stays as it is, the files
    in `assets/modules/` stay untouched, `CREDITS.md` keeps the origin. Done in order 26.
14. (from order 25) Grid fill defaults: superseded by order 26 a. The floor of 300 cells across the text is
    gone; the cell follows Grid Cells (default 48) and the line height alone, with a cap of 200,000 cells for
    the whole text; the ring of triangles stays (§3i c).
15. (from order 25) Effect slots in the panel: settled 2027-01-01 (order 26 c): no slots. Every effect is its
    own modifier `ET Effect` after the text; the sidebar's Effects panel lists them.
16. (from order 25) Custom operator: settled 2027-01-01 (local session, order 26 d): the closure input stays,
    hidden from the modifier panel, wired in the node editor.
17. (from order 25) Replace the layers' and the animation's own "which letters" inputs by `.ET Select` in one
    rebuild (8 × 7 + 10 inputs out, 8 × 15 in; the double answer gone)? Recommendation: yes, as an order after
    the owner has tried the effects (order 26 d); the count grows by about 70 and the panel loses a
    contradiction.
18. (from order 25) Strength from the engine's timing: done in order 26 as **Follow Animation** on `ET Effect`
    (× 1 − `et_weight`, which stays on the text's output; no `et_progress` needed, the effect runs after the
    text).
19. (from §3j) The core before new features: letter table and glyph cache (C1, C2), the animation on the
    instances (C3), the function library (C4), in that order, inside today's interface? Recommendation: yes.
    It is what makes long texts, credit cards and every later effect possible; 132 letters with a bevel take
    172 to 184 ms per change today and the same on every frame. Settled 2027-01-01: yes ("Ja, anfangen"). C2 is built in 3.0.29 (132 letters with bevel: 181 to 53 ms;
    docs/09); open: the levels on the cache, C1 as its own stage, C3.
20. (from §3j) The professional track aims at the main title and the opening credit cards (text from a table,
    kerning, versions); the end roll comes later, if at all? Recommendation: yes; end rolls are made in 2D
    tools and need whole-pixel speeds, the 3D title and its cards are where a 3D text tool is used.
21. (from §3j) The form of the stack (C5): an entry as a modifier of its own or slots inside one tree. Open
    until the cloud's prototype (order 28 d); the owner decides on its result.
22. (order 27 b; item 19 in the cloud's answer in docs/10) Which of FN Scatter's hidden inputs the Scatter
    effect shows: the cloud session recommends Align to Normal, Size Variation and Spin (§3i b); the owner
    decides after the look at 3.0.27.
23. (from order 28 d, the prototype `tools/stack_form.py`, bpy 5.3.1) Recommendation for item 21: an entry as a
    modifier of its own (way B, as the effect stage of order 26 already is), and the product split into three
    stage modifiers (Text Source, Build, Finish) so that the outline hook is open too; until that split, outline
    entries stay slots inside `ET Text Mesh` as the levels and the plate are today. Reason: the time is the same
    (three modifiers 6.8 ms against one tree 7.1 ms for 20 letters, 200 against 206 ms for 300), nothing named
    is lost between modifiers (instances, their attributes and the curves cross; only unnamed captured fields
    die at a modifier's output), any group becomes an entry without a rebuild of the product, and a foreign
    modifier in the stack passes the instances through. Costs: no cache per modifier (a change at the end runs
    the whole stack again, as in one tree), the order of the modifiers must be guarded by the add-on, Apply in
    the middle breaks the chain, the control-panel form (values shared through the panel tree) needs its own
    answer, and `update_groups` carries several modifiers per object. Owner decides; the plan in docs/10
    order 28 (d).
