# Blender Technical Recreation Guide (Geometry Nodes, Shading, VFX & Motion Graphics)

> **Usage & Compatibility Notes:**
>
> * Every workflow below is structured as a reproducible technical blueprint with exact node names, socket connections, modes, and Blender shortcuts.
> * **Version Compatibility (Blender 3.x vs. 4.x / 5.x):** Where node names changed across versions, both are noted (e.g., `Transfer Attribute` $\rightarrow$ `Sample Index`, `Align Euler to Vector` $\rightarrow$ `Align Rotation to Vector`, `Bake Sound to F-Curves` $\rightarrow$ `Sound to Samples`, `Principled BSDF` `Sheen` $\rightarrow$ `Sheen Weight`).
> * **Duplicate links removed:** `OfHgxVN-2iA`, `Cm2juuIXhM4`. **Unavailable/Private links:** `qllJONjCIZU`, `sjb6gQImdpE`.

---

## Table of Contents

1. [Typography, Text & Logo Effects](#1-typography-text--logo-effects)
2. [Materials, Shaders & Surface Imperfections](#2-materials-shaders--surface-imperfections)
3. [Procedural Modeling, Environments & Volumes](#3-procedural-modeling-environments--volumes)
4. [Motion Graphics, Math & Looping Systems](#4-motion-graphics-math--looping-systems)
5. [Particles, Liquids, Bubbles & Crowds](#5-particles-liquids-bubbles--crowds)
6. [Destruction, Disintegration, Melting, Cloth & Physics](#6-destruction-disintegration-melting-cloth--physics)
7. [Audio Visualizers, Procedural Lighting & Lightning VFX](#7-audio-visualizers-procedural-lighting--lightning-vfx)
8. [Geometry Nodes Core Foundations & Compilations](#8-geometry-nodes-core-foundations--compilations)

---

## 1. Typography, Text & Logo Effects

### 1.1 Procedural Neon Sign Generator (Geometry Nodes)

**Source:** Johnny Matthews – *I Saw the Sign! Neon Sign Generator* (`https://www.youtube.com/watch?v=adBKU1IOztA`)\
**Architecture:** A single master text curve feeds three parallel modules (neon tubes, wall mounts, drooping wires) merged at the end via `Join Geometry`.

1. **Master Curve Preparation:**
   * Add a Geometry Nodes tree to a default `Cube` and cut the `Group Input` connection.
   * `String to Curves` (`String` exposed to `Group Input` for live modifier editing) $\rightarrow$ `Transform Geometry` (`Rotation X = 90°`) $\rightarrow$ `Realize Instances` (converts letter instances to editable splines).
   * `Set Spline Cyclic` (`Cyclic = Off`) to open closed letter loops (O, A, D) into tube ends.
   * `Resample Curve` (`Mode: Length`, `Length = 0.01 m`) to minimize the gap at the open ends.
   * `Set Position` (`Offset Y = -0.1 m` away from wall). Keep endpoints anchored to the wall: `Endpoint Selection` (`Start/End Size = 2`) $\rightarrow$ `Boolean Math (Not)` $\rightarrow$ `Set Position (Selection)`.
2. **Module A – Neon Tubes & Dark End Caps:**
   * Branch from Master Curve $\rightarrow$ `Capture Attribute` (`Domain: Point`, `Data Type: Boolean`). Connect a **second** `Endpoint Selection` (`Start/End Size = 5`) into `Value`.
   * `Curve to Mesh` (`Profile Curve` = `Curve Circle`, `Radius = 0.015 m`, `Fill Caps = On`).
   * `Set Material` (`Neon`: `Principled BSDF`, `Emission Strength = 15.0`) $\rightarrow$ second `Set Material` (`Ends`: dark gray, `Selection` = `Capture Attribute` output).
3. **Module B – Wall Mounting Stands:**
   * Model a simple clip + rod object (`Stand`). Place **Origin** at the clip center, rod along **+Y**, tube opening along **Z**. `Ctrl + A` $\rightarrow$ `Apply All Transforms`.
   * Branch from Master Curve $\rightarrow$ `Instance on Points` (`Instance` = `Object Info (Stand, Relative)`).
   * **Sparse Selection:** `Index` $\rightarrow$ `Math (Modulo, 500)` $\rightarrow$ `Compare (Integer, Equal, 0)`. Combine via `Boolean Math (And)` with `Endpoint Selection` $\rightarrow$ `Boolean Math (Not)` $\rightarrow$ `Selection`.
   * **Orientation:** `Curve Tangent` $\rightarrow$ `Align Euler to Vector` / `Align Rotation to Vector` (`Axis = Z`, `Pivot = Y`) $\rightarrow$ `Instance on Points (Rotation)`.
4. **Module C – Procedural Drooping Wires:**
   * `Curve Line` $\rightarrow$ `Resample Curve` (`Mode: Count`, `Count` driven by `Domain Size (Curve) -> Spline Count` of Master Curve).
   * Extract spline start points: Master Curve $\rightarrow$ `Resample Curve (Count = 1)`.
   * Transfer positions: `Sample Index` (`Vector`, `Point`; 3.x: `Transfer Attribute`) reading `Position` from the 1-point curve using `Index` $\rightarrow$ `Set Position (Position)` on the resampled `Curve Line`.
   * Add sag: Insert `Catenary` node group (`github.com/johnnygizmo/node_assets`) OR native sag (`Resample Curve (16)` $\rightarrow$ `Set Position (Offset Z)` driven by `Spline Parameter (Factor)` $\rightarrow$ U-shaped `Float Curve` $\times -0.15$).
   * `Curve to Mesh` (`Curve Circle`, `Radius = 0.005 m`) $\rightarrow$ `Set Material (Cable)`.
5. **Final Merge:** Feed Modules A, B, and C into `Join Geometry` $\rightarrow$ `Group Output`.

---

### 1.2 Comparison: Classic Text Object vs. Procedural `String to Curves`

**Source:** Ducky 3D – *This Text Tool in Blender is Insane!* (`https://www.youtube.com/watch?v=XdnMvujzIJU`)

| Feature | Classic `Text` Object | Geometry Nodes (`String to Curves`) |
| :--- | :--- | :--- |
| **Per-Letter Animation** | No (must destructively convert to mesh) | **Yes** (each character is an instance with its own `Index` & pivot) |
| **Non-Destructive Editing** | Breaks after mesh conversion/remesh | **100% live** (change string/font anytime) |
| **Procedural Modifiers** | Limited to whole-object modifiers | Direct `Translate / Rotate / Scale Instances` via `Noise` or `Proximity` |

* **Standard 3D Solid Starter Rig:** `String to Curves` $\rightarrow$ per-letter animation (`Translate Instances` using `Index` + `Scene Time` $\rightarrow$ `Math (Sine)`) $\rightarrow$ `Fill Curve (N-gons)` $\rightarrow$ `Extrude Mesh` (`Offset Scale = 0.15 m`, `Individual = Off`). Close the back face: branch `Fill Curve` $\rightarrow$ `Flip Faces` $\rightarrow$ `Join Geometry` with `Extrude Mesh` $\rightarrow$ `Merge by Distance (0.0001 m)`.

---

### 1.3 Layered Abstract Text Effects (Blender 5.0 Array Node)

**Source:** Ducky 3D – *Powerful Text Effects in Blender 5.0* (`https://www.youtube.com/watch?v=CSG7yOTshw8`)

1. Create text with `String to Curves` $\rightarrow$ `Fill Curve` $\rightarrow$ `Extrude Mesh` (thin slice, `0.02 m`).
2. Use the Geometry Nodes `Array` modifier/node group (or `Duplicate Elements` on `Instance` domain with `Count = 20`) to stack slices along `-Y` or `Z` using `Duplicate Index` $\times 0.05$.
3. Store `Duplicate Index / Count` as a Named Attribute (`"layer_fac"`).
4. Drive per-layer wave offset (`Math: Sine`) and feed `"layer_fac"` into the Shader Editor (`Attribute` node $\rightarrow$ `Color Ramp` $\rightarrow$ `Emission` / `Principled BSDF`) for rainbow/layered typography.

---

### 1.4 Procedural Bevel Text with Curve Normals

**Source:** *Bevel Text with Geometry Nodes* (`https://www.youtube.com/watch?v=J8XdTlkECzE`)

1. `String to Curves` $\rightarrow$ `Realize Instances` $\rightarrow$ `Resample Curve (Length = 0.01)`.
2. Capture inward miter direction before meshing: `Curve Normal` (or `Cross Product` of `Curve Tangent` and `(0, 0, 1)`) via `Capture Attribute`.
3. Create bevel profile by extruding the filled curve in 2–4 steps (or using a `Repeat Zone` with `Extrude Mesh` + `Set Position` moving extruded border vertices inward along the captured curve normal while stepping along `Z`).
4. Add `Set Shade Smooth` and `Merge by Distance` to clean overlapping corners on sharp serif tips.

---

### 1.5 Chiseled Text (Geometry Nodes & Chrome Glow)

**Sources:** VFXGUIDE – *Chiseled Text in Geometry Nodes* (`https://www.youtube.com/watch?v=51AWT9PtR04`) & *Shiny Chiseled Bevel Chrome Text With Glow* (`https://www.youtube.com/watch?v=kiM38QdbCa0`)

1. **Chisel Ridge Geometry (Geo Nodes):** `String to Curves` $\rightarrow$ `Fill Curve` $\rightarrow$ `Subdivide Mesh` / `Triangulate`. Compute distance to the outer outline curve using `Geometry Proximity` (`Target = original Curves`, `Edges`).
2. Use `Geometry Proximity (Distance)` $\rightarrow$ `Math (Minimum, Max_Height)` $\rightarrow$ `Combine XYZ (Z)` $\rightarrow$ `Set Position (Offset)`. Because distance peaks along the medial axis (centerline) of every stroke, it forms a razor-sharp triangular chisel ridge.
3. **Chrome + Glow Material (`kiM38QdbCa0`):**
   * `Principled BSDF`: `Metallic = 1.0`, `Roughness = 0.05` (with subtle `Noise Texture` mapped to `0.02–0.12`).
   * Add high-contrast studio HDRI or black/white `Area Light` reflection cards.
   * **Compositor:** `Glare` node (`Fog Glow` or `Streaks`, `Threshold = 1.0`, `Mix = 0.0`) for sharp metallic highlights.

---

### 1.6 Fixing Bad Text Topology (Clean Quads)

**Source:** Rescan – *The Right Way to fix Text Topology in Blender* (`https://www.youtube.com/watch?v=S3WJwsPk_mw`)

1. Create a `Text` object, set `Extrude = 0`, `Bevel = 0`, `Resolution Preview U = 8–12`.
2. Right-click $\rightarrow$ `Convert to -> Mesh`.
3. In Edit Mode (`Tab`): `A` (select all) $\rightarrow$ `X` $\rightarrow$ `Limited Dissolve` (`Max Angle = 1°`) to remove messy internal triangles.
4. Select front N-gon faces $\rightarrow$ `I` (Inset) slightly inward to create a clean perimeter edge loop (essential for clean bevels!).
5. Use `Grid Fill` / `Knife (K)` on simple sections, or add a `Remesh` (`Mode: Voxel` or `QuadriFlow`) **after** extruding (`E`), then `Decimate (Planar)` + `Bevel` (`Limit Method: Angle`, `Clamp Overlap = On`).

---

### 1.7 Dynamic Text Morphing

**Source:** Augury – *Text Morphing With Blender Geo Nodes* (`https://www.youtube.com/watch?v=gj0SZgIefYM`)

1. Create two `String to Curves` nodes (Word A and Word B) $\rightarrow$ `Realize Instances` $\rightarrow$ `Resample Curve (Count = 256)` on both so point counts match.
2. On Word A, add `Set Position`. Use `Sample Index` (`Vector`, `Point`) on Word B reading `Position` by `Index`.
3. Blend between Word A `Position` and Word B `Position` with `Mix (Vector)` driven by an animated `Factor` (`0` to `1`), optionally offset per-point with `Noise Texture` for staggered letter morphing.
4. Convert morphed curves to geometry via `Fill Curve` + `Extrude Mesh` or `Curve to Mesh`.

---

### 1.8 Circular 3D Text Animation in a Glass Cylinder

**Source:** Ducky 3D – *Create a Circular Text Animation* (`https://www.youtube.com/watch?v=igKR_LKnZkk`)

1. `Shift + A` $\rightarrow$ `Curve -> Circle` (`Radius = 2 m`, `Resolution U = 64`).
2. `Shift + A` $\rightarrow$ `Text` (`Extrude = 0.05`, `Bevel = 0.005`, `Align = Center`). Rotate `R`, `X`, `90`, then `Ctrl + A -> Apply Rotation`.
3. Convert to Mesh + add `Remesh (Voxel/Sharp)` **before** the `Curve` modifier so letters bend without shading artifacts.
4. Add `Curve` modifier (`Curve Object = BezierCircle`, `Deform Axis = X`). Parent Text to Circle (`Ctrl + P -> Object`) and animate Circle `Rotation Z` from `0°` (Frame 1) to `360°` (Frame 121, `Linear` interpolation).
5. Enclose in a `Cylinder` with `Solidify (0.08 m)` and `Principled BSDF` (`Transmission Weight = 1.0`, `Roughness = 0.05`, `IOR = 1.45`).

---

### 1.9 Scrolling LED Pixel Ticker Display

**Source:** Xan 3D – *Text to Pixels: Animate a Scrolling LED Display* (`https://www.youtube.com/watch?v=ooYkxYRIjo0`)

1. Create a dense `Grid` (`Vertices X = 120`, `Y = 30`) representing LED diodes; instance small cylinders/cubes on every point.
2. Create `String to Curves` $\rightarrow$ `Fill Curve` $\rightarrow$ `Extrude Mesh` (`0.2 m`) and animate its `Transform Geometry (Translation X)` so the text scrolls across the grid.
3. On the LED grid (before `Instance on Points`), use `Geometry Proximity` (`Target = Extruded Text`, `Faces`) $\rightarrow$ `Compare (Less Than, 0.05)` to detect which LEDs intersect the scrolling text.
4. Store this Boolean via `Store Named Attribute ("led_on", Instance)`. In the Shader Editor, use `Attribute ("led_on")` to switch between dark unlit LED (`0`) and bright `Emission` (`1`).

---

### 1.10 Cinematic Trailer Title Animation

**Source:** *Cinematic Trailer Title Animation in Blender* (`https://www.youtube.com/watch?v=saJGwHSP_Mw`)

1. Extruded beveled 3D text with brushed metallic shader (`Metallic = 1.0`, `Anisotropic = 0.5`, stretched `Noise` on `Roughness` & `Bump`).
2. Animate a slow camera dolly-out (`Focal Length = 50–85 mm`, subtle `Depth of Field`).
3. Sweep a sharp `Area Light` across the front bevels from left to right to create moving specular glints. Add subtle volumetric dust (`World` $\rightarrow$ `Principled Volume`, `Density = 0.01`) and `Compositor -> Glare (Fog Glow)`.

---

### 1.11 Particle Flow Logo Formation

**Source:** Ducky 3D – *Particle Flow Logo Animation* (`https://www.youtube.com/watch?v=oC6guqEK9J4`)

1. Import logo SVG or create 3D text $\rightarrow$ `Mesh to Volume` $\rightarrow$ `Distribute Points in Volume` (`Density = 500`).
2. Capture each point's resting logo coordinate (`Position`) or keep it as Target.
3. Add `Set Position (Offset)` driven by `Noise Texture (4D)` $\rightarrow$ `Vector Math (Subtract, 0.5)` $\rightarrow$ `Vector Math (Scale)`.
4. Animate the `Scale` multiplier from `5.0` (scattered cloud) down to `0.0` (exact logo shape), or drive it spatially with an `Empty` + `Geometry Proximity` $\rightarrow$ `Map Range` so the logo assembles in a wave.
5. `Instance on Points` (`Icosphere`, `Radius = 0.015 m`) + `Set Material`.

---

### 1.12 Text-to-Object & Liquid Boolean Logo Reveals

**Sources:** *Text to Object Transition Effect* (`https://www.youtube.com/watch?v=NopMAW8ni6k`) & *Advance Logo Animation in EASY Way* (`https://www.youtube.com/watch?v=HaquebmqU-0`)

* **Particle/Point Morph (`NopMAW8ni6k`):** Distribute equal point counts on Text A and Object B (`Distribute Points on Faces` + `Resample` or `Mesh to Points`). Use `Sample Index` to read Object B's positions and `Mix (Vector)` from A to B with `Noise` turbulence added at `Factor = 0.5` (via `Float Curve` bell curve).
* **Liquid Boolean Reveal (`HaquebmqU-0`):** Create an animated cutter mesh (e.g., `Icosphere` with `Displace` modifier using animated `Clouds` texture, scaled from `0` to enveloping the logo). Apply a `Boolean` modifier (`Operation: Intersect`) on the Logo targeting the cutter mesh. Add a `Remesh (Voxel)` + `Smooth` modifier for glossy liquid edges.

---

### 1.13 Grow Any Logo / Text Out of Roots

**Source:** Deayan Studios – *Grow ANY Logo/Text Out of Roots* (`https://www.youtube.com/watch?v=ijWAKktlMNs`)

1. Convert Logo/Text to a dense mesh (`Remesh` or `Subdivide`).
2. Use `Shortest Edge Paths` (`End Vertex` = bottom vertices where roots originate, `Edge Cost` = `Random Value (0.1 to 1.0)` for organic branching) $\rightarrow$ `Edge Paths to Curves` (`Start Vertices` = random selection on the logo surface).
3. Animate growth with `Trim Curve` (`End` animated `0.0` $\rightarrow$ `1.0`).
4. Taper thickness: `Set Curve Radius` driven by `Spline Parameter (Factor)` $\rightarrow$ `Map Range (1.0 -> 0.1)` $\rightarrow$ `Curve to Mesh` (`Curve Circle`).

---

### 1.14 Stylized Logo Reveal FX (Proximity & Glow Rim)

**Sources:** SuperNormalSSS – *Make This LOGO Reveal FX In Blender* (`https://www.youtube.com/watch?v=IsaIW0Ep5GE`) & *Create COOL Reveal Animation In Blender* (`https://www.youtube.com/watch?v=Fz3Blrql--I`)

1. Import logo `.svg` (`File -> Import -> Scalable Vector Graphics`), convert curves to mesh, `Extrude`, and remesh/subdivide cleanly (`Remesh -> Voxel`).
2. Animate a controller `Empty` (or `Icosphere`) sweeping across the logo.
3. **Shader/Geo Nodes Reveal:** Drive a `Geometry Proximity` (or `Texture Coordinate (Object: Empty)` $\rightarrow$ `Vector Math (Length)`) + `Noise Texture` mask.
   * **Geometry (`Geo Nodes`):** `Delete Geometry` (or `Scale Elements` to `0`) where `Mask > Threshold`.
   * **Glowing Transition Edge (Shader):** Subtract two slightly offset `Color Ramps` of the same mask to isolate a thin glowing band right along the reveal edge and feed it into `Principled BSDF (Emission Strength = 20)` + `Compositor -> Glare (Fog Glow)`.

---

### 1.15 Procedural Logo Embroidery (Blender 5.2+)

**Source:** Bradley Animation – *\[Tut\] Logo Embroidery D - Blender Geometry Nodes 5.2+* (`https://www.youtube.com/watch?v=kR9MDTsuqcQ`)

1. Place a fabric base `Grid` and import a black-and-white/colored Logo image (`Image Texture` inside Geo Nodes) or 2D SVG curve mask.
2. **Parallel Stitch Lines:** Generate dense parallel `Curve Lines` across the logo area (`Duplicate Elements`), spaced by thread thickness (`0.002 m`). Rotate lines per logo region to mimic satin-stitch directions.
3. **Clip & Arch Stitches:** Delete curve points outside the logo alpha/curve mask (`Delete Geometry`). For each resulting stitch segment, arch the curve slightly upward in `+Z` using `Spline Parameter (Factor)` $\rightarrow$ bell-shaped `Float Curve` $\times 0.003\text{ m}$ so threads bow realistically above the fabric.
4. **Thread Geometry & Shader:** `Curve to Mesh` (`Curve Circle`, `Radius = 0.001 m`) + sample logo color via `Store Named Attribute ("stitch_col")` into a glossy `Anisotropic` / `Sheen` thread shader with twisted diagonal `Wave Texture` bump.

---

## 2. Materials, Shaders & Surface Imperfections

### 2.1 Four Universal Pro Texturing Techniques

**Source:** Nico Linde – *Perfect Textures in Blender - Works Every Time* (`https://www.youtube.com/watch?v=s-kGlEsXTQw`)

1. **Box Projection (No UVs needed):** `Texture Coordinate (Object)` $\rightarrow$ `Mapping` $\rightarrow$ `Image Texture` (`Projection = Box`, `Blend = 0.25`). Always run `Ctrl + A -> Apply Scale` on the object first.
2. **Anti-Tiling:** Duplicate the `Mapping` + `Image Texture` pair with different `Scale` (`1.7`) and `Rotation Z` (`45°`). Blend both via `Mix Color` using a low-frequency `Noise Texture (Scale = 0.5)` $\rightarrow$ `Color Ramp` as `Factor`.
3. **Controlled Roughness & Imperfections:** `Image Texture (Non-Color)` $\rightarrow$ `Map Range` (`To Min = 0.25`, `To Max = 0.75`) $\rightarrow$ `Principled BSDF (Roughness)`. Multiply subtle macro-grime (`Noise Texture`) into `Base Color`.
4. **Environment Blending (Contact Grounding):** Combine `Ambient Occlusion (Distance = 1.0 m)` and `Geometry (Position) -> Separate XYZ (Z) -> Map Range (0.0 to 0.5)` into a `Mix Shader` / `Mix Color` factor to blend the base material seamlessly with ground dirt/moss at contact zones.

---

### 2.2 Realistic Dust (Shader Layer + 3D Fibers)

**Source:** Ethan Davis – *How to add DUST to your objects* (`https://www.youtube.com/watch?v=N_uKfefBrW0`)

1. **Top-Facing Dust Shader:**
   * `Geometry (Normal)` $\rightarrow$ `Separate XYZ (Z)`. Add breakup: `Noise Texture (Scale = 15, Detail = 8)` $\rightarrow$ `Math (Subtract, 0.5)` $\rightarrow$ `Math (Multiply, 0.3)` $\rightarrow$ `Math (Add)` with `Z` $\rightarrow$ `Color Ramp (0.55 to 0.85)`.
   * Dust BSDF: `Base Color = #B8B4AC`, `Roughness = 0.95`, `Sheen Weight = 1.0` (`Sheen Roughness = 0.5` for realistic backlit fuzz).
   * `Mix Shader` between base material and dust BSDF using the `Color Ramp`.
2. **3D Micro-Fibers (Geometry Nodes):**
   * Model 3 tiny curved hairs/clumps (`1–3 mm`) in collection `Dust_Assets`.
   * `Distribute Points on Faces` (`Selection`: `Normal -> Separate XYZ (Z) -> Compare (Greater Than, 0.6)`).
   * `Instance on Points` (`Collection Info`, `Pick Instance = On`, random rotation/scale) $\rightarrow$ `Join Geometry` with base mesh.

---

### 2.3 Stylized 2D Gradient Look with Glass & Edge Glow

**Source:** Bad Normals – *How to make this style in Blender* (`https://www.youtube.com/watch?v=oAKrQboXo78`)

1. Build smooth capsule meshes (`UV Sphere` stretched in Edit Mode, `Shade Smooth`) and set Camera to `Orthographic`.
2. **Edge-Bent 2D Gradient:** `Texture Coordinate (Object)` $\rightarrow$ `Separate XYZ (Z)` $\rightarrow$ add `Layer Weight (Facing, 0.3) * 0.25` $\rightarrow$ `Color Ramp` $\rightarrow$ `Emission`.
3. **Multi-Material Efficiency:** Drive `Hue/Saturation/Value` with `Object Info (Random)` or read per-object color via `Object Info (Color)` (editable in `Object Properties -> Viewport Display -> Color`).
4. **Glass Overlay & Rim Glow:** Place a slightly displaced/fluted `Plane` in front of the camera (`Transmission Weight = 1.0`, `Roughness = 0.1`, `IOR = 1.15`). Add rim glow on capsules via `Layer Weight (Fresnel, 0.15)` $\rightarrow$ tight `Color Ramp` $\rightarrow$ `Mix Shader` with bright `Emission`, plus `Compositor -> Glare (Fog Glow)`.

---

### 2.4 After Effects-Style Animated Gradients

**Source:** Ducky 3D – *Animate Gradients in Blender Like After Effects!* (`https://www.youtube.com/watch?v=I4sAzxbJVCQ`)

1. In Geometry Nodes (for tiled panels): `Store Named Attribute ("rand_offset", Instance, Float)` fed by `Random Value (0 to 100)`.
2. In Shader Editor: `Texture Coordinate (UV)` $\rightarrow$ `Mapping` $\rightarrow$ `Wave Texture` (`Bands`, `Sine`, `Scale = 1.0`).
3. Animate `Wave Texture (Phase Offset)` using `Noise Texture (4D, W = #frame/60)` $\times 6.28$ + `Attribute ("rand_offset")`.
4. `Wave Texture (Fac)` $\rightarrow$ `Color Ramp (B-Spline)` $\rightarrow$ `Emission`. Set `Color Management -> View Transform` to `Standard` (or `AgX - Punchy`) for vibrant 2D colors.

---

### 2.5 Animating Colors Procedurally Without Painting

**Source:** *The Blender Trick for Animating Colors Without Painting Them* (`https://www.youtube.com/watch?v=o6UY27rjfX4`)

1. Instead of Texture Paint, drive color masks directly via Geometry Nodes proximity/attributes or Shader coordinates:
   * `Geometry Proximity` (from an animated `Empty` or curve) $\rightarrow$ `Map Range (Clamp = On)` $\rightarrow$ `Store Named Attribute ("color_mask", Point/Face)`.
   * In Shader Editor: `Attribute ("color_mask")` $\rightarrow$ `Color Ramp` (multi-stop palette) $\rightarrow$ `Principled BSDF (Base Color)` / `Mix Color`.
2. Add `Noise Texture` to the distance value before `Map Range` so color spreads organically like ink bleeding across a surface.

---

### 2.6 Procedural Condensation / Water Droplets

**Source:** Default Cube – *condensation with geometry nodes* (`https://www.youtube.com/watch?v=TLOXzVKV_4M`)

1. `Distribute Points on Faces` (`Method: Poisson Disk`, `Distance Min = 0.005 m`) on target object (bottle/can).
2. Create droplet mesh: `UV Sphere` scaled slightly flat on `Z` (`0.6`) and stretched slightly downward (gravity tear) via `Set Position`.
3. `Instance on Points` (`Rotation` from `Distribute Points on Faces (Rotation)` so droplets sit flush on surface normals; `Scale` = `Random Value (0.2 to 1.5)`).
4. **Optional Drip Trails:** Select a few large droplets (`Random Value -> Compare`), extrude downward trails along `-Z` snapped to surface via `Geometry Proximity (Position)`.
5. Assign glass/water shader (`Transmission Weight = 1.0`, `Roughness = 0.02`, `IOR = 1.333`).

---

### 2.7 Procedural Soft Fuzz & Stop-Motion Felt

**Sources:** *The softest fuzz you can't touch* (`https://www.youtube.com/watch?v=9NM9oaijmLg`) & Adrien Ltn – *Stop-Motion Felt and Fabric Fuzz* (`https://www.youtube.com/watch?v=4SjWHBwg7Cw`)

1. **Base Hair/Fiber Curves:** `Distribute Points on Faces` (high density, `5,000–50,000`) $\rightarrow$ `Instance on Points` with a short `Curve Line` (`Z = 0.01 m`, `Resample = 5`).
2. `Realize Instances` $\rightarrow$ `Set Position (Offset)` using `Noise Texture` (`Scale = 50`) $\times$ `Spline Parameter (Factor)` (keeps roots attached to the mesh while curling tips).
3. **Tangential Felt Matting (`4SjWHBwg7Cw`):** Blend fiber direction toward the surface tangent (90° from normal) so fibers lay flat and crisscross like wool felt.
4. **Shader & Stop-Motion Jitter:** Use `Set Curve Radius (0.0004 m)` + `Curve to Mesh` (or native `Principled Hair BSDF` in Cycles). For stop-motion jitter, animate the `Seed` / `Noise W` stepped every 2 frames (`floor(frame / 2)`).

---

### 2.8 Procedural Knitting, Woven Yarn & Knitting Animations

**Sources:** Cleverpoly – *The Best Knitting tutorial on YouTube!* (`https://www.youtube.com/watch?v=HyfCh1qpb-Q`) & cheuqs – *Turn Anything into a Knitting Animation With Blender Geo Nodes* (`https://www.youtube.com/watch?v=VzFEvotpnHE`)

1. **Static/Tiled Knit Geometry (`HyfCh1qpb-Q`):** Model one seamless knit stitch loop (a single omega-shaped curve tile). Convert base mesh to quads (`Subdivide`/`Remesh`) and use Blender's **Tissue** add-on (`Tessellate`) or Geo Nodes bilinear face-corner interpolation to wrap the stitch tile onto every quad. `Merge by Distance` + `Curve to Mesh`.
2. **Knitting / Threading Reveal Animation (`VzFEvotpnHE`):**
   * Slice or unwrap any mesh into continuous spiral/row curves (e.g., `Mesh to Curve` on horizontal edge loops, or `Shortest Edge Paths` / `UV` row extraction).
   * Animate the yarn knitting itself into existence with **`Trim Curve`** (`End` animated `0.0` $\rightarrow$ `1.0`, staggered by `Spline Index` or `Z` height).
   * Add braided/knitted micro-texture in the Shader Editor (`UV` along curve length $\rightarrow$ tilted `Wave Texture` / herringbone bump + `Sheen Weight = 1.0`) and loose fuzzy hairs via `Curve to Points`.

---

### 2.9 Procedural Edge Damage, Stone Chipping & Rough Edges

**Sources:** Artisans of Vaul – *Procedural Chipping* (`https://www.youtube.com/watch?v=lSrG6mYgk5Q`), Sacoche Ito – *Edge Damage in Blender 5.0* (`https://www.youtube.com/watch?v=VVZHC3lM7Hw`), RenderHub – *Realistic Rough Edges* (`https://www.youtube.com/watch?v=zzTwx8hR0B0`)

1. **High-Res Edge Prep:** Subdivide the stone/concrete mesh (`Subdivide Mesh` or `Remesh` modifier `Voxel Size = 0.01–0.02 m`).
2. **Isolate Edges (`Edge Angle`):** Use `Edge Angle` (`Unsigned Angle`) $\rightarrow$ `Compare (Greater Than, 0.5 rad)` $\rightarrow$ `Blur Attribute` (`Iterations = 3–5`, `Float`) to create a smooth falloff mask concentrated strictly along sharp corners.
3. **Displace Chips:** Multiply `Voronoi Texture` (`Smooth F1` or `F1`) + `Noise Texture` by the blurred edge mask $\rightarrow$ `Vector Math (Scale)` along `-Normal` $\rightarrow$ `Set Position (Offset)`.
4. **Alternative Boolean Chipping (`lSrG6mYgk5Q`):** Scatter irregular rock cutter instances along edges (`Mesh to Curve` on sharp edges $\rightarrow$ `Curve to Points` $\rightarrow$ `Instance on Points`) and subtract them via `Mesh Boolean (Difference)`.

---

### 2.10 Infinite Detail Mandelbox Fractals (Shader Repeat Zone & Ray Marching)

**Source:** Deayan Studios – *Infinite Detail Fractals in Blender (No Meshes, Just Shader Nodes)* (`https://www.youtube.com/watch?v=2SR3m8BNoq4`) **Concept:** Renders mathematically infinite 3D fractal detail inside a single `Cube` (or full-screen camera plane) using **Shader Editor Repeat Zones** (Blender 5.x) and **Sphere Tracing (Ray Marching)**—works in both EEVEE and Cycles with zero mesh subdivision.

1. **Mandelbox Distance Estimator (Node Group, \~17 nodes):**
   * Inside a `Repeat Zone` (`Iterations = 8–12`), take 3D point $\vec{p}$ and running scale derivative $dr = 1.0$.
   * **Box Fold:** Clamp each component of $\vec{p}$: $\vec{p} = 2 \cdot \text{clamp}(\vec{p}, -1, 1) - \vec{p}$.
   * **Sphere Fold:** Compute $r^2 = |\vec{p}|^2$. If $r^2 < r_{\min}^2$, multiply $\vec{p}$ and $dr$ by $1/r_{\min}^2$; else if $r^2 < 1$, divide $\vec{p}$ and $dr$ by $r^2$.
   * **Scale & Offset:** $\vec{p} = s \cdot \vec{p} + \vec{c}$, $dr = dr \cdot |s| + 1$ (e.g., $s = 2.0$ or $-1.5$). Output Distance Estimate $d = |\vec{p}| / |dr|$.
2. **Ray Marching Loop (Material Shader):**
   * Ray Origin = `Camera Position` (or `Geometry -> Position` on bounding cube); Ray Direction = `-Geometry (Incoming)`.
   * Inside an outer `Repeat Zone` (`Iterations = 64–128`), evaluate `Mandelbox DE` at current march position $\vec{p}_{\text{ray}}$ and advance $\vec{p}_{\text{ray}} \mathrel{+}= \vec{D} \cdot d$. Track step count for ambient occlusion / orbit-trap coloring.
3. **Shading & Infinite Zoom:** Compute surface normal via finite differences (sampling DE at $\pm\epsilon$ on X/Y/Z) for diffuse/specular lighting, color via orbit-trap distance $\rightarrow$ `Color Ramp`, and animate camera distance using **Exponential Interpolation** so zoom speed feels constant at every scale.

---

### 2.11 Customizable Surface Detail / Displacement Modifier Asset

**Source:** Ryan King Art – *Add Surface Detail - Geometry Nodes Modifier Setup* (`https://www.youtube.com/watch?v=ao_GHO-dx1Y`)

1. Add a Geometry Nodes modifier to any mesh: `Subdivision Surface` (or `Subdivide Mesh`) $\rightarrow$ `Set Position (Offset)`.
2. Offset vector: `Noise Texture` (or `Voronoi`) $\rightarrow$ `Math (Subtract, 0.5)` $\rightarrow$ `Vector Math (Scale)` along `Normal` $\rightarrow$ `Vector Math (Scale, Strength)`.
3. Expose `Subdivide Level`, `Noise Scale`, `Detail`, `Roughness`, `Strength`, and `Material` to `Group Input`.
4. Mark the node tree as an **Asset** (`Right-click -> Mark as Asset`) and save in your Asset Library so you can drag-and-drop non-destructive surface detail onto any object in future projects.

---

## 3. Procedural Modeling, Environments & Volumes

### 3.1 Quick & Easy Sci-Fi Megastructures

**Source:** Nico Linde – *Quick & Easy Megastructures* (`https://www.youtube.com/watch?v=DX36hit2g0s`)

1. Generate a 4K 16-bit greeble heightmap (e.g., JSPlacement).
2. Add a `Plane` / `Cube` (`UV -> Cube Projection`).
3. Modifier 1: `Subdivision Surface` (`Mode: Simple`, `Levels = 7`).
4. Modifier 2: `Displace` (`Coordinates: UV`, `Strength = 0.3`, `Midlevel = 0.0`, Texture = heightmap).
5. Apply both modifiers, enter Edit Mode (`Tab`) $\rightarrow$ `A` $\rightarrow$ `X` $\rightarrow$ **`Limited Dissolve`** (`Max Angle = 2°`) to cut polycount by 70–90% while keeping silhouettes intact.
6. Add dark metallic shader + `World -> Principled Volume (Density = 0.005)` for massive scale.

---

### 3.2 Random Subdivision (Mondrian / Sci-Fi Panels via Repeat Zone)

**Source:** Yesway – *Random Subdivision in Blender Geometry Nodes* (`https://www.youtube.com/watch?v=8U_yP6sGY_M`)

1. Base `Cube` / `Grid` $\rightarrow$ `Split Edges` (separates faces so each face subdivides independently).
2. Add a **`Repeat Zone`** (`Iterations = 4–6`):
   * Inside zone: Create selection combining `Random Value (Boolean, Probability = 0.5, Seed = Iteration Index)` **AND** `Face Area -> Compare (Greater Than, 0.05)` (prevents infinitely tiny faces).
   * `Separate Geometry` (`Domain: Face`, `Selection`).
   * Feed `Selection` output into `Subdivide Mesh (Level = 1)` $\rightarrow$ `Split Edges`.
   * Recombine `Subdivided` + `Inverted` via `Join Geometry` $\rightarrow$ `Repeat Output`.
3. Post-zone: `Extrude Mesh` (`Individual = On`, random `Offset Scale`) for instant sci-fi paneling.

---

### 3.3 Tissue / Procedural Surface Tessellation & Extrusion

**Sources:** Default Cube – *Advanced Modeling (Tissue)* (`https://www.youtube.com/watch?v=Bsh7kGb5P1k`) & *EXTRUSION!* (`https://www.youtube.com/watch?v=7yyiVBNvFQY`)

* **Procedural Extrusion (`7yyiVBNvFQY`):** Chain multiple `Extrude Mesh` (`Individual = On`) + `Scale Elements` (`Selection` = `Top` socket of `Extrude Mesh`, `Scale = 0.85`). Drive `Offset Scale` with `Noise Texture` or `Face Area` for stepped architectural/organic reliefs.
* **Geo Nodes Tissue Mapping (`Bsh7kGb5P1k`):** Map a custom 3D tile component onto every quad of a base mesh by evaluating the 4 vertex positions of each face (`Face Corners` $\rightarrow$ `Sample Index`) and using bilinear interpolation:

  $$
  P(u,v) = (1-v)\big((1-u)P_0 + u P_1\big) + v\big((1-u)P_3 + u P_2\big) + w \cdot \vec{N}
  $$

  where $(u,v,w)$ are the normalized bounding-box coordinates of the tile and $\vec{N}$ is the face normal.

---

### 3.4 Cut & Bending Paper Effect

**Source:** Kurs – *How To Make This Cut Bending Paper Effect* (`https://www.youtube.com/watch?v=Gj8J50kDh-U`)

1. Start with a high-res `Grid` (`100 x 100`).
2. Define cut slits using `Edge` selection (e.g., `Separate XYZ` + `Math (Modulo)` strips) $\rightarrow$ `Split Edges` (opens slits in the paper sheet).
3. Assign each separated strip an ID (`Mesh Island -> Island Index`).
4. Bend/curl the cut flaps outward: use `Set Position` with a `Vector Rotate` (`Axis = X/Y`, `Center` = anchor edge of each flap, `Angle` driven by distance from anchor edge $\times$ animated `Noise` or `Proximity` factor).
5. Add `Solidify` (`Thickness = 0.002 m`) + subsurface paper material (`Subsurface Weight = 0.3`, `Roughness = 0.7`).

---

### 3.5 Filling Objects with Packed Non-Overlapping Instances

**Source:** Ducky 3D – *Filling Objects is Easy Now* (`https://www.youtube.com/watch?v=mQn8P0MLE48`)

1. Target container mesh $\rightarrow$ `Mesh to Volume` (`Voxel Amount = 64`) $\rightarrow$ `Distribute Points in Volume` (`Density = 50`).
2. Prevent overlaps: `Merge by Distance` (`Distance` = diameter of your instanced object, e.g., `0.2 m`) directly on the point cloud!
3. `Instance on Points` (Collection of candies/spheres/cubes, `Pick Instance = On`, random rotation) $\rightarrow$ `Join Geometry` with glass container.

---

### 3.6 Procedural Crystal Growth (Geometry Proximity)

**Source:** CG Cookie – *Blender Geometry Nodes: Crystal Growth* (`https://www.youtube.com/watch?v=EMIuxMW6mpw`)

1. Build a procedural crystal asset: `Cylinder` (`Vertices = 6`) $\rightarrow$ `Extrude Mesh` top face + `Scale Elements (0.0)` to form a hexagonal tip; store in a node group or object.
2. On base rock mesh: `Distribute Points on Faces (Poisson Disk)`.
3. Animate growth with an `Empty` (`Object Info`) $\rightarrow$ `Geometry Proximity` / `Vector Math (Distance)` $\rightarrow$ `Map Range (To Min = 1.0, To Max = 0.0, Clamp = On)`.
4. Multiply proximity factor by `Random Value (0.4 to 1.5)` $\rightarrow$ `Instance on Points (Scale)`. Orient crystals outward using `Distribute Points (Rotation)` + slight `Random Value` tilt.
5. Crystal Shader: `Principled BSDF` (`Transmission = 0.95`, `Roughness = 0.1`, `IOR = 1.55`, subtle `Emission` or `Volume Absorption`).

---

### 3.7 Procedural Terrain, Alien Landscapes & Grassland Wind

**Sources:** Sacoche Ito – *Terrain* (`https://www.youtube.com/watch?v=A-RQIFYnS2U`), Ducky 3D – *Stylized Alien Landscape* (`https://www.youtube.com/watch?v=t_Xfl9Nub-I`), Sacoche Ito – *Grassland Animation* (`https://www.youtube.com/watch?v=mVhYivJWcvM`)

1. **Terrain Displacement (`A-RQIFYnS2U`, `t_Xfl9Nub-I`):** `Grid` (`20 m`, `200 x 200`) $\rightarrow$ `Set Position (Offset Z)` driven by layered `Noise Texture` (`Multifractal` / `Ridged Multifractal`, `Scale = 0.2`, `Detail = 8`) + `Voronoi` for sharp alien ridges. Use `Map Range` or `Float Curve` to flatten valleys/plateaus.
2. **Grassland Wind (`mVhYivJWcvM`):**
   * Model a single grass blade (`Curve Line` with 5 points, tapered `Curve to Mesh`).
   * `Distribute Points on Faces` on the terrain $\rightarrow$ `Instance on Points`.
   * **Wind Wave:** Drive `Instance on Points (Rotation)` (or `Rotate Instances` on `X/Y`) with `Noise Texture (4D, Scale = 0.3)` where `Vector` = `Position + (Scene Time * Wind_Speed, 0, 0)`. This creates sweeping wind gusts across the field.

---

### 3.8 Procedural Cobblestones, Ground Tiles & Rocks

**Sources:** Sacoche Ito – *Cobblestones* (`https://www.youtube.com/watch?v=-3QuBIoV-B8`), Default Cube – *Great Ground Tiles* (`https://www.youtube.com/watch?v=aRpq3p3cr7Q`), Sacoche Ito – *Procedural Rocks* (`https://www.youtube.com/watch?v=vFSOf9zAY_I`)

* **Procedural Rocks (`vFSOf9zAY_I`):** `Ico Sphere (Subdivisions = 4)` $\rightarrow$ `Set Position (Offset)` along `Normal` using `Voronoi Texture (Distance to Edge)` for flat chiseled facets + `Noise Texture (Detail = 6)` for micro-roughness.
* **Cobblestones & Tiles (`-3QuBIoV-B8`, `aRpq3p3cr7Q`):**
  1. `Grid` $\rightarrow$ `Dual Mesh` (optional for organic hex/Voronoi stones) or `Split Edges` (for rectangular tiles).
  2. `Scale Elements` (`Scale = 0.9` to create mortar gaps) $\rightarrow$ `Extrude Mesh` (`Offset Scale = Random Value`).
  3. Add slight random tilt (`Rotate Instances` or per-island `Set Position` with `Noise`) + `Bevel` modifier (`Segments = 2`) for worn stone edges.

---

### 3.9 Procedural Icicle Generator

**Source:** Alaskan FX – *Beautiful Icicles in Blender* (`https://www.youtube.com/watch?v=ifhxTbtcd1g`)

1. Draw any Bezier curve along a roof edge (Edit Mode `Draw` tool).
2. `Resample Curve (Length = 0.05 m)` $\rightarrow$ `Instance on Points` with vertical `Curve Line` pointing down (`End Z = -1.0 m`, `Resample = 20`).
3. Randomize length via `Instance on Points (Scale Z = Random Value 0.2 to 1.2)` $\rightarrow$ `Realize Instances`.
4. Taper + Ribbing: `Set Curve Radius` driven by `Spline Parameter (Factor)` $\rightarrow$ `Float Curve` (thick at top `0`, sharp point at bottom `1`) multiplied by `Noise Texture (1D)` for natural frozen ripples.
5. `Curve to Mesh (Curve Circle)` + `Principled BSDF` (`Transmission = 1.0`, `IOR = 1.31`, `Roughness = 0.05`).

---

### 3.10 Procedural Clouds & Realistic Volume Clouds

**Sources:** Adrien Ltn – *Procedural Clouds* (`https://www.youtube.com/watch?v=6_vwVjODhog`) & Default Cube – *Realistic Clouds* (`https://www.youtube.com/watch?v=XXuIxMq4NqE`)

1. Build a rough cloud silhouette from metaballs or scattered spheres (`Points to Volume` or `Mesh to Volume`, `Voxel Amount = 128`, `Exterior Band Width = 0.2`).
2. **Classic Volume Displacement (3.x–4.x):** `Volume to Mesh` $\rightarrow$ `Set Position` (displace outward with `Noise Texture`) $\rightarrow$ `Mesh to Volume`, or add a `Volume Displace` modifier.
3. **Cloud Shader (Cycles):** `Principled Volume`: `Color = White`, `Density = 1.5–5.0`, `Anisotropy = 0.6` (creates realistic silver-lining forward scattering). Set `Render Properties -> Light Paths -> Volume Bounces = 4–8` so clouds look bright white instead of muddy gray.

---

### 3.10B Volume Displacement & Advected Clouds (Blender 5.0+ Grids)

**Sources:** Mark Kingsnorth – *Create Clouds using Volume Displacement in Blender 5+* (`https://www.youtube.com/watch?v=fPFsNWzlxzk`) & Bradley Animation – *\[Tut\] Volume Displacement Cloud in Geometry Nodes 5.0+* (`https://www.youtube.com/watch?v=WiMLpCCyyB0`)

1. Convert base shapes or `Empties` (`Points to Volume` / `Mesh to SDF Grid`) into a native Blender 5.0 **Volume Grid** (`"density"`).
2. **Why Volume Grids Beat the Old `Volume Displace` Modifier:** Native grids avoid bounding-box clipping, support multi-layered procedural vector advection, and run significantly faster.
3. **Grid Advection / Displacement:**
   * Generate a 3D displacement vector field using multi-octave `Noise Texture` + **Curl Noise** (divergence-free swirling billows).
   * Feed `"density"` and the velocity/displacement vector field into **`Advect Grid`** (or sample the grid at `Position + Displacement` via `Sample Grid`).
   * Pad/expand the grid bounding box (`Prune` / `Expand` / `Field to Grid` bounds) so displaced wisps aren't sliced off at the volume boundary.
4. Assign `Principled Volume` (`Density`, `Anisotropy = 0.5–0.7`) and render with Cycles `Volume Bounces >= 4`.

---

### 3.11 Blender 5.0 SDF Grid Volume Cutting

**Source:** Ducky 3D – *This Blender 5.0 Effect Just Got Better!* (`https://www.youtube.com/watch?v=9n-FqBP6riQ`)

1. Convert base mesh to a Signed Distance Field grid: `Mesh to SDF Grid` (`Voxel Size = 0.02`).
2. Create a 3D procedural cutter field using `Noise Texture (4D)` or `Wave Texture` mapped via `Map Range` (`-0.2` to `+0.2`).
3. Combine the mesh SDF and the texture field using `SDF Grid Boolean` (`Difference` / `Intersect`) or `Grid Math (Maximum / Smooth Maximum)` to carve smooth, organic tunnels through the solid volume.
4. Convert back to renderable geometry: `Grid to Mesh` (`Threshold = 0.0`) $\rightarrow$ `Set Shade Smooth` $\rightarrow$ `Set Material`. Animate `Noise W` for liquid morphing cutouts.

---

### 3.12 Volume Editing & Morphing OpenVDB Simulations (Blender 5.3+)

**Source:** CGMatter – *Volume Editing - Blender Geometry Nodes Tutorial* (`https://www.youtube.com/watch?v=VU_FhO4Jlpg`)

> **Prerequisite (External Asset Required):** This workflow **requires the user to import an external OpenVDB (`.vdb`) volume simulation** (e.g., smoke, fire, or cloud `.vdb` sequence exported from Blender Mantaflow, EmberGen, or Houdini via `Shift + A -> Volume -> Import OpenVDB`).

1. Add a Geometry Nodes modifier to the imported OpenVDB `Volume` object.
2. **Convert VDB Voxels to Editable Points:** Extract the `"density"` (and optional `"temperature"`/`"flame"`) grids using `Get Named Grid` and convert/sample them onto points (`Grid to Points` / `Distribute Points in Volume`), capturing `"density"` as a point attribute.
3. **Bend, Twist & Morph the Volume:** Deform the point cloud freely using any standard Geometry Nodes math (`Set Position`, `Vector Rotate` for twisting, `Noise Texture`, `Geometry Proximity`, or curving along a spline).
4. **Re-Voxelization (`Rasterize Points`):** Feed the deformed points and their `"density"` attribute into Blender 5.3's **`Rasterize Points`** node (`Voxel Size` matching original VDB resolution) $\rightarrow$ `Store Named Grid ("density")` $\rightarrow$ `Group Output`. The pre-baked `.vdb` simulation now bends, morphs, and reacts procedurally in real time!

---

### 3.13 Three Core Tricks with `Distribute Points in Volume`

**Source:** Joey Carlino – *3 tricks with this one geometry node* (`https://www.youtube.com/watch?v=HOR2ZQryTmU`)

1. **Instant Voxels:** `Mesh to Volume` $\rightarrow$ `Distribute Points in Volume` (`Method: Grid`, `Spacing = 0.1 m`) $\rightarrow$ `Instance on Points (Cube, Size = 0.1 m)`.
2. **Lush 3D Shrubs / Foliage:** `Mesh to Volume` (rough bush silhouette) $\rightarrow$ `Distribute Points in Volume` (`Method: Random`, `Density = 200`) $\rightarrow$ `Instance on Points` (leaf cluster collection, random 3D rotation & scale).
3. **Fluffy Stylized Clouds:** `Mesh to Volume` $\rightarrow$ `Distribute Points in Volume` $\rightarrow$ `Points to Volume` (with randomized point `Radius`) or `Instance on Points (Ico Sphere)` + `Volume to Mesh` for smooth overlapping cloud puffs.

---

### 3.14 Procedural 3D Smoke (Geometry Nodes)

**Source:** Sean Terelle – *3D Smoke (Blender Geometry Nodes)* (`https://www.youtube.com/watch?v=Vqe4jBf3wx4`)

1. Emit rising points inside a `Simulation Zone` (or along an upward `Curve Line` with `Resample` + animated `Noise` drift) with upward buoyancy `+Z` and expanding radial spread as `age` increases.
2. Increase point radius over lifetime (`Set Point Radius` = `age -> Map Range (0.05 to 0.6)`) and fade density (`1.0` $\rightarrow$ `0.0`).
3. Convert to volumetric smoke: `Points to Volume` (`Voxel Amount = 128`, `Density` driven by faded age) and optionally apply `Volume Displacement` / `Noise` breakup before assigning a `Principled Volume` shader.

---

### 3.15 Procedural 3D Eyeball & Multi-Layer Iris Fibers (Matrix Nodes & Repeat Zone)

**Source:** MTR Animation – *Blender's Geometry Nodes Are Getting INSANE!* (`https://www.youtube.com/watch?v=flyD8ehUeB4`)

1. **Radial Iris Fibers (4 Layers):** Start with a `Curve Circle` (`Resample = 200`). Use a `Repeat Zone` + **4x4 Matrix Nodes** (`Combine Matrix`, `Transform Point`) to radially extrude/grow wavy fiber curves from the outer limbus inward toward the pupil ring.
2. Repeat for 4 stacked depth layers (base stroma, wavy collarette fibers, fine radial strands, top highlight fibers), adding `Noise Texture` displacement and per-layer `Set Curve Radius`.
3. **Dynamic Pupil Dilation:** Expose a `Pupil Scale` float input that scales the inner radius of all fiber curves radially (`Vector Math: Scale` around center) without distorting outer iris boundaries.
4. **Eyeball & Cornea:** Convert curves to low-poly tubes (`Curve to Mesh`), assign rich amber/blue translucent iris materials, surround with a white sclera sphere + glossy transparent cornea dome (`IOR = 1.38`, `Roughness = 0.0`, `Coat Weight = 1.0`).

---

### 3.16 Procedural Surface-Crawling Vines (Repeat Zone)

**Source:** CGKurs – *Procedural Vines in Blender Geometry Nodes* (`https://www.youtube.com/watch?v=sy4yitZfEUY`)

1. Scatter seed root points at the base of a target object (`Object Info (Relative)`).
2. Add a **`Repeat Zone`** (`Iterations = 40–80`, non-simulated static growth):
   * Inside zone: `Extrude Mesh` (vertices) upward (`+Z`) + organic `Noise Texture` wander.
   * Immediately snap extruded tip vertices back onto the target object using **`Sample Nearest Surface`** (`Position` and `Normal` of target mesh) $\rightarrow$ `Set Position` (`Position = Sampled Position + Sampled Normal * Vine_Radius`).
3. Post-zone: `Mesh to Curve` $\rightarrow$ `Set Spline Type (NURBS / Catmull-Rom)` for smooth tendrils $\rightarrow$ `Trim Curve` (animate growth) $\rightarrow$ `Set Curve Radius` (taper tip) $\rightarrow$ `Curve to Mesh` + scatter leaf instances along the vine.

---

### 3.17 Organic Slime Mold / Physarum Growth (Simulation Nodes)

**Source:** Sean Terelle – *Slime Mold Simulation Nodes Tutorial* (`https://www.youtube.com/watch?v=3_eHAsC9OoA`)

1. Scatter initial trail/agent points on a `Grid` or 3D surface (`Distribute Points on Faces`) with random initial `"heading"` vectors.
2. Inside a **`Simulation Zone`**:
   * **Deposit Trail:** Keep previous positions in a separate trail geometry (`Join Geometry`) with a `"pheromone"` attribute that decays each frame (`pheromone *= 0.95`; delete when `< 0.01`).
   * **3-Sensor Steering:** For each agent, sample `"pheromone"` (or `Geometry Proximity` density) at 3 sensor points ahead: **Front**, **Front-Left (+30°)**, and **Front-Right (-30°)**.
   * Steer `"heading"` toward whichever sensor detects the highest trail concentration, advance `Position += heading * Speed`, and snap back to surface (`Geometry Proximity`).
3. Visualize the emergent vein network with `Points to Volume` $\rightarrow$ `Volume to Mesh` or glowing `Emission` points.

---

### 3.18 Procedural Freezing & Ice Encapsulation Transition

**Source:** Blender Made Easy – *Freezing Effect w/ Geometry Nodes* (`https://www.youtube.com/watch?v=JxeKovEzWhg`)

1. Animate an `Empty` sweeping across the target mesh (`Geometry Proximity` + `Noise Texture` = `"freeze_mask"`).
2. **Frost Crystals:** `Distribute Points on Faces` $\rightarrow$ `Instance on Points` (jagged ice shard mesh) where `Scale` is driven by `"freeze_mask"`.
3. **Thick Ice Shell:** Branch the base mesh, displace vertices outward along `Normal` using `"freeze_mask" * Noise`, or convert frost points to a thick frozen glaze via `Points to Volume` $\rightarrow$ `Volume to Mesh`.
4. **Hanging Icicles:** Select downward-facing undersides (`Normal Z < -0.5` AND `"freeze_mask" > 0.5`) $\rightarrow$ instance tapered icicle cones pointing along `-Z`.
5. **Ice Material:** `Principled BSDF` (`Transmission = 1.0`, `IOR = 1.31`, `Roughness = Noise (0.05–0.35)`, `Subsurface` tint = pale cyan `#C8F0FF`).

---

### 3.19 Product Design: Clean Procedural Hole Patterns (Speakers, Vents, Perforations)

**Source:** Denzel Modeste – *Design Realistic Product Details with Hole Patterns* (`https://www.youtube.com/watch?v=Qq2fS6uDetQ`)

1. Generate a clean parametric point grid (rectangular `Grid`, hexagonal via `Triangulate -> Dual Mesh -> Mesh to Points`, or radial concentric rings via `Curve Circle` + `Resample`).
2. Control hole size gradients (e.g., larger in center, smaller at edges) via `Geometry Proximity` to a curve/Empty $\rightarrow$ `Map Range` driving `Instance on Points (Scale)` of cutter `Cylinders` (`Vertices = 24`).
3. Subtract the cutters from the product housing using `Mesh Boolean (Difference, Solver: Exact or Manifold)` — **or** for ultra-clean shading without boolean artifacts, build a flat perforated mesh plate (`Fill Curve` with inner hole curves $\rightarrow$ `Extrude Mesh` $\rightarrow$ `Bevel`) and wrap it onto curved product housings with `Surface Deform` / `Shrinkwrap`.

---

### 3.20 Native Geometry Nodes Bevel Workflow (Blender 5.2+)

**Source:** Ducky 3D – *Blender Finally Did It!! (Bevel Node in Blender 5.2)* (`https://www.youtube.com/watch?v=KNqV2wJgxVM`)

1. In Blender 5.2+, add the native **`Bevel`** node directly inside Geometry Nodes (eliminating the need to exit Geo Nodes for a Bevel Modifier!).
2. **Procedural Advantage:** Feed any Field into the `Selection` (e.g., `Edge Angle > 30°`, `Top` edges from `Extrude Mesh`, or `Geometry Proximity` mask) and dynamically animate `Offset` width and `Segments` per-element mid-tree.
3. Ideal for Motion Graphics: build procedural extrusions/booleans $\rightarrow$ `Bevel` node (`Width = 0.02 m`, `Segments = 3`, `Clamp Overlap = On`) $\rightarrow$ `Set Shade Smooth` $\rightarrow$ `Instance on Points` for crisp specular edge highlights on every procedural piece.

---

## 4. Motion Graphics, Math & Looping Systems

### 4.1 Math vs. Vector Math Fundamentals

**Source:** Ducky 3D – *How Math Makes Incredible Animations* (`https://www.youtube.com/watch?v=NnIHo4CgKMg`)

* **Scalar (`Math`, gray sockets):** Outputs a single float; controls uniform scale, single-axis offset, or sine wave amplitude.
* **Vector (`Vector Math`, blue sockets):** Operates on $(X, Y, Z)$ independently. Always subtract `(0.5, 0.5, 0.5)` from `Noise Texture (Color)` to center displacement around zero.
* **Core Animation Pattern:**
  * `Add` = **Motion / Phase Shift** (e.g., `Position X + Scene Time` $\rightarrow$ `Math (Sine)`).
  * `Multiply` = **Amplitude / Masking** (e.g., multiply wave by radial falloff `Vector Math (Length)` $\rightarrow$ `Map Range (0..2.5 -> 1..0, Clamp)`).

---

### 4.2 Black & White (0–1) Values as Universal Drivers

**Source:** Ducky 3D – *Black & White: Why They Matter in Animation* (`https://www.youtube.com/watch?v=kmEMb4xWAZo`)

* In Blender, **Black = `0.0`** and **White = `1.0`**.
* Feed one animated `Noise Texture (4D)` $\rightarrow$ `Color Ramp` / `Map Range` simultaneously into:
  1. `Instance on Points (Scale)` (objects vanish where black, peak where white).
  2. `Store Named Attribute ("bw_mask", Instance)` $\rightarrow$ Shader Editor `Attribute ("bw_mask")` driving `Mix Shader` (dark matte at `0` $\leftrightarrow$ bright `Emission` at `1`) and `Roughness`. Everything stays 100% synchronized from a single driver.

---

### 4.3 Seamless Looping (Vector Mapping & General Loops)

**Sources:** Ducky 3D – *New Way To Loop Animations in Blender 5.0* (`https://www.youtube.com/watch?v=9fBxReKHSOg`) & *How to Create LOOPING ANIMATIONS* (`https://www.youtube.com/watch?v=AvKf22KPbZs`)

1. **Timeline:** Set `Start = 1`, `End = 120` ($N = 120$ frames).
2. **Periodic Angle Driver ($\theta \in [0, 2\pi]$):** Add a `Value` node and enter `#(frame - 1) / 120 * 2 * pi`.
3. **Closed Circular Path in Texture Space:**
   * `X = cos(θ) * Radius`, `Y = sin(θ) * Radius` $\rightarrow$ `Combine XYZ` $\rightarrow$ `Mapping (Location)` (or `Vector Math: Add` before `Noise / Voronoi / Wave Texture`).
   * Because Frame 1 ($\theta = 0$) and Frame 121 ($\theta = 2\pi$) are mathematically identical, any procedural texture motion loops seamlessly.
4. **Keyframe Loops (`AvKf22KPbZs`):** Keyframe Frame `1` and Frame `121` with identical values (or `0°` and `360°`), open Graph Editor, press `A` $\rightarrow$ `T` $\rightarrow$ `Linear` (or `Shift + E` $\rightarrow$ `Make Cyclic`).

---

### 4.3B Curve-Following Loops, `Fraction` Math & Grid Loop Patterns

**Sources:** Xan 3D – *How to LOOP ANIMATIONS with Geometry Nodes* (`https://www.youtube.com/watch?v=UD69Ja7u30E`), *LOOP OBJECTS following a Curve* (`https://www.youtube.com/watch?v=62JgwMfccu4`), School of Motion / Ducky 3D – *Perfect Looping Animation with Grid* (`https://www.youtube.com/watch?v=q9xeZK41qCs`), ardnode – *Loop Animation in Geo Nodes* (`https://www.youtube.com/watch?v=UKZG2Y7oyZk`)

1. **Wrapping Any Property with `Fraction` (`UD69Ja7u30E`, `UKZG2Y7oyZk`):**
   * Normalize timeline progress: `t = Scene Time (Frame) / Total_Frames` (or `#(frame - 1) / 120`).
   * Pass `t + Offset` into **`Math (Fraction)`** (always wraps cleanly into $[0, 1)$, so `1.2` becomes `0.2`). Use `Floored Modulo` instead of `Truncated Modulo` if moving backwards (negative values).
2. **Looping Multiple Objects Along a Closed Curve (`62JgwMfccu4`):**
   * Create `Points (Count = N)` and set each point's curve parameter to:

     $$
     \text{Factor}_i = \text{Fraction}\!\left(\frac{\text{Index}}{N} + t\right)
     $$
   * Feed `Factor` into `Sample Curve (Factor)` $\rightarrow$ `Set Position` (`Position`) and `Align Rotation to Vector` (`Tangent` $\rightarrow$ `Instance on Points (Rotation)`). Ensure the curve has `Set Spline Cyclic = On` for an endless conveyor/train loop!
3. **Customizable Looping Grid (`q9xeZK41qCs`):** `Grid` $\rightarrow$ `Mesh to Points (Faces)` (places points at exact face centers) $\rightarrow$ `Instance on Points`. Animate wave/scale using `Sin(2 * pi * t + Index_Offset)` or 4D `Noise` evaluated on a circular `(cos(2πt), sin(2πt))` path.

---

### 4.4 Seven Essential Motion Graphics Tricks

**Source:** Ducky 3D – *These 7 Tricks Made My Animations 10 times Better* (`https://www.youtube.com/watch?v=qZYIqcu31Ks`)

1. **Blinking Lines:** `Curve to Mesh` + Shader `UV -> Separate XYZ (X) -> Wave Texture (Phase animated) -> Color Ramp (Constant) -> Emission`.
2. **Video Textures:** `Image Texture` loading `.mp4` with `Auto Refresh = On` and `Cyclic = On`.
3. **Looping Classic Particles:** Duplicate Particle System; System A runs `Frame 1..100` (`Lifetime = 50`), System B runs `Frame -99..0` (`Lifetime = 50`) to pre-fill Frame 1.
4. **LED Screens:** `Voronoi (F1, Randomness = 0, Scale = 100)`: plug `Position` into `Image Texture (Vector)` to pixelate, and multiply by `Voronoi (Distance) -> Color Ramp (Constant)` for circular LED dots.
5. **Subsurface Backlighting:** `Principled BSDF (Subsurface Weight = 0.8, Scale = 0.1)` with a strong `Area Light` behind the object.
6. **Procedural 3D Text:** `String to Curves` $\rightarrow$ `Fill Curve` $\rightarrow$ `Extrude Mesh`.
7. **Non-Overlapping Scattering:** `Distribute Points on Faces (Poisson Disk)` with `Distance Min` $\ge$ instance diameter.

---

### 4.5 Retro Grids & Sci-Fi Hexagon Tiles

**Sources:** Ducky 3D – *The Power Of Making Grids* (`https://www.youtube.com/watch?v=QFca1ofxzsY`) & BlenderMimic – *Modern Sci-Fi Hexagon Animation* (`https://www.youtube.com/watch?v=ay9iHJhheb0`)

* **Retro Grids (`QFca1ofxzsY`):** `Grid` $\rightarrow$ `Mesh to Curve` $\rightarrow$ `Curve to Mesh (Curve Circle, Radius = 0.01)` for glowing wireframes; displace vertices with `Noise` or `Wave` before `Mesh to Curve`, and add glowing dots at intersections via `Instance on Points`.
* **Sci-Fi Hexagon Tiles (`ay9iHJhheb0`):**
  1. `Grid` $\rightarrow$ `Triangulate` $\rightarrow$ `Dual Mesh` (generates a clean hexagonal honeycomb mesh!).
  2. `Mesh to Points (Faces)` $\rightarrow$ `Instance on Points` with a beveled hexagonal `Cylinder` (`Vertices = 6`).
  3. Drive `Translate Instances (Z)` and `Scale Instances` via `Noise Texture (4D)` or `Geometry Proximity` to an animated sphere. Add dark metallic hex tops + glowing emissive bevel strips underneath.

---

### 4.6 Ripple Effect & Proximity Animations

**Sources:** Yesway – *Ripple Effect* (`https://www.youtube.com/watch?v=R4wJ7l9cPB8`) & Ducky 3D – *You Should be Using Proximity* (`https://www.youtube.com/watch?v=XytiZObyYAA`)

1. **Ripple Math (`R4wJ7l9cPB8`):** Compute distance $d$ from center/Empty (`Vector Math: Distance`).
   * Ripple wave: $\text{height} = \sin(d \cdot \text{Frequency} - \text{Time} \cdot \text{Speed}) \cdot \text{Falloff}(d)$.
   * `Falloff(d)`: `Map Range` (`From Min = 0`, `From Max = 5`, `To Min = 1`, `To Max = 0`, `Clamp = On`).
   * Feed into `Set Position (Offset Z)` or `Instance on Points (Scale)`.
2. **Proximity Driver (`XytiZObyYAA`):** Animate an `Empty` or `Icosphere` moving across a field of instances. Feed `Geometry Proximity (Distance)` $\rightarrow$ `Map Range` (`Clamp = On`) into `Scale Instances`, `Rotate Instances`, or `Translate Instances` to trigger localized reveals, flips, or color waves.

---

### 4.7 Satisfying Nested Cube Grid, Fractal Vortex & Orbits

**Sources:** Ducky 3D – *Satisfying Geo Nodes Animation* (`https://www.youtube.com/watch?v=NyUJ6XH8A94`), Sean Terelle – *Fractal Vortex* (`https://www.youtube.com/watch?v=WboXYvEPskw`), Default Cube – *Orbits* (`https://www.youtube.com/watch?v=9I2k3xsfidw`)

* **Nested Cube Grid (`NyUJ6XH8A94`):** `Cube` (`Vertices X/Y/Z = 10`) $\rightarrow$ `Instance on Points` with a sub-cube of `Scale = 1 / Resolution` (`0.1`). Drive `Scale` and `Rotation` via `Wave Texture` / `Noise Texture (4D)` for a hypnotic breathing Rubik's-style block.
* **Fractal Vortex (`WboXYvEPskw`):** Create a `Spiral` curve or concentric rings (`Duplicate Elements` inside a `Repeat Zone`). In each iteration, apply `Transform Geometry` with incremental `Rotation Z`, `Scale = 0.92`, and `Translation Z` to form a recursive logarithmic vortex tunnel.
* **Orbits (`9I2k3xsfidw`):** `Curve Circle` $\rightarrow$ `Sample Curve (Factor)` where `Factor` = `Math (Fraction)` of `(Scene Time * Speed + Random Offset)`. Place planets/moons at the sampled `Position` using `Set Position` or `Instance on Points`. Nest a second `Curve Circle` around each planet for moons.

---

### 4.8 Undulating Curve Lines, Pop-Style & Abstract Renders

**Sources:** Sacoche Ito – *Animating Undulating Lines* (`https://www.youtube.com/watch?v=-Va1fTuCPAk`), *Pop-Style Animation* (`https://www.youtube.com/watch?v=vMlPuU_d5jk`), Default Cube – *Abstract Render* (`https://www.youtube.com/watch?v=SmlpmHAa3vs`)

* **Undulating Lines (`-Va1fTuCPAk`):** `Curve Line` (`Resample = 64`) duplicated into parallel rows (`Grid` or `Duplicate Elements`). Displace `Z` with `Sine(Spline Factor * 10 + Row Index * 0.5 - Scene Time * 3)` $\rightarrow$ `Curve to Mesh (Curve Circle)`.
* **Pop-Style & Abstract (`vMlPuU_d5jk`, `SmlpmHAa3vs`):** Combine `Instance on Points` with bold primary colors (`Color Ramp: Constant`), `Spring/Bounce` easing via `Float Curve`, and clean orthographic studio lighting.

---

### 4.9 Organic Cell / Metaball Effect & Nodevember "Soft"

**Sources:** Ducky 3D – *Organic Cell Effect* (`https://www.youtube.com/watch?v=5ltTn77WaFo`) & Default Cube – *Nodevember Day 9 - Soft* (`https://www.youtube.com/watch?v=2j4Aa5X0zlM`)

1. Scatter animated spheres/points (`Distribute Points in Volume` or `Ico Sphere` vertices displaced by `Noise 4D`).
2. Convert points to blobby merged metaballs: `Points to Volume` (`Radius = 0.3`, `Voxel Amount = 128`) $\rightarrow$ `Volume to Mesh` (`Threshold = 0.1`, `Adaptivity = 0.0`).
3. Smooth the result: `Set Shade Smooth` + `Blur Attribute` on `Position` (`Iterations = 5`) for silky, soft organic membranes.
4. Pair with a translucent `Subsurface` / `Transmission` shader for cellular/soft-body aesthetics.

---

### 4.10 Cymatics Resonance (Chladni Plate Math)

**Source:** Stray Creations – *Cymatics RESONANCE - Blender Chladni Plate* (`https://www.youtube.com/watch?v=R3C34FkF9nw`)

1. Start with a `Grid` (`Size = 2 m`) and scatter sand particles (`Distribute Points on Faces`, `Density = 20,000`).
2. Evaluate the Chladni standing-wave equation at each point's $(x, y)$ position using `Math` nodes:

   $$
   f(x,y) = \cos(n \pi x)\cos(m \pi y) - \cos(m \pi x)\cos(n \pi y)
   $$

   where integers $n, m$ are the resonance frequencies (animate $n, m$ to morph patterns!).
3. **Move particles toward nodal lines ($f(x,y) = 0$):**
   * Estimate the gradient $\nabla f = \left(\frac{\partial f}{\partial x}, \frac{\partial f}{\partial y}\right)$ by sampling $f(x+\epsilon, y)$ and $f(x, y+\epsilon)$.
   * Inside a `Simulation Zone` (or `Repeat Zone`), nudge points along $-\text{sign}(f) \cdot \nabla f$ plus slight `Noise` jitter proportional to $|f|$. Sand naturally settles into crisp Chladni resonance patterns.

---

### 4.11 Connect the Dots ("Plexus" Network Effect)

**Source:** Entagma – *Connect The Dots with Geometry Nodes, The "Plexus" Effect* (`https://www.youtube.com/watch?v=tj6ZZYO5qPY`)

1. Create an animated point cloud (`N` points, e.g., `N = 80` displaced with `Noise 4D`).
2. Generate all possible point pairs: `Mesh Line (Count = N * N)`.
   * Index A = `floor(Index / N)` (`Math: Divide` $\rightarrow$ `Floor`).
   * Index B = `Index mod N` (`Math: Modulo`).
3. Sample Position A and Position B from the point cloud using two `Sample Index (Vector)` nodes.
4. Compute `Distance` between A and B. Delete pairs where `Distance > Max_Dist` **OR** `Index A >= Index B` (eliminates self-connections and duplicate lines) via `Delete Geometry`.
5. Convert remaining points to 2-point edges: `Instance on Points` (`Curve Line`, `Start = 0`, `End = (0,0,1)`) $\rightarrow$ `Realize Instances` $\rightarrow$ `Set Position` (set `Endpoint Selection (Start)` to Pos A and `End` to Pos B via `Switch` / `Mix Vector`).
6. `Curve to Mesh` (`Radius = 0.005 m`) + `Join Geometry` with spheres instanced on the original point cloud.

---

### 4.12 Even/Odd & Interval Selections with `Modulo`

**Source:** Xan 3D – *Even and Odd and Advanced Selections with MODULO* (`https://www.youtube.com/watch?v=S-G5KElPC0w`)

* **Even vs. Odd Selection:** `Index` $\rightarrow$ `Math (Floored Modulo, 2)` $\rightarrow$ `Compare (Integer, Equal, 0)` selects all even elements (`0, 2, 4...`); `Equal, 1` (or `Not`) selects all odd elements (`1, 3, 5...`).
* **Every $N$-th Element / Patterns:** Set Modulo divisor to `N` (e.g., `4`). Use `Compare (Less Than, 2)` to create repeating `ON, ON, OFF, OFF` striped patterns.
* **Practical Uses:** Plug the Boolean directly into `Set Material (Selection)` for alternating dual-color grids, or into `Rotate Instances (Selection)` to spin even and odd rows in opposite directions.

---

### 4.13 Self-Building Procedural Surfaces (Tile/Face Assembly)

**Source:** MaxEdge – *Self-Building Surface Geometry Nodes Tutorial* (`https://www.youtube.com/watch?v=35AM0t-9XCg`)

1. Start with any quad mesh (`Grid` or architectural model) $\rightarrow$ `Split Edges` so every face is an independent polygon tile.
2. Compute a driver mask (`"build_fac"`, clamped `0..1`) from an animated `Empty` (`Geometry Proximity` $\rightarrow$ `Map Range` + slight `Noise`).
3. For each face (`Mesh Island` or `Scale Elements` / `Set Position`):
   * At `"build_fac" = 0`: Scale face to `0.0`, offset downward/outward along `Normal` (`-2.0 m`), and rotate by `90°` around its face center (`Vector Rotate` around `Position` captured on `Face` domain).
   * At `"build_fac" = 1`: Smoothly ease (`Float Curve` with slight overshoot) into exact resting position, rotation `0°`, and scale `1.0`.
4. Add `Solidify` (or `Extrude Mesh`) + `Bevel` so tiles appear as solid interlocking panels snapping into place.

---

## 5. Particles, Liquids, Bubbles & Crowds

### 5.1 Procedural Particle Flows (Simulation & Repeat Zones)

**Sources:** *Create Stunning Particle Effects* (`https://www.youtube.com/watch?v=OU3ucy2A-FA`), Ducky 3D – *Particle Flow in Blender 5.0* (`https://www.youtube.com/watch?v=5G2lV-pVPD0`), *Particle Flow Loop* (`https://www.youtube.com/watch?v=eBNolzjnHtE`), Esmiles – *Advanced Particle Effects Pt. 1* (`https://www.youtube.com/watch?v=s24HK5KQKoQ`), Sacoche Ito – *Super Easy Particle Animation* (`https://www.youtube.com/watch?v=szd4JbZWAd0`)

* **Simulation Zone Advection (`OU3ucy2A-FA`, `s24HK5KQKoQ`):**
  1. Emit new points each frame (`Distribute Points on Faces`, `Seed = Scene Time (Frame)`) and `Join Geometry` with existing points inside a `Simulation Zone`.
  2. Store `"velocity"` (Vector) and `"age"` (Float, incremented by `Delta Time` each frame).
  3. Add curl/turbulence force: `Noise Texture (4D)` $\rightarrow$ `Subtract (0.5)` $\rightarrow$ `Scale (Force)` $\rightarrow$ add to `"velocity"` $\rightarrow$ `Set Position (Offset = velocity * Delta Time)`.
  4. Delete dead particles (`age > Max_Lifetime` $\rightarrow$ `Delete Geometry`).
* **Repeat Zone Trails (`5G2lV-pVPD0`):** Inside a `Repeat Zone` (`Iterations = 15`), duplicate points and step them forward along a `Noise` vector field to generate instant non-simulated motion trails/ribbons.
* **Looping Particle Flow (`eBNolzjnHtE`, `szd4JbZWAd0`):** Move points along a `Curve` using `Sample Curve (Factor = Fraction(Random_Offset + Loop_Time))` + `Noise` offset, guaranteeing a 100% seamless loop without simulation caching.

---

### 5.2 Particles Following a Curve Path

**Source:** Xan 3D – *Particles Following a Path in Blender* (`https://www.youtube.com/watch?v=pGvoLVRu92E`)

* **Classic Particle System Method:** Create an emitter mesh + Particle System (`Gravity = 0`). Add a `Bezier Curve` (`Shift + A -> Curve -> Path`) and enable `Physics Properties -> Force Field -> Curve Guide` (`Minimum Distance` / `Kink` for swirl).
* **Geometry Nodes Method (modern):** `Sample Curve` (`Factor = Fraction(Scene Time * Speed + Random)`) + perpendicular `Noise` spread $\rightarrow$ `Instance on Points` (`Icosphere` with glowing `Emission` + `Compositor -> Glare (Bloom)`).

---

### 5.3 Particle & Collision Simulations (Simulation Nodes)

**Source:** Alaskan FX – *Particle and Collision Simulations* (`https://www.youtube.com/watch?v=Cm2juuIXhM4`)

1. Inside a `Simulation Zone`, update `"velocity"` with gravity `(0, 0, -9.81 * Delta Time)` and integrate `Position += velocity * Delta Time`.
2. **Collision Detection:** Use `Geometry Proximity` (or `Raycast` along `velocity` direction) against a collider object (`Object Info (Relative)`).
3. When `Distance < Particle_Radius` (or `Is Hit = True`):
   * Snap point back to surface (`Hit Position + Hit Normal * Radius`).
   * Reflect velocity: `Vector Math (Reflect)` using `velocity` and `Hit Normal`, then multiply by `Bounciness` (`0.6`) and apply `Friction` on the tangential component.

---

### 5.4 Procedural Crowds via CSV Import

**Source:** CGMatter – *Procedural Crowds* (`https://www.youtube.com/watch?v=bX9OjU3qT24`)

1. Use a Python script (or external crowd/boids simulator) to export per-frame agent positions, rotations, and animation phase into a `.csv` file.
2. In Blender 4.5+/5.0 Geometry Nodes, use the **`Import CSV`** node to read the table directly as a Point Cloud with named attributes (`x, y, z, rot, type`).
3. `Set Position` from CSV coordinates $\rightarrow$ `Instance on Points` using a Collection of low-poly/animated crowd characters (`Pick Instance = On`).

---

### 5.5 Liquid Gold & Liquid Metal Emerge

**Sources:** *I Turned Geometry Nodes Into Liquid Gold!* (`https://www.youtube.com/watch?v=exalG_IKZio`) & *Liquid Metal Emerge (Blender 5.0+)* (`https://www.youtube.com/watch?v=kp6QNm7wQBg`)

1. **Liquid Gold Surface (`exalG_IKZio`):** High-res mesh or `Points to Volume` $\rightarrow$ `Volume to Mesh` displaced by animated smooth `Noise Texture (4D, Detail = 1, Roughness = 0.3)` + `Blur Attribute (Position)` for surface tension. Shader: `Principled BSDF` (`Base Color = #FFD25A`, `Metallic = 1.0`, `Roughness = 0.08`).
2. **Liquid Metal Emerge (`kp6QNm7wQBg`):** Combine a rising base plane and the target hero model via `Mesh to SDF Grid` $\rightarrow$ `SDF Grid Boolean (Union)` with a `Smooth Minimum` radius (creates liquid meniscus bridges as the object emerges!) $\rightarrow$ `Grid to Mesh` $\rightarrow$ `Set Shade Smooth` + chrome shader.

---

### 5.6 Extreme Bubbles & Distance-Controlled Volume Bubbles

**Sources:** Default Cube – *EXTREME Bubbles* (`https://www.youtube.com/watch?v=V-Zg7z70TDU`) & Sacoche Ito – *Bubbles of Various Shapes* (`https://www.youtube.com/watch?v=v2UndisXfQU`)

1. **Volume Bubbles (`v2UndisXfQU`):** Target glass/liquid mesh $\rightarrow$ `Mesh to Volume` $\rightarrow$ `Distribute Points in Volume`.
2. Prevent bubbles poking outside the surface: `Geometry Proximity` (`Target = original Mesh`, `Faces`) $\rightarrow$ `Compare (Greater Than, Max_Radius)` $\rightarrow$ `Delete Geometry` (or clamp bubble `Scale` to `min(Random_Scale, Proximity_Distance)`).
3. **Organic Bubble Deformation (`V-Zg7z70TDU`):** Instance `Ico Spheres` $\rightarrow$ `Realize Instances` $\rightarrow$ `Set Position` with smooth `Noise (4D)` wobble.
4. **Soap/Glass Bubble Shader:** `Principled BSDF` (`Transmission = 1.0`, `Roughness = 0.02`, `IOR = 1.33`, `Coat Weight = 1.0` + `Layer Weight (Facing)` $\rightarrow$ rainbow `Color Ramp` into `Coat Tint` / `Specular Tint` for thin-film iridescence).

---

### 5.7 Sandify (Object-to-Sand Particles in Cycles)

**Source:** *Blender "Sandify" Geometry Node Demo/Setup* (`https://www.youtube.com/watch?v=TQ6hAPCfJjk`)

1. Convert any mesh to dense sand grains: `Mesh to Volume` $\rightarrow$ `Distribute Points in Volume` (`Density = 5,000+`) or `Distribute Points on Faces`.
2. Use `Set Point Radius (0.003 m)` (renders natively as fast sphere primitives in **Cycles** without instancing heavy meshes!).
3. Drive grain scatter/collapse using an animated `Empty` (`Geometry Proximity`) $\rightarrow$ `Set Position (Offset)` with downward `-Z` gravity and `Noise` drift, plus `Floor Clamp` (`Math: Maximum` on `Z = 0.0`) so fallen sand piles up on the ground plane.

---

### 5.8 Curl Noise Flow Fields for Lines & Particles (Blender 5.0+ Volume Grids)

**Source:** 3D Singh VFX – *Curl Noise with Blender 5.0's New Volume Grid Nodes* (`https://www.youtube.com/watch?v=L6ACHU7zIWI`)

1. **Build a Divergence-Free Curl Vector Grid:** Create a 3D `Vector Grid` (`Field to Grid` populated with `Noise Texture (Color)`).
2. Pass the vector grid into Blender 5.0's **`Grid Curl`** node (computes $\nabla \times \vec{F}$ directly on the voxel grid, guaranteeing smooth swirling vortices where particles never clump or explode!).
3. **Visualize with Streamlines (`Repeat Zone`):** Start with seed points, inside a `Repeat Zone` (`Iterations = 30`) `Extrude Mesh` (vertices) along `Sample Grid (Curl_Grid)` $\times \text{Step\_Size}$ $\rightarrow$ `Mesh to Curve` $\rightarrow$ `Curve to Mesh`.
4. **Visualize with Particles (`Simulation Zone`):** Sample `Curl_Grid` at each particle's `Position` every frame to update velocity and advect swirling particle streams.

---

### 5.9 Liquid Glass Molecules (Blender 5.0+ Volume Grids)

**Source:** 3D Singh VFX – *Liquid Glass Molecules - Procedural FX with Volume Grid Nodes in Blender 5.0* (`https://www.youtube.com/watch?v=kUZPzOByQW4`)

1. Generate animated molecular nodes (clustered points displaced by `Noise 4D` or `Simulation Zone` attraction/repulsion).
2. Convert points into a smooth Signed Distance Field (`Points to SDF Grid` or `Points to Volume` $\rightarrow$ `SDF Grid`).
3. Apply **`SDF Grid Filter`** (`Gaussian` / `Mean` smoothing) to create silky liquid tension bridges between nearby atoms, then convert to geometry via `Grid to Mesh` + `Set Shade Smooth`.
4. **Liquid Glass Shader (Cycles):** `Principled BSDF` (`Transmission Weight = 1.0`, `Roughness = 0.02`, `IOR = 1.45`, subtle `Dispersion` or tinted `Volume Absorption`) with studio rim lights for crisp refractive caustics.

---

## 6. Destruction, Disintegration, Melting, Cloth & Physics

### 6.1 Dissolve & Disappearing Proximity Effects

**Sources:** CG Boost / ldm – *Dissolve Effect* (`https://www.youtube.com/watch?v=K28kG_HDOd0`), Sacoche Ito – *Disappearing Animation* (`https://www.youtube.com/watch?v=yAiuSlg74z8`) & *Beginner's Guide to Disappearing Effects* (`https://www.youtube.com/watch?v=DOGPNYvp6pQ`)

1. Place an animated `Empty` (controller) moving through the object.
2. **Instance/Face Scale-Down (`DOGPNYvp6pQ`, `yAiuSlg74z8`):** `Split Edges` (or `Instance on Points`) $\rightarrow$ `Geometry Proximity` (`Empty`) $\rightarrow$ `Map Range` (`From Min = 0.5`, `From Max = 2.0`, `To Min = 0.0`, `To Max = 1.0`, `Clamp = On`). Multiply with `Noise Texture` for organic edge breakup $\rightarrow$ `Scale Elements` / `Instance Scale`.
3. **VFX Dissolve (`K28kG_HDOd0`):** Delete faces where `Proximity + Noise < Threshold` (`Delete Geometry`). Simultaneously isolate the narrow transition band (`0.0 < Value < 0.15`) to spawn glowing ember particles (`Distribute Points on Faces` + upward `Simulation Zone` velocity) and drive a burnt emissive rim in the shader via `Store Named Attribute`.

---

### 6.2 Pixel Dissolve & Particle Disintegration Simulation

**Sources:** 3D Singh VFX – *Pixels Dissolve Effect* (`https://www.youtube.com/watch?v=14Vr-Waaazk`) & Alaskan FX – *Particle Disintegration Simulation* (`https://www.youtube.com/watch?v=xlVuIh3td9g`)

* **Pixel Dissolve (`14Vr-Waaazk`):** `Mesh to Volume` $\rightarrow$ `Distribute Points in Volume` (or `Volume to Mesh` voxelized grid) $\rightarrow$ `Instance on Points (Cube, Size = 0.03 m)`. Use an animated `Empty` (`Proximity`) to push voxels away with `Set Position (Offset)` + `Noise` and shrink `Scale` to `0`.
* **Thanos-Style Disintegration (`xlVuIh3td9g`):**
  1. Transfer `Base Color` / UV from original mesh onto distributed surface points (`Capture Attribute` / `Sample Nearest Surface`).
  2. Inside a `Simulation Zone`, check `Proximity` to an animated Empty. Once a point crosses the threshold, set boolean attribute `"active" = True`.
  3. While `"active"`: accelerate point with wind vector + `Noise Texture (4D)` curl, increment `"age"`, and shrink `Scale` to `0` before deleting. Delete the corresponding original mesh faces using the same proximity mask.

---

### 6.3 Simple Destruction & Collapse Animations

**Sources:** Sacoche Ito – *Simple Destruction Effect* (`https://www.youtube.com/watch?v=LMz-h5mcDH4`) & *Collapse Animations* (`https://www.youtube.com/watch?v=0OoY7xG9vjE`)

1. Pre-fracture the mesh using Blender's **Cell Fracture** add-on (or `Split Edges` on a triangulated/Voronoi-cut mesh) and place chunks in a Collection (or single mesh with `Mesh Islands`).
2. In Geometry Nodes, evaluate each chunk's center via `Mesh Island` / `Accumulate Field` (or `Collection Info` instances).
3. Drive fall timing with an animated `Empty` (`Proximity` + `Noise`). Once triggered, calculate local fall time $t = \max(0, \text{Time} - t_{\text{trigger}})$:
   * `Offset Z` = $-\frac{1}{2} g t^2$ (clamped at floor `Z = 0`).
   * `Rotation` = `Random Axis` $\times t \times \text{Spin\_Speed}$ (stops when hitting floor).

---

### 6.4 Interactive Bullet Holes & Rip/Tear Effects

**Sources:** MaxEdge – *Animated Interactive Bullet Holes* (`https://www.youtube.com/watch?v=rF-ZSxUKpf8`) & *Rip & Tear* (`https://www.youtube.com/watch?v=soBcBuoCCPY`)

* **Interactive Bullet Holes (`rF-ZSxUKpf8`):**
  1. High-res wall/metal plate + Collection of animated bullet `Empties`.
  2. `Geometry Proximity` (`Target = Bullets`). Delete faces inside `Distance < Hole_Radius`.
  3. For vertices in the rim ring (`Hole_Radius < Distance < Rim_Radius`), push vertices outward along the bullet impact direction + radial normal + `Voronoi` jagged noise to form bent metal/crater lips.
* **Rip & Tear (`soBcBuoCCPY`):** Draw a tear curve across a dense cloth/paper `Grid`. Use `Geometry Proximity` to the tear curve to `Split Edges` along the seam, then push vertices on the left and right sides apart using the cross product of `Curve Tangent` and `Surface Normal`, adding curl and frayed edge noise.

---

### 6.5 Procedural Stylized Explosion

**Source:** *Procedural Stylized Explosion C (Geo Nodes 4.1)* (`https://www.youtube.com/watch?v=lKNlezot7Rs`)

1. Inside a `Simulation Zone` (or keyframed `Time` driver), emit clustered spheres/points expanding radially outward with drag (`velocity *= 0.92`) and upward buoyancy (`+Z`).
2. Convert points to billowing anime/stylized clouds: `Points to Volume` $\rightarrow$ `Volume to Mesh` (or instanced displaced `Ico Spheres` with `Noise 4D` scrolling outward).
3. **Stylized Fire/Smoke Shader:** Drive `Color Ramp (Constant)` (White core $\rightarrow$ Yellow $\rightarrow$ Orange $\rightarrow$ Dark Purple/Gray smoke) using `Attribute ("age")` + `Layer Weight (Facing)` so shadows turn into crisp cel-shaded smoke puffs.

---

### 6.6 Procedural Melting (Geo Nodes, Simulation Nodes & Blender 5.0+ Volume Grids)

**Sources:** Alaskan FX – *Melt ANYTHING with Geometry Nodes* (`https://www.youtube.com/watch?v=KyXBggLbflQ`), Esmiles – *Melt Objects using Simulation Nodes* (`https://www.youtube.com/watch?v=YekqoG3i258`), Bradley Animation – *\[Tut\] Melting Object using Volume Grid - Blender 5.0+* (`https://www.youtube.com/watch?v=xm3qeNCnRRI`)

1. **Non-Simulated Geo Nodes Melt (`KyXBggLbflQ`):**
   * Subdivide/Remesh object. Slide vertices downward (`Set Position`, `Offset Z = -Melt_Amount * Noise`).
   * **Puddle Spread:** Whenever `Position Z < Floor_Z`, clamp `Z` to `Floor_Z` (`Math: Maximum`) and push vertices radially outward (`Position XY` normalized $\times$ excess melt depth) to form an expanding puddle, then pass through `Mesh to Volume` $\rightarrow$ `Volume to Mesh`.
2. **Simulation Nodes Melt (`YekqoG3i258`):** Store `"temperature"` (heated by proximity to a heat source/torch). Where `temperature > threshold`, vertices drip along `-Z` each frame, clamp at floor, and spread outward using `Blur Attribute (Position)` for viscosity.
3. **Blender 5.0+ Volume Grid / SDF Melt (`xm3qeNCnRRI`):**
   * Convert any object to an SDF grid (`Mesh to SDF Grid`) and construct a vertical/heat falloff gradient via `Field to Grid`.
   * Inside a `Simulation Zone`, advect the SDF grid downward (`-Z`) AND outward along the **horizontal SDF Grid Gradient** (`Grid Gradient` with `Z = 0`) near the floor plane—creating hyper-smooth, self-merging melted wax/ice puddles without topology stretching. Convert back via `Grid to Mesh` + `Set Shade Smooth`.

---

### 6.7 Advanced Cloth Tearing Simulations (Blender 5.2)

**Sources:** CG Geek – *Advanced Cloth Tearing Simulations* (`https://www.youtube.com/watch?v=IreJo2qQToY`) & *Cloth Tearing in Blender 5.2* (`https://www.youtube.com/watch?v=0s19iGLgSVE`)

1. Subdivide a cloth `Grid` (pin top vertices via `Vertex Group` or Boolean attribute `"pinned"`).
2. Inside a `Simulation Zone` (or Blender 5.2 Cloth Dynamics solver):
   * Compute spring forces between connected vertices (`Edges of Vertex`) using rest length $L_0$ vs. current edge length $L$.
   * **Tearing Condition:** Measure edge strain $\varepsilon = L / L_0$. If $\varepsilon > \text{Tear\_Threshold}$ (e.g., `1.35`), feed that edge selection into **`Split Edges`** inside the `Simulation Zone`!
   * Integrate gravity + damping + collision (`Geometry Proximity` against a moving projectile/sword) so the cloth rips dynamically on impact.

---

### 6.8 Simulation Nodes Shrinkwrap / Vacuum Seal

**Source:** Default Cube – *It's NOW Possible (Simulation Nodes Shrinkwrap)* (`https://www.youtube.com/watch?v=mnSg5iOS4QU`)

1. Enclose a target object inside a dense `Ico Sphere` / `Cube` (the plastic wrap).
2. Inside a `Simulation Zone`:
   * Move every vertex slightly inward toward the target (`Geometry Proximity (Position) - Position` $\times 0.1$).
   * Apply `Blur Attribute (Position, Iterations = 2)` every frame to maintain tension/smooth folds.
   * **Collision Clamp:** Prevent vertices from entering the target mesh using `Raycast` / `Geometry Proximity` (`Distance < 0.005 m` $\rightarrow$ freeze or project onto `Hit Position + Normal * 0.005`). Result: Realistic vacuum-sealed plastic with natural bridging folds across cavities.

---

### 6.9 Balloon Inflation & Compression (Cloth vs. Geometry Nodes)

**Sources:** Sacoche Ito – *Inflating Balloon Animation (No Geo Nodes)* (`https://www.youtube.com/watch?v=RQ4cJaxXxfw`) & *Balloon Inflation Using Geometry Nodes* (`https://www.youtube.com/watch?v=wYCvEPjCnjU`)

* **Classic Cloth Physics Method (`RQ4cJaxXxfw`):**
  1. Scatter deflated balloon meshes via Particle System (`Make Instances Real`, `Ctrl + A -> Apply Scale`).
  2. Enable `Physics -> Cloth`: turn **on** `Pressure` (`Pressure = 3.0` to `8.0`, animated from `0`), `Gravity = 0` (or `-0.2` for helium), and enable `Self Collisions` + `Object Collisions`. Balloons inflate and squish tightly against each other.
* **Geometry Nodes Method (`wYCvEPjCnjU`):** Inside a `Simulation Zone`, push vertices outward along `Normal` (`Pressure`) while pushing back any vertex whose `Geometry Proximity` to neighboring islands is `< 0.01 m`, combined with `Blur Attribute (Position)` to simulate elastic rubber compression.

---

### 6.10 CNC Milling Shavings Simulation

**Source:** Prince Eagle – *CNC Milling Shavings in Blender* (`https://www.youtube.com/watch?v=urJNDGf5-0Q`)

1. Animate the CNC toolpath curve and milling bit along the metal workpiece.
2. **Material Removal:** Use `Mesh Boolean (Difference)` (or `SDF Grid Boolean`) subtracting the swept tool path from the metal block.
3. **Flying Metal Shavings (`Simulation Zone`):** At the live contact point between bit and block, emit tiny curled metal chip instances (`Spiral` / twisted `Grid` strips) with tangential velocity derived from the spindle rotation + random spread, gravity, and `Geometry Proximity` bounce collisions against the workpiece and CNC table.

---

### 6.11 Press / Squish Against Surfaces (Soft Collision Constraint)

**Source:** Robbie Tilton – *Press against surfaces with Geometry Nodes* (`https://www.youtube.com/watch?v=Dj-2xCb_GKs`)

1. Take a deformable hero mesh (e.g., dense `UV Sphere`) and a wall/glass collider (`Object Info (Relative)`).
2. **Detect Penetration:** Use **`Raycast`** (shooting rays from each vertex along the press direction or `-Normal`) OR `Geometry Proximity` + `Dot Product` between `(Position - Closest_Pos)` and `Collider_Normal` to identify vertices that have crossed behind the collider boundary.
3. **Constrain & Bulge:**
   * Snap penetrating vertices strictly onto the collider's `Hit Position` (`Set Position`).
   * **Optional Volume-Preserving Bulge:** Measure penetration depth (`Distance`) and push nearby non-penetrating rim vertices slightly outward along their `Normal` (smoothed with `Blur Attribute (Position)`) for a convincing soft-body squish against glass.

---

## 7. Audio Visualizers, Procedural Lighting & Lightning VFX

### 7.1 Geometry Nodes Audio Visualizer

**Source:** Kaizen Tutorials – *Geometry Nodes based Audio Visualizer* (`https://www.youtube.com/watch?v=8jq9iqjSpuE`)

1. **Bake Audio to Float:** Add `.mp3`/`.wav` in **Video Sequencer**. In Geometry Nodes, create a `Float` Group Input named `"Audio"`, keyframe it (`I`) at Frame 1, open **Graph Editor** $\rightarrow$ `Channel -> Sound to Samples` (3.x: `Key -> Bake Sound to F-Curves`, `50–200 Hz` for bass).
2. **Displacement:** `Grid (50 x 50)` $\rightarrow$ `Set Position (Offset Z)` driven by `Noise Texture (4D, W = Time * 0.3)` $\times$ `Group Input (Audio) * 3.0`.
3. **Radial Falloff:** Multiply `Offset Z` by `Vector Math (Distance)` from a center `Empty` $\rightarrow$ `Map Range (0..4.5 -> 1..0, Clamp)`.
4. **Height-Scaled Instances & Random Color:** `Instance on Points (Cube)` with `Scale Z` driven by `Position Z -> Map Range (0..1.5 -> 0.2..3.0)`. In Shader Editor (before any `Realize Instances`): `Object Info (Random)` $\rightarrow$ `Color Ramp (Constant)` $\rightarrow$ `Emission`.

---

### 7.2 Particle Simulation Audio Visualizer

**Source:** Dentechs – *Particle Sim Audio Visualizer* (`https://www.youtube.com/watch?v=5J9J03gl0zE`)

1. Create an emitter sphere with a `Particle System` (or `Simulation Zone` emitter) and a `Turbulence` + `Force` field at the center.
2. Keyframe the `Force Field (Strength)` (and/or `Turbulence Size`) and run `Sound to Samples` / `Bake Sound to F-Curves` on it so bass hits blast particles outward in shockwaves.
3. Add a `Drag` force field (`1.0–2.0`) so particles slow down between beats. Render with glowing emissive spheres + `Compositor -> Glare`.

---

### 7.3 Drawing with Light (Procedural Cycles Gobos / Projectors)

**Source:** Curtis Holt – *How to Draw with Light in Blender!* (`https://www.youtube.com/watch?v=F1Ge35a63tQ`)

1. Switch Render Engine to **`Cycles`** (Light Shader Nodes do not work in EEVEE).
2. Add a `Spot` (or `Area`) light, set `Power = 1000 W`, and make `Radius = 0.01 m` (or `Area Spread = 15°`) for razor-sharp projection. Click **`Use Nodes`**.
3. In Shader Editor (for the Light): `Texture Coordinate (Normal)` (for `Spot`) $\rightarrow$ `Mapping` $\rightarrow$ `Wave / Voronoi / Noise Texture` $\rightarrow$ `Color Ramp`.
4. Multiply by a soft vignette (`Gradient Texture (Quadratic Sphere)`) $\rightarrow$ `Emission (Color / Strength)` $\rightarrow$ `Light Output`.

---

### 7.4 Procedural Branching Lightning & Thunderstorms

**Sources:** Joey Carlino – *Realistic Lightning with Geometry Nodes* (`https://www.youtube.com/watch?v=r_J8i1eChBs`) & SDIGOUCH – *Lightning thunderstorm Curve Geometry Nodes* (`https://www.youtube.com/watch?v=k_Bk-d3Lwzo`)

1. **Main Bolt:** Start with a `Curve Line` (or hand-drawn Bezier curve) $\rightarrow$ `Resample Curve (Length = 0.1 m)`.
2. **Jagged Distortion:** `Set Position (Offset)` using `Noise Texture (4D, Detail = 6, Roughness = 0.7)` $\rightarrow$ `Subtract (0.5)` $\times$ `Spline Parameter (Factor)` bell curve (keeps start and impact endpoints pinned!).
3. **Recursive Sub-Branches (2–3 Layers):**
   * Branch off the main curve with `Instance on Points` (sparse random `Selection`, excluding endpoints) instancing smaller `Curve Lines` angled downward (`Random Rotation` around the main bolt's `Curve Tangent`).
   * `Realize Instances`, apply finer `Noise` distortion, and repeat once more for tiny third-level forks.
4. **Taper, Strike Animation & Glow:**
   * Taper thickness with `Set Curve Radius` (`Spline Parameter (Factor)` $\rightarrow$ `Map Range (1.0 -> 0.0)` for pointy tips) $\rightarrow$ `Curve to Mesh (Curve Circle)`.
   * Animate the strike in `3–6 frames` using `Trim Curve` (`End`: `0` $\rightarrow$ `1`), flash `Emission Strength` (`50–200`, pale blue-white `#B5DCFF`) on impact, and add `Compositor -> Glare (Fog Glow)`.

---

## 8. Geometry Nodes Core Foundations & Compilations

### 8.1 Geometry Nodes Beginner Fundamentals & Workouts

**Sources:** *Geometry Nodes for Beginners* (`https://www.youtube.com/watch?v=188IeRY-ch0`) & Sacoche Ito – *Geometry Nodes Workout* (`https://www.youtube.com/watch?v=sD4vKfsvsf4`)

* **Core Mental Model (Fields & Domains):** Geometry flows left-to-right (green sockets); **Fields** (diamond sockets) are lazy functions evaluated on the target node's **Domain** (`Point`, `Edge`, `Face`, `Face Corner`, `Spline`, `Instance`).
* **Essential 5-Node Starter Loop:** `Primitive (Grid/Curve)` $\rightarrow$ `Distribute Points` $\rightarrow$ `Set Position` (driven by `Noise` + `Scene Time`) $\rightarrow$ `Instance on Points` $\rightarrow$ `Set Material`.
* **Debugging:** Press `Ctrl + Shift + Click` on any node to attach a `Viewer` node and inspect exact attribute values in the **Spreadsheet** editor.

---

### 8.2 Top Essential Geometry Node Setups (Compilations)

**Sources:** CG Cookie – *Top 8 Geometry Node Setups* (`https://www.youtube.com/watch?v=UdSg0X0G4k0`) & BlenderVitals – *5 Geometry Node Setups To Level Up Scenes* (`https://www.youtube.com/watch?v=a1drE8V2Yl0`)

1. **Camera-Frustum Culling (Performance):** Only scatter grass/rocks visible to the camera by projecting points into camera space or using `Raycast` / `Field of View` angle checks to delete off-screen instances.
2. **Surface Scattering with Slope & Height Masks:** `Normal -> Separate XYZ (Z) > 0.7` AND `Position Z` range for realistic foliage/snow distribution.
3. **Procedural Cables / Pipes:** Draw Bezier curves $\rightarrow$ `Resample` $\rightarrow$ `Catenary` sag $\rightarrow$ `Curve to Mesh`.
4. **Object-to-Object Proximity Blending:** Scale down or push aside grass/debris around footsteps, roads, or hero assets using `Geometry Proximity`.
5. **Procedural Array Along Curve:** `Resample Curve (Length = Asset_Width)` $\rightarrow$ `Instance on Points` with `Curve Tangent -> Align Rotation to Vector` for fences, bridges, and chains.

---

### 8.3 Mastering Geometry Nodes & Major Architecture Updates (Blender 4.4–5.0)

**Sources:** Yesway – *Watch This If You Want to be Better at Geo Nodes* (`https://www.youtube.com/watch?v=OfHgxVN-2iA`) & Default Cube – *A BIG change in Geometry Nodes* (`https://www.youtube.com/watch?v=GvP5xV_et28`)

* **Modular Node Groups (`Ctrl + G`):** Package reusable math (e.g., Remap, Catenary, Radial Falloff, Edge Mask) as Assets in your Asset Browser so you never rebuild boilerplate math.
* **Index & Attribute Mastery (`OfHgxVN-2iA`):** Combine `Accumulate Field`, `Evaluate at Index`, and `Sample Index` to let elements communicate with their neighbors (essential for dominoes, chains, and custom layouts).
* **Modern Blender 4.4–5.0 Features (`GvP5xV_et28`):**
  * **Closures / Bundles / Volume Grids / For Each Element Zone:** Replace slow manual loops with `For Each Element` zones (processes each island/instance cleanly in parallel) and use native SDF Volume Grids for boolean-free organic modeling.

---

### 8.4 Understanding the `Repeat Zone` via Procedural Sagging Curves

**Source:** darkokubra – *What is the Repeat Zone in Blender Geometry Nodes?* (`https://www.youtube.com/watch?v=4C9msC_VvRQ`)

* **Mental Model:** Unlike a `Simulation Zone` (which steps across **timeline frames**), a `Repeat Zone` executes $N$ iterations **within a single frame**, passing modified geometry/values from the `Repeat Output` back into the `Repeat Input`.
* **Practical Build (Hanging Wires / Chains / Vines):**
  1. Take a base curve and feed it into a `Repeat Zone` (`Iterations = Number of hanging cables`).
  2. Inside the zone: use `Sample Curve` with two `Random Value` factors (seeded by the `Iteration` counter) to pick two anchor points $A$ and $B$ along the base curve.
  3. Create a `Curve Line` from $A$ to $B$, `Resample Curve (16)`, sag its midpoint downward in `-Z` (`Spline Parameter (Factor)` $\rightarrow$ U-shaped `Float Curve`), and merge it into the accumulated geometry via `Join Geometry` $\rightarrow$ `Repeat Output`.