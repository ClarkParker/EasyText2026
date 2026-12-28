# Bucket 1: better automation (10 candidates)

Tags: V = verified 5.2/5.3 (official docs via search snippets, or a repo test run), I = inferred (not checked).
docs.blender.org / developer.blender.org refused WebFetch (403), so no page was read in full. 5.3 was not checked separately.
URL keys: [RN] https://developer.blender.org/docs/release_notes/5.2/geometry_nodes/
[PY] https://developer.blender.org/docs/release_notes/5.2/python_api/
[FS] https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/utilities/text/format_string.html
[VS] https://docs.blender.org/manual/en/latest/compositing/types/utilities/text/value_to_string.html
[CSV] https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/input/import/csv.html
[REPO] docs/03-development.md, docs/reference/research-5.2-rigs-and-extension.md (tested in 5.2)

## 1. Live counter / timer / date text  — effort M, value 5 (most common motion-graphics need; paid add-ons exist for it)
User gets count-up, countdown, timecode, "Frame 0012", price or percent that animates by itself.
Build: GN. New "Text Source" menu (Manual / Counter / Timer / Frame): Scene Time -> Map Range (start, end, easing) -> Value to String (Decimals, Padding) or Format String ("{h:02}:{m:02}:{s:02}", prefix/suffix) -> String to Curves. Renders without the add-on.
Limits: Format String has no thousands separators (needs a node workaround); wall-clock date needs Python (scene property written on render).
Sources: [VS] [FS] V; demand https://superhivemarket.com/products/timer-generator , https://blenderartists.org/t/how-to-animate-a-text-counter/1153852 ; node chain I.

## 2. CSV/JSON import: one text object per row  — effort M, value 5 (name tags, lower thirds, credits)
User picks a file and a column mapping and gets one styled text per row, copied from the active text.
Build: add-on Python (csv/json stdlib, ImportHelper), copy object + modifier, set mod.properties.inputs.<id>.value, update_tag(); columns may map to Text, Size, material etc.
Not GN: Import CSV reads only int/float columns (documented for 4.5/5.0; 5.2 page not read).
Sources: [CSV] [PY] [REPO] V for API; importer design I.

## 3. Variant render queue  — effort M, value 5 (turns #2 into finished files without hand work)
User presses one button and gets one still or animation per row/variant, named after the row.
Build: add-on: modal or timer-driven loop: set inputs, update_tag(), set render.filepath, bpy.ops.render.render (animation/write_still); cancel button; restore original values.
Sources: [REPO] V for setting inputs; render loop I.

## 4. User presets: save / load / share look and animation  — effort S, value 5 (today only fixed built-in PRESETS in ops.py)
User saves the current settings as a named preset (All / Animation only / Look only) and reuses it in any file.
Build: add-on: read all inputs by et_sockets, write JSON in bpy.utils.extension_path_user(); menus list files; Blender's AddPresetBase is the alternative. Text and Font excluded by default.
Sources: [REPO] V for input access; storage API I.

## 5. Text list / slideshow in one object  — effort M, value 4 (subtitles, rotating headlines)
User types or pastes several texts and the object switches between them over time, replaying the In animation each time.
Build: GN: Split String (delimiter) -> Get List Item, index = floor((frame - start) / hold); feed local time to .ET Animation. Alternative: Index Switch with fixed slots. Add-on fills the string from a file.
Sources: [RN] V for Split String, lists, Get List Item; wiring I. Check that lists are not flagged experimental.

## 6. Animation bake to keyframes / "keyframe this" helpers  — effort S, value 3 (gives timing control in the Dope Sheet)
User keys any input from the sidebar, or sets Start/Duration from the current frame or markers; optionally one title per timeline marker.
Build: add-on: ob.keyframe_insert('modifiers["X"].properties.inputs.Socket_N.value'); layout.prop on the slot; timeline_markers for starts. Per-letter baking is not included (GN result has no per-letter objects).
Sources: [REPO] V (keyframe_insert ran in 5.2); marker workflow I.

## 7. Drivers and scene-property binding  — effort S, value 3 (one control drives many texts)
User binds text inputs (number, size, start) to a controller property or to another object with one click.
Build: add-on: fcurve = ob.driver_add(<same path>), SINGLE_PROP variable to a custom property. Strings cannot be driven; use a frame_change_post handler or a refresh operator for object name / scene property text (add-on dependency, which the project tries to avoid: offer "freeze to string").
Sources: [PY] V for new RNA paths; driver behaviour I (test first).

## 8. Stagger a whole set of title objects  — effort S, value 3 (sequences many titles without hand-typing Start)
User selects several texts and they are offset by N frames, or placed back to back; also copy settings from active to selected.
Build: add-on: loop over selection, read Start/Duration/Stagger + character count, write new Start; copy inputs via et_sockets.
Sources: [REPO] V for input access; design I.

## 9. Text along a curve  — effort L, value 4 (badges, logos, ribbons; a popular title look)
User picks a curve object and the letters follow it; an offset input animates them as a ticker.
Build: GN: Object Info -> Curve Length; glyph pivot x + offset -> Sample Curve (position, tangent) -> Align Rotation to Vector on glyph instances before Realize in .ET Text Source. Interacts with plate, bevel, lines and animation.
Sources: nodes I (long-standing, not re-checked). More layout than automation.

## 10. Smart text formatting inputs  — effort S, value 3 (cleans imported data without editing it)
User chooses UPPER/lower case, trim, prefix/suffix and find/replace; long imported strings auto-shrink to a max width.
Build: GN: Set String Case, Trim String, Replace String, Format String; auto-fit = bounding box width -> scale factor.
Sources: [RN] V for Set String Case / Trim String; https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/utilities/text/replace_string.html V; auto-fit I.

## Top 5
1 + 2 + 3: live counters need no add-on; CSV import plus render queue is the complete data-to-video pipeline.
4: cheapest high-value item, and the base for reusable variants in 2 and 3.
5: uses 5.2's new string lists for subtitles/headlines inside one object (10 is a cheap add-on to it).
