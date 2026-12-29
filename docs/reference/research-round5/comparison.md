# Research round 5: cross-bucket comparison (2026-12-29)

Subject: the owner's file `docs/reference/owner/blender-technical-recreation-guide.md` (829 lines, 8 chapters of
recipes for text looks, reveals, motion, scenes and node architecture). Question of the round: which of its
proposals hold for Blender 5.2, what is missing or outdated, and which ideas of the same kind fit Easy Text better.

## Buckets and counts

| Bucket | Report | Hits | URLs | Guide sections checked |
|---|---|---|---|---|
| 1 Text geometry, bevel, fill | `bucket1_text_geometry.md` | 13 | 19 | 1.2, 1.4, 1.5, 1.6, 3.11 |
| 2 Text reveals and presets | `bucket2_text_reveals.md` | 20 | 30 | 1.7 to 1.13, 5.1 to 5.7, 6.1 to 6.9 |
| 3 Looks and materials | `bucket3_looks_materials.md` | 22 | 37 | 1.1, 1.5, 1.10, 2.1 to 2.9 |
| 4 Motion maths and audio | `bucket4_motion_math.md` | 18 | 18 | 4.1 to 4.11, 7.1, 7.2, 8.3 |
| 5 Scene dressing, lights, camera, finish | `bucket5_scene_dressing.md` | 23 | 26 | 1.8, 1.10, 3.1, 4.5, 7.3 |
| 6 Node architecture and the add-on | `bucket6_gn_architecture.md` | 19 | 28 | 1.3, 8.1, 8.2, 8.3 |
| Total | | 115 | 158 (156 distinct) | 45 |

Every bucket ran on its own worker on a cheap model from one shared brief; sources were the 5.2 manual, the Blender
source at tag v5.2.0 (sparse clone, paths in the reports), release notes, GitHub, Blender Artists, product manuals
(Apple Motion, Element 3D, Light Kit Pro). developer.blender.org, projects.blender.org and Superhive refused the
fetch (403) in every bucket; nothing was run in Blender.

## Duplicate check (owner's rule: search again when duplicates outnumber distinct hits)

- Across buckets: 2 of 156 URLs appear in two reports (the bundles-and-closures blog post, the Poly Haven licence
  page). 154 are distinct. No second round needed on this count.
- Against the guide: the brief asked every bucket to check the guide, so a hit that confirms or corrects a guide
  section is the job, not a duplicate. The reports list 35 such overlaps in their "Duplicates" sections against
  115 hits.
- Against earlier rounds (docs/08 §3c, §3d): the layer stack (round 2, bucket 5), the stagger engine and the
  C4D/After Effects checklist (round 3, bucket 6) and viewport gizmos (docs/08 line 191) come up again, each
  time with a cheaper or more concrete route. Counted as confirmations.
- Thin spots, where a second pass with new angles would pay: audio-driven text in geometry nodes (one source
  type: release notes), gizmo nodes in shipped tools (none found), handwriting with single-line fonts (two
  sources). Not run in this round; listed as an open decision in docs/08 §3f.

## Where the buckets agree (the tree: hits → patterns → ideas)

1. **The letter must stay known through the whole pipeline.** B1 (Fill Curve Group ID, letter-aware weld),
   B6 (same, rank 1), B2 (realise with weight, pivot and letter index), B3 (look attributes per letter), B4 (per-
   letter field from many sources). Done on 2026-12-29 for the mesh (order 9); open for the shader (see 3).
2. **Stateless motion first, simulation as its own class.** B2: 16 of 20 candidate presets need no simulation;
   B4: 12 of 14 engine features are closed-form; B5: a preset must be removable. A "needs bake" flag separates
   the rest, and CSV batch render skips it unless baked.
3. **A look is zones times layers, and more than a material.** B3 (facets × typed stack, compositor glow, view
   transform, render settings), B5 (colour mode switch, transparent overlay, viewport compositor on). Both find
   the same blocker in the repository: `.ET Animation` removes every `et_*` attribute by default, so a material
   reading letter index or weight gets zeros.
4. **Everything scales from the text's bounds.** B5 (rig distance, watts by distance squared, cyclorama), B3 (rest
   position for texturing), B4 (per letter for cost, per point for looks).
5. **EEVEE and Cycles differ on the showpiece features**, so presets carry an engine badge and a fallback
   (B3: anisotropy, thin film, Bevel shader, Shader to RGB; B5: light nodes, volumes, glass).
6. **The UI is moving into the node group** (B6: gizmos, `is_input_used`, warnings, `UILayout.textbox` in 5.2),
   which the design track (docs/08 §3b) can use instead of more drawing code.
7. **No CC0 text-specific assets exist** (B1, B2, B3): CC0 is maps, HDRIs and measured data; node packs are GPL,
   paid or all rights reserved. Easy Text builds its presets itself and takes only numbers and images from CC0.
8. **Volumes and remeshing are looks, not modelling** (B1, B2, B4, B5): SDF and Remesh fuse and round, and throw
   away quads, UVs and attributes. Allowed as optional looks with a cross-fade back to the built mesh at rest.

## Where they differ

- B1 calls a per-glyph-instance pipeline (clean, limit and bevel before Realize) a release-sized rework; B6 says
  measure `execution_time` first and move only if the mesh stage dominates. Resolution: B6's order (measure, then
  decide), recorded as idea 12 in docs/08 §3f.
- B1 proposes the Non-Zero fill rule as the fix for fonts with overlapping contours; the order 9 work of the same
  day found that Fill Curve's N-gons mode drops holes when a glyph's outer contour runs clockwise, whatever the
  rule, and fixed the orientation in `.ET Outline Clean`. Both hold: orientation first, then the rule.
- B2 wants the LED ticker sampled by Raycast on the flat text; the guide uses Geometry Proximity to faces of the
  extruded mesh. B2's route is the cheaper and sharper one.
- B4 and B3 both want the final weight kept as an attribute for materials; the current cleanup removes it. One
  decision for the owner (docs/08 §3f).
