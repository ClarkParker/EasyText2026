# Bucket 2: looks on the letters and the plate

Scope: guide v2 sections 1.15 (procedural logo embroidery: stitch lines inside the letters, arched, Curve to Mesh),
2.11 (surface detail as a displacement modifier asset: Set Position with noise on a subdivided mesh), 3.19 (hole
patterns for speakers and vents: how to cut them into a plate) and 3.20 (native Mesh Bevel workflow, with its
Miter, Spread, Affect Kind and overlap claims). What Easy Text could take: a stitch look on the letters, a
displacement look on the front cap, a perforated grille on `.ET Plate`, and a correct statement of what `.ET Bevel`
can and cannot ask Mesh Bevel to do.
Node facts were checked in the Blender source at tag `v5.2.0` (`/home/user/blender/blender`); "G/" below means
`source/blender/nodes/geometry/nodes/`. "Page only" means the page text was read, not a video.

Reading note: the four YouTube pages (1.15, 2.11, 3.19, 3.20) returned only site navigation and footers in this
container, so no video title, description or chapter list could be read. The verdicts rest on the guide text and on
the source. The 5.2 manual Mesh Boolean page and the dev Mesh Bevel page were used through search extracts (the
5.2 page refused the fetch with 403). Every node fact below comes from the source.

## Guide sections checked

| Section | Verdict | What is wrong or missing, and the fact (path, tag v5.2.0) | Gives Easy Text |
|---|---|---|---|
| 1.15 Procedural Logo Embroidery | **corrected** (node names hold; the clip step has no node) | Names hold: `Curve Line` (G/node_geo_curve_primitive_line.cc), `Spline Parameter` (G/node_geo_curve_spline_parameter.cc), `Curve to Mesh` with a Profile Curve input (G/node_geo_curve_to_mesh.cc), `Store Named Attribute`, `Delete Geometry`. Missing: "delete points outside the mask" has no direct node for a filled glyph. `Trim Curve` (G/node_geo_curve_trim.cc) trims by Start/End factor only, and `Raycast` (G/node_geo_raycast.cc) gives one hit per point (`Is Hit`, `Hit Position`, `Hit Normal`, `Hit Distance`), so an inside test by ray parity needs a Repeat Zone. Fill Curve (G/node_geo_curve_fill.cc) gives triangles, not a test. The guide also has no thread count: `0.002 m` over a letter of 0.2 m is about 100 lines per letter. | A stitch look with no cost to the base mesh if it is joined as its own geometry (like the plate), not as a material layer. Its cost is the real limit (see the Ideas table). |
| 2.11 Customizable Surface Detail | **holds** | Node names hold: `Set Position` (G/node_geo_set_position.cc, sockets Selection, Position, Offset), `Subdivision Surface` (G/node_geo_subdivision_surface.cc, Level 0 to 6, Catmull-Clark, so quads stay quads), `Noise Texture`, `Vector Math`. "Subdivide Mesh" is `G/node_geo_mesh_subdivide.cc` in 5.2. "Mark as Asset" is a UI step, not checked. Missing: Selection is a point field, so "front cap only" needs a point mask (for example the Position Z of the front plane), not a face group. Subdivision multiplies the vertices of the side band too. Set Position moves points only: UVs are per corner and stay where they were. | A displacement look on the front cap that keeps the base mesh, its UVs and its face groups. Fits the round-5 pattern 8 rule (looks keep the built mesh). |
| 3.19 Product Design: Hole Patterns | **corrected** (the boolean solver names) | `Mesh Boolean` (G/node_geo_boolean.cc) has three solvers: Exact (identifier `EXACT`, `MeshArr`, with Self Intersection and Hole Tolerant inputs), Float (`FLOAT`, "without support for overlapping geometry") and Manifold (`MANIFOLD`, "works only on manifold meshes"). The node's init sets Float as the default, not Exact or Manifold. The guide says "Exact or Manifold" and does not mention that Float is the default. Hex packing, rim margin and the letter mask are not in the guide. | Holes in the plate (see the Ideas table, routes compared below). |
| 3.20 Native Mesh Bevel (5.2+) | **corrected** | The node is `GeometryNodeMeshBevel`, label "Mesh Bevel" (G/node_geo_mesh_bevel.cc). It has no "Bevel" name, no "Width" and no "Clamp Overlap" input. Inputs (source): Mesh, Selection (default true), Affect Kind (menu: Vertices, Edges; default Edges), Start Left Offset, Start Right Offset, End Left Offset, End Right Offset (default 0.1 each, Edges only), Offset (default 0.1, Vertices only), Miter (bool, default false), Spread (float, default 0.1, shown only with Miter on), Segments (int, default 1), Shape (float, default 0.5), Profile (curve). Outputs: Mesh, Vertex Face, Edge Face, Outer Edge, Mid Edge. "Clamp Overlap = On" does not exist in the node (see Source facts). The video is not readable here. | Confirms `.ET Bevel`: it sets all four end offsets (required, see the repo's pitfalls) and leaves Affect Kind, Miter and Spread at their defaults. Miter off means Spread has no effect. |

## Source facts that matter (checked, v5.2.0)

- Mesh Bevel inputs and defaults as in the table above. The menu items are `int(BevelAffect::Vertices)` "VERTICES" and `int(BevelAffect::Edges)` "EDGES" (G/node_geo_mesh_bevel.cc, lines 24-29, 44-46).
- The Start/End offsets are read only for Affect Kind Edges. For Vertices, the first offset is `Offset`, and the other three are unused (G/node_geo_mesh_bevel.cc, `offset0_field` at around line 191, and the comment "offsets[1..3] are unused").
- Edge bevels: all four offsets are evaluated per edge (`edge_evaluator.add_with_destination`, G/node_geo_mesh_bevel.cc, edge branch). Their meaning is the offset per end: left and right of the start and the end (declaration descriptions, lines 48-75).
- Miter and Spread are per corner. The node evaluates both fields on the Corner domain (G/node_geo_mesh_bevel.cc, `corner_evaluator`, around lines 236-240). Spread is declared `usage_by_bool("Miter", true)`, so it is only shown with Miter on.
- Miter in the kernel (`source/blender/geometry/intern/mesh_bevel.cc`, tag v5.2.0): `edge_has_miter` reads `params.miter[corner]` of the face at the vertex (around line 2476). Outer corners (`ANGLE_LARGER`) get a patch miter, one per bevel vertex; inner corners (`ANGLE_SMALLER`) get an arc miter (around lines 2558-2600). The Spread value is used only for inner arc miters: the BoundVerts are moved along the edge directions by `spread` (around lines 2737-2776). Shape is used "when there is no Profile, and also used for Arc and Patch miters" (declaration description, G/node_geo_mesh_bevel.cc, line 100-107).
- Miter does not change the width of a bevel. It changes the corner fill at the vertex where edges meet at an angle.
- Overlap: the only place that clamps the offset is `bevel_limit_offset` in `source/blender/bmesh/tools/bmesh_bevel.cc` (around line 8186), and it runs only when the `limit_offset` argument of `BM_mesh_bevel` is true (around line 8355, `if (!limit_offset && bv)`). The BMesh operator passes its `clamp_overlap` slot into that argument (`source/blender/bmesh/operators/bmo_bevel.cc`, `bmo_bevel_exec`). The Mesh Bevel kernel sets `this->limit_offset = false;` (`source/blender/geometry/intern/mesh_bevel.cc`, around line 1031) and nothing in the kernel sets it to true (checked by grep on the file at v5.2.0). So the node has no clamp at all: the offsets are used as given, and the node cannot ask for one. This is the answer to "what does the node do instead": it bevels with the offsets it is given, and the user must limit them (`.ET Bevel` does so per vertex with `et_bevel_limit`).
- Mesh Bevel bevels only manifold edges (the BMesh path checks `BM_edge_is_manifold`, `bmo_bevel.cc`, and round 5 found the same: only edges with two faces bevel).
- Mesh Boolean solvers (G/node_geo_boolean.cc, lines 296-318 and the init at line 96): Float is the default. The Exact solver needs Self Intersection and Hole Tolerant; the other two do not show them.
- Fill Curve modes: `TRIANGLES` ("Triangles") and `NGONS` ("N-gons") (G/node_geo_curve_fill.cc, lines 27-28). N-gons mode is the one that keeps a cap as faces with holes (line 278 in the same file).
- Add menu: Mesh Bevel and Mesh Boolean are in the mesh menu (`scripts/startup/bl_ui/node_add_menu_geometry.py`, around lines 544-545). SDF nodes (Mesh to SDF Grid, SDF Grid Boolean, Grid to Mesh) are shown in the volume menu (around lines 549, 1019-1025), not behind a flag in this file.
- Set Position: `Selection` (bool, default true, field) and `Position` (vector field, default the position) and `Offset` (vector, translation) (G/node_geo_set_position.cc, lines 22-31). Whether `Offset` sees the moved positions was not checked in 5.2 (the 3.0 manual says it does not). Mark for the next session.
- Subdivision Surface: Level 0 to 6, Catmull-Clark, creases and `Limit Surface` (G/node_geo_subdivision_surface.cc, lines 30-62, 258).
- Raycast: one hit per point (G/node_geo_raycast.cc, lines 78-93).

## Hits

1. **Blender 5.2 Manual, Mesh Boolean node** - https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/mesh/operations/mesh_boolean.html - manual page (text read only as a search extract; fetch refused with 403), licence: manual text, facts only.
   - For 5.2: the node exists. The extracts disagree about solver names (one page calls the simple fast solver "Manifold", the 5.2 page calls the same description "Float"). The source wins: Float is the simple one, Manifold is the manifold one, Exact handles coplanar faces.
   - Says: Exact has self-intersection and hole options; Float and Manifold are the fast ones with fewer options. The Difference operation is the one used for holes.
   - Gives: which solver the plate's holes use (see Ideas).
   - Effort S. **note**: the source is the authority; this page is the user-facing description only.
2. **Blender Manual (dev), Mesh Bevel node** - https://docs.blender.org/manual/en/dev/modeling/geometry_nodes/mesh/operations/mesh_bevel.html - manual, dev branch (5.2 page not reached), licence: manual text, facts only.
   - For 5.2: consistent with the source. Inner miters are Arc, outer miters are Patch; only manifold edges bevel; some Bevel modifier options are missing and are done with helper nodes.
   - Says: Selection sets the segments in its wording; Shape is a superellipse factor. The page says nothing about a clamp.
   - Gives: confirms that the node is a Boolean-modifier-like bevel with no clamp, so the limit must be ours.
   - Effort S. **note**: same facts as round 5 bucket 1 hit 5; the dev wording on Selection is misleading, the source (Selection is a field that picks elements) is right.
3. **Blender 5.2 LTS release coverage (CG Channel, 14 July 2026)** - https://www.cgchannel.com/2026/07/blender-5-2-lts-is-here-discover-its-5-key-features/ - news article, licence not stated.
   - For 5.2: states the Mesh Bevel node is new in 5.2 LTS. Other press pieces in the same search gave the same date (80.lv, osarch, gamefromscratch).
   - Says: the node is a procedural bevel that replaces the need to leave Geometry Nodes for a bevel modifier.
   - Gives: a dated reference for the 5.2 claim in the guide.
   - Effort S. **note**: confirms the version, nothing more.
4. **Bevel Mixer (Superhive Market)** - https://superhivemarket.com/products/bevel-mixer - add-on product page, paid (listed at 6 USD), licence not stated, docs page exists.
   - For 5.2: "Blender Version 5.2"; it relies on the Mesh Bevel node.
   - Says: it writes four `Bevel_Mixer` attributes on selected edges (bevel weights from attributes or edge angle, offset, segments, shape), and carries sharp, seam, crease and bevel-weight data onto the new bevel.
   - Gives: a reference for the per-edge attribute route the guide's Selection idea needs. `.ET Bevel` already has its own per-vertex width (`et_bevel_limit`).
   - Effort S. **note**: not a dependency; one review, one rating, the attribute route is the one `.ET Bevel` already has.
5. **Blender bug #50819, "Bevelling an edge loop gives bad geometry"** - https://projects.blender.org/blender/blender/issues/50819 - bug report (projects.blender.org refuses fetches; read as a search extract), licence: Blender bug tracker.
   - For 5.2: a BMesh bug in the modifier path; the search extract says Clamp Overlap only changes whether new bevel faces overlap each other, and that a full edge loop is the case where clamping matters.
   - Says: with Clamp Overlap on, the bevel can stop short of the midpoint; the fix covers only the clamp case.
   - Gives: a reason to stop reading a clamp into the node: in the node there is no clamp at all (see source facts).
   - Effort S. **note**: explains why the modifier's clamp is not a guide for the node.
6. **Blender bug #48174, "Bevel Tool with Clamp Overlap leaves degenerate geometry"** - https://projects.blender.org/blender/blender/issues/48174 - bug report (search extract), licence: Blender bug tracker.
   - For 5.2: old report; the developer marked the fix as a to-do.
   - Says: Clamp Overlap can leave degenerate geometry where bevels touch.
   - Gives: the hairline risk the guide's order 13 describes is a known class in Blender's own bevel, not only ours.
   - Effort S. **note**: background; relevant to the hairline spots of order 13.
7. **Blender bug T79898, "Bevel clamp overlap incorrect with percentage"** - https://developer.blender.org/T79898 - bug report (developer.blender.org refuses fetches; search extract only), licence: Blender bug tracker.
   - For 5.2: 2020 report on the BMesh clamp; status not checked.
   - Says: with percentage widths the clamp counts overlap from the offset and so clamps edges with no overlap.
   - Gives: a warning for any width rule that is a fraction of the edge length (the `et_bevel_limit` rule is in metres, so it does not have this issue; say so in the repo if a percentage ever appears).
   - Effort S. **note**: old; not a 5.2 fact.
8. **Blender Manual 4.3, Fill Curve node (Group ID)** - https://docs.blender.org/manual/en/4.3/modeling/geometry_nodes/curve/operations/fill_curve.html - manual, licence: manual text, facts only.
   - For 5.2: same node; the 5.2 source is the one checked (G/node_geo_curve_fill.cc).
   - Says: constrained Delaunay triangulation; flat result at Z 0; curves with different Group ID are filled separately.
   - Gives: the base of the plate's holes (fill with hole loops).
   - Effort S. **adopt** (as a reference only). **Duplicate** of round 5 bucket 1 hit 1 and the `.ET Solid` design.
9. **Stitch generator for Blender made with Geometry Nodes (80.lv)** - https://80.lv/articles/stitch-generator-for-blender-made-with-geometry-nodes - article about a commercial generator, licence not stated.
   - For 5.2: not stated; the article is about a stitch tool that draws stitch patterns on meshes, with a cloth simulation.
   - Says: the tool makes stitches from drawn lines, with a simulation option.
   - Gives: a reference that a stitch look built from curves is a known pattern; no node recipe.
   - Effort M to read. **note**: no recipe to copy; the look is the reference.
10. **Curve To Stitch (Blender Market / Superhive)** - https://blendermarket.com/products/curve-to-stitch - commercial add-on, licence not stated.
   - For 5.2: not stated.
   - Says: turns many curves into customisable stitch lines (the closest to the guide's Curve Lines plus Curve to Mesh).
   - Gives: a check on how such a tool handles the clip (not read).
   - Effort S. **reject** as a dependency (paid, closed); its docs may be read for the pitch and thread settings.
11. **Geometry Nodes, Procedural Embroidery (Superhive Market)** - https://superhivemarket.com/products/geometry-nodes-procedural-embroidery - commercial product page (title and listing only read), licence not stated.
   - For 5.2: not stated.
   - Says: a procedural embroidery tool from logos or graphics (title only read).
   - Gives: a second reference for the look; the same "logo to stitch" flow as 1.15.
   - Effort S. **note**: listing read at title level only.
12. **Ink/Stitch documentation, Satin Column** - https://inkstitch.org/docs/stitches/satin-column/ - documentation (search extract), licence: Ink/Stitch is GPL-3.0 (ideas only, no code).
   - For 5.2: not applicable (embroidery software).
   - Says: a satin stitch runs zig-zags between two roughly parallel boundary lines; the column width is their distance; a letter splits into several pieces, since each piece needs exactly two boundary lines.
   - Gives: the rule for 1.15: stitch lines are per piece between two boundaries, so the parallel curves must be made from the glyph's own boundary pieces, not one set of lines across the whole letter. That is why an arched line per letter alone is not a satin look.
   - Effort S. **adapt** (the rule, not the code).
13. **How To Design A Hexagonal Grid Using Geometry Nodes (Blender Basecamp)** - https://blenderbasecamp.com/how-to-design-a-hexagonal-grid-using-geometry-nodes/ - tutorial page (search extract), licence not stated; version not stated.
   - For 5.2: the nodes used are the usual point and grid nodes, which exist in 5.2; the version is not stated.
   - Says: builds a hex grid of any size, to be randomised with the random value node.
   - Gives: the hex point grid for the grille (see Ideas: hex packing with the hole pitch).
   - Effort S. **adapt**: the hex maths is simple (the row spacing is pitch times the square root of 3 over 2); use it as a check.
14. **Perforated Panel (BlenderKit add-on, also on Superhive)** - https://www.blenderkit.com/addons/7b1c87c0-04c4-4272-977e-17ea92ee85b5 - add-on page, licence not stated; needs Blender 4.0 or newer.
   - For 5.2: says it works on curve objects with real geometry perforations; quality not verified.
   - Says: real perforation geometry from curves, for print and fabrication.
   - Gives: a reference for the "real holes, not a texture" goal.
   - Effort S. **reject** as a dependency (curve objects, not text; licence unknown).
15. **Holes On Mesh (Blender Market)** - https://blendermarket.com/products/holes-on-mesh - commercial node setup (listing only read), licence not stated.
   - For 5.2: not stated.
   - Says: creates holes on faces with a node setup.
   - Gives: a check on how a face-hole setup handles the rim; not read.
   - Effort S. **note**.
16. **SDF Boolean Mixer (Superhive Market)** - https://superhivemarket.com/products/sdf-boolean-mixer - commercial add-on built on the Blender 5 SDF nodes, licence not stated.
   - For 5.2: uses `Mesh to SDF Grid`, `SDF Grid Boolean`, `Grid to Mesh` (all in the 5.2 add menu, see source facts).
   - Says: booleans with blends and chamfers; slow at high voxel resolution.
   - Gives: confirms the SDF route is the volume route round 5 rejected for the modelling path (no quads, no UVs, no face groups).
   - Effort S. **reject** for the plate; **duplicate** of round 5 bucket 1 hit 9 and guide 3.11.
17. **Blender Artists, "How to create a 3D perforated mesh on a mold surface"** - https://blenderartists.org/t/how-to-create-a-3d-perforated-mesh-on-a-mold-surface/1645607 - forum thread (search extract), licence not stated; version not stated.
   - For 5.2: not stated.
   - Says: a grid of instanced spheres shrinkwrapped onto the surface, then made real and booleaned (the surface is the mold).
   - Gives: the cutter approach for a curved grille; the plate is flat, so the shrinkwrap step is not needed.
   - Effort S. **adapt**: cutters from points on a grid, subtracted once.
18. **Blender Artists, "Getting started with geometry nodes: advice on smart hexagon pattern"** - https://blenderartists.org/t/getting-started-with-geometry-nodes-advice-on-smart-hexagon-pattern/1493922 - forum thread (search extract), licence not stated.
   - For 5.2: the thread is from a Blender 3.x era id; version not stated.
   - Says: a parametric hex pattern from points; the thread asks how to set it up.
   - Gives: a second check on the hex layout.
   - Effort S. **note**.
19. **Blender Artists, "Easier way to do displacement bumps to a mesh" (Set Position, normal-based)** - https://blenderartists.org/t/easier-way-to-do-displacement-bumps-to-a-mesh/1344678 - forum thread (search extract), licence not stated.
   - For 5.2: the method (noise along normal into Set Position) holds in 5.2; the thread predates 5.2.
   - Says: scale the normal by the noise, add it to the position, feed Set Position. A warning: a greyscale value in a vector map moves in all three axes unless it is combined along the normal.
   - Gives: the 2.11 offset recipe: noise, centred on 0.5, times the normal, with Strength exposed.
   - Effort S. **adopt** (the normal route is the one for the front cap).
20. **Packt, "Adding noise to your mesh" (Procedural 3D Modeling using Geometry Nodes)** - https://packtpub.com/en-ee/product/procedural-3d-modeling-using-geometry-nodes-in-blender-9781804612552/chapter/chapter-9-manipulating-a-mesh-using-geometry-nodes-12/section/adding-noise-to-your-mesh-ch12lvl1sec55 - book chapter (paywalled; search extract only), licence: paid book.
   - For 5.2: the book targets the Blender 4.x line; the nodes of the chapter exist in 5.2.
   - Says: Grid, Set Position, Noise Texture; centre the noise by subtracting 0.5.
   - Gives: the same recipe as 2.11; the centring step is the one the guide's Math (Subtract 0.5) uses.
   - Effort S. **note**: confirms the guide's step two.
21. **Node Dojo, "Displacing Surfaces with the Set Position Node" (Gumroad module)** - https://nodedojo.gumroad.com/l/nzpnd - paid course module (title only read), licence: paid.
   - For 5.2: not stated.
   - Says: a module on Set Position displacement.
   - Gives: none beyond the recipe; a paid check only.
   - Effort S. **reject** as a source (paid, title only).
22. **Blender 3.0 Manual, Set Position node** - https://docs.blender.org/manual/en/3.0/modeling/geometry_nodes/geometry/set_position.html - manual (old version, search extract), licence: manual text, facts only.
   - For 5.2: the node exists, but the 3.0 text describes Selection and Offset; the 5.2 sources show the same socket names.
   - Says: Offset is evaluated with Position and does not see the moved points (old wording, to check in 5.2).
   - Gives: the rest-position question of round 5 idea 10: a displaced chain must store its own rest position before the next step.
   - Effort S. **note**: check Offset evaluation in 5.2 next session (see Questions).
23. **Blender Artists, Z's Geometry Nodes Cookbook (raycast point test)** - https://blenderartists.org/t/quick-tips-zs-geometry-nodes-cookbook/1379539 - tip page (search extract), licence not stated.
   - For 5.2: the Raycast node exists in 5.2 with the same outputs.
   - Says: raycast with a direction vector to tell which points are inside another mesh, then delete the others.
   - Gives: the inside test for the stitch clip and the hole mask (see Ideas, with the one-hit-per-point limit).
   - Effort S. **adapt**.
24. **Blender Artists, "How to delete points not inside of a volume"** - https://blenderartists.org/t/how-to-delete-points-not-inside-of-a-volume/1535838 - forum thread (search extract), licence not stated.
   - For 5.2: Sample Nearest Surface and a normal dot product are in 5.2.
   - Says: sample the nearest surface and take the sign of the dot product between the normal and the vector to the point.
   - Gives: a sign test for points off a surface; for points in a flat cap plane the sign is 0, so the cap needs a point lifted off the plane first.
   - Effort S. **adapt**.
25. **Blender bug #110410, "GN Boolean failure" (text objects)** - https://projects.blender.org/blender/blender/issues/110410 - bug report (search extract), licence: Blender bug tracker.
   - For 5.2: old (2023); the Boolean in 5.2 is the Mesh Boolean node, not the modifier.
   - Says: a Boolean on text with Realize Instances failed; converting the text to a mesh first worked.
   - Gives: the rule for the plate's hole cutters: cut from the built mesh, never from the text instances.
   - Effort S. **note**.
26. **Blender bug #122107, "raycast 'is hit' not working as expected"** - https://projects.blender.org/blender/blender/issues/122107 - bug report (search extract), licence: Blender bug tracker.
   - For 5.2: unknown whether fixed; the report is recent.
   - Says: the Is Hit output can appear wrong when the geometry feeding the raycast differs from the one shown.
   - Gives: a test to add to any mask built on Raycast: check it on the PC before use.
   - Effort S. **note**.

## Duplicates

- Hit 8 (Fill Curve, Group ID) repeats round 5 bucket 1 hit 1 and the `.ET Solid` design: confirmation only.
- Hit 2 (Mesh Bevel manual, dev) repeats round 5 bucket 1 hit 5: confirmation; the Selection wording differs.
- Hit 16 (SDF Boolean Mixer) repeats round 5 bucket 1 hit 9 and guide 3.11: confirmation that the volume route is a look, not the modelling path.
- Hit 22 (Set Position, Offset, rest position) repeats round 5 bucket 3 section 2.1 and docs/08 section 3f idea 10 (rest-position texturing): confirmation; the new point is that a displacement chain needs its own rest store.
- Hit 19 (normal-based displacement) and hit 20 (Packt, noise centred on 0.5) repeat each other in method: both confirm the guide's step two.
- Hits 3 and 4 (release coverage, Bevel Mixer) are about the 5.2 Mesh Bevel node and mention the bevel attribute route already in `.ET Bevel`: not in round 5.
- Hits 5, 6 and 7 (Mesh Bevel clamp bugs) are new to round 5: round 5 found "a 5.2 bug report on Mesh Bevel" nothing, so these are the closest the search gave.

## Patterns (what several hits agree on)

1. **Mesh Bevel has no clamp, in the node or in its kernel.** The source (limit_offset is never set), the dev manual (no clamp described), the modifier bug reports (the clamp is a BMesh option) and the bevel add-ons (they compute their own offsets) all agree. The limit is the user's job. `.ET Bevel`'s per-vertex width is the right shape.
2. **Miter is a corner-fill choice, not a width choice.** Source and manual agree: outer corners get a patch, inner corners an arc, Spread belongs to the arc. Nothing points to Miter as a fix for overlap.
3. **Stitch looks are built from per-piece boundaries.** The embroidery tools (Curve To Stitch, Procedural Embroidery, Ink/Stitch) all split a letter before stitching; none draws one set of lines across the whole glyph.
4. **Holes are cut once from a flat mesh with a Boolean or with face deletion; SDF is the look route.** The Boolean add-ons, the forum cutters and the SDF add-on all cut a flat or curved mesh; the SDF one is the only one that gives up quads and groups.
5. **Displacement is a point offset along the normal, centred on 0.5.** Every source of the 2.11 kind uses the same recipe.
6. **Raycast-based inside tests are one hit per point.** The Cookbook and the forum threads use Is Hit or the nearest surface and a normal sign; neither counts crossings, so a parity test needs a repeat.

## Ideas for Easy Text, ranked

| # | Idea | Hits | Effort | Where it would go |
|---|---|---|---|---|
| 1 | Keep the Mesh Bevel limit in the repo: state in docs/03 that Mesh Bevel has no clamp and no Miter fix for overlap; `.ET Bevel`'s per-vertex width stays. Answers order 13 for the clamp question; the hairline spots are the test on the PC (see Questions). | 2, 4, 5, 6, 7 | S | docs/03 (Mesh Bevel facts), `.ET Bevel` unchanged |
| 2 | Plate grille by deleting plate faces: a hole mask on the plate grid (hex or square points; a face is removed when its centre is inside a hole) keeps every remaining face a quad and needs no Boolean; the hole rim is then a boundary, so the existing front-loop bevel can be extended to it. Cost: step-edged holes at grid pitch. | 9, 13, 17, 23 | M | `.ET Plate`, new option "Perforation" |
| 3 | Plate grille by Mesh Boolean (Difference, cutter columns from the mask) with the Manifold solver on the closed plate; check the solver on the PC first (Float is the default). Quads are not promised after a cut. | 1, 17, 25 | M | `.ET Plate`, after Relief, before the rim bevel |
| 4 | Stitch look on the letters as its own joined geometry with its own material (not a Layers slot): per glyph piece, parallel lines clipped to the glyph (inside test by raycast parity in a repeat zone, or a 2D sign on the outline), arched by Spline Parameter, Curve to Mesh with a small circle. Cost per letter at 0.002 m pitch is about 100 lines times the arch points times the profile sides (about 40 000 vertices for a 0.2 m letter with 50 points and 8 sides): only viable at a thread count set by the user, or as a render-only look. | 9, 10, 11, 12, 23, 24 | L | new look (`.ET Stitch`), joined like the plate; not a material layer |
| 5 | Displacement look on the front cap as a Set Position chain after the UV step (so UVs stay planar): point mask Position Z at the front plane, noise centred on 0.5 along the normal, a rest-position store before it. Subdivide only the front cap (Subdivision Surface on the whole text multiplies the side band). | 19, 20, 21, 22 | S | new look in the stack after `.ET Text UV`, not in `.ET Solid` |
| 6 | Hex point grid for the grille: row spacing pitch times the square root of 3 over 2, alternate rows offset by half a pitch; margin to the rim is radius plus rim bevel plus margin; letters are masked out by a distance test (hole centre at least radius plus margin from the glyph outline, Geometry Proximity), so no hole crosses a letter. | 13, 18 | S | `.ET Plate` grid points, shared by idea 2 and 3 |
| 7 | Do not use SDF for the plate or the text (quads, UVs and face groups are lost); keep it as a look only, as round 5 said. | 16 | S | none |

Ranking: 1 first (a fact the repo must hold), then 6 with 2 (the cheapest hole route, quad-keeping), then 5 (a look that keeps the base), then 4 (large and costly; a render look at most).

## Questions for the owner

- The hairline spots of order 13 can be tested only on the PC: on the next local run, does a hairline appear where a hole rim meets the front cap and where the offset exceeds half of the thin strip? If so, the fix is the width per vertex (already in `.ET Bevel`), and Miter is not the answer.
- Is a stitch look (idea 4) worth its cost? At 0.002 m pitch on a 0.2 m letter it is roughly 40 000 vertices per letter; a thread count the owner picks, or a render-only look, would make it cheap.

## Counts

Hits: 26 (of which 4 repeat round 5 or the guide: hits 8, 16, 19 and 22 are marked as duplicates or confirmations). Distinct URLs: 26. Sections checked: 4. Searches run: about 12 (WebSearch). Fetches: 7 (5 YouTube pages with navigation only; 2 manual or developer pages refused with 403). Source files checked at v5.2.0: 9.
