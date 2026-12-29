# Bucket 1: painted gpu/blf UI toolkits and add-ons (web research, 2026-12-28)
"n/v" = not verified from a fetched page or search result. Nothing below was run in Blender.

1. bl_ui_widgets (mmmrqs fork of Jayanam) - https://github.com/mmmrqs/bl_ui_widgets
   - Licence: GPL-3.0 (LICENSE.txt). Original: https://github.com/jayanam/bl_ui_widgets (GPL headers, version n/v).
   - Update/Blender: date n/v; releases tested 3.0-3.4.1; 4.x/5.x n/v. bgl already replaced by gpu.
   - Provides: draggable panel, button, textbox (max length, numeric mode), checkbox, slider, up/down, label, tooltip; scales with ui_scale. Tabs/scroll/image tiles not listed.
   - Reuse: vendor or port. Risk: small and proven pattern, but we must port and test it ourselves.
2. BlenderKit asset bar + its bl_ui_widgets copy - https://github.com/BlenderKit/BlenderKit
   - Licence: repo shows GPL-2.0 ("or later" n/v; bl_ui_widget.py itself has no header).
   - Update/Blender: actively shipped (date and version range n/v). Code switches shader and blf.size at 4.0.
   - Provides: image widget, buttons, labels, drag panel, tooltips, thumbnail strip (asset_bar_op.py). The base widget file applies no ui_scale itself. Text input n/v.
   - Reuse: port parts, above all the image tiles, hover tooltips and thumbnail paging. Risk: mature, but tied to BlenderKit's data model.
3. bl-gpu - https://github.com/haseebahmed295/bl-gpu
   - Licence: MIT.
   - Update/Blender: date n/v, only 4 commits; badges 4.2, 5.0, 5.2+ (Windows x64 badge).
   - Provides: "20+ widgets" (buttons, sliders, knobs, curve editor, gradient ramp, colour wheel), rows/columns, rounded corners, shadows, hover animation, text fields that capture keys. DPI and images n/v.
   - Reuse: vendor/port (MIT into GPL is fine). Documented only for the 3D View N-panel; other areas n/v. Risk: very young.
4. Puree UI - https://github.com/nicolaiprodromov/puree (https://pypi.org/project/puree-ui/)
   - Licence: MIT per PyPI. 
   - Update/Blender: PyPI 0.1.3, 23 Oct 2025, alpha, said 4.2+ and OpenGL only; GitHub now says 5.1+ and backend independent.
   - Provides: declarative YAML components, Taffy flex layout (Rust core), hover/click/scroll, GIF/SVG/video/Lottie. Text input, DPI, own fonts n/v.
   - Reuse: inspiration (compiled dependency, YAML layer). Risk: alpha, churn in requirements.
5. BUI - https://github.com/ppmpreetham/BUI
   - Licence: GPL-3.0-or-later.
   - Update: 978 commits, date n/v. Blender not required or used as host.
   - Provides: Blender's own widget engine as a standalone native toolkit (45 widgets from Python).
   - Reuse: inspiration only. Embedding it inside a Blender area is not documented. Risk: wrong host for our case.
6. Screencast Keys - https://github.com/nutti/Screencast-Keys
   - Licence: GPL-3.0 (aggregator sites; repo page n/v).
   - Update/Blender: v4.2.2 (22 Mar, year n/v); 4.x series targets 4.2+, 2.8-4.1 restored in 4.1.0; 5.x n/v.
   - Provides: not a widget kit. gpu/blf overlay, modal event capture, custom mouse image.
   - Reuse: port ideas for finding areas/regions and keeping a modal overlay alive. Risk: mature; relies on fragile event-handler internals.
7. MACHIN3tools HUDs - https://superhivemarket.com/products/machin3tools
   - Licence: GPL per listings (paid "Prime" tier; reported ~95% of features).
   - Blender: listing says 4.2-5.2. Date n/v.
   - Provides: modal-operator HUD text and fades (from prior knowledge, code not fetched). Not a widget kit.
   - Reuse: inspiration only. Risk: mature, but source not reviewed.
8. Pie Menu Editor, free fork PME-F (original commercial by roaoao) - https://pluglug.github.io/pme-docs/
   - Licence: n/v for original and fork. Check Pluglug/pie-menu-editor-fork LICENSE before copying anything.
   - Update/Blender: v1.19.1 (2025), Blender 3.6-5.0.
   - Provides: menu/panel/dialog editor built mostly on Blender's native layout, with some overlay drawing (prior knowledge).
   - Reuse: inspiration only. Risk: mature, licence unclear.
9. Node Preview Thumbnails / Node Peek - https://extensions.blender.org/add-ons/node-preview/ , https://extensions.blender.org/add-ons/node-peek/
   - Licence: n/v (the extensions platform requires GPL-compatible terms for add-ons; prior knowledge).
   - Blender: Node Preview Thumbnails 1.1.2 needs 5.2 LTS+. Node Peek version n/v.
   - Provides: renders small images and draws them with gpu in the node editor. No widgets.
   - Reuse: read for image-to-texture and cache invalidation (our preset tiles). Risk: narrow scope.
10. PaletteGrid - https://superhivemarket.com/products/palettegrid
    - Licence: GPL per listing (commercial). A similarly named Gumroad "Palette Grid 2.0" has activation and is not stated GPL.
    - Blender: 4.2-5.2.
    - Provides: its author describes an internal GPU widget tree (Column, Row, Button, TextInput, ScrollBox), not released standalone (search summary of a BlenderArtists post; link between post and product per that summary).
    - Reuse: inspiration only. Risk: closed distribution, not a library.

## Baseline: Blender's own API (not counted as a hit)
- Offscreen/texture example: https://github.com/blender/blender/blob/main/doc/python_api/examples/gpu.7.py ; modal draw: templates_py/operator_modal_draw.py.
- 5.0 notes (https://projects.blender.org/blender/blender-developer-docs/raw/branch/main/docs/release_notes/5.0/python_api.md):
  bgl removed; Image.bindcode removed (use gpu.texture.from_image); shaders can no longer be created from GLSL source files (use GPUShaderCreateInfo);
  images in Python draw handlers need draw_texture_2d(is_scene_linear_with_rec709_srgb_target=True) or IMAGE_SCENE_LINEAR_TO_REC709_SRGB. No blf entries.
- Since 4.0: shader 'UNIFORM_COLOR' (not '2D_UNIFORM_COLOR'), blf.size(font_id, size) without dpi.
- docs.blender.org refused the fetch (403), so the 5.2 shader list and blf.load were not re-checked. blf.load(path) for own fonts is from prior knowledge.
- Design note (prior knowledge): Python cannot register a new editor type, so "Studio" means painting over an existing area type; draw handlers are per space type, so filter by the specific area.

## Verdict
Start with our own thin layer on gpu/blf, seeded from bl_ui_widgets (GPL-3.0, has text input and ui_scale, small enough to own and port to 5.x).
Take image tiles and tooltips from BlenderKit (check "GPL-2.0 or later" first; GPL-2.0-only cannot be mixed with GPL-3.0 code).
Mine bl-gpu (MIT, claims 5.2) for rounded shapes, layout and key capture, after a smoke test in 5.2/5.3; do not depend on it yet.
