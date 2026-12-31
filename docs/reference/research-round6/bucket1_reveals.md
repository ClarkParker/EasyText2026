# Bucket 1: text reveals and transitions

Scope: five guide-v2 sections about reveals and exits of a surface or a letter: 1.14 logo reveal with a glowing edge, 2.8 knitting and Trim Curve reveal, 3.18 freezing and ice transition, 4.13 self-building tile surfaces, 6.11 press and squish against a surface. For Easy Text this means reveal and exit presets that consume only the per-letter weight `w` (`et_weight` from `.ET Animation`, time x selector x falloff, docs/04), and the few that would need a simulation zone and a bake.
Node facts were checked in the Blender source at tag `v5.2.0` (`/home/user/blender/blender`); "G/" below means `source/blender/nodes/geometry/nodes/`. "Page only" means the page text was read, not a video. "Snippet" means only the search result text was seen, not the page.

## Guide sections checked

| Section | Verdict | What is wrong or missing, and the fact (path, tag v5.2.0) | Gives Easy Text |
|---|---|---|---|
| 1.14 Logo reveal FX | corrected | Node names hold: Geometry Proximity has Position, Distance, Is Valid and a target element of Points, Edges or Faces (`G/node_geo_proximity.cc`; `source/blender/makesdna/DNA_node_types.h:1166-1168`). Delete Geometry takes a Selection field (`G/node_geo_delete_geometry.cc`); Scale Elements takes Selection, Scale, Center, Scale Mode (`G/node_geo_scale_elements.cc`). Wrong: a shader Attribute node reads a mask only as a stored geometry attribute (`source/blender/nodes/shader/nodes/node_shader_attribute.cc:52`, `SHD_ATTRIBUTE_GEOMETRY`), not a Noise texture from a different node tree. The glow band therefore needs the mask stored on the mesh first. Principled `Emission Strength` exists (`source/blender/nodes/shader/nodes/node_shader_bsdf_principled.cc:300`). Glare with type Fog Glow exists in the compositor (`source/blender/nodes/composite/nodes/node_composite_glare.cc:53`). | A stateless reveal class (w only, see Patterns 1). The glow needs a per-vertex edge value, which the engine does not have yet (see the next section). |
| 2.8 Knitting / Trim Curve reveal | holds (node), not for the knit itself | Trim Curve exists with Curve, Selection, Start and End as fields, plus length variants `Start_001` and `End_001` (`G/node_geo_curve_trim.cc`, sockets at lines 29-61; fields evaluated at lines 222-233). It works on curves only, so Easy Text must trim the String to Curves outlines before Fill Curve, or Realize Instances first. Spline Index stagger is per spline; for Easy Text the stagger is the letter's `w`, which is the same as `et_letter_index` ordering. The yarn loops, Wave Texture herringbone and Sheen are not checked here (no Sheen socket check done); not for Easy Text as a text effect. | Write-on reveal for outline text: End = w (round-5 bucket 2, hit 5 confirms the idea). Stateless. |
| 3.18 Freezing / ice | corrected (names), outside the reveal class | Principled BSDF names: `Transmission Weight` exists, `Transmission` does not (`source/blender/nodes/shader/nodes/node_shader_bsdf_principled.cc:215`); `IOR` and `Subsurface Weight` exist (lines 61, 112). The guide's `Transmission = 1.0` must read `Transmission Weight`. Points to Volume exists (`G/node_geo_points_to_volume.cc`, Density input) and Volume to Mesh exists (`G/node_geo_volume_to_mesh.cc`). Distribute Points on Faces to Instance on Points and the Normal-Z selection are stateless. The volume route rebuilds the mesh (no quads, no UV band, no attributes), see round-5 pattern 8. | Frost or ice as a look or a transition look (cross-fade back at w=1). Not a reveal class: the freeze mask is w, the result is a different mesh. |
| 4.13 Self-building surfaces | holds in method; costly on the Easy Text solid | Split Edges exists as `GeometryNodeSplitEdges` ("Duplicate mesh edges and break connections with the surrounding faces", `G/node_geo_edge_split.cc`, selection on Edge domain). Mesh Island exists (`G/node_geo_input_mesh_island.cc`). Set Position has Selection, Position, Offset (`G/node_geo_set_position.cc`). No simulation is needed: build_fac = f(w) per face, stateless. The cost on the text is in Split Edges and the weld; see "The cost on Easy Text" below. | A "build" tile look for the plate or a grid-like text surface, not for the closed letter solid. |
| 6.11 Press / squish | holds in method, stateless with limits | Raycast exists with Target Geometry, Source Position, Ray Direction, Ray Length, outputs Is Hit, Hit Position, Hit Normal, Hit Distance (`G/node_geo_raycast.cc`, sockets at lines 47-87). Geometry Proximity (above) gives Position and Distance to the nearest surface. Set Position and Blur Attribute exist (`G/node_geo_blur_attribute.cc`). The squash is a function of the current position: no zone needed. A real volume-preserving soft body with memory needs a zone (see Patterns 4). | A "press" exit preset: the Origin object is the collider; penetration = max(0, R - d) pushes letters away along the normal, scaled by w. |

## Source facts that matter (checked, v5.2.0)

- Geometry Proximity: inputs Target (mesh or point cloud, only realised data), Group ID, Sample Position, Sample Group ID; outputs Position, Distance, Is Valid. Target element default is Faces (`G/node_geo_proximity.cc:44-53`, `:65`); the enum is Points 0, Edges 1, Faces 2 (`source/blender/makesdna/DNA_node_types.h:1166-1168`). The brief's question "target element" is answered: Points, Edges or Faces, set by the node, not a socket.
- Trim Curve is curve-only; Start and End are per-curve fields, factor or length (`G/node_geo_curve_trim.cc`). A stored float `et_weight` on the curves drives End directly.
- Raycast (`G/node_geo_raycast.cc`): Is Hit, Hit Position, Hit Normal, Hit Distance; Ray Length is a field input.
- Simulation zone: Simulation Input has a Delta Time output (`G/node_geo_simulation.cc:283`) and a Skip input (`G/node_geo_simulation.cc:615`). Skip is the cheap off switch.
- Float Curve: in 5.2 the node is `ShaderNodeFloatCurve` (`source/blender/nodes/shader/nodes/node_shader_curves.cc:474`; `source/blender/makesrna/intern/rna_nodetree.cc:10378`); it is listed in the geometry add menu (`scripts/startup/bl_ui/node_add_menu_geometry.py:887`). No `GeometryNode` Float Curve exists in `G/` at v5.2.0. Overshoot needs a Back easing instead; Easy Text already has 16 easing families.
- Split Edges: `GeometryNodeSplitEdges`, Selection on the Edge domain, the mesh is split in place (`G/node_geo_edge_split.cc`).
- Index of Nearest (`G/node_geo_index_of_nearest.cc`): Position and Group ID in, Index and Has Neighbor out. Sample Nearest Surface (`G/node_geo_sample_nearest_surface.cc`): Mesh, Value, Sample Position, Sample Group ID in; Value and Is Valid out. Both are stateless.
- Blur Attribute exists (`G/node_geo_blur_attribute.cc`); Mesh Island input exists (`G/node_geo_input_mesh_island.cc`); Attribute Capture exists (`G/node_geo_attribute_capture.cc`).
- Sample Nearest exists (`G/node_geo_sample_nearest.cc`).
- Engine Falloff (`src/easytext_build/groups/et_animation.py`): Origin object (lines 270-287, pivot minus origin location, origin X axis for Linear), Falloff menu None / Linear / Sphere / Box / Noise (line 187), Radius (line 188), Feather (line 189). Weight: inner = Radius - Feather; Map Range from inner to Radius to 1..0 when Feather > 0, a hard edge at Feather 0 (lines 597-612). Combine menu: Falloff x Selector, Falloff + Selector, Selector - Falloff (line 190). Order From Object: nearest to Origin first (line 130).
- Engine weight is per glyph: Falloff uses the glyph pivot (`et_animation.py:278`, `:287`), so it cannot cut a band through one letter.

## The reveal question, answered

- **Stateless (w only, no zone):** write-on with Trim Curve (2.8), Origin-sphere wipe (already the engine's Falloff with Radius keyed), pixel and dissolve reveals with a per-letter threshold, press (6.11, stateless form), tile build on the plate (4.13 without the solid). Their output depends on w and on the letter's stored attributes only.
- **Stateless but the topology changes (cross-fade back to the built mesh at w=1):** ice shell via Points to Volume (3.18), liquid, melt via SDF grids. Round-5 pattern 8 already says: never the modelling path.
- **Needs a simulation zone and a bake:** springy snap-back, drips, accumulating squish with volume memory, real soft body. The guide's 6.11 "volume-preserving bulge" as a physical effect falls here if it keeps state. Stateless bulge (push neighbours by a blurred penetration) does not.
- **Engine Falloff for an Empty-driven reveal:** the Empty is the Origin object. Radius (keyed) is the front, Feather the soft edge, Order From Object gives nearest-first. Order by distance to the glyph pivot, not to each vertex. A glow band needs a per-vertex front value that the engine does not write today.

## Glowing transition edge in 5.2 (shader and compositor)

- Shader side: stored mask (point or face attribute, for example `et_weight` or a new `et_edge`) read by an Attribute node with the Geometry type (`node_shader_attribute.cc:52`). Band = Color Ramp(m) minus a slightly offset Color Ramp(m); feed into Principled Emission Strength (`node_shader_bsdf_principled.cc:300`) with the band colour. Works the same in EEVEE and Cycles; the node graph does not change between the two.
- Compositor side: Glare, type Fog Glow (`node_composite_glare.cc:53`), runs after the render. It is a compositor node, so the glow appears in the render result for both engines. The viewport look is not the same as the render (the compositor is not a shading step): decide per preset whether the glow is for render only.
- Per-letter weight gives a glow on whole letters during their transition (emission = 4 x w x (1-w) times a gain, a bell in time). That is stateless and needs no edge. A true edge across one letter needs a per-vertex front value, which the engine would have to write.
- Cost: none in simulation. The shader side is free; Glare costs a compositor pass per frame.

## Empty-driven reveal mapped onto Falloff (what exists and what is new)

- Existing: Origin = Empty; Radius keyed = front; Feather = soft edge; Linear with the object's X = a wipe; Order From Object = letters in order of distance. This is a wipe at glyph resolution with no new node.
- New, if wanted: a per-vertex front (distance from Origin minus Radius, stored as an attribute on the solid) for an edge that cuts through letters and for the glow band. Stateless. Cost: the attribute is per point, so it costs one Position read plus one Distance per vertex, cheap.

## The cost of "faces build themselves" on Easy Text's solid (4.13)

- The text solid is a closed mesh per letter (`src/easytext_build/groups/et_solid.py`): front and back caps from Fill Curve, sides from Extrude, a weld per letter (`GeometryNodeMergeByDistance`, Distance 0.00001, lines 119-139, with a per-letter lift so letters do not weld together).
- Split Edges on the sides and caps breaks the closed solid into tiles. Costs: (a) the weld must be restored at rest with Merge by Distance, which only works if the tile positions coincide exactly at w=1 (rotation 0, scale 1, offset 0), and the per-letter lift must be applied again; (b) smooth-by-angle and the Mesh Bevel (`.ET Bevel`) need connected topology, so the bevel must be rebuilt after the reweld or run before the split, which then means the bevel follows the tile motion; (c) the UV band (`src/easytext_build/groups/et_uv.py`, U = contour length, V = arc length, continuous over caps, sides and bevel) keeps its corner values after a split, but the seams and the shading show where the faces separate, so UV continuity is correct only after the reweld; (d) the plate is a rounded sign with relief: a tile build of the plate is the same problem with fewer faces, and there is no sides-to-caps weld issue.
- Verdict for Easy Text: the tile method is a preset for a plate or a grid of letters, not for the letter solid. For the solid, use a cross-fade: tiles appear in a separate instance copy, the solid appears at w=1.
- Cost in one line: Split Edges plus a reweld at rest plus a bevel rebuild per frame, or a second mesh with a cross-fade.

## The squash question (6.11)

- Stateless squash: for each vertex, Geometry Proximity to the collider (Faces) gives the closest point and Distance d. Penetration p = max(0, R - d), where R is the contact radius and d is signed with the normal (Dot Product of (P - closest) and the collider normal). Push: P' = P + n x p, optionally blurred with Blur Attribute on Position for the rim. Set Position applies it. No zone.
- Raycast variant: rays from each vertex along -Normal, Is Hit and Hit Distance give the depth; the same formula. Limit: deep penetration breaks rays (80.lv article, hit 4); the source has the Is Hit bug in simulation zones (bug 110867, snippet only).
- Needs a zone only for hysteresis (the squash stays after the press ends, or springs back with a delay). For Easy Text, "press" as an exit with w is stateless.

## Hits

1. **Blendernation: Ignite a Blazing Text with Blender 5.0 Volume Nodes** - https://www.blendernation.com/2025/12/23/ignite-a-blazing-text-with-blender-5-0-volume-nodes/ - news and tutorial page, licence not stated (page only)
   - 5.0 (Dec 2025). The volume route it uses (Points to Volume, `G/node_geo_points_to_volume.cc`) exists in 5.2.0 as well; the tutorial's exact node set was not checked.
   - Text set on fire through a volume: glow and fog in the volume, fed by a moving source.
   - Gives: a glow look for the exit, with the volume as a cross-fade layer, not the modelling path. Effort M. **adapt**: keep the letter mesh and add the volume only as a render-time look at w in (0,1).
2. **Text cutout with geometry nodes (SMGS 08)** - https://blenderartists.org/t/text-cutout-with-geometry-nodes-smgs-08/1638203 - forum thread (snippet only), licence not stated
   - Recent (2025 era by its id); nodes not checked.
   - Text used as a cutout with masking and reveal timing.
   - Gives: a mask reveal with timing; checks whether the cutout is a boolean (topology change) or a mask (stateless). Effort S to check. **note**.
3. **Deform mesh by proximity to plane** - https://blenderartists.org/t/deform-mesh-by-proximity-to-plane/1653337 - forum (snippet only), licence not stated
   - Geometry Proximity to a plane, displacement by the distance; recent.
   - A stateless proximity push, the same formula as the 6.11 squash.
   - Gives: a reference for the plane-collider squash (Origin object as plane). Effort S. **adopt** as the reference for the stateless press preset.
4. **80.lv: real-time collision system for Blender (Gurgen Aloian)** - https://80.lv/articles/geometry-nodes-powered-real-time-collision-system-for-blender - article (snippet), licence not stated
   - Needs Blender 5.1 or newer per the article; uses Raycast (fits 5.2).
   - "Fake" collisions without a simulation: simple manifold colliders, raycast vectors; deep penetration breaks the rays.
   - Gives: confirms the stateless collision class for 6.11. The limit (deep penetration) is the reason to keep the press stateless and shallow. Effort M. **adapt**.
5. **Blender Artists: geometry nodes squeeze colliding objects** - https://blenderartists.org/t/geometry-nodes-squeeze-colliding-objects/1391486 - forum (snippet only), licence not stated
   - Raycast from the deforming mesh toward the ground; vertices that would go under the ground are moved back. Raycast target is the input geometry.
   - Gives: the exact stateless approach of 6.11 step 2 (Raycast, Set Position). Effort S. **adopt**.
6. **SquishFX (Superhive docs)** - https://superhivemarket.com/products/squishfx/docs - product docs (snippet only), paid, licence not stated
   - Squash and press effects in nodes; the docs page exists for a squash add-on.
   - Gives: UI idea for a press control (contact radius, depth, rim bulge). Effort S. **note**: paid; no code taken.
7. **Softie Collision System** - https://superhivemarket.com/products/softie-collision-system - product page (snippet only), paid
   - "Instant collision system using Geometry Nodes", surface deformations only.
   - Gives: confirms the market sells the stateless surface-deformation class, not a soft body. Effort S. **note**.
8. **Blender Artists: basic geonode collision tree** - https://blenderartists.org/t/basic-geonode-collision-tree-help-improve-please/1427167 - forum (snippet), licence not stated
   - Older; the question of the penetration test with Raycast.
   - Gives: a check list for the penetration test (is hit, distance). Effort S. **note**.
9. **Blender bug tracker: Raycast Is Hit inconsistent in Simulation Zone** - https://projects.blender.org/blender/blender/issues/110867 - bug report (snippet; the host refuses automated fetch, not opened), Blender version not checked
   - Is Hit differs inside a simulation zone; a related report 122107 says Is Hit does not work as expected.
   - Gives: a rule for Easy Text: never gate the press or the build on Is Hit inside a zone; use Hit Distance with a threshold. Effort S. **adopt** as a note in the builder rules.
10. **Blender Artists: curl and gradient effect on text with simulation** - https://blenderartists.org/t/curl-gradient-effect-on-text-curve-with-simulation-nodes-in-blender-detailed-tutorial/1421241 - forum tutorial (snippet), licence not stated
   - A simulation text effect (curl and gradient). This is the "needs bake" class.
   - Gives: the class example for the simulation presets with a Bake button and Skip, round-5 hit 18. Effort M. **note** (not a reveal).
11. **BlenderNation: Creating a Looping Knitting Effect in Blender** - https://www.blendernation.com/2024/10/07/creating-a-looping-knitting-effect-in-blender/ - news page (snippet), licence not stated
   - 2024, 4.x era; Curve nodes used (Trim-based growth is the usual method).
   - Gives: an independent source for the knit reveal of 2.8 (trim of loop curves). Effort S. **adopt** as confirmation of the Trim Curve write-on.
12. **Bazaar: turn anything into a stitching animation with Blender geo nodes** - https://bazaar.blendernation.com/listing/turn-anything-into-a-stitching-animation-with-blender-geo-nodes/ - free listing (page only), licence not stated
   - The guide's source cheuqs (2.8 step 2); half geometry nodes, half the material editor.
   - Gives: confirms the guide's knit reveal is the same recipe (curve trim, shader micro-texture). Not for Easy Text as text. Effort S. **note**.
13. **Lesterbanks: animate curves for an easy mograph effect** - https://lesterbanks.com/2023/07/how-to-animate-curves-in-blender-for-an-easy-mograph-effect/ - tutorial page (snippet), licence not stated
   - 2023; edges converted to curves, then the curve trim is animated.
   - Gives: the same write-on, from mesh edges. Easy Text's outlines are already curves, so this route is not needed. Effort S. **note**.
14. **Blender 5.2 manual, Geometry Proximity** - https://docs.blender.org/manual/en/5.2/... - not reached; the search returned only 3.x and 4.0 versions of the page. The node facts above are from the source instead. Effort S. **note** (confirmation only).

## Duplicates

- Hit 1 (volume text) repeats round-5 bucket 2 hit 9 and hit 10 (liquid and SDF Boolean): confirmation; the new point is the render-only glow.
- Hit 10 (curl text with simulation) repeats the simulation class of round-5 bucket 2 hit 18 and docs/08 §3f idea 3 ("needs bake"): confirmation.
- Hits 11 and 12 repeat the guide's own 2.8 source and round-5 bucket 2 hit 5 (write-on by End, Trim Curve): confirmation. Hit 13 repeats round-5 bucket 2 hit 5 (trim by Curve per index): confirmation.
- Hit 2 (SMGS cutout) is near round-5 bucket 2 hit 8 (mask reveal); not a new mechanism.
- Hit 14 (the 5.2 manual) is a confirmation search, not a source of facts.
- The Glare step of 1.14 is not a hit; it is checked in the source (`node_composite_glare.cc:53`).

## Patterns (what several hits agree on)

1. **A stateless squash or push is a function of the current position and a surface distance.** Hits 3, 4, 5 and the guide's 6.11 all do the same: Raycast or Geometry Proximity, a penetration depth, Set Position. Hit 5 names the limit (deep penetration). No zone.
2. **Reveal = w, threshold or Trim, and a per-vertex value for an edge.** The reveal class (2.8 Trim, 1.14 threshold) needs only w; the edge needs a per-vertex front that the engine does not write (Falloff uses the glyph pivot).
3. **Volume and SDF detours are looks, not reveals.** Hits 1 and 8 use the volume; the 3.18 ice shell rebuilds the mesh too. Keep them as a cross-fade layer.
4. **Simulation appears only as a bake class.** Hit 10 and the bug report (9) show the zone cost: Bake, Skip, and Is Hit that varies inside a zone.
5. **The Trim Curve write-on is confirmed from several sides** (hits 11, 12, 13): the same node, a per-curve End. Easy Text's outlines already are curves.

## Ideas for Easy Text, ranked

| # | Idea | Hits | Effort | Where it would go |
|---|---|---|---|---|
| 1 | Stateless write-on: End = w on the outline curves before Fill Curve (or on Realize Instances), with a stored `et_weight` on each curve | 11, 12, 13, round-5 bucket 2 hit 5 | S | `.ET Animation` look "Write-on", a preset of the reveal class |
| 2 | Stateless press exit: Origin object as the collider, penetration = max(0, R - d), push along the normal, scaled by w; Raycast variant for a plane | 3, 4, 5, 8 | M | new `press` preset class (stateless); a check that depth is small |
| 3 | Per-vertex front attribute from Origin distance for a glow edge through letters (new engine output, stateless) | 1.14 analysis, 1 | M | `.ET Animation` engine: a `et_front` attribute, Shader side with Emission Strength and an Attribute node |
| 4 | Glow band in the shader (Attribute Geometry, two Color Ramps, Emission Strength) with Glare Fog Glow as a render-only option | 1.14, source facts | S | Finish: an "Edge glow" option in `.ET Finish` plus a compositor note |
| 5 | Cross-fade tile build for the plate only (4.13 without Split Edges on the solid) | 4.13 analysis | M | the plate, `et_plate.py`; the solid keeps its topology |
| 6 | Builder rule: Is Hit is not a gate inside a simulation zone; use Hit Distance with a threshold | 9 | S | the build rules and `docs/03` (node facts) |
| 7 | Simulation class with a bake for springy press or curl (not in this round) | 10 | L | a separate class with Bake and Skip, as round-5 pattern 4 |

## Questions for the owner

- Should the edge glow be a render-only look (compositor Glare, not visible in the viewport), or should Easy Text also show it live? The choice decides whether the Glare step is in the preset or in a compositor note.
- Is a per-vertex front (new engine attribute, idea 3) worth a release, or is the per-letter wipe (Falloff with Order From Object) enough for the presets?

## Counts

Hits: 14. Distinct URLs: 14 (hit 14 is a manual search that returned old versions). Duplicates or confirmations: 5 (hits 1, 10, 11, 12, 13); new: 8 (hits 2 to 9). Sections checked: 5. Searches run: about 5 (4 WebSearch calls in one batch, plus one for the Raycast squash in the same batch set).
