# Bucket 5: Geometry Nodes evaluation, shared data and libraries (research round 7)

Scope: how Blender 5.x evaluates node trees, what can be computed once and carried through a tree, and open node-group libraries. Read under CLAUDE.md (English, Blender 5.3, source at tag `v5.3.1`, research method).

Version caveat: the manual pages used are the `blender-v5.2-release` branch (no 5.3 manual page was opened). Source code is read at tag `v5.3.1`. Release notes are read for 5.0, 5.2 and 5.3. Where a claim rests on 5.2 only, it says so.

Tools: WebSearch (to find) and WebFetch (to open). Several sites answered 403 or 404 (code.blender.org, developer.blender.org, docs.blender.org dev pages, extensions.blender.org, a GitHub PR archive). Those are listed as snippet only, not as sources.

## Sources (opened)

### 1. Blender 5.3 release notes, index
- URL: https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.3/index.md
- Date: 2026-11-10 (stated on the page)
- Shows: the release notes index only links to the Geometry Nodes page; the release date is taken from it.
- Quote: "Blender 5.3 was released on November 10, 2026." (shows)

### 2. Blender 5.3 Geometry Nodes changelog
- URL: https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.3/geometry_nodes.md
- Date: undated (page); release 2026-11-10 per source 1
- Shows: new nodes (Construct Curves, Combine List, Get Vector Component, Geometry Materials, volume grid nodes), Bake path templates, Realize Instances Preserve Normals option. The changelog has no entries on performance, evaluation, lazy evaluation, bundles or closures.
- Quote: none (paraphrase; fetch tool gave no verbatim line)

### 3. Blender 5.0 Geometry Nodes changelog
- URL: https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.0/geometry_nodes.md
- Date: undated (page); 5.0 release per source 1 series
- Shows: Combine, Separate and Join Bundle nodes; a Bundle socket type; a Closure Zone and Evaluate Closure node; UV Tangent Fast mode about 4x faster; no caching or instance changes listed.
- Quote: none (paraphrase)

### 4. Blender 5.2 Geometry Nodes changelog
- URL: https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.2/geometry_nodes.md
- Date: undated (page)
- Shows: a bundle can carry fields and closures across modifiers and objects; closures may call themselves, up to a recursion limit set in preferences; internal fields are deduplicated; Closure to List costs more time for large lists; no Bake or caching change.
- Quote: none (paraphrase)

### 5. Manual (5.2 branch): Simulation Zone
- URL: https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/simulation/simulation_zone.rst
- Date: undated (5.2 branch)
- Shows: the simulation recomputes only when the animation frame changes; nodes inside the zone are recomputed at every step; cache is filled during playback; baking to disk affects every simulation on the selected objects.
- Quote: none (paraphrase)

### 6. Manual (5.2 branch): Switch node
- URL: https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/utilities/switch.rst
- Date: undated (5.2 branch)
- Shows: for single values only the input passed through is evaluated; for fields the page warns that both inputs may be evaluated before the switch is applied.
- Quote: "both inputs may be evaluated before the switch is applied." (shows)

### 7. Manual (5.2 branch): Instances
- URL: https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/instances.rst
- Date: undated (5.2 branch)
- Shows: instances store a reference to shared geometry plus a transform; most nodes process each unique instanced geometry once; per-instance results need Realize Instances first.
- Quote: none (paraphrase)

### 8. Manual (5.2 branch): Geometry Nodes Performance
- URL: https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/performance.rst
- Date: undated (5.2 branch)
- Shows: run operations on instances before realizing; store a field used twice (for example with Capture Attribute); Boolean, proximity and raycast can be slow; Timings overlay (`show_timing`) finds slow nodes; baking caches expensive results for geometry that does not change every frame.
- Quote: "Instances reduce memory usage and improve evaluation speed." (shows)

### 9. Manual (5.2 branch): Inspection (node timings)
- URL: https://projects.blender.org/blender/blender-manual/raw/branch/blender-v5.2-release/manual/modeling/geometry_nodes/inspection.rst
- Date: undated (5.2 branch)
- Shows: node timings are the time of the last evaluation of the node group; they are approximations and can include copying or deleting geometry; field nodes have no time of their own and add it to the connected data-flow nodes.
- Quote: none (paraphrase)

### 10. Blender source v5.3.1: geometry_nodes_lazy_function.cc
- URL: https://github.com/blender/blender/blob/v5.3.1/source/blender/nodes/intern/geometry_nodes_lazy_function.cc
- Date: undated (tag v5.3.1)
- Shows: the tree is converted to "a lazy-function for every node"; a node's function runs when its outputs are requested and waits for inputs. The excerpt did not show the Switch node, so Switch laziness at 5.3.1 is not confirmed in source.
- Quote: "a lazy-function for every node" (shows)

### 11. Blender source v5.3.1: node_geo_bake.cc
- URL: https://github.com/blender/blender/blob/v5.3.1/source/blender/nodes/geometry/nodes/node_geo_bake.cc
- Date: undated (tag v5.3.1)
- Shows: with the store behaviour the node stores its inputs as the current state per evaluation; reads give the cached state or interpolate between frames; bakes inside loops or closures skip caching; a cache check looks up the modifier's cache by bake ID.
- Quote: none (paraphrase)

### 12. Blender source v5.3.1: node_geo_attribute_capture.cc
- URL: https://github.com/blender/blender/blob/v5.3.1/source/blender/nodes/geometry/nodes/node_geo_attribute_capture.cc
- Date: undated (tag v5.3.1)
- Shows: the node evaluates the connected fields and stores the results as anonymous attributes on the geometry, and also outputs them as sockets; evaluation runs per component (mesh, point cloud, curve, Grease Pencil); it removes stale anonymous attributes after each capture. No cost comment in the code.
- Quote: "Changing of the anonymous attributes may require removing attributes that are no longer needed." (shows, code comment)

### 13. Blender source v5.3.1: node_geo_store_named_attribute.cc
- URL: https://github.com/blender/blender/blob/v5.3.1/source/blender/nodes/geometry/nodes/node_geo_store_named_attribute.cc
- Date: undated (tag v5.3.1)
- Shows: the geometry is moved into the node and modified in place, then passed on, not rebuilt (shared data may still be copied when written); early exit for empty, restricted or anonymous names; no performance comment.
- Quote: none (paraphrase)

### 14. Blender source v5.3.1: source/blender/nodes/geometry/nodes directory
- URL: https://github.com/blender/blender/tree/v5.3.1/source/blender/nodes/geometry/nodes
- Date: undated (tag v5.3.1)
- Shows: files node_geo_closure.cc, node_geo_evaluate_closure.cc, node_geo_combine_bundle.cc, node_geo_get_geometry_bundle.cc, node_geo_bake.cc, node_geo_attribute_capture.cc exist; no file named for lazy functions in this directory; the listing was cut before the Switch and Realize files.
- Quote: none

### 15. NodeKit (add-on)
- URL: https://github.com/andrewcrom/NodeKit
- Date: undated (no release date on page)
- Shows: a Blender add-on that exports Geometry Nodes trees to JSON and imports them back; no math or fields library; GPL-3.0 by badge; targets Blender 4.3 or later by badge.
- Quote: none (paraphrase)

### 16. T3D GN Presets
- URL: https://github.com/Tams3d/T3D-GN-Presets
- Date: undated (page lists v1.6.0, no date)
- Shows: node groups for deformers, fields, UV and utilities, including Matrix nodes, Stretch, Is Vector Coplanar and Easing nodes; GPL-3.0; targets Blender 4.4 and above; updates recommended via Blender Extensions.
- Quote: none (paraphrase)

### 17. Geometry Script (Python API for node trees)
- URL: https://github.com/carson-katri/geometry-script
- Date: undated (no date on page)
- Shows: a Python scripting API that builds Geometry Nodes trees in code, also for shaders and compositor; GPL-3.0; requires Blender 5.2 or newer, installers listed for 5.2, 5.3 and 5.4.
- Quote: "A scripting API for Blender's Geometry Nodes." (shows)

### 18. geonodes (Python module)
- URL: https://github.com/AICodeDev/geonodes
- Date: undated
- Shows: a Python package that writes Geometry Nodes setups from scripts; standard math functions and boolean logic; no field utilities named; licence not stated on the page; Blender version not stated.
- Quote: "Create Blender geometry nodes with python script." (shows)

### 19. NodeForge (blenderartists post)
- URL: https://blenderartists.org/t/addon-nodeforge-v0-50-0-open-source/1653143.md
- Date: 2026-09-18 (post date, per fetch)
- Shows: a free add-on with a Python-like language that compiles to Geometry Nodes; a separate free math package extends available math operations; no field functions named; licence and target Blender version not stated in the post.
- Quote: none (paraphrase)

## Snippet only (seen in search results, not opened)
- Bundles and Closures blog, code.blender.org/2025/08/bundles-and-closures/ (opening returned 403). Search snippet: bundles are described as a way to pass many values with one link; closures can be evaluated in multiple places with ambiguous context.
- Realize Instances is multi-threaded, per 3.1 release notes (snippet only; Blender 3.1 is old).
- Node timings commit, projects.blender.org archive (403). Snippet: times shown in ms above each node; group totals include inner nodes.
- Evaluator commit b084b57 in the blender-archive (403). Snippet: new evaluator runs nodes in parallel and supports lazy evaluation; lazy inputs only for Switch at the time.
- PR #105696 (snippet): Switch implemented directly as a lazy function.
- Math Formula add-on (extensions.blender.org, 403): a math expression node add-on by WannesMalfait; licence not checked.
- Blueish Asset-a (superhivemarket.com, snippet): free node library, 185 Geometry Nodes groups, on GitHub; not opened.
- Geo Nodes Library (blendermarket.com, snippet): paid, not open source.
- Extended Math Toolkit (superhivemarket.com, snippet): paid, not open source.

## Patterns
1. Process unique geometry, not copies: instances are processed once per unique geometry; realize late. Sources 7, 8 (and 2 for Realize Instances options).
2. Store a reused field once: Capture Attribute stores the field as an anonymous attribute and is the manual's suggested fix for a field used twice. Sources 8, 12, 4 (fields deduplicated internally in 5.2).
3. Switch only skips work for single values; for fields both sides may run. Sources 6 (and PR snippet).
4. Evaluation is demand-driven per node: a node's function runs only when its outputs are requested. Sources 10, 9 (field timing attributed to connected nodes).
5. Simulation and bake cache per frame; a changed frame recomputes the simulation; static results go into a bake. Sources 5, 8, 11.
6. Bundles and closures carry many values as one; recursion is limited, and Closure to List is costly. Sources 3, 4, 2 (5.3 adds no bundle changes).
7. Measure with node timings, which are approximate and do not cover field-only nodes directly. Sources 9, 8.
8. Math and easing exist as node-group packs and as Python generators, all GPL; none was checked for speed. Sources 16, 17, 18, 19, 15 (NodeKit is not a math library).

## Answers
1. Once or again: the sources do not say whether a field wired into two nodes is computed once (manual 8 says re-computing the same field "wastes computation", paraphrase; the fix named is Capture Attribute). Fields are deduplicated internally from 5.2 (source 4). Same node group used twice with equal inputs: not found. A geometry output read by two consumers: not found. Capture Attribute stores anonymous attributes per component and removes stale ones (source 12); Store Named Attribute modifies the set in place (source 13). Cost of either: not found (no cost figures in any opened source).
2. Lazy evaluation: Switch for single values skips the unused input; for fields both inputs may be evaluated (source 6). Per-node lazy evaluation is the evaluator design (source 10); the excerpt did not confirm Switch at 5.3.1. Menu Switch and Index Switch: not found. Work that is forced without need: field-only nodes have no own timing and fall into connected nodes (source 9); bake inside loops or closures skips caching (source 11).
3. Group node overhead and inlining: not found. Repeat and For Each Element per-iteration cost: not found.
4. Bundles and closures: Combine, Separate and Join Bundle and Closure Zone and Evaluate Closure exist since 5.0 (source 3). 5.2 lets a bundle carry fields and closures across modifiers and objects, and allows recursion up to a configurable limit (source 4). Closure to List is costly for large lists (source 4). 5.3 changelog lists no change to them (source 2). Named attributes on the geometry: source 12, 13. Attributes on instances: an operation gives the same result for every instance of one geometry unless realized (source 7).
5. Caching: the simulation recomputes when the frame changes and caches during playback (source 5). Bake stores per frame and reads cached states (source 11). Bake in 5.3 adds path templates (source 2). Keep static parts in a bake (source 8). Animated input in the bake: not found.
6. Slow nodes: Boolean on dense meshes and proximity and raycast are named as costly (source 8). Cheaper routes: instances before realize (source 7, 8). Realize Instances multi-threaded: snippet only, 3.1 notes. Fill Curve, Merge by Distance, String to Curves, Curve to Mesh, Subdivision Surface: not found in opened sources. Multithreading: evaluator parallel per snippet only (commit in archive, 403).
7. Measurement: the Timings overlay (`show_timing`) shows the last evaluation, as approximations (sources 8, 9). Modifier execution time in Python: not found. Other profilers: not found.
8. Libraries: T3D GN Presets (16, GPL-3.0, 4.4+) has matrix, easing and field utilities; geometry-script (17, GPL-3.0, 5.2+) is a code API, not a node library; geonodes (18) and NodeForge (19) are code generators with licence unclear. NodeKit (15) is not a math library. Whether any can replace hand-built math: not verified (none was run or timed here).

## What this means for the tool
1. must: Run glyph-local steps before the text is realized, so repeated letters are processed once (sources 7, 8). Keep UV and per-letter indexed steps after realize.
2. must: Do not rely on a field Switch to skip an expensive branch; gate expensive branches with single-value inputs or separate modifiers (source 6).
3. must: Store a field used in several consumers once with Capture Attribute and measure before and after (sources 8, 12).
4. must: Bake or otherwise cache the frame-invariant part of the text (outline, fill, solid) so that a per-letter animation recomputes only the animated part (sources 5, 8, 11).
5. must: Record Timings overlay numbers before and after each change; the numbers are approximate (source 9).
6. should: Carry shared settings (animation settings, style) as one bundle wire rather than many links (sources 3, 4).
7. should: Avoid Closure to List inside per-frame evaluation (source 4).
8. should: Keep Boolean, proximity and raycast inputs small (source 8).
9. nice: Test whether a GPL math pack (source 16) covers easing or matrix helpers before writing more; verify its licence and version first (not verified).

Not verified: the Switch laziness at 5.3.1 (source 10 excerpt cut); Menu Switch, Index Switch, group overhead, Repeat and For Each costs; cost of Capture and Store; Fill Curve, Merge by Distance and String to Curves cost; Python profiling; devtalk posts (not reached); the closure limits text from the 5.2 bundles blog (403).
