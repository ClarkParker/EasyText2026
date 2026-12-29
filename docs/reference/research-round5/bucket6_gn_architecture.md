# Bucket 6: Geometry Nodes architecture in Blender 5.2 for a node-based tool

Scope: what Blender 4.4 to 5.2 offers a generated node-group library and its add-on (assets, switches, zones, bundles,
closures, gizmos, bake, warnings, interface API, node tools, text nodes, performance). Guide sections 1.3, 8.1, 8.2, 8.3.

Source paths are relative to the Blender clone (tag `v5.2.0`). "Manual" means the `.rst` source of branch
`blender-v5.2-release`; `M/` stands for
`https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/`.
"Notes" means the release-note source; `N/` stands for
`https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/`.

Already in the repository, so not counted as news: asset marking with fixed catalog UUIDs, `blender_assets.cats.txt`,
CC0 asset metadata (`core.py`, `catalog.py`), interface panels with descriptions, `default_closed` and panel toggles,
single-value sockets, `default_input`, Menu and Index Switch helpers, Warning nodes, Fill Rule, Word and Line outputs of
String to Curves, `mod.properties.inputs`, `mod.node_warnings`.

## Hits

### 1. Fill Curve "Group ID"
- **URL**: M/modeling/geometry_nodes/curve/operations/fill_curve.rst - Blender manual
- **Version / nodes**: 5.2; `node_geo_curve_fill.cc` (socket "Group ID", evaluated on the curve domain).
- **Does / how**: curves with different Group ID are filled separately. The default is one common fill (one group).
- **Gives (text mesh)**: `.ET Solid` (`groups/et_solid.py`, node "Fill") does not set it. Feeding `et_char_index` should
  remove the known limit in `docs/04` section 0 (letters touching at a corner are joined by the common fill, "www" sliver),
  and overlapping letters no longer cancel each other under Even-Odd. Counters and the euro sign's overlapping outlines
  stay in one group, so they behave as now. Follow-up: the later "Close Solid" Merge by Distance can weld coincident
  points of two letters again, so it may need a per-letter merge (hit 13). Not tested.
- **Effort S, adopt**: one link for a documented known defect.

### 2. String to Curves processes each unique character once
- **URL**: M/modeling/geometry_nodes/instances.rst and M/modeling/geometry_nodes/utilities/text/string_to_curves.rst - manual
- **Version / nodes**: 5.2; `node_geo_string_to_curves.cc`; `node_geo_curve_fill.cc`, `curve_resample.cc` and
  `mesh_bevel.cc` call `foreach_real_geometry`, which treats each unique instanced geometry once.
- **Does / how**: each character is one curve geometry, repeats are instances of it. Geometry nodes process the unique
  geometry, not every copy, until Realize Instances.
- **Gives (text mesh, performance)**: `et_text_source.py` realizes at once ("Realize Glyphs"), so outline clean, the
  six-round clearance search and the bevel run per letter occurrence. Running the glyph-local steps before realizing
  would make repeated letters free. Text-box UVs, U offsets and anything indexed per letter must stay after realize.
- **Effort M to L, adapt**: large rework; first measure with the Timings overlay on a long text.

### 3. Volume grids and SDF nodes
- **URL**: https://code.blender.org/2025/10/volume-grids-in-geometry-nodes/ - developer blog; N/5.0/geometry_nodes.md
- **Version / nodes**: 5.0+; `node_geo_mesh_to_sdf_grid.cc`, `sdf_grid_offset.cc`, `sdf_grid_boolean.cc`,
  `sdf_grid_fillet.cc`, `grid_to_mesh.cc`.
- **Does / how**: Mesh to SDF Grid, then SDF Grid Offset (dilate or erode by a distance), Boolean, Fillet (concave
  corners only), Grid to Mesh.
- **Gives (looks, Levels)**: a "soft / inflated / melted" look and merged-letter blobs. As a Levels engine it rounds
  corners according to voxel size and loses quad sides, UV band and clean caps.
- **Effort M, note**: a separate look at most; not a replacement for the outline pipeline.

### 4. Closures
- **URL**: https://code.blender.org/2025/08/bundles-and-closures/ - developer blog; N/5.0/geometry_nodes.md
- **Version / nodes**: 5.0+; `node_geo_closure.cc`, `node_geo_evaluate_closure.cc`. Recursion allowed since 5.2
  (N/5.2/geometry_nodes.md).
- **Does / how**: a Closure zone is injected into a group and run by Evaluate Closure. Input and output names must match.
  A muted or unconnected Evaluate Closure passes same-named values through, so it is a free optional hook.
- **Gives (animation engine)**: "Custom Selector", "Custom Easing" and "Custom Animator" sockets on `.ET Animation`
  for power users and third-party modules, without editing our groups. The modifier UI skips closure and bundle sockets
  (`source/blender/nodes/intern/geometry_nodes_caller_ui.cc`, early return), so this works in the node editor and
  control-panel tree only.
- **Effort M, adapt**: good extension point; presets and the sidebar stay on ordinary inputs.

### 5. Bundles and Geometry Bundles
- **URL**: N/5.0/geometry_nodes.md, N/5.1/geometry_nodes.md, N/5.2/geometry_nodes.md - developer docs
- **Version / nodes**: Combine / Separate / Join Bundle (5.0), Get / Store Bundle Item with `/` paths (5.1),
  Set / Get Geometry Bundle (5.2); `node_geo_combine_bundle.cc` and the neighbouring files exist.
- **Does / how**: many values in one wire, like a struct. A geometry can carry a bundle across modifiers and objects,
  with fields and closures inside.
- **Gives (builder and architecture)**: one "Animation settings" or "Style" wire instead of long parameter lists between
  ET groups; optional modules read their keys; a second object (plate, Levels copy) could read the text's settings.
- **Effort M, adapt**: tidies wiring but gives the user nothing by itself, and it changes the snapshots.

### 6. Declarative, stackable modules
- **URL**: https://code.blender.org/2025/05/declarative-systems-in-geometry-nodes/ - developer blog
- **Version / nodes**: concept post for bundles, closures and lists, all present in 5.2 (hits 4, 5, 15).
- **Does / how**: each behaviour is a node-group asset with the same output type; a solver combines them; the post
  suggests one modifier panel per behaviour and notes that add-ons can merge behaviours more easily than edit trees.
- **Gives (animation engine, add-on)**: the model for "many more animations": each animator returns a bundle
  (weight and offsets), one combiner applies them, the add-on only adds or removes module nodes.
- **Effort L, note**: a direction for a later major version; the UI in the post is a mockup.

### 7. Gizmo nodes (Linear, Dial, Transform)
- **URL**: M/modeling/geometry_nodes/gizmos.rst and M/modeling/geometry_nodes/input/gizmo/linear_gizmo.rst - manual
- **Version / nodes**: since 4.3; `node_geo_gizmo_linear.cc` (Value, Position, Direction, out Transform),
  `node_geo_gizmo_dial.cc` (adds Screen Space, Radius), `node_geo_gizmo_transform.cc` (matrix).
- **Does / how**: the gizmo edits whatever is linked into Value. A link to a Group Input makes the handle show on the
  modifier, always while that modifier is active. Position must depend on the value or the handle jumps back to the
  origin. Join the Transform output into the geometry. Several values can be linked at once.
- **Gives (text mesh, plate, rigs)**: viewport handles for Depth, Bevel Width, plate margin, falloff radius, orbit
  radius, without any add-on drawing code.
- **Effort S to M, adopt**: far cheaper than the `GizmoGroup` route listed in `docs/08` line 191. Check: clutter,
  since propagated handles cannot be hidden by node selection, and behaviour through our nested groups.

### 8. Menu Switch behaviour
- **URL**: M/modeling/geometry_nodes/utilities/menu_switch.rst - manual
- **Version / nodes**: 5.2; `node_geo_menu_switch.cc`, `node_geo_index_switch.cc`.
- **Does / how**: only the active input is evaluated; sockets feeding inactive inputs are hidden in node and modifier;
  each item has a Boolean output; two Menu Switches on one menu socket conflict unless wrapped in one group.
  `menu_expanded` on the interface socket draws the items as a button row (`rna_node_tree_interface.cc`).
- **Gives (add-on and UI)**: every optional module (selector shape, easing, profile) should sit behind a menu so its
  settings disappear and its cost is zero; the Boolean outputs can drive the matching warnings.
- **Effort S, adopt** (audit what is already behind menus; expand the two-to-four-item menus).

### 9. `NodesModifier.is_input_used` and 5.2 modifier properties
- **URL**: N/5.2/python_api.md - developer docs; `source/blender/makesrna/intern/rna_modifier.cc` (`is_input_used`)
- **Version / nodes**: 5.2.
- **Does / how**: inputs are real RNA properties (`modifier.properties.inputs.<identifier>.value`, `.type`,
  `.attribute_name`; outputs and panel open states are generated too, see
  `source/blender/nodes/intern/geometry_nodes_srna.cc`). `modifier.is_input_used(identifier)` says whether a value has
  an effect under the current settings.
- **Gives (add-on)**: the sidebar (`extension/easy_text/ui.py`) greys or hides idle settings the way the modifier does.
  It already does this for node sockets (`is_inactive`) but not for modifier values. RNA properties also give proper
  animation and driver paths. `docs/03` still describes `p['value']` dictionary access; worth updating.
- **Effort S, adopt**.

### 10. Warning node and its propagation
- **URL**: M/modeling/geometry_nodes/output/warning.rst - manual
- **Version / nodes**: 5.2; `node_geo_warning.cc`; `Node.warning_propagation` (`rna_nodetree.cc`).
- **Does / how**: Error, Warning or Info; shown in the modifier's Warnings panel; propagates to parent groups by default;
  `mod.node_warnings` gives type and message in Python.
- **Gives (add-on)**: show the warnings in the Easy Text sidebar with a fix button (missing glyph, bevel clamped,
  too many letters). The add-on currently reads them only in the update check and smoke test.
- **Effort S, adopt**.

### 11. Node Tools
- **URL**: M/modeling/geometry_nodes/tools.rst - manual; N/5.1 and N/5.2 geometry_nodes.md
- **Version / nodes**: 5.2; `GeometryNodeTree.is_tool`, `node_tool_idname` (`rna_nodetree.cc`).
- **Does / how**: a node group becomes a menu operator; an asset catalog named like a menu puts it there. 5.1 registers
  one operator per tool with a settable idname; 5.2 remembers inputs and lets Python assign them. No Simulation zone and
  no Viewer in tools; shape keys are removed.
- **Gives (add-on)**: possible small mesh utilities ("mark face group", "apply profile to selection"). Tools edit
  existing geometry of the active object, so "create a text" stays an add-on operator.
- **Effort M, note**: little gain for a text generator.

### 12. Asset catalogs as menus, packed import, `ASSET` metadata
- **URL**: M/files/asset_libraries/catalogs.rst - manual; N/5.0/core.md, N/5.0/assets.md, N/5.2/assets.md
- **Version / nodes**: 5.0 to 5.2; `rna_asset.cc` (`catalog_id`, `tags`, `preferred_import_method`, `author`, `license`).
- **Does / how**: catalog paths become submenus of Add and Add Modifier; a top-level "Geometry Nodes" name is skipped.
  5.0 made "Pack" the default import method for custom libraries (packed data is read-only). 5.2 allows a preferred
  import method per asset. `UserPreferences.filepaths.asset_libraries.new(name, directory)` registers a folder
  (`rna_userdef.cc`).
- **Gives (add-on, builder)**: today the groups are assets in a file no library points to. Add `tags` and
  `preferred_import_method = 'APPEND'` (or the reusing variant; verify the enum ids) so a dragged `ET Text Mesh` stays
  editable and matches `update_file`; offer an opt-in "Add Easy Text to the Asset Browser" button. Whether extension
  rules allow writing that preference is unverified.
- **Effort S, adapt**: cheap, but the add-on's append path stays the main way.

### 13. New 5.2 helper nodes: Merge Points, clusters, strings, scene frame
- **URL**: N/5.2/geometry_nodes.md - developer docs
- **Version / nodes**: 5.2; `node_geo_merge_points.cc` (input "Merge ID"), `node_geo_cluster_by_distance.cc` (has
  "Group ID"), `node_fn_set_string_case.cc`, `node_fn_split_string.cc`, `node_fn_format_string.cc` (Format String is
  from 4.5); default input `SCENE_FRAME` (`rna_node_tree_interface.cc`).
- **Does / how**: merging is now two steps (cluster per group, then merge), Capture Attribute takes a selection,
  Transfer Attributes copies many attributes by index or ID, strings can change case and split into lists.
- **Gives (text mesh, animation)**: per-letter welding (hit 1); an "All caps" switch; number and counter animations with
  Format String; a hidden "Frame" input with Scene Frame default so previews and batch renders can override time.
- **Effort S each, adopt** the case switch and per-letter merge; **note** the rest.

### 14. For Each Element, Repeat and Simulation zones
- **URL**: M/modeling/geometry_nodes/utilities/for_each_geometry_zone.rst, .../repeat_zone.rst,
  .../simulation/simulation_zone.rst - manual
- **Version / nodes**: 5.2; `node_geo_foreach_geometry_element.cc`, `node_geo_repeat.cc`, `node_geo_simulation.cc`.
- **Does / how**: the manual says For Each is meant for large geometry per element and will likely always be slower for
  small pieces; splitting into elements is costly. Repeat has an Inspection Index for debugging. Simulation is evaluated
  only as frames advance, is cached, and is modifier-only.
- **Gives (animation engine, Levels)**: keep per-letter work as fields; use Repeat for Levels (few iterations); avoid
  Simulation for looks that must scrub and batch-render without baking.
- **Effort none, note** (a design rule).

### 15. Lists
- **URL**: N/5.2/geometry_nodes.md - developer docs
- **Version / nodes**: 5.2; `node_geo_field_to_list.cc`, `list_get_item.cc`, `filter_list.cc`, `sort_list.cc`,
  `closure_to_list.cc`.
- **Does / how**: arbitrary-length value lists; math nodes work on them element by element. String fields exist but
  string attributes on geometry do not.
- **Gives (animation engine)**: per-word or per-line colour and delay tables. Inference from the missing string
  attributes: CSV text rows are better fed from Python than through Import CSV.
- **Effort M, note**.

### 16. Bake node and modifier bakes
- **URL**: M/modeling/geometry_nodes/geometry/operations/bake.rst - manual
- **Version / nodes**: 5.2; `node_geo_bake.cc` (operator `object.geometry_node_bake_single`); `rna_modifier.cc`
  (`bake_directory`, `bake_target`, `bakes`).
- **Does / how**: stores intermediate geometry as Still or Animation, packed or on disk; no promise that another Blender
  version can read it.
- **Gives (performance)**: a "Freeze mesh" switch for long, heavy texts (Still bake between mesh stage and animation).
  Edits then do nothing until re-baked, and 5.2 files opened in 5.3 are the risk case.
- **Effort M, note**: only if timings show that the mesh stage dominates playback.

### 17. Viewer node and Timings overlay
- **URL**: M/modeling/geometry_nodes/inspection.rst, M/modeling/geometry_nodes/output/viewer.rst - manual
- **Version / nodes**: 5.2; `node_geo_viewer.cc`; `show_timing` (`rna_space.cc`), `execution_time` (`rna_modifier.cc`).
- **Does / how**: the overlay shows each node's last run time, frames sum their contents; field nodes are counted in the
  node that consumes them. 5.0 gave the Viewer many inputs, non-geometry values and bundle display.
- **Gives (builder)**: our frames already group the stages, so a performance test can record `execution_time` per
  modifier and fail on regressions, and docs can say which frame to watch.
- **Effort S, adopt**.

### 18. Essentials modifiers (Array and others) are node groups, not nodes
- **URL**: N/5.0/modeling.md - developer docs
- **Version / nodes**: 5.0+. There is no `node_geo_array*` in `source/blender/nodes/geometry/nodes/`; `Duplicate
  Elements` (`node_geo_duplicate_elements.cc`) is the built-in node.
- **Does / how**: Array (line, circle, curve, transform; gizmos; randomize), Scatter on Surface, Instance on Elements,
  Randomize Instances, Curve to Tube ship as Essentials node-group assets and modifiers.
- **Gives (looks, Levels)**: users can stack Array or Curve to Tube on our output. Our generated groups should keep
  using Duplicate Elements or Repeat, so they do not depend on an Essentials asset being imported.
- **Effort none, note**.

### 19. nodebpy (node trees from Python)
- **URL**: https://github.com/BradyAJohnston/nodebpy - repository; PyPI metadata licence **GPL-3.0-or-later**
- **Version / nodes**: requires `bpy>=5.2,<5.4` for its latest release (PyPI metadata).
- **Does / how**: builds node trees in code and lays them out. The repository already pins `nodebpy==520.35.1` as a
  build-time layout dependency.
- **Gives (builder)**: a reference for 5.2 socket handling. No code may be copied into our CC0 assets or repository.
- **Effort none, note**: keep it build-only; never ship it in the extension.

## Patterns in this bucket

1. **Cheap because instanced, expensive once split**: unique glyph processing (2), For Each warning (14), lazy Menu
   Switch (8), Timings (17).
2. **Modules behind a stable interface**: closures (4), bundles (5), declarative systems (6), Menu Switch (8), asset
   catalogs (12).
3. **The UI is moving into the node group**: gizmos (7), menu hiding (8), warnings (10), `is_input_used` (9), node tools
   (11). Less add-on drawing code is needed for the same quality.
4. **Grouping by ID solves per-letter problems**: Fill Curve Group ID (1), Cluster by Distance / Merge Points (13).
5. **5.x features that the modifier UI cannot show or that are young**: closures and bundles (4, 5), lists (15), SDF
   (3). Use them inside groups; keep user settings on ordinary sockets.

## The guide, checked

- **1.3 Layered text / "Blender 5.0 Array Node"**: wrong name. Array is an Essentials node-group asset and modifier, not
  a node (N/5.0/modeling.md; no `node_geo_array*.cc`). The Duplicate Elements alternative is right. Incomplete: the text
  stacks only along one axis; Levels need per-level inset/outset.
- **8.1 Fundamentals**: right on fields, domains and the diamond sockets. Incomplete: since 5.0 Ctrl+Shift+click toggles
  viewers, the Viewer takes several and non-geometry values (N/5.0/geometry_nodes.md); Ctrl+1..9 shortcuts since 4.5.
- **8.2 Setups**: incomplete for a text tool. Camera culling has a node since 4.5 (Camera Info, N/4.5/geometry_nodes.md).
  None of the five is text specific.
- **8.3 Architecture**: "Closures, Bundles, Volume Grids" are right for 5.0, but the list stops before 5.1 (Font socket,
  all String to Curves options as sockets, Fill Rule) and 5.2 (lists, geometry bundles, Mesh Bevel, new modifier API).
  "For Each Element processes islands cleanly in parallel and replaces slow loops" is misleading: the manual says it will
  likely always be slower for small elements. "Ctrl+G and mark as Asset" is right.

## Ideas the guide does not have

1. Fill Curve Group ID per letter: fixes joined letters (hit 1).
2. Glyph-local mesh work before Realize: repeated letters cost once (hit 2).
3. Viewport gizmo handles from nodes for Depth, Bevel, plate margin, falloff (hit 7).
4. Sidebar greys idle modifier inputs with `is_input_used`, and lists node warnings (hits 9, 10).
5. Closure hooks for custom selector and easing (hit 4).
6. Asset tags, preferred import method, opt-in library registration (hit 12).
7. "All caps" and number counter from the new string nodes (hit 13).
8. Performance budget test from `execution_time` (hit 17).
9. Bundles as the wire between animator modules (hits 5, 6).
10. (for bucket with audio/animation) Sample Sound Frequencies node in 5.2 drives letters from a sound file
    (N/5.2/geometry_nodes.md).
11. (for bucket with add-on UI) 5.2 adds `UILayout.textbox` for multi-line text input in panels (N/5.2/python_api.md);
    a direct fit for the multi-line headline field.
12. (for bucket with rigs) Empty objects can take GN modifiers in 5.2 (N/5.2/geometry_nodes.md).

## Duplicates

- Guide 1.3 (layers) and hit 18 (Array).
- Guide 8.3 (closures, bundles, volume grids, For Each, asset modularity) and hits 3, 4, 5, 12, 14.
- Guide 8.1 (Viewer) and hit 17.
- `docs/08` line 191 (viewport gizmos) and hit 7, which is a cheaper route to the same goal.
- Repository already has: menus, warnings, panels, assets and catalogs (hits 8, 10, 12 only add to them).

Not adopted: Named Layer Selection is for Grease Pencil layers (the manual files it under `grease_pencil/`), not text.

## Sources that refused or were thin

- WebFetch got HTTP 403 from developer.blender.org and docs.blender.org. The same notes and manual text were read with
  plain requests from projects.blender.org (and one developer.blender.org page, HTTP 200).
- Refused (403): https://www.blender.org/download/releases/5-0/ , https://projects.blender.org/blender/blender/pulls/112677 ,
  https://superhivemarket.com/products/motion-flow . PyPI's HTML page for nodebpy did not render (JSON metadata used).
- Searches were thin for: shipping an asset library from an extension, SDF text tutorials, closure-based text asset
  packs. Most third-party text packs are commercial product pages without technical detail; none was counted as a hit.
- Fewer of the hits are tutorials or forum answers than in other topics: official sources were more specific here.
- Nothing in this report was run in Blender; effects on our meshes (hits 1, 2, 7) are expectations to test.

## What the builder and the add-on should adopt, ranked

| Rank | Feature | What changes | Effort | Source |
|---|---|---|---|---|
| 1 | Fill Curve Group ID | `et_solid.py`: capture `et_char_index` on the curve domain into Group ID; check the following Merge by Distance per letter; add a verify case with touching letters | S | `node_geo_curve_fill.cc`; M/.../fill_curve.rst |
| 2 | `is_input_used` and warnings in the sidebar | `ui.py` greys idle inputs, shows `mod.node_warnings` | S | `rna_modifier.cc` |
| 3 | Gizmo nodes | Depth, Bevel Width, plate margin (Linear), falloff radius (Dial) in the top group; position follows value | S-M | M/.../gizmos.rst; `node_geo_gizmo_*.cc` |
| 4 | Timing budget, then glyph-local processing | record `execution_time` in smoke; if the mesh stage dominates, move clean, limit and bevel before Realize Glyphs | S, then M-L | M/.../instances.rst; M/.../inspection.rst |
| 5 | Menu audit | every optional module behind a Menu Switch; `menu_expanded` for short menus | S | M/.../menu_switch.rst |
| 6 | Asset polish | tags, preferred import method, optional "add to Asset Browser" operator | S | `rna_asset.cc`, `rna_userdef.cc`; N/5.2/assets.md |
| 7 | String nodes and frame input | "All caps", counter mode, hidden Scene Frame default input | S | N/5.2/geometry_nodes.md |
| 8 | Closure hooks | optional Custom Selector / Easing on `.ET Animation` (node editor only) | M | bundles-and-closures blog; `node_geo_evaluate_closure.cc` |
| 9 | Bundles between modules | one settings wire; base for stackable animators | M-L | N/5.0, N/5.1, N/5.2 geometry_nodes.md |
| 10 | SDF "soft" look, Still bake | optional extras after measuring | M | volume-grids blog; M/.../bake.rst |

## All URLs in this report

https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/curve/operations/fill_curve.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/instances.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/utilities/text/string_to_curves.rst
https://code.blender.org/2025/10/volume-grids-in-geometry-nodes/
https://code.blender.org/2025/08/bundles-and-closures/
https://code.blender.org/2025/05/declarative-systems-in-geometry-nodes/
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/gizmos.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/input/gizmo/linear_gizmo.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/utilities/menu_switch.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/output/warning.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/tools.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/files/asset_libraries/catalogs.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/utilities/for_each_geometry_zone.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/utilities/repeat_zone.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/simulation/simulation_zone.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/geometry/operations/bake.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/inspection.rst
https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/output/viewer.rst
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/4.5/geometry_nodes.md
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.0/geometry_nodes.md
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.0/modeling.md
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.0/core.md
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.0/assets.md
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.1/geometry_nodes.md
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.2/geometry_nodes.md
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.2/python_api.md
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.2/assets.md
https://github.com/BradyAJohnston/nodebpy
