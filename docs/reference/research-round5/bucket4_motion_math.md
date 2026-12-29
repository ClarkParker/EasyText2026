# Bucket 4: motion-graphics math and animation-engine features

Scope: guide sections 4.1 to 4.11, 7.1, 7.2, 8.3, and what Geometry Nodes (4.2 to 5.2) can add to the engine `weight = time weight x element weight`. Researched 2026-12-29; round 3 bucket 6 (selector, easing and stagger vocabulary) is extended, not repeated.

Verification notes. "Source" = sparse clone at tag `v5.2.0`, paths relative to `source/blender/`. docs.blender.org, developer.blender.org and projects.blender.org returned 403 to page fetches, so manual and release-note statements come from search snippets and are marked so. Web pages were read through a summarising fetch tool; re-check wording at the URL. Nothing was tried in Blender.

## Hits

1. **Sample Sound Frequencies node** - https://developer.blender.org/docs/release_notes/5.2/geometry_nodes/ - developer docs (search snippet) plus source
   - 5.2; exists: `nodes/geometry/nodes/node_geo_sample_sound_frequencies.cc`, in the Add menu (`scripts/startup/bl_ui/node_add_menu_geometry.py`, Utilities/Sound).
   - Inputs Sound, Time (seconds), All Channels, Channel, Low (0), High (10000 Hz), FFT Size (default 4096), Window (Hann); output Amplitude. Time, Low, High accept fields (Dynamic structure, multi-function), so each letter can take its own band and its own lag. No attack, release or smoothing input. The Sound socket is drawn in the modifier panel (`nodes/intern/geometry_nodes_caller_ui.cc`). Per the snippet, to hear it, add the file to the sequencer too and set Sync to Audio.
   - Gives: animation engine, a third weight source "Audio": per letter Low/High from a log-spaced band by rank, or one band with Time = seconds - rank x lag; Map Range to 0..1. Stateless, no bake.
   - Effort M. **Adopt**: biggest new feature 5.2 offers. Check that the pinned bpy 5.2.0 evaluates it headless.

2. **Sound to Samples (bake audio to an F-curve)** - https://blenderartists.org/t/sound-to-samples-can-i-bake-sound-frequency-to-f-curves/1597676 - forum thread
   - 5.x name in the Graph Editor: `graph.sound_to_samples` (source `scripts/startup/bl_ui/space_graph.py`).
   - Bakes amplitude of one band per run (high-pass and low-pass filters); spectra need one bake per band.
   - Gives: a manual fallback: key an "Audio Level" float input. Not needed with hit 1.
   - Effort S. **Note**: baked values live in the object's action and do not travel with a preset.

3. **Delay Transform / Delay Value node (history buffer)** - https://blenderartists.org/t/free-geometry-nodes-delay-node-but-need-some-help/1603088 - forum thread with .blend (licence not stated)
   - Posted July 2025; version not stated; Simulation Zone exists in 5.2.
   - Stores each frame's value on a point whose index is the frame number; each element samples index = current frame - its delay (a field, e.g. distance). Whole frames only, minimum 1.
   - Gives: animation engine "follow": letters lag behind a keyframed or dragged Empty.
   - Effort M. **Note**: for the engine's own weight no buffer is needed (evaluate the curve at `frame - lag`); only external motion needs it, and then it is frame-order dependent.

4. **Delayed rotation in a Simulation Zone** - https://blenderartists.org/t/trying-to-have-a-delay-in-simulation-zone-geometry-node/1611351 - forum thread
   - Version not stated; Set Instance Transform exists in 5.2 (`node_geo_set_instance_transform.cc`).
   - Rotate Instances inside a simulation accumulates each frame; overwrite with Set Instance Transform, or simulate points and instance afterwards; state attributes on the Instance domain.
   - Gives: builder: rules for any "Physics" stage (state on one point per letter, apply after the zone).
   - Effort S. **Note**.

5. **Text along a curve** - https://b3d.interplanety.org/en/text-along-curve-with-blender-geometry-nodes/ - written tutorial
   - Targets 3.5; String to Curves, Sample Curve, Instance on Points exist in 5.2. Align Euler to Vector is replaced by Align Rotation to Vector (`node_fn_align_rotation_to_vector.cc`).
   - One point per letter, Sample Curve factor from Index, Modulo 1 keeps letters circling; Sample Curve gives Position and Tangent.
   - Gives: animation engine / layout: planned M3. Use Sample Curve mode Length with the real glyph pivot x (not Index / count, which ignores letter widths).
   - Effort M. **Adapt**.

6. **Spiral text that stays upright** - https://blenderartists.org/t/how-can-i-make-a-spiral-text-using-geometry-nodes/1630735 - forum thread with a 5.2 .blend (licence not stated; do not copy the file)
   - 5.2 (file name); nodes not listed on the page, only the mapping.
   - Flat text coordinates map into a curve frame: X = arc length, Y = world up made perpendicular to the tangent, Z = cross of both.
   - Gives: layout "Path/Spiral/Ring": deform mode (per point) and rigid mode (per glyph pivot), with a Keep Upright switch; Curve Spiral as built-in path (`node_geo_curve_primitive_spiral.cc`).
   - Effort M. **Adopt** the mapping.

7. **Music visualisation with Sample Sound Frequencies** - https://blenderartists.org/t/music-visualization-with-geometry-nodes/1652190 - forum thread
   - 5.2.
   - The author reports about 7,500 samples per frame and about 15 h render (10 min video, EEVEE); log frequency spread looked lopsided, weak bass left the low end still.
   - Gives: sample once per letter (tens of calls), offer per-band gain and a Low/High range input.
   - Effort S. **Note**: a warning, one user's scene.

8. **N nearest neighbours for plexus** - https://blenderartists.org/t/geometry-nodes-find-closest-points-for-each-point-control-amount/1487678 - forum thread
   - 3.6 era; Index of Nearest, Repeat Zone exist in 5.2 (`node_geo_index_of_nearest.cc`, Has Neighbor output).
   - Index of Nearest gives one partner; N partners: Repeat Zone that finds, records, removes, keeping the original index with Capture Attribute.
   - Gives: looks "Plexus on text": points on the letter faces joined to the 1 to 3 nearest, O(n) per neighbour instead of all pairs.
   - Effort M. **Adapt**.

9. **Seamless procedural noise** - https://blenderartists.org/t/how-to-loop-procedural-noise-seamlessly/1337153 - forum thread
   - Old thread (version not stated); Noise Texture 4D exists in 5.2.
   - A loop needs a circle, so two noise dimensions: cos into one unused coordinate, sin into W; one sine into W only goes back and forth.
   - Gives: wiggle and noise falloff loop: for flat letter pivots (XY) use Z = R cos(a), W = R sin(a); R sets how much changes per loop.
   - Effort S. **Adopt**.

10. **After Effects Wiggly and Expression selectors (CS4 manual copy)** - https://manualsdir.com/manuals/753846/adobe-after-effects-cs4.html?page=367 - product manual (third-party mirror, old but the feature model is stable)
    - Not Blender; maps to Noise 4D, Random Value, Hash Value (`node_fn_hash_value.cc`).
    - Wiggly: Max/Min Amount, Wiggles per Second, Correlation (100 % all letters together, 0 % independent), Temporal and Spatial Phase, Lock Dimensions, Seed. Expression: textIndex, textTotal, selectorValue.
    - Gives: a "Wiggle" selector: noise W = rank x (1 - Correlation) + spatial phase; time on the loop circle of hit 9 + temporal phase.
    - Effort S. **Adopt**.

11. **Apple Motion behaviours list** - https://support.apple.com/guide/motion/motn95a79a3e/mac - product user guide
    - Not Blender.
    - Parameter behaviours: Audio, Oscillate, Overshoot, Quantize, Ramp, Randomize, Rate, Wriggle...; retiming: Loop, Ping Pong, Hold Frame, Strobe, Stutter, Set Speed, Reverse; simulation: Gravity, Spring, Attractor, Repel, Orbit Around, Vortex, Drag, Wind, Edge Collision; text: Sequence Text, Scroll, Tracking, Type On.
    - Gives: animation engine checklist; the retiming set is pure time math before the easing.
    - Effort S per behaviour. **Adapt** the retiming and Attractor/Repel/Orbit ones.

12. **Cinema 4D Delay effector** - https://help.maxon.net/c4d/en-us/Content/html/OEDELAY.html - product manual
    - Not Blender.
    - Smooths and defers the output of other effectors, with a Spring mode for overshoot; sits after them.
    - Gives: a post stage on the final transforms: exactly what our engine lacks because it has no memory.
    - Effort M. **Adapt** (hit 3 or hit 17 mechanics).

13. **T3D-GN-Presets (Better Easing nodes)** - https://github.com/Tams3d/T3D-GN-Presets - asset repository, **GPL-3.0**
    - v1.6.0 targets 4.4+.
    - Node group collection with easing nodes; contents not listed on the page.
    - Gives: nothing to copy; confirms demand for reusable easing assets.
    - **No** (GPL; our engine already has the easing families).

14. **Per-instance time windows** - https://whoisryosuke.com/blog/2025/geometry-nodes-for-motion-graphics/ - written tutorial
    - Version not stated; Scene Time, Index, Map Range exist in 5.2.
    - Segment = total frames / instance count, start = index x segment, Map Range start..end to 0..1.
    - Gives: the "Total Frames" stagger idea where the whole clip is divided: a "Fit to Scene Length" switch.
    - Effort S. **Note** (the engine has the core).

15. **Sound Nodes add-on** - https://github.com/negdo/Sound_Nodes - repository, **GPL-3.0**
    - Version not stated; pre-dates the native node.
    - Extracts loudness, average frequency, beats, spectrogram to keyframes.
    - Gives: the idea of a "beat" trigger (amplitude above threshold starts a pop).
    - **No** (GPL, superseded by hit 1).

16. **Cymatics math references** - https://github.com/dmackinnon1/chladni - repository (licence not checked)
    - Not Blender; only Math nodes needed.
    - Zero set of the Chladni mode function gives the nodal lines.
    - Gives: looks: letter-surface points pulled onto nodal lines (recipe in the guide check below).
    - Effort S. **Note**.

17. **XPBD Solver and node physics in 5.2** - https://digitalproduction.com/2026/07/21/blender-5-2-lts-lands-with-node-physics/ - news article (search snippet)
    - 5.2; exists: `nodes/geometry/nodes/node_geo_xpbd_solver.cc` (World bundle, Delta Time, Substeps, Constraint Iterations). Described as experimental; cloth and hair assets ship on top.
    - Gives: possible later "letters as cloth/soft body" look. No source shows it used for text.
    - Effort L. **No** for now.

18. **Simulation Zone behaviour** - https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/simulation/simulation_zone.html - Blender manual (search snippet) plus source
    - 5.2: `node_geo_simulation.cc` has Delta Time and Skip.
    - Each frame builds on the previous one; cached during playback; bake for random-order rendering (bake writes next to the saved .blend); connect Delta Time for frame-rate independence.
    - Gives: the cost list for any physics feature: scrubbing and farm rendering need a bake, edits need a reset, presets cannot carry the cache.
    - **Note**.

## Patterns in this bucket

- **Stateless first: a function of (frame - lag_i) replaces most simulation** (hits 3, 12, 14, 18). Follow-through, dominoes, chains, overshoot and springs are the closed-form curve evaluated at a per-letter delay. Only external, unkeyed or interactive input needs memory.
- **Loops are circles and integers** (hits 9, 10, 11). Noise loops on a circle; waves, orbits and wiggles loop when speed x loop length is a whole number; retiming (loop, ping-pong, hold, stutter) is math on time before easing.
- **One per-letter field, many sources** (hits 1, 10, 11, 14). Time, audio, noise, proximity and expression all yield 0..1 and multiply or add into the same weight.
- **Per letter for cost, per point for looks** (hits 5, 6, 7, 8). Sampling, sound and neighbour search stay cheap on one point per letter; path deform, plexus and cymatics work on many points and need a count limit.
- **Apply transforms after the logic** (hits 4, 6, 12). Compute on points, overwrite (not accumulate) instance or glyph transforms once.

## The guide, checked

- **4.1** Right, incomplete: Noise Texture has Normalize on by default (`nodes/shader/nodes/node_shader_tex_noise.cc`), so subtracting 0.5 is right for it; with Normalize off it is not.
- **4.2** Right. Add: keep the final weight as a named attribute for materials; our engine removes its `et_*` helpers at the end.
- **4.3** Incomplete: adding a cos/sin circle to the Vector also slides the pattern in a circle on screen; use dimensions the flat geometry does not use (hit 9). Scene Time replaces the `#frame` driver. Waves and orbits need whole cycles, not only matching keys.
- **4.4** Right in outline; item 6 (Fill Curve + Extrude) is far below the project's mesh; item 3 is the legacy particle system.
- **4.5** Incomplete: Triangulate then Dual Mesh on a square Grid gives skewed hexagons; for a regular honeycomb shift every other row by half a cell and scale Y by sqrt(3)/2 first (geometry reasoning, not tested).
- **4.6** Right. Add: loop needs `Speed x loop seconds = 2 pi k`; Map Range with From Min = From Max returns To Min everywhere (already met in the project, `node_shader_map_range.cc`).
- **4.7** Right. Fraction into Sample Curve Factor loops only for whole revolutions per clip.
- **4.8** Incomplete: the Float Curve node starts as a 0..1 curve (`node_shader_curves.cc`, `node_shader_init_curve_float`), so overshoot needs clipping turned off or a remap; "Spring/Bounce via Float Curve" is weaker than the engine's closed forms.
- **4.9** Right (nodes exist); Blur Attribute on Position shrinks the shape, and volume meshing destroys the text's quads and UVs.
- **4.10** Formula right; incomplete: n = m gives f = 0 everywhere, so forbid it. No simulation needed: in a Repeat Zone do 3 to 6 Newton steps `p -= f * grad(f) / max(|grad f|^2, eps)` with a clamped step; deterministic for any frame, gradient can be written analytically.
- **4.11** Right but O(N^2): 80 points = 6,400 pairs, 2,000 text points = 4 million. Use Index of Nearest (hit 8). Points to Curves with Curve Group ID = pair index (`node_geo_points_to_curves.cc`) is a shorter way to build segments.
- **7.1** Outdated: 5.2 has Sample Sound Frequencies (hit 1); keyframing a "Audio" input and baking is now the fallback.
- **7.2** Outdated in method (legacy particles and force fields); the sound node can drive a Simulation Zone or a stateless radial offset directly.
- **8.3** Incomplete: 5.2 also has the sound node, lists (Field to List, Sort List, Filter List), Sort Elements, and the XPBD Solver. "For Each Element processes in parallel" is unverified. Closures can swap an easing inside a node tree (`node_geo_evaluate_closure.cc`) but are not shown in the modifier panel (`geometry_nodes_caller_ui.cc` skips closure sockets).

## Ideas the guide does not have

Ranked.

1. Per-letter audio equaliser: band by rank, amplitude as weight (hits 1, 7).
2. Audio time cascade: one band, `Time = seconds - rank x lag`, gives a travelling beat wave without state (hit 1).
3. Exact loops: a "Loop Length" input that rounds every cyclic speed to whole cycles (hits 9, 11). The current engine needs this: Loop mode clamps time at 0 before FRACT (`t_positive`), so delayed letters stand still in the first cycle; wrap the unclamped time instead. Bounce loops only if `Bounce Speed x seconds` is whole.
4. Wiggle selector with Correlation and temporal/spatial phase, looping (hit 10).
5. Retiming block before easing: Hold, Stutter (`floor(t*n)/n` on frames), Strobe (visibility by `fract`), Reverse, Speed (hit 11).
6. True random order: Random Value per letter as now gives uneven gaps and near-simultaneous starts; rank by Sort Elements (or count of smaller hash values) gives a permutation; Hash Value gives independent seeds per channel (move, rotate, scale) (source: `node_geo_sort_elements.cc`, `node_fn_hash_value.cc`).
7. Domino / chain: variable delays by Accumulate Field of per-letter gaps (width-proportional stagger, pauses after spaces and lines; Trailing output = start time); contact angle of letter i from letter i+1 via Evaluate at Index (`node_geo_accumulate_field.cc`, `node_geo_evaluate_at_index.cc`).
8. Path, ring, spiral layout with Keep Upright (hits 5, 6).
9. Proximity actions beyond weight: Attract, Repel, Look At, Orbit around an Empty (hit 11).
10. User-drawn easing per object: the engine's Float Curve sits inside the node group and is shared by every user of that group. A Bezier curve object as input (X = time, Y = value; resample, then look up by X) would be per object and savable. Unverified recipe.
11. Plexus, cymatics as text looks (hits 8, 16).
12. Levels as followers: copy k uses `frame - k x lag` (echo / trail of inset or outset copies) (for the Levels bucket).

After Effects / C4D / Motion checklist still missing (beyond round 3): Wiggly selector with Correlation; stacked selectors with modes; open field input (expression selector); tracking and line-spacing as animated properties; per-letter colour/opacity as animator properties; Delay/Spring post-effect; Sound effector; Target/Look At; retiming behaviours; beat triggers; variable-font axis animation (not found for GN; unverified).

## Duplicates

- Hit 5 and hit 6 overlap guide 4.7 (Sample Curve with Fraction of time).
- Hit 8 overlaps guide 4.11; hit 9 overlaps guide 4.3; hit 16 overlaps 4.10; hits 2 and 15 overlap 7.1.
- Hit 14 overlaps round 3 bucket 6 (stagger) and the built engine.
- Hit 12 overlaps round 3 bucket 6 entry 12 (C4D Fields/Delay, there unverified).
- Hit 10 extends round 3 bucket 6 entry 3 (Wiggly was "n/v" there).

## Sources that refused or were thin

- docs.blender.org, developer.blender.org, projects.blender.org: HTTP 403 on fetch (release notes, manual, pull requests 156247 and 109405). Not retried.
- entagma.com: bot-check page, no content.
- No written GN tutorial found for: damped springs on instances, dominoes, audio-reactive letters, ripple on text.
- Forum recipes shown only as images: audio thread 1647493, hits 7 and 8.
- Searches for MIT or CC0 easing node assets found none with a confirmed permissive licence.

## All URLs in this report

https://developer.blender.org/docs/release_notes/5.2/geometry_nodes/
https://blenderartists.org/t/sound-to-samples-can-i-bake-sound-frequency-to-f-curves/1597676
https://blenderartists.org/t/free-geometry-nodes-delay-node-but-need-some-help/1603088
https://blenderartists.org/t/trying-to-have-a-delay-in-simulation-zone-geometry-node/1611351
https://b3d.interplanety.org/en/text-along-curve-with-blender-geometry-nodes/
https://blenderartists.org/t/how-can-i-make-a-spiral-text-using-geometry-nodes/1630735
https://blenderartists.org/t/music-visualization-with-geometry-nodes/1652190
https://blenderartists.org/t/geometry-nodes-find-closest-points-for-each-point-control-amount/1487678
https://blenderartists.org/t/how-to-loop-procedural-noise-seamlessly/1337153
https://manualsdir.com/manuals/753846/adobe-after-effects-cs4.html?page=367
https://support.apple.com/guide/motion/motn95a79a3e/mac
https://help.maxon.net/c4d/en-us/Content/html/OEDELAY.html
https://github.com/Tams3d/T3D-GN-Presets
https://whoisryosuke.com/blog/2025/geometry-nodes-for-motion-graphics/
https://github.com/negdo/Sound_Nodes
https://github.com/dmackinnon1/chladni
https://digitalproduction.com/2026/07/21/blender-5-2-lts-lands-with-node-physics/
https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/simulation/simulation_zone.html

## Engine features ranked

"w" is the per-letter weight, "rank" the engine's order rank. Effort: S a day, M a week, L a release.

| # | Feature | Recipe in nodes | Simulation? | Effort |
|---|---------|-----------------|-------------|--------|
| 1 | Seamless loop (and fix of Loop mode) | Loop mode: Fraction of unclamped `(frame - start - delay) / period`; cycles = `max(1, round(speed x L))`, phase = `frame / L`; noise on circle (Z = R cos, W = R sin). Verify Fraction on negative values | no | S |
| 2 | Audio drive | Sound input > Sample Sound Frequencies (Time = Scene Time seconds - rank x lag; Low/High = log bands by rank) > gain > Map Range (clamp) > multiply or add to w | no | M |
| 3 | Wiggle selector | Noise 4D: W = rank x (1 - correlation) + phase, time on loop circle; Map Range to Min..Max Amount; separate Seed per channel | no | S |
| 4 | Retiming block | Math on element time before easing: Snap (stutter), Ping-Pong, Hold, Reverse, Speed; Compare on Fraction for strobe visibility | no | S |
| 5 | True random order and per-channel random | Hash Value(index, seed) > Sort Elements or rank count; Random Value with ID = letter | no | S |
| 6 | Follow-through and echo | Evaluate the same easing at `t - lag` for rotation and scale (separate lags), and for Levels copies | no | S |
| 7 | Width-aware stagger and domino | Accumulate Field (gap per letter; extra at spaces/lines) = start time; Evaluate at Index (i+1) to stop a falling letter at its neighbour's angle | no | M |
| 8 | Path / ring / spiral layout | Sample Curve (Length = pivot x + offset) > position, tangent; Axes to Rotation with up; per point for bend, per glyph for rigid; Curve Spiral/Circle built in | no | M |
| 9 | Ripple and proximity actions | `sin(d k - a) x Map Range(d)` from the Origin empty; Attract/Repel = normalised delta x falloff; Look At = Align Rotation to Vector | no | S |
| 10 | Custom easing per object | Curve object input > resample > look up value by X with Sample Index / Sample Nearest; fall back to the built-in curve when empty | no | M |
| 11 | Plexus look | Distribute points on letter faces > Index of Nearest (Repeat for 2 to 3) > Points to Curves > Curve to Mesh; point-count limit | no | M |
| 12 | Cymatics look | Points on faces > Repeat Zone Newton steps onto f = 0 > instance grains; animate n, m (n != m) | no (Repeat) | S |
| 13 | Spring follow of a moving Empty or keyed object | Simulation Zone on one point per letter: `v += (k(target - x) - c v) dt; x += v dt` with Delta Time and substeps; apply transforms after the zone; bake for farm renders | **yes** | M |
| 14 | Collisions, soft body, cloth letters | XPBD Solver (experimental) | **yes** | L |

Items 1 to 12 keep the engine stateless: any frame renders alone, CSV batch and presets keep working. Put 13 and 14 in a separate, clearly labelled "Physics (needs bake)" stage.
