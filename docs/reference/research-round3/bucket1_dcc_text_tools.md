# Bucket 1: 3D text tools built into DCC and realtime apps (web research, 2026-12-29)

"n/v" = not verified from a fetched page. Nothing below was run.

Evidence marks: **[page]** = the page was fetched (answers were condensed by the fetch tool, so check exact labels
against the URL before relying on them); **[search]** = only a search-result excerpt was seen, weaker evidence.
Prices and licences were generally not on the pages read, so they are n/v unless stated.

1. Cinema 4D MoText + MoGraph (Maxon) - https://help.maxon.net/c4d/en-us/Content/html/OMOGRAPH_TEXT-ID_OBJECTPROPERTIES.html
   - Provides:
     - Geometry [page]: Depth, Subdivision, Font, Align, Height, Horizontal/Vertical Spacing, Kerning; on-viewport "3D handles" for per-letter kerning/tracking, horizontal/vertical scale, baseline shift, with reset selected/all; spline interpolation modes (Off, Natural, Uniform, Adaptive, Subdivided).
     - Caps and bevel [page, S22 manual: https://help.maxon.net/c4d/s22/us/html/OMOGRAPH_TEXT-ID_CAPSANDBEVELS.html]: start/end caps separately; cap meshing Triangles, Quads, N-gon, Delaunay (density), Regular Grid (size, quad dominant); "avoid self intersections"; "bevel outside" (letter keeps its size, contour grows out); separate start/end bevel; shapes Round, Curve, Step, Solid; size, extended height, shape depth (negative = inward), segments 1-100; save/load bevel presets plus built-in ones; automatic selections for caps and bevels for texturing.
     - Animation [search]: effector tabs for All, Lines, Words, Letters, each level with its own pivot; effectors (Plain, Random, Step, Delay and others) with Fields falloffs (https://help.maxon.net/c4d/en-us/Content/html/7439.html).
     - Shader indexing [page]: All / Line / Word letter index.
     - Text on path: n/v. Lighting: scene lights, nothing text-specific confirmed.
   - Works: procedural object; extrudes its text splines internally; letters act as MoGraph clones. Effectors set the values, fields decide which letters and how strongly, so motion comes from moving a field or keyframing strength.
   - UI: object manager + attribute tabs + viewport handles; bevel presets in the Content Browser.
   - Price/licence: commercial subscription; price n/v.
   - For Easy Text: the separation "what changes (effector) x where/how much (falloff) x which unit (letter/word/line)"; a spatial falloff object the user drags through the text; a bevel preset library; "bevel outward" switch; a level-dependent random index for materials.

2. Maya Type tool (Autodesk) - https://help.autodesk.com/cloudhelp/2025/ENU/Maya-Basics/files/GUID-92112B70-161B-4D89-A1E5-BC3D58274EFB.htm
   - Provides [page]:
     - Layout: font, style, writing-system filter, alignment, size, tracking, kerning scale, leading scale, space-width scale, manipulator for single characters/words/lines.
     - Geometry: curve resolution, collinear and distance point filters, delete caps, curves from type; "deformable type" retriangulation (max edge divisions/length, refine and reduce thresholds, max triangles); extrusion distance, offset (optionally as fraction of shortest edge), divisions, editable extrusion profile graph with up to 12 saved custom profiles; bevel outer/inner, back bevel or mirrored front, profile graph, distance, offset, divisions.
     - Materials: separate shaders for caps, bevels and extrusion, or one shader.
     - Animation: Translate/Rotate/Scale keyed once and applied per character, word or line; per-unit pivot placed on the unit bounding box; Delay Frames, Reverse Order, Randomize Delay, seed; Connect to MASH; Add Dynamics.
     - Generator: text that changes per frame (frame number, scene time, random characters by set, animated text table, Python), decimals, scramble percent.
     - Text on path and animation presets: none listed.
   - Works: procedural node chain (type node plus typeExtrude node, https://help.autodesk.com/cloudhelp/2023/ENU/Maya-Modeling/files/GUID-EB7159EB-2174-4B99-A146-3C990439B18F.htm [search]); one mesh split into units for animation.
   - UI: tabbed Attribute Editor (Text, Generator, Geometry, Texturing, Animation).
   - Price/licence: commercial subscription; price n/v.
   - For Easy Text: "one keyed transform + delay + order" is a very small and powerful animation model; counter/timer/scramble text generators; editable side-wall profile (not only bevel); deformable remesh option for bending; self-intersection-safe offset as a fraction.

3. 3ds Max TextPlus (Autodesk) - https://help.autodesk.com/cloudhelp/2021/ENU/3DSMax-MAXScript/files/GUID-09B39BE2-1752-4715-BD00-6B623DA75F9E.htm
   - Provides [page, MAXScript reference]:
     - Extrude amount and segments; bevel on/off, depth, width, steps, "push" (scales the profile: 1 as drawn, 0 straight, -1 inverted), optimize straight segments, profile curve.
     - Caps per end: Cap, No Cap, Bevel Cap, Bevel No Cap; cap type Morph or Grid; outline offset (grow/shrink).
     - Material IDs for start cap, start bevel, side, end bevel, end cap.
     - Layout: point or region text, size, tracking, leading, H/V scale, 7 alignment/justify modes, working plane.
     - Per-character arrays: kerning, baseline, X scale, Y scale.
     - Animation presets split by characters, words, lines or paragraphs; many properties animatable. Preset names n/v.
   - Works: one parametric shape object that generates its own geometry; glyph meshes readable per character.
   - UI: Modify panel rollouts plus a bevel profile editor and an animation preset list (UI layout n/v).
   - Price/licence: commercial subscription; price n/v.
   - For Easy Text: a single "bevel push" slider that reshapes any profile; five material slots by surface zone; region (box) text with full justification.

4. Houdini Font SOP and text workflow (SideFX) - https://www.sidefx.com/docs/houdini/nodes/sop/font.html
   - Provides [page, only the first part of a very long page read]: primitive type, system or file fonts, horizontal/vertical alignment with descender option, origin, rotate, scale XY, size, tracking XY (letters and lines), oblique angle, level of detail, automatic kerning, hole faces; optional primitive attributes `textsymbol` (code point) and `textindex` (position in string). Text accepts expressions. Depth and bevel come from separate extrude nodes; their parameters n/v.
   - Works: fully procedural node graph; per-letter logic reads `textindex` (for example to offset or randomize per glyph, forum [search]: https://www.sidefx.com/forum/post/379502).
   - UI: node network + parameter pane.
   - Price/licence: commercial with free learning edition; details n/v.
   - For Easy Text: expose per-letter attributes (index, code point, word, line, normalized position) as outputs so users can drive their own effects; "oblique" slider.

5. MOPs / MOPs+ (toadstorm, third-party for Houdini) - https://github.com/toadstorm/MOPS
   - Provides [search, incl. https://www.cgchannel.com/2018/06/download-free-houdini-motion-graphics-toolset-mops]: motion-graphics building blocks for Houdini; MOPs+ (paid) adds features such as volume falloffs. Detailed list of modifiers, falloffs and text-specific tools n/v.
   - Works: native Houdini nodes usable together with ordinary ones; exact data model n/v.
   - UI: nodes.
   - Price/licence: base free and open source (LGPL); MOPs+ commercial, price n/v [search].
   - For Easy Text: ship effect modifiers and falloffs as small composable node groups that stack.

6. Unreal Engine Text 3D (Epic) - https://dev.epicgames.com/documentation/unreal-engine/3d-text-actor-in-unreal-engine
   - Provides [page]: extrude; bevel amount, type Linear or Half Circle with segment count; materials Front, Bevel, Extrude, Back; TTF/OTF font asset; horizontal (left/center/right) and vertical (top line/top/bottom/center) alignment; max width/height with proportional scaling to fit; kerning, line spacing, word spacing. Per-character transform: separate Location, Rotation, Scale enables, start and end states, Progress 0-100, Order (normal, from center, to center, reverse), Range = overlap between neighbouring letters.
   - Works: real-time generated mesh with per-letter transforms; Progress keyed in Sequencer. The Python API describes the Character Transform component as replaced by a newer layout transform effect in current versions [search: https://dev.epicgames.com/documentation/en-us/unreal-engine/python-api/class/Text3DCharacterTransform]; newer 5.x feature set n/v. Plugin described as experimental in the older material [search].
   - UI: actor Details panel.
   - Price/licence: Unreal licence terms n/v.
   - For Easy Text: the best minimal animation control set: Progress + Order + Overlap + from/to transform; "fit into max width/height" for templates and titles.

7. Fusion / DaVinci Resolve Text3D (Blackmagic Design) - https://jayaretv.com/fusion/text-3d-node (third-party node reference)
   - Provides [page]:
     - Extrusion depth, bevel depth, bevel width, smoothing angle, front/back bevel toggles, custom extrusion profile with subdivisions.
     - Font, size, tracking, line spacing, anchors and justification, writing direction, Write On; font kerning or manual kerning, force monospaced.
     - Layout: Point, Frame, Circle, Path, with position on path and fit characters.
     - Transforms per character, word or line (spacing, pivot, rotation, shear, size).
     - Shading with separate bevel material, specular, image texture inputs.
     - Text modifiers: Follower, Text Scramble, Text Timer, Time Code, Character Level Styling.
   - Works: node in a compositing graph. Follower (shown for Text+ [search: https://forum.blackmagicdesign.com/viewtopic.php?p=319500 and manual mirror at steakunderwater.com]) offsets an animation per character with Order (left to right, right to left, inside out, random, manual curve) and delay either between characters or between first and last (fixed total length). Follower behaviour on Text3D itself n/v.
   - UI: inspector tabs (Text, Layout, Transform, Shading).
   - Price/licence: Resolve free and Studio editions; details n/v.
   - For Easy Text: two delay modes (per letter vs. fixed total duration); circle/frame/path layouts; Write On; timer and timecode text.

8. Apple Motion 3D text (Apple) - https://help.apple.com/motion/mac/5.4/en.lproj/motn71d5a5e0.html
   - Provides:
     - [page] Depth, Depth Direction (backward, forward, centered), Weight (thicker/thinner glyphs), separate Front Edge and Back Edge style menus with size (width and depth separable), Inside Corners style. Edge style names beyond Square n/v.
     - [page https://help.apple.com/motion/mac/5.3/en.lproj/motnb0278e80.html] preset 3D styles (font + depth + texture), material library (substances, paint, finish, distress layers), different materials per facet (front, back, side, edge), preset lighting styles, environment reflection toggle.
     - [search https://support.apple.com/guide/motion/motn1607df2b/mac] Sequence Text behavior: sequence position, scale, rotation, opacity, tracking, baseline, slant, character offset, face/outline/glow/shadow/3D parameters over character, word, line or whole text; range, direction, speed curve (constant, ease in/out, accelerate, decelerate), spread (soft overlap); many prebuilt Text Sequence presets.
   - Works: layer-based; behaviors are procedural, no keyframes required.
   - UI: Text Inspector + HUD + Library with visual presets (gallery look n/v).
   - Price/licence: paid Mac app; price n/v.
   - For Easy Text: the richest "style preset" concept found: layered materials (substance, paint, finish, distress), a few one-click lighting styles, one-click full looks; Weight and Inside Corners controls; spread + speed curve.

9. After Effects native 3D text and text animators (Adobe) - https://helpx.adobe.com/after-effects/using/extruding-text-shapes.html
   - Provides [all search excerpts; Adobe pages refused fetching]:
     - Extrusion depth; bevel style None, Angular, Concave, Convex; bevel depth; separate "hole bevel depth" (percent) for counters; needs the Advanced 3D or Cinema 4D renderer.
     - Animators plus selectors: Range (start/end keyframed), Wiggly (random per character), Expression (`selectorValue * textIndex/textTotal`); several animators and selectors stack (https://helpx.adobe.com/after-effects/using/animating-text.html).
     - Per-character 3D, animator property list, selector shapes, preset browser: n/v.
   - Works: procedural per-character weights (0-100 %) multiply animator offsets.
   - UI: timeline property tree; Geometry Options group.
   - Price/licence: subscription; price n/v.
   - For Easy Text: the selector vocabulary (range with offset, wiggle, expression); stacking several animators; smaller bevel on holes to stop counters closing up.

10. Modo Text tool (Foundry) - https://learn.foundry.com/modo/content/help/pages/modeling/create_geometry/text.html
    - Provides [search]: system fonts; native editable "text" polygon; split into one polygon per character or word (useful with scatter/curve generators); option to show as polygons or Bezier outline; optional UVs. Extrude and bevel are ordinary modeling tools that end text editability.
    - Works: destructive after modeling; not a procedural 3D type system.
    - UI: tool with properties panel.
    - Price/licence: n/v.
    - For Easy Text: a counter-example; keeping text editable after all geometry and effects is a real advantage worth advertising.

11. Unity: TextMeshPro and third-party 3D text assets - https://docs.unity3d.com/Packages/com.unity.textmeshpro@4.0/manual/index.html
    - Provides:
      - TextMeshPro [page]: character/word/line/paragraph spacing, kerning, justification, 30+ rich-text tags, multiple fonts, sprites, custom styles, shaders; now part of uGUI. No extruded geometry stated (n/v).
      - Third-party [search]: Modular 3D Text (3D UI system, typewriter effect, any material, https://assetstore.unity.com/packages/package/247241); FlyingText3D (TrueType to 3D meshes at runtime, inline tags including depth and z-position, justification, https://discussions.unity.com/t/flyingtext3d-real-dynamic-3d-text-from-truetype-fonts/478498); 3D Text Pro (one object per character, https://assetstore.unity.com/packages/tools/utilities/3d-text-pro-361300). Bevel and animation details n/v.
    - Works: runtime mesh generation; exact structure n/v.
    - UI: Inspector components.
    - Price/licence: Modular 3D Text about USD 30, 3D Text Pro about USD 20 [search].
    - For Easy Text: inline markup tags (per-word size, color, depth, offset) would give rich styling from a single string.

12. Autodesk Flame / Smoke 3D Text (extra hit) - https://help.autodesk.com/cloudhelp/2025/ENU/Flame-Action/files/Action-3D-Text/GUID-8BE36E4A-C3EC-4AC2-8FD2-D3082E932823.html
    - Provides [search]: depth and depth mode, bevel profile curves and parametric bevel (angle), adaptive extrusion sampling, per-character axis offsets for animation.
    - Works / UI: compositing menu tabs; details n/v.
    - Price/licence: n/v.
    - For Easy Text: offer both a parametric bevel (width, angle) and a drawn profile.

Not confirmed: **Nuke** 3D text. Searches returned only the 2D Text node (per-character "animation layers",
https://learn.foundry.com/NUKE/content/reference_guide/draw_nodes/text.html [search]); extruded 3D text in Nuke is n/v.

## Patterns across the bucket

- Baseline geometry: font, size, tracking, kerning, line spacing, alignment, depth with segments, bevel (amount, shape, segments), front and back caps.
- Baseline materials: separate slots for front, bevel, side and back (Maya, 3ds Max, Unreal, Motion; Fusion at least for the bevel).
- Common quality options: several bevel shapes plus an editable profile (C4D, Maya, 3ds Max, Fusion, Flame), separate front/back bevel, control of cap meshing and self-intersection.
- Animation vocabulary: unit (character / word / line), transform or property from-to, order (forward, reverse, center out, edges in, random, curve), delay or stagger, overlap/range/spread, progress or selector range, easing, seed.
- Two animation architectures: simple "progress + stagger" (Maya, Unreal, Fusion Follower, Motion Sequence) and stackable "effector/animator x selector/falloff" (C4D, After Effects, MOPs). The first suits presets, the second power users; one engine can serve both.
- Rare but praised or distinctive: spatial falloff objects (C4D), wiggle and expression selectors (After Effects), layered distress materials and lighting styles (Motion), counter/scramble/timer generators (Maya, Fusion), bevel "push"/"outside"/hole-bevel controls (3ds Max, C4D, After Effects), glyph weight and inside-corner style (Motion), dynamics per letter (Maya MASH).
- Layout extras beyond the baseline: path and circle text, box/region text, fit-to-width, per-character manual adjustments.
- Presets are weaker than expected in most DCCs (mostly bevel profiles); Apple Motion is the clearest example of full one-click looks and animation presets, so a preset gallery is a chance to stand out.
