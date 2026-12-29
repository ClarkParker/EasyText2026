# Bucket 3: Blender add-ons and node assets for text (web research, 2026-12-29)

"n/v" = not verified from a fetched page. Nothing below was run in Blender.

Source quality: superhivemarket.com, extensions.blender.org and docs.blender.org answered HTTP 403 to page fetches.
Facts from those sites come from web-search result text only and are marked **[snippet]**. Prices, ratings and sales
change; check the page before relying on them. Vendor claims are untested.

**Naming warning:** a paid add-on called **"Easy Text"** is already listed on Superhive (entry 2), and an older
"Easy Text Animation" also exists. Decide on the product name before any public release.

1. Blender Text object, the baseline (Blender Foundation) - https://docs.blender.org/manual/en/4.4/modeling/texts/properties.html
   - Provides: offset, extrude, bevel depth and resolution, custom bevel object, taper object, text on curve (manual points to the Curve modifier), text boxes with overflow modes, bold/italic/underline/small caps per character selection [snippet]. Per-character material slots: n/v in this research.
   - Works: native font curve. No built-in per-letter animation presets (n/v as a negative claim).
   - UI: Object Data properties panels.
   - Price/licence/versions: free, part of Blender (GPL).
   - Popularity: n/v.
   - For Easy Text: the known weak points are bevel/offset artifacts with overlapping glyphs (https://developer.blender.org/T36176 [snippet]). "Bevel that survives any font" is what a tool must add on top of the baseline.

2. Easy Text (author n/v) - https://superhivemarket.com/products/easytext
   - Provides: faster text workflows, editable letter splitting for kinetic typography, interpolation/easing presets, Typewriter and Scramble on editable Text objects, text-to-mesh with optional source preservation [snippet].
   - Works: add-on on Blender Text objects; split letters stay editable. Internals n/v.
   - UI: n/v.
   - Price/licence/versions: USD 15, GPL, version 1.0.13, Blender 4.2 to 5.2 [snippet].
   - Popularity: n/v.
   - For Easy Text: "keep the source when converting" is a good default. Same name: see warning above.

3. Text Effects (IK3D) - https://superhivemarket.com/products/ik-text-effects ; dev log https://ik3d.fr/text-fx-dev-log/
   - Provides: per-letter location/rotation/scale/visibility channels with delay ("offset") and randomize, custom interpolation curves, radial propagation, text on curve, scramble, cursor effect, subtitle sequences with batch baking, preset save/load (including font and curves), font replacement, copy-look between texts [snippet + dev log].
   - Works: Python add-on with live cached preview and bake; parallel computation; v5 is described as a rewrite with a Rust engine (vendor claim) [snippet]. After baking the animation can no longer be edited [snippet].
   - UI: sidebar/panel with presets (5 shipped); draw-path guide in the viewport.
   - Price/licence/versions: USD 35; Blender 3.0 to 5.1; on the market since 2.8 (dev log). Licence n/v.
   - Popularity: 700+ sales, about 4/5 from 22-24 ratings [snippet].
   - For Easy Text: the closest thing to a category leader. Borrow the channel model (channel + delay + random + easing) and user-saved presets. Avoid what reviewers report: render crashes unless baked or "Lock Interface" is on, the add-on disabling itself, install folder-name trouble, weak centre alignment [snippet: /ratings and /docs]. A node-only result that renders without Python avoids the first two by design (untested).

4. Super Text (johnnymograph) - https://superhivemarket.com/products/super-text ; https://johnnymograph.gumroad.com/l/Super-Text
   - Provides: Geometry Nodes text animation with stagger and radial (from centre) options; text on curve removed in V2 and restored in V4; latest listed V5 (January 2024) [snippet]. Free "Lite" version.
   - Works: Geometry Nodes setup, no keyframes per letter needed (n/v).
   - UI: node group inputs (n/v).
   - Price/licence/versions: price n/v; Lite free or USD 1; updates free [snippet]. Blender versions and licence n/v.
   - Popularity: n/v.
   - For Easy Text: a free lite tier as a funnel; a feature removed and re-added shows that text on curve is wanted and hard to keep stable.

5. Motion Flow, formerly Motion Animate (author n/v) - https://superhivemarket.com/products/motion-flow
   - Provides: 20 nodes, 40 animated text presets, 55 usage examples, a text style node; keyframe-free procedural animation [snippet].
   - Works: Geometry Nodes toolkit.
   - UI: presets dragged from the Asset Browser into the viewport.
   - Price/licence/versions: old Motion Animate listing USD 45; Blender 4.5+ [snippet]. Licence n/v.
   - Popularity: n/v.
   - For Easy Text: Asset Browser drag-and-drop with preview thumbnails is a zero-add-on preset gallery that fits a node-only .blend. Ship example files per feature.

6. Node + VSE Titles / Node Titles (author n/v) - https://superhivemarket.com/products/node-vse-titles-animated-text-blender-geometry-nodes-python
   - Provides: 27 Geometry Nodes title animations, plus VSE integration [snippet].
   - Works: Geometry Nodes and Python.
   - UI: assets in the Asset Browser.
   - Price/licence/versions: USD 14.99-29.99; versions and licence n/v [snippet].
   - Popularity: 20+ sales, 1 rating [snippet].
   - For Easy Text: finished "title" presets (lower third, intro) as a second layer above the single-parameter controls.

7. Animated Node Text Library (author n/v) - https://superhivemarket.com/products/nodetext-library
   - Provides: six node setups: per-letter animation, LED effect, random letters, Matrix effect (plus extra layer), numeric counter [snippet].
   - Works: Geometry Nodes.
   - UI: node setups; details n/v.
   - Price/licence/versions: n/v.
   - Popularity: n/v.
   - For Easy Text: number counter and random-letter/decode effects are cheap, popular extras.

8. Type Animator Pro (Layerform / Novacrat storefronts; exact author n/v) - https://superhivemarket.com/products/type-animator-pro--text-animator-addon
   - Provides: 11 effects (typewriter with optional cursor, pop-in, wave distortion, particle aura, camera zoom), font size and character/word/line spacing, alignment, extrude, bevel depth/resolution, camera helpers including isometric, cleanup/reset button [snippet].
   - Works: Python add-on; some effects keep an editable Text object [snippet]. Internals n/v.
   - UI: panel with effect list (n/v).
   - Price/licence/versions: USD 4; Blender 4.2 to 5.1 [snippet]. Licence n/v.
   - Popularity: no ratings shown [snippet].
   - For Easy Text: camera framing helper and a reset button are small features users understand at once.

9. MotionDeck 2 and Stack Motion Pro (authors n/v) - https://superhivemarket.com/products/motiondeckmotiongraphic ; https://superhivemarket.com/products/stack-motion-pro
   - Provides: MotionDeck: 21 entrance animations plus straight cut, timeline-based kinetic typography. Stack Motion: 8 animations (typewriter, bounce, hop, jump, scatter, sine, squash, handwritten build) [snippet].
   - Works: add-ons; internals n/v.
   - UI: MotionDeck has a timeline-style workflow (n/v in detail).
   - Price/licence/versions: price n/v; MotionDeck Blender 5.2 to 5.3 [snippet].
   - Popularity: n/v.
   - For Easy Text: separate "in", "hold" and "out" presets and a sequencing view are what editors expect (idea inferred, not verified in these products).

10. Font Selector (samytichadou / tonton) - https://github.com/samytichadou/FontSelector_blender_addon ; https://extensions.blender.org/add-ons/font-selector/
    - Provides: applies fonts live to the selected 3D text or VSE strip, auto-detects OS font folders, external cache, favourites (exportable), family grouping, loads up to four styles, reveal file.
    - Works: Python; swaps the object's regular font slot.
    - UI: panels and popovers; a list, no typeface thumbnails.
    - Price/licence/versions: free on extensions.blender.org, GPL-3.0; version 3.2.2 (January 2026), Blender 5.x [snippet].
    - Popularity: 100 GitHub stars, 16 forks; 15 likes on the announcement post.
    - For Easy Text: users asked for typeface previews, arrow keys to step through fonts, a larger list and a more visible position (https://blenderartists.org/t/font-selector-extension-available-directly-inside-blender/1157745). Previous/next font buttons are cheap. The author says thumbnails are not simple in Python.

11. Text Helper (ACGGIT) - https://extensions.blender.org/add-ons/texthelper/
    - Provides: font management with favourites, recent/alphabetical/multi-weight filters, live preview, horizontal and vertical layout, multi-line input [snippet].
    - Works: Python extension.
    - UI: panel (n/v).
    - Price/licence/versions: free on extensions.blender.org; Blender 5.2 LTS and newer [snippet]. Licence n/v (the platform requires GPL-compatible, n/v here).
    - Popularity: n/v.
    - For Easy Text: direct 5.2 competitor for text input; multi-line field in the sidebar and vertical layout are worth having.

12. Font Handler (author n/v) - https://superhivemarket.com/products/font-handler-addon-animated-3d-text
    - Provides: control panel for extrude, bevel and curve resolution, one-click presets, four font slots, 21 text animations, camera moves, neon backgrounds [snippet].
    - Works: Python on Blender text objects (n/v).
    - UI: one all-in-one panel.
    - Price/licence/versions: price n/v; Blender 3.0 to 5.0 [snippet].
    - Popularity: n/v.
    - For Easy Text: nearest match to our "text + look + animation + scene in one panel" scope; one-click full-look presets (material, background, light) are the selling point.

13. Chizzle (Baraa_Khaled) - https://superhivemarket.com/products/chizzle ; https://blenderartists.org/t/the-text-beveling-solution-that-actually-works/1632236
    - Provides: non-destructive chiselled bevel and texturing for text and imported SVG; low resolution while editing, higher at render [snippet].
    - Works: Geometry Nodes (forum announcement, February 2026).
    - UI: Add menu entry ("Add > Chisel > Vector") [snippet]; rest n/v.
    - Price/licence/versions: USD 19, GPL, Blender 4.3 to 5.0 [snippet].
    - Popularity: about 40-70+ sales, 2-3 ratings, ~4/5 (snapshots disagree) [snippet]; 3 likes on the thread.
    - For Easy Text: separate viewport and render resolution; same engine for SVG logos. It markets itself on native bevel failing with many fonts.

14. Text Improver (jkstudio3) - https://www.blendernation.com/2024/04/02/text-improver-add-on-create-3d-text-with-pleasure/
    - Provides: Geometry Nodes 3D text with 20 text presets, materials, a simple animation node.
    - Works: Geometry Nodes.
    - UI: node group inputs.
    - Price/licence/versions: paid on Blender Market; amount and versions n/v.
    - Popularity: n/v.
    - For Easy Text: the reader complaints are a checklist: instructions hard to find, mixed languages in node labels, no easy font choice from the Group Input.

15. Text Remesher (author n/v), with QRemeshify as the general alternative - https://superhivemarket.com/products/text-remesher ; https://superhivemarket.com/products/qremeshify
    - Provides: one-step conversion of text geometry to clean quads [snippet, vendor claim].
    - Works: add-on on converted mesh; method n/v. QRemeshify is built on QuadWild [snippet].
    - UI: n/v.
    - Price/licence/versions: USD 5 (tiers up to 42), GPL, Blender 3.6 to 5.2; QRemeshify USD 7 [snippet].
    - Popularity: n/v.
    - For Easy Text: clean topology is a separate paid need (subdivision, deformation, 3D print). At least document a clean export path.

16. Animation Nodes (Jacques Lucke) and Sverchok (nortikin) - https://github.com/JacquesLucke/animation_nodes ; https://github.com/nortikin/sverchok
    - Provides: node-based motion graphics (AN) and parametric modelling (Sverchok). Text-specific nodes: n/v from the fetched pages.
    - Works: Python node trees with their own editors; need the add-on installed.
    - UI: custom node editor.
    - Price/licence/versions: free; Sverchok GPL-3.0, supports 3.6, 4.5, 5.1; AN licence and supported versions n/v.
    - Popularity: AN 2.4k stars, Sverchok 2.6k stars.
    - For Easy Text: a general node system is not a text product; Geometry Nodes covers this ground natively.

17. Open-source typewriter add-ons - https://github.com/doakey3/blender-typewriter-addon ; https://github.com/ZachRodgers/blender-typewriter ; https://github.com/onagbonoga/BlenderTypeFX
    - Provides: reveal by keyframed character start/count with random mode (doakey3) [snippet]; one "Visible Characters" slider, multi-line, cursor (ZachRodgers); typing from input box or text file, start frame and speed (BlenderTypeFX).
    - Works: Python on font objects; ZachRodgers and doakey3 are keyframable; BlenderTypeFX creates an empty per animation to move the texts.
    - UI: Object Data panel (ZachRodgers); N-sidebar panel (BlenderTypeFX).
    - Price/licence/versions: free. doakey3 GPL-2.0, 2.8-era [snippet]; ZachRodgers no licence stated, Blender 4.x; BlenderTypeFX README says MIT, sidebar says GPL-3.0, developed on 3.5.
    - Popularity: BlenderTypeFX 6 stars; ZachRodgers 0.
    - For Easy Text: typewriter is a commodity; one slider plus cursor is the expected minimum. "Load from text file" is a nice input option.

18. Writing Animation (Shriinivas) - https://github.com/Shriinivas/writinganimation
    - Provides: handwriting-style drawing animation for Bezier curves and text, with stroke fonts.
    - Works: Python operator generating objects/animation from curves; curves with modifiers can drift out of sync (README).
    - UI: tab under Active Tool and Workspace settings.
    - Price/licence/versions: free, GPL-3.0, Blender 2.8x+.
    - Popularity: 76 stars, 14 forks.
    - For Easy Text: "write-on" along single-line strokes is a distinct effect that outline fonts cannot give.

19. QuickSigns (Marin-Brouwers) - https://extensions.blender.org/add-ons/quick-signs/
    - Provides: 3D text signs with Google Fonts; size, extrude, bevel [snippet].
    - Works: Python; needs internet and a user's Google Fonts API key.
    - UI: n/v.
    - Price/licence/versions: free on extensions.blender.org, Blender 4.2+ [snippet].
    - Popularity: n/v.
    - For Easy Text: online fonts are attractive, but an API key is friction.

## Patterns across the bucket

These are conclusions from the entries above, not a market census. "None" means "none found here".

- **Table stakes:** extrude, bevel depth, font choice, typewriter reveal, per-letter delay, a handful of one-click presets.
- **Two camps:** Python add-ons with bake (Text Effects, Type Animator, typewriters) and Geometry Nodes packs (Super Text, Motion Flow, Node Titles, Chizzle). The first are richer to control; the second are non-destructive.
- **Gap 1:** no hit combines robust bevel profiles, materials, per-letter animation, a plate and a light rig in one node-only file. Font Handler comes closest on scope; its internals are n/v.
- **Gap 2:** bevel quality across arbitrary fonts is still a live pain (Blender's own bug reports, Chizzle's pitch). Few animation tools address it.
- **Gap 3:** no verified visual font preview with the typeface rendered; Font Selector users asked for it.
- **Complaints:** render crashes and bake lock-in, add-on self-disabling and install trouble, poor alignment options, hard-to-find instructions, mixed-language labels, no font picker on node inputs.
- **UI of the established ones:** Text Effects (most ratings found) uses a panel with savable presets and a live preview; node packs use the Asset Browser with drag-and-drop. Thumbnail galleries inside a sidebar were not verified for any hit.
- **Price band:** USD 4 to 45; specialised tools mostly 5 to 20; the established animation tool 35. Free tiers or lite versions are common.
- **Evidence is thin:** except Text Effects (700+ sales), sales and rating counts are small or unavailable. YouTube view counts: none obtained (n/v).
