# Development Rules

Target: Blender 5.3 (minimum 5.3.0, built with 5.3.1; owner's decision of 2026-12-31). Facts below that name
5.2.0 were measured there; one that is relied on again is re-checked at tag `v5.3.1`.

## Source of truth

The node groups are created exclusively from the builder scripts in `src/easytext_build/groups/`.
`assets/easytext_v3.blend` is a build artifact and is never edited in the node editor and saved back.
Prototypes may be created in the editor; they are exported with NodeToPython and then transferred into the builder style.

Every build additionally writes `assets/snapshots/<group>.json`. These snapshots are deterministic
(sorted keys, rounded floats) and are committed so that pull requests show readable diffs.
CI fails if the snapshots do not match the code.

## Naming conventions

- Node groups: prefix `ET `, e.g. `ET Text Source`, `ET Range Selector`. Internal helper groups start with `.ET ` (hidden in menus).
- Attributes on geometry: prefix `et_`, e.g. `et_char_index`, `et_word_index`, `et_line_index`, `et_weight`.
- Socket identifiers are stable: once published, an input keeps its identifier, otherwise user files lose their values.
- Every exposed input has a description, min/max (soft limits) and a subtype. No fake sockets as headings, use panels instead.
- Warnings for users go through the Warning node, not through socket names.

## Build and test

```bash
python -m easytext_build.build
python -m easytext_build.smoke
python -m easytext_build.verify
python -m easytext_build.update_check
python -m easytext_build.addon_check
pytest
ruff check .
```

`verify` measures the guarantees of ET Text Mesh on the built file (plain, bevelled, two lines with triangles):
every edge in exactly two faces, no loose or duplicate vertices, quads on sides and bevel, UVMap on corners,
caps inside 0..1, no U jump inside the band. It replaces an earlier scratch script that was never committed.

The smoke test loads the built file, checks that no node was loaded as `NodeUndefined`,
attaches the test group as a modifier to an object and evaluates it.

`addon_check` holds the add-on's operators outside the update path. So far the presets: on both kinds of text
Sign gives the plate, and Sign followed by any other preset leaves none (the Plate input is off and the
evaluated mesh has no face with the plate's material; the `et_*` helper attributes are not on the finished
mesh unless "Keep Helper Attributes" is on). It calls `ops.apply_preset`, the function behind the operator.

Since 3.0.8 `addon_check` also takes the old asset files of `EASYTEXT_OLD_ASSETS` (CI passes the same ones as
to `update_check`): on a text that still has old node groups every preset is applied through
`ops.apply_preset`. A preset that names a menu option the old groups do not have must return the input, raise
nothing and change no value (found with the 3.0.8 zip on a copy of the owner's 3.0.7 file: Reveal set Easing
to Quad, the old menu had no such option, the operator ended in a `TypeError` with half of the preset
applied); Headline and Sign must apply; after the update every preset applies.

`update_check` runs the add-on's update path (`extension/easy_text/update.py`) on files with old node groups:
a text with its values on the modifier (one bundled material renamed), one on the control panel (the user wrote
into a note), a node tree of the user with an Easy Text name that contains an Easy Text group, keyframes and
drivers carried over (`check_animation`, order 2: inputs keyed in the object's action, in an NLA strip, inside a
meta strip and in an action without a user, a driven input, drivers elsewhere that read an input by the
modifier's name and by its index, the same on the control panel; the values at three frames, the paths of the
actions without a user, one step of Undo), the cases that must stop (an animated input whose name the new
version does not have, a meta strip on the control panel's own animation, a newer group, an unreadable asset
file) and a new text before and after the update. By default the fresh build without its version stamp
plays the old version; there the socket identifiers are the same, so real old versions are named in
`EASYTEXT_OLD_ASSETS` (asset files, separated like `PATH`). CI takes them from the tags `v3.0.4`, `v3.0.5` and
`v3.0.6` (`git show v3.0.4:assets/easytext_v3.blend`). When the update code changes, also run a mutation test: break
one rule of the updater at a time and see the check fail (`dist/test-3.0.6/scripts/mutation.py` on the PC).

The motion case (`check_motion`, since 3.0.8) does not read values. It puts an animated text ("IIII", Offset
only, Hide Before Start off) under every Easing option the old version has, on the modifier and on the control
panel, and compares where the text is on its way at eleven frames before and after the update (the mean of the
mesh's vertices). A renamed menu option that is another curve fails here and nowhere else: with Ease In-Out
mapped to Quad + In-Out the text was off by 0.023 of the way at frame 17, with Smooth + In-Out the difference
is 0. A file that has the families already gets three of them, so the same groups must give the same motion.

### Releases

A release is the tag `v<version>` on a commit whose build is green. The version's section goes into
`CHANGELOG.md` first (heading `## <version> - <date>`). On the tag CI runs the whole build again, checks that the
tag matches `version` in `blender_manifest.toml`, and publishes a GitHub release with the add-on zip and that
section as its notes (job `release` in `.github/workflows/build.yml`). Nobody uploads a zip by hand.

### Group nodes as panels (found while building the Easy Text control panel)

- A panel-toggle socket is renamed by Blender to its panel's name: the toggle of panel `-- Bevel --` is the
  socket `-- Bevel --`, not `Bevel`. Every built group therefore stores its input name → identifier map as the
  ID property `et_sockets`; `SocketRef.resolve` and `core.group_socket` fall back to it, so wiring and the demo
  keep using the logical name (`Bevel`, `UV`).
- Links into a multi-input socket (Join Strings, Join Geometry) are inserted on top, so a list of sources has to
  be linked in reverse to keep its order. Visible as reversed text lines before the fix.
- Unlinked group-node inputs are editable widgets on the node (text fields, sliders, dropdowns, font and material
  pickers) and keep their values per node; `hide_value` on the interface socket would hide them.
- Frame text wraps to the frame width but is clipped at the frame height; size the frame for the text.
- The node editor overlay "Named Attributes" adds an "n Named Attribute" row to every group node that stores
  attributes; the demo turns it off for the panel view (`space.overlay.show_named_attributes`).

### Animation (found while building .ET Animation)

- A new Menu Switch node starts with the items A and B; clear them before adding your own (`core.menu` does).
- Input names must be unique across the whole interface, panels included: a second "Pivot" (animation centre next
  to the typography pivot) broke the menu defaults, so the animation one is called "Center".
- String to Curves' "Pivot Point" output is relative to the glyph instance; the glyph's place is the instance
  Position. `et_pivot` = Position + Pivot Point, stored on the instance domain and realized onto the points.
- A vector socket with subtype EULER stores radians and displays degrees: no conversion in the math, and defaults
  set from Python are radians.
- Instance attributes survive Realize Instances onto the points but not Fill Curve; .ET Solid carries them across
  with Sample Nearest + Sample Index (the list now includes word, line and pivot).

### Plate (found while building .ET Plate)

- Fillet Curve takes its mode as a menu socket (`"Poly"` with `Count` gives real corner vertices for the fill).
- Extrude Mesh moves the selected region and leaves no face behind: a closed slab is top + flipped copy extruded
  down + Merge by Distance, the same recipe as .ET Solid.
- A temporary face attribute (`plate_part`) feeds Mesh Face Set Boundaries to pick the top rim for Mesh Bevel and
  is removed afterwards; Mesh Bevel needs all five offsets set (see Phase 1 pitfalls).
- Geometry Proximity (target faces) against the text mesh gives the relief; Map Range with Smooth Step turns the
  distance into the bump.
- The relief top is an even Grid, not the subdivided cap (3.0.4): a top vertex nearer to the rim than the rim
  bevel is wide folds the bevel, and a subdivided n-gon puts vertices anywhere. The grid stops a band short of
  the rim (band = twice the rim bevel), cells that reach into a rounded corner are deleted (signed distance to
  the rounded rectangle), and Fill Curve (Triangles, Even-Odd) over the rim loop plus the grid's border closes
  the gap. The rim loop gets points a cell apart (Subdivide Curve), and rim points are not raised.
- A rim bevel wider than three quarters of the corner radius folds in the corners; a radius at its maximum
  leaves a 0.002 edge between two arcs (Fillet Curve, Limit Radius), which is welded before the bevel.
- Smooth shading (found 3.0.4, fixed with order 3): with Relief off the top is one n-gon, and the tilted normals
  of the rim bevel shaded across the whole top under glossy light (corner normals tilted by up to 7.93 degrees,
  measured in verify on 3.0.7). Fix: the faces at or above the top plane (position z > -Gap - 1e-5: top, band,
  relief) are one face set, everything below (rim bevel, sides, bottom) the other; Mesh Face Set Boundaries gives
  the rim edge and Set Shade Smooth (domain Edge, false) after Smooth Plate makes it sharp. The relief rises above
  the plane and stays smooth, and the rim points are never raised, so the sharp edge is level. `verify.check_plate`
  holds it: corner normals of the flat top within 1 degree of the face normal, one normal per shared vertex of
  the rim bevel.
- Underside (order 7, unit 1): the bottom is the flipped copy of the top, and with Relief on that copy carried the
  bump, so the relief showed on the back (343 vertices between -0.2 and -0.15 in the default case). Fix: Set
  Position puts every point of the copy back on the top plane (z = -Gap) before Extrude Down, so the underside
  is flat at -Gap - Thickness; the rim points lie on that plane already, so the sides stay closed and the mesh
  manifold. Same vertex and face counts as before (the flat bottom keeps the relief grid's faces). `verify`
  checks every plate case: the vertices of the faces that look down lie on one height.
- Material slots (order 3, unit 1; source at tag v5.2.0):
  - `nodes/geometry/nodes/node_geo_set_material.cc`, `assign_material_to_id_geometry`: with a partial selection
    on a geometry without slots it first adds an empty slot (`BKE_id_material_eval_ensure_default_slot`), then
    looks the material up among the slots and appends it when it is not there. It never replaces an empty slot,
    not even with all faces selected; with an empty material and an empty selection it still appends an empty
    slot (the slot 3 of every text in 3.0.7, from the disabled layers of `.ET Layers`).
  - Every mesh primitive (`node_geo_mesh_primitive_grid.cc` line 54, cube, cylinder, cone, circle, line, both
    spheres), Grid to Mesh, Volume to Mesh and Convex Hull call `BKE_id_material_eval_ensure_default_slot`: their
    mesh comes with one empty slot. Fill Curve and Curve to Mesh give a mesh without slots (measured, bpy 5.2.0).
  - `geometry/intern/realize_instances.cc` ~line 1550: a joined mesh with `totcol == 0` gets an empty slot "for
    the default material"; the slots of the joined meshes are merged in order and an empty one stays.
  - So in the groups: the plate material is set on every part before any Join Geometry (cap, relief grid, band);
    the relief grid is a line swept along a line with Curve to Mesh instead of the Mesh Grid primitive (same quads,
    same counts); a disabled layer's Set Material is switched out of the chain. `verify.check_materials` holds it
    for every case: no empty slot, every face's material index points at a material.

### Layers (found while prototyping .ET Layers, branch claude/proto-layers)

- A menu socket of the group interface may feed only one Menu Switch: linked to a second one, the socket's items
  become empty (a conflict between two enum definitions). So `.ET Layers` turns the rule menu into an integer with
  one Menu Switch and makes the per-rule choices with Index Switch nodes (`core.index_switch`), one for the element
  index (letter, word or line) and one for the result (every letter, Nth, range, random).
- Point attributes read in the face context of Set Material or Store Named Attribute are averaged per face by
  Blender; for `et_char_index`, `et_word_index` and `et_line_index` that is exact because every face of a glyph
  shares one index (checked: no face with mixed indices in the test texts). No Sample Index needed.
- The plate has `et_char_index` -1 but no word or line index of its own, so after the join it reads 0 for those.
  Decided: the rule applies to letters only; plate faces are painted whenever the slot's Plate checkbox is on
  (`is_plate OR picked`).
- Integer Math (`FunctionNodeIntegerMath`, inputs `Value`/`Value_001`, FLOORED_MODULO) keeps the modulo exact and
  negative-safe; Compare with data type INT takes plain `A`/`B`.
- Eight Set Material + Store Named Attribute stages cost nothing measurable on a text mesh (3.5k faces: 33 ms with
  all eight layers on vs 30 ms off, headless 5.2.0). The interface is the cost: ET Text Mesh grows to 178 inputs in
  27 panels, all still visible in the modifier (hiding comes with the layer UI, L2).
- A disabled slot must not run its Set Material: with an empty material and an empty selection the node still
  appends an empty material slot (see Plate, "Material slots"). Since order 3 the Set Material + store of a slot
  sit behind a Switch on the slot's checkbox.
- Orders 15 and 17 (2026-12-31, looked up at tag `v5.2.0`): String to Curves makes one instance per character,
  a space included, with an empty reference (`source/blender/nodes/geometry/nodes/node_geo_string_to_curves.cc`,
  `create_curve_instances`: `curve_legacy_to_curves` gives null, `instances.add_reference({})`), so
  `et_char_index` counts spaces and Realize Instances drops them; the instance attributes land on the curve domain
  of the realized curves (`source/blender/geometry/intern/realize_instances.cc`). `.ET Text Source` counts the
  glyphs that are there with two Accumulate Field nodes on the curve domain (rank inside the glyph by Group ID,
  then the number of first curves so far) and stores `et_letter_index`; the letter rules and the gradient use it.
  The modifier panel does not draw a panel whose sockets are all hidden in the modifier
  (`source/blender/nodes/intern/node_caller_ui.cc`, `interface_panel_has_socket`, called first by
  `draw_interface_panel_as_panel`), so every slot input of the Layers carries `hide_in_modifier` and the stack is
  gone from the modifier, not folded. The Exists output of Named Attribute is a field
  (`node_geo_input_named_attribute.cc`, `StructureType::Field`), so `.ET Animation` turns it into the single value
  a geometry Switch needs with Attribute Statistic (Max over faces) before it stores `et_color` again behind the
  wildcard removal; the capture is `GeometryNodeCaptureAttribute` with `capture_items.new("RGBA", name)`. Face
  colour attributes render in Cycles and EEVEE (`intern/cycles/blender/mesh.cpp`, `AttrDomain::Face`;
  `draw/intern/mesh_extractors/extract_mesh_vbo_attributes.cc`), and the material ET Tint reads `et_color` with
  the Attribute node (type Geometry).

### Levels (found while building .ET Levels and the bake, 3.0.20; measured in Blender 5.3.1)

- No node offsets a curve in 2D (349 geometry and function nodes listed); the offset is pyclipper 1.4.0 in the
  add-on. An extension bundles wheels in `wheels/` and names them in `blender_manifest.toml` (`wheels = [...]`);
  Blender installs the one that fits the platform.
- Reading geometry back: `object.evaluated_get(depsgraph).evaluated_geometry()` is a `GeometrySet`;
  `instance_references()` lists what its instances point at, and a reference that is a `GeometrySet` has
  `.curves` with `curve_offset_data`, `attributes["position"]` and the curve attributes. An instance of scale
  zero keeps the real coordinates there and does not change the object's bounding box. Instance attributes of
  String to Curves arrive on the curve domain after Realize Instances.
- Is Viewport (`GeometryNodeIsViewport`) is false in a render depsgraph: the probe is switched by it.
- Mesh to Curve keeps point attributes; Fill Curve drops them (`.ET Solid` fetches them by index). Extrude Mesh
  takes Offset Scale as a field, so one `.ET Solid` extrudes every level by its own depth.
- Set Material adds its material as a slot even when its selection is empty (as in the layers): a level that
  is off is switched out.
- A helper object in no collection is evaluated through Object Info and saved with the file (the modifier input
  or the panel's socket is its user). `bpy.app.timers` do not run in background mode: checks call the bake.
- Order 22 (cloud, 2027-01-01): a level runs the text's stages on its baked loops (Outline Clean, Solid, Bevel,
  Text UV, Finish), one chain per slot, with the level's Depth on Solid, Bevel and Text UV; Outline Clean on a
  closed poly loop from Mesh to Curve gives the bevel limit and u the bevel and the UVs need, and the loops
  keep their points (the probe's outline is already cleaned). A level off is a Switch to empty geometry in
  front of its chain, so its five group nodes evaluate nothing. `.ET Levels` has 355 nodes this way (3.0.20:
  235). The Transform node scales about the origin, so the placement is Translation = centre · (1 − s) +
  (0, 0, shift) with Scale (s, s, 1), and et_pivot is moved the same way, so the animation turns a scaled copy
  about its own letter.
- Drivers copied between node trees: `AnimData.drivers.from_existing(src_driver=...)` copies an F-curve; to
  rewrite its path afterwards, key the new path by the old `(data_path, array_index)`, not by `id()` of the
  Python object (bpy returns a new wrapper object on each access). The update check makes the case: it adds
  an input in front of the old `.ET Mesh Generation` interface (`interface.new_socket` + `interface.move(item,
  0)` moves every socket of the panel's node at once, no tree update needed) and drives Depth; without the
  keyed rewrite the driver keeps its index and drives Smooth Angle after the update.
- `NodeSocket.hide = True` on an unlinked input of a group node hides it on the node; the sidebar still reaches
  it by identifier (`Level Count` and `Level Outlines` on the panel's Mesh Generation node).
- Order 24 (cloud, 2027-01-01), Join Letters per level: the bake offsets every letter as before, then unions the
  offset polygons of the letters of a word (keyed by line and word index; pyclipper `CT_UNION` with non-zero
  fill, which keeps the outer rings and the holes the offset returns in opposite directions) into one body. The
  body carries et_char_index, et_letter_index, et_word_index, et_line_index and et_pivot of the word's first
  letter (the lowest character index), so `.ET Solid` fills it as one letter with holes and `.ET Animation`
  moves it with that letter; a word of one letter is written as without the switch. The field sits in each
  Level panel after Round; the add-on treats it as optional (`OPTIONAL` in levels.py): a text of 3.0.20 to
  3.0.24 reads it as off and the sidebar leaves the row out until the update. BAKE_VERSION 2. `check_levels`
  proves it on a word of four touching letters: joined one island, closed, fewer faces, letter 0 on every level
  face, and with a staggered entrance the body moves with letter 0; apart, four islands and the body of letter
  3 moves with letter 3.

### Rigs (found while building ET Light Rig and the camera orbit)

- Geometry Nodes instances of Light objects (Object Info with As Instance → Instance on Points) render as lights:
  verified headless with Cycles 5.2.0 (plane lit 0.82 vs 0.02 without the rig). EEVEE cannot be tested headless
  here (no EGL); it supports instanced lights as well.
- A light shines along its local -Z. Axes to Rotation with primary axis Z = direction away from the target and
  secondary axis Y = world up gives the aim rotation; Object Info in ORIGINAL space keeps the instance free of
  the light object's own transform.
- Empties take Geometry Nodes modifiers in 5.2, so the rig lives on an Empty; the source lights sit in a hidden
  collection and are still evaluated through the Object Info dependency.
- Camera orbit without node assets: a POLY spline arc with `use_path`, Follow Path with `use_fixed_location` and
  `offset_factor` keyframed through `camera.keyframe_insert('constraints["Orbit"].offset_factor', frame=...)`,
  plus Track To (-Z, up Y). Follow Path needs a real Curve object, not a Geometry Nodes curve.
- Modifier inputs from Python: `getattr(mod.properties.inputs, identifier).value = ...`, identifier from the
  group's `et_sockets` map (panel toggles are renamed), then `object.update_tag()` (`rigs.set_modifier_input`).

### Add-on (found while building extension/easy_text)

- Modifier inputs in 5.2 (breaking change, see `docs/reference/research-5.2-rigs-and-extension.md`):
  `mod["Socket_3"]` raises TypeError. `mod.properties.inputs` is an RNA struct with one property group per
  socket identifier; `slot = getattr(mod.properties.inputs, identifier)` and `slot.value` is typed: floats with
  their subtype, menus as enums whose identifiers are the option names ("Center"), ID pointers with a fixed type.
  So `slot.value = "Right"` sets a menu and `layout.prop(slot, "value")` draws the right widget (dropdown, ID
  search, unit slider). `mod.properties.inputs[identifier]["value"]` also works but bypasses RNA; after a write
  call `object.update_tag()`. Names can repeat across panels (the panel "Text" and the input "Text"), so look
  inputs up by identifier (`et_sockets` map, or filter `items_tree` by item_type).
- `Region.active_panel_category` is read-only, so a script cannot open the "Easy Text" tab; the window test draws
  the panels in the "Item" tab instead.
- Extensions: `blender --command extension validate <dir>` and `extension build` work headless with the real
  binary and check the manifest; the bpy wheel has no such command, CI zips with `easytext_build.package`.
  End-to-end check used here: `blender -b --command extension install-file dist/easy_text-<version>.zip --repo
  user_default --enable` into an empty `XDG_CONFIG_HOME`, then a `-b --python-expr` run confirms the module
  `bl_ext.user_default.easy_text` is enabled, the panel and operators are registered and Create Text appends
  ET Text Mesh from the bundled file.
- Appending a node group with `bpy.data.libraries.load(path, link=False)` brings its sub-groups, materials and
  fonts along; the add-on appends on first use and sets a fake user.
- Update path (`update.py`, 3.0.6), measured between 3.0.4 and 3.0.6: a new input shifts the identifiers of
  the inputs after it (46 of 66 moved), and a modifier keeps its values by identifier. Assigning the new group
  alone therefore shuffles the values (Margin X took the value of Plate Width) and leaves stale values on new
  inputs. So the update reads every value by name first, assigns the group, writes by name and sets inputs the
  old group did not have to the values of a fresh modifier. On the control panel the same goes by node name and
  input name.
- `libraries.load(..., reuse_local_id=True)` hands back groups appended earlier from the same file path, which
  after an add-on update are the old ones: until 3.0.5 a new control panel in a file with an older ET Text Mesh
  was wired to the old sub-groups and gave an empty text, and after an update it doubled five sub-groups
  (`.ET Solid.001` ...). Since 3.0.6 nothing loads with it. `assets.ensure_group` appends plainly and then
  shares by its own rule: a sub-group that came in under a numbered name gives way to the file's group of that
  name if the same version built it, otherwise the call is undone and raises `OtherVersion`. The update renames
  the old groups first, so the new ones arrive under their own names.
- What makes a group "ours": it carries the socket map `et_sockets` (every group since 3.0.0 does) and the name
  the build gave it. The name alone is not enough: a tree of the user called "Easy Text" was replaced by the
  first version of the update.
- Materials are referenced by the groups, not by name: the defaults of the material inputs and the material
  sockets of nodes. A material that the user renamed arrives a second time under its old name. The update maps
  such a copy onto the material of the file that held more than half of the places the old groups had for it,
  empty places included; a name match is only the fallback. Without the majority a material that the user
  picked on one panel node (a value, carried over later) became the default of every text when the bundled
  one was gone. After an append the materials have no fake user: one that loses its last place would be gone
  on the next save, so the update gives it a fake user and names it in the report. That is judged after the
  values are back in their places: before, a material picked on the panel was reported as lost.
- A frame's note text counts as a user of the text; an appended note has no fake user. Whether the user wrote
  into a note cannot be seen from the text, so the build stamps every note with the digest of its wording
  (`et_digest`). The update replaces a note whose wording matches its digest and keeps any other as a text.
- F-curve paths of modifier inputs read `modifiers["Easy Text"].properties.inputs.Socket_7.value` (also the
  ID-property form `modifiers["Easy Text"]["Socket_7"]`, with `_use_attribute` / `_attribute_name`), of a panel
  value `nodes["Text Settings"].inputs[5].default_value`: both break when identifiers or the input order move
  (3.0.4 → 3.0.9: Stagger `Socket_56` → `Socket_179`, Margin X on the panel's Mesh Generation node index 15 →
  17; a stale path then animates another input). Since order 2 the update carries them (`_Carry` in
  `update.py`): before the groups are replaced, every F-curve of the file (`bpy.data.actions`, whatever the
  action's place: assigned, in an NLA strip, inside a meta strip, without a user) and every driver (on an input,
  or reading one through a variable's `targets[].id` and `data_path`) is mapped to the input name through the
  old group's socket map (a panel path through node name and `_panel_sockets` key); after the new groups are in
  the names are looked up again, and after the values are back the paths are rewritten. A path can name the
  modifier or give its index (`modifiers["Easy Text"]`, `modifiers[0]`); the prefix stays as it is. An action
  without a user is attributed to the texts its path fits; one that fits texts of different groups stops the
  update. The slot's users decide which texts an assigned action belongs to; `ActionSlot.users()` can be out of
  date in a script (it still named the object after its NLA track was removed), so a path is still resolved
  against the modifier it names.
- The control panel's animation sits on the tree itself, so it moves to the new panel tree (`_move_animation`,
  source at tag v5.2.0): the action and its slot (`AnimData.action_slot` takes a slot of the action for another
  ID of the same type, `makesrna/intern/rna_animation.cc`, `rna_generic_action_slot_handle_set`), the NLA
  tracks with their strips (`NlaTrack.strips.new` builds action clips only, `makesrna/intern/rna_nla.cc`,
  `rna_NlaStrip_new` → `BKE_nlastrip_new`; so a meta or transition strip on the panel's animation stops the
  update; the strip's frame range is set after `scale` and `repeat`, which move it) and the drivers
  (`AnimData.drivers.from_existing(src_driver=)` copies an F-curve with its driver onto another ID,
  `rna_animation.cc`, `rna_Driver_from_existing` → `BKE_fcurve_copy`). Measured: the values of the new tree
  animate exactly as the old one's did once a modifier uses the tree (a tree nothing uses is not in the
  depsgraph and does not animate).
- An input whose name the new version does not have can only be known once the new groups are read: the check
  runs right after the append, and when a name is gone the new groups, materials, fonts and texts that came in
  are removed again (`bpy.data.batch_remove`), the old groups get their names back and the update stops; the
  file reads as before (`update_check` compares every name). `bpy.data` lists the objects under `objects` and
  `all_ids`, so a walk over every collection sees each object twice: `_all_ids` dedupes by `session_uid`.
- Meta strips exist for `update_check` only through the operator: `bpy.ops.nla.meta_add` runs headless when an
  area of the `Layout` screen is switched to `NLA_EDITOR` and passed with `temp_override` (screen, area, region,
  scene, view layer, `selected_nla_strips`, the object active and selected); the areas of the other screens
  fail the poll. `bpy.ops.ed.undo_push` and `bpy.ops.ed.undo` work in the bpy module (the check takes one step
  back after an update and reads the old values again).
- Reading an asset file with `libraries.load`, even only for its names, leaves an empty library entry in
  `bpy.data.libraries`; the update and `ensure_group` remove the ones they caused.
- `bpy.ops.wm.read_factory_settings` switches the add-ons of the profile off: a test script that needs the
  installed add-on must not call it.

### Edge profiles (found while building .ET Profile, prototype branch claude/proto-profiles)

Measured on 5.2.0 with a cube edge and with the text mesh; the UV band and `verify.py` rely on every point.

- **Mesh Bevel Profile input:** an empty geometry leaves the Shape behaviour untouched; a curve replaces Shape. The
  curve lives in the unit square and runs from (0, 1) to (1, 0): a straight line is a chamfer, a quarter circle
  about (0, 0) the convex round, about (1, 1) the cove. Blender snaps the two ends but does not normalise the
  interior, so `.ET Profile` scales custom curves to the unit square itself.
- **Placement:** profile point (x, y) lands at the inner point plus r (x along the cap normal, y along the wall
  normal). The profile therefore starts on the wall (0, 1) and ends on the cap (1, 0); a vertex's distance to the
  cap is r (1 - x), to the wall r (1 - y). The direction is taken from the geometry, the point order is irrelevant.
- **Sampling (corrected in order 21, source v5.3.1, the same code in v5.2.0):** Mesh Bevel takes the evaluated
  points of the profile's *first* spline (`sample_profile_curve`, `source/blender/nodes/geometry/nodes/
  node_geo_mesh_bevel.cc`) and resamples them to Segments + 1 points **linearly by point index**, not by length
  (`fill_from_custom` in `set_profile_spacing`, `source/blender/geometry/intern/mesh_bevel.cc`; the same table is
  built for the power-of-two segment count of the vertex meshes). The earlier measurement "evenly by length" was
  made on presets of equal chords (Round, Ogee, Step), where both agree. Every profile of `.ET Profile` is such a
  polyline: the node arcs have equal chords, the custom curve is resampled to 64 points, and the mouldings come as
  60 equal chords, so `.ET Text UV` (which resamples by length) and `verify` (which samples by index) see the same
  points. Corners of a step profile stay sharp only when Segments is a multiple of the step count (Step: 4, Double
  Step: 8); `.ET Profile` rounds Segments up.
- **Front and back loops run in opposite directions,** so an asymmetric profile (Ogee, Custom) comes out mirrored
  on the back cap when one Mesh Bevel does both loops. `.ET Bevel` bevels the front loop (Face Set Boundaries of the
  front faces) with the profile and the back loop with the mirrored profile (positions swapped, curve reversed).
- **One Menu Switch per menu socket:** a second Menu Switch linked to the same group menu input invalidates every
  link to it (`is_valid` False, empty enum items). `.ET Profile` selects the curve with a single Menu Switch and
  carries per-preset facts (length, segment multiple, flags) as a point attribute on each curve, read back after the
  switch with Attribute Statistic.
- **Bound Box pads curves by their point radius** (1.0 on curve objects): set the radius to 0 before measuring.
- **Band V at outline corners:** `.ET Text UV` locates a bevel vertex by its distance to the cap plane and, where
  the profile runs parallel to the wall axis (the treads of Step and Double Step, the inflection of the Ogee), by
  its distance to the wall *plane* of the un-bevelled solid: the nearest wall point from Geometry Proximity,
  projected onto the wall normal from Sample Nearest Surface. The plain distance to the finite wall face is too
  long at concave outline corners (the perpendicular foot lies beyond the face). At sharp convex corners Mesh Bevel
  clamps the offset, so a few ring vertices sit closer to the walls than the profile says; their band V follows
  their actual position along the profile. Vertices of the patches Mesh Bevel builds at outline corners lie between
  the ring levels and get a nearest-point V. `verify.py` counts both kinds and requires band V to be exact on every
  other bevel corner.
- **Narrowed bevel (3.0.5):** where `.ET Bevel` narrows the bevel (`et_bevel_limit`), the ring vertices sit at the
  profile's cap and wall distances times the width of that vertex, not times r. Measured on 5.2.0, default text,
  Bevel Width 0.02, Chamfer and Step: all 5030 vertices lie on a ring level in units of their own width, 4618 in
  units of r; Mesh Bevel copies `et_bevel_limit` to the vertices it creates. `.ET Text UV` and `verify.py`
  therefore measure positions in that width (`corner_width` in `et_bevel.py`), keep V in units of r and spread
  the wall between the two bevels over the same V range everywhere, so the band stays a rectangle. `verify.py`
  checks those corners like all others: per profile no corner in patches, 44 to 92 of 16096 at clamped corners
  (172 to 300 before, with one radius for the whole mesh), 1664 on a narrowed bevel. Since 3.0.11 (limit by
  clearance): none at clamped corners, 2304 on a narrowed bevel.
- **nodebpy layout** aborts on `.ET Text UV` with an assertion in its stack contraction although the tree is
  acyclic; `GroupBuilder._arrange` falls back to the block layout for that tree.
- **Mouldings (order 21, 2027-01-01):** the fourteen named profiles are point lists in
  `src/easytext_build/mouldings.py` (no bpy), shared by the group, `verify` and `tests/test_mouldings.py`. Each is
  built from lines and fine arcs (64 points a quarter), then resampled by length to 60 equal chords and handed to
  the group as one Index Switch of 61 vectors read per index by a Points node (one node holds the shape; Index
  Switch has no item limit, `node_geo_index_switch.cc`). Shoulders are commensurate: a shoulder and the arc beside
  it are whole multiples of one unit (Bullnose: shoulder q = L/(4 + L) with L the length of a unit quarter arc, the
  arc four shoulders long), so the shoulder sits on a chord end and on a sample whenever Segments is a multiple of
  the profile's count (6 for Bullnose, Roman Ogee, Flat Chamfer, Fillet and Cove, Double Bead, Double Cove, Triple
  Step; 5 Thumbnail; 4 Bead; 3 Faceted; 2 Stair Round; none for Cavetto, Scotia, Reverse Ogee). `.ET Text UV` finds
  a bevel vertex by its cap distance first, so every moulding is monotone (x never back, y never up): a true
  half-round bead at the corner is impossible this way; Bead and Double Bead stand on the chamfer as quarter arcs,
  Double Cove is their mirror. The update carries a menu option by name, so the new options could go in before
  Custom (the identifiers of a rebuilt Menu Switch are its creation order, `next_identifier` in
  `node_geo_menu_switch.cc`).
- **Bevel zone at its planes (order 21):** `.ET Text UV` sorted a vertex into the bevel by `z > Depth - w` (and
  `z < w`), so a ring exactly on that plane counted as wall and took the wall's end V. A shoulder along the wall
  (a profile piece at x = 0) puts whole rings there; the zone now includes the planes with a tolerance of 0.2 % of
  w (`ZONE_EPSILON`; Mesh Bevel's rings sit off the plane by up to 1e-4 w). The side faces are one quad strip
  between the two rings, so no side-only vertex is near a plane and the round profile's value there is the same.

### Number text (found while building the Number source, order 23, 2027-01-01; source tag v5.3.1)

- `.ET Text Source` carries the Source menu (Text, Number) and the number inputs as a closed panel at the end of
  its interface; `ET Text Mesh` declares the same panel after Levels. Appended last in both, so the identifiers
  (modifier) and the input indices (control panel node) of every older input stay and the update keeps every
  value; a text of an old version gets Source = Text, the menu's default.
- Menu Switch with strings: the node's data type list is the tree's valid socket types (`node_geo_menu_switch.cc`,
  the `data_type` enum filter) and a geometry tree takes SOCK_STRING (`node_geometry_tree.cc`,
  `geometry_node_tree_socket_type_valid`). Two string switches: Format and Source.
- Scene Time: `Seconds = frame / (frs_sec / frs_sec_base)` (`node_geo_input_scene_time.cc`); Frame / Seconds is
  the scene's frame rate (0 at frame 0, where the Math node's divide is safe), so the frame part of the timecode
  follows the scene without an input of its own.
- Map Range (FLOAT, Linear, Clamp) holds the value at From before Start Frame and at To after Start Frame + Number
  Duration, which has a minimum of 1.
- Value to String: FLOAT writes `std::fixed` with Decimals places; INT pads with zeros to Padding characters
  (`node_fn_value_to_string.cc`). Integer Math DIVIDE_FLOOR and MODULO split the whole seconds; Float to Integer
  FLOOR takes the whole seconds and the frame part, the latter with 0.001 frame of slack (`fraction * fps +
  0.001`), so a value that is a whole number of frames does not fall to the frame before in float32.
- The sidebar shows the number inputs only with Source = Number (`GATED` in ui.py); the modifier's own panel
  greys them by itself through socket usage inference (`MOD_nodes.cc`, `infer_group_interface_usage`).
- Checks: `smoke` compares the glyph mesh of Source = Number at a frame with Source = Text and the expected
  string typed (16 strings over the four formats, values exact in float32); `addon_check` applies Count Up and
  Countdown on both kinds of text (one digit grows to three, three shrink to one, Source Text restores).

### Demo file: window layout and screenshots

`build` writes the demo scene headless. The window layout (workspace "Easy Text", camera view on top, node editor
below, properties on the modifier tab) is applied afterwards by `easytext_build.demo_ui` in a real Blender 5.2.0
window, because headless Blender neither switches workspaces nor keeps area changes in the saved file. It runs under
Xvfb (see README) and also captures a screenshot of every node group into `docs/screenshots/` for layout review.

What the script has to work around (all verified on 5.2.0):

- `window.workspace = ...` and redraws only happen in Blender's event loop, so the work is a generator driven by
  `bpy.app.timers`; every `yield` hands one tick to the event loop.
- The timer must be registered with `persistent=True`; a file load removes all other timers.
- After `wm.open_mainfile` the old window reference is gone; fetch `window_manager.windows[0]` again.
- `screen.screenshot_area` reads the GL front buffer, which stays black on a virtual display; the X server is
  captured instead with ImageMagick's `import` and cropped to the area.
- Areas are joined with `screen.area_join(source_xy, target_xy)` (5.x signature); `space_type_set_or_cycle` changes
  an area type, `screen_full_area` / `back_to_previous` maximise the node editor for the screenshots.

## Target version

Blender 5.2 LTS, Python 3.13. Checked on Blender 5.3.1 as well (bpy wheel, 2026-12-28): the 5.2-built assets load,
smoke and verify give identical numbers, and a rebuild with 5.3.1 differs only by the new "Preserve Normals" input
of Realize Instances (default off, same result). Files saved by 5.3 do not open in 5.2, so keep 5.2 copies of the
.blend files when testing in 5.3. The build and CI stay pinned to bpy 5.2.0. API specifics that the builder relies on:
`tree.interface.new_socket/new_panel` (4.0), nested panels (4.4), panel toggles (4.5),
`default_input` on sockets (4.1), font socket (5.1), modifier properties via `modifier.properties` (5.2).

## API facts Blender 5.2.2 (verified via bpy wheel, 2026-10-10)

- `NodeTreeInterfaceSocket`: `structure_type` ∈ AUTO, DYNAMIC, FIELD, GRID, LIST, SINGLE; `default_input` ∈ VALUE, INDEX, ID_OR_INDEX, NORMAL, POSITION, INSTANCE_TRANSFORM, HANDLE_LEFT, HANDLE_RIGHT, SCENE_FRAME, UNIFORM_IMAGE_COORDINATES, SELF_OBJECT; `is_panel_toggle`, `menu_expanded`, `optional_label`, `hide_in_modifier`, `force_non_field` (deprecated) are present. Subtypes are set by string (`DISTANCE`, `FACTOR`, `ANGLE` …).
- `String to Curves` no longer has node properties; everything is sockets: String, Size (Distance), Font (`NodeSocketFont`), Align X / Align Y / Pivot Point / Overflow (menu sockets with text values such as `Left`, `Top Baseline`, `Midpoint`, `Overflow`), Character/Word/Line Spacing, Text Box Width/Height. Outputs: Curve Instances, Remainder, Line, Word, Pivot Point. Default font is `Bfont Regular`.
- `Fill Curve`: sockets Curve, Group ID, Mode (menu, default `Triangles`), Fill Rule (menu, default `Even-Odd`).
- `Extrude Mesh`: property `mode` (VERTICES/EDGES/FACES), sockets Mesh, Selection, Offset, Offset Scale, Individual; outputs Mesh, Top, Side.
- `Mesh Bevel` (5.2): sockets Mesh, Selection, Affect Kind, Offset, Miter, Spread, Segments, Shape, Profile …; outputs Mesh, Vertex Face, Edge Face, Outer Edge, Mid Edge.
- `Menu Switch`: properties `enum_items`/`enum_definition`, `data_type`; inputs `Menu`, `Item_0`, `Item_1`, … `Index Switch`: `index_switch_items`, `data_type`.
- `Switch`: property `input_type`, sockets Switch/False/True with fixed identifiers.
- `Math`: input identifiers `Value`, `Value_001`, `Value_002` (names are identical, so use identifiers in the builder).
- `Warning`: inputs Show, Message; property `warning_type`.
- String nodes 5.2: `FunctionNodeTrimString` (not `GeometryNode…`), `FunctionNodeStringLength`, `GeometryNodeStringJoin`, `FunctionNodeInputSpecialCharacters` (Line Break, Tab).
- SDF: `GeometryNodeMeshToSDFGrid` (Voxel Size, Band Width) → `GeometryNodeSDFGridOffset` (Distance) → `GeometryNodeGridToMesh` (Threshold, Adaptivity).
- Camera: `GeometryNodeInputActiveCamera`, `GeometryNodeCameraInfo` (Projection Matrix, Focal Length, Sensor, Shift, Clip, Focus Distance, Is Orthographic, Orthographic Scale).
- Gizmo: `GeometryNodeGizmoLinear` (Value, Position, Direction; `color_id`, `draw_style`).
- Modifier: `mod.properties.inputs[<identifier>]`, `.outputs`, `.panels`; `mod.node_warnings`, `mod.bakes`, `mod.bake_target`.

## Pitfalls in the 5.2 API (found while building ET Text Mesh)

- **Mesh Bevel:** The inputs `Start Left Offset`, `Start Right Offset`, `End Left Offset`, `End Right Offset` have a default of 0.1 and override `Offset`. Without setting them explicitly, spikes appear at corners, non-manifold edges, and duplicate vertices with an odd segment count. With all five offsets set to the radius the result is clean. `Miter = True` on text outlines makes the geometry explode (faces with hundreds of corners).
- **Mesh Bevel, offsets per edge end** (found by experiment, same in 5.2.0 and 5.3.1; there is no clamp-overlap input): `Start Left/Right Offset` belong to the edge's vertex 1 and `End Left/Right Offset` to its vertex 2 (`Edge Vertices` → `Vertex Index 1/2`); left and right of one end take the same value. A field read with Evaluate at Index at those two vertices narrows the bevel per point.
- **Extrude Mesh, unlinked `Offset`:** an unlinked Offset socket means "along the normal" and ignores its `default_value`. A fixed direction must be linked, for example from Combine XYZ.
- **Fill Curve** does not carry over point attributes of the curve. Transport via `Curve to Points` (property `mode = 'EVALUATED'`) → `Sample Nearest` (only mesh/point cloud as source) → `Sample Index`.
- **Extrude Mesh** and **Mesh Bevel** copy vertex attributes to new vertices (no interpolation).
- **Set Material** with a selection on a mesh that already carries `material_index` creates an empty slot 0. Set the first material without a selection directly after the Fill, then overwrite selectively.
- **Menu inputs** on the group interface get their entries via the linked node; `default_value` can only be set after linking (builder: `menu_default()` in `finish()`).
- **Font socket:** Without a default font, String to Curves yields the error "Font not specified". Built-in font via `bpy.data.fonts.load('<builtin>')` (name `Bfont Regular`).
- **String to Curves** creates an empty instance (reference `None`) for spaces; the instance index counts spaces.
- **Modifier inputs in Python 5.2:** `mod.properties.inputs[identifier]` is an `IDPropertyGroup` with keys `value` and `type` (`p['value'] = …`). After setting, `mod.node_group = mod.node_group` plus `ob.update_tag()`, otherwise the evaluation stays stale. Inputs with the same name (e.g. "Width" in two panels) need the identifiers, not the name.
- **Remove Named Attribute:** `Pattern Mode` knows only `Exact` and `Wildcard` (`et_*`).
- **Delete Geometry** on curve points works for cyclic poly curves without side effects; `Offset Point in Curve` always returns valid neighbors for cyclic curves.
- **Blender 5.2.0 vs 5.2.2:** 5.2.0 does not carry the font and material defaults of the group interface over into the modifier inputs ("Font not specified"), 5.2.2 does. Therefore all datablock inputs go through `GroupBuilder.fallback()` (Compare "Is None" + Switch with node default). The build is pinned to `bpy==5.2.0` so that the files correspond exactly to the lowest target version (5.2.2 writes file subversion 45, 5.2.0 reads 44).
- **Datablocks referenced only as a socket default** (font, materials) need `use_fake_user = True`, otherwise they are missing after saving.
- **Node groups without users** are discarded on saving; set the asset mark or `use_fake_user`.

## Source of truth: the Blender source

The owner's GitHub mirror of Blender (`github.com/blender/blender`) is the reference for every node and API
fact: a sparse clone of the folders `source/blender/nodes`, `source/blender/makesrna/intern`, `scripts/startup`,
`scripts/modules` and `doc/python_api` at tag `v5.2.0` (29 MB). Commands, paths and the citing rule are in the
project skill `.claude/skills/blender-source/SKILL.md`. First lookup (v5.2.0, `node_geo_mesh_bevel.cc`): Mesh
Bevel declares, besides the four end offsets and Offset, a Miter switch, Spread and the menu Affect Kind; its
output propagates all input attributes. Miter and Spread are not used by `.ET Bevel` yet; worth a look against
the corner limit of 3.0.4.

Looked up for the bevel limit by clearance (3.0.11, 2026-12-29, tag `v5.2.0`, files read from the tag and the
sockets read back from Blender 5.2.0 on the PC):

- `source/blender/nodes/geometry/nodes/node_geo_proximity.cc`: inputs `Geometry` (identifier `Target`),
  `Group ID`, `Sample Position` (identifier `Source Position`), `Sample Group ID`; outputs `Position`,
  `Distance`, `Is Valid`; property `target_element` (POINTS, EDGES, FACES; default FACES). With EDGES it builds
  one BVH tree of the target's edges per group id (`bvhtree_from_mesh_edges_init(mesh, group_mask)`); a sample
  whose group id has no group in the target gets `Is Valid` false. `.ET Outline Clean` measures against the
  outline's own edges (Curve to Mesh without a profile), grouped by `et_char_index`, so a letter is never
  limited by its neighbour.
- `source/blender/nodes/geometry/nodes/node_geo_switch.cc`, `LazyFunctionForSwitchNode::execute_single`: with a
  condition that is a single value the node marks the other input unused (`params.set_input_unused`) and
  requests only the one it passes on; with a field as condition it needs both. The limit sits behind such a
  switch on the group input Bevel, so the search does not run for a text without bevel (measured: 0.03 s
  instead of 0.07 s for the panel text).
- Found by experiment (5.2.0, the same in 5.3.1): Fill Curve fills all glyphs at once, so two letters whose
  corners coincide share that vertex afterwards ("www" in the built-in font); Mesh Bevel builds a sliver from
  it. And a floor on the width of a limited corner that is wider than the stroke folds the bevel there; the
  floor is therefore capped (`NARROWEST_AT_MOST` in `et_bevel.py`).

Looked up for order 9, letters that touch and holes of system fonts (2026-12-29, tag `v5.2.0`, measured with
bpy 5.2.0 in the container):

- `source/blender/nodes/geometry/nodes/node_geo_curve_fill.cc`: input `Group ID` (integer field on the curve
  domain, "An index used to group curves together. Filling is done separately for each group"). A single value
  fills everything in one triangulation; a field makes an `IndexMask` per group id and triangulates the groups
  one after the other, so curves of different groups never share a vertex. The output keeps no attribute of
  the curves (`propagate_all_geometry` is declared, but the code says "in this particular case we don't
  propagate the attributes"). Measured: vertex i of the cap is point i of the input curves, in order, for the
  built-in font, DejaVu Serif and FreeSerif at two text lengths; curves that cross (the built-in euro) append
  their intersections after the points. `.ET Solid` reads `Group ID` from `et_char_index` (stored per glyph on
  the instance domain before Realize Glyphs, on the curve domain after) and reads the cap's attributes by
  index where the position agrees, by nearest point where not.
- Fill Curve, mode N-gons (`CDT_CONSTRAINTS_VALID_BMESH_WITH_HOLES`, `_NONZERO` for the Non-Zero rule), in
  Blender 5.2.0: a text of ONE glyph whose outer contour runs clockwise with counter-clockwise holes, the
  TrueType way (DejaVu, FreeSans, Arial, Times New Roman, Blender's own `DejaVuSansMono.woff2`), comes out as a
  filled disc with the hole's edges loose, under both fill rules, on Linux and Windows alike (the bpy 5.2.0
  wheel and the Blender 5.2.0 Linux binary in the container, Blender 5.2.0 LTS for Windows on the owner's PC;
  measured on O, B, a, e, 8). A text of two or more glyphs keeps its holes, so does a glyph with the built-in
  font's turn (outer contour counter-clockwise), and so does mode Triangles. Blender 5.3.1 keeps them in every
  case. `tools/fill_probe.py` reproduces it with raw nodes, one glyph per run (corrected 2026-12-29 by both
  sessions: the first reading, "every TrueType font, in the container only", came from two tests with
  different texts). Cause and fix in the Blender source: in `source/blender/blenlib/intern/delaunay_2d.cc` at
  `v5.2.0` the original face ids that decide which faces stay are set for counter-clockwise input faces only,
  so inside a clockwise face every edge was dissolved; commit `490e0b283c992cf3f8db2e11b825a59fa287d5d0`
  (2026-09-10, "Fix #163256: error where filling curves with holes only output a hole", in `v5.3.1`, not in
  `v5.2.0`) makes the WITH_HOLES output types keep faces by their hole status instead (`use_hole_status`), as
  the even-odd and non-zero rules accept either orientation. Its sibling `211a20a96b12201ff9718522def5467206f6a47a`
  (same day, "CDT output could differ between platforms": the edges to dissolve were sorted by length alone,
  an unstable order) means other CDT results of 5.2.0 can differ by platform; the lost hole is not one of them.
  `.ET Outline Clean` reverses a glyph with contours of both turns whose signed area sum is negative
  (Accumulate Field of the cross product per glyph, Reverse Curve with a selection), so every font fills like
  the built-in one in 5.2.0 as well. A glyph whose contours all turn one way (the built-in euro: three
  clockwise outlines that cross) keeps its turn. `verify` has the cases "holes, one glyph" and "holes, one
  glyph, bevel" (the shipped font, "O"): they fail on the 3.0.12 asset in 5.2.0 (1 front cap face instead of
  2, 96 loose edges) and pass from 3.0.13 on (order 11).
- Fonts in Blender's datafiles (`bpy.utils.system_resource("DATAFILES")/fonts`): WOFF2 only in 5.2
  (`DejaVuSansMono.woff2`, `Inter.woff2`, Noto families); `bpy.data.fonts.load` reads them and String to Curves
  uses them, so `verify` has a TrueType-turn case on every machine.

Looked up for the animation engine (2026-12-29, tag `v5.2.0`):

- `node_geo_input_scene_time.cc`: outputs `Seconds` and `Frame`. `node_geo_object_info.cc`: inputs Object,
  As Instance; outputs Transform (matrix), Location, Rotation, Scale, Geometry; property `transform_space`
  (`RELATIVE` gives the object's place relative to the modifier's object). `node_fn_transform_direction.cc`:
  Direction × Transform → Direction (used for the Origin's X axis). `node_fn_random_value.cc`: Min, Max, ID,
  Seed per data type. `node_geo_attribute_statistic.cc`: Mean, Median, Sum, Min, Max, Range, Standard Deviation,
  Variance. `node_geo_accumulate_field.cc`: Value, Group ID → Leading, Trailing, Total.
- `node_shader_map_range.cc`: `interpolation_type` LINEAR, STEPPED, SMOOTHSTEP, SMOOTHERSTEP; `clamp`
  (`rna_nodetree.cc`, `def_map_range`). `node_shader_tex_noise.cc`: `noise_dimensions` 1D–4D, W only with 1D or
  4D; inputs Vector, W, Scale, Detail, Roughness, Lacunarity, Offset, Gain.
- `node_shader_curves.cc` / `rna_nodetree.cc` `def_float_curve`: `ShaderNodeFloatCurve` with inputs Factor and
  Value, property `mapping` (CurveMapping); `rna_color.cc`: `CurveMapPoint` has `location` and `handle_type`
  (AUTO, AUTO_CLAMPED, VECTOR), `curve.points.new(x, y)`; call `mapping.update()` after editing. The engine
  draws the Material 3 motion curves as Float Curves through five sampled points of the CSS cubic-bezier.
- `node_geo_menu_switch.cc`: items from `enum_definition`; the node evaluates only the used inputs for
  geometry, all of them for fields (they are cheap math). Pitfall met: a group panel that carries the same
  name as a menu socket ("Easing" panel and "Easing" input) made `items_tree[name]` return the panel; the
  builder now resolves menu defaults through the socket identifier (`core.finish`).
- Old Easing options of 3.0.x and the engine's families (table `RENAMED_OPTIONS` in `update.py`, used by the Update
  button): Ease In = Quad + In, Ease Out = Quad + Out (both t² and 1 − (1 − t)²), Ease In-Out = Smooth + In-Out
  (the old node was Map Range SMOOTHSTEP, 3t² − 2t³; Smooth is the family 1.5a² − 0.5a³, whose In-Out is that
  curve to the digit; Quad In-Out would differ by up to 0.037), Overshoot = Back + Out (same c1 and c3).
- Easing constants after Penner, read in the easings.net source (GPL, maths only): Back c1 = 1.70158,
  c3 = c1 + 1; Elastic c4 = 2π/3; Bounce n1 = 7.5625, d1 = 2.75. Spring is our own closed form,
  `1 − e^(−6p)·cos(2π·(0.25 + 1.75·bounce)·p)` as the Out shape; all families are written as In and turned
  by the direction logic (Out = 1 − f(1 − p), In-Out = f(2p)/2 or 1 − f(2 − 2p)/2) with one evaluation.
- Panel card height: `H_ANIM` in `et_easy_text.py` is measured in a 5.2.0 window with
  `node.dimensions` after `wm.redraw_timer` (scratch script, Xvfb): the Animation node draws 928 px where the
  old one drew 740 px for the recorded 703, so 882.

Looked up in research round 6 (2026-12-31, tag `v5.2.0`, read from the tag, not run in Blender; reports in
`docs/reference/research-round6/`):

- `source/blender/nodes/geometry/nodes/node_geo_mesh_bevel.cc` and `source/blender/geometry/intern/mesh_bevel.cc`:
  Mesh Bevel has no overlap clamp. The only clamp in Blender's bevel code is `bevel_limit_offset` in
  `source/blender/bmesh/tools/bmesh_bevel.cc`, which runs only with `limit_offset` true; the node's kernel sets
  `limit_offset = false` and never changes it (the modifier's "Clamp Overlap" is the BMesh operator's slot).
  Miter and Spread are evaluated on the corner domain: Miter fills outer corners with a patch and inner corners
  with an arc, Spread moves the arc's bound vertices along the edges and is used only with Miter on. Neither
  changes the bevel width, so neither is a fix for a thin cap face or a hairline (order 13). The offsets are
  taken as given: `.ET Bevel`'s width per vertex stays the only guard.
- `source/blender/nodes/geometry/nodes/node_geo_boolean.cc`: Mesh Boolean has three solvers, Exact (with Self
  Intersection and Hole Tolerant), Float (the node's default, "without support for overlapping geometry") and
  Manifold ("works only on manifold meshes"); the solver is a node property, not a socket.
- Math node (`source/blender/nodes/shader/nodes/node_shader_math.cc`, `source/blender/nodes/intern/math_functions.cc`,
  GLSL `gpu_shader_common_math.glsl`): Fraction is `x - floor(x)`, so a negative input wraps into [0, 1);
  Floored Modulo is `x - floor(x / y) * y`; Modulo is the truncated remainder; Ping-Pong and Wrap are floor-based
  and periodic for negative input; Snap is `floor(x / y) * y`, it rounds down. Consequence for `.ET Animation`:
  the `MAX(t, 0)` before `FRACT` is what breaks the Loop mode for delayed letters; without it the loop is exact.
- Repeat zones in shader trees: `RepeatZoneType` is registered for all tree types
  (`source/blender/nodes/intern/node_register.cc`); the shader add menu offers it as "Repeat"
  (`scripts/startup/bl_ui/node_add_menu_shader.py:482`); `source/blender/gpu/intern/gpu_material.cc:169`
  allows preserved repeat zones; `source/blender/nodes/intern/shader_nodes_inline.cc` requires a constant
  Iterations value ("Iterations input has to be a constant value") and keeps a zone as a GPU loop only for
  Int, Float, Bool, RGBA and Vector items. There is no `ShaderNodeRepeatInput`; the zone nodes are
  `GeometryNodeRepeatInput` and `GeometryNodeRepeatOutput`.
- Grid nodes: the Volume submenu of the geometry add menu draws unconditionally
  (`scripts/startup/bl_ui/node_add_menu_geometry.py`, around lines 946 to 1074) and the experimental
  preferences (`source/blender/makesrna/intern/rna_userdef.cc`) have no volume flag; the nodes are guarded only
  by the build option `WITH_OPENVDB`. Names: Advect Grid, Grid Curl, Grid Gradient (one Float grid in, one
  Vector grid out, no Z socket), Field to Grid, Mesh to SDF Grid (Mesh, Voxel Size, Band Width; out SDF Grid),
  Points to SDF Grid (Points, Radius, Voxel Size), SDF Grid Boolean / Offset / Fillet / Mean / Median /
  Laplacian / Mean Curvature, Grid to Mesh (Grid, Threshold, Adaptivity; a mesh without UVs or attributes),
  Sample Grid, Grid Prune, Grid Dilate and Erode. Mesh to Volume has `Interior Band Width`; Points to Volume has
  no band input. Distribute Points in Volume has `Mode` (Random, Grid), `Density`, `Seed`, `Spacing` (vector),
  `Threshold`.
- `GeometryNodeRasterizePoints` does not exist at `v5.2.0`; it is in `v5.3.0` and `v5.3.1`
  (`node_geo_rasterize_points.cc`: Points, Grid Transform Mode, Voxel Size, Matrix, Kernel Type, Position).
- `source/blender/nodes/geometry/nodes/node_geo_proximity.cc`: `target_element` is a node property (Points,
  Edges, Faces; default Faces), not a socket. `node_geo_raycast.cc`: one hit per sample (Is Hit, Hit Position,
  Hit Normal, Hit Distance), so an inside test by ray parity needs a repeat zone.
- `source/blender/nodes/geometry/nodes/node_geo_repeat.cc`: `Iterations` is an Int input (min 0, default 1); the
  Repeat Input has an `Iteration` output starting at 0; items are dynamic. `node_geo_curve_sample.cc`: with
  `use_all_curves` the Factor runs over the accumulated length of all curves. `node_geo_points_to_curves.cc`:
  points with the same `Curve Group ID` form one curve in index order. `node_geo_edge_paths_to_curves.cc`:
  Mesh, Start Vertices, Next Vertex Index in, Curves out (the second half of a bolt along mesh edges).
- Principled BSDF (`source/blender/nodes/shader/nodes/node_shader_bsdf_principled.cc`): the sockets are
  `Transmission Weight`, `Subsurface Weight`, `Subsurface Radius`, `Subsurface Scale`, `Emission Strength`,
  `Sheen Weight`; there is no `Transmission` and no `Subsurface Color` socket. The shader Attribute node
  (`node_shader_attribute.cc`) reads a geometry attribute by name; a texture of another node tree is not
  reachable from a material.
- Matrix: `SOCK_MATRIX` (`source/blender/makesdna/DNA_node_types.h:103`) and the function nodes Combine Matrix,
  Combine Transform, Separate Transform, Transform Point, Transform Direction, Multiply, Invert, Transpose
  (`source/blender/nodes/function/nodes/node_fn_*.cc`) exist in 5.2.0.

## New in Blender 5.3 that Easy Text should use first (tag `v5.3.1`, order 18, 2026-12-31)

The build moved to `bpy==5.3.1` and `nodebpy==530.0.3` (order 18). Read from the diff of the Blender source
between tags `v5.2.0` and `v5.3.1` (`git diff v5.2.0 v5.3.1 -- source/blender/nodes`): 18 new geometry node
files, one new function node, five shader light nodes, and changed declarations in Curve to Mesh, Realize
Instances, Set Material, Index Switch, Extrude Mesh. Ten of them bear on Easy Text, in this order:

1. **Curve to Mesh, panel "Miter Scale" with `Miter Scale` and `Miter Scale Limit` (135°)**: a profile swept
   along a sharp corner keeps a constant visual width. For the neon tubes and the wires (docs/08 §3g idea 10)
   and any outline-as-tube look. `source/blender/nodes/geometry/nodes/node_geo_curve_to_mesh.cc:42-48`.
2. **Set Material with a field selection on curves**: 5.2 warned "Curves only support a single material;
   selection input cannot be a field"; 5.3 assigns per curve through `assign_material_to_id_geometry` with a
   `CurvesFieldContext`. Lets the layer rules paint outline and tube looks per letter before any mesh exists.
   `source/blender/nodes/geometry/nodes/node_geo_set_material.cc` (the curves branch).
3. **Construct Curves** (`Positions` list, `Curve Offsets` list, one larger than the number of curves): wires
   and bolts from computed point lists without Points → Points to Curves. `G/node_geo_construct_curves.cc`.
4. **Combine List** (items of one data type, an extend socket, output `List`): the eight layer slots or the
   per-channel offsets of the engine as one list read by index, in place of Index Switch chains. Lists
   themselves exist since 5.2 (Field to List, List Get Item, List Length, Sort List, Filter List); 5.3 adds the
   way to build one from sockets. `G/node_geo_combine_list.cc`.
5. **Geometry Materials** (`Component Type` menu, output `Materials` list): the materials a text uses, read from
   the evaluated geometry, for the sidebar's layer stack and the update's material carry.
   `G/node_geo_geometry_materials.cc`.
6. **Realize Instances `Preserve Normals`** (default off): a mirrored glyph instance keeps its face orientation.
   Needed the day Easy Text mirrors letters (negative scale); until then the default keeps the 5.2 result.
   `G/node_geo_realize_instances.cc:43-45`.
7. **Get Vector Component** (`Vector`, `Index` 0 to 2 → `Value`): axis picks in the engine (the Origin axis of
   Order From Object, the per-channel offsets) without Separate XYZ plus a switch.
   `source/blender/nodes/function/nodes/node_fn_get_vector_component.cc`.
8. **Rasterize Points** (`Grid Transform Mode` Voxel Size or Matrix, `Kernel Type` Constant / Linear /
   Quadratic, items per attribute): the direct route from the letters' points to a grid for the volume looks
   of §3g idea 20 (melt, dust, liquid join). `G/node_geo_rasterize_points.cc`.
9. **`UILayout.label_multiline()`** (text, icon, alignment, max lines): the sidebar's help lines (layer mode
   hints, update messages) wrap instead of being cut. `source/blender/makesrna/intern/rna_ui_api.cc:1903`.
10. **`NodeTreeInterface.root_panel`**: the builder's panels and the update's socket map can walk the interface
    from the root instead of filtering `items_tree`. `source/blender/makesrna/intern/rna_node_tree_interface.cc:833`.

Not for Easy Text: Set Point Cloud Type and Import SPZ (Gaussian splats), NURBS Order and Weight, the Grease
Pencil nodes, Grid Solve Poisson, Grid Topology Boolean, Grid Deactivate Voxels, Get Grid Names, the shader light
nodes, the Attribute node's new Light type. To watch, not a feature: Extrude Mesh changed how attributes of new
faces are mixed ("groups without any source values get the default value", `mix_groups_or_default` in
`G/node_geo_extrude_mesh.cc`); smoke and verify give the same numbers with 5.3.1 as with 5.2.0. Here "G/" is
`source/blender/nodes/geometry/nodes/`.

## Open-ended stack in 5.3: closures, bundles, lists (order 25, tag `v5.3.1`)

Looked up for the selection group and the effect stage of docs/08 §3i. "G/" is `source/blender/nodes/geometry/nodes/`,
"RNA/" is `source/blender/makesrna/intern/`. Everything at tag `v5.3.1` unless marked "measured", which means
run in bpy 5.3.1 in the container (`PYTHONPATH=src python -m easytext_build.proto_check` repeats it).

1. **Closures.** A zone of `NodeClosureInput` and `NodeClosureOutput` (`G/node_geo_closure.cc:138,274`; the two
   share a base with the shader nodes, so their idnames carry no `GeometryNode` prefix) gives a value of type
   closure that `NodeEvaluateClosure` (`G/node_geo_evaluate_closure.cc:550`) runs. The zone's input and output
   items live on the output node (`input_items` / `output_items`, `RNA/rna_nodetree.cc:5044-5065`, created with
   `new(socket_type, name)`); the input node is paired with `pair_with_output` (`RNA/rna_nodetree.cc:3800`).
   Items default to structure type Auto, which becomes Dynamic (`G/node_geo_closure.cc:98-102,172-176`), so a
   field passed in stays a field. Evaluate Closure with no closure linked writes its outputs' defaults
   (`G/node_geo_evaluate_closure.cc:296-299`): a geometry output comes back empty, with no warning. Measured: a
   zone reads the group's own inputs from outside the zone (captured), so an operator wrapper can take the
   stage's Amount, Axis or Mode directly.
2. **Closure sockets and menus.** `NodeSocketClosure` and `NodeSocketBundle` are interface socket types
   (`RNA/rna_node_socket.cc:2485-2486`) and geometry trees accept them (`G/../node_geometry_tree.cc:128-142`,
   with Font and Sound). Menu Switch takes data types Bundle and Closure, so one menu picks the operator. The
   modifier panel gives no value for a Geometry, Matrix, Bundle or Closure input
   (`source/blender/modifiers/intern/MOD_nodes.cc` via `geometry_nodes_execute.cc:336-356`): a closure input
   is for node users with a link, never a panel setting.
3. **Bundles and lists.** Bundles: `NodeCombineBundle`, `NodeSeparateBundle`, `NodeJoinBundle`,
   `NodeGetBundleItem`, `NodeStoreBundleItem`, `GeometryNodeGetGeometryBundle`, `GeometryNodeSetGeometryBundle`.
   Lists: `GeometryNodeCombineList` (new in 5.3), `GeometryNodeClosureToList`, `GeometryNodeFieldToList`,
   `GeometryNodeListGetItem`, `GeometryNodeListLength`, `GeometryNodeSortList`, `GeometryNodeFilterList`; the
   zones `GeometryNodeRepeatInput/Output` and `GeometryNodeForeachGeometryElementInput/Output`. An open stack of
   effect slots is a list of closures walked by a Repeat zone; the prototype keeps one slot.
4. **Fill Curve** (`G/node_geo_curve_fill.cc:276-293`): N-gons use `CDT_CONSTRAINTS_VALID_BMESH_WITH_HOLES`,
   Triangles `CDT_INSIDE_WITH_HOLES`. It propagates no attributes, but writes its output group by group (Group
   ID), and within a group the input points come first in input order: attributes can be read back by index
   when the curves are sorted by group first (the dense fill does that with Sort Elements).
5. **Sort Elements** (`G/node_geo_sort_elements.cc:31-38`: Geometry, Selection, Group ID, Sort Weight; the sort
   is `sort_indices_by_weights` in `source/blender/geometry/intern/reorder.cc:495`, ties in no fixed order).
   **Attribute Domain Size** outputs `Point Count` and `Spline Count` for curves
   (`G/node_geo_attribute_domain_size.cc:22,42`). **Vertex Neighbors** outputs `Vertex Count` and `Face Count`.
   **Compare** has one socket pair `A`/`B` per data type (no `_INT` identifiers).
6. **Field on Domain** (measured): evaluated in a face context, a point field is first adapted to the face
   (position becomes the face centre, a neighbour count the mean of the corners), so "every corner passes" is
   `Field on Domain` with domain Point and the face reads the mean of that (1.0 only when all corners pass).
7. **Material slots** (measured, source for the join): Mesh Grid comes with one empty slot; a join of a mesh
   without slots adds an empty slot to the result (`source/blender/geometry/intern/realize_instances.cc:1552-1554`,
   `info.materials.add(nullptr)`). Replace Material with Old unset swaps the empty slot for the new material;
   Set Material would add a second slot and leave the empty one.
8. **The modules' interfaces** (read from the files in `assets/modules/`, built with 5.3.1): FN Deform has
   Geometry, Mode (Bend, Twist, Taper, Stretch), Axis (X, Y, Z), Angle, Factor, Limit Min/Max, Pivot (Bounds
   Center, Origin), Mask, Selection → Geometry, Factor; FN Displace has Geometry, Source (Noise, Field),
   Direction (Normal, Axis, Vector), Strength, Midlevel, Mask, Selection, Value, Value Vector, Axis, Noise Scale,
   Detail, Roughness, Seed → Geometry, Offset; FN Scatter has Surface, Instance, On (Faces, Edges, Volume),
   Method (Random, Poisson), Density, Density Factor, Distance Min, Selection, Seed, Align to Normal, Random
   Rotation, Scale Min/Max, Realize → Instances, Points, Normal, Rotation, Scale. `FN-Operatoren.blend` holds FN
   Array, Curve Deform, Deform, Project, Scatter, Smooth; `FN-Mesh-Kurve.blend` Curve to Mesh, Displace,
   Extrude, Mirror. Groups appended with `bpy.data.libraries.load(path, link=False)` keep their asset data and
   catalog id.

## Grid fill behind the bevel, effects as modifiers (order 26, tag `v5.3.1`)

Looked up for `.ET Solid`, `.ET Dense Caps`, `.ET Dense Fill`, `.ET Animation` and `ET Effect` (docs/08 §3i). Paths
as in the section above; "measured" means run in bpy 5.3.1 in the container (`proto_check`, `smoke`).

1. **Fill Curve** (`G/node_geo_curve_fill.cc`): the mesh it writes lies at z = 0 (line 237, the 2D positions come
   back with z 0), whatever z the input curves had, so a ring built from the cap's outline sits below a cap at
   depth: `.ET Dense Fill` lifts it by the cap's z ("Ring to Cap Plane"). Every input curve counts as cyclic. The
   fill is a constrained Delaunay triangulation per Group ID (`delaunay_2d_calc`). Measured: a curve of one point
   inside a fill region stays in the output as an interior vertex (a Steiner point): the dense fill hands in the
   lone grid points of narrow strips that way, so those strips get short triangles instead of long diagonals.
2. **Bound Box on curves** adds the point radius to every side (`G/node_geo_bound_box.cc` through
   `source/blender/blenkernel/intern/geometry_set.cc:184-203`, `bounds_min_max(use_radius)`); the curves from
   String to Curves have radius 1, so the box is 2 m too wide and high. `.ET Solid` measures the text's extent
   with Attribute Statistic (Range of position) instead.
3. **Mesh Bevel** (`G/node_geo_mesh_bevel.cc:37-128`): inputs Mesh, Selection, Affect Kind, Start/End Left/Right
   Offset, Offset, Miter, Spread, Segments, Shape, Profile; outputs Vertex Face, Edge Face, Outer Edge, Mid Edge.
   No clamp-overlap: at a corner whose neighbouring outline points lie within Offset × |tan(turn / 2)|, the
   inset vertex moves past them and the cap's edge folds back over them (measured: the counters of "E" covered
   at Bevel Width 0.03 with cut points 0.019 apart). Collinear runs are handled in
   `source/blender/geometry/intern/mesh_bevel.cc` (1260, 1419, 2443-2458). `.ET Solid` therefore keeps its cut
   points out of every convex corner's reach (`et_outline.corner_turn`: |tan(turn / 2)| and the convexity from
   the turn's sign against the glyph's signed area); a concave corner's vertex moves around the corner and
   folds nothing.
4. **Menu sockets**: two sockets of one node tree conflict when their menus are different item sets, compared by
   the `enum_items` pointer (`source/blender/blenkernel/intern/node_tree_update.cc:1341-1420`). A group input
   that feeds several Menu Switch nodes is one set; a second Menu Switch of its own items on a socket that
   already carries the group's menu is a conflict. `.ET Solid` therefore hands out `Cell` and `Grid` as outputs
   computed from its Fill Mode instead of a second menu downstream.
5. **`ID.asset_mark()` / `ID.asset_clear()`** (`RNA/rna_ID.cc:772,788`, registered at 2634). A group appended with
   `bpy.data.libraries.load(path, link=False)` keeps its asset data; the build clears it on every group an
   append from `assets/modules/` brings in (`modules.ensure`), so only Easy Text's own groups are assets of the
   file (order 26 b); the module files are not touched.
6. **Remove Named Attribute** has the pattern modes Exact and Wildcard (`source/blender/nodes/intern/
   string_pattern.cc:17,22`), set through the input socket "Pattern Mode". `.ET Animation` removes the three
   mesh helpers (`et_u`, `et_loop_len`, `et_bevel_limit`) by exact name and leaves the letter data on the
   output (docs/08 §3i c).
7. **Separate Components** outputs Mesh, Curve, Grease Pencil, Point Cloud, Volume, Instances
   (`G/node_geo_separate_components.cc:13-20`). `ET Effect` runs its operator on the Mesh output and joins the
   rest back, so the levels' outline probe (an instance) survives an effect, and a later effect sees what an
   earlier Scatter realized.
8. **Order of stores** (measured): a Store Named Attribute evaluates its field on the geometry it receives. The
   engine stores `et_weight` and deletes the hidden letters before it stores the moved `et_pivot`; stored
   earlier, the falloff (which reads `et_pivot`) would have measured from the moved pivot and `et_weight` would
   have disagreed with the positions (smoke caught it: Falloff Sphere and Box, Order From Object, Combine).
9. **Modifier inputs** (measured): an interface socket with `hide_in_modifier` stays out of the modifier panel
   and the sidebar (`ui.draw_modifier_inputs` skips it), so the Operator closure of `ET Effect` is a node-editor
   link only. `ob.modifiers.move(from, to)` reorders the stack; the sidebar keeps every effect after the text.
10. **The bpy wheel** (measured): `import mathutils` fails before `import bpy` in a script run with the wheel
    (`ModuleNotFoundError`); import `bpy` first, or stay with the vectors the mesh hands out.
11. **Mesh Bevel's cost grows with the square of a bevelled face's corner count** (measured, order 27): a
    cylinder whose cap is a 500-gon, its rim bevelled with 3 segments, takes 133 ms in the container; a
    1000-gon 511 ms, a 2000-gon 2.0 s, a 4000-gon 8.2 s (four times per doubling). The source: for every
    bevelled vertex the node walks the whole face it sits on (`face_point_inside_test`, mesh_bevel.cc:3877,
    through `find_face_internal_boundverts`, 3935, from `bevel_build_poly` 4365 and `bevel_build_trifan`
    4467). A text's cap cut to the cell is a 100..300-gon per letter, so Fill Mode Grid paid about four times
    the N-gon bevel there. `.ET Solid` therefore fills the Grid cap with Fill Curve's Triangles mode before the
    bevel (every cap face is a triangle; `.ET Dense Caps` rebuilds the cap behind the bevel anyway): the bevel
    stage then costs the same as with N-gons. Splitting the two cap loops into one Mesh Bevel pass instead of
    two changes nothing (measured: 105 vs 108 ms), nor does breaking the collinear runs of the cut (98 ms).
12. **Fill Curve, Triangles mode** keeps the order of its input points as the N-gons mode does (both come from
    one CDT, `node_geo_curve_fill.cc:275` only merges the triangles for N-gons): the Transfer Attributes frame
    of `.ET Solid` reads vertex i as point i in both modes (checked by `verify` and `proto_check` on the letter
    data of the Grid cases).
13. **Object Info** (`G/node_geo_object_info.cc:231-239`): transform space Original gives the object's own
    geometry without its transform, Relative the geometry in the modifier object's space, with the object's
    location, rotation and scale towards it. `ET Effect` reads the Scatter object Relative, As Instance, and
    moves the instance back by the node's Location output, so the object's rotation and scale towards the text
    are kept and its origin is what the scatter puts on the surface. Realize Instances inside the Scatter
    operator bakes the instance's transform into the geometry it places.
14. **Sample Nearest on the face domain, then Sample Index on that face** (measured): one BVH query per point
    where Sample Nearest Surface per attribute would cost one each. `.ET Dense Fill` moves its eight letter
    attributes onto the cells that way (they are constant per letter; a cap face lies inside one letter). A
    point attribute read on the face domain is its mean over the face's corners, exact for a constant.
15. **Attribute Statistic** (Mean, float, point domain) of the caps' z gives the depth between the two caps
    without a Depth input: `.ET Dense Caps` moves the filled front cap down by it for the back cap.

## Glyph cache (3.0.29, tag `v5.3.1`; measured in Blender 5.3.1, source read by function name)

- **Same glyph, same reference.** String to Curves makes one instance reference per character code
  (`node_geo_string_to_curves.cc`, `create_curve_instances`: a code that `handles` already has is skipped), and
  the Pivot Point is kept per character code too. The node Instance Reference
  (`node_geo_input_instance_reference.cc`) gives that reference per instance: "ABA B", line break, "AAC" gave
  0, 1, 0, 2, 1, 2, 0, 0, 3 (space and line break share the empty reference).
- **Split to Instances has no order by Group ID.** The groups come in the order of their first element
  (`node_geo_split_to_instances.cc` through `IndexMask::from_group_ids`): 22 letters came as 0, 1, 2, 3, 4, 5,
  89, 9. Sort Elements on the instance domain by the node's output Group ID puts them in order; it is stable
  and keeps reference, transform and attributes (`node_geo_sort_elements.cc`, `reorder.cc`).
- **Realize Instances:** an attribute of the instances lands on the point domain of a mesh and on the curve
  domain of curves; the geometry's own attribute of the same name wins (`realize_instances.cc`,
  `gather_attributes_to_propagate`). So a value per copy must be removed from the instanced geometry first.
- Fill Curve carries no curve attribute to its mesh, and Sample Nearest finds nothing on curves.
- A menu input of a group can feed one Menu Switch only; a second one on the same input fails at build time
  (`enum "N-gons" not found in ()`). A second node of the group that already reads the menu is the way.
- **Angles of thin faces move with rounding.** The strips of a bevel are a few millimetres wide; the same edge
  measured 30.107 and 30.089 degrees in two builds that place the letter at other coordinates. A limit that
  sits on a structural angle needs room: `.ET Finish` gives Smooth Angle one degree.
- **Text and levels side by side is a matter of order (measured, 32 threads, the owner's demo text: 23
  letters, bevel of 8 segments, three levels).** With one thread (`blender -t 1`) 3.0.27 takes 464 ms and the
  glyph cache 450 ms: the work is the same. With all threads 3.0.27 takes 129 ms, the first build of the
  cache took 227 ms (with one level 210 ms: the text and one level one after the other), and 134 ms since
  two inputs wait:
  - the Level Count of `.ET Levels` waits for the outlines of the glyphs (`Glyph Outlines Built`, added and
    subtracted again), so `.ET Outline Clean` has run right before the first level starts;
  - the probe waits for the mesh (`Mesh Built`, `Probe after the Mesh`), so the small single-thread steps that
    put the outline on every letter come last.
  Each alone does not help (197 and 196 ms), a probe fed without those steps does (120 ms), no probe at all
  does not (204 ms). In the source (tag `v5.3.1`, by function name): `parallel_for_impl`
  (`blenlib/intern/task_range.cc`) calls `lazy_threading::send_hint()` before a loop that is larger than its
  grain size; the node executor (`GenericGraphExecutor::execute_node`,
  `functions/intern/lazy_function_graph_executor_generic.hh`) listens with a `HintReceiver` and then pushes
  the nodes it has scheduled to a task pool (`push_all_scheduled_nodes_to_task_pool`); scheduled nodes are
  taken last in, first out; `threading::isolate_task` (`BLI_task.hh`) keeps hints from passing
  (`ReceiverIsolation`). Reading of the numbers, not shown by the source: the thread that sent the hint
  waits in its loop, takes a chain it has just pushed while the other threads are still asleep, and runs
  both one after the other; after parallel work just before, the other threads are awake and take the
  chains. A change near these nodes is timed with levels on, with all threads and with one.
- **A glyph can differ by one outline point with the place it is built at.** 94 different glyphs in one text
  (Bfont, bevel on): the "J" has 296 vertices built in its cell and 288 built in place or alone: one more
  point on its outline near the lower left end, 3e-5 off the straight line between its neighbours. The other
  93 glyphs have the same vertex counts. Where the glyph is built decides such a point; since the cache it
  is the same for every "J" of one text.
- **The levels are on the cache too (order 29).** The bake writes `et_glyph` on the helper mesh: the number the
  text gave the letter (the probe's curves still carry it after `expand`), for a body that Join Letters merged
  one of its own. Per slot `reduce` and `expand` stand around Outline Clean to Dense Caps, as in the text.
  - Order of the letters: Mesh to Curve (`mesh_to_curve_convert.cc`, `edges_to_curve_point_indices`, tag
    `v5.3.1`) starts the closed loops at their lowest vertex, in rising order, so the curves stand as the bake
    wrote them, letter by letter.
  - A bake without `et_glyph` (add-on up to 3.0.29) goes past the cache: the attribute's Exists, read at the
    first point of the level, switches it, and the mesh is the one of 3.0.29 to the last bit (18 texts with
    levels). Every letter as a glyph of its own in the cache was tried first and is not the same: 132 letters
    with three levels got 16 vertices more, a point of four letters up to 0.022 off.
  - **Copies of a glyph were never quite the same in a level.** The bake rounds to 0.00001 where the letter
    stands, so the baked outlines of two copies differ, and Simplify and the bevel limit make more of it: in
    3.0.29 the copies of one letter differ by up to 0.023 at single points and now and then by 8 vertices (132
    letters set wide apart). Now every copy is the first one: within 0.0001 of the first copy of 3.0.29, but
    for one "G" with one more outline point in its cell (as the "J" above).
  - Times (ms, least of seven, bevel on, all 32 threads / one thread, before and after): 132 letters with one
    level 200 / 283 and 72 / 114, with three levels 469 / 1521 and 135 / 411; "Easy Text" with three levels (7 of
    8 letters differ) 71 / 135 and 72 / 143, the owner's demo text with three levels 134 / 416 and 113 / 336.
  - With other builds on the PC (CPU at 90 %) 3 of 8 runs of the owner's demo text had evaluations of about 210
    instead of 125 ms, as if text and level ran one after the other (reading, not shown); with the CPU at 50 %
    none of 6 did, nor any with 2 to 16 threads.

## Lines (3.0.32, tag `v5.3.1`; measured in Blender 5.3.1)

- The default value of a string socket is `char value[1024]` (`bNodeSocketValueString`,
  `source/blender/makesdna/DNA_node_types.h`): a node socket keeps 1023 bytes and cuts the rest without a
  word. A modifier input and the String node (`NodeInputString.string`, a `char *`) keep any length. So a
  text on the control panel holds four times 1023 bytes, a text on the modifier any length.
- The groups need no change for more lines: a line field may hold line breaks (400 lines in the first
  field: `et_line_index` 0 to 399, 1.6 million vertices). An empty line inside a field is kept as a gap; a
  field that is empty is left out (`.ET Lines Join`), so `lines.py` puts an empty line at the end of the
  piece before it. White space at both ends of the whole text is trimmed by the groups.
- `UILayout.textbox(data, property, text=, initial_visible_lines=, placeholder=)` is the multi-line text
  box of 5.3; it keeps its height and scroll position in the region. `textbox_with_state` wants a
  `TextboxState` (the String node has one). In `source/blender/editors/interface/interface_handlers.cc`:
  Shift Enter inserts a line break in a text box and Enter ends the edit (case `EVT_RETKEY` of the text
  edit); a paste takes all lines for a text box and the first line for a plain field
  (`but_get_pasted_text_from_clipboard`, `paste_all_lines`). The box works on a property with `get` and
  `set`; the edit is one undo step (window test).
- A simulated test has to move the pointer over the box first (`MOUSEMOVE`): only a highlighted button
  takes the click that starts the edit.
- Python writes into a node tree linked from another file without an error, and the value is gone after
  save and load (run in 5.3.1: a local object on a linked "Easy Text" tree). `lines._fields` therefore
  gives the box only where the object and the owner of the fields are local and no override; elsewhere
  the sidebar draws the four fields as before, which Blender greys out itself.
- Cutting a text for four limited fields: a cut takes a line break away and no piece may be empty, so
  "as much as fits first" misses texts that fit (26 of 78 120 small cases). `lines._packed` searches all
  cuttings on the bytes, the widest first; a text that fits is never refused.

## Freeze for playback (tag `v5.3.1`; measured in Blender 5.3.1)

The Bake node "Freeze" is the last stage of `.ET Mesh Generation`; `extension/easy_text/freeze.py` bakes and
releases it. It sits in that group because both kinds of text use it: the control panel `Easy Text` does not
contain `ET Text Mesh`, and its nodes have to stay the same in every version (the update finds edited copies by
them).

- **The node** (`source/blender/nodes/geometry/nodes/node_geo_bake.cc`): its sockets are its `bake_items`; not
  baked it passes them through (`pass_through`), baked it reads the stored state and asks for no input, so the lazy
  evaluation computes nothing in front of it. In a loop or a closure it only passes through.
- **Finding the bake:** `mod.bakes` lists every Bake node, nested ones too; `bake.node` is the node inside its
  group and `bake.bake_id` the number the operators want (`makesrna/intern/rna_modifier.cc`,
  `rna_NodesModifierBake_node_get`). A new entry is Still with the target Inherit. RNA does not say whether a bake
  exists; `bake.data_blocks` lists the materials of the baked mesh and is empty without a bake.
- **Bake** (`editors/object/object_bake_simulation.cc`, `bake_single_node_exec`, `_invoke`): called from Python it
  runs at once (`BakeRequestsMode::Sync`), with INVOKE it starts a job. Still bakes the current frame. It takes the
  object by `session_uid`; its poll needs an active, editable object that is not hidden
  (`editors/screen/screen_ops.cc`, `ED_operator_object_active_editable`), and the modifier must be on in the viewport.
- **Delete** (`delete_single_bake_exec`): the same poll, any object by `session_uid`. With `hide_viewport` on, the
  text itself fails the poll ("Cannot edit hidden object"); with another object as the active one of a
  `temp_override`, also one in no collection, its bake is deleted.
- **Copy, save, undo** (`modifiers/intern/MOD_nodes.cc`, `copy_data`, `blend_write`): the packed bake goes along with
  a copy of the object and into the file. Undo and redo bring back the bake of their step.
- **A change does not touch the bake.** The text shows its old mesh until the bake is deleted. Every change was
  measured to list the text among `depsgraph.updates`: a value on the modifier or on a panel node, a keyframe, a
  driver (without the geometry flag), a value in a nested group, the font's file, the points of the profile curve. A
  text with `hide_viewport` on is not listed, but the handler runs; so the add-on always looks at texts that are not
  in the depsgraph. A frame change calls `frame_change_post` only.
- **Edit and render in one script:** the depsgraph handler came after the render had taken the old mesh. So the
  add-on also looks in `render_init`, when that runs on the main thread. The render of a window is a job on its own
  thread: a text changed while it runs keeps the old mesh in the remaining frames and is released afterwards.
- **Reports from a timer:** the reports of an operator that Python calls stay with the caller (`RPT_OP_HOLD`); for one
  that goes on as a modal operator the flag is taken away again, "show reports in the info window"
  (`python/intern/bpy_operator_function.cc`). Hence `easytext.freeze_released`, read in the source, not seen in a
  window yet.
- **Renders use the bake.** Made in the viewport it holds the outline probe of the levels; `Probe in Viewport`
  behind the node keeps that out of renders. Open and frozen renders of a text with three levels are the same image.
- **File size** (132 letters with bevel): 16.2 MB open, 22.3 MB frozen; saved with compression 0.9 and 2.2 MB. With
  three levels 17.0 and 40.6 MB, compressed 1.0 and 6.9 MB. After Release the file has its old size.
- **Per frame** (least of 7 runs, bevel and entrance on, open / frozen): "Easy Text" 38.9 / 1.5 ms, 132 letters
  59.2 / 2.0, 528 letters 67.7 / 3.4, 132 letters with Fill Mode Grid 551.9 / 3.7, 132 letters with three levels
  271.4 / 3.7. The node costs an open text nothing that stands out of the noise: 61.2 ms without it, 61.7 with it
  (medians of 8, each from 60 to 63).
- **The signature** takes 1 to 2 ms, after a change inside a node group 40 to 100 ms once (every group is read again).
- A bake made with Blender's own button in the modifier is Blender's: the sidebar shows it as frozen and can release
  it, but the add-on has no signature for it and does not release it by itself.

- **Why a still text is computed on every frame** (`source/blender/modifiers/intern/MOD_nodes.cc`,
  `depends_on_time`; `source/blender/nodes/intern/dependencies.cc`, `gather_geometry_nodes_eval_dependencies`):
  the modifier depends on time when one of its bakes is in Animation mode, or when the tree or a group nested
  in it has animation data, a Simulation Input node, a Scene Time node that is not muted, or an integer or
  float socket whose default input is the scene frame. Presence decides, not use: the nested groups are
  gathered from every group node, linked or not. `.ET Animation` and `.ET Text Source` hold Scene Time nodes,
  so an Easy Text is evaluated on every frame change, with Animate off too (measured: "Easy Text" 40 ms still,
  39 ms animated). A bake in Still mode does not change that; it makes the evaluation cheap.
- **Where the time of a text with a bevel goes** (measured 2027-01-02 on a copy of the owner's demo text: two
  lines, Segments 8, Bevel Width 0.2, three levels, 95,634 vertices, 145 ms): 18 ms with Bevel off; the two
  Mesh Bevel nodes of `.ET Bevel` carry about 108 ms over the four bodies. One Mesh Bevel pass over the front
  and the back loop together gives the same mesh (within 3e-8) in the same time, so the two passes stay.

## Bevel, side by side (3.0.31, tag `v5.3.1`; measured in Blender 5.3.1)

- **Mesh Bevel works on one core**: `source/blender/geometry/intern/mesh_bevel.cc` (`mesh_bevel`, called by
  `source/blender/nodes/geometry/nodes/node_geo_mesh_bevel.cc` once per real geometry) has no use of
  `threading::` at all.
- **A For Each Element zone runs its elements on the worker threads**:
  `source/blender/nodes/intern/geometry_nodes_foreach_geometry_element_zone.cc` makes one lazy-function node per
  element (`lf_body_nodes`) in a graph of its own and runs it with `lf::GraphExecutor`; the elements do not
  depend on each other. Measured with plain nodes (String to Curves, Fill, Extrude, Mesh Bevel), 62 glyphs, eight
  segments: 99.1 ms in one call, 12.9 ms with one glyph per element; the same vertices within 7e-5.
- **In `.ET Bevel`**: Split to Instances by Mesh Island (domain Face), Sort Elements by the Group ID, the zone
  "Each Body" over the instances (`GroupBuilder.for_each`). An element is an instance: it is realized inside,
  because the fields of the group read the mesh. The zone's output "Mesh" joins what the elements made, in their
  order. The bodies of a text do not touch, so the shape is the same (`shape_check`, 44 cases); the order of the
  faces follows the islands.
- **Not the whole chain**: a zone around Outline Clean, Solid, Bevel and Dense Caps per letter gave the same
  shape, but the zone builds its body once per element, and that chain has thousands of nodes: 132 letters without
  bevel went from 16 to 38 ms. Two Mesh Bevel nodes are a small body.
- **Times**, least of nine, 3.0.30 / 3.0.31: "Easy Text", three segments 34 / 34 ms, eight 47 / 44; two lines
  (24 letters), eight segments, Bevel Width 0.2: 87 / 74; 132 letters, three segments 53 / 52, eight 79 / 72;
  62 different glyphs, three segments 168 / 138, eight 297 / 192; 132 letters, Fill Mode Grid 513 / 332.
- **What a bevel still costs**: the two lines take 12.5 ms with Bevel off and 74 ms with it. Muting
  `Store et_bevel_limit` in `.ET Outline Clean` takes about 12 ms off (the ray search of `bevel_limit`), for
  "Easy Text" about 12 of 34 ms: order 31.

## Function library and the form of the stack (order 28, tag `v5.3.1`)

- The modifier stack hands one geometry set along: `source/blender/blenkernel/intern/mesh_data_update.cc`,
  `modifier_modify_mesh_and_geometry_set` (line 206) carries one `GeometrySet geometry_set_final` through the
  whole stack (lines 291, 546). For a Nodes modifier the mesh is put into the set, `modify_geometry_set` runs,
  and the mesh is taken out again; instances, curves and point clouds stay in the set and reach the next Nodes
  modifier. A modifier without `modify_geometry_set` (Subdivision, for example) sees only the mesh;
  `source/blender/modifiers/intern/MOD_nodes.cc` `modify_mesh` (line 1879) wraps the geometry-set path for
  mesh-only callers.
- Anonymous attributes end at the modifier: `source/blender/nodes/intern/geometry_nodes_execute.cc`,
  `store_output_attributes` (line 513, by domain, Instance included) runs at line 653, then
  `remove_anonymous_attributes` (lines 456, 671: "their lifetimes can't be tracked reliably outside of
  Geometry Nodes"). A captured field leaves a modifier only as a named output attribute.
- Realize and instance attributes: `source/blender/geometry/intern/realize_instances.cc`,
  `prepare_attribute_fallbacks` (line 602) carries instance attributes onto the realized geometry; lines
  1062-1076 put an Instance-domain attribute on the Curve domain for curves (unless `realize_to_point_domain`),
  on the Layer domain for Grease Pencil and on the Point domain otherwise. Measured with bpy 5.3.1
  (`tools/stack_form.py` and a small test): an INT stored on the INSTANCE domain before Realize Instances is on
  the CURVE domain after it, and is gone after Fill Curve and after Extrude Mesh; `.ET Solid` stores the letter
  attributes back onto the filled cap for that reason.
- Modifier slots in Python (5.3): an input value is `mod.properties.inputs.<socket identifier>.value`
  (`source/blender/makesrna/intern/rna_modifier.cc`, property "value" at line 8938); a field output gets its
  attribute name through `mod.properties.outputs.<socket identifier>.attribute_name`. Writing
  `mod["<identifier>"]` raises "id properties not supported for this type" in 5.3.1. The slots exist once the
  tree was evaluated after `mod.node_group` was set (`bpy.context.view_layer.update()`).
- Menu defaults through nested groups: the builder's `menu_default` (applied in `finish()` once the items are
  known through the links) works when the Menu Switch sits one group deeper (`.ET Ease` inside
  `.ET Animation`, checked by `smoke`).
- Stack form, measured with `tools/stack_form.py` (bpy 5.3.1, least of 7 runs): three Nodes modifiers A
  (String to Curves with a per-letter INT on the instances), B (Translate Instances by letter), C (Realize,
  Fill Curve, Extrude) against the same three stages in one tree and against one tree with three entry slots
  behind booleans. Short text of 20 letters: 6.8 ms / 7.1 ms / 7.0 ms; credits block of 300 letters:
  200.4 ms / 206.0 ms / 211.2 ms. Instances and their attributes cross from A to B unchanged (B read "letter"
  and moved every letter by letter × Lift); a Capture Attribute field output of A reaches B only when it is
  given an attribute name on A's modifier. A change of C's Depth runs A again (0.56 ms → 0.72 ms for A; there
  is no cache per modifier in the depsgraph: the object's modifier stack is one evaluation). A Subdivision
  modifier between B and C sees only the mesh and passes the instances through untouched.
