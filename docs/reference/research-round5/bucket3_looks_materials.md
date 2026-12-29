# Bucket 3: looks and materials for 3D text

Scope: procedural materials and looks that a text tool ships as presets or as a layer stack, Blender 4.2 to 5.2
(EEVEE and Cycles), how they are organised elsewhere, and which packs are free to reuse. Guide sections 1.1, 1.5,
1.10 and 2.1 to 2.9.

"5.2 check" says how node existence was verified: the 5.2 manual page, or the source clone at tag `v5.2.0`
(`source/blender/...`). Manual pages were read with curl (WebFetch gets 403 from docs.blender.org).

## A finding about this repository first

`.ET Animation` (`src/easytext_build/groups/et_animation.py`, frame "Apply") runs Remove Named Attribute
`et_*` (Wildcard) on the finished mesh unless "Keep Helper Attributes" is on. So a material that reads
`et_char_index`, `et_face_group` or `et_weight` gets zeros by default. Look attributes need a name outside that
wildcard (for example `etm_*`) or a narrower removal. This also affects the planned `et_color` / `et_alpha` /
`et_layer` (docs/08, L4 and M1). Verified by reading the group builder, not by rendering.

## Hits

### H1. Attribute node - https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/attribute.html - Blender manual
- Version: 5.2; 5.2 check: this page and `source/blender/nodes/shader/nodes/node_shader_attribute.cc`.
- What and how: types Geometry, Object, Instancer, View Layer; outputs Color, Vector, Factor, Alpha. Instancer
  looks in particle settings, then Geometry Nodes instance attributes (innermost first, at most 4 instancing
  layers), then the instancer object, then falls back to Object. A missing Object-type attribute gives 0 on all sockets.
- Gives: looks and materials. Realized text uses type Geometry; unrealized letter instances need type Instancer,
  so one preset material cannot serve both without two Attribute nodes.
- Effort S. Adopt: keep the text realized for materials and use type Geometry; Object type for per-text-object
  globals (accent colour) without new material copies.

### H2. EEVEE limitations - https://docs.blender.org/manual/en/5.2/render/eevee/limitations/limitations.html - Blender manual
- Version: 5.2.
- What and how: "Only 14 attributes from Geometry Nodes are supported in a material". Also: screen-space tracing
  sees only what is on screen; Blended materials are not raytraced; volumes do not show in reflections.
- Gives: looks and materials, builder. Hard budget for the attribute contract between nodes and materials.
- Effort S. Adopt: pack values (one vector or colour attribute for several scalars) and add a verify check that no
  shipped material reads more than about 8 attributes.

### H3. Apply materials to different facets (Apple Motion) - https://help.apple.com/motion/mac/5.3/en.lproj/motn80451bae.html - product manual
- Version: not Blender.
- What and how: 3D text has five facets (Front, Front Edge, Side, Back Edge, Back), shown as five preview
  thumbnails; facets can be linked so one edit changes several; "one material for all" is the default.
- Gives: add-on and Easy Mode UI, text mesh.
- Effort M. Adopt: Front / Front Bevel / Side / Back Bevel / Back with thumbnails and a link toggle. Our face
  groups are 0 side, 1 front, 2 back, 3 bevel, 4 plate, so the two bevels would need to be split.

### H4. Material layers in Apple Motion - https://help.apple.com/motion/mac/5.3/en.lproj/motnc35e0c9f.html (overview: https://help.apple.com/motion/mac/5.3/en.lproj/motn6ba357f2.html) - product manual
- Version: not Blender.
- What and how: a material is a stack of typed layers: substance (wood, plastic, metal), paint, finish, distress;
  reorderable, each can be toggled. Example preset "Golf Ball" = plastic substance + polish + dirt + bumps.
- Gives: looks and materials, add-on UI. The most beginner-readable layer model found.
- Effort L. Adapt: fixed stack order Substance, Paint (colour, gradient), Finish (coat, film, roughness), Wear
  (dirt, chips, dust), Emit. A preset is data (which layer, which values), not a new node tree.

### H5. Preset materials vs. text styles (Apple Motion) - https://help.apple.com/motion/mac/5.3/en.lproj/motnda48fb31.html - product manual
- Version: not Blender.
- What and how: material presets are grouped in categories, show a rotating preview before applying, can be
  dragged on text; "text styles" are a separate level that also sets font and depth.
- Gives: preset organisation.
- Effort M. Adopt: two levels, Material preset (one zone) and Look (all zones, profile, lights, camera), in line
  with docs/08 "Look presets and a gallery".

### H6. EEVEE material settings - https://docs.blender.org/manual/en/5.2/render/eevee/material_settings.html - Blender manual
- Version: 5.2 (the EEVEE rewrite dates from 4.2, see https://developer.blender.org/docs/release_notes/4.2/eevee_migration/).
- What and how: render method Dithered (raytracing and passes work, hashed transparency) or Blended (coloured
  transparency, no raytracing, sorting problems); "Raytraced Transmission" switch; Thickness output of Material
  Output (object space, 0 = single interface), used by refraction, translucency, SSS.
- Gives: glass and frosted presets, and per-letter fade.
- Effort S. Adopt: a glass preset is a material plus settings: Dithered, Raytraced Transmission on, Thickness
  linked to the text depth, scene raytracing on. Fade by Dithered alpha.

### H7. Glare node - https://docs.blender.org/manual/en/5.2/compositing/types/filter/glare.html - Blender manual
- Version: 5.2; 5.2 check: `source/blender/nodes/composite/nodes/node_composite_glare.cc` (types Bloom, Ghosts,
  Streaks, Fog Glow, Simple Star, Sun Beams, Kernel).
- What and how: inputs Type and Quality, Highlights (Threshold, Smoothness, Clamp Maximum), Strength, Saturation,
  Tint, Size; extra outputs Glare and Highlights.
- Gives: neon and chrome looks. EEVEE has no render-setting bloom since 4.2, so a "glow" preset must build a
  compositor group. Since 5.0 the compositing tree is its own data block
  (https://developer.blender.org/docs/release_notes/5.0/compositor/), so the add-on code differs between 4.x and 5.x.
- Effort M. Adopt: one ".ET Glow" compositor group (Bloom for neon, Streaks for chrome glints) switched on by the
  Look, with viewport compositing enabled by the add-on (viewport option: unverified here).

### H8. Metallic BSDF - https://docs.blender.org/manual/en/5.2/render/shader_nodes/shader/metallic.html - Blender manual
- Version: added in 4.3 (https://developer.blender.org/docs/release_notes/4.3/rendering/), so NOT in 4.2;
  5.2 check: `node_shader_bsdf_metallic.cc`.
- What and how: F82 Tint (Base Color, Edge Tint) or Physical Conductor (IOR, Extinction). The page gives values:
  gold base 1.000, 0.735, 0.353 / edge 0.993, 1.000, 1.000; aluminium 0.911, 0.912, 0.917 / 0.848, 0.877, 0.916;
  copper 0.972, 0.694, 0.486 / 0.961, 0.969, 0.942; titanium 0.617, 0.576, 0.540 / 0.695, 0.726, 0.770.
  Anisotropy and Rotation are Cycles only; EEVEE remaps the conductor mode to F82.
- Gives: gold, chrome, copper, titanium presets with measured colours.
- Effort S. Adopt the colour values; use Principled (metallic 1, Specular Tint as edge colour) if 4.2 must work.

### H9. Principled BSDF - https://docs.blender.org/manual/en/5.2/render/shader_nodes/shader/principled.html - Blender manual
- Version: 5.2; 5.2 check: `node_shader_bsdf_principled.cc`.
- What and how: layers base, thin film, coat, sheen, emission under coat and sheen. Anisotropy, Anisotropic
  Rotation, Thin Film, diffuse Roughness are marked Cycles Only. New boolean "Thin Wall" (5.2 only, see
  https://developer.blender.org/docs/release_notes/5.2/rendering/); in EEVEE set Thickness 0 and Slab.
- Gives: brushed metal, holographic foil, felt (sheen), coated neon glass.
- Effort S. Adapt: brushed metal and holographic presets need an EEVEE fallback (stretched noise on roughness and
  bump for brushed; a ramp over Layer Weight Facing for foil). Do not rely on Thin Wall below 5.2.

### H10. Views: AgX, Standard, PBR Neutral - https://docs.blender.org/manual/en/5.2/render/color_management/displays_views.html - Blender manual
- Version: 5.2 (Khronos PBR Neutral exists since 4.2).
- What and how: AgX "desaturates highly exposed colors"; Standard does no extra conversion, used for
  non-photorealistic results; Khronos PBR Neutral keeps sRGB base colours faithful under grey lighting.
- Gives: every Look. The same neon or brand colour looks pale under AgX.
- Effort S. Adopt: a Look stores its view transform (flat/gradient/toon: Standard; product: PBR Neutral;
  photoreal: AgX). Show it in the UI because it changes the whole scene.

### H11. Closures, bundles, repeat and menu switch in shaders - https://developer.blender.org/docs/release_notes/5.0/rendering/ (concept: https://code.blender.org/2025/08/bundles-and-closures/) - developer docs
- Version: 5.0 and later; NOT in 4.2/4.5. 5.2 check: release note and blog; shader nodes not grepped.
- What and how: shader groups can take a closure (injected nodes) and bundles (many values in one link); Menu
  Switch and Repeat Zone work in shaders; new Radial Tiling node (`node_shader_radial_tiling.cc`).
- Gives: a layer stack as chained ".ET Layer" groups passing one bundle (colour, roughness, metallic, emission,
  height, mask), with a closure as the user's own mask or pattern.
- Effort L. Note for now; adopt if the lowest target is 5.0+ (docs/03 targets 5.2). Menu Switch is usable at once.

### H12. Raycast node - https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/raycast.html - Blender manual
- Version: 5.1 and later (https://developer.blender.org/docs/release_notes/5.1/eevee/); precision improved in 5.2.
  5.2 check: `node_shader_raycast.cc`.
- What and how: Position, Direction, Length, "Only Local"; outputs Is Hit, Self Hit, Hit Distance, Hit Normal.
  EEVEE is screen-space only and returns no attributes at the hit.
- Gives: inner outline, contact darkening between letters, NPR edge lines.
- Effort M. Note: view dependent in EEVEE, so flicker risk in animation; geometry masks are safer for wear.

### H13. Shader to RGB - https://docs.blender.org/manual/en/5.2/render/shader_nodes/converter/shader_to_rgb.html - Blender manual
- Version: 5.2, EEVEE only; 5.2 check: `node_shader_shader_to_rgb.cc`.
- What and how: converts a lit shader to colour, then a Color Ramp gives toon bands. BSDFs before it are
  invisible to screen-space reflection and SSS; bad in render passes.
- Gives: toon preset.
- Effort S. Adapt: ship it marked "EEVEE only"; for Cycles use an unlit ramp over dot(normal, fixed light vector).

### H14. Bevel node (with Ambient Occlusion) - https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/bevel.html and https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/ao.html - Blender manual
- Version: 5.2; `node_shader_bevel.cc`, `node_shader_ambient_occlusion.cc`.
- What and how: Bevel is Cycles only and very expensive; AO has Distance, Inside and Only Local (Only Local is
  Cycles only).
- Gives: wear and crevice dirt. Our own geometry is better: the text has a real bevel, and Mesh Bevel has outputs
  Vertex Face, Edge Face, Outer Edge, Mid Edge (`node_geo_mesh_bevel.cc`).
- Effort M. Adopt: bake "edge" (1 on bevel faces) and "cavity" (near inner corners of the outline) masks in
  Geometry Nodes, break them up with noise in the shader. Same result in both engines.

### H15. Essentials material assets in 5.2 - https://studio.blender.org/blog/new-training-customizing-material-assets/ (also https://developer.blender.org/docs/release_notes/5.2/assets/) - vendor blog and developer docs
- Version: 5.2.
- What and how: 5.2 brings procedural material assets in the Online Essentials library, downloaded on demand with
  Allow Internet Access on; 5.2 also adds remote asset libraries. The training covers node groups, bundles,
  closures (mostly paid: https://studio.blender.org/training/customizing-material-assets/).
- Gives: a free source of materials and a reference for their structure. Licence of the Essentials materials:
  unverified here.
- Effort S. Note: do not depend on online assets; let the user's own or Essentials materials drop into any zone.

### H16. Asset catalogs - https://docs.blender.org/manual/en/5.2/files/asset_libraries/catalogs.html - Blender manual
- Version: 5.2.
- What and how: nested catalogs independent of file layout; one catalog per asset; catalog hierarchy builds the
  Add menus.
- Gives: preset browser and library. Effort S. Adopt: catalogs `Easy Text/Looks`, `/Materials/Metal|Glass|Glow|
  Stylized`, `/Wear`; ship the catalog file with the asset file.

### H17. Charge Open Movie Library - https://studio.blender.org/blog/charge-assets-went-cc-0/ - vendor blog, CC0
- Version: installs as an asset library in 5.3 or later (the files themselves not checked).
- What and how: CC0 production library with procedural rust, wood, metals, concrete.
- Gives: CC0 node recipes for worn metal and rust. Effort M. Adapt: may be reused; append and test in 5.2 first.

### H18. 6ixwave procedural-material-pack - https://github.com/6ixwave/procedural-material-pack - GitHub repository, CC0 per README (no LICENSE file found at `HEAD/LICENSE`)
- Version: "Blender 4.2+".
- What and how: 44 procedural materials (wood, metal, stone, glass, textile), mostly Noise/Wave/Voronoi trees.
- Gives: simple starting points. Effort S. Note: README trees look very simple; licence needs confirming before
  any file enters the repository; .blend files not opened.

### H19. Poly Haven and ambientCG licences - https://polyhaven.com/license and https://docs.ambientcg.com/license/ - licence pages, CC0
- Version: independent.
- What and how: all assets CC0, redistribution inside a product allowed.
- Gives: roughness, scratch and grime maps and HDRIs for chrome and gold previews. Effort S. Adopt a few small
  1k maps and one or two HDRIs; chrome looks only as good as what it reflects. (Poly Haven forbids scraping the
  site without permission, so bundle files rather than fetch by script.)

### H20. Physically Based data - https://physicallybased.info/ (licence: https://github.com/AntonPalmqvist/physically-based-api) - database, CC0 LICENSE file
- Version: independent; linked from the Metallic BSDF manual page.
- What and how: measured colours, IOR and complex IOR for metals, glasses and other materials.
- Gives: a data table for material presets. Effort S. Adopt as the source of preset numbers.

### H21. Ucupaint - https://github.com/ucupumar/ucupaint (extension: https://extensions.blender.org/add-ons/ucupaint/) - add-on, GPL-3
- Version: Blender 2.76 onwards; on the extensions platform for 4.2+.
- What and how: ordered texture/procedural layers with masks and blend modes, compiled into node groups.
- Gives: layer-stack UI pattern. Effort: no code reuse (GPL). Note: ideas only (visibility, reorder, mask, blend).

### H22. Geometry nodes text materials - https://blenderartists.org/t/geometry-nodes-text-materials/1479594 - forum thread (2023)
- Version: pre-4.2 post; the nodes it names exist in 5.2.
- What and how: per-letter colour by index and modulo before Realize; users then hit "waves need Realize Instances".
- Gives: confirms the demand (colour per letter, different outline colour). Effort S. Note: covered by L1/L4.

## Patterns in this bucket

1. **A look is zones times layers.** Facets (front, bevels, side, back) on one axis, a typed stack on the other
   (H3, H4, H5, H21).
2. **Geometry should supply masks and indices, the shader only reads them.** Attributes work in both engines; the
   screen-space and Cycles-only nodes do not (H1, H2, H12, H13, H14).
3. **A look is more than a material.** Glow needs a compositor, glass needs material and render settings, colour
   needs a view transform, metal needs an environment (H6, H7, H10, H19).
4. **EEVEE and Cycles differ exactly on the showpiece features** (anisotropy, thin film, Bevel, Shader to RGB),
   so every preset needs an engine label or a fallback (H8, H9, H13, H14).
5. **Free content is uneven.** CC0 maps and data are plentiful and reliable; CC0 procedural node groups are few;
   the rich libraries are paid or GPL (H17 to H21).

## The guide, checked

- **1.1 Neon sign:** incomplete. Emission 15 alone gives no halo in EEVEE since 4.2 (needs Glare, H7) and turns
  pale under AgX (H10). Geometry part not checked (other buckets); Capture Attribute plus second Set Material is fine.
- **1.5 Chiseled text / chrome:** incomplete. Chrome recipe is right; `Glare Threshold/Mix` is outdated naming:
  5.2 has Threshold, Smoothness, Strength, Size inputs, no "Mix" (H7).
- **1.10 Trailer title:** incomplete. `Anisotropic = 0.5` does nothing in EEVEE (Cycles only, H9). Volumes do not reflect in EEVEE (H2).
- **2.1 Texturing:** mostly right. Box projection is fine, but Object coordinates on animated letters make the
  texture swim (letters move by Set Position inside one object). Store a rest position before animation and feed
  that to Mapping. AO contact blend is screen-space in EEVEE.
- **2.2 Dust:** right in principle (normal Z + noise + sheen). For rotating letters use the rest normal if the dust
  should stick, the live normal if it should settle. Fibres: instances cost much on long texts.
- **2.3 Stylized gradient:** right but incomplete: needs View Transform Standard (H10); `Object Info` colour is per
  object, so useless per letter in one realized mesh; use a named attribute.
- **2.4 Animated gradients:** wrong for Easy Text as written: an Instance-domain attribute must be read with type
  Instancer, or realized and read with type Geometry (H1). The `#frame/60` driver can be replaced by the Scene
  Time shader node (https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/scene_time.html).
- **2.5 Animated colours:** right (store attribute, read with Attribute node). Mind the 14-attribute limit (H2).
- **2.6 Condensation:** incomplete. Glass droplets need the H6 settings in EEVEE, and refraction through drop and
  body is only one event (H2 page); a bump/roughness-only variant is the cheap option.
- **2.7 Fuzz/felt:** unverified as a whole (video sources). Principled Hair in EEVEE not checked. Sheen (H9) is the
  cheap first level before real fibres.
- **2.8 Knitting:** unverified (video). "Built-in Tissue add-on" is outdated: since 4.2 add-ons like it are
  extensions to install (unverified for Tissue specifically). Heavy; low priority for text.
- **2.9 Edge damage:** incomplete for this tool: Edge Angle + Blur Attribute + displacement + Boolean would destroy
  the clean quad bevel and UV band. Prefer shader chips (bump, colour) on a baked edge mask (H14), geometry chips
  only as an explicit destructive option.

## Ideas the guide does not have

Ranked. Recipes marked (own) are design suggestions not tested in Blender.

1. A look attribute contract outside `et_*`, surviving cleanup: zone, letter index, 0..1 along word, weight, rest
   position (H1, H2 and the repository finding).
2. Zones like Motion: five facets with linking and thumbnails (H3).
3. Typed layer order Substance, Paint, Finish, Wear, Emit (H4).
4. A Look bundles material, compositor glow, view transform, render settings and lights (H6, H7, H10).
5. Rest-position texturing so grain, rust and gradients stick to moving letters (own; needed by guide 2.1).
6. Weight-driven material: emissive rim = bevel zone x weight x colour; neon "ignite" with flicker from a
   per-letter random and Scene Time; wear or dissolve that follows the weight (own; H1, H14).
7. Neon two-tone tube: white-hot core to coloured edge by Layer Weight Facing, emission above 1 only in the core,
   glow tint from Glare (own; H7).
8. One "ET Tint" material with a colour mode menu (solid, gradient along word or up letter, two-tone, random hue,
   cycle over time) through a shader Menu Switch (H11; 5.0+).
9. Engine badges on presets and EEVEE fallbacks (H9, H13).
10. Preset numbers taken from CC0 measured data (H20, H8).
11. Stickers/decals as a Paint layer: image with alpha, coordinates from an Empty
    (Texture Coordinate, Object output with a chosen object,
    https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/texture_coordinate.html) or from the planar
    cap UVs; mask by cap zone so it does not smear down the sides (own).
12. Contact and inner-line effects with Raycast (H12; 5.1+).
13. (for bucket: add-on/UI) Material presets as catalogued assets that users can drop into a zone (H15, H16).

## How a layer stack of materials could map onto one text mesh

One mesh, few material slots, masks carried by the nodes. Domains are chosen so that no value is averaged wrongly.

| Data | Domain / type | Source in the current build | Use in the shader |
|---|---|---|---|
| zone (side, front, back, bevel, plate; later front/back bevel) | face, INT | `et_face_group` | which layers apply; Compare per zone |
| letter index, word/line index (the "level" of the text) | point, INT or FLOAT (same on all points of a glyph) | `et_char_index`, `et_word_index`, `et_line_index` | colour per letter or word, random hue via White Noise |
| level index for planned "Levels" copies (0 = base) | face or point, INT | new | colour and material per inset/outset copy |
| 0..1 along the word and up the letter | point, vector | new (bounding box before animation) | gradients, wipes |
| rest position (and rest normal if needed) | point, vector | new, stored before `.ET Animation` moves points | box projection, noise, decals that stick |
| animation weight | point, FLOAT | `et_weight` | emissive rim, ignite, fade (Dithered alpha) |
| edge and cavity masks | point or face corner, FLOAT | new, from Mesh Bevel selections and outline distance | chips, dirt, rim light |
| UVs: planar caps, band (U length, V along profile) | corner, FLOAT2 | `UVMap` | decals on caps, running lights and stripes along U, profile-following bands by V |

- Attribute budget: pack as `etm_a` (letter, word, line), `etm_b` (along word, up letter, weight), `etm_rest`,
  `etm_wear` (edge, cavity, level). Four attributes plus zone and UVMap stays well under 14 (H2).
- Name them outside `et_*`, or narrow the removal, else the default output has none of them.
- Whether to split by material or by mask: keep the existing slot-per-zone (Front, Side, Bevel, Plate) so users can
  drop any material on a zone; layers that are only colour or wear live inside the "ET" shader groups, not as
  extra slots. Layers that need another shader type (glass over metal) stay rule-based Set Material as in
  `.ET Layers`.
- INT attributes arrive in the shader as floats; compare with a tolerance (Math Compare) (own, unverified).

## Duplicates

- H1 covers what guide 2.4 and 2.5 use (named attribute plus Attribute node).
- H7 repeats the Glare use in guide 1.5, 1.10, 2.3.
- H6 overlaps guide 2.3 (glass overlay) and 2.6 (water shader).
- H14 overlaps guide 2.9 (edge mask) and 2.1 (AO).
- H4/H21 overlap docs/08 bucket 4 (layer system L1 to L5) and research-round2 bucket5_layers_presets.
- H22 is covered by docs/08 L1/L4.

## Sources that refused or were thin

- docs.blender.org refused WebFetch (403); curl worked.
- projects.blender.org issue pages: 403 (bot check), including issue 117928 "8 instancer attributes" - that limit
  is unverified; raw source files were readable.
- superhivemarket.com: 403 (Cloudflare). support.apple.com: 429; help.apple.com worked.
- `gh api` refused repositories outside the session; public READMEs read via raw.githubusercontent.com.
- Thin: written neon-tube, felt, knitting, condensation and frosted-glass tutorials for 4.2+ (search returns
  videos, paid shaders or pre-4.0 posts); MIT-licensed node-group libraries (none found); CC0 toon or gradient
  node packs (none found). `jasonsturges/geonodes-lab` (claims 5.2+) had no readable README or licence: not used.
- Shader source for EEVEE's attribute limits is not in the sparse clone.

## All URLs in this report

https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/attribute.html
https://docs.blender.org/manual/en/5.2/render/eevee/limitations/limitations.html
https://help.apple.com/motion/mac/5.3/en.lproj/motn80451bae.html
https://help.apple.com/motion/mac/5.3/en.lproj/motnc35e0c9f.html
https://help.apple.com/motion/mac/5.3/en.lproj/motn6ba357f2.html
https://help.apple.com/motion/mac/5.3/en.lproj/motnda48fb31.html
https://docs.blender.org/manual/en/5.2/render/eevee/material_settings.html
https://developer.blender.org/docs/release_notes/4.2/eevee_migration/
https://docs.blender.org/manual/en/5.2/compositing/types/filter/glare.html
https://developer.blender.org/docs/release_notes/5.0/compositor/
https://docs.blender.org/manual/en/5.2/render/shader_nodes/shader/metallic.html
https://developer.blender.org/docs/release_notes/4.3/rendering/
https://docs.blender.org/manual/en/5.2/render/shader_nodes/shader/principled.html
https://developer.blender.org/docs/release_notes/5.2/rendering/
https://docs.blender.org/manual/en/5.2/render/color_management/displays_views.html
https://developer.blender.org/docs/release_notes/5.0/rendering/
https://code.blender.org/2025/08/bundles-and-closures/
https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/raycast.html
https://developer.blender.org/docs/release_notes/5.1/eevee/
https://docs.blender.org/manual/en/5.2/render/shader_nodes/converter/shader_to_rgb.html
https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/bevel.html
https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/ao.html
https://studio.blender.org/blog/new-training-customizing-material-assets/
https://developer.blender.org/docs/release_notes/5.2/assets/
https://studio.blender.org/training/customizing-material-assets/
https://docs.blender.org/manual/en/5.2/files/asset_libraries/catalogs.html
https://studio.blender.org/blog/charge-assets-went-cc-0/
https://github.com/6ixwave/procedural-material-pack
https://polyhaven.com/license
https://docs.ambientcg.com/license/
https://physicallybased.info/
https://github.com/AntonPalmqvist/physically-based-api
https://github.com/ucupumar/ucupaint
https://extensions.blender.org/add-ons/ucupaint/
https://blenderartists.org/t/geometry-nodes-text-materials/1479594
https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/scene_time.html
https://docs.blender.org/manual/en/5.2/render/shader_nodes/input/texture_coordinate.html
