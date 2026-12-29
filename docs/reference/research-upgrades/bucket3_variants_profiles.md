# Bucket 3: variant copies and edge profiles (research, 2026-12)

Tags: [run] = tested headless with bpy 5.2.0 (and 5.2.6 / 5.3.1 for sockets); [doc] = vendor docs via search; [inf] = inferred, untested.

## Key findings
- Mesh Bevel already has a `Profile` geometry input (a curve from (0,1) to (1,0) in XY) next to `Shape`: in 5.2.0, 5.2.6, 5.3.1. A custom curve measurably changes the bevel on a cube [run]. .ET Bevel only wires `Shape`.
- `object.copy()` gives independent GN modifier input values with the same linked node group and the same mesh data [run, float input; font/string/material assumed alike, inf].
- `PointerProperty(type=bpy.types.CurveProfile)` fails to register [run]. But `BevelModifier.custom_profile` is a CurveProfile (presets, editable points, evaluate, survives object copy) and `UILayout.template_curveprofile` exists [run]. So a helper object's Bevel modifier can host the editor [inf: panel drawing needs a GUI test].
- Current ET UV computes band V from a circular radius, so free profiles will stretch V there [inf, from et_uv.py].

## 10 candidates

1. Custom edge profile: preset curves (chamfer, round, cove, step, double step)
   - Value: letters get real moulding edges instead of only the concave-convex slider.
   - Build: Menu input "Profile Type"; generate each preset as a GN curve (Mesh Line / Curve primitives, Set Position), Menu Switch into Mesh Bevel `Profile`; keep `Shape` for "Round".
   - Effort M (UV V mapping must use profile arc length). Value 5: the direct answer to the profile wish.
   - Sources: [run]; https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/mesh/operations/mesh_bevel.html [doc, 5.3 page]

2. Profile editor in the sidebar (Blender's curve-profile widget)
   - Value: draw any edge profile by hand, like the Bevel modifier or C4D "Spline" bevel.
   - Build: add-on helper object (hidden) with a Bevel modifier, profile_type CUSTOM; `template_curveprofile(mod, "custom_profile")`; operator "Apply" samples evaluate() into a poly curve object, GN reads it via Object Info into `Profile`. Widget edits give no reliable callback, so Apply button or timer [inf]. Check point direction (0,1)->(1,0).
   - Effort M. Value 5: exactly the requested editor. Depends on 1.
   - Sources: [run]; https://docs.blender.org/api/5.3/bpy.types.CurveProfile.html [doc]

3. Profile from any drawn curve (object picker)
   - Value: users draw or import a profile as a Blender curve and reuse it across texts.
   - Build: Object input "Profile Curve" -> Object Info -> Mesh Bevel `Profile`; fallback to the preset when empty; asset-library profiles.
   - Effort S. Value 4: cheapest full freedom, less comfortable than 2.
   - Sources: [run] (socket); Blender curve-object bevel uses the same idea, https://docs.blender.org/manual/en/latest/modeling/curves/properties/geometry.html [doc]

4. Separate front and back bevel
   - Value: e.g. a rich front edge and a small or no back edge.
   - Build: split the Face Set Boundaries selection by Position Z; two Mesh Bevel nodes in sequence, each with width, segments, shape/profile; adapt face groups and UV radius.
   - Effort M. Value 4: standard in C4D (Start/End "Separate Controls").
   - Sources: https://help.maxon.net/c4d/en-us/Content/html/OMOGRAPH_TEXT-ID_CAPSANDBEVELS.html [doc]; node chaining [inf]

5. Stacked bevel / rim layers ("bevel copies")
   - Value: gold rim plus inset face with their own materials, the typical broadcast-title look.
   - Build: N (2-3) copies of the outline inside the group, each with offset, Z offset, depth, bevel, material; Join Geometry. Inline outline offset for text is the hard part (GN has no robust curve offset node) [inf]; start with inset of front faces (Extrude Mesh + Scale Elements is not a true offset).
   - Effort L. Value 4: big visual gain, high geometry risk.
   - Sources: https://video-copilot.gitbook.io/element2/extruding-3d-text-and-mask-shapes/bevel-options [doc: Element 3D bevel copies 1-5, Z offset]

6. "Make Variant" operator (independent copy, linked setup)
   - Value: one click gives a second text to change freely while the original stays.
   - Build: `ob.copy()` (modifier inputs independent, node group shared), link to a "Variants" collection, place beside using world_bounds; copy materials only when "own materials" is ticked.
   - Effort S. Value 5: core of wish (a), almost free.
   - Sources: [run]

7. Variations generator (grid of N with seeds)
   - Value: explore fonts, depth, bevel, preset, material side by side and pick the best.
   - Build: operator with count, columns, seed, checkboxes per parameter and ranges; Python `random.Random(seed)`, `set_modifier_input` on copies from 6; fonts from the add-on font list; redo panel; store seed as object property.
   - Effort M. Value 5: biggest workflow gain for wish (a).
   - Sources: [run] (copy); extension/easy_text/rigs.py, ops.py

8. Contact sheet (render all variants to one image)
   - Value: compare and share variants at a glance.
   - Build: for each variant: hide others (collection), fit camera (existing op), render still, composite tiles in Python (bpy.data.images pixels / numpy) with name labels; or cheap viewport render (`render.opengl`).
   - Effort M. Value 3: handy after 7, not needed to choose in viewport.
   - Sources: [inf]

9. Variant manager list (switch, solo, keep, delete, copy settings)
   - Value: keeps many variants tidy and lets the chosen one replace the original.
   - Build: UIList over the Variants collection; solo via hide_viewport; "Adopt settings" copies modifier inputs by interface socket identifiers; export via existing apply_mesh.
   - Effort M. Value 3: needed only with many variants.
   - Sources: [inf]; Blender API as above

10. Copies inside one object (Repeat zone array)
    - Value: stacked, offset or echo text from one set of controls, animatable.
    - Build: Repeat zone (or Instance on Points) around ET Text Mesh output: count, offset, rotation, scale steps; Random Value with seed per copy. Per-copy font needs Index Switch and per-copy evaluation (costly); instances cannot differ in bevel. For Each Element is for per-element work and slow on small data.
    - Effort M. Value 3: nice effect, not the same as independent variants.
    - Sources: [run] zones exist; https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/utilities/for_each_geometry_zone.html [doc]

## Benchmark (short)
- C4D MoText: bevel Round / Spline / Solid, segments, negative depth, separate start/end, saved presets [doc, link in 4].
- Houdini: Font SOP + PolyBevel with profile ramp, https://www.sidefx.com/docs/houdini/nodes/sop/polybevel.html [doc].
- Element 3D: up to 5 bevel copies with own material, 30 bevel presets [doc, link in 5].
- Blender Text object: extrude, round / object / profile bevel on outlines [doc, link in 3].
- Not chosen: rebuilding caps with Curve to Mesh + profile curve (C4D-like). Sharp glyph corners and self-intersection make it riskier than Mesh Bevel `Profile` [inf].

## Top 5
6 + 7 (variant button and seeded generator) for wish (a);
1 + 2 (presets, then curve-widget editor) for wish (b);
4 (separate front/back) as fifth; 3 is a cheap add-on to 1 and could ship with it.
