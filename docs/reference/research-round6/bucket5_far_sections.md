# Bucket 5: sections far from a text tool, and what still transfers

Scope: guide sections 2.10 (Mandelbox, shader repeat zone and ray marching), 3.12 (OpenVDB volume editing, 5.3+), 3.15 (procedural eyeball and iris fibres, matrix nodes and repeat zone), 3.16 (surface-crawling vines, repeat zone), 3.17 (slime mold, simulation zone). Most of them are far from a text tool. What still transfers to Easy Text: matrix sockets for per-letter transforms (3.15), growth along a surface or along letter outlines without a simulation (3.16), and the "needs bake" class for agent effects (3.17).
Node facts were checked in the Blender source at tag `v5.2.0` (`/home/user/blender/blender`); "G/" below means `source/blender/nodes/geometry/nodes/`. "Page only" means the page text was read, not a video. The Blender manual (docs.blender.org) and developer.blender.org answered 403 to fetches here, so the manual and release-note facts come from search snippets and are marked as such.

## Guide sections checked

| Section | Verdict | What is wrong or missing, and the fact (path, tag v5.2.0) | Gives Easy Text |
|---|---|---|---|
| 2.10 | corrected (and not for Easy Text) | Shader repeat zones exist in 5.2.0, see the first question below. The guide's node is wrong in one point: a shader tree has no `ShaderNodeRepeatInput`; the zone is `GeometryNodeRepeatInput` / `GeometryNodeRepeatOutput`, added from the shader Utilities menu (`scripts/startup/bl_ui/node_add_menu_shader.py:482`, "Repeat"). The iteration count must be a constant for the shader inliner (`source/blender/nodes/intern/shader_nodes_inline.cc`, error text "Iterations input has to be a constant value", function `add_dynamic_repeat_zone_iterations_error`). The guide says "works in both EEVEE and Cycles"; the 5.0 release notes say Cycles needs fixed iterations and nodes are duplicated per iteration, EEVEE allows dynamic counts. A 64 x 12 nested zone is therefore a compile-cost problem, not a free loop. Ray marching a fractal is outside the text tool. | Nothing for the tool itself. A small lesson: a fixed-count repeat zone in a material is possible, and it is the cost to measure before anyone uses it. |
| 3.12 | outside 5.2 | `GeometryNodeRasterizePoints` is absent at v5.2.0 (`git ls-tree` for "raster" in `source/blender/nodes/geometry/nodes/` returns nothing). It exists at v5.3.0 (`source/blender/nodes/geometry/nodes/node_geo_rasterize_points.cc`, in the add menu `scripts/startup/bl_ui/node_add_menu_geometry.py:655` at v5.3.0). Its inputs at v5.3.0: Points, Grid Transform Mode, Voxel Size, Matrix, Kernel Type, Position. The 5.2.0 nearest nodes: Points to Volume (`G/node_geo_points_to_volume.cc`: Points, Density, Resolution Mode, Voxel Size, Voxel Amount), Points to SDF Grid (`G/node_geo_points_to_sdf_grid.cc`: Points, Radius, Voxel Size), Mesh to Volume (`G/node_geo_mesh_to_volume.cc`). The volume nodes are not behind an experimental flag: `use_new_volume_nodes` matches nothing in `source/` or `scripts/` at v5.2.0, and the geometry add menu lists them unconditionally (`node_add_menu_geometry.py` lines 550, 632, 639). | Nothing for Easy Text: a voxel re-scan of letters would destroy quads and UVs, which round-5 pattern 8 already rules out. |
| 3.15 | holds for the node names; not for Easy Text as a model | `FunctionNodeCombineMatrix` (`source/blender/nodes/function/nodes/node_fn_combine_matrix.cc`, output "Matrix", 16 float columns), `FunctionNodeTransformPoint` (`node_fn_transform_point.cc`, input "Transform" of type Matrix, line 20) and the Matrix socket (`SOCK_MATRIX = 16` in `source/blender/makesdna/DNA_node_types.h:103`) all exist at 5.2.0. The eyeball, iris fibres, cornea and pupil are a standalone model: not for Easy Text. The technique transfers (see the matrix idea in the ranking below). The guide's "Matrix Nodes" are a 5.2 feature. Also note: Combine Transform (`node_fn_combine_transform.cc`) exists and is the lighter way to build a transform with a location, a rotation and a scale in one socket. | A per-letter transform as one Matrix value (rotate about the pivot, scale, translate) passed to the existing transforms, instead of three separate chains. Small, not a new preset. |
| 3.16 | holds, with a caveat | All nodes exist at 5.2.0: `G/node_geo_sample_nearest_surface.cc`, `G/node_geo_mesh_to_curve.cc`, `G/node_geo_sample_index.cc`, `GeometryNodeExtrudeMesh` (add menu), Trim Curve and Set Spline Type (the guide's node names; not checked against the 5.2.0 source in this pass). The caveat: per iteration the vine samples the nearest surface again; corners give intersections and stretching (see hit 6), and the cost grows with each iteration. Using the face index from the closest point, then Sample Index, is the usual fix. Not far from a text tool: see the transfer below. | Growth on a surface or along a letter outline with a repeat zone (the "grow along the letters" reveal, see ranking 1). It is the same idea as round-5 idea 9 (Shortest Edge Paths Total Cost), with the growth done by iteration instead of by a cost threshold. |
| 3.17 | outside the live frame; fits the needs-bake class | The node names exist at 5.2.0: `source/blender/nodes/intern/node_register.cc` registers the simulation zone (`SimulationZoneType`), and the add menu has `simulation_zone` (`scripts/startup/bl_ui/node_add_menu.py`). The agent steering (3 sensors, pheromone decay) is per-frame state, so it cannot be a stateless preset. It is far from a text tool in the live view. Baked, it is one more "needs bake" effect in the class of round-5 idea 3 (embers, sand, springs). | A "needs bake" effect class: the slime-mold trail baked once, then the letters' reveal driven by the baked trail. Only with a Bake button, never in the CSV batch render unless baked. |

## First question: shader repeat zones in 5.2.0

**Answer: yes, in 5.2.0, with constant iterations; the guide's node name is wrong, the feature is not a 5.3 or experimental one.** Evidence:

- The zone types are generic: `source/blender/nodes/intern/node_register.cc` registers `RepeatZoneType` with `input_idname = "GeometryNodeRepeatInput"` and `output_idname = "GeometryNodeRepeatOutput"` (tag v5.2.0). The zone code is shared (`source/blender/blenkernel/intern/node_tree_zones.cc`, `update_zone` path; `ntree.type` check in `source/blender/blenkernel/intern/node_tree_update.cc:1454` includes `NTREE_SHADER`).
- The shader tree walk knows zone input and output nodes (`source/blender/nodes/shader/node_shader_tree.cc`, function `iter_shader_to_rgba_depth_count`, lines 829-834: "Zone input nodes are linked to their corresponding zone output nodes").
- The GPU material compile enables it: `source/blender/gpu/intern/gpu_material.cc:169` sets `inline_params.allow_preserving_repeat_zones = true`. The inliner (`source/blender/nodes/intern/shader_nodes_inline.cc`, `should_preserve_repeat_zone_node`, around lines 674-705) keeps a repeat zone as a zone in the GPU graph only when every item is int, float, bool, RGBA or vector; other item types are unrolled.
- The inliner requires a constant iteration count: `handle_output_socket__repeat_output` (around line 733) and `add_dynamic_repeat_zone_iterations_error` (error text "Iterations input has to be a constant value"). When iterations are 0 or below, the values pass through unchanged.
- The GPU code generator has zone start and end blocks (`source/blender/gpu/intern/gpu_codegen.cc` around lines 511-541, `zone_starts` / `zone_ends`). I did not verify whether this emits a GLSL loop or unrolls the body; that is the first thing to measure before any use.
- Add menu: `scripts/startup/bl_ui/node_add_menu_shader.py:482` `self.repeat_zone(layout, label="Repeat")` in the shader Utilities menu, with no experimental gate.
- Release notes (search snippets only; developer.blender.org answered 403): the 5.0 rendering notes say repeat zones can run shader nodes multiple times, Cycles needs a fixed iteration count with duplicated nodes, EEVEE allows dynamic counts, and the compile and runtime overhead is significant. The 5.2 rendering notes, as far as the snippet shows, list a new Time shader node and Thin Wall, not a change to repeat zones. Full text not read.

So the guide's claim "Shader Editor repeat zones (Blender 5.x)" holds for 5.0 and later. The fix to the guide: name the node `Repeat Input` / `Repeat Output` (the geometry node types, in the shader add menu), state the constant-iteration rule for Cycles and the shader inliner, and drop "works in both EEVEE and Cycles" as a blanket claim.

## Source facts that matter (checked, v5.2.0)

- No `ShaderNodeRepeatInput` or `ShaderNodeRepeatOutput` in the tree (grep for `ShaderNodeRepeat` returns nothing in `source/`). The shader zone uses the geometry types. The shader inliner checks them by name (`shader_nodes_inline.cc`, lines 497, 530, 538, 676-677).
- `RepeatZoneType` is registered for all tree types (`source/blender/nodes/intern/node_register.cc`, around lines 70-86, 125-133).
- Preserved repeat zones are limited to int, float, bool, RGBA and vector items (`shader_nodes_inline.cc`, lines 695-703).
- Constant iterations are required (`shader_nodes_inline.cc`, lines 733-745 and 793-796).
- Rasterize Points is not in 5.2.0; it is in 5.3.0 (`node_geo_rasterize_points.cc`, tag v5.3.0; add menu `node_add_menu_geometry.py:655` at v5.3.0). 5.2.0 offers Points to Volume (`G/node_geo_points_to_volume.cc`), Points to SDF Grid (`G/node_geo_points_to_sdf_grid.cc`) and Mesh to Volume (`G/node_geo_mesh_to_volume.cc`).
- Matrix socket: `SOCK_MATRIX = 16` (`source/blender/makesdna/DNA_node_types.h:103`); `decl::Matrix` in `source/blender/nodes/NOD_socket_declarations.hh:229`.
- Matrix function nodes at 5.2.0: `FunctionNodeCombineMatrix` (`source/blender/nodes/function/nodes/node_fn_combine_matrix.cc`), `FunctionNodeTransformPoint` (`node_fn_transform_point.cc`, line 43), `FunctionNodeTransformDirection`, `FunctionNodeCombineTransform`, `FunctionNodeSeparateTransform`, `FunctionNodeMatrixMultiply`, `FunctionNodeInvertMatrix`, `FunctionNodeTransposeMatrix`. Menu: `node_add_menu_geometry.py` lines 801-818.
- Edge growth nodes at 5.2.0: `G/node_geo_input_shortest_edge_paths.cc` (Total Cost), `G/node_geo_edge_paths_to_curves.cc`, `G/node_geo_edge_paths_to_selection.cc`.
- Surface sampling: `G/node_geo_sample_nearest_surface.cc`; `G/node_geo_sample_index.cc`.

## Hits

1. **Blender 5.0 rendering release notes (repeat zones, shader nodes)** - https://developer.blender.org/docs/release_notes/5.0/rendering/ - release notes, licence not applicable (documentation); fetch refused (403), read from search snippet only.
   - Blender 5.0. Repeat zones run shader nodes several times; Cycles needs a fixed iteration count and duplicates nodes per iteration; EEVEE allows dynamic counts; significant compile and runtime overhead.
   - Gives: the rule to quote in the guide and to measure before any Easy Text use of a shader zone.
   - Effort S. **adopt**: the only written statement of the Cycles rule; it is the reason 2.10 is "corrected", not "outside 5.2".

2. **Blender 5.2 LTS rendering release notes** - https://developer.blender.org/docs/release_notes/5.2/rendering/ - release notes; fetch refused, snippet only.
   - Blender 5.2. Snippet shows a Time shader node and Thin Wall; no repeat-zone change seen. Full text not read.
   - Gives: a confirmation that the Cycles fixed-iteration rule was not lifted in 5.2 (not fully proven from the snippet).
   - Effort S. **note**: read the full page on the PC before the guide is changed.

3. **Blender 5.2 manual: Repeat Zone** - https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/utilities/repeat_zone.html (found in search as `.../utilities/repeat_zone.html`, 5.0 and latest also indexed) - manual page; fetch refused (403), snippet only.
   - The Iterations input sets the count; the current pass is an output inside the zone; values pass through Repeat Input to Repeat Output; the pyramid example.
   - Gives: the base reference for the zone; nothing shader-specific in the snippet.
   - Effort S. **note**: the page does not carry the shader rule in the snippet; cite the source instead.

4. **Blender 5.3 release notes index (projects.blender.org, raw markdown)** - https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.3/index.md - release notes; fetched (page read).
   - The index links a `geometry_nodes.md` page for 5.3. The Geometry Nodes section itself was not in the fetched text; Rasterize Points is not named in the index.
   - Gives: the place to read the 5.3 Rasterize Points note on the PC; no fact here.
   - Effort S. **note**: the 5.3 statement comes from the source (`node_geo_rasterize_points.cc` at v5.3.0) and must be confirmed against the 5.3 release notes page on the PC.

5. **Blender 5.3 coverage (digitalproduction, 2026-11-11)** - https://digitalproduction.com/2026/11/11/blender-5-3-splat-happens-and-everything-else-gets-better/ - product news article; licence not applicable.
   - Blender 5.3 Geometry Nodes changes are about Gaussian splats: Set Point Cloud Type (Points or 3D Gaussian Splats), Import SPZ, Construct Curves. No mention of Rasterize Points in the snippet.
   - Gives: a hint that the 5.3 geometry changes are not a volume story; no Easy Text hook.
   - Effort S. **reject** for the 3.12 question: it does not name the node; the source does.

6. **Blender Artists: "Draw curve vines proximity error"** - https://blenderartists.org/t/draw-curve-vines-proximity-error/1463972 - forum thread; licence not stated.
   - Proximity placement on flat faces works; corners give intersections and stretching. Fix: capture the face index of each point's closest face, then get the normal with Sample Index.
   - Needs Sample Index (`G/node_geo_sample_index.cc`, exists at 5.2.0) and a face index capture: both present.
   - Gives: the corner fix for any "letters follow a curved plate or object" placement (ranking 4).
   - Effort S. **adopt**: it is the known fix for 3.16 step 2 and it is cheap.

7. **Blender Artists: "Aligning instance to curve tangent"** - https://blenderartists.org/t/aligning-instance-to-curve-tangent/1630383 - forum thread; licence not stated.
   - Capture curve tangent and normal on the curve before distributing points, then sample them on the surface. Axis empties whose Y follows the tangent and whose Z points away from the surface keep leaves from clipping.
   - Gives: the same capture-first order as Easy Text's `et_*` attributes: capture on the source before the instancing stage.
   - Effort S. **adapt**: the principle fits the attribute contract (round-5 idea 2); the empties are not needed for letters.

8. **Blender manual: Sample Nearest Surface (5.2 page in Korean path, text in search)** - https://docs.blender.org/manual/ko/5.2/modeling/geometry_nodes/mesh/sample/sample_nearest_surface.html - manual page; snippet only.
   - Returns attribute values at the closest point of a source mesh; non-face attributes are interpolated over the surface; like Geometry Proximity, but for any attribute.
   - Gives: the attribute transfer for "letter sits on the plate surface" (ranking 4).
   - Effort S. **note**: the node is verified in source (`G/node_geo_sample_nearest_surface.cc`), so the manual is only a reference.

9. **Blender manual: String to Curves (5.2 pages, several languages)** - https://docs.blender.org/manual/ko/5.2/modeling/geometry_nodes/utilities/text/string_to_curves.html - manual page; snippet only.
   - One instance per character; each distinct character is built once and reused; per-character editing needs Realize Instances; pivot per glyph; line and word index fields on the instance domain; Remainder output in Truncate mode.
   - Gives: a check of the Easy Text assumption that letters are instances at the text source. The same letter is identical everywhere: the matrix idea (ranking 2) has to work per instance, not per glyph mesh.
   - Effort S. **adopt**: confirms the baseline the matrix idea builds on; no new node.

10. **CG Channel: Blender 5.3 release coverage (search only)** - https://www.cgchannel.com/?p=180007 - news article; licence not applicable.
    - Blender 5.3 released in November 2026; Geometry Nodes focus on Gaussian splats; a Construct Curves node is new.
    - Gives: nothing for Easy Text beyond the 5.3 scope note.
    - Effort S. **reject**: no node that matters to these sections.

11. **Blender manual: Repeat Zone (5.0 page, search index)** - https://docs.blender.org/manual/uk/5.0/modeling/geometry_nodes/utilities/repeat_zone.html - manual page; snippet only.
    - Same zone as hit 3 for 5.0; confirms the zone path is in the manual's utilities section, not a shader section.
    - Gives: the reference that the shader rule is not in the manual page text (as far as the snippet shows).
    - Effort S. **note**: the statement about shaders is in the release notes (hit 1), not in this page.

12. **Blender 5.2 LTS news (digitalproduction, 2026-07-21)** - https://digitalproduction.com/2026/07/21/blender-5-2-lts-lands-with-node-physics/ - news article; licence not applicable.
    - Blender 5.2 LTS: node-based physics, online asset libraries, a new fill algorithm.
    - Gives: "node physics" in 5.2 is the simulation side of 3.17; the source has the simulation zone at 5.2.0 (`node_register.cc`); this is the 5.2 context for the needs-bake class.
    - Effort S. **note**: a news summary, not a fact source.

13. **Round-5 bucket 2 (own report, not a web hit): roots and vines growth** - `/home/user/EasyText2026/docs/reference/research-round5/bucket2_text_reveals.md` lines 10, 84, 230 and 261 - internal report.
    - Shortest Edge Paths Total Cost reveal; 80.lv vines article; "Roots / veins growth" in the reveal table.
    - Gives: the duplicate base for 3.16 (see Duplicates).
    - Effort S. **adopt** as the reference for ranking 1.

## Duplicates

- 3.16 (vines) repeats round-5 bucket 2 hit 11 (80.lv vines article) and round-5 idea 9 (growth by Shortest Edge Paths Total Cost) and round-5 bucket 2 table row 14 (roots / veins growth). Confirmation with a difference: the guide grows by iteration on the surface, round 5 by a cost threshold on the edge graph. The guide's version is the one that needs a repeat zone.
- 3.17 (slime mold) repeats round-5 idea 3's "needs bake" class (docs/08 section 3f, idea 3: embers, sand, springs, vacuum wrap). Confirmation: the class is right for this effect; this is a new member, not a new class.
- 3.12 (OpenVDB) repeats round-5 pattern 8 (volumes and remeshing are optional looks, never the modelling path): confirmation.
- 2.10 and 3.15 have no round-5 duplicate.
- Hit 6 and hit 7 are new to round 5 (corner fix and tangent capture); they do not repeat a round-5 hit.
- Hit 9 (String to Curves) confirms the baseline of round-5 pattern 1 (the letter stays known through the pipeline).

Duplicates count: 3 of 13 hits repeat round 5 (hits 13 and the 80.lv vines base, which is also round-5 bucket 2 hit 11), 1 repeats the owner's guide only in part (hit 3 and hit 11 are the same zone manual). The other hits are distinct URLs or new points. Distinct web URLs outnumber the duplicates, so no further search round was run.

## Patterns (what several hits agree on)

1. Shader repeat zones exist in 5.2.0 and the guide's name for them is wrong; the Cycles rule (fixed iterations, nodes duplicated) comes only from the 5.0 notes and must be measured on the PC before use. Hits 1, 2, 3, 11 and the source agree on the zone; hit 1 on the limit.
2. Matrix values are a 5.2 feature (source: socket, function nodes). They fit a per-instance transform, not a per-mesh model. Hit 9 says letters are instances, so the matrix goes per instance.
3. Growth on a surface needs a closest-point sample (Sample Nearest Surface) plus a face index to avoid corner errors. Hits 6, 7, 8 agree.
4. The 5.3 volume and point-rasterize path is outside 5.2. Hits 4, 5, 10 do not name Rasterize Points; the source does (v5.3.0 only). Round 5 already rejected volume rebuilds of letters.
5. Simulation-based effects (3.17) are the needs-bake class; hit 12 confirms 5.2 has node simulation, the source confirms the simulation zone.

## Ideas for Easy Text, ranked

| # | Idea | Hits | Effort | Where it would go |
|---|---|---|---|---|
| 1 | "Grow along the letters" reveal: a fixed-count repeat zone (or the Shortest Edge Paths Total Cost of round-5 idea 9) that extends each letter's outline curve with Trim Curve as a stateless reveal preset; the repeat variant only if it stays cheap (fixed count, no Sample Nearest Surface per step) | 13, 1, 3 | M | a roots or write-on preset in the stateless class of docs/08 3f idea 3, in `.ET Animation` |
| 2 | Per-letter transform as one Matrix value: Combine Transform (pivot, rotation, scale, location) feeding Transform Point, instead of separate chains, for flip and spin presets | 9, source (matrix nodes) | S | `.ET Animation`, the flip preset of round-5 idea 3 |
| 3 | Needs-bake class for agent effects (slime-mold trail, embers): a simulation zone baked once, with a Bake button; hidden from the CSV batch render unless baked | 12, source (simulation zone) | L | the needs-bake class of docs/08 3f idea 3 |
| 4 | Letters on a curved plate or object: Sample Nearest Surface with face index and Sample Index (the corner fix), so the letter follows the plate's normal | 6, 8, 7 | M | `.ET Plate` and the text placement stage |
| 5 | Shader-side repeat zone (fixed count, float items only) as a per-pixel noise or dissolve inside the material; test compile time first | 1, 2, 3 | M to test, L to ship | material side of `.ET Finish`; "note" until a compile-time measurement exists |
| 6 | Rasterize Points for glow or re-voxelised letters | 4, 5, 10 | - | rejected for 5.2 target; revisit when the target moves to 5.3 |

## Questions for the owner

- Do you want Easy Text to stay on 5.2 LTS as the target (the rule in CLAUDE.md)? If yes, 3.12 stays "outside 5.2" and idea 6 is closed; if the target is moved to 5.3, the rasterize route needs a separate check. This is the owner's decision.
- The shader repeat zone (idea 5) needs a compile-time measurement on the PC. Is that worth a test, or is the guide's ray-march item out of scope for good?

## Counts

Hits: 13 (12 web pages and 1 internal report). Distinct URLs: 13 (12 web, 1 internal report). Sections checked: 5 (2.10, 3.12, 3.15, 3.16, 3.17). Searches run: about 6 web searches, 4 web fetches (3 refused with 403, 1 read), and about 22 source greps and reads at tag v5.2.0 or v5.3.0. Facts not verified and marked as such: the GPU loop-or-unroll question for preserved zones; the 5.2 release-notes text on repeat zones (snippet only); the Rasterize Points 5.3 release-note wording (source only).
