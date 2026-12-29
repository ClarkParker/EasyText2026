# Bucket 2: text reveals and transitions

Scope: effects that bring text in, take it out or turn it into something else, in Geometry Nodes (4.2 to 5.2), as presets of Easy Text (guide 1.7 to 1.13, 5.1 to 5.7, 6.1 to 6.9).
Node facts were checked in the Blender source at tag `v5.2.0` (`/home/user/blender/blender`); "G/" below means `source/blender/nodes/geometry/nodes/`. "Snippet" means only the search result text was seen, not the page.

## Source facts that shape the presets (checked, v5.2.0)

- String to Curves outputs Curve Instances, Remainder, Line, Word, Pivot Point; inputs include Pivot Point mode (Midpoint, four corners, two centres) (`G/node_geo_string_to_curves.cc`). Line, word and per-glyph pivot need no own bookkeeping.
- Trim Curve: Start and End (factor or length) are fields evaluated per curve, plus a Selection (`G/node_geo_curve_trim.cc`). A per-letter weight can drive the trim directly after Realize Instances if it is stored on the curves.
- Shortest Edge Paths has outputs Next Vertex Index and **Total Cost** (`G/node_geo_input_shortest_edge_paths.cc`). Growth can be revealed by comparing Total Cost with a threshold, with no simulation.
- Sample Curve has an "All Curves" property (`makesrna/intern/rna_nodetree.cc`, `use_all_curves`): N samples over the whole word give equal point counts for words of different length.
- Simulation zone: Delta Time output and a Skip input (`G/node_geo_simulation.cc`). Grid nodes exist: Mesh to SDF Grid, Points to SDF Grid, SDF Grid Boolean, Offset, Fillet, Grid to Mesh (`G/node_geo_*sdf*.cc`, `G/node_geo_grid_to_mesh.cc`).

How the engine hook is written below: `w` = the letter's weight 0..1 (`et_weight`, already time x selector x falloff, see docs/04). "w=1 is rest".

## Hits

1. **GeoStringAnim** - https://github.com/Sokuza/GeoStringAnim - GitHub repository, **MIT**
   - Target 4.2+ (also maps 5.x node types); nodes used (String to Curves, Map Range, Translate/Rotate/Scale Instances) exist in 5.2 (`G/`).
   - Per character `t = Progress - (Index x Phase + Random x RandomPhase)`, window remap, optional smoothstep and overshoot, drives position, rotation, scale and alpha (stored as instance attribute `gsa_alpha`). Panels: Base, Range and Phase, Easing, Transform channels. Three looks: typewriter, bounce, wave.
   - Gives: animation engine (confirms the offset x weight model; Easy Text already has more). "Random Phase" as a separate jitter term is the one small extra.
   - Effort S. **note**: subset of `.ET Animation`.

2. **Super Text** - https://johnnymograph.gumroad.com/l/Super-Text , https://blendermarket.com/products/super-text , https://blenderartists.org/t/super-text-geometry-nodes-text-animation/1492437 - product page (snippet) and forum
   - Version not stated; free lite and paid tiers, licence not stated.
   - Snippet: translate/rotate/scale, random transforms, separate In and Out switches, custom easing, stagger or radial order, multi-line with line delay, adjustable pivot, text on curve, SVG variant with falloff preview. Docs note that keyframe values have to be scaled with text length.
   - Gives: add-on UI. The text-length problem is the argument for a normalised 0..1 progress (Easy Text has "Total Frames" and "Fraction of Duration").
   - Effort S. **note**: feature checklist only.

3. **Motion Flow** (and the older Motion Animate) - https://superhivemarket.com/products/motion-flow , https://cgpiece.gumroad.com/l/motion-flow - product page (snippet; host refused the fetch)
   - 4.2+ (snippet, 4.5 named for the Text Style node); paid, licence not seen.
   - Snippet: 20+ custom nodes, 40+ motion text presets, 55+ examples; applied by dragging an asset into the viewport, then modifier panel. In 5.0 assets arrive packed and must be made local. The older Motion Animate lists 40 text presets and 17 nodes.
   - Gives: add-on/Easy Mode (size of a competitive preset library: about 40; drag-and-drop asset presets).
   - Effort M. **note**: preset names not obtainable.

4. **Text Animation Generator** - https://superhivemarket.com/products/text-animation-generator - product page (snippet; fetch refused)
   - 5.0 to 5.3 per snippet; paid.
   - 19 ready presets; typewriter styles work on a plain text object, letter presets generate a mesh object with a Geometry Nodes modifier.
   - Gives: library size benchmark (19); the split "string-only presets" vs "geometry presets".
   - Effort S. **note**.

5. **Blender Artists: String to Curve and Trim Curve** - https://blenderartists.org/t/geometry-nodes-string-to-curve/1445536 - forum thread (Jan 2023)
   - Version not stated; nodes exist in 5.2.
   - All letters trim at once because each is an instance; fix: capture the instance index, Realize, offset the trim per index. Fill Curve spoils the look; use a single-line font and Curve to Mesh.
   - Gives: text mesh and animation engine (write-on). With 5.2 field-driven Trim Curve this is just "End = w".
   - Effort S for outline write-on. **adopt**.

6. **Blender Stroke Font** - https://github.com/Shriinivas/blenderstrokefont - repository, **GPL-3.0** (ideas only); fonts: Hershey data and OFL-derived stroke fonts
   - 2.8x; no node use.
   - Renders glyphs as open paths so they can be written on. Stroke order is not documented; in Hershey data it follows the order of the stroke list (my inference).
   - Gives: text mesh (a centre-line "pen" font option for true handwriting; outline fonts can only write their contour). Font data licences must be checked one by one before shipping any.
   - Effort M. **adapt** (later): outline write-on first.

7. **LED Screen tutorial (Blender Guru)** - https://www.blenderguru.com/posts/2025/9/10/blender-tutorial-led-screen - tutorial page (chapter list only; the method is in the video)
   - Published Sep 2025, Blender version not stated; nodes in question (Grid, Instance on Points, text to geometry) exist.
   - Chapters: board, instancing LEDs, LED materials, text drives LEDs, "problem with keyframe animations", geometry-node animation, **snapping the motion to the LED pitch**, usability.
   - Gives: looks/preset "LED ticker". The key detail the guide lacks: quantise the scroll offset to the grid pitch (Math Snap), otherwise letters shimmer.
   - Effort M. **adopt**.

8. **Logo particle field that snaps home** - https://bazaar.blendernation.com/?p=16624 - free tutorial listing (July 2025)
   - 5.x/4.x era; nodes (Store Named Attribute, Simulation zone, Menu Switch) exist.
   - Stores each point's home position, a simulation zone moves points, proximity to a sphere triggers, vector back to home returns them, noise keeps idle points alive, varied snap-back timing.
   - Gives: interactive falloff preset (the Origin object pushes letters' points away). Needs simulation only for the springy return.
   - Effort M. **adapt**: the analytic version (guide 1.11: offset x (1-w)) covers in/out without a zone.

9. **Liquid text with Volume to Mesh** - https://bazaar.blendernation.com/?p=14070 - free tutorial listing (Jan 2024)
   - 4.0 era; Volume to Mesh and grid nodes exist in 5.2.
   - String to Curves, volume, Volume to Mesh, smoothing, thickness, noise wiggle, depth, material.
   - Gives: looks ("Liquid"/"Blob" preset) and a liquid in/out by driving point radius with w.
   - Effort M. **adapt**: in 5.2 use Points to SDF Grid / SDF Grid Offset instead of a density volume.

10. **SDF Grid Boolean (manual)** - https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/volume/operations/sdf_grid_boolean.html - manual (snippet)
    - 5.0+ (not 4.2); exists: `G/node_geo_sdf_grid_boolean.cc`.
    - Union, intersect, difference of signed distance grids; with Mesh to SDF Grid, Offset or Fillet and Grid to Mesh.
    - Gives: liquid reveal (intersect text with a growing sphere at the Origin), melt-together morph (mix or union of word A and B with offset). Voxel cost rises fast on long text; quad topology and UV bands of the Easy Text bevel are lost while the effect runs.
    - Effort M. **adapt**: switch back to the clean mesh at w=1.

11. **Vines on a mesh (free tool article)** - https://80.lv/articles/craft-realistic-vines-with-this-free-blender-s-geometry-nodes-tutorial - article
    - Blender 4; licence not stated.
    - Growth starts from an empty, adjustable spread length, width, resolution, random variation.
    - Gives: "Roots/Vines grow" preset, with the start point = Easy Text Origin object; spread length = w.
    - Effort M. **note**: use the own recipe (guide 1.13 plus Total Cost).

12. **Shortest Edge Paths / Edge Paths to Curves (manual)** - https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/mesh/read/shortest_edge_paths.html and https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/mesh/operations/edge_paths_to_curves.html - manual (snippet)
    - 5.2/5.3; `G/node_geo_edge_paths_to_curves.cc`.
    - Dijkstra to the chosen end vertices with a custom edge cost; next-vertex index feeds the curve builder.
    - Gives: roots, veins, circuit traces, and a crawl-over reveal of the letter faces (keep faces whose Total Cost < w x max).
    - Effort M. **adopt**.

13. **Procedural light-trail typography** - https://blenderartists.org/t/procedural-light-trail-typography-in-blender-5-1-geometry-nodes-extra-nodes-tutorial/1646522 - forum tutorial
    - 5.1; needs the Extra Nodes particle add-on (not usable in an extension without that dependency).
    - Trails run along letter curves; density by count or by length step per letter.
    - Gives: look "Light trails". Density by length step is the right control for text.
    - Effort M. **adapt** natively (Resample + Trim + emission).

14. **Trails Generator V1** - https://blenderartists.org/t/free-trails-generator-v1-geometry-nodes-modifier/1639972 - forum / Gumroad, licence not stated
    - Recent; works on any mesh, local space only.
    - Strands from vertices with lifetime, velocity, noise; per-strand age attribute colours them in the shader.
    - Gives: the age attribute idea for a disintegration tail.
    - Effort M. **note**: licence unknown.

15. **GN Cell Fracture** - https://blenderartists.org/t/zebraheads-doodles-and-noodles/1526392 - forum, .blend attached, **no licence stated** (ideas only)
    - 4.1/4.2; Repeat zone, Convex Hull, Bake all exist.
    - Voronoi cells cut by plane/edge intersection instead of booleans, all cells at once, recursion in a repeat zone; author recommends baking.
    - Gives: "Shatter" preset: pre-fracture each glyph, then fall/fly with the closed-form motion of guide 6.3 driven by (1-w).
    - Effort M to L. **adapt**: convex cells only, concave glyphs need the cut against the glyph.

16. **Rough cells: points, Split to Instances, convex hull** - https://blenderartists.org/t/rough-cell-fracturing-in-geometry-nodes/1596074 - forum (June 2025), no licence
    - 4.x; Split to Instances exists (`G/node_geo_split_to_instances.cc`).
    - Many sample points, grouped by Voronoi or Sample Nearest, one convex hull per group.
    - Gives: a cheap fracture for voxel-ish shatter.
    - Effort S. **adopt** as the first Shatter version (rough edges read fine in motion).

17. **Dissolution Suite** - https://superhivemarket.com/products/dissolution - product page (snippet; fetch refused)
    - 4.0, 4.1, 4.2, 5.0+; paid; "100% native Geometry Nodes".
    - Dissolve into particles or into mesh; sibling products named Disintegration FXs use simulation zones.
    - Gives: confirms the preset pair "dissolve to particles" / "rebuild from particles".
    - Effort M. **note**.

18. **Simulation Zone (manual)** - https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/simulation/simulation_zone.html - manual (snippet)
    - 5.2.
    - Cached during playback, valid frames shown in the timeline; bake to disk for farms (bakes all simulations of the selected objects); Skip passes the input straight through.
    - Gives: builder/architecture and add-on: simulated presets need a Bake button, a warning in batch render, and Skip as a cheap off switch.
    - Effort M. **adopt** as rules for the second preset class.

19. **Writing Animation add-on** - https://github.com/Shriinivas/writinganimation - repository, **GPL-3.0** (ideas only)
    - 2.8x; not node based.
    - Start frame plus length over a set of curves, with a built-in stroke-font text mode.
    - Gives: UI idea "write the whole line in N frames" (Total Frames stagger on length, not on letter count).
    - Effort S. **note**.

20. **blender-typewriter-addon** - https://github.com/doakey3/blender-typewriter-addon - repository (snippet; licence not checked)
    - Old; animates the font object's character range.
    - Gives: nothing new for nodes; the string route (Slice String, `node_fn_slice_string.cc`) is the node equivalent.
    - Effort S. **no**.

### Node-group packs looked at for text animations (licence check)

| Repository / pack | Licence | Text presets |
|---|---|---|
| https://github.com/Sokuza/GeoStringAnim | MIT | typewriter, bounce, wave |
| https://github.com/catdev000/GeoNodes | MIT | none (Balloon, Fireworks, Planet and others) |
| https://github.com/Shriinivas/geometrynodes | MIT | none |
| https://github.com/Gerstmann-Bradley/Mograph-Presets-of-Geometry-Nodes | none seen | one "Text Mesh"; folders for 4.0 to 5.3 |
| https://graffinity3d.gumroad.com/l/Texter | paid (snippet) | "100+ procedural presets", includes an In-Out Transitions category |
| https://blendermarket.com/products/nodetext-library | paid (snippet) | 6 setups, among them Matrix and Letter Random |
| https://www.blendkit.com/asset-gallery-detail/452aceff-b519-4a6c-af43-f9a7ab229e67/ | royalty free per snippet, not CC0 | Text scramble |

I found no CC0 text-animation preset pack. The MIT option is GeoStringAnim, and it adds nothing Easy Text lacks.

## Patterns in this bucket

1. **One progress number, offset per element, then remap and ease.** Everything sold as a text preset is this. Hits 1, 2, 5, 19. Easy Text's `et_weight` already is it; new presets should only consume `w`.
2. **Instances for motion, Realize for shape effects.** Transform presets stay on instances; write-on, morph, fracture, growth and liquid must realise and carry the letter's weight as an attribute. Hits 5, 8, 9, 12, 15. The builder needs one shared "realise with `et_weight`, `et_pivot`, letter index" stage.
3. **Home position stored, displacement scaled by (1-w).** Scatter, assemble, pixel dissolve, shatter. Hits 8, 15, 17. Closed-form motion keeps them scrubbable.
4. **Simulation only where the next frame depends on the last** (springs, collisions, drips, accumulating trails). Hits 8, 14, 17, 18. These form a separate preset class with bake.
5. **Volume/SDF detour for anything "liquid"**, at the price of the clean topology. Hits 9, 10. Cross-fade back to the built mesh at rest.
6. **Presets are sold as named assets in In/Out categories, 19 to 100 of them.** Hits 2, 3, 4, and the pack table.

## The guide, checked

- **1.7 Morphing: incomplete.** `Resample Curve (Count = 256)` matches per spline, not between words with different letter or contour counts (O has 2 contours, L has 1); pairing by Index then breaks. Use Sample Curve with All Curves, or pair contour to contour with a fallback to the pivot.
- **1.8 Circular text: note only** (not a reveal); in Easy Text it can bend in nodes per letter instead of a Curve modifier plus Remesh, which would destroy the bevel (opinion, not tested).
- **1.9 LED ticker: incomplete.** Missing the snapping of the scroll to the LED pitch (hit 7). Proximity to Faces of an extruded mesh lights only near the surface; test against the flat filled text with a downward Raycast instead (`G/node_geo_raycast.cc`). The attribute must be stored on the instance domain before instancing, as written.
- **1.10 Trailer title: fine**, a look/rig recipe (bucket for lights and cameras).
- **1.11 Logo formation: right**, but Mesh to Volume gives points inside the body; on-face distribution or outline sampling reads as letters with far fewer points. Stagger with `w` instead of one global scale.
- **1.12 Morph and liquid boolean: partly outdated.** "Distribute equal point counts" is not possible by density in Distribute Points on Faces (inputs are Density/Distance, no count, `G/node_geo_distribute_points_on_faces.cc`); use Sample Index with a modulo index, or curve sampling. Boolean plus Remesh plus Smooth modifiers: 5.x does this in nodes with SDF grids (hit 10).
- **1.13 Roots: right and improvable.** Total Cost allows reveal by distance from the root, so all branches grow at one speed; a plain Trim Curve factor makes short and long paths finish together. `Start Vertices` / `End Vertex` roles as written are consistent with the node names.
- **5.1 Particle flows: right.** The repeat-zone trail and the `Fraction(...)` loop are the sim-free forms to prefer.
- **5.2 / 5.3: fine** for this bucket; collision sims are not a text preset.
- **5.4 Crowds CSV: off topic** for reveals.
- **5.5 Liquid metal: right in principle** (SDF Grid Boolean exists); "Smooth Minimum radius" is not an input of SDF Grid Boolean in v5.2.0 (sockets are grids only); the soft bridge comes from SDF Grid Fillet or a smoothing filter.
- **5.6 Bubbles: fine**, a look; usable as an exit ("letters turn to bubbles").
- **5.7 Sandify: right.** Cycles-only point spheres; for EEVEE instance a low ico sphere. A `Maximum` floor clamp makes no pile, it flattens.
- **6.1 Dissolve: right.** Add: `w` can replace the Empty; store the edge band value as an attribute for the glow.
- **6.2 Disintegration: right**, needs a zone only for drag/curl accumulation; a sim-free version (offset = direction x age(w), scale 1-age) covers a title exit.
- **6.3 Collapse: right**; Cell Fracture is an add-on that an extension cannot assume, use hit 16 in nodes. The closed-form fall is the right approach.
- **6.4 Bullet holes/tear: low value** for titles.
- **6.5 Explosion: note**, a companion effect behind text.
- **6.6 Melting: right**; the non-sim variant fits the engine (Melt_Amount = 1-w). Volume remesh changes topology.
- **6.7 Cloth tearing: unverified** (5.2 solver not checked here), not a text preset.
- **6.8 Shrinkwrap: right in method**, sim; static "vacuum-packed text" is a look, not a reveal.
- **6.9 Inflate: right**, sim or classic cloth; a sim-free "puff" (offset along normal x w on a remeshed glyph, then Blur Attribute) is enough for a title (opinion).

## Ideas the guide does not have

1. Reveal by **Total Cost** threshold on the letter mesh: veins, circuit traces, crawl-over, from any start point (hit 12, source fact).
2. **Equal-count morph by sampling all curves of a word**, so any word turns into any word (source fact, `use_all_curves`).
3. **Pitch-snapped scrolling** for LED, flip-dot and pixel looks (hit 7).
4. **Pre-fracture per glyph, drive fragments with (1-w)**: shatter-in (reverse assembly) comes free (hits 15, 16).
5. **Single-line "pen" font mode** for true handwriting (hits 6, 19); outline write-on then fill cross-fade for normal fonts (hit 5).
6. **Scramble/decode** as a string-level preset: per letter pick a random glyph until w passes a threshold (BlenderKit and nodetext packs; needs monospace or fixed pivots, else the line jumps).
7. **Split-flap / flip per letter** around the Bottom/Top Center pivot modes of String to Curves (source fact; no good tutorial found).
8. **Echo copies** by Repeat zone evaluating the engine at earlier times (`w(t - k x delay)`), a sim-free blur-like trail (guide 5.1 repeat trails applied to text; instance motion blur is reported unreliable in one tracker item, snippet).
9. A **preset contract** with a flag "needs simulation" that shows a Bake button and uses the zone's Skip input (hit 18).
10. Age/lifetime attribute published for materials on every particle preset (hit 14).

## Duplicates

- Hit 1 duplicates the existing engine (docs/04) and guide 4.x "0..1 as driver".
- Hit 5 overlaps guide 1.13 step 3 (Trim Curve growth).
- Hit 8 overlaps guide 1.11 and 6.2.
- Hit 9 overlaps guide 5.5.
- Hit 10 overlaps guide 5.5 and 3.11.
- Hits 11, 12 overlap guide 1.13.
- Hits 15, 16 overlap guide 6.3.
- Hit 17 overlaps guide 6.1, 6.2.
- Hits 2, 3, 4 overlap each other (preset libraries).
- Hits 6 and 19 overlap each other.

## Candidate presets for Easy Text

Ranked by value for a title tool against effort. Effort S = a day, M = a week, L = a release. These estimates are judgement, not measured.

| # | Name | One-line recipe (w = letter weight) | Simulation | Effort |
|---|---|---|---|---|
| 1 | Typewriter + cursor | visible where w >= 0.5 (or Slice String by count); cursor block at the last visible pivot | no | S |
| 2 | Write-on outline | glyph curves, Trim Curve End = w, Curve to Mesh; fill/extrude fades in above w = 0.8 | no | S |
| 3 | Wipe / scan line | delete or clip where X > mix(min, max, w) per letter or line; glowing band attribute | no | S |
| 4 | Dissolve with glowing edge | Delete Geometry where noise > w on a subdivided mesh; band `0 < w - noise < 0.1` stored for emission | no | S |
| 5 | Flip / split-flap in | rotate instance by (1-w) x 90..180 deg about the bottom or centre pivot | no | S |
| 6 | Scramble / decode | per letter random glyph from a charset while w < 1, seed from frame | no | M |
| 7 | Scatter / assemble from particles | face or outline points; position = home + noise offset x (1-w); solid fades in at w = 1 | no | M |
| 8 | Pixel dissolve / build | voxel cubes (Distribute Points in Grid or grid points), push by Origin falloff, scale by w | no | M |
| 9 | Echo trail | Repeat zone, k copies at w(t - k x delay), shrinking/fading | no | S |
| 10 | Word morph A to B | N samples over all curves of each word, mix by per-point staggered factor, Points to Curves per contour, Fill, extrude | no | M |
| 11 | Melt / rise | Z scale plus noise drip by (1-w), floor clamp with radial puddle, optional SDF remesh | no | M |
| 12 | Shatter / reassemble | per glyph cells (points + Split to Instances + hull, intersected with glyph); ballistic offset and spin by (1-w) | no | M |
| 13 | Liquid reveal | Mesh to SDF Grid, SDF Grid Boolean intersect with a sphere growing from the Origin, Grid to Mesh; swap to clean mesh at w = 1 | no | M |
| 14 | Roots / veins growth | Shortest Edge Paths from root vertices, show curves where Total Cost < w x max, taper, then letters appear | no | M |
| 15 | LED / flip-dot ticker | fixed dot grid, Raycast onto the flat text moved in snapped pitch steps, `led_on` attribute in the shader | no | M |
| 16 | Inflate / puff in | remeshed glyph, offset along normal by w, Blur Attribute | no (sim for squeeze) | M |
| 17 | Disintegrate to embers | points emitted where the dissolve front passes, velocity, curl, age | yes | M |
| 18 | Sand collapse | points with gravity and pile-up collision | yes | L |
| 19 | Springy particle logo (interactive) | home positions, zone integrates push from Origin object and spring back | yes | M |
| 20 | Vacuum wrap / balloon squeeze | dense shell shrinks onto the text, blur, collision clamp | yes | L |

Presets 1 to 16 fit the present engine (frame order independent, batch-render safe). 17 to 20 are a second class: baked, frame-order dependent, hidden from CSV batch render unless it bakes first.

## Sources that refused or were thin

- HTTP 403 on fetch: superhivemarket.com, docs.blender.org (manual pages), developer.blender.org release notes, devtalk.blender.org, extensions.blender.org, medium.com. The manual and release notes are therefore cited from search snippets or replaced by the source at v5.2.0.
- blendkit.com asset page fetch gave 404; licence terms not read.
- Thin or nothing: a written word-to-word morph tutorial; per-letter card flip / unfold; dot-matrix ticker in text form; pen stroke order for outline fonts; balloon letters in Blender; CC0 text preset packs; full preset name lists of the commercial libraries.

## All URLs in this report

https://github.com/Sokuza/GeoStringAnim
https://johnnymograph.gumroad.com/l/Super-Text
https://blendermarket.com/products/super-text
https://blenderartists.org/t/super-text-geometry-nodes-text-animation/1492437
https://superhivemarket.com/products/motion-flow
https://cgpiece.gumroad.com/l/motion-flow
https://superhivemarket.com/products/text-animation-generator
https://blenderartists.org/t/geometry-nodes-string-to-curve/1445536
https://github.com/Shriinivas/blenderstrokefont
https://www.blenderguru.com/posts/2025/9/10/blender-tutorial-led-screen
https://bazaar.blendernation.com/?p=16624
https://bazaar.blendernation.com/?p=14070
https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/volume/operations/sdf_grid_boolean.html
https://80.lv/articles/craft-realistic-vines-with-this-free-blender-s-geometry-nodes-tutorial
https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/mesh/read/shortest_edge_paths.html
https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/mesh/operations/edge_paths_to_curves.html
https://blenderartists.org/t/procedural-light-trail-typography-in-blender-5-1-geometry-nodes-extra-nodes-tutorial/1646522
https://blenderartists.org/t/free-trails-generator-v1-geometry-nodes-modifier/1639972
https://blenderartists.org/t/zebraheads-doodles-and-noodles/1526392
https://blenderartists.org/t/rough-cell-fracturing-in-geometry-nodes/1596074
https://superhivemarket.com/products/dissolution
https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/simulation/simulation_zone.html
https://github.com/Shriinivas/writinganimation
https://github.com/doakey3/blender-typewriter-addon
https://github.com/catdev000/GeoNodes
https://github.com/Shriinivas/geometrynodes
https://github.com/Gerstmann-Bradley/Mograph-Presets-of-Geometry-Nodes
https://graffinity3d.gumroad.com/l/Texter
https://blendermarket.com/products/nodetext-library
https://www.blendkit.com/asset-gallery-detail/452aceff-b519-4a6c-af43-f9a7ab229e67/
