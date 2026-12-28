# Bucket 2: preview / thumbnail pipelines (checked 2026-12-28)
Basis: shallow clones of the public repos and Blender source (5.2 release branch, main). Read only, nothing was run (no Blender here).
docs.blender.org and developer.blender.org answered 403 to fetch. Dates = last commit.

1. Node Peek - https://github.com/mlstr0m/node-peek
   Licence GPL-3.0-or-later. 2026-12-22, v0.7.0, min Blender 4.2.
   Does: one long-lived `blender --background --factory-startup worker.py`; JSON jobs on stdin; data handed over via `libraries.write`; content-hash PNG cache, atomic writes; GPUTexture + node-editor draw handler; debounce, watchdog, circuit breaker. Cycles CPU by default (author says EEVEE is black in --background).
   Reuse: VENDOR/PORT the worker protocol, cache and texture code. Best fit for us.
   Risk: young, code written by Claude per its ARCHITECTURE.md; has tests; shader-only job logic must be replaced.
2. Node Preview Thumbnails - https://github.com/xenciscbc/node-preview
   GPL-3.0-or-later (manifest; no LICENSE file seen). 2026-10-15, v1.5.0, min 5.2.0, README: tested 5.2.2 Windows.
   Does: in-process EEVEE/Cycles `bpy.ops.render.render` on a temporary scene (temp_override), hash-based queue on timers, draws above shader/geometry/compositor nodes; "clay" render of geometry.
   Reuse: PORT preview_scene.py / hashing / drawing (geometry clay setup).
   Risk: feature-rich and large; in-process renders can stall the UI.
3. TextHelper - https://github.com/AIGODLIKE/TextHelper
   GPL-3.0-or-later. 2026-07-19, v2.4.0, min 5.2.0.
   Does: font thumbnails with `imbuf` + `blf.bind_imbuf`, user sample text, missing-glyph boxes, size-fit, PNG disk cache keyed by settings+path+mtime, timer queue (3 per tick), `bpy.utils.previews` icons. No subprocess, no GPU render.
   Reuse: VENDOR utils/font_preview*.py (closest match to our font tiles).
   Risk: it calls `blf.draw` (not `blf.draw_buffer`) inside bind_imbuf; in 5.2 source blf.draw is the GPU path, so text may not reach the buffer. TEST first, switch to draw_buffer.
4. BlenderKit (now "Blendkit") - https://github.com/BlenderKit/blenderkit
   GPL-2.0-or-later. 2026-12-28, v3.21.14, min 3.0.
   Does: `-b --factory-startup` subprocess renders material/model thumbnails from template .blends (Cycles forced); `bpy.utils.previews` for icons; own GPU image grid (asset bar) with a path->GPUTexture cache via one scratch Image (ui_bgl.py).
   Reuse: PATTERN (template scene per thumbnail type); port `path_to_gpu_texture` if we draw a Studio grid.
   Risk: very mature, but huge and tied to its online service; extract small pieces only.
5. Gaffer (HDRI picker) - https://github.com/gregzaal/Gaffer
   GPL-2.0-or-later (file headers). 2026-03-19, v3.2.10, bl_info min 3.4; 5.2 not verified (no `import bgl` found).
   Does: JPG thumbs on disk -> `bpy.utils.previews` enum -> `template_icon_view(show_labels=True, scale=11)`.
   Reuse: PATTERN for preset / style / edge-profile icon grids.
   Risk: mature, simple; grid is a popup only, tile size and look are Blender's.
6. File Preview Pane - https://github.com/Gowntn/blender-file-preview-pane
   GPL-3.0. 2026-12-14, Blender 5.0+.
   Does: `previews.load(key, path, 'FONT' | ...)` = Blender's own C thumbnailer; mtime key, pruned cache; max 256 px.
   Reuse: PATTERN (about 10 lines) as instant fallback font tile.
   Risk: zero rendering code, but fixed sample letters, no user text.
7. Font Selector - https://github.com/samytichadou/FontSelector_blender_addon
   GPL-3.0-or-later. 2026-01-19, v3.2.0 (extensions site lists 3.2.2), min 5.0.
   Does: NO thumbnails; `template_list` of families, fontTools wheel for metadata, JSON cache of the font list.
   Reuse: PATTERN/PORT for font scanning and family grouping only.
   Risk: stable, not a preview system.
8. Blender example blf.1.py - https://github.com/blender/blender/blob/main/doc/python_api/examples/blf.1.py
   Licence: part of Blender (GPL-2.0-or-later; example file header not checked). Present in 5.x.
   Does: `ib=imbuf.new(size); with blf.bind_imbuf(fid, ib): blf.draw_buffer(fid, text)`; `imbuf.write(ib, filepath=...)`. CPU only, works without a window in principle. `display_name` is ignored in 5.3 docs.
   Reuse: PORT, core of font tiles.
   Risk: official API; call from main thread on a timer.
9. `gpu.init()` + GPUOffScreen - https://projects.blender.org/blender/blender/pulls/152683 ; source/blender/python/gpu/gpu_py_api.cc
   Blender GPL-2.0-or-later. `gpu.init` exists in the blender-v5.2-release branch.
   Does: initialises the GPU in `-b` (raises SystemError if no backend); then offscreen drawing is possible; `GPUOffScreen.draw_view3d` needs a 3D View + region, which background lacks in practice (inference).
   Reuse: PATTERN; offscreen draw_view3d (workbench-like solid) only in the live session, for fast clay/profile views.
   Risk: platform/driver dependent; untested by us.
10. render_asset_thumbnails - https://github.com/gruntworks/render_asset_thumbnails
   NO licence file -> do not copy code. 2025-03-27.
   Does: renders assets and assigns images with `bpy.ops.ed.lib_id_load_custom_preview`.
   Reuse: PATTERN only, if presets become assets.
   Risk: single script; 5.x untested.

Notes on built-ins
- `ID.preview_ensure` / `asset_generate_preview` give Blender-styled, asynchronous thumbnails (no control of camera/light/text; unreliable to collect in background, see https://developer.blender.org/T93893, an old report). Not recommended as main path. Not verified against 5.2 docs.
- `bpy.ops.render.opengl` needs a window/3D View; not usable in a `-b` worker (general knowledge, untested).
- Poliigon and Simple Asset Manager: source/licence not confirmed (clone/search failed), so not counted. Asset Wizard, Matcap pickers: not examined.
- Vendoring GPL code requires EasyText to be GPL-compatible; keep SPDX headers and copyright lines.
- Edge profiles: no dedicated preview add-on looked at; 2D polylines can be drawn straight into tiles (own code, or `gpu` batch).

## Verdict
1. Font tiles: in-process `imbuf` + `blf.draw_buffer` with user text (TextHelper structure), PNG cache keyed text+font+mtime+size, timer queue, `previews` + `template_icon_view`; 'FONT' preview as fallback.
2. Preset/style tiles: one persistent `-b --factory-startup` worker (Node Peek protocol), template scene, small Cycles CPU frames (EEVEE only after a test), content-hash cache; ship pre-rendered defaults.
3. Live preview: same worker, debounced low-sample then larger pass, PNG -> GPUTexture drawn by a node-editor POST_PIXEL handler; newest job wins.
