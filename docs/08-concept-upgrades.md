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
| P1 | Edge profile presets | Chamfer, round, cove, step, double step, plus "from curve object" | New `.ET Profile`: preset curves built in nodes, Menu Switch into Mesh Bevel **Profile**; UV band V follows the profile's arc length | M |
| P2 | Profile editor in the sidebar | Draw any edge profile by hand, like the Bevel modifier's widget | Hidden helper object with a Bevel modifier (`profile_type` CUSTOM) as host for `template_curveprofile`; "Apply" samples the curve into a poly curve read by Object Info | M |
| P3 | Separate front and back bevel | Rich front edge, small or no back edge | Boundary selection split by position Z; two Mesh Bevel nodes; face groups and UV adapted | M |
| V1 | "Make Variant" button | One click: independent second text next to the original, same node group | Add-on: `object.copy()` (inputs stay independent), "Variants" collection, placed beside via bounds | S |
| V2 | Variations generator | A grid of N variants with font, size, depth, bevel, preset, materials varied, reproducible by seed | Add-on operator with redo panel: count, columns, seed, per-parameter ranges; `random.Random(seed)` | M |

Dropped: stacked rim layers (overlaps the layer system, true outline offset is hard), contact sheet and variant
manager (after V2), array copies inside one object (an effect, later).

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
| v3.2 Motion and flow | animation and data | M2–M5, A1–A3, A5 | turns fixed presets into a system, closes the gap to MoText and After Effects |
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

## 4. Decisions for the owner

1. Layer system with a fixed maximum of 8 layers in the nodes (more needs 5.3 lists, which 5.2 LTS lacks): OK?
2. OpenType shaping as a baked pipeline (the add-on writes the curves; changing the text re-bakes): acceptable
   for complex scripts, or skip F5?
3. Variable fonts: needed in v3.3 or later?
4. Google Fonts download inside Blender (network permission, API key): wanted or not?
5. Release order as above, v3.1 Look first?
