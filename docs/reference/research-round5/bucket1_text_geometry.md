# Bucket 1: text geometry in Geometry Nodes

Scope: clean, bevel-ready 3D text meshes in Blender 4.2 to 5.2: fill, bevel profiles, touching letters, SDF
route, UVs, outline failure cases, reusable assets. Guide sections 1.2, 1.4, 1.5, 1.6, 3.11.

How to read the evidence: "source" means the file was read in the local clone at tag `v5.2.0`
(`source/blender/...`). "search summary" means only the search result text was seen. blender.org hosts
(manual, devtalk, projects) answered 403 to every fetch. Nothing here was run in Blender (no `bpy` in this
container).

## Hits

### 1. Fill Curve has a Group ID input, and Easy Text does not use it
- **Fill Curve node declaration and execution** - https://github.com/blender/blender/blob/v5.2.0/source/blender/nodes/geometry/nodes/node_geo_curve_fill.cc - developer source (GPL, facts only). Design history: https://projects.blender.org/blender/blender/pulls/114048 (search summary).
- Version: 5.2 (source). Node exists.
- What it does: `Group ID` (field on the curve domain) groups curves; each group gets its own constrained Delaunay triangulation, and the results are concatenated with separate vertex ranges. So curves of different groups never share a vertex, edge or face. `Fill Rule` is Even-Odd or Non-Zero.
- What it gives Easy Text (text mesh): `.ET Solid` (`src/easytext_build/groups/et_solid.py`) feeds Fill Curve only Curve, Mode and Fill Rule, so all glyphs are one group. Feed `Named Attribute et_char_index` into `Group ID` and the Fill stops joining letters that touch at a corner. Text whose letters do not touch should get the same faces (vertex order may change: groups are written one after another; check snapshots).
- **Trap, also in the source:** the next step `Close Solid` (Merge by Distance, 0.00001) welds by position and would join the two letters again (hit 2). The one-line fix is not enough alone.
- Second limit: two contours of the same glyph that touch are still one group.
- Effort: S. **Verdict: adopt** - it is the direct fix for the open problem.

### 2. Merge by Distance welds by position across letters
- **Merge by Distance node** - https://github.com/blender/blender/blob/v5.2.0/source/blender/nodes/geometry/nodes/node_geo_merge_by_distance.cc - developer source.
- Version: 5.2. Inputs Geometry, Selection, Mode (All / Connected), Distance.
- What it does: `All` merges every selected vertex within the distance. `Connected` merges only along existing edges, so it cannot replace `All` in `.ET Solid`: the flipped back face and the extrusion are not connected to each other yet.
- What it gives Easy Text (text mesh): no Selection or Mode setting expresses "weld only within one letter". A recipe that does (my proposal, untested): before the weld store `rest_z = position.z`, then Set Position adds `et_char_index * k` (k larger than the depth) to z, weld, set z back from `rest_z`, remove the attribute. Coincident corners of two letters are then far apart during the weld, and the two halves of one letter move together.
- Consequences to plan for: `verify.check_mesh` counts duplicates by position over the whole mesh, so two letters that only touch will be reported; count per `et_char_index` instead. The wall vertices at the touching corner still coincide in space (fine for rendering; a 3D-print export would want a hair of shrink).
- Effort: S. **Verdict: adopt** together with hit 1.

### 3. Geometry nodes work on instance references, so a glyph could stay an instance through fill, extrude and bevel
- **foreach_real_geometry** - https://github.com/blender/blender/blob/v5.2.0/source/blender/geometry/intern/foreach_geometry.cc - developer source. Used by Fill Curve, Extrude Mesh, Flip Faces, Merge by Distance and Mesh Bevel (each node file, source). String to Curves manual: each unique character is converted once and instanced - https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/utilities/text/string_to_curves.html (search summary).
- Version: 5.2.
- What it does: these nodes modify the geometry inside each instance reference; instances stay instances.
- What it gives Easy Text (text mesh, builder): if `.ET Solid` and `.ET Bevel` ran before Realize Instances, letters could never weld to each other, and "wwww" would be built once instead of four times. Cost: outline cleaning, the clearance limit and UVs group by `et_char_index`, which shared reference geometry cannot carry per instance, so they need rework.
- Effort: L. **Verdict: note** - a structural alternative worth a design line in the order 9 answer, not the first fix.

### 4. Mesh Bevel in 5.2: Miter is a per-corner field, only two-face edges bevel, no overlap clamp
- **Mesh Bevel node and its kernel** - https://github.com/blender/blender/blob/v5.2.0/source/blender/nodes/geometry/nodes/node_geo_mesh_bevel.cc and https://github.com/blender/blender/blob/v5.2.0/source/blender/geometry/intern/mesh_bevel.cc - developer source.
- Version: 5.2 (`GeometryNodeMeshBevel`).
- What it does: four per-edge end offsets, `Miter` (bool field evaluated on face corners) with `Spread`, `Segments`, `Shape` or a `Profile` curve, outputs Vertex Face, Edge Face, Outer Edge, Mid Edge. Edges without exactly two faces are silently left unbevelled. No clamp-overlap input or parameter.
- What it gives Easy Text (text mesh): Miter was only tried as a global switch (docs/03: the geometry explodes). Because it is a corner field, it can be switched on for chosen corners only (for example concave corners above an angle) - untested, may still fail. The two-face rule explains why a welded touching corner behaves badly and is worth a verify case.
- Effort: S for the experiment. **Verdict: adapt** - try per-corner Miter once against the corner limit; keep the own clearance limit.

### 5. Manual page of Mesh Bevel: what the node leaves out compared with the modifier
- **Mesh Bevel Node** - https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/mesh/operations/mesh_bevel.html - manual (search summary only, 403 on fetch).
- Version: 5.x.
- What it does: says several modifier controls are missing and some can be rebuilt with nodes around the inputs; selected inner miters are Arc, outer miters Patch. Profile is a curve from (0,1) to (1,0).
- What it gives Easy Text (profile library and editor): confirms that the profile editor can rest on a plain curve; limit method and clamping must stay own nodes.
- Effort: none. **Verdict: note** - matches what docs/03 already records.

### 6. CC0 constant-radius bevel built on Mesh Bevel
- **baguotti/blender_constant_radius_bevel** - https://github.com/baguotti/blender_constant_radius_bevel - repository; node groups CC0, add-on code GPL-3.0-or-later.
- Version: needs 5.2 or newer (uses Mesh Bevel).
- What it does: offset per edge `d = r * tan(angle / 2)` fed into Mesh Bevel, then moves new vertices onto a true rolling-ball surface and writes analytic normals. Clamp modes Uniform / Per Edge / None. States its own fallbacks (4+ rounded edges at a vertex, mixed convex and concave corners) and up to about 1.8x the cost of the native bevel.
- What it gives Easy Text (looks, text mesh): the text rim is 90 degrees, where `tan` is 1, so the offset formula gives nothing new. The analytic custom normals are the interesting part: cleaner highlights on chrome at low Segments.
- Effort: M. **Verdict: note** - read the CC0 groups for the normals idea; no need for the offsets.

### 7. Repeat-zone rounded extrusion with captured curve normals
- **Beveling text with Geometry Nodes** (Blendergrid) - https://blendergrid.com/articles/beveling-blender-text-with-geometry-nodes - written tutorial; all rights reserved.
- Version: not stated; Repeat Zone, so 4.0+. Extrude Mesh and Repeat Zone exist in 5.2.
- What it does: capture the curve normal on the flat mesh (by matching point index), then in a Repeat Zone extrude the top repeatedly and move each ring by the difference of `radius * sin/cos` for the step angle; Merge by Distance at the end.
- What it gives Easy Text (levels, chisel looks): a recipe for stacked inset levels with their own heights, which Mesh Bevel cannot do (several rings with arbitrary inset and lift). It has no corner or overlap handling; vertex-by-normal offsets cross at sharp corners, which the own clearance limit would have to guard.
- Effort: M. **Verdict: adapt** - for "Levels" only, driven by `et_bevel_limit`; do not replace the current bevel.

### 8. Even point spacing and n-gon caps
- **Better 3D Text in Blender with Geometry Nodes** (Blendergrid) - https://blendergrid.com/articles/blender-geometry-nodes-text - written tutorial; all rights reserved.
- Version: 3.1+ (older than the 4.2 bar; kept because it is the written form of the guide's starter rig). Nodes exist in 5.2.
- What it does: n-gon fill, Resample Curve for even spacing, extrude, join the flipped original, merge.
- What it gives Easy Text (text mesh): the same pipeline as `.ET Solid`; resampling would give evenly sized side quads, useful for deform animations (bend, wave), at more vertices.
- Effort: S. **Verdict: note** - an optional "deformable" density setting, nothing else.

### 9. SDF grid route: offset for inflate and inline, fillet for soft inner corners
- **Mesh to SDF Grid, SDF Grid Offset, SDF Grid Fillet, Grid to Mesh** - https://github.com/blender/blender/blob/v5.2.0/source/blender/nodes/geometry/nodes/node_geo_sdf_grid_fillet.cc (and `node_geo_sdf_grid_offset.cc`, `node_geo_mesh_to_sdf_grid.cc`, `node_geo_grid_to_mesh.cc`) - developer source; manual https://docs.blender.org/manual/en/dev/modeling/geometry_nodes/volume/operations/sdf_grid_fillet.html (search summary).
- Version: 5.x, all present in 5.2. Fillet needs a build with OpenVDB 12.
- What it does: Mesh to SDF Grid (Voxel Size, Band Width 3) then Offset (object-space distance) and/or Fillet (Iterations; rounds concave regions only, has no radius) then Grid to Mesh (Threshold, Adaptivity).
- What it gives Easy Text (looks): puffy, inflated, melted or blob-merged text, where letters are meant to fuse. The result loses the quads, UV band, face groups and per-letter attributes, detail is bound to voxel size, and cost grows quickly as the voxel shrinks (no timing measured). Grid to Mesh adds an empty material slot (docs/03).
- Effort: M. **Verdict: adapt** - as a separate "Soft" look with its own material and a live/final voxel size, never as the bevel.

### 10. Curve to Mesh UV node group
- **quellenform/blender-CurveToMeshUV** - https://github.com/quellenform/blender-CurveToMeshUV - repository, **GPL-3.0** (ideas only).
- Version: made for 3.4; older than the bar.
- What it does: face-corner UVs along profile and path for Curve to Mesh, with a cap mask.
- What it gives Easy Text: nothing missing; the UV band is own and tested. The separate caps mask as an output is a small convenience for materials.
- Effort: S. **Verdict: no** - GPL and already covered.

### 11. Built-in UV nodes for caps and patches
- **UV Unwrap, Pack UV Islands, UV Tangent** - https://github.com/blender/blender/blob/v5.2.0/source/blender/nodes/geometry/nodes/node_geo_uv_unwrap.cc (and `node_geo_uv_pack_islands.cc`, `node_geo_uv_tangent.cc`) - developer source.
- Version: 5.2.
- What it does: Unwrap by seam field with a method menu, Margin and Fill Holes; Pack with a shape method and a target rectangle; UV Tangent gives tangent directions from a UV map.
- What it gives Easy Text (materials): planar cap UVs stay better for gradients. UV Tangent could drive anisotropic (brushed metal) shading along the side band.
- Effort: S. **Verdict: note** - take UV Tangent to the materials bucket; no change to the UV layout.

### 12. Fill and self-intersecting or overlapping outlines
- **Fonts with self-intersections not displayed correctly** and **2D Fill issue with intersecting curves** - https://projects.blender.org/blender/blender/issues/42071 , https://projects.blender.org/blender/blender/issues/104241 - developer issue tracker (search summary only; about the old fill of curve and text objects, not about the Fill Curve node).
- Version: old reports; status unchecked.
- What it does: documents that fonts with overlapping contours fill wrongly with even-odd style fills.
- What it gives Easy Text (text mesh, font robustness): the Fill Rule input is already on `.ET Solid`. A font with overlapping contours (common in variable and script fonts, unverified per font) should be tried with Non-Zero; a preset or warning could say so. Group ID per letter (hit 1) also keeps Non-Zero from uniting overlapping neighbour letters.
- Effort: S. **Verdict: note** - add one overlapping-contour font and tight negative Character Spacing to the sweep.

### 13. Chisel text products
- **Chizzle** - https://blenderartists.org/t/the-text-beveling-solution-that-actually-works/1632236.md - product announcement (commercial add-on, no licence stated; its product page refused).
- Version: not stated.
- What it does: procedural chiseled and bevelled text in Geometry Nodes.
- What it gives Easy Text (looks): shows that "chisel" is sold as a headline look of its own; a chisel preset is worth having. No method is published.
- Effort: none. **Verdict: note** - market signal only.

## Patterns in this bucket

1. **Separate before welding.** Letters stay separate only if every welding step knows about letters: Fill (Group ID), Merge by Distance, or staying as instances. Hits 1, 2, 3.
2. **Mesh Bevel gives topology, the limits are the user's job.** No clamp; every serious setup computes its own offsets. Hits 4, 5, 6.
3. **Hand-built extrusion rings are still the way to arbitrary stepped profiles**, but none of the tutorials handles sharp corners. Hits 7, 8, 13.
4. **Volumes are a look, not a bevel.** SDF rounds and fuses, and throws away topology and attributes. Hit 9, guide 3.11.
5. **Permissively licensed text-specific assets were not found.** What turned up is GPL, all-rights-reserved or paid. Hits 7, 8, 10, 13 (CC0 exception: hit 6, not text-specific).

## The guide, checked

- **1.2** Right but incomplete: the starter rig (Fill Curve N-gons, Extrude, flipped back, merge) matches `.ET Solid`, but it leaves out `Group ID`, so touching letters weld at Fill and again at Merge (hits 1, 2). "Each character is an instance" is right only until Realize.
- **1.4** Incomplete / outdated for 5.2: Mesh Bevel exists (hit 4). The curve-normal method has no miter scaling or overlap limit, and "Merge by Distance to clean sharp serif tips" does not repair rings that have crossed. `Curve Normal` / tangent cross product must still be captured before meshing.
- **1.5** Incomplete: distance-to-outline as height gives ridges only where there are vertices on the medial axis; `Subdivide Mesh / Triangulate` does not put them there, so ridges come out stepped, not razor sharp. Geometry Proximity `Edges` on the curves needs mesh edges (Curve to Mesh first, as `.ET Outline Clean` does; docs/03 lists `target_element` POINTS, EDGES, FACES only). Glare settings: not checked (other bucket).
- **1.6** Right as manual clean-up for a destructive mesh, not transferable to a live node tree (Limited Dissolve, Inset, Grid Fill, Remesh modifiers). Remesh after extrude destroys crisp text edges and UVs. Voxel remesh plus `Decimate (Planar)` is not needed here.
- **3.11** Node names right: `Mesh to SDF Grid`, `SDF Grid Boolean`, `Grid to Mesh` have source files in 5.2. It omits that the result has no UVs or face groups and that voxel size 0.02 is coarse for thin strokes at default text size (judgement, not measured). `Set Shade Smooth` is fine.

## Ideas the guide does not have

1. `Group ID = et_char_index` on Fill Curve, plus a letter-aware weld (z stagger) - hits 1, 2.
2. Fill, extrude and bevel per glyph instance: each unique glyph built once - hit 3.
3. Per-corner `Miter` field instead of the global switch - hit 4.
4. Analytic custom normals on the bevel for clean highlights at low Segments - hit 6.
5. "Levels" from a Repeat Zone of extrude-and-inset rings, width per vertex from `et_bevel_limit` - hit 7.
6. "Soft" look: SDF Offset + Fillet, letters allowed to fuse - hit 9.
7. Non-Zero fill rule as a documented fix for overlapping-contour fonts - hit 12.
8. UV Tangent for brushed metal along the side band (for the materials bucket) - hit 11.

## Duplicates

- Hit 8 repeats guide 1.2 (starter rig).
- Hit 7 repeats guide 1.4 (curve-normal repeat extrusion), with a usable sin/cos step.
- Hit 5 repeats hit 4 and docs/03 "Edge profiles".
- Hit 9 overlaps guide 3.11 (SDF nodes), used for a different purpose.

## Sources that refused or were thin

- docs.blender.org, projects.blender.org, devtalk.blender.org: 403 on every WebFetch (manual facts come from search summaries or the source).
- superhivemarket.com: 403 (Chizzle, GN Rounded Bevel).
- ladyoak.com: empty page. b3d.interplanety.org "Bordered font": Blender 3.3, not used as a hit.
- github.com/johnnygizmo/node_assets (CC0): no text or bevel groups.
- Searches that gave nothing: a written guide to quad caps for procedural text; a CC0 or MIT text bevel node group; curve boolean or offset node groups under CC0/MIT; a written SDF text tutorial; a 5.2 bug report on Mesh Bevel with text.

## All URLs in this report

https://github.com/blender/blender/blob/v5.2.0/source/blender/nodes/geometry/nodes/node_geo_curve_fill.cc
https://projects.blender.org/blender/blender/pulls/114048
https://github.com/blender/blender/blob/v5.2.0/source/blender/nodes/geometry/nodes/node_geo_merge_by_distance.cc
https://github.com/blender/blender/blob/v5.2.0/source/blender/geometry/intern/foreach_geometry.cc
https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/utilities/text/string_to_curves.html
https://github.com/blender/blender/blob/v5.2.0/source/blender/nodes/geometry/nodes/node_geo_mesh_bevel.cc
https://github.com/blender/blender/blob/v5.2.0/source/blender/geometry/intern/mesh_bevel.cc
https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/mesh/operations/mesh_bevel.html
https://github.com/baguotti/blender_constant_radius_bevel
https://blendergrid.com/articles/beveling-blender-text-with-geometry-nodes
https://blendergrid.com/articles/blender-geometry-nodes-text
https://github.com/blender/blender/blob/v5.2.0/source/blender/nodes/geometry/nodes/node_geo_sdf_grid_fillet.cc
https://docs.blender.org/manual/en/dev/modeling/geometry_nodes/volume/operations/sdf_grid_fillet.html
https://github.com/quellenform/blender-CurveToMeshUV
https://github.com/blender/blender/blob/v5.2.0/source/blender/nodes/geometry/nodes/node_geo_uv_unwrap.cc
https://projects.blender.org/blender/blender/issues/42071
https://projects.blender.org/blender/blender/issues/104241
https://blenderartists.org/t/the-text-beveling-solution-that-actually-works/1632236.md
https://github.com/johnnygizmo/node_assets
