# Bucket 4: effect systems of professional text and motion tools (web research, 2027-01-01)

Scope: the system level (unit, selection or field, operator, stack, blending, presets, evaluation). Round 3 reports (`bucket1_dcc_text_tools.md`, `bucket2_mograph_text_plugins.md`, `bucket6_animation_vocabulary.md`) are not repeated; they are cited by item number as "R3-b1 #n", "R3-b2 #n", "R3-b6 #n" where a row needs them. Those items were not re-opened in this round.

Evidence marks: "fetched" = the page was opened with WebFetch in this round. "snippet" = only the search result was seen. Fetch results were condensed by a small model, so quoted strings are as returned and must be checked against the page before hard-coding. No date was shown on most vendor pages; those are marked "undated".

## Sources (opened)

### 1. Cinema 4D Fields (Maxon help, 2027 edition)
- URL: https://help.maxon.net/c4d/2027/en-us/Content/html/58091.html
- Date: undated (2027 help edition)
- Shows: Fields are stacked in a Field list on an Effector, Deformer or Vertex Map. Blend modes named are Add, Subtract, Multiply and Normal; Normal at 100 % removes earlier layers. Strength per layer; value trim 0-100 %. No performance statement.
- Quote: "the most important" (the page's own label for the blend modes; it does not list others).

### 2. Cinema 4D Cloner object (Maxon help 7439)
- URL: https://help.maxon.net/c4d/en-us/Content/html/7439.html
- Date: undated
- Shows: effectors attach to a Cloner through its Effector field and carry a Strength; Fields limit reach. The page does not say how several effectors combine or in what order they run. It warns about performance and gives a Swap Cloner/Matrix command that shows clones as cubes while editing.
- Quote: "very large number of highly subdivided clones" (asserts a slowdown, not measured here).

### 3. Unreal Engine: Motion Design cloners and effectors (Epic)
- URL: https://dev.epicgames.com/documentation/unreal-engine/motion-design-cloners-and-effectors-in-unreal-engine
- Date: undated (page labelled UE 5.9)
- Shows: a Cloner makes copies; effectors are separate actors linked through an Effectors array. Effector modes: Offset, Target, Noise Field, Push, Step. Shapes (Sphere, Plane, Box, Unbound, Radial, Torus) have an inner boundary (full effect) and an outer boundary (fade); an Easing property picks the curve. The page does not explain how several effectors combine numerically. Core features are described as powered by Niagara; GPU or per-instance evaluation is not stated.
- Quote: "The main requirement is that the clones must be within the effector's area of influence."

### 4. Cavalry Falloff node (Cavalry docs)
- URL: https://cavalry.studio/docs/nodes/utilities/falloff
- Date: undated (2026 copyright footer only)
- Shows: a Falloff outputs 1 at its centre, falling to 0 at the edges; its value multiplies the Strength of the Behaviours or Fields it is connected to. Shape types: Circle, Rectangle, Linear, Sweep, Shape. Probability turns the value into 1 or 0 with a Seed. Disabled, it outputs 1.
- Quote: "Falloffs can be used to isolate the strength of most Behaviours and Fields."

### 5. Cavalry Behaviours: common attributes (Cavalry docs)
- URL: https://cavalry.studio/docs/nodes/behaviours/common-attributes-behaviours/
- Date: undated
- Shows: a Behaviour has Strength, a Graph and a list of Falloffs; each Falloff has a visibility toggle and a Layer Mode. Modes: Normal (Add), Min, Max, Minus, Multiply, Screen, Overlay. The bottom Falloff must be Normal because there is nothing below it. Order matters.
- Quote: "Each layer adds to the result of the layers below it."

### 6. Cavalry Behaviour Mixer (Cavalry docs)
- URL: https://cavalry.studio/docs/nodes/behaviours/behaviour-mixer/
- Date: undated
- Shows: the Mixer combines several Behaviours, each as an index with Enabled, Strength and a blend mode. The same seven modes as item 5. Order matters because each index acts on the ones below. The Mixer does not accept Deformers.
- Quote: "Combine and control the effect of multiple Behaviours."

### 7. Cavalry Duplicator (Cavalry docs)
- URL: https://cavalry.studio/docs/nodes/shapes/duplicator/
- Date: undated (2026 copyright footer)
- Shows: the Duplicator copies Input Shapes (Shape Id, or Auto Id cycling the list) with a Distribution setting. Per copy: Position, Rotation, Scale, Visibility, Opacity; Shape Time Offset for stagger, suggested with a Stagger Behaviour. Skip Invisible Duplicates removes hidden copies' meshes. The transform of a parent Input Shape is ignored; children keep theirs.
- Quote: "the transform information of an Input Shape is ignored"

### 8. Cavalry Context (Cavalry docs, key concepts)
- URL: https://scenegroup.gitbook.io/cavalry/getting-started/key-concepts/context
- Date: undated
- Shows: a Duplicator gives each copy an index; a connected node is asked for its value once per copy, so a Random Behaviour gets a different seed per index. Indices pass on to downstream Duplicators; "Use Incoming Index" can be disabled. No statement on caching or cost.
- Quote: "the underlying concept to understand"

### 9. Houdini For-Each loops (SideFX docs, Houdini 22.0 header)
- URL: https://www.sidefx.com/docs/houdini/model/looping.html
- Date: undated (looping "since 15.0")
- Shows: a Block Begin extracts one piece per iteration; Block End merges results back. Without a piece attribute the loop runs per point or primitive. Merging collates points and primitives into contiguous ranges per piece, which can change the original order. Warnings: exponential growth when a loop creates geometry; groups are slow as piece definitions.
- Quote: "If no piece attribute exists, the block will loop over each point or primitive."

### 10. Houdini cooking basics (SideFX docs, 22.0)
- URL: https://www.sidefx.com/docs/houdini/basics/cooking.html
- Date: undated (Houdini 22.0 shown)
- Shows: changing a parameter makes Houdini re-evaluate the network. Update modes: Auto Update, On Mouse Up, Manual (Force Update). Performance Monitor records cook timings. The page does not describe dirty propagation or per-node caching.
- Quote: "re-evaluates the networks to compute the new outputs"

### 11. Houdini digital assets (SideFX docs, 22.0)
- URL: https://www.sidefx.com/docs/houdini/assets/index.html
- Date: undated (22.0)
- Shows: a digital asset turns a network into a reusable custom node with its own parameter interface. The page does not say whether the asset stores operators or only values, nor the file format. Its detail pages (parameter interface, installing) are separate and not opened.
- Quote: "reusable custom nodes called digital assets"

### 12. MOPs, Motion Operators for Houdini (GitHub README)
- URL: https://github.com/toadstorm/MOPS
- Date: undated (footer year only)
- Shows: a motion graphics toolkit that converts point attributes to packed-primitive intrinsics and back. Falloff nodes write one point attribute, `@mops_falloff`; Apply Attributes reads it, and a value of 0 means no effect. Core is LGPL-3.0; MOPs Plus is paid.
- Quote: "Motion OPerators for Houdini, a motion graphics toolkit."

### 13. After Effects: "Text Layers are Infuriatingly Slow. Still. In 2024." (Adobe community thread, 2024-11-15)
- URL: https://community.adobe.com/questions-529/text-layers-are-infuriatingly-slow-still-in-2024-58470
- Date: 2024-11-15 (reply 2024-11-20)
- Shows (user criticism): editing a text layer with animators is slow; the only reply asks for the version and font; no fix. Another thread in the same search names causes users found: faux bold or italic multiplying render time with keyframed animator opacity, duplicate font files, and 200+ layer projects. These are user reports (snippet for the other threads).
- Quote: "Text Layers are Infuriatingly Slow. Still. In 2024."

### 14. Cinema 4D "Cloner Speed" forum thread (Creative COW mirror, 2007)
- URL: https://creativecow.net/?p=867894
- Date: 2007-03-07 (reply 2007-03-08); old, cited for the mechanism only
- Shows (user reply): large object counts are slow; the Cloner is usually fast because it caches its results, but effectors such as the Texture Effector force recalculation every frame.
- Quote: "a large object count will always be slow in Cinema"

### 15. Apple Motion: 3D text controls (Motion 5.4 help)
- URL: https://help.apple.com/motion/mac/5.4/en.lproj/motn71d5a5e0.html
- Date: undated (Motion 5.4 path)
- Shows: Depth and Depth Direction (backward, forward, centred), Weight, Front and Back Edge styles with sizes, Inside Corners; the 3D switch turns these off and returns flat text. This is one operator with parameters. The Sequence Text page (support.apple.com/guide/motion/motn1607df2b/mac) returned only a table of contents and was not used.
- Quote: "Depth sets the thickness of the text."

## Snippet-only items (not counted as sources)

- After Effects selectors and animators: the helpx pages returned HTTP 403 (this round, and R3-b1 #9, R3-b6 #3). Search snippets only: Range, Wiggly and Expression selectors stack with several animators. Snippet only.
- Fusion Text+ Follower: the Blackmagic forum (https://forum.blackmagicdesign.com/viewtopic.php?p=319500) and a Fusion 18.6 manual mirror (https://www.steakunderwater.com/VFXPedia/__man/Fusion18-6/Fusion18_Manual_files/part990.htm) appeared as snippets. Snippet only. Follower applies to Text+; users report Text3D has no direct Follower workflow and a 2016 bug with character modifiers (forum snippet, old).
- Houdini TOPs cooking (https://www.sidefx.com/docs/houdini/tops/cooking.html): snippet only; describes dirty work items and Automatic cache mode. It is a TOPs page, not SOP dirty propagation.
- Cavalry review (https://superrendersfarm.com/article/cavalry-motion-design-review-2026): snippet only, a promotional-style review. It praises performance and ease of learning and says Cavalry is purely 2D. Its "Limitations" section was cut off.
- Unreal Motion Design Blueprint crash (https://forums.unrealengine.com/t/crash-trying-to-set-up-blue-print-with-motion-design-cloner-actor/2666730): snippet only; one user; a reply says the components are experimental with Blueprints.
- Cinema 4D cloner culling tutorial (Plain Effector on Visibility to cull clones outside the camera): snippet only from a search result, not opened.

## Patterns

P1. One unit index per text, computed once, read by every effect. Houdini For-Each iterates pieces (9); Cavalry passes an index per copy (8); Unreal's cloner gives each clone a place in the layout that effectors read (3). Round 3 gives the same set (R3-b6 #16).

P2. "What changes" is separate from "where and how much". Cinema 4D puts a Field list on an Effector (1, 2); Unreal puts a shape and ease on an effector (3); Cavalry puts Falloffs on a Behaviour (4, 5). In all three the effect is one operator and the spatial weight is its own object.

P3. Weights combine in an ordered layer stack with named modes. Cavalry lists seven modes, bottom-up, with order mattering (5, 6). Cinema 4D lists Add, Subtract, Multiply and Normal (1). Both names and math overlap, but the order rule is stated differently: the Cinema 4D page says order does not matter for Add or Multiply (search snippet of item 1; fetched summary agrees), while Cavalry states order matters in general (5, 6).

P4. Falloff is a normalised value (1 at centre, 0 at edge) plus one shape and one easing curve (4, 3). Unreal's inner and outer boundary is the same idea, with an easing menu (3). R3-b6 #6 and #1 give the formulas.

P5. Evaluation per copy with an index. Cavalry asks the connected node for each copy's value (8). Houdini runs the loop body per piece (9). Both keep the body the same and change only the index.

P6. Instance count is the cost. Maxon warns that many highly subdivided clones slow the viewport and offers a proxy swap (2); a 2007 forum reply says large object counts are slow and effectors force recalculation (14); Cavalry offers Skip Invisible Duplicates (7); Houdini warns that loops that create geometry grow fast (9).

P7. Ordering is a side effect of the system. Houdini's merge reorders points and primitives after a loop (9), and a user reports swapped point numbers (forum, snippet only). Any system that loops and merges must keep stable IDs.

P8. Reuse is a packaged network. Houdini turns a network into a reusable node with an interface (11). Round 3 gives the preset side: Apple built-in 3D styles and Maxon bevel presets (R3-b1 #2, #8). Whether these store operators or only values is not verified.

## Table: the parts of each system (question 1)

| Tool | Unit | Selection or field | Operator or effector | Stack and order | Blending of layers | Sources |
|---|---|---|---|---|---|---|
| After Effects text animators | letters, words, lines (selector "Based on") | Range, Wiggly, Expression selectors; several per animator | animator properties (offset, scale, rotation, opacity) | animators and selectors stack | weight multiplies the offsets (R3-b1 #9) | R3-b1 #9, R3-b6 #3 (snippet), 13 |
| Cinema 4D MoGraph | cloned letters, words, lines | Fields in a Field list, masks since R21 | Effectors with Strength (Plain, Random, Step, Delay ...) | several effectors on a cloner; combined order not stated | Add, Subtract, Multiply, Normal; trim 0-100 % | 1, 2, 14, R3-b2 #8 (snippet) |
| Houdini | point, primitive or piece | piece or group; falloff attribute (MOPs) | SOP nodes inside For-Each; MOPs modifiers | node chain; loop body per piece | none built in; MOPs multiplies by @mops_falloff | 9, 10, 11, 12 |
| Unreal Motion Design | clone | effector shape with inner and outer boundary; Easing | effector modes Offset, Target, Noise Field, Push, Step | several effectors per cloner; combination not stated | not stated | 3 |
| Cavalry | shape copy from Duplicator (index) | Falloff (7 shapes and Probability) | Behaviour with Strength | Falloffs stacked on a Behaviour, Behaviour Mixer | seven modes: Normal, Min, Max, Minus, Multiply, Screen, Overlay; order matters | 4, 5, 6, 7, 8 |
| Apple Motion | character, word, line | Sequence Text range, direction, speed curve (snippet) | per-unit parameters; 3D styles | behaviours stack (snippet) | not verified | R3-b1 #8, R3-b2 #9 (snippet), 15 |
| Fusion Text+ | character, word, line | Follower with Order (left to right, random, etc.) | animated parameter read by Follower; delay per character or total | Follower on the node; Text3D follows Text+ (forum) | not verified | R3-b1 #7 (round 3), snippet |

## Answers

1. Parts. Every system has the same five parts: a unit with an index and a total (letter, word, line, copy, piece); a weight that is 0-1 per unit (selector, Falloff, Field, boundary); an operator that changes a property; an ordered stack of layers; and a blend rule for the stack. Cinema 4D names the unit as clone and the weight as Field (1, 2). Cavalry names the unit as a Duplicator copy with an index and the weight as Falloff (7, 8, 4). Houdini names it as piece with an attribute (9). Unreal names it as clone with a boundary (3). Apple Motion and Fusion name character, word and line, as in round 3 (R3-b1 #7, #8). The table above gives the per-tool row.

2. One operator or composition. Single operators with parameters: a Cinema 4D Effector, an Unreal effector with one mode (3), a Cavalry Behaviour (5), Apple's Depth and Weight controls (15). Compositions: Cavalry's Behaviour Mixer is a composition of Behaviours (6); a Houdini For-Each is a composition of nodes inside a loop (9); a digital asset packages a composition as one node (11). Presets of stacked effects are the round-3 pattern (R3-b2 #4, #9); the sources here do not show whether the preset keeps the operators.

3. Selections and fields combine. Cinema 4D: Add, Subtract, Multiply, Normal, with Normal at 100 % cancelling layers below (1). Cavalry: Normal (Add), Min, Max, Minus, Multiply, Screen, Overlay, applied bottom-up (5, 6). Neither names "intersect" or "union". For falloffs in 0-1, Multiply and Min behave as intersection and Max as union (our inference from the stated math; not stated by either vendor). Order: Cinema 4D says order does not matter for Add or Multiply (1, snippet); Cavalry says order matters (5, 6). Disagreement is about scope, not sign: both pages describe the same kinds of mode, but only Cavalry states the order rule for every mode.

4. Presets. Vendor pages here do not describe how a preset is stored. Houdini packages a network with its parameter interface as a reusable node (11); the page does not say whether operators or only values are stored. Apple ships 3D styles and a material library (R3-b1 #8); Maxon stores bevel presets in the Content Browser (R3-b1 #1). Cavalry and Unreal preset storage: not verified. Unreal states "savable presets" for animators (R3-b2 #10, round 3).

5. Praise and criticism. After Effects: users criticise slow text layers with animators, faux styles and large layer counts; the 2024 thread has no fix (13, snippet for others). Cinema 4D: users report slowdown with many clones and subdivision (2, 14); the vendor offers a proxy swap (2). Cavalry: reviewers praise performance and ease of learning and call it purely 2D (snippet, promotional, so weaker). Unreal: a Blueprint crash with Motion Design cloners, called experimental by a reply (snippet). Houdini: the loop reorders points (9) and a user reports swapped numbers (snippet). Houdini and Cavalry criticism is thin in this round; no forum complaint was opened for Cavalry.

6. Evaluation speed. Cavalry evaluates a connected node once per copy with an index (8). Houdini recooks the network on change with three update modes (10) and, in a loop, per piece (9). Cinema 4D's Cloner caches results, and effectors that force per-frame work slow it (14, 2007 reply). Unreal's clones are Niagara particles (3); GPU or per-instance cost is not stated. After Effects: users cite 200+ layers and advise pre-rendering (snippet). The common method: compute the index and the weight once, then evaluate the operator per unit; avoid loops that create geometry.

## What this means for the tool

Each rule names its source numbers. "Must" = required for one combined system; "should" = strong default; "nice" = later.

1. must: Compute one index set per text (unit index, unit total, normalised position, line and word index) once, and let every effect read it (9, 8, R3-b6 #16).
2. must: Compute one weight per unit (0-1) once per falloff stack and let every effect multiply by it; the effect itself stays a single operator (4, 12, 5).
3. must: Use one fixed, named list of layer modes for stacks (Normal/Add, Min, Max, Minus, Multiply, Screen, Overlay) and display the order; the bottom layer must be Normal (5, 6).
4. must: Keep "what changes" (operator) separate from "where and how much" (falloff) as two objects in the UI (1, 3, 4).
5. must: Make the stagger one model with two modes: per-unit delay and total-duration stagger (R3-b1 #7; 9 for order). Keep the order mode as a separate choice from the delay mode.
6. must: Keep stable unit IDs after any reorder so that per-glyph settings survive a loop or merge (9).
7. should: Make the falloff shape and easing a small fixed set applied to one normalised distance, with the easing as a menu (4, 3, R3-b6 #6).
8. should: Show an instance-count limit and a proxy display mode (bounding boxes or cubes) while editing; skip hidden units entirely (2, 7).
9. should: Recompute a weight or index only when its inputs change; expose the update mode (auto, on release, manual) as Houdini does (10, 8).
10. should: Do not let a group or parent transform silently disappear: state in the UI what is ignored (7).
11. nice: Store a preset as a packaged recipe of the unit, stack and operators with a parameter interface, not only numbers (11; the operator question is not verified).
12. nice: Group presets by mood and use case (R3-b2 #9, R3-b2 #6), and show only the sliders a preset uses (R3-b2 #4).

Not verified: the Apple Motion Sequence Text page (table of contents only, 15 note); After Effects selector pages (403); Fusion Follower details beyond snippets; Cinema 4D and Unreal order of combination of several effectors; Unreal per-instance cost; Cavalry preset storage and Duplicator distribution types; Cavalry and Houdini user criticism beyond snippets; Blender-side performance (not in scope). Round-3 items are cited, not re-opened.
