# Research round 6: comparison across the buckets

Question (channel order 14): the second version of the owner's recreation guide
(`docs/reference/owner/blender-technical-recreation-guide-v2.md`) has 22 new sections and 3 changed ones. Which
hold for Blender 5.2 LTS, what is wrong or incomplete, what does each give Easy Text, and which sources of the
same kind fit better? Result in `docs/08-concept-upgrades.md` §3g. Reports: `bucket1_reveals.md`,
`bucket2_looks_plate.md`, `bucket3_motion_math.md`, `bucket4_volume_grids.md`, `bucket5_far_sections.md`,
`bucket6_source_audit.md`. Every node fact was checked in the Blender source at tag `v5.2.0`
(`/home/user/blender/blender`); nothing was run in Blender.

## Buckets and counts

| Bucket | Sections | Hits | Distinct URLs | Of them duplicates (round 5, the guide, each other) |
|---|---|---|---|---|
| 1 reveals and transitions | 1.14, 2.8, 3.18, 4.13, 6.11 | 14 | 14 | 5 |
| 2 looks on the letters and the plate | 1.15, 2.11, 3.19, 3.20 | 26 | 26 | 4 |
| 3 motion maths, selectors, wires and bolts | 4.3B, 4.12, 7.4, 8.4 | 18 | 18 | 10 (confirmations of the guide's own sources and of §3f ideas 4, 9, 14) |
| 4 volume grids | 3.10, 3.10B, 3.13, 3.14, 5.8, 5.9, 6.6 | 18 | 18 | 4 |
| 5 far sections | 2.10, 3.12, 3.15, 3.16, 3.17 | 13 | 13 (12 web, 1 internal) | 3 |
| 6 source audit (all 25 sections; hits are source files) | all | 15 files and groups, 115 claims | 0 web | none |
| Total | 25 sections | 104 | 89 web URLs, no URL in two buckets | 26 |

## Duplicate check (owner's rule: search again when duplicates outnumber distinct hits)

In every bucket the distinct hits outnumber the duplicates (bucket 3 is the closest, 10 of 18, because the
guide's own sources and the neon-sign reference already in the repository came back), so no bucket ran a second
round. Fetch limits as in round 5: developer.blender.org, projects.blender.org and Superhive refuse automated
fetches (403); YouTube pages gave navigation only ("page only"), so the videos' methods come from the guide's
text and from other written sources. Facts that the reports mark as unverified: the full 5.0 and 5.2 release
notes on shader repeat zones (snippets only); whether the GPU code generator emits a loop or unrolls a preserved
repeat zone; whether Set Position's Offset sees the moved positions in 5.2.

## The 25 sections, one verdict each

The source audit (bucket 6) and the topic buckets agree on every section; where a topic bucket adds a limit the
line says so. Holds 12, corrected 12, outside 5.2 1.

| Section | Verdict | The correction or the limit (path, tag v5.2.0) |
|---|---|---|
| 1.14 logo reveal | corrected | Import is "SVG as Curves" (`scripts/addons_core/io_curve_svg`); the shader reads the mask only as a stored attribute (`node_shader_attribute.cc`), not a texture of another tree; Glare Fog Glow is a compositor step. Method holds. |
| 1.15 embroidery | corrected | Nodes exist, but no node clips lines to a filled glyph (Trim Curve is Start/End only, Raycast one hit per point); about 100 lines per letter at 0.002 m. |
| 2.8 knitting, Trim Curve reveal | holds | Trim Curve Start/End are per-curve fields (`G/node_geo_curve_trim.cc`); the knit itself is not for a text tool. |
| 2.10 shader repeat zone fractal | corrected | Shader repeat zones exist in 5.2.0 as `GeometryNodeRepeatInput/Output` in the shader Utilities menu (`node_add_menu_shader.py:482`), iterations must be constant (`shader_nodes_inline.cc`), items kept as a GPU loop only for Int, Float, Bool, RGBA, Vector (`gpu_material.cc:169`); no "Exponential" Map Range mode. Not for Easy Text. |
| 2.11 surface detail | holds | Set Position moves points, UVs stay (`G/node_geo_set_position.cc`); Subdivision Surface keeps quads. |
| 3.10 clouds | corrected | Mesh to Volume has Interior Band Width, no exterior band; Volume Displace modifier still exists in 5.2. Far from a text tool. |
| 3.10B advected clouds | corrected | No Curl Noise node (Field to Grid then Grid Curl), no Expand (Grid Dilate and Erode, Grid Prune); Mesh to SDF Grid outputs an SDF grid. Grid nodes are not behind a flag. Far. |
| 3.12 OpenVDB editing | outside 5.2 | `GeometryNodeRasterizePoints` is absent at v5.2.0 and present at v5.3.0; 5.2 offers Points to Volume, Points to SDF Grid, Mesh to Volume. Flips to "holds" if 5.3 becomes the target. |
| 3.13 Distribute Points in Volume | corrected | Input is Mode (Random, Grid), not Method; Spacing is a vector. Far; the dust look is the usable part. |
| 3.14 smoke | holds | Node names hold; a simulation, stateful; far. |
| 3.15 eyeball | corrected | Curve Circle input is Resolution, not Resample; Matrix socket and nodes exist (`DNA_node_types.h:103`, `node_fn_*matrix*.cc`). Not for Easy Text as a model; the per-letter matrix technique transfers. |
| 3.16 crawling vines | holds | Caveat: sample the face index with the nearest point, then Sample Index, or corners stretch. Transfers as "grow along the letters". |
| 3.17 slime mold | holds | Simulation zone; per-frame state; "needs bake" class only. |
| 3.18 freezing | corrected | Principled sockets are Transmission Weight and Subsurface Weight/Radius (no Subsurface Color); the volume shell rebuilds the mesh. A look, not a reveal. |
| 3.19 hole patterns | corrected | Mesh Boolean solvers are Exact, Float, Manifold with Float the default (`G/node_geo_boolean.cc:296-318`); Surface Deform and Shrinkwrap are modifiers. |
| 3.20 Mesh Bevel | corrected | The node is Mesh Bevel; Offset, not Width; no Clamp Overlap; Miter (per corner) and Spread (inner arc miters only) change the corner fill, not the width; the kernel never sets `limit_offset`, so the node has no clamp at all (`mesh_bevel.cc`, `bmesh_bevel.cc`). |
| 4.3B Fraction loops | corrected | Fraction is `x - floor(x)` (`gpu_shader_common_math.glsl`, `BLI_math_base.hh`): negative time already wraps; the Floored Modulo advice is for Modulo. The closed form for the engine's Loop finding follows (bucket 3). |
| 4.12 modulo selections | holds | `.ET Layers` already has Step and Offset; new: width (Less Than), mirror (Absolute), row parity (`et_line_index`). |
| 4.13 self-building surfaces | holds | Split Edges breaks the closed letter solid and its per-letter weld; fits the plate, or a second mesh with a cross-fade. |
| 5.8 curl flow fields | holds | Grid Curl exists; the noise must feed a Vector socket. Far; the particle push is the usable part. |
| 5.9 liquid glass molecules | corrected | No SDF Grid Filter and no Gaussian: SDF Grid Mean, Median, Laplacian, Mean Curvature, Fillet. Far; the SDF join is the usable part. |
| 6.6 melting | holds | Grid Gradient has no Z socket (zero it in the field first); advection in a zone is stateful. |
| 6.11 press / squish | holds | Stateless with Raycast or Geometry Proximity; only hysteresis needs a zone. |
| 7.4 lightning | holds | Geometry part holds; the compositor part was not checked. |
| 8.4 repeat zone, sagging wires | holds | The sag is a closed form (parabola from Frame's formula); a zone is needed only for iterated geometry. |

## Where the buckets agree (the tree: hits → patterns → ideas)

1. **Stateless first, bake second.** Each topic bucket sorted its recipes the same way: write-on, press, tile build
   on the plate, melt by backward sampling, dust by a curl push, growth by a fixed count are functions of the
   per-letter weight and the stored attributes; drips, springs, slime mold and grid advection keep state and
   belong to the "needs bake" class of §3f idea 3 (buckets 1, 4, 5).
2. **Volume and SDF detours stay looks with a cross-fade.** Grid to Mesh and Volume to Mesh return a mesh without
   UVs or attributes (`G/node_geo_grid_to_mesh.cc`); every grid recipe ends there (buckets 1, 2, 4, 5, 6).
   Round-5 pattern 8 holds.
3. **The per-letter weight carries every reveal at glyph resolution; an edge through a letter needs a per-vertex
   value the engine does not write.** Bucket 1 (glow band), bucket 3 (path text per point), bucket 5 (growth
   along the outline) all want a per-vertex or per-curve front. One new engine output would serve all three.
4. **Mesh Bevel has no clamp, anywhere.** Node, kernel, manual and the bevel add-ons agree; Miter is a corner-fill
   choice. `.ET Bevel`'s per-vertex width limit is the right shape, and order 13's hairline spots are a PC test,
   not a Miter setting (buckets 2 and 6, the local session's measurement).
5. **Loops are a periodic phase with a floor-based wrap; a clamp before the wrap breaks the period.** The engine's
   Loop finding has a closed form: `FRACT(u)` on the unclamped time for Loop, `PINGPONG(u, 1)` for Ping-Pong,
   the clamp only for Once (bucket 3).
6. **Everything the guide names exists in 5.2.0 except Rasterize Points, and nothing sits behind a flag.** Grid
   nodes draw unconditionally (`node_add_menu_geometry.py:1072-1074`, no volume flag in `rna_userdef.cc`);
   shader repeat zones exist with constant iterations (buckets 4, 5, 6).
7. **The guide's methods hold; its names do not.** Of 115 claims in the audit, 85 are present as written; the
   corrections are socket and menu names (Offset, Interior Band Width, Transmission Weight, Mode, Resolution,
   three Boolean solvers, SDF Grid Mean) and three missing things (Width, Clamp Overlap, SDF Grid Filter).

## Where they differ

- 1.15: bucket 6 says "holds" (every node exists), bucket 2 says "corrected" (the clip step has no node, and the
  cost). The line above takes bucket 2's view, because a recipe that cannot be built as written is not "holds".
- 3.17: bucket 5 says "outside the live frame", bucket 6 "holds". Both mean the same: the nodes exist, the effect
  is a bake. The line says holds, bake class.
- Growth along the letters: round 5 (idea 9) grows by Shortest Edge Paths Total Cost on the edge graph, the guide
  (3.16) by iteration on the surface in a repeat zone. Bucket 5 keeps both and prefers the one that stays cheap;
  the cost threshold needs no zone.
- The Loop fix: bucket 3 recommends the periodic form (delayed letters move before their start) and names the
  hold form as "not a loop". This is the owner's call (question 5 in §3g).

## What this round adds to round 5

New ideas (not in §3f): the Loop closed form with a headless check; a pattern selector (width, mirror, row
parity); a stateless press exit; a per-vertex front attribute for edges and glow through a letter; the plate
perforation by face deletion on a hex or square grid with a letter mask; wires and bolts without a zone for
the neon sign; one Matrix per letter (Combine Transform, Transform Point); a front-cap displacement look after
the UV step with a rest store; stateless melt by backward SDF sampling; the Mesh Bevel facts for docs/03.
Confirmed with a concrete build: write-on by End = w, growth along the letters, path text on a cyclic curve,
surface text by Sample Nearest Surface with the face index. Parked with a reason: the stitch look (cost), tile
build on the solid, shader repeat-zone looks (compile-time test first), Rasterize Points (5.3 only).
