# Bucket 3: 2D outline offset for "Levels" (research, 2026-12-28)

Tags: [run] tested here in bpy 5.2.0 / 5.3.1; [web] page or search seen; [mem] from memory, verify before use.

## Native Blender 5.2 / 5.3 facts [run]
- No GN curve-offset node, no `bpy.ops.curve.offset` (no curve operator with offset/outline/inset). 5.3.1 adds none.
- Available: Fill Curve (with Fill Rule), Fillet Curve, Mesh Bevel, Mesh to SDF Grid -> SDF Grid Offset -> Grid to Mesh.
- `Offset Point in Curve` / `Offset Corner in Face` are index lookups, not geometric offsets.
- `bpy.ops.mesh.inset` is edit-mode only; Extrude Mesh + Scale Elements is not an offset.

## Test [run] (8 glyphs "AOBg&W8", default font, Linux)
- pyclipper: 17 contours, 872 points; offset -0.04..+0.08 in under 4 ms; output stays a few hundred points.
- SDF (closed solid, mesh object): voxel 0.01 = 0.5-0.6 s, 72k-120k faces; voxel 0.005 = 3.4-4.4 s, 274k-462k faces.
- Gotcha: Grid to Mesh `Threshold` defaults to 0.1; must be 0.0 or the result is empty.

## 10 hits

### 1. pyclipper (Clipper 6) - https://pypi.org/project/pyclipper/
- Licence: MIT wrapper; bundled Clipper is BSL-1.0 [web].
- 1.4.0, cp313 wheels Windows x64/x86, Linux x64/aarch64, macOS universal2 [web]; runs in bpy 5.2 [run].
- Round/miter/square joins, holes by orientation, cleans self-intersections, merges/splits contours. Integer coords (scale 1e6), polylines only.
- Reuse: wheel in extension; evaluate glyph curves -> polylines -> even-odd union -> offset per level -> write curves with level attribute.
- Risk: Clipper 6 is the legacy line.

### 2. pyclipr (Clipper2) - https://pypi.org/project/pyclipr/ ; core https://github.com/AngusJohnson/Clipper2
- Licence: BSL-1.0 [web].
- 0.1.8, cp313 wheels only macOS arm64 and Windows x64 (no Linux, no Intel mac) [web].
- Clipper2: miter/square/bevel/round joins, double precision input, faster and more robust than Clipper 6.
- Reuse: later swap-in behind the same function, or build our own wheels.
- Risk: incomplete platform coverage, small wrapper project.

### 3. Shapely 2.2 (GEOS) - https://pypi.org/project/shapely/
- Licence: BSD-3-Clause; wheels bundle GEOS (LGPL-2.1) [web/mem].
- cp313 wheels all platforms [web]; needs NumPy (ships with Blender).
- `buffer()` round/mitre/bevel, holes handled, valid topology, float; `make_valid`.
- Reuse: alternative engine; convenient polygon-with-holes model and containment tests.
- Risk: large wheel, LGPL component.

### 4. skia-pathops - https://pypi.org/project/skia-pathops/
- Licence: BSD-3-Clause [web].
- 0.9.2, abi3 (cp310+) wheels all platforms [web].
- Boolean ops and overlap removal directly on Bezier paths (keeps curves). Has Path.stroke() [run]; offset by d = stroke width 2d, then union (outset) or difference (inset) with the fill.
- Reuse: clean overlapping variable-font outlines before offsetting; optional curve-preserving offset.
- Risk: stroke-based offset can leave small artefacts, less direct than Clipper.

### 5. GN SDF offset - https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/volume/operations/sdf_grid_offset.html
- Licence: Blender GPL (built-in; nothing to ship). 5.0+, verified 5.2 and 5.3 [run].
- Live, never self-intersects, holes handled. Always round joins on convex growth; offsets in 3D, so front edges get rounded too; voxel-limited corners; dense mesh; no miter; UVs/face groups lost.
- Reuse: live preview or "soft/inflated" level style: Fill Curve -> Extrude -> Merge -> SDF -> Offset (Threshold 0) -> Grid to Mesh.
- Risk: quality and poly count unfit for crisp broadcast edges.

### 6. Blender built-ins: Font "Offset" and Curve Tools "Offset Curve"/"Outline" - https://extensions.blender.org/add-ons/curve-tools/ [URL mem]
- Licence: GPL. Font `offset` property exists in 5.2/5.3 [run]; Curve Tools was bundled, now an extension [mem].
- Both move points along normals with no self-intersection cleanup [mem]; counters close up and corners loop on larger offsets.
- Reuse: none for Levels; font offset only for tiny weight changes.
- Risk: broken fills.

### 7. bpypolyskel / polyskel (straight skeleton) - https://github.com/prochitecture/bpypolyskel
- Licence: GPL-3.0 [web LICENSE]; upstream Botffy/polyskel LGPL-3.0 [web]. shapely-polyskel also on PyPI.
- Pure Python, uses mathutils; holes supported; no release on PyPI, vendor it.
- True mitered inset with ridge topology: ideal for chisel/roof profiles. Inward only; degeneracies on dense curve-sampled outlines; authors report 99.99% success on building footprints (not glyphs).
- Reuse: later "Chisel" profile per level, not the offset engine.
- Risk: robustness on many nearly-collinear points; pure-Python speed.

### 8. CavalierContours - https://github.com/jbuckmccready/cavalier_contours
- Licence: MIT OR Apache-2.0 [web crates.io]. Rust (C++ predecessor); no PyPI wheel.
- Offsets polylines WITH arcs, so round joins stay exact arcs; islands supported.
- Reuse: would need our own binding/wheels for every platform.
- Risk: build and maintenance cost.

### 9. CGAL via compas_cgal - https://pypi.org/project/compas_cgal/
- Licence: LGPL-3.0-only package [web]; CGAL skeleton/offset packages are GPL-3+ [mem].
- 0.11.0, cp312-abi3 wheels Windows x64, Linux x64, macOS [web]; depends on COMPAS stack.
- Exact straight-skeleton offsets with holes.
- Reuse: reference/oracle for testing only.
- Risk: heavy dependency tree.

### 10. Chen & McMains, "Polygon Offsetting by Computing Winding Numbers" - https://mcmains.me.berkeley.edu/pubs/DAC05OffsetPolygon.pdf
- Licence: published paper (copyright ASME; algorithm free to implement, patent status not checked).
- Raw offset curve, then keep positive-winding regions; multiple polygons with holes; O((n+k) log n). Rust ports: https://docs.rs/crate/offset-polygon
- Reuse: GN-friendly idea: offset points along miter normals in nodes, then let Fill Curve's fill rule discard invalid loops.
- Risk: Fill Curve has Even-Odd / Non-Zero, not "positive winding", so inverted loops may survive [inf]; worth a 1-hour spike.

## UX patterns to copy (not counted)
- Element 3D: 1-5 bevel copies, each with Z offset, profile, material - https://video-copilot.gitbook.io/element2/extruding-3d-text-and-mask-shapes/bevel-options [web]. This is the "Levels" UI.
- Cinema 4D caps offset; Illustrator Offset Path (join: miter/round/bevel + miter limit) [web/mem].
- FontForge "Expand Stroke" (GPL) is the type-design equivalent [mem].

## Recommendation
- Offset engine: pyclipper, baked by the add-on into level curves (et_level attribute); GN keeps doing fill, depth, profile, material live on those curves.
- Sliders for offset amount re-run the bake from an operator/property update (milliseconds); not keyframe-live in the modifier.
- Inset caveat: thin strokes vanish or split (expected); clamp per level and report it.
- Ship per-platform wheels in blender_manifest.toml; keep the engine behind one function so Clipper2 can replace it.

## Verdict
1. Baked add-on route (recommended): pyclipper offset -> curves -> existing GN stages; crisp joins, clean fills, all platforms.
2. Live GN only: SDF offset works [run] but is dense and round-only; keep as optional "soft" style or preview.
3. No native 5.2/5.3 curve offset exists; do not hand-build one in nodes unless the winding spike (hit 10) proves clean.
