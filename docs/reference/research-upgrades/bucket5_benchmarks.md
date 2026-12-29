# Bucket 5: Benchmarks and quality (10 candidates)

Repo state: `.ET Animation` has timing, order, easing, loop, in/out, move/rotate/scale, hide, sine bounce. No opacity, colour,
selectors, path or scramble (selectors and Scramble are planned in docs/04, not built). Export is a one-frame mesh copy.
Caveat: docs.blender.org / developer.blender.org page fetches returned 403, so node details come from search summaries or are inferred.

## 1. Per-letter fade and colour animation
(b) Letters fade in/out and shift colour, the most basic title effect still missing.
(c) .ET Animation stores et_alpha / et_color from the existing per-element weight and keeps them (not removed with other et_*).
    Materials read them with the shader Attribute node (Geometry) into Alpha / Base Color; add-on inputs "Opacity", "Colour From/To".
    Coordinate with the material-layer work. Test EEVEE and Cycles transparency on overlapping faces.
(d) S  (e) 5: every AE/kinetic type title uses it; cheap because the weight already exists.
(f) https://helpx.adobe.com/after-effects/using/animating-text.html (benchmark);
    https://devtalk.blender.org/t/text-mograph-nodes-design/19208 (demand: opacity as attribute); build is inferred.

## 2. Selectors: range, field (falloff object), wiggly noise
(b) Choose which letters are affected and how strongly, not only "one after another".
(c) One float et_weight per element multiplied into the existing transform: Range (Start/End/Offset/shape, Math + Map Range),
    Field (Object Info + distance, move an Empty to sweep the effect), Wiggly (Noise Texture with time, seeded per index).
    A gizmo on Start/End is optional. Plain GN, stays add-on free.
(d) M  (e) 5: this is the core of MoText effectors and AE text animators; turns fixed presets into a system.
(f) https://help.maxon.net/c4d/2024/en-us/Content/html/OMOGRAPH_TEXT.html ;
    https://helpx.adobe.com/after-effects/using/examples-resources-text-animation.html (benchmark); GN design inferred.

## 3. Text on path (curve object, per-letter orientation)
(b) Run text along circles, spirals and logo arcs without the glyph distortion of the Curve modifier.
(c) Object input "Path". Per glyph: distance = et_pivot.x + offset -> Sample Curve (Length) -> position/tangent/normal;
    rotate each glyph rigidly around its pivot (Align Rotation to Vector), "Keep Upright" switch, animatable Offset.
    Needs glyph pivot/line data before Realize, or rigid transform of realized islands via et_pivot. Plate must be off or follow.
(d) M  (e) 4: standard in MoText-class tools and a repeated community question.
(f) https://blenderartists.org/t/how-can-i-make-a-spiral-text-using-geometry-nodes/1630735 (demand); build inferred.

## 4. Text effects: typewriter cursor, scramble/decode, number counter
(b) Tech-intro, terminal and countdown titles with one switch.
(c) String stage before String to Curves: Slice String + String Length + Scene Time for typing and a blinking cursor;
    Value to String -> Join Strings for the counter (prefix/suffix, decimals); scramble picks random chars by Slice String on a charset.
    Cost: the string changes per frame, so fill and bevel rebuild each frame (see 7). Proportional widths jitter; offer monospaced font.
(d) M (cursor/counter S, scramble M)  (e) 4: popular in paid add-ons; fits the existing typewriter preset.
(f) https://superhivemarket.com/products/text-animation-generator (typewriter + cursor, terminal);
    https://blendermarket.com/products/nodetext-library (random letters, counter) (benchmark); node chain inferred.

## 5. Kinetic preset library with In + Hold + Out and previews
(b) Pick a finished motion from thumbnails instead of tuning 18 inputs.
(c) Add-on: presets as JSON data (now a dict with 5 entries in ops.py), bpy.utils.previews icons rendered at build time,
    user "Save Preset". GN: second timing block so In and Out work together (today Direction is either/or);
    new easings (back, elastic, spring) enable drop/pop/bounce without physics. Undo already on operators.
(d) M  (e) 5: biggest first-use gain; competitors sell exactly preset libraries.
(f) https://superhivemarket.com/products/quick-motion ; https://superhivemarket.com/products/typemotion (benchmark).

## 6. Stroke, outline ring and offset/long shadow geometry
(b) Sticker, neon-outline and retro-shadow looks without manual modelling.
(c) Separate output layers with own material slots: outline = Curve to Mesh ring (only simple offset; true offset via
    Mesh to SDF Grid -> SDF offset -> Grid to Mesh, which is not quad-clean); shadow = flat copy offset behind, long shadow = extrude along a direction.
    Keep it off by default and outside the manifold guarantee of the letters unless verified.
(d) M-L (clean offset is the hard part)  (e) 3: nice look; partly overlaps plate and layer work.
(f) docs/04-architecture-v3.md (ET Outline already planned); inferred, no external demand source checked.

## 7. Performance for long texts: draft mode, caching, timing tests
(b) Smooth playback with paragraphs, not only headlines.
(c) "Viewport Quality" switch (Is Viewport -> lower resolution/bevel segments); Bake node (Still) after the static mesh,
    before .ET Animation, with an operator that bakes/clears; warning above N characters (already planned);
    benchmark in verify.py (100/500/2000 chars). Later: fill once per unique glyph and animate instances (bigger rewrite).
    Measure first: today Realize happens before Fill, so every glyph repeat is re-meshed.
(d) S for draft + bench, L for instancing  (e) 4: keeps everything else usable.
(f) https://docs.blender.org/manual/en/5.2/modeling/geometry_nodes/performance.html (operate on instances, bake) ;
    https://devtalk.blender.org/t/text-mograph-nodes-design/19208?page=5 (Fill Curve slow). Bake design inferred.

## 8. Animated export (glTF/FBX/Alembic) and engine-ready mesh
(b) The animation survives outside Blender (games, web, AR), not just one frozen frame.
(c) Operator: split mesh per element via et_char_index into objects with origin at et_pivot, keyframe loc/rot/scale per frame
    (reproducible from the animation maths or sampled from evaluated vertices), then call the glTF/FBX exporter.
    Also check UVs and material slots survive with a round-trip test. Opacity will not transfer reliably.
(d) M-L  (e) 3: high for game/web users, irrelevant for pure render users.
(f) https://devtalk.blender.org/t/how-to-export-animation-based-on-geometry-nodes-in-form-on-gltf/28621 ;
    https://extensions.blender.org/add-ons/geonode-to-shapekey/ (demand); design inferred.

## 9. Update path for node assets in users' files
(b) Old projects get bug fixes without duplicate "ET Text Mesh.001" groups or lost settings.
(c) Version custom property on each group; add-on "Update Easy Text in this file": append new group, user_remap the old one,
    restore modifier values by socket name, keep a backup; offer Link vs Append. Test with a saved old .blend in CI.
(d) M  (e) 4: must exist before the first public release; invisible until it saves a project.
(f) https://projects.blender.org/blender/blender/issues/120134 ; https://developer.blender.org/T98328
    (older reports, behaviour in 5.2 not re-checked); design inferred.

## 10. One-click studio: world/backdrop, look presets, turntable
(b) A good-looking render in seconds.
(c) Extend rigs.py: world with bundled CC0 or Blender studio HDRI, curved backdrop / shadow catcher, turntable
    (rotating parent; orbit already exists), motion blur on, transparent-film and output presets (square, 9:16, alpha video).
(d) S-M  (e) 3: helps presentation; Blender already offers much of it natively.
(f) https://helpx.adobe.com/after-effects/using/animating-text.html (motion blur advice); rest inferred.

## Not ranked
Localisation (English-only repo rule), colour-blind frames, tutorial assets: low upgrade value for now.

## Top 5
1) #2 selectors and #1 fade/colour: close the largest gap to MoText/After Effects.
2) #5 preset library (In+Out, thumbnails): largest usability gain. #3 text on path: most visible new capability.
3) #7 draft mode + benchmarks: quality floor; do #9 before any public release.
