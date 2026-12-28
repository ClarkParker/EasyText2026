# Bucket 5: layer stacks, presets, asset shelf (checked 2026-12-28)
Caveats: docs.blender.org and developer.blender.org pages returned 403. Blender facts come from source on `main` (dated 2026-12-28), NOT the 5.2 branch; re-check in 5.2/5.3. No add-on was installed or run.

## 1. Blender `generic_ui_list.draw_ui_list`
a) https://github.com/blender/blender/blob/main/scripts/startup/bl_ui/generic_ui_list.py
b) GPL-2.0-or-later  c) on main today; ships with Blender
d) UIList plus add/remove/move operators, driven by two data paths (list, active index), optional menu
e) Import and use for the layer list; add enable checkbox and rule icon in our own UIList.draw_item
f) Private-ish module (`bl_ui`); its path or signature can change between releases.

## 2. Grease Pencil layers and material slot UI
a) .../scripts/startup/bl_ui/properties_data_grease_pencil.py, properties_grease_pencil_common.py
b) GPL-2.0-or-later (header read in _common.py)  c) on main today
d) Row layout: list, side column with add/remove, move up/down, context menu; material slots are `template_list` over `material_slots`. GP layers use a C template (`template_grease_pencil_layer_tree`)
e) Copy the layout pattern only
f) The GP layer tree template is specific to GP data; add-ons cannot reuse it for their own collection.

## 3. Asset Shelf API (`bpy.types.AssetShelf`), pose library as reference
a) .../scripts/addons_core/pose_library/gui.py ; .../source/blender/makesrna/intern/rna_ui.cc
b) GPL-2.0-or-later (gui.py header)  c) on main today; shelf exists since 4.x
d) `bl_space_type`, `bl_activate_operator`, `bl_drag_operator`, `bl_default_preview_size`, `bl_options` (NO_ASSET_DRAG, DEFAULT_VISIBLE, STORE_ENABLED_CATALOGS_IN_PREFERENCES), `poll`, `asset_poll`, `draw_context_menu`, `get_active_asset`; popup shelves; catalogs
e) Phase 2: ship looks as node-group (or material) assets with previews and catalogs; `asset_poll` filters on a custom tag; activate operator applies the look
f) Shows assets (datablocks in .blend libraries) only, so plain JSON files cannot be tiles. For JSON use `bpy.utils.previews` + `template_icon_view` / icon grid (from API knowledge, not checked here).

## 4. Blender `AddPresetBase` / preset menus
a) .../scripts/startup/bl_operators/presets.py
b) GPL-2.0-or-later  c) on main today
d) Save/remove operator, preset menu and header popover; user preset folders via `preset_subdir`; writes `.py` (or XML for themes); handles collection properties (clear + add)
e) Pattern only: per-user folder, name sanitising (`as_filename`), bundled vs user presets
f) `.py` presets are executed code: unsafe to share. No JSON, no version field, no thumbnails.

## 5. Ucupaint
a) https://github.com/ucupumar/ucupaint
b) GPL-3.0  c) last commit 2026-12-25; 3.0.2; manifest `blender_version_min = 4.2.0` (5.x not stated on the pages read)
d) Mature non-destructive material layer stack that generates and maintains node trees from add-on data
e) Study its data-to-node-tree sync and version migration on load (from general knowledge of the project; code not read here); port ideas
f) Large and paint/texture oriented; vendoring is impractical and forces GPL-3.

## 6. RyMat / MatLayer (same author; counted once, identical last-commit date)
a) https://github.com/LoganFairbairn/matlayer , .../RyMat
b) GPL-3.0  c) last commit 2025-03-01; badge says Blender 4.0+; marked "in testing"; 5.x unverified
d) Simple PBR material layer stack UI over vanilla material nodes
e) UI reference for row design
f) Looks inactive for about 22 months.

## 7. Layer Painter
a) https://github.com/joshuaKnauber/layer_painter
b) GNU GPL (LICENSE file; version not read)  c) last commit 2023-12-12; 5.x unlikely without porting
d) Substance-style layer UI
e) Pattern reference only
f) Stale.

## 8. K-Tools Render Preset Manager
a) https://extensions.blender.org/add-ons/k-tools-render-preset-manager/
b) GPL-3.0-or-later  c) 1.3.1 (search result dates it Oct 2025); Blender 4.2+
d) JSON presets with import/export; changelog says exec()/eval() were removed in favour of safe attribute traversal
e) Port the JSON import/export and safe property-path setter pattern
f) Render settings only; code not inspected.

## 9. Blender-Addons-Presets (alexzhornyak)
a) https://github.com/alexzhornyak/Blender-Addons-Presets
b) GNU GPL (LICENSE file; version not read)  c) last commit 2025-08-23; 5.x unverified
d) Saves/loads add-on preferences as JSON
e) Reference for serialising nested property groups and collections
f) Preferences, not scene looks; no previews.

## 10. Higgsas Geometry Nodes Toolset (how a GN pack is distributed)
a) https://superhivemarket.com/products/geometry-nodes-groups
b) "Royalty Free" marketplace licence: NOT reusable in our code  c) listing says Blender 3.3-5.0
d) 180+ node groups with an add-on that adds menu categories; no preset or layer system found
e) Nothing to copy; only the idea of menu categories + node-group library
f) Licence.

## Not found / not checked
- No add-on with per-letter/word/line rule-based material layers turned up (one standard search; not proof of absence).
- Not checked: Sanctus Library, Simple Bake, Quick Motion, Animation Nodes, "Node Presets", Essentials per-object settings.
- No ready-made JSON preset schema/migration library found; the rules below are my proposal.

## Proposed schema (ours)
`{"format":"easytext.preset","schema":1,"kind":"look|animation","name":..,"blender":"5.2","layers":[{"enabled":true,"rule":"every_nth|word|line|random|face_group","params":{..},"material":"<name>"}]}`
Load: reject newer `schema`, migrate older with chained `v1_to_v2` functions, ignore unknown keys, whitelist property names, never exec. Materials by name from a bundled asset .blend. Preview: same-named PNG.

## Verdict
Data: a typed CollectionProperty on the object is the source of truth (enabled, rule, params, material pointer; later rows override), synced into generated node groups; presets are versioned JSON + PNG, never .py.
UI: `draw_ui_list` with material-slot style add/remove/reorder, rule settings for the active row below; presets as a preview-icon grid in our own UI.
Asset Shelf: later, only for looks that exist as real assets; not the preset store.
