# Bucket 2: font control, selection, search

Tags: [V5.2]/[V5.3] = measured by me in the PyPI bpy wheels 5.2.6 / 5.3.1 (headless, Linux); [V] = checked on PyPI or in the repo; [web] = search result, page not opened (docs.blender.org returned 403); [inf] = inferred.

## Measured facts that shape the choices
- Loaded fonts: no kerning seen (DejaVu "AV" = isolated advances, HarfBuzz would tighten it), no ligatures, no Arabic joining, Arabic/Hebrew laid out left to right. Same in 5.2.6 and 5.3.1. Builtin font does kern AV. [V5.2][V5.3]
- Missing glyphs: with a user font, 5.2.6 silently outputs nothing (Inter: Hebrew, Arabic, Hindi, CJK); 5.3.1 falls back to other fonts. [V5.2][V5.3]
- Color emoji (NotoColorEmoji) does not load: "unsupported font format". [V5.2]
- VectorFont exposes only name, filepath, packed_file and ID fields: no family, style or axis properties. Inter (axes opsz, wght) renders the default instance. [V5.2]
- String to Curves has one Font input; Align X already offers Justify and Flush. [V5.2]

## 10 candidates

### 1. Visual font browser with thumbnails
- User value: see each font, ideally with your own text, before choosing it.
- Build: add-on only. blf.load + blf.bind_imbuf into an imbuf (no GPU needed), PNG cache keyed by path+mtime, bpy.utils.previews, grid via template_icon_view; render lazily from a timer.
- Effort M. Value 5: biggest daily gain; today the picker is a name-only popup.
- Sources: repo extension/easy_text/fonts.py; bind_imbuf, ImBuf write and previews.load ran [V5.2]; grid UI and timer [inf].

### 2. Family/style grouping
- User value: pick "Inter", then Regular/Bold/Italic, not a flat list of file names.
- Build: fontTools name IDs 16/17 (else 1/2), OS/2 weight; cached JSON index; two dropdowns. Wheel fonttools 4.69.1 py3-none-any, MIT; .woff2 also needs brotli; .ttc needs a face index (Blender picking faces is untested).
- Effort M. Value 5: makes large font folders usable; base for 3, 7, 9.
- Sources: pypi.org/project/fonttools [V]; name tables read [V5.2]; Font Selector extension bundles fontTools for this (repo docs/reference/research-5.2-rigs-and-extension.md) [V].

### 3. Search with filters (serif, sans, mono, script, language)
- User value: find "a bold sans with Greek" without knowing names.
- Build: same index; OS/2 sFamilyClass + PANOSE, weight, cmap coverage. Metadata is often empty or wrong (DejaVu and Inter have class 0), so add name heuristics and user tags.
- Effort S on top of 2. Value 4: strong, but classification is only approximate.
- Sources: class/PANOSE values read [V5.2]; heuristics [inf].

### 4. Favourites, recent fonts, own font folders
- User value: the few fonts you actually use are one click away.
- Build: add-on preferences for folders; JSON in bpy.utils.extension_path_user; star toggle, "Recent" list, previous/next font buttons for quick variations.
- Effort S. Value 4: cheap, used constantly.
- Sources: extensions.blender.org/add-ons/font-selector (has favourites) [web]; extension_path_user [inf].

### 5. Real typography: kerning, ligatures, right-to-left (HarfBuzz)
- User value: headlines look professionally spaced; Arabic and Indic text is correct.
- Build: A (cheap): kerning-only offsets per letter from fontTools/uharfbuzz, fed to GN by char index (hard to get through wrapping). B (full): uharfbuzz shapes, fontTools pens make Bezier curve objects, the existing mesh groups consume them. B is add-on baked: text is no longer live in the modifier, and char/word/line attributes must be written by us. Wheels: uharfbuzz 0.57.0 cp311-abi3 (win, mac, linux), Apache-2.0, listed per platform in the manifest.
- Effort L. Value 5: the one thing Blender cannot do itself; risk is the second pipeline.
- Sources: measurements above [V5.2][V5.3]; pypi.org/project/uharfbuzz [V]; developer.blender.org/T100207 and blenderartists.org/t/.../1652073 (paid Arabic add-on = demand) [web]; design [inf].

### 6. Missing-character warning and fallback help
- User value: letters no longer vanish silently; you are told which and offered a font that has them.
- Build: fontTools cmap vs. the text; panel warning listing characters; suggest a covering font (incl. Blender's bundled Noto set). Note 5.2/5.3 difference.
- Effort S (with fontTools). Value 4: prevents a confusing failure, especially in 5.2.
- Sources: fallback test [V5.2][V5.3]; bundled Noto files listed [V5.2].

### 7. Variable font sliders (weight, optical size)
- User value: continuous weight/width from one file.
- Build: VectorFont has no axes, so fontTools.varLib.instancer writes a static TTF per setting into the user cache, then fonts.load. Not smoothly animatable (stepped instances only). Instances may have overlapping contours: check mesh cleanliness.
- Effort M. Value 3: nice, but few users' fonts are variable.
- Sources: no axis RNA, Inter fvar axes [V5.2]; instancer and overlaps [inf]; coldtype ST2 offers this (github.com/coldtype/coldtype-blender) [web].

### 8. Per-word / per-letter font, bold, italic
- User value: emphasise one word in another style or font.
- Build: the Text object has font_bold/italic and per-character use_bold/use_italic/material_index/kerning, String to Curves does not. In GN: run String to Curves per style and pick by word index; advances differ, so only safe for same-width cases. Correct mixing needs the pipeline of 5B. Faux bold/italic (offset, shear) by word index is easy.
- Effort M (faux) / L (true fonts). Value 3: asked for in design work, costly to do properly.
- Sources: TextCharacterFormat properties [V5.2]; GN approach [inf].

### 9. Portability and licence check (pack fonts)
- User value: the .blend opens correctly elsewhere and you see whether a font may be embedded.
- Build: VectorFont.pack() button and auto-option; read OS/2 fsType (restricted / preview / editable / installable) and licence name ID 13; warn, do not block (fsType is not the licence). Never bundle fonts in the extension except CC0.
- Effort S. Value 4: cheap and avoids broken files on another PC.
- Sources: pack() worked, fsType read [V5.2]; loaded fonts are not packed and Extension ToS needs CC0 assets (repo research doc) [V].

### 10. Google Fonts browse and download
- User value: hundreds of free families without leaving Blender.
- Build: webfonts v1 API (category, subset, VF filter) needs an API key per user, or ship a static family list and fetch files directly. Manifest "network" permission with reason, check bpy.app.online_access, store in the user cache, keep the licence file (mostly OFL).
- Effort L. Value 3: attractive, but key, network review and upkeep; system install already covers it.
- Sources: developers.google.com/fonts/docs/developer_api; docs.blender.org/manual extensions getting_started (permissions, wheels) [web]; OFL and static-list route [inf].

## Top 5
Core: #1 thumbnails, #2 family/style index (with #3 filters on the same index), #4 favourites/recent.
Then: #6 missing-glyph warning (small; merge #9 pack/licence check into it if possible).
Stretch: #5 HarfBuzz typography, prototype first; commit only if a baked second pipeline is acceptable.
