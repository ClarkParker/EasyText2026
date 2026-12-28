# Bucket 4: edge profile collections, formats, editors
Note: docs.blender.org (5.2 API, Mesh Bevel manual, extensions licence page), Superhive and the innerscene list page returned 403. The "bundle = CC0 only" rule is taken from the brief, not re-checked. [J] = my judgement, not sourced. Depth = bevel depth relative to width.

## 10 hits
1. Blender CurveProfile presets - https://docs.blender.org/api/5.3/bpy.types.CurveProfile.html ; source https://github.com/blender/blender/blob/main/source/blender/blenkernel/intern/curveprofile.cc
   - Licence: GPL-2.0-or-later (source header). Not CC0.
   - 5 presets: LINE, SUPPORTS, CORNICE (13 pts), CROWN (11 pts), STEPS (depends on segments). Points with AUTO/VECT handles, running (1,0) to (0,1) (main branch, not the 5.2 tag).
   - Reuse: read at runtime from a host Bevel modifier (`m.profile_type='CUSTOM'; p=m.custom_profile; p.preset='CROWN'; p.initialize(n); p.segments`), reverse the order. Do not ship copied tables.
   - Letters: chamfer and steps good; CORNICE/CROWN detail is too fine for small text [J].
   - Risk: untested whether setting `preset` from Python rebuilds the points.
2. BOSL2 2D masks (OpenSCAD) - https://github.com/BelfrySCAD/BOSL2/wiki/masks2d.scad
   - Licence: BSD-2-Clause (openscad.org listing; confirm LICENSE). Not CC0.
   - OpenSCAD code, parametric: roundover, cove, chamfer, ogee and others.
   - Reuse: pattern only. Copy the idea of an ogee as a list of step/fillet/round pieces; write our own code.
   - Letters: excellent, clean arcs at any scale.
   - Risk: a ported code copy carries BSD notice duties.
3. Innerscene CC0 drawing library - https://www.innerscene.com/tools/library/drawings/ogee-dado-rail-moulding-profile-and-1-m-extrusion-75f9f6ce
   - Licence: CC0 (stated on the drawing page).
   - DXF 1:1 mm with layers (viewer exports SVG). 1 profile confirmed; number of others unknown.
   - Reuse: DXF converter; keep only the face contour, drop back and extrusion.
   - Letters: a rail profile, tall and narrow; needs non-uniform scaling and simplification [J].
   - Risk: check the CC0 mark per file; provenance of the site is unknown.
4. Classical moulding canon, e.g. W. Ware, "The American Vignola" (1903) - https://popularwoodworking.com/editors-blog/an-education-in-moulding
   - Licence: 1903 book, public domain in US is likely (not verified per scan/jurisdiction).
   - Plates/scans; about 10 elements [J]: fillet, bevel, ovolo, cavetto, torus, astragal, scotia, cyma recta, cyma reversa, beak.
   - Reuse: do not trace scans; generate from arcs and lines and release as CC0.
   - Letters: the best vocabulary; depth about 0.5-1.0 [J].
   - Risk: modern redrawings of the plates may be copyrighted.
5. Craftsmanspace vector mouldings - https://www.craftsmanspace.com/taxonomy/term/83
   - Licence: "Creative commons attribution" (version not named). Not bundleable.
   - DWG/EPS/SVG; 36 handrail profiles plus many picture mouldings, imperial.
   - Reuse: reference, or user-side SVG import with attribution.
   - Letters: picture mouldings usable after simplification; handrails are not.
   - Risk: attribution licence breaks the CC0 rule.
6. Kuiken Brothers CAD mouldings - https://www.kuikenbrothers.com/products/residential/moulding/cad-drawings/
   - Licence: manufacturer download, no open licence seen. Treat as all rights reserved.
   - DWG, DXF, PDF per collection (crown, casing, base); count not checked.
   - Reuse: none bundled; test input for the DXF importer at most.
   - Letters: very detailed, mostly unsuitable.
   - Risk: copyright.
7. Architectural Moulding Profiles, 389 Editable Curves - https://superhivemarket.com/products/architectural-moulding-profiles--389-editable-curves
   - Licence: commercial marketplace product (exact terms not read; price about USD 10 by search summary).
   - 389 Blender curves.
   - Reuse: benchmark only; a user could load their own copy through "profile from curve object".
   - Letters: architectural scale, many too busy.
   - Risk: redistribution almost certainly not allowed.
8. Profiler 2.0 add-on - https://superhivemarket.com/products/profiler-blender-add-on/docs ; also Bevel Profiler https://superhivemarket.com/products/bevel-profiler/docs
   - Licence: commercial sale, Profiler listed as GPL; neither is CC0.
   - Profile gallery, SVG import via Blender's SVG add-on; Bevel Profiler saves presets to a user folder. Counts not found.
   - Reuse: pattern: thumbnail gallery + SVG import + user preset folder.
   - Letters: general hard-surface and curve beveling.
   - Risk: do not copy their presets.
9. Element 3D bevel presets (benchmark) - https://video-copilot.gitbook.io/element2/extruding-3d-text-and-mask-shapes/bevel-presets
   - Licence: commercial.
   - 30 bevel presets (own format), drag and drop onto the text; several bevel layers per object [J].
   - Reuse: target count and UX (visual browser).
   - Letters: designed for titles.
   - Risk: imitate the UX, never the files.
10. Cinema 4D MoText Caps and Bevels (benchmark) - https://help.maxon.net/c4d/2026/en-us/Content/html/OMOGRAPH_TEXT-ID_CAPSANDBEVELS.html
   - Licence: commercial.
   - Shape: Step, Round (signed tension), Spline (free curve, shipped presets), newest also Solid; user presets.
   - Reuse: parametric families with one signed "tension" slider.
   - Letters: designed for text.
   - Risk: none if only the concept is used.
Extra benchmarks: 3ds Max Bevel Profile names Concave, Convex, Engrave, Half Circle, Ledge, Linear, Ogee, Three Step, Two Step, plus editor (https://help.autodesk.com/cloudhelp/2017/ENU/3DSMax/files/GUID-79CC8B13-0997-408E-903F-02F41F6709C0.htm). Houdini PolyBevel: Solid, Crease, Chamfer, Round, Profile (https://www.sidefx.com/tutorials/polybevel/).

## Import into the Mesh Bevel "Profile" input
- Manual (seen via search, dev/Korean page): curve in XY, z=0, from (0,1) to (1,0), divided into Segments; no effect below 2 segments. https://docs.blender.org/manual/en/dev/modeling/geometry_nodes/mesh/operations/mesh_bevel.html
- Converter: parse (SVG paths / DXF LINE, ARC, LWPOLYLINE with bulge) -> one open chain -> flip SVG Y -> rotate/mirror so ends are top-left and bottom-right -> map ends to exactly (0,1), (1,0), scaling X and Y separately; store original aspect as suggested width:depth -> simplify -> poly spline.
- Store as JSON: id, points or line/arc recipe, aspect, min_segments, licence, source. Build the curves in the add-on/build script.
- Test first in 5.2: (a) convex vs concave direction against Blender's widget; (b) how the node resamples: corners of steps/fillets may be cut unless Segments matches the point layout; (c) UV stretching across the profile. None of the three is verified. For UVs, plan V by arc length [J].
- Letter limits [J]: bevel width at most 30-40 % of half the stroke width; 4-16 segments for most shapes, 24-32 for double ogee; avoid undercuts and features below about 10 % of the width; warn on overlap in serifs and counters.

## Editor
- A CurveProfile cannot be declared as an add-on property (forum, Blender 2.8x era, may be dated): https://devtalk.blender.org/t/how-do-you-add-custom-profile-prop-to-operator-like-in-bevel-operator/11521
- Host trick: helper object with a disabled Bevel modifier; draw `layout.template_curveprofile(mod, "custom_profile")` in our dialog; "Apply" runs `initialize(n)`, reads `segments`, writes the profile curve. Alternative host: `tool_settings.custom_bevel_profile_preset` (shared with the user's Bevel tool, so less clean).
- To check in 5.2: widget works in a popup dialog, no change callback (hence Apply button), undo behaviour, profile survives save/reload.
- A custom GPU-drawn editor is not needed; no ready GPL popup editor was found.
- Fallback: "use curve object as profile" (user draws in the viewport).

## Verdict
1. Ship first: our own CC0 library generated from code, about 24-30 profiles (chamfer, round, cove, step, double step, ogee both ways, bead, classical set, convex/concave variants), thumbnails like Element 3D's browser.
2. Editor: template_curveprofile on a hidden host modifier with Apply and Save preset; later SVG import (DXF after that).
3. Bundle no third-party files at first (only the innerscene ogee is confirmed CC0); spike Mesh Bevel orientation and resampling before making the library.
