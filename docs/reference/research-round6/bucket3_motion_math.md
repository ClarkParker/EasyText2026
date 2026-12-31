# Bucket 3: motion maths, selectors, repeat zones, wires and bolts

Scope: four sections of the owner's second guide. 4.3B (curve-following loops, Fraction maths, grid loops), 4.12
(even/odd and interval selections with Modulo), 8.4 (the Repeat Zone with sagging curves) and 7.4 (branching
lightning). The question for Easy Text is the open engine finding (Loop mode clamps time at 0 before Fraction), the
closed forms for a per-letter loop, a pattern selector, a wires-and-bolts preset for the neon-sign idea, and whether
the sag needs a zone at all.
Node facts were checked in the Blender source at tag `v5.2.0` (`/home/user/blender/blender`); "G/" below means
`source/blender/nodes/geometry/nodes/`. "Page only" means the page text was read, not a video.

## Guide sections checked

| Section | Verdict | What is wrong or missing, and the fact (path, tag v5.2.0) | Gives Easy Text |
|---|---|---|---|
| 4.3B | **corrected** (the loop idea holds; the Fraction advice is half wrong) | `Math (Fraction)` is `a - floor(a)` in 5.2 (`source/blender/gpu/shaders/common/gpu_shader_common_math.glsl`, `math_fraction`; CPU `fract()` in `source/blender/blenlib/BLI_math_base.hh`). So a negative input already wraps into [0, 1); the guide's "use Floored Modulo instead of Truncated Modulo if moving backwards" is right for Modulo (`compatible_mod`, a truncated remainder), not for Fraction. Fraction with divisor 1 equals Floored Modulo with divisor 1 (`floor_mod`, `source/blender/nodes/intern/math_functions.cc` lines 113-115 and 124-125). `Points`, `Sample Curve` (Factor), `Set Spline Cyclic` (input "Cyclic", an evaluated field, `G/node_geo_set_spline_cyclic.cc`), `Align Rotation to Vector` (`source/blender/nodes/function/nodes/node_fn_align_rotation_to_vector.cc`: Rotation out, Vector in with default (0,0,1)) and `Mesh to Points` mode Faces (`G/node_geo_mesh_to_points.cc`, enum FACES) all exist. Missing: the guide does not say that Fraction of a *negative* phase is the phase of the previous cycle, which is exactly what the engine needs (see the closed form below). For a multi-spline text the Factor of Sample Curve is per spline; `use_all_curves` makes the factor run over the combined length (`G/node_geo_curve_sample.cc` line 533, node storage `use_all_curves`; manual 4.2 page). | The closed form for the engine's Loop fix (section "Closed form" below); the Fraction fact that settles the negative-time question; the path-text recipe (Sample Curve on a cyclic curve). |
| 4.12 | **holds** (with two gaps) | `Math (Floored Modulo)` exists (`source/blender/makesrna/intern/rna_nodetree.cc` line 184-185, operation `FLOORED_MODULO`); the integer variant `NODE_INTEGER_MATH_FLOORED_MODULO` exists too (rna line 346). `Compare Equal` with data type Integer exists (`source/blender/nodes/function/nodes/node_fn_compare.cc`). The Math node `Less Than` returns 1 if A < B (rna line 154, "1 if A < B else 0"), so `Compare (Less Than, 2)` in the guide is the Math node, not the Compare node; both work. Gap 1: a mirrored or centred pattern is not in the guide (needs Absolute of index minus centre). Gap 2: the guide's "Set Material (Selection)" and "Rotate Instances (Selection)" are fine as names, but nothing says that the Modulo input must be the *integer* index (Index is an integer; a float divisor gives a float remainder). Not checked: the Rotate Instances node enum. | `.ET Layers` already uses `FLOORED_MODULO` with Step and Offset and `EQUAL` (`src/easytext_build/groups/et_layers.py` lines 150-152). What is new: ON-ON-OFF-OFF (Less Than with a width), mirrored patterns, and row parity from `et_line_index` for two-line texts (`src/easytext_build/groups/et_text_source.py` line 97). |
| 8.4 | **holds** (the mental model); the build is not the only way | Repeat zone: `Iterations` is an Int input, min 0, default 1 (`G/node_geo_repeat.cc` line 78); the Repeat Input has an `Iteration` Int output starting at zero (line 76-77); items are dynamic, one socket pair per item (lines 83-97); the zone compiles for GPU as `REPEAT_BEGIN` (line 145). The node is in the add menu (`scripts/startup/bl_ui/node_add_menu_geometry.py` line 738, `repeat_zone`). The guide's "two Random Value factors seeded by the Iteration counter" works: Random Value exists (`source/blender/nodes/function/nodes/node_fn_random_value.cc`, ui name "Random Value"). Missing: a sag between two anchors is a per-wire closed form (see below), so no zone is needed for the sag itself; the zone is only needed for iterated geometry (random walks, branch generations). | Closed-form sag for the neon-sign wires (section below) without a zone; the zone's `Iteration` output as the seed for bolt generations (7.4). |
| 7.4 | **holds** (geometry part); the compositor part was not checked | `Curve Line` (`G/node_geo_curve_primitive_line.cc`, ui name "Curve Line", modes Points / Direction, inputs Start, End, Direction, Length); `Resample Curve` (`G/node_geo_curve_resample.cc`, Mode menu with Count and Length; the guide's "Length = 0.1 m" is the Length mode); `Noise Texture` with 4D (`source/blender/nodes/shader/nodes/node_shader_tex_noise.cc`, dimensions 1-4, W input for 1D and 4D, Detail, Roughness, Distortion); `Spline Parameter` (`G/node_geo_curve_spline_parameter.cc`, Factor output); `Set Curve Radius` (`G/node_geo_set_curve_radius.cc`); `Trim Curve` (`G/node_geo_curve_trim.cc`, ui name "Trim Curve"); `Curve to Mesh`, `Instance on Points`, `Realize Instances` (all present). The "Random Rotation around the tangent" is `Align Rotation to Vector` with Vector = tangent (see 4.3B) plus a random angle. Not checked: the Compositor Glare node and the emission values (50-200) are outside the geometry nodes. Incomplete: no mention that Sample-free branching needs `Realize Instances` before the next generation's curve operations. | A bolt look for the plate and between letters (`.ET Finish` emission, a strike in `.ET Animation` with Trim Curve); the recursive branch as a repeat zone with 2-3 generations. |

## Source facts that matter (checked, v5.2.0)

- Math node operations and their maths (`source/blender/nodes/shader/nodes/node_shader_math.cc` and
  `source/blender/nodes/intern/math_functions.cc`; RNA enum in `source/blender/makesrna/intern/rna_nodetree.cc`
  lines 170-200):
  - Fraction: `x - floor(x)` (GLSL `math_fraction`, `gpu_shader_common_math.glsl`); CPU `fract` in `BLI_math_base.hh`.
    Negative inputs give a value in [0, 1).
  - Floored Modulo: `x - floor(x / y) * y`, and 0 when y = 0 (GLSL `math_floored_modulo`); Modulo is `compatible_mod`
    (truncated, the sign follows x).
  - Ping Pong: triangle wave with period 2 * Scale, computed from `floor`, so it is also periodic for negative input
    (`node_shader_math.cc` line 390-395: `|2 (f - floor f) - 1|` with f = (x - s) / (2 s)).
  - Snap: `floor(x / y) * y` (`node_shader_math.cc` line 387-389), i.e. rounds *down*. The Blender manual pages
    disagree (dev page says "rounded to multiples", 4.3 page says "round down"); the source decides: round down.
  - Wrap: `x - range * floor((x - min) / range)` with range = max - min (`node_shader_math.cc` lines 406-411), i.e.
    the same floor-based rule.
  - Compare (Math, Less Than): 1 if A < B (`rna_nodetree.cc` line 154).
- Scene Time (`G/node_geo_input_scene_time.cc`): outputs Seconds and Frame (a float, `scene_ctime`, sub-frames included).
- Repeat zone (`G/node_geo_repeat.cc`): `Iterations` Int, min 0, default 1 (line 78); `Iteration` output (line 76);
  Repeat Input items are dynamic (`structure_type(StructureType::Dynamic)`, lines 79-100); GPU compile
  `GPU_stack_link_zone(..., "REPEAT_BEGIN", ...)` (line 145). A zone is therefore not a geometry-only feature.
- Sample Curve (`G/node_geo_curve_sample.cc`): inputs Factor (line 39), Length (line 47), Curve Index (used only when
  `use_all_curves` is off, lines 52-57); outputs Position, Tangent, Normal, Value (lines 73-79). With `use_all_curves`
  the sample runs over the accumulated length of all curves (line 533, `curve_accumulated_lengths`).
- Set Spline Cyclic (`G/node_geo_set_spline_cyclic.cc`): inputs Curve, Selection, Cyclic (an evaluated-geometry field,
  line 28); ui name "Set Spline Cyclic".
- Align Rotation to Vector (`source/blender/nodes/function/nodes/node_fn_align_rotation_to_vector.cc`): inputs
  Rotation (line 26), Factor (line 28), Vector (default (0,0,1), line 33); output Rotation; pivot axis menu.
- Shortest Edge Paths (`G/node_geo_input_shortest_edge_paths.cc`): inputs End Vertex (Bool), Edge Cost (Float); outputs
  Next Vertex Index (Int) and Total Cost (Float), both fields (lines 18-33).
- Edge Paths to Curves (`G/node_geo_edge_paths_to_curves.cc`): inputs Mesh, Start Vertices (Bool), Next Vertex Index
  (Int) (lines 18-25); output Curves. This is the second half of a bolt along mesh edges.
- Points to Curves (`G/node_geo_points_to_curves.cc`): inputs Points, Curve Group ID (Int, line 29), Weight; ui name
  "Points to Curves". Points with the same group ID form one curve, in index order.
- Sample Index (`G/node_geo_sample_index.cc`, ui name "Sample Index"): reads a value of a geometry by index.
- Random Value (`source/blender/nodes/function/nodes/node_fn_random_value.cc`, ui name "Random Value").
- Noise Texture (`source/blender/nodes/shader/nodes/node_shader_tex_noise.cc`): 1D to 4D, W input for 1D and 4D.
- Trim Curve (`G/node_geo_curve_trim.cc`, ui name "Trim Curve"); Resample Curve (`G/node_geo_curve_resample.cc`, Mode
  menu, Count, Length).
- Mesh to Points (`G/node_geo_mesh_to_points.cc`): mode enum includes FACES (line 237-240).
- Set Material Index (`G/node_geo_set_material_index.cc`, ui name "Set Material Index").

## Closed form for the engine's Loop finding (the central answer)

Let `D = max(Duration, 1)` and `d_i` the element's delay (the existing `Delay`, `Start + delay` in
`src/easytext_build/groups/et_animation.py` lines 337-352). The existing engine computes

    u_i(f)   = (f - (Start + d_i)) / D                          ("Time Raw", line 350)
    p_loop   = FRACT(MAX(u_i, 0))                              ("Loop", lines 353-355)

Why it is not a loop: the shift of one period is u_i(f + D) = u_i(f) + 1. For a letter in its first cycle
(u_i in [-1, 0)), `p_loop(f) = 0` (the letter stands still), but `p_loop(f + D) = FRACT(u_i + 1) = u_i + 1 > 0`.
So frame f and frame f + D differ: the loop jumps at the wrap, for every delayed letter at once. A loop is only
exact when the state is periodic in D.

The exact form, with no clamp:

    p_loop,i(f) = FRACT(u_i(f))  = u_i - floor(u_i)           (Fraction; floor-based, valid for negative u)
    p_loop,i(f + D) = p_loop,i(f)                             (exact for any delay d_i)

Equivalent with the guide's notation: `Fraction(t + o_i)` with `o_i = -(Start + d_i) / D`. The delay becomes a
permanent phase offset of the cycle, not a stand-still. In the first frames the delayed letters are at the phase
they would have had one or more periods earlier. If the owner wants the letters to be hidden or still before their
start, that is a separate switch (Hide Before Start, already in the engine, or a hold flag), not the loop:

    p_hold,i(f) = IF u_i < 0 THEN 0 ELSE FRACT(u_i)          (still before start; not periodic, which is the honest
                                                             choice for "Hide Before Start"-type looks)

Other modes with the same fix:

- Once stays a clamp: `p_once = MIN(MAX(u_i, 0), 1)` (the engine's `Once` line 354 keeps the `MAX`; correct).
- Ping-Pong is periodic with period 2 on the unclamped signal: `p_pp,i(f) = PINGPONG(u_i, 1)` with the period
  `2 D` (the closed form in `node_shader_math.cc` line 390-395 uses `floor`). The current clamp `PINGPONG(MAX(u,0),1)`
  has the same jump as the Loop mode.
- Owner's choice to record: loop with moving letters before their start (the periodic form) or still letters until
  their start (the hold form, not a loop). The finding was that the first cycle is wrong; the periodic form is the
  one that makes the loop exact. The hold form needs a different name in the UI.

Engine change in node terms: in `et_animation.py` the `t_positive` node (line 353) is not needed for Loop; route
`t_raw` into `FRACT` directly, and keep `MAX(t_raw, 0)` only for the Once branch. Effort S. Tests: `verify` plus a
new headless check that evaluates `Scene Time` at frame f and f + D for a delay > 0 and compares the positions.

## 7.4 and 8.4: the wires and bolts preset (minimal design)

Anchors. The text gives every letter an index (`et_letter_index`, visible letters) and a pivot (`et_pivot`), both
from `.ET Text Source`. A wire between letter i and i + 1 needs two anchors: `A_i = Sample Index(pivot, i)`,
`B_i = Sample Index(pivot, i + 1)`, plus a height offset for the top edge of the letters. These anchors need no zone.

Wire sag, closed form (no repeat zone). For a span S between anchors and a cable length L (the length of the slack
wire), the sag g follows from Frame's approximation (cited by John D. Cook; it is his source for the closed form):

    g^2 ≈ (L/2 - S/2) * (L/2 + S/4)                           (relative error < 1/117, about 0.85 %)

Simplest for Easy Text is the parabola `P(u) = lerp(A, B, u) - down * 4 g u (1 - u)`, u = Factor in [0, 1] along the
wire, with the parabolic length `L ≈ S (1 + 8 g^2 / (3 S^2))` (the same as the parabola formula in the firgelli
calculator) and the Frame formula for g from L. The parabola is accurate for small sag (leancrew: nearly identical
below about one eighth of the span); the catenary is exact only with `a` from `L = 2 a sinh(S / 2a)`, a transcendental
equation. Numerical solve is the only place a repeat zone would fit (a Newton loop of 4-6 unrolled Math nodes is
simpler than a zone). Easy Text's neon wires are short and lightly slack, so the parabola is the right default.

Node build for all wires at once (no zone): `Points` with N * K points, index i gives wire = floor(i / K), u = mod(i, K)
/ (K - 1), A and B by Sample Index on the anchor list with the wire index, positions from the parabola, then
`Points to Curves` with Curve Group ID = wire, `Curve to Mesh` with a circle profile for the tube. Stands on every
Nth point use `Index` with `Floored Modulo` and `Compare Equal` (the 4.12 rule).

Bolts (7.4). Three ways, from cheap to rich:

1. Random walk through a repeat zone: `Curve Line` from anchor to anchor, `Resample Curve` by Length (0.1 m),
   `Set Position` with `Noise Texture` 4D (W = Iteration + seed) times the bell `4 f (1 - f)` from `Spline Parameter`.
   The zone runs 2-3 generations: each generation branches (`Instance on Points`, random subset by Selection,
   `Realize Instances`) and displaces again. The `Iteration` output seeds the noise, so each generation differs.
2. Along a mesh: a finely subdivided plate or letter mesh, `Shortest Edge Paths` with `Edge Cost` = noise plus a
   constant, `End Vertex` = the far end, then `Edge Paths to Curves` with `Start Vertices`. This is one route, not
   branches; branches need several start sets. Blender-Artists thread 1404273 uses this approach (3.3x).
3. Strike: `Trim Curve` End from 0 to 1 over 3-6 frames (the engine's `.ET Animation` timing), `Set Curve Radius` by
   `Spline Parameter` for a taper, `Curve to Mesh`.

Minimal preset "wires and bolts" would need: (a) the closed-form wire group and anchors from `.ET Text Source`,
(b) one wire-profile setting (radius, slack k) and one bolt setting (generations 0-3, amplitude, strike frames),
(c) a `.ET Finish`-style emission material on the tubes and a dark one on the mounts, (d) a glow that is outside the
geometry graph (a compositor or viewport step; round-5 idea 6). It needs no Simulation zone. It does not need
`Sample Curve` on a multi-spline text beyond `use_all_curves` on the letter outlines.

## Hits

1. **Blender manual: Repeat Zone (5.2, German-localised URL; the English 5.2 page was not retrievable, 403 on the
   manual's en path)** - https://docs.blender.org/manual/de/5.2/modeling/geometry_nodes/utilities/repeat_zone.html
   - manual page; licence: manual (CC-BY) (not stated on the snippet, the Blender manual is CC-BY). Versions 5.0 and 5.3
     pages are the same layout; 5.2 page used.
   - The snippet says: the zone runs its group several times; Iterations sets the count; the Inspection Index picks
     the iteration shown in the Viewer; under Cycles the iteration count must be fixed (not driven by an input or a
     texture), EEVEE has no such limit.
   - Gives: the rule that the Cycles limit applies to the Iterations socket, relevant to the engine if the
     bolt zone is rendered with Cycles (check in the English 5.2 page).
   - Effort S. **note**: correct the mental model and the Cycles limit; the source says the zone is GPU-compiled.

2. **Blender manual: Sample Curve node (4.2 English page; 5.2 is only the localised ko/5.2 URL)** - https://docs.blender.org/manual/en/4.2/modeling/geometry_nodes/curve/sample/sample_curve.html
   - manual; licence: CC-BY (manual).
   - Says: Use All Curves measures the distance against the combined length of all curves; Length and Factor modes
     are described, the 4.3 page drops the mode labels.
   - Gives: the path-text recipe for multi-spline text (`use_all_curves`); matches source line 533 (5.2).
   - Effort S. **adopt**: it is the fact the 4.3B path recipe needs; the 5.2 page is the same node (confirmed in source).

3. **Blender manual: Math node (dev page; versions disagree on Snap)** - https://docs.blender.org/manual/en/dev/modeling/geometry_nodes/utilities/math/math.html
   - manual (dev branch); CC-BY.
   - Says: Fraction keeps the fractional part (3.7 gives 0.7); Wrap keeps the value between Min and Max in a loop;
     Snap rounds to multiples; Ping-Pong bounces between 0 and Scale. The 4.3 page says Snap rounds *down*.
   - Gives: the operations list for the engine's Loop and Ping-Pong. Source (above) confirms round-down for Snap.
   - Effort S. **note**: use the source, not this page, for Snap; the dev page is a moving target.

4. **How much will a cable sag? A simple approximation (John D. Cook, 2024)** - https://www.johndcook.com/blog/2024/03/09/catenary-sag-approx/
   - blog post; licence not stated (copyright of the author, text only read).
   - Says: exact catenary: length 2s = 2a sinh(x/a), sag g = a cosh(x/a) - a for supports at +/- x; Frame (1950)
     gives g^2 ≈ (s - x)(s + x/2), relative error < 1/117.
   - Gives: the closed form for the wire sag with no zone and no transcendental solve (the central maths of the
     neon wire). Checked: with a small sag the Frame formula reduces to g^2 = g^2 (the parabola limit).
   - Effort S. **adopt** (maths only, no code copied).

5. **Catenaries, parabolas, and ropes (leancrew.com blog, 2022)** - https://leancrew.com/all-this/2022/03/catenaries-parabolas-and-ropes/
   - blog; licence not stated; search snippet only, page not fetched.
   - Says: the parabola is a close stand-in for the catenary for small sag; a worked comparison gives a near identity
     at a sag of one eighth of the span.
   - Gives: the threshold for choosing the parabola in the wire preset (sag below S/8).
   - Effort S. **note**: confirms the parabola default; the threshold is from a snippet, verify before use.

6. **Cable tension calculator, catenary and parabolic (Firgelli)** - https://www.firgelliauto.com/blogs/engineering-calculators/cable-tension-calculator-catenary-and-parabolic
   - product page (commercial calculator); licence not applicable.
   - Says: horizontal tension T = wL^2 / (8d); cable length L (1 + 8 d^2 / (3 L^2)); parabola adequate below a sag
     ratio of 1:8.
   - Gives: the parabolic length formula used for the slack wire length check.
   - Effort S. **note**: consistent with the parabola used above; a product page, cross-check with a text.

7. **Lightning Effect with Shortest Edge Path nodes (BlenderArtists, 1404273)** - https://blenderartists.org/t/lightning-effect-with-shortest-edge-path-nodes-of-geometry-nodes-in-blender-detailed-tutorial/1404273
   - forum thread with a linked video (page only read); licence not stated.
   - Says: surface (2D) and volumetric (3D) lightning with Shortest Edge Path nodes; made for Blender 3.3x.
   - Gives: the mesh-route bolt (7.4 route 2). Source check: the nodes exist in 5.2 (Shortest Edge Paths, Edge Paths
     to Curves, see source facts).
   - Effort M. **adapt**: rebuild in 5.2 with the two nodes above; the video's project file is not copied.

8. **Realistic Lightning with Geometry Nodes (Joey Carlino; the guide's source, page only)** - https://bazaar.blendernation.com/listing/realistic-lightning-with-geometry-nodes-blender-3-1
   - tutorial listing (Blender 3.1 era); video page only.
   - Says (listing): curved paths, thickness, noise distortion, branching; no Shortest Edge Paths.
   - Gives: the branching recipe the guide describes (7.4 route 1).
   - Effort M. **duplicate** of guide 7.4; confirms the recipe in 3.1 terms, nothing new.

9. **AA LightningGen (Superhive)** - https://superhivemarket.com/products/aa-lightninggen
   - paid add-on, proprietary licence; the listing says it is tested on Blender 5.2.
   - Gives: a benchmark for a finished bolt look (branches, strike), not a source to copy.
   - Effort M. **reject** as a dependency (paid, proprietary); **note** as the look to beat.

10. **Lightning Bolts Generator (Blender Market)** - https://blendermarket.com/products/lightning-bolts-generator
    - paid product; licence proprietary.
    - Says: builds branches from a guide edge.
    - Gives: an example of "branch from an edge" as a control, for the bolt preset's UI.
    - Effort S. **reject** as code; **note** for the UI idea (a guide edge).

11. **Blender Artists: looping with index plus frame through modulo (concentric circles, thread 1492415)** -
    https://blenderartists.org/t/concentric-circles-animation-help/1492415
    - forum thread, search snippet only; licence not stated.
    - Says: index plus frame, through a modulo, makes each element cycle at its own phase; the modulo must equal the
      loop length.
    - Gives: the same phase-offset idea as the closed form above, without the clamp; confirms that the clamp is the
      thing to remove.
    - Effort S. **duplicate** of the closed form in this report (confirms, no new fact).

12. **Blender Artists: falling particles seamless loop (thread 1454595)** -
    https://blenderartists.org/t/falling-particles-seamless-loop-with-geomerty-nodes/1454595
    - forum thread, page read; the attached .blend (donut_copy_loop.blend) not opened; licence not stated.
    - Says: looping with randomised speed is harder; the poster reports teleport-like jumps at frames 51-52 and 83,
      blamed on the camera; the page does not state the Blender version.
    - Gives: a test case for the periodicity check (f and f + D must match) for the engine fix.
    - Effort S. **note**: the jumps are the kind of wrap the clamp causes; do not copy the file.

13. **Neon Lights - Geometry Nodes System (BlenderArtists, 1451957)** -
    https://blenderartists.org/t/neon-lights-geometry-nodes-system/1451957
    - forum thread (snippet only); licence not stated.
    - Says: a geometry-nodes neon system with support modelling and twisted wire attachment points.
    - Gives: the mount and wire attachment points the wires preset needs.
    - Effort M. **note**: duplicate of the neon-sign reference (`docs/reference/neon-sign-generator.md`), not new.

14. **Procedural Neon Sign Generator (Superhive)** -
    https://superhivemarket.com/products/procedural-neon-sign-generator-blender-geometry-nodes
    - paid product; the listing says Blender 5.1.2 or newer; licence proprietary.
    - Says: an adjustable cable system with sag and randomness options in the modifier panel.
    - Gives: a benchmark for the wire options (sag, randomness, slack) of the preset.
    - Effort M. **reject** as a dependency; **note** as the reference for the controls.

15. **How to make hanging cables with armature and geometry nodes (Lester Banks, 2022)** -
    https://lesterbanks.com/2022/05/how-to-make-hanging-cables-with-armature-and-geometry-nodes/
    - tutorial (2022); video, page only; licence not stated.
    - Says: a catenary built from an armature plus Geometry Nodes; the sag is driven by the cable length.
    - Gives: a second source for the length-versus-span rule; the armature method is not needed (closed form instead).
    - Effort M. **note**: an alternative route, heavier than the closed form.

16. **godot-catenary (Donitzo, GitHub)** - https://github.com/Donitzo/godot-catenary
    - repository; licence not checked (not opened for code).
    - Says (search snippet): a rope is longer than the span, so it sags; the length-versus-span relation drives the sag.
    - Gives: the principle only.
    - Effort S. **reject** as code (licence not checked); the principle is already in hit 4.

17. **How to use the Shortest Path node in geometry nodes (BlenderNation, 2022)** -
    https://www.blendernation.com/2022/08/21/how-to-use-the-shortest-path-node-geometry-nodes/
    - tutorial (Blender 3.x era); page read via search snippet.
    - Says: the Shortest Path node finds a route along mesh edges to end vertices.
    - Gives: the same mesh route bolt, older names (check against the 5.2 Shortest Edge Paths node).
    - Effort S. **duplicate** of hit 7's route; adds nothing new.

18. **Set Material Index (Blender manual, English)** - https://www.blender.org/manual/en/modeling/geometry_nodes/material/set_material_index.html
    - manual; CC-BY.
    - Says: Selection decides which faces change; the value sets the new material index.
    - Gives: the selection to material path for 4.12 (alternating dual-colour grids); the node is named Set Material
      Index in 5.2 (`G/node_geo_set_material_index.cc`).
    - Effort S. **adopt** for the 4.12 note (confirms the node and its Selection input).

## Duplicates

- Hit 1 (repeat zone) repeats guide 8.4; new fact is the Cycles limit on Iterations (snippet, to check in English 5.2).
- Hit 2 (Sample Curve use_all_curves) confirms docs/08 section 3f idea 9 (word morph by use_all_curves); not new.
- Hit 7 and 17 (Shortest Edge Paths lightning) repeat guide 7.4 and docs/08 section 3f idea 9 (growth by Shortest
  Edge Paths Total Cost); the bolt route is the same mesh-route use.
- Hit 8 repeats guide 7.4 (Joey Carlino source, page only).
- Hit 11 repeats round-5 bucket 4 hit 9 (seamless procedural noise, 1337153) and the closed form here.
- Hit 12 repeats round-5 bucket 4 hit 14 (per-instance time windows) in spirit: looping with random parts is not exact
  unless the phase is periodic.
- Hits 13, 14, 15 repeat the existing neon-sign reference `docs/reference/neon-sign-generator.md` (the Johnny Matthews
  catenary tutorial and the Lester Banks route) and add two commercial neon products.
- Engine finding (Loop clamp) and docs/08 section 3f idea 4 (exact loops, Loop-mode fix): the closed form here is the
  answer to that idea, not a new hit.

## Patterns (what several hits agree on)

1. Loops in Blender come from a phase that is periodic in the period: time plus an offset, then Fraction or Modulo. A
   clamp before the wrap breaks the period (hits 11 and 12 and the guide's 4.3B agree on the phase idea; the source
   confirms the floor-based Fraction).
2. Wire sag is a length-versus-span question with a closed-form answer for small sag (hits 4, 5, 6 agree on the
   parabola or Frame's formula). Tutorials that use armatures or node packs (15, 16, the Johnny Matthews group) solve
   the same thing with more machinery.
3. Bolts come as either a branching recursion (guide 7.4, hits 8, 9, 10) or a route along mesh edges (hits 7, 17).
   Both are built from the same few 5.2 nodes; the recursion is the one that needs a repeat zone.
4. Paid neon and lightning products (9, 10, 14) show the control set a user expects (sag, randomness, branch
   density, strike), not a method to copy.

## Ideas for Easy Text, ranked

| # | Idea | Hits | Effort | Where it would go |
|---|---|---|---|---|
| 1 | Engine: unclamped `FRACT` for Loop and `PINGPONG` for Ping-Pong (closed form above), clamp kept for Once; a headless check that frame f and f + D match for delayed letters | 4, 11, 12; guide 4.3B | S | `src/easytext_build/groups/et_animation.py` lines 350-356 |
| 2 | Pattern selector: width (Less Than of floored modulo), mirrored by Absolute of index minus centre, row parity by `et_line_index` mod 2; one selector rule with Step, Offset, Width, Mirror | guide 4.12; hits 18 | S | `.ET Layers` rules (`et_layers.py` lines 150-166) and a future selector (docs/08 3f idea 3 and round-5 idea 4) |
| 3 | Wires without a zone: parabola sag from Frame's formula, Points to Curves per wire, Sample Index for anchors | 4, 5, 6, 13, 14 | M | the neon-sign preset (docs/09-todo.md "Neon sign"), a new group `.ET Wires` |
| 4 | Bolt along the letter or plate mesh with Shortest Edge Paths and Edge Paths to Curves (one route, with a strike via Trim Curve) | 7, 17, 9 | M | `.ET Finish` glow look; a plate feature |
| 5 | Bolt branches as a repeat zone of 2-3 generations seeded by the Iteration output, with Realize Instances per generation | guide 7.4; 8; 10 | M | a bolt mode of idea 3; under the GPU zone limits (hit 1) |
| 6 | Path text on a cyclic curve (Points, Factor = Fraction(index / N + t), Sample Curve with use_all_curves, Align Rotation to Vector) | guide 4.3B; 2 | M | docs/08 3f idea 14 (circular and path text) |

## Questions for the owner

- The Loop fix changes what a delayed letter does before its start: moving (the periodic form, recommended for a true
  loop) or still (the hold form, which is not a loop). Which one should the Loop mode have? The Hide Before Start
  switch already covers the still look.
- Should the neon wire use a parabola (sag below one eighth of the span, short and simple) or the exact catenary
  (needs a Newton solve, a zone or unrolled nodes)? Recommendation: parabola.

## Counts

Hits: 18. Distinct URLs: 18. Sections checked: 4. Searches run: about 8 web searches, 4 page fetches (1 refused, the
Blender manual repeat page, 403); about 25 source checks at v5.2.0 and 3 repository reads.
