# Bucket 5: the scene around the text (light, camera, backdrop, compositing)

Scope: studio presets a text tool can ship for Blender 4.2 to 5.2: light rigs, camera moves, stages, compositor, render settings, text on a circle. Covers guide sections 1.8, 1.10, 3.1, 4.5 and 7.3.

Method notes. Source paths are under `/home/user/blender/blender/source/blender` at tag `v5.2.0`. docs.blender.org and developer.blender.org answered 403; where possible the same pages were read from their source repositories on projects.blender.org. "Snippet" means a search-result summary only.

What Geometry Nodes can and cannot do here:
- GN cannot create lights or set light energy, colour or size: no such node in `nodes/geometry/nodes/`.
- GN **can** instance existing light objects (Object Info, As Instance), and the instances render as lights (`docs/03-development.md`, "Rigs"; ET Light Rig does this). The brief's "instanced lights are not possible" is too strong. All instances of one source share its light data.
- GN can read the camera: Active Camera and Camera Info nodes (focal length, sensor, focus distance), `geometry/nodes/node_geo_camera_info.cc`.
- World, compositor, render settings, DoF and camera animation are not GN jobs. They are Python (add-on) jobs.
- Whether light linking or ray visibility set on a source light carries over to its GN instances is **unverified**. Test this before building presets on it.

## Hits

### H1. Compositor migration to 5.0
- https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.0/migration/compositor_migration.md : developer docs
- 5.0+. `scene.compositing_node_group` confirmed in `makesrna/intern/rna_scene.cc`.
- The tree is a data-block. Create it with `bpy.data.node_groups.new(name, "CompositorNodeTree")`, assign it to the scene, end in a Group Output (the Composite node is gone). Node options are inputs set by identifier. File Output uses `directory`, `file_name`, `file_output_items`.
- Gives: add-on and builder. A studio look can be one generated node group, snapshot-tested like the others. 4.2 to 4.5 need a separate path (`scene.node_tree`).
- M, **adopt**: required for any glow preset.

### H2. Glare node
- https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/compositing/types/filter/glare.rst : manual
- 5.2: `nodes/composite/nodes/node_composite_glare.cc`.
- Types: Bloom, Ghosts, Streaks, Fog Glow, Simple Star, Sun Beams, Kernel. Sockets: Type (default Streaks), Quality, Threshold (1.0), Smoothness (0.1), Clamp/Maximum, Strength, Saturation, Tint, Size (0.5), Streaks (4), Streaks Angle, Fade. Outputs: Image, **Glare**, Highlights.
- Gives: looks. Neon (Bloom), trailer (Fog Glow), chrome glint (Streaks), light rays behind a title (Sun Beams). Always set Type, because the default is Streaks.
- S, **adopt**.

### H3. Compositor 5.2 release notes
- https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.2/compositor.md : developer docs
- 5.2. String To Image confirmed in `nodes/composite/nodes/node_composite_string_to_image.cc`.
- Adds String To Image, Object Info / Camera Info / Active Camera in the compositor, string and font sockets, animation playback in the interactive compositor, Film Grain and 3D to Screen Space assets.
- Gives: add-on. Compositor-only lower-thirds and watermarks; 2D flares pinned to the text's screen position (3D to Screen Space).
- M, **note**: 5.2 only, and a second text path must not compete with the text mesh.

### H4. Compositor 5.0 release notes (bundled assets)
- https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.0/compositor.md : developer docs
- 5.0+. Convolve confirmed (`node_composite_convolve.cc`); the assets themselves are not in the sparse clone.
- Ships Vignette, Chromatic Aberration, Sensor Noise, Sepia, Split Toning, Unsharp Mask assets, a new Fog Glow and a Kernel glare.
- Gives: a "film finish" toggle built from Blender's own assets. Appending them by script is unverified.
- S, **adopt** (vignette and chromatic aberration first).

### H5. EEVEE limitations
- https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/eevee/limitations/limitations.rst : manual
- Current main; the dev and 5.1 manual pages say the same (snippet).
- Lights: one colour, no light node trees, no area Spread. Volumes: single scattering, camera rays only, no volume shadows on solid objects. Refraction: one event.
- Gives: the rule list for presets. Gobo and projector presets are Cycles only. Glass tubes look different per engine.
- S, **adopt** as constraints (UI should grey out or warn).

### H6. EEVEE 4.2 release notes
- https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/4.2/eevee.md : developer docs
- 4.2+.
- Raytraced Transmission replaces screen-space refraction; virtual shadow maps; world volumes are no longer limited by a clipping distance, so they can fully block sun lights and the world background. DoF was rewritten.
- Gives: stages. Do not ship fog as a world volume; ship a bounded volume box.
- S, **adopt**. 5.2 adds camera-ray visibility for EEVEE lights (https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.2/eevee.md), so hiding a card light from the camera works in both engines on 5.2.

### H7. Light linking and shadow linking
- https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/lights/light_linking.rst : manual
- `receiver_collection` / `blocker_collection` confirmed in `makesrna/intern/rna_object.cc`. EEVEE has had it since 4.3 (H14, forum statement).
- A light lights only the objects in its collection. Emissive meshes link in Cycles only.
- Gives: light rigs. A rim or glint light that hits the letters and not the floor or backdrop.
- S, **adopt** (after the instance test above).

### H8. View transforms
- https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/color_management/displays_views.rst : manual
- New scenes default to AgX (`blenkernel/intern/scene.cc`, line 246).
- AgX desaturates bright colours. Khronos PBR Neutral keeps base colours close to their sRGB input. Standard applies no tone mapping.
- Gives: add-on. A "brand colours exact" switch. Without it, a user's hex colour does not come out as typed, and saturated neon turns pale.
- S, **adopt**: the cheapest high-value item in this bucket.

### H9. Greyscalegorilla Light Kit Pro user guide
- https://help.greyscalegorilla.com/en/articles/14896645-light-kit-pro-user-guide : product documentation (Cinema 4D)
- Not Blender.
- One studio object with Global Scale, Intensity, Temperature and Tint; per light separate "cast light" and "visible in reflections" strengths, Solo, place-from-light view; parametric cyc (S curve, C curve, dome); preset browser with "Save Studio" and thumbnail.
- Gives: the parameter model for ET Studio: global controls first, fixtures swappable, cyc as part of the rig.
- M, **adapt**.

### H10. Element 3D lighting presets
- https://video-copilot.gitbook.io/element/render-settings/lighting : product documentation (After Effects)
- Not Blender.
- 12 lighting presets, each with only brightness and XYZ rotation; they replace or add to custom lights.
- Gives: Easy Mode. Two sliders per preset (intensity, rotation) are enough, and animating rotation is the light sweep.
- S, **adopt**.

### H11. studio-render-presets
- https://github.com/mrfrlendly/studio-render-presets : GitHub, GPL-3.0-or-later (ideas only)
- Version not checked.
- Seven setups; light power solved from a target irradiance, so power scales with rig radius squared; exposure matched between setups against an 18 % grey sphere.
- Gives: light rigs. `rigs.py` has fixed watts (400/120/300) and the rig has fixed distances, so very small or large text is mis-exposed. Scale distance by text size and power by distance squared.
- S, **adapt** (own implementation).

### H12. claude-cinematic-lighting
- https://github.com/cbevss/claude-cinematic-lighting : GitHub, MIT
- Claims Blender 4.5 to 5.2 (snippet); not run.
- Nine rigs as JSON (three-point, low key, rim and kicker, volumetric shafts), key-to-fill ratio, stops-based power, light linking. Advises a shallow haze box, a fine gobo and a side-back source to avoid grey fog.
- Gives: rig presets as data files, and "key:fill ratio" as one user-facing slider instead of two watt fields.
- M, **adapt**.

### H13. turntable-studio
- https://github.com/BuruCebe/turntable-studio : GitHub, MIT
- 4.2+ (README).
- Bounding-sphere framing for any aspect ratio, linear orbit where frame N+1 equals frame 1, lights that orbit with the camera, one removable collection, MP4 with PNG fallback.
- Gives: camera rig. A seamless "loop" preset and a "lights follow camera" toggle.
- S, **adopt** (own code is about the same size).

### H14. Full-colour textured lights in EEVEE
- https://blenderartists.org/t/full-color-textured-lights-in-eevee-free-asset-and-tutorial/1653548 : forum thread
- 4.3+ per the author; the download needs 5.0+. Asset licence not stated.
- Three planes with one colour channel each, one light per channel, shadow linking so they do not block each other.
- Gives: the EEVEE route to gobos is cast shadows from a mask card. A one-colour version (one card, one light) covers window blinds, leaves and stripes. Spot lights have to be small for sharp edges.
- S for one colour, **adapt**; RGB version **note**.

### H15. StudioSnap
- https://blenderartists.org/t/addon-studiosnap-one-click-studio-lighting-camera-framing-batch-thumbnails-4-2-5-x/1652941 : forum thread, paid add-on, no licence stated
- 4.2 to 5.x.
- "Build Studio": curved backdrop, lights, camera framed on the silhouette; presets White, Dark, Warm, Pastel, Transparent PNG; rig turns with the camera so the backdrop stays behind; "Remove Studio" restores.
- Gives: Easy Mode UX: one button, five mood names, clean removal, render settings restored after batch.
- M, **adapt** (idea only). `Camera.camera_fit_coords`, already used in `fit_camera`, gives the framing.

### H16. Curve modifier
- https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/modeling/modifiers/deform/curve.rst : manual
- `deform_axis` POS_X and others in `makesrna/intern/rna_modifier.cc`.
- Bends along X by position in global space; past the curve ends it continues along the end direction; tilt and radius of the curve act on the mesh.
- Gives: a zero-code ring preset, but it depends on object origins and is awkward to drive from one panel.
- S, **note**: prefer GN (H17).

### H17. Character spacing on a curve
- https://blenderartists.org/t/string-instance-along-curve-how-to-maintain-spacing-of-characters/1465393 : forum thread (snippet)
- Old, but the nodes exist: Sample Curve (`node_geo_curve_sample.cc`: Factor/Length, Position, Tangent, Normal).
- Keep letter spacing by sampling the curve at accumulated lengths, not by resampling evenly.
- Gives: text mesh and animation engine. Own design: (a) rigid mode, each letter instance placed at length = its pivot X and rotated to the tangent; (b) bend mode, after Realize, each point's X becomes curve length, Y the offset along the normal, Z stays up. Bend needs edge segments along X, which the own outline and caps must provide. A length offset input gives a looping ticker.
- M, **adopt**.

### H18. Poly Haven licence
- https://polyhaven.com/license : asset repository, CC0 (snippet)
- Any version (HDRI files).
- All assets are CC0.
- Gives: stages. One or two small studio HDRIs could ship in the extension for chrome text; size budget needs a check. Alternative with no files: a procedural gradient world plus card lights.
- S, **adopt** one 1k or 2k studio HDRI, or **note** if the zip must stay small.

### H19. EEVEE depth of field
- https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/eevee/render_settings/depth_of_field.rst : manual
- `use_dof`, `focus_object`, `focus_distance`, `aperture_fstop`, `aperture_blades` in `rna_camera.cc`; `bokeh_*`, `use_bokeh_jittered` in `rna_scene.cc`.
- Max Size limits the post blur; Jitter Camera is accurate but multiplies samples; preview only in camera view.
- Gives: camera presets. Rack focus = keyframed focus Empty travelling along the word; f-stop must scale with text size (my inference, test it).
- S, **adopt**.

### H20. Glow and transparent film
- https://projects.blender.org/blender/blender/issues/81390 and https://blenderartists.org/t/glare-is-lost-in-exported-png-cycles-despite-these-composite-nodes/1452427 : bug tracker and forum (snippets; related report #81199)
- Older versions; current behaviour unverified.
- Glow outside the letters has alpha 0 and is lost or wrong in PNG.
- Gives: render preset "transparent overlay". Add the Glare output's brightness into alpha (Set Alpha) before output, or write glow as a separate EXR/PNG pass. Test in 5.2.
- S, **adopt**: overlay PNG sequences are a main use of a title tool.

### H21. Cycles sampling and denoising
- https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/cycles/render_settings/sampling.rst : manual
- Current main.
- Adaptive noise threshold, OpenImageDenoise with Albedo (+ Normal) passes, Animated Seed recommended for animation.
- Gives: render presets Draft / Final. Sample counts are my proposal, not from the manual: EEVEE 32 / 64, Cycles 64 / 256 with threshold 0.05 / 0.01.
- S, **adopt**.

### H22. Material Lighting Nodes (EEVEE, in development)
- https://code.blender.org/2026/12/material-lighting-nodes-eevee/ : developer blog (fetch refused, snippet only)
- Not in 5.2: no such node in `nodes/shader/nodes/`.
- Materials loop over lights and shade each one themselves.
- Gives: later per-light stylised type materials.
- **note**, revisit at 5.3 or later (target version unverified).

### H23. Cyclorama geometry
- https://normalmap.ai/learn/textured-background-pbr-guide/ : written guide on a vendor site (snippet, low authority)
- Version independent.
- Floor to wall bend of about 1 m with 16 segments, smooth shading; a larger radius gives a softer light falloff.
- Gives: ET Backdrop in GN: a profile curve (floor, arc, wall) swept or extruded to width; inputs width, depth, height, radius, sized from the text bounds.
- S, **adopt**.

## Patterns in this bucket

1. **One studio object, few global controls.** Size, intensity, temperature and rotation come before per-light values (H9, H10, H12, H15).
2. **Everything scales from the subject.** Distance, power and framing come from the bounds (H11, H12, H13, H15).
3. **Reflections make glossy type, not illumination.** Card lights and environment rotation, separated from cast light (H9, H10, H18, and guide 1.10).
4. **Engine differences must be designed in.** Gobos, fog, glass and linking behave differently in EEVEE and Cycles (H5, H6, H7, H14).
5. **The finish lives outside GN and changed in 5.0.** Compositor, view transform and alpha are scripted scene settings (H1, H2, H4, H8, H20).
6. **A preset is removable.** One collection, restore on remove, remember render settings (H13, H15, H11).

## The guide, checked

| Section | Verdict | Evidence |
|---|---|---|
| 1.8 Circular text | Incomplete | Curve modifier part is right (H16). The Remesh step would destroy Easy Text's clean bevel and UV band. EEVEE glass needs Raytraced Transmission and models one refraction event, so a solidified closed cylinder (two walls) will not match Cycles (H5, H6). Animating the text's X offset scrolls the words; rotating the parent only spins the set. |
| 1.10 Trailer title | Incomplete, one part risky | Lens, sweep and Fog Glow are sound. A world volume now has no clipping limit and can block the world background and sun lights (H6); use a bounded box. Missing: 5.x compositor setup (H1), view transform (H8). |
| 3.1 Megastructures | Note only | A destructive hand workflow (apply modifiers, Edit Mode), with an external heightmap whose licence is open. Not a preset. The same world-volume caveat applies. |
| 4.5 Grids and hex tiles | Partly wrong | The wire grid is fine. Triangulate then Dual Mesh on a square Grid gives skewed, not regular, hexagons with ragged borders (geometric reasoning, not run). Shift every other row by half a cell and scale the row spacing by 0.866 first. |
| 7.3 Gobos | Right, slightly outdated | Light nodes are Cycles only (H5). "Click Use Nodes" is obsolete: `use_nodes` is deprecated and all lights use nodes (`makesrna/intern/rna_light.cc`). EEVEE route: mask cards casting shadows (H14). |

## Ideas the guide does not have

1. "Exact brand colours" switch: view transform AgX / Khronos PBR Neutral / Standard (H8).
2. Transparent overlay preset that keeps the glow in alpha (H20).
3. Rig that sizes itself: distance from text bounds, watts by distance squared, exposure matched between moods (H11).
4. Light sweep as one animated "rig rotation" or "Key Angle" value, keyframed on the ET Light Rig modifier; no new objects (H10).
5. Reflection cards as area lights that are camera-invisible (5.2 EEVEE and Cycles) and linked to the text only (H6, H7).
6. Circular and path text in GN with rigid and bend modes plus a looping offset (H17).
7. ET Backdrop cyclorama sized from the text (H9, H23).
8. EEVEE gobos by mask cards: blinds, leaves, grid, stripes (H14).
9. Key-to-fill ratio as the single contrast slider (H12).
10. Finish toggles from bundled compositor assets: vignette, chromatic aberration, film grain (H3, H4).
11. Text-aware 2D flares via 3D to Screen Space (H3).
12. A GN camera-facing option (Active Camera plus Camera Info) so text or glow cards turn to the camera or keep a constant screen size (H3 lists these nodes; `node_geo_camera_info.cc`).
13. Turn on the viewport compositor when a preset is applied, so the glow is visible while editing: `space.shading.use_compositor` = DISABLED / CAMERA / ALWAYS (`rna_space.cc`).
14. Sun Beams glare as cheap "god rays" instead of volume fog (H2).

Camera move presets (lens values are starting points, not a standard):
- **Slow push-in**: 50 to 85 mm (guide 1.10), ease in/out, DoF on.
- **Pull-out reveal**: the reverse of the push-in.
- **Orbit**: exists (35 mm default); add 50 mm and a seamless 360 degree loop (H13).
- **Dolly zoom**: distance and lens keyed together, so the text keeps its size and the backdrop shifts (snippet source: https://raw.githubusercontent.com/kevinbadi/blender-skills/main/slow-zoom/SKILL.md, 35 to 65 mm while moving in, no licence stated).
- **Parallax**: small sideways truck with shifted framing (`shift_x`), needs depth layers (fits the planned Levels).
- **Rack focus**: focus Empty from letter to letter (H19).

## Duplicates

- Guide 1.10: Fog Glow (H2), focal length and DoF (H19), area light sweep (H10), dust volume (H6).
- Guide 1.8: Curve modifier (H16).
- Guide 7.3: Cycles-only light nodes (H5); gobo placement (H12).
- Already in the repository: three-point rig and camera orbit (H13, H12).
- H9 and H15 overlap on "studio with backdrop and presets"; H11 and H13 on turntables.

## Sources that refused or were thin

- 403 on docs.blender.org, developer.blender.org, code.blender.org, superhivemarket.com (docs page), jsabbott.artstation.com.
- dev.epicgames.com (Text3D) returned an empty page. No usable Unreal light-rig or title-camera documentation found, so Unreal is not covered beyond rail cameras (snippet).
- Thin: written tutorials on light sweeps, circular text in GN, rack focus, procedural cyclorama; Cinema 4D glint workflow.
- Not checked: Cycles add-on source (not in the sparse clone), grid and hex recipes in Blender, any live render.

## All URLs in this report

https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.0/migration/compositor_migration.md
https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/compositing/types/filter/glare.rst
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.2/compositor.md
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.0/compositor.md
https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/eevee/limitations/limitations.rst
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/4.2/eevee.md
https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.2/eevee.md
https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/lights/light_linking.rst
https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/color_management/displays_views.rst
https://help.greyscalegorilla.com/en/articles/14896645-light-kit-pro-user-guide
https://video-copilot.gitbook.io/element/render-settings/lighting
https://github.com/mrfrlendly/studio-render-presets
https://github.com/cbevss/claude-cinematic-lighting
https://github.com/BuruCebe/turntable-studio
https://blenderartists.org/t/full-color-textured-lights-in-eevee-free-asset-and-tutorial/1653548
https://blenderartists.org/t/addon-studiosnap-one-click-studio-lighting-camera-framing-batch-thumbnails-4-2-5-x/1652941
https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/modeling/modifiers/deform/curve.rst
https://blenderartists.org/t/string-instance-along-curve-how-to-maintain-spacing-of-characters/1465393
https://polyhaven.com/license
https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/eevee/render_settings/depth_of_field.rst
https://projects.blender.org/blender/blender/issues/81390
https://blenderartists.org/t/glare-is-lost-in-exported-png-cycles-despite-these-composite-nodes/1452427
https://projects.blender.org/blender/blender-manual/raw/branch/main/manual/render/cycles/render_settings/sampling.rst
https://code.blender.org/2026/12/material-lighting-nodes-eevee/
https://normalmap.ai/learn/textured-background-pbr-guide/
https://raw.githubusercontent.com/kevinbadi/blender-skills/main/slow-zoom/SKILL.md

## Studio presets ranked

Effort: S a day, M a week, L a release.

| # | Preset | What it sets | Lives in | Effort |
|---|---|---|---|---|
| 1 | Colour mode: Cinematic / Brand exact | `view_settings.view_transform` (AgX, Khronos PBR Neutral, Standard) | render settings | S |
| 2 | Studio Soft (default) | self-scaling three-point rig, gradient world, cyclorama | object + world | M |
| 3 | Transparent overlay | `film_transparent`, PNG RGBA sequence, glow added to alpha | render settings + compositor | S |
| 4 | Neon Night | dark world, weak rim, Glare Bloom, viewport compositor on | world + compositor | S |
| 5 | Trailer Gold | low key, warm temperature, animated sweep, 50 to 85 mm push-in, DoF, Fog Glow, vignette | object + compositor | M |
| 6 | Chrome Cards | 2 or 3 area cards (camera-invisible, linked to text), rotating; optional CC0 studio HDRI | object + world | M |
| 7 | Camera moves set | push-in, pull-out, orbit, loop, dolly zoom, parallax, rack focus; one lens field, one duration | object (camera) | M |
| 8 | Render quality Draft / Final | EEVEE samples and raytracing; Cycles samples, noise threshold, denoise, animated seed | render settings | S |
| 9 | Retro Grid | GN wire grid floor with emission, gradient sky world, Bloom | object + world + compositor | M |
| 10 | Reflective floor | glossy floor with roughness slider (EEVEE raytracing on), black world | object + render settings | S |
| 11 | Ring / Path text | GN rigid or bend on a circle or curve, looping offset; optional glass tube with a warning in EEVEE | object (text mesh) | M |
| 12 | Haze and shafts | bounded volume box, side-back spot, mask card for stripes; volumetric settings | object + render settings | M |
| 13 | Gobo Projector (Cycles only) | light node tree with procedural texture on a spot | object (light data) | S |
| 14 | Hex stage | GN hex tiles (corrected lattice) with noise or proximity lift | object | M |

Suggested order: 1, 3, 4 and 8 (small, visible at once), then 2 with the self-scaling rig, then 7 and 5.
