# Bucket 4: multi-material layer system
Tags: [V] = verified (5.2/5.3 docs snippet or this repo's code); [I] = inferred, test in Blender 5.2 before relying on it.
Limit: docs.blender.org and developer.blender.org refused page fetches (403), so docs facts come from search snippets only.
Base (repo, V): faces carry et_face_group (0 side, 1 front, 2 back, 3 bevel, 4 plate); points carry et_char_index, et_word_index,
et_line_index, et_pivot; plate has char index -1. Sidebar draws `mod.properties.inputs.<id>.value`, skips `hide_in_modifier`.

1. Layer engine: new `.ET Layers` node group
 a) Fixed 8 layers, evaluated in order (higher layer wins).
 b) Any number of materials per text up to 8, on top of today's front/side/bevel.
 c) Per layer: Enabled, Material, face toggles, rule; selection = face group AND rule -> one Set Material per layer (it writes material_index
    and reuses existing slots, V). Place after .ET Finish, before .ET Animation removes attributes. Sockets hidden from the modifier.
    Variable count: 5.2 has lists (Field to List, Get List Item, Closure to List), 5.3 adds Combine List and Geometry Materials (V),
    but a material list feeding a Repeat Zone is [I]; stay with fixed slots for 5.2.
 d) M.  e) 5: foundation for 2-5 and 10.
 f) https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/geometry/material/set_material.html [V 5.3, I 5.2 identical]
    https://developer.blender.org/docs/release_notes/5.2/geometry_nodes/ and .../5.3/geometry_nodes/ [V]

2. Layer stack UI in the sidebar
 a) "Material Layers" panel that works like material slots.
 b) Add, remove, reorder, toggle and name layers without touching nodes.
 c) `Object.et_layers` = CollectionProperty(PropertyGroup) + index; UIList via template_list (eye, material ID picker, rule summary);
    side column +, -, up, down, duplicate; rule settings below; property update callbacks write into the hidden modifier inputs.
    Do not reuse Blender's material_slots list: those are the output of the nodes and carry no rules or order. [I]
    Help: one-line hint per rule type, "affects N letters", tooltips.
 d) M.  e) 5: this is exactly the request.
 f) https://docs.blender.org/api/current/bpy.types.UIList.html ; .../bpy.types.CollectionProperty.html [V class exists; 5.2 specifics I]

3. Index rules: letters, words, lines, ranges, every Nth
 a) Unit (Letter/Word/Line) + mode (All, Every Nth with offset, Range from-to).
 b) "Every 2nd letter gold", "word 2 red", "line 1 chrome".
 c) Named Attribute -> Menu/Index Switch for the unit; Math modulo / Compare for the mode. Store at face level or compare on FACE domain
    so mixed-domain interpolation cannot blur the integers. Whether spaces count and whether word index restarts per line: test. [I]
 d) S (after 1).  e) 5: most used selections in MoText-like work.
 f) https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/utilities/index_switch.html , menu_switch.html [V 5.2 nodes exist]
    https://help.maxon.net/c4d/s26/en-us/Content/html/OMOGRAPH_TEXT.html (letter indexing per text/line/word) [V vendor]

4. Seeded random assignment
 a) Rule "Random": probability + seed, per letter or word.
 b) Instant confetti or ransom-note looks, reproducible.
 c) Random Value (ID = chosen index, Seed) < probability. Several random layers with different materials give a mix. [I]
 d) S.  e) 4: cheap and very visual; percentages overlap between layers (explain in help).
 f) Random Value node, long-standing [I for 5.2 docs, not fetched]

5. Glyph rule: "all A", "all digits", typed character set
 a) Select by character.
 b) Highlight initials, digits, punctuation or brand letters.
 c) No character output is assumed on String to Curves [I]. Add-on computes matching letter indices from the text and passes a mask;
    must skip the same whitespace as the node and refresh on text change (handler or Update button); breaks if text comes from nodes.
    A list-based mask in 5.2 is a possible cleaner route [I].
 d) M.  e) 3: nice, but fragile index mapping.
 f) repo et_text_source.py [V index per instance]; list nodes as in 1 [I for this use]

6. Colour and gradient layer via attribute (one material, many colours)
 a) Layer type "Colour": solid, gradient along the text, random hue per letter.
 b) Hundreds of colour variations without creating materials or slots.
 c) Store Named Attribute "et_color" (keep it after cleanup); one "ET Tint" material reads it with the shader Attribute node (Geometry).
    Gradient: char index / (Character Count - 1) -> Color Ramp, or position-based across the bounding box. Ramp settings live in the node
    group/material, not per layer, in a first version. Export: glTF/FBX need a vertex colour or bake. [I]
 d) M.  e) 5: highest visual gain per effort.
 f) https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/attribute.html [I, fetch refused]
    https://help.maxon.net/c4d/s26/en-us/Content/html/OMOGRAPH_TEXT.html (index ratio colouring) [V vendor]

7. Face targeting and front inlay
 a) Layer targets Front/Back/Side/Bevel/Plate separately, plus optional "inlay" (inset rim vs. centre of the front).
 b) Gold rim with enamel centre, the classic sign-lettering look.
 c) Toggles = compares on et_face_group (S). Inlay: Extrude Mesh with zero offset + Scale Elements is unreliable on glyphs; better an inset
    built from the outline as in the bevel stage, new face group 5. [I]
 d) S targeting / L inlay.  e) 4: targeting is essential, inlay is premium.
 f) repo et_solid.py, et_bevel.py [V face groups]

8. Geometry layers: outline/stroke, second extrusion, drop shadow
 a) Extra offset shells behind the text, each with its own material, offset, depth and Z.
 b) Sticker, neon, layered-sign and 3D-shadow styles.
 c) Offset the outline curves (self-intersections are the hard part), Fill Curve, extrude, Set Material, Join; drop shadow is just a moved
    copy with its own material (S). No native curve-offset node assumed; SDF/volume route is heavier and softens corners. [I]
 d) S shadow / L true outline.  e) 4: very high visual value, real geometry risk.
 f) https://helpx.adobe.com/illustrator/using/appearance-attributes.html (stacked fills/strokes benchmark) [I, not fetched]

9. Assign by picking, with highlight
 a) "Solo/highlight" button per layer and "Add letters" by clicking or typing letter numbers.
 b) Beginners see which letters a rule hits instead of guessing indices.
 c) Highlight = temporary override input with an emission material; picking = modal operator, ray_cast on evaluated mesh, read
    et_char_index (removed by .ET Animation today: keep it, or keep while editing). [I]
 d) M highlight+typed list S, click picking M/L.  e) 3: strong help, not needed for a first release.
 f) repo et_animation.py Remove Attribute [V]

10. Layer style presets
 a) Save/load a whole layer stack with its materials ("Gold rim", "Two-tone words", "Rainbow").
 b) One click gives a finished look and teaches how layers work.
 c) JSON of the collection; materials shipped in the asset file and appended by name; reuse the existing presets panel. [I]
 d) S (after 2).  e) 4: cheap onboarding and reuse.
 f) repo ui.py presets panel [V]; After Effects per-character styling benchmark not researched [I]

Top 5: 1 layer engine, 2 layer stack UI, 3 index rules (with 4 random as one extra mode), 6 colour/gradient layer, 10 presets.
UI: sidebar panel "Material Layers" below the base Front/Side/Bevel materials: UIList (eye, material, summary) with +/-/up/down,
then "Apply to: faces", "Which letters: unit + rule", one help line. Bottom = base, top wins. Data on the object, 8 slots in the nodes.
