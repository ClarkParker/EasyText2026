# Bucket 4: volume grids in Blender 5.2 (clouds, smoke, flow fields, melting)

Scope: guide v2 sections 3.10, 3.10B, 3.13, 3.14, 5.8, 5.9 and 6.6: clouds from volumes, grid advection,
distributing points in volumes, procedural smoke, curl-noise flow fields, liquid SDF molecules and an SDF melt.
For Easy Text these are looks at most: a volume or SDF detour loses the quads, UVs and attributes of the built
mesh (round-5 pattern 8), so each one is a cross-fade look, never the modelling path.
Node facts were checked in the Blender source at tag `v5.2.0` (`/home/user/blender/blender`); "G/" below means
`source/blender/nodes/geometry/nodes/`. "Page only" means the page text was read, not a video.

## First question: are the grid nodes shown for every user in 5.2.0?

Answer: yes. No experimental flag gates them. There is no `use_new_volume_nodes` anywhere in the 5.2.0 tree
(`git grep` for `use_new_volume_nodes`, `new_volume` and `NewVolume` over `source/` and `scripts/` returns nothing).
The experimental struct in `source/blender/makesrna/intern/rna_userdef.cc` (`rna_def_userdef_experimental`, line
about 7605) holds only: `use_undo_legacy`, `override_auto_resync`, `use_new_curves_tools`, `use_cycles_debug`,
`use_eevee_debug`, `use_sculpt_texture_paint`, `use_extended_asset_browser`, `show_asset_debug_info`,
`use_asset_indexing`, `use_viewport_debug`, `no_data_block_packing`, and similar. No volume entry.

- The add menu draws the Volume submenu unconditionally: `scripts/startup/bl_ui/node_add_menu_geometry.py`
  (tag v5.2.0), `NODE_MT_gn_volume_base` (line about 946) with Read, Sample, Write, Operations, Primitives, and
  `NODE_MT_gn_all_base` draws `self.draw_menu(layout, "Volume")` (line about 1072). The file has no `experimental`
  or `prefs` test anywhere.
- Sample submenu (line about 996): Sample Grid, Sample Grid Index, Grid Advect, Grid Curl, Grid Divergence, Grid
  Gradient, Grid Laplacian. Operations (line about 1015): Grid to Mesh, Grid to Points, Volume to Mesh, SDF Grid
  Boolean, Fillet, Laplacian, Mean, Mean Curvature, Median, Offset, Field to Grid, Grid Clip, Grid Dilate and
  Erode, Grid Mean, Grid Median, Grid Prune, Grid Voxelize. Primitives: Cube Grid Topology, Volume Cube.
- Point menu: Distribute Points in Grid (line 631), Distribute Points in Volume (632), Points to SDF Grid (637),
  Points to Volume (639). Mesh menu: Mesh to Density Grid (547), Mesh to SDF Grid (549), Mesh to Volume (550).
- The grid nodes sit in files with `#ifdef WITH_OPENVDB` (build-time guard, not a user flag). Example:
  `G/node_geo_grid_advect.cc` (lines 18, 179, 229), `G/node_geo_grid_curl.cc` (lines 9, 23). In a build
  without OpenVDB the node still registers and reports "Disabled, Blender was compiled without OpenVDB"
  (`source/blender/nodes/geometry/node_geometry_util.cc`, `node_geo_exec_with_missing_openvdb`). Official builds
  ship OpenVDB; the owner's Blender 5.3 and the bpy 5.2.0 wheel are the ones to check on the PC.
- Each node is registered with `geo_node_type_base` and `NOD_REGISTER_NODE` without a poll or experimental mark
  (checked in `G/node_geo_grid_curl.cc`, `G/node_geo_grid_advect.cc`, `G/node_geo_sdf_grid_mean.cc`).
- Limit of this check: the sparse clone holds only v5.2.0 (tags v4.5.0 and v5.0.0 are not present), so the
  history of a former flag could not be read. The 5.2 release notes page (`developer.blender.org`) returns 403 and
  was not read. The answer above is about the 5.2.0 source, which is what the target is.

## Guide sections checked

| Section | Verdict | What is wrong or missing, and the fact (path, tag v5.2.0) | Gives Easy Text |
|---|---|---|---|
| 3.10 Procedural clouds | corrected | Step 1 "`Exterior Band Width = 0.2`" does not exist. Mesh to Volume has `Interior Band Width` (default 0.2) and no exterior band (`G/node_geo_mesh_to_volume.cc`, lines 60-63). Points to Volume has `Voxel Amount` default 64 (`G/node_geo_points_to_volume.cc`), not the guide's 128 (a choice, fine). Step 2 labels the Volume Displace modifier "3.x-4.x": the modifier still exists in 5.2 (`source/blender/modifiers/intern/MOD_volume_displace.cc`, `rna_modifier.cc` line 354), so the label is wrong, not the modifier. Step 3 (Principled Volume, Volume Bounces) is shading, not checked here. | A cloud-silhouette look for a word is far from a text tool: the letters are lost in the silhouette. Only the Volume Displace route is a plausible look. |
| 3.10B Volume displacement and advected clouds | corrected (small) | Node names hold: `Advect Grid` (`G/node_geo_grid_advect.cc`, ui_name "Advect Grid"), `Sample Grid`, `Field to Grid`, `Grid Curl`, `Mesh to SDF Grid` (output is "SDF Grid", a Float grid, not a "density" grid: `G/node_geo_mesh_to_sdf_grid.cc`). "Curl noise" is not a node: it is Field to Grid (vector) followed by Grid Curl. "Prune / Expand": there is no Expand node; the nearest are Grid Prune and Grid Dilate and Erode (`G/node_geo_grid_dilate_erode.cc`, in the Operations menu). Grid Advect needs uniform voxel scale for the grid it moves; the node reports an error otherwise (`G/node_geo_grid_advect.cc`, line about 200). "Faster, no bounding-box clipping" is a claim, not checked. | Only as a look: a cloud look from one letter-mesh SDF moved by noise. Not a text tool path: the volume has no per-letter identity without extra grids. |
| 3.13 Distribute Points in Volume | corrected | The input is called `Mode` (menu: Random, Grid), not "Method". Grid mode uses `Spacing` (default 0.3) and `Threshold` (default 0.1); Random mode uses `Density` (per unit volume), `Seed` (`G/node_geo_distribute_points_in_volume.cc`, `node_declare`). The input is a Volume geometry: Mesh to Volume feeds it. Trick 3 is correct as a chain. | A foliage or fluff look only: far from a text tool. Points on the letter volume could drive Instance on Points for a "fur" or "dust" look, a stateless look. |
| 3.14 Procedural 3D smoke | holds (node names), outside Easy Text's scope | Chain works: Points to Volume with `Voxel Amount`, `Density`, `Radius` (`G/node_geo_points_to_volume.cc`), Set Point Radius exists (`G/node_geo_set_point_radius.cc`, ui_name "Set Point Radius"). Rising points with a Simulation Zone is a sim, not stateless. The Volume Displace modifier is still available. | Far from a text tool: the smoke comes from emitted points, not from the letters. A "letters breathe smoke" look needs the letter volume as the emitter, which is the reveal idea round 5 rejected for the modelling path. |
| 5.8 Curl noise flow fields | holds, with a socket correction | `Grid Curl` exists (`G/node_geo_grid_curl.cc`, ui_name "Grid Curl", input Grid of Vector, output "Curl", both grid-structured). "Vector Grid" is not a node: it is a vector-typed grid socket. The guide's "Noise Texture (Color)" feeding Field to Grid should use the Vector output of Noise Texture, because the grid socket is Vector. Repeat Zone streamlines and Simulation Zone particles are plain node work. The guide's claim that curl "never clumps" is the Bridson point (curl of a potential is divergence-free): true in the continuous field; the discrete grid curl is an approximation. | Letters dissolving into curl-noise particles, with the exit weight `w` scaling the push, is a real look (M). A stateless version: point p0 plus `Sample Grid(Curl, p0) * w * k`, no Simulation Zone. Streamlines themselves are far from a text tool. |
| 5.9 Liquid glass molecules | corrected | "`SDF Grid Filter`" does not exist in 5.2.0. The smoothing nodes are `SDF Grid Mean` (Width, Iterations: `G/node_geo_sdf_grid_mean.cc`), `SDF Grid Median`, `SDF Grid Laplacian`, `SDF Grid Mean Curvature`, and `SDF Grid Fillet` (`G/node_geo_sdf_grid_fillet.cc`, Iterations). No Gaussian option. "Points to Volume → SDF Grid" is two different things: Points to Volume gives a Volume (fog), Points to SDF Grid gives an SDF Grid (`G/node_geo_points_to_sdf_grid.cc`: Points, Radius, Voxel Size). Grid to Mesh has Threshold and Adaptivity (`G/node_geo_grid_to_mesh.cc`). | The bridge between two letters (SDF Grid Boolean Union plus Mean or Fillet, then Grid to Mesh) is a liquid-join look: near, and round 5 has it (bucket 2, idea 13). The molecules themselves are far from a text tool. |
| 6.6 Procedural melting | holds (nodes), one label wrong | `Mesh to SDF Grid` (inputs Mesh, Voxel Size 0.3, Band Width 3) and `Field to Grid` exist. Advect Grid moves a grid with a Vector grid as Velocity (`G/node_geo_grid_advect.cc`). Step 3 says "horizontal SDF Grid Gradient (`Grid Gradient` with `Z = 0`)": Grid Gradient has one input "Grid" (Float grid) and one output "Gradient" (Vector grid) and no Z socket (`G/node_geo_grid_gradient.cc`). Z = 0 must come from a field step (Separate and Combine on the gradient field before Field to Grid). Simulation Zone and Grid to Mesh + Set Shade Smooth hold. The guide does not mention that a grid advection in a zone is stateful: each frame adds to the last grid. | Melt as an exit look: best done stateless (see ideas 1 and 2). Round 5 already has the non-sim melt (bucket 2, idea 11). |

## Source facts that matter (checked, v5.2.0)

- The grid nodes are in the add menu for every user; no experimental flag exists in 5.2.0 (see the first question).
  `scripts/startup/bl_ui/node_add_menu_geometry.py`, `source/blender/makesrna/intern/rna_userdef.cc`.
- `WITH_OPENVDB` guards exist in `G/node_geo_grid_advect.cc`, `G/node_geo_grid_curl.cc`, `G/node_geo_sdf_grid_mean.cc`,
  `G/node_geo_mesh_to_sdf_grid.cc`, `G/node_geo_volume_cube.cc`, `G/node_geo_grid_to_mesh.cc`; without OpenVDB the
  node reports an error (`source/blender/nodes/geometry/node_geometry_util.cc`).
- Node idnames and ui names: GeometryNodeGridAdvect "Advect Grid"; GeometryNodeGridCurl "Grid Curl";
  GeometryNodeGridGradient "Grid Gradient"; GeometryNodeFieldToGrid "Field to Grid"; GeometryNodeMeshToSDFGrid
  "Mesh to SDF Grid"; GeometryNodePointsToSDFGrid "Points to SDF Grid"; GeometryNodeSDFGridBoolean / Offset /
  Fillet / Mean / Median / Laplacian / MeanCurvature "SDF Grid ..."; GeometryNodeGridToMesh "Grid to Mesh";
  GeometryNodeSampleGrid "Sample Grid"; GeometryNodeGridToPoints "Grid to Points"; GeometryNodeVolumeCube "Volume
  Cube"; GeometryNodeMeshToVolume "Mesh to Volume"; GeometryNodeVolumeToMesh "Volume to Mesh". Distribute Points in
  Grid and in Volume are separate nodes (`G/node_geo_distribute_points_in_grid.cc`, `G/node_geo_distribute_points_in_volume.cc`).
- Distribute Points in Volume: input `Mode` (menu Random / Grid), `Density`, `Seed`, `Spacing` (0.3), `Threshold` (0.1),
  input type Volume (`G/node_geo_distribute_points_in_volume.cc`, `node_declare`).
- Mesh to Volume: `Density`, `Resolution Mode`, `Voxel Size`, `Voxel Amount` (64), `Interior Band Width` (0.2); no
  exterior band (`G/node_geo_mesh_to_volume.cc`).
- Points to Volume: `Density`, `Resolution Mode`, `Voxel Size`, `Voxel Amount` (64), `Radius` (`G/node_geo_points_to_volume.cc`).
- Mesh to SDF Grid: Mesh, Voxel Size (0.3), Band Width (Int, 3) -> SDF Grid (`G/node_geo_mesh_to_sdf_grid.cc`).
- Points to SDF Grid: Points, Radius, Voxel Size -> SDF Grid (`G/node_geo_points_to_sdf_grid.cc`).
- Grid Advect: Grid, Velocity (Vector grid), Time Step (Float), Integration Scheme (menu: Semi-Lagrangian, Midpoint,
  RK3, RK4, MacCormack, BFECC), Limiter (menu: None, Clamp, Revert); the grid must be uniform-voxel
  (`G/node_geo_grid_advect.cc`).
- Grid Curl: input Grid (Vector), output Curl (Vector grid); computes `openvdb::tools::curl` (`G/node_geo_grid_curl.cc`).
- Grid Gradient: input Grid (Float), output Gradient (Vector grid) (`G/node_geo_grid_gradient.cc`).
- SDF Grid Mean: Grid, Width (Int, 1), Iterations (Int, 1) (`G/node_geo_sdf_grid_mean.cc`). No filter-type menu.
- Grid to Mesh: Grid (Float), Threshold, Adaptivity -> Mesh only (`G/node_geo_grid_to_mesh.cc`): no UV and no
  attribute output, so the built mesh's UVs and `et_*` attributes do not come back.
- Volume Displace modifier: present (`source/blender/modifiers/intern/MOD_volume_displace.cc`,
  `source/blender/makesrna/intern/rna_modifier.cc` line 354).
- No Expand grid node in 5.2.0; the Operations menu has Grid Dilate and Erode, Grid Prune, Grid Clip.

## Hits

1. **Advect Grid (Blender 5.2 LTS manual)** - https://docs.blender.org/manual/en/dev/modeling/geometry_nodes/volume/sample/advect_grid.html - manual page (search snippet, the page labelled 5.2 LTS) - manual text, licence not checked
   - Node exists in 5.2.0 (`G/node_geo_grid_advect.cc`). Inputs Grid, Velocity, Time Step; schemes and Clamp limiter; uniform voxel scale required.
   - Says the node moves voxel values along a velocity field; used for smoke and density; output is the grid after one step.
   - Gives: the stateful part of melt and cloud: one advect per frame adds to the last grid, so the stateless look must sample instead.
   - Effort S. **note**: the reference for 3.10B, nothing new beyond the source.

2. **Grid Curl (Blender 5.2 manual)** - https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/volume/sample/grid_curl.html - manual page (search snippet; fetch returned 403) - manual text
   - Node exists in 5.2.0. Computes the curl of a vector grid; manual says turbulence and flow analysis.
   - Gives: the curl step of 5.8 and the velocity for a stateless push of letters.
   - Effort S. **adopt** as the reference for the curl step.

3. **SDF Grid Boolean (manual, 5.3 URL; the 5.2 index lists it)** - https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/volume/operations/sdf_grid_boolean.html - manual page - manual text
   - Union, Intersect, Difference on two SDF grids; exists in 5.2.0 (`G/node_geo_sdf_grid_boolean.cc`).
   - Gives: the liquid join between letters and the reveal with a growing sphere.
   - Effort S. **note**: duplicate of round-5 bucket 2 hit 10.

4. **SDF Fillet (manual, 5.3 URL)** - https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/volume/operations/sdf_grid_fillet.html - manual page - manual text
   - Rounds concave corners of an SDF grid; Iterations controls the radius. Exists in 5.2.0 as "SDF Grid Fillet".
   - Gives: the soft bridge of 5.9 without a "Smooth Minimum" input (round 5 already says this input does not exist).
   - Effort S. **adopt** as the 5.2 name for the bridge step: the guide's "SDF Grid Filter" is this or Mean.

5. **SDF Grid Mean (manual, 5.2 LTS URL in the search result)** - https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/volume/operations/sdf_grid_mean.html - manual page - manual text
   - Smoothing of the SDF; exists in 5.2.0 (Width and Iterations). Search snippet only.
   - Gives: the "filter" the guide wants in 5.9 (no Gaussian in 5.2.0).
   - Effort S. **adopt**: name it in the guide's 5.9 fix.

6. **Points to SDF Grid (manual, dev URL)** - https://docs.blender.org/manual/en/dev/modeling/geometry_nodes/point/points_to_sdf_grid.html - manual page - manual text (search snippet only; fetch 403)
   - Points, Radius, Voxel Size -> SDF Grid; exists in 5.2.0 (`G/node_geo_points_to_sdf_grid.cc`).
   - Gives: the 5.9 molecules step as the guide intends it; not a Volume.
   - Effort S. **note**: needed only if molecules are wanted.

7. **Volume Grids in Geometry Nodes (Blender developer blog)** - https://code.blender.org/?p=12924 (also https://code.blender.org/2025/10/volu) - blog, Blender developers - licence not stated (blog); fetch returned 403, search snippet only
   - Describes the grid socket, a separate data type from fields; lists advection, boolean, curl and gradient, and SDF filters as 5.0 nodes; OpenVDB is the store.
   - Gives: the release-level fact that the grids are a feature, not an experiment (the snippet names no flag).
   - Effort S. **note**: the best primary source for the flag question; the source check above is the firmer one.

8. **NEW FEATURE: Volume Grids | Geometry Nodes Tutorial (Blender 5)** by Chris-P - https://bazaar.blendernation.com/?p=16566 - tutorial page (Blender Bazaar), free - Blender 5 (5.0 era)
   - Smoke sim baked to VDB, read density and velocity grids in Geometry Nodes; distribute points and instance by density; velocity drives meshes. Licence not stated on the page. Video not watched (page only).
   - All nodes exist in 5.2.0 (Distribute Points in Volume, Sample Grid, Volume to Mesh).
   - Gives: a volume-to-instances chain for a dust or smoke look around letters, no baking needed if the velocity is a noise grid.
   - Effort M. **adapt**: take the density-to-instances chain without the VDB bake.

9. **Ignite a Blazing Text with Blender 5.0 Volume Nodes** (TiFi Design) - https://www.blendernation.com/2025/12/23/ignite-a-blazing-text-with-blender-5-0-volume-nodes/ - news post on a video tutorial - Blender 5.0; licence not mentioned; nodes not named on the page
   - A fire text with the 5.0 volume nodes. The page does not say whether the text is kept as a mesh or turned into a volume.
   - Gives: a flame look for a letter exit: a volume per letter with noise, advected up; the flame is the look, the text stays a mesh at rest.
   - Effort M. **adapt**: useful as a look idea; the video itself not seen (page only).

10. **Liquid Glass Molecules (Blender Artists thread, 5.0)** - https://blenderartists.org/t/liquid-glass-molecules-procedural-fx-with-volume-grid-nodes-in-blender-5-0/1618981 - forum thread - Blender 5.0; no licence stated; no node chain on the page
    - Points to SDF, smooth, mesh, shader; the page has no node steps and points to a video (page only).
    - Gives: the same idea as guide 5.9; nothing new.
    - Effort S. **note**: duplicate of guide 5.9 (its source).

11. **Melting Effect with Geometry Nodes (Blender Artists, 2022)** - https://blenderartists.org/t/melting-effect-with-geometry-nodes-in-blender-tutorial/1391191 - forum announcement - Blender version not stated (2022 era); project files "in the video description", licence not stated
    - Announcement only; node chain not on the page.
    - Gives: nothing beyond guide 6.6 part 1 (non-sim melt, already round 5).
    - Effort S. **reject** for this bucket: no facts to take.

12. **Curl-noise for procedural fluid flow** (Bridson, Hourihan, Nordenstam; SIGGRAPH 2007, ACM Transactions on Graphics 26(3), art. 46) - https://www.dneg.com/wp-content/uploads/2022/11/2007.pdf - paper (PDF; fetch 403, search snippet) - ACM copyright, paper text not reused
    - Velocity as the curl of a vector potential, so divergence-free; plain random noise velocity has sinks where particles clump; boundary handling extension.
    - Gives: the one-line reason for 5.8 (why curl and not noise) and a check for the stateless push (`Sample Grid(Curl, p0) * w`).
    - Effort S. **note**: maths only; the paper's DOI differs between catalogues (10.1145/1239451.1239497 in the PDF, another in an R package), check before citing.

13. **Curl-Flow: Boundary-Respecting Pointwise Incompressible Velocity Interpolation** (Chang et al., 2022) - https://arxiv.org/pdf/2104.00867 - paper, arXiv - arXiv licence (non-exclusive)
    - Extends curl noise with boundary conditions for grid fluids.
    - Gives: the boundary idea for a flow that must stay inside a letter's bounds; nothing else in 5.2.
    - Effort L. **reject** for Easy Text: a fluid method for a look that is not in scope.

14. **Curl Noise In Geometry Nodes - Vol.1** (Blender Market) - https://blendermarket.com/products/curl-noise-in-geometry-nodes---vol - product page, paid - Blender version not stated
    - Curl noise in GN; relies on the Animation Nodes add-on for the curl, per the product's description as seen in search.
    - Gives: nothing for Easy Text, since a third-party add-on dependency is out.
    - Effort S. **reject**: an extra add-on dependency.

15. **Cloudify** (Superhive Market) - https://superhivemarket.com/products/cloudify - product page, paid - Blender 5.0+; grid-based volume displacement, VDB bake (per search snippet; FAQ fetch 403)
    - A cloud generator in 5.0+ with grid displacement.
    - Gives: a reference for the cloud look; a look preset would be built fresh from the 5.2 nodes, not from this asset.
    - Effort S. **note**: paid; used only as a visual reference.

16. **Melter** (Superhive Market) - https://superhivemarket.com/products/melter - product page, paid - Blender 3.6 to 5.0; simulation nodes, not volume grids per the snippet
    - Melt node group with simulation nodes.
    - Gives: nothing new; the non-sim melt is the better fit.
    - Effort S. **reject**: paid and not on grids.

17. **Nodevember 2025: simulating a claymation fire in Blender** (80.lv) - https://80.lv/articles/nodevember-2025-simulating-a-claymation-fire-in-blender - article - Blender 5.x; licence not stated
    - Fire from SDF nodes and Volume Cube, meshed with a marching-cubes-like step.
    - Gives: a "claymation" letter look: an SDF per letter and a Volume Cube as the field.
    - Effort M. **note**: a look reference; no code.

18. **Curl Noise affector** (Notch manual) - https://manual.notch.one/1.0/en/docs/reference/nodes/fields/ - software manual (Notch, not Blender) - licence of the manual not checked
    - Curl-noise velocity as a field affector.
    - Gives: a concept check only.
    - Effort S. **note**: not Blender; not used for facts.

## Duplicates

- Hit 3 (SDF Grid Boolean manual) repeats round-5 bucket 2 hit 10: confirmation, with the 5.2 index now showing the node names.
- Hit 10 (Liquid Glass Molecules thread) is the source of guide 5.9: confirmation only; no node steps.
- Hit 11 (melting 2022 forum post) repeats the 6.6 video sources: no new facts.
- Hit 8 (Chris-P, Bazaar) is round-5 bucket 2 hit 9's family (Bazaar liquid text); the smoke tutorial is new.
- Idea-tree duplicates: idea 11 (melt, round 5 bucket 2), idea 13 (liquid reveal, round 5 bucket 2), and the
  docs/08 section 3f idea 3 entries "melt" and "liquid reveal" are the same idea family as 6.6 and 5.9.
- Count: 4 of 18 are duplicates, so no second search round is needed (rule: more duplicates than distinct).

## Patterns (what several hits agree on)

1. The 5.2 grid nodes are plain nodes: no hit, and no source, mentions a flag. Every source of 5.0+ volume work
   (developer blog, Bazaar, BlenderNation, Blender Artists) treats them as ordinary features.
2. Every grid recipe is a volume (SDF or density) that must be converted back: Grid to Mesh or Volume to Mesh.
   None keeps UVs or attributes. Hits 3, 4, 5, 9, 10 and 15 all end in a mesh, so the cross-fade (round-5 pattern 8)
   is the only honest hook.
3. Advection is stateful in every hit that uses it (Simulation Zone or baked VDB). A stateless look needs sampling
   a grid at a position moved by a time function, which none of the hits show.
4. The look recipes (fire, smoke, claymation, clouds) use noise plus density; none needs a baked simulation when
   the velocity is noise (hits 8, 9, 17). That is what makes a look preset cheap.
5. Curl noise is the same maths in every source (divergence-free by construction; the paper, the Blender node,
   the Notch affector); the grid version adds voxel cost, not new behaviour.

## Ideas for Easy Text, ranked

| # | Idea | Hits | Effort | Where it would go |
|---|---|---|---|---|
| 1 | Stateless melt look: Field to Grid of the letters' SDF sampled at `p - t_w(p) * down` (backward mapping), with `w` from the animation; no Advect Grid state, no Simulation Zone; cross-fade to the built mesh at w = 1 | 6.6 step 3, hits 3, 5, 6 | M | preset class "needs bake" (none needed); look for the exit group (round-5 melt idea) |
| 2 | Letters dissolving into curl-noise dust: Distribute Points in Volume (Random) on the letter volume, point push `Sample Grid(Grid Curl(noise), p0) * w * k`, Instance on Points for chips; stateless | 5.8, hits 2, 8, 12 | M | look selector with `et_weight` (round-5 idea 17 family, no sim) |
| 3 | Liquid join between words (SDF Grid Boolean Union plus SDF Grid Fillet or Mean, then Grid to Mesh) as a "liquid" look at the cross-fade; not for the built path | 5.9 steps 2-3, hits 3, 4, 5, 10 | M | look preset "liquid join", already round-5 liquid reveal family |
| 4 | Flame exit look: per-letter density grid from Mesh to Volume with noise, advected up or sampled with an upward offset; mesh at rest | hits 9, 17 | M | look preset "ember flame", round-5 disintegrate-to-embers family |
| 5 | Cloud or smoke look from the letter volume: Volume Displace modifier or grid noise displacement, Distribute Points in Volume for puffs | 3.10, 3.10B, 3.13, hit 8, hit 15 | M | look preset "puff" (round-5 idea 3 list) |
| 6 | Smoke rising from the letters (3.14) with a Simulation Zone | 3.14 | L | not recommended: stateful and far from legibility |
| 7 | Liquid glass molecules (5.9 step 1: clustered points) | 5.9, hit 10 | L | not for Easy Text: no molecules; only idea 3 is kept |

## Far from a text tool (one line each)

- 3.10 clouds from a silhouette: the letters are lost in the cloud shape.
- 3.13 instanced shrubs and foliage: no text in the result; only the dust look (idea 2) is kept.
- 3.14 procedural smoke from rising points: the emitter is not the letters; a sim, stateful.
- 5.8 streamlines through a Repeat Zone: vortex lines, no letters; the particle push (idea 2) is the usable part.
- 5.9 molecules: the atoms are not text; the SDF join (idea 3) is the usable part.

## Questions for the owner

- none. The flag question is answered from the 5.2.0 source. One check on the PC would confirm it in the running 5.3
  and the bpy 5.2.0 wheel (Add menu, Volume submenu): the source says it shows, but only the PC shows it. Owner's call
  whether to add that to the test guide (docs/06).

## Counts

Hits: 18. Distinct URLs: 18. Sections checked: 7. Searches run: about 6 web searches and about 16 page fetches (about
half returned 403 or page-only YouTube shells, reported above).
