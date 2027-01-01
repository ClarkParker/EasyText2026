# Bucket 3: professional type in motion and 3D tools, and Blender/Python font libraries (research round 7, 2027-01-01)

Evidence marks: sources 1-14 were opened with WebFetch. Quotes are at most 15 words, one per source. Where the fetch tool returned a paraphrase rather than page text, the quote is marked "(fetch summary)" and its exact wording was not checked. "Snippet only" means a search result was seen but the page was not read. Nothing was run; no file other than this report was written.

## Sources opened

### 1. Cinema 4D Text object (MoText) properties, Maxon manual
- URL: https://help.maxon.net/c4d/en-us/Content/html/OMOGRAPH_TEXT-ID_OBJECTPROPERTIES.html
- Date: undated (no version shown on the page)
- Shows: font types TrueType, OpenType and PostScript; per-letter kerning with spacing, scale and baseline shift; tracking adjustable in the viewport; kerning cannot be keyframed directly and is animated via XPresso. No OpenType feature controls (ligatures, stylistic sets, figures) are mentioned.
- Quote (fetch summary): "Kerning can't be keyframed directly" (asserts)

### 2. Maxon help: Vertical Text (text generator)
- URL: https://help.maxon.net/ag/en-us/Content/html/Vertical_text.html
- Date: undated; product and version not named on the page
- Shows: a Vertical Text checkbox; each paragraph becomes a column; right-to-left column order by default; "Auto Horizontal Digits" places short digit groups side by side, with a Digits setting (default 2).
- Quote (fetch summary): "each paragraph becomes a column" (shows)

### 3. HarfBuzz: Shaping OpenType features
- URL: https://harfbuzz.github.io/shaping-opentype-features.html
- Date: undated
- Shows: features are passed to hb_shape() as an hb_feature_t array with start and end ranges; horizontal text gets default features calt, clig, kern, liga; vert is applied by default for vertical text; the Indic model disables liga. The page does not cover smcp, tnum or ss01, and has no Arabic section.
- Quote (fetch summary): "activate automatically only when the buffer's script property matches" (shows)

### 4. HarfBuzz project home page
- URL: https://harfbuzz.github.io/
- Date: undated
- Shows: HarfBuzz converts Unicode text into positioned glyphs; it covers OpenType (layout, variable, colour fonts) and Apple Advanced Typography (AAT); it integrates with FreeType, CoreText and DirectWrite. The page names no specific scripts and does not state the licence.
- Quote (fetch summary): "converts Unicode text into positioned glyphs for any writing system" (shows)

### 5. fontTools: varLib.instancer documentation (latest)
- URL: https://fonttools.readthedocs.io/en/latest/varLib/instancer.html
- Date: undated (no version on the page)
- Shows: the instancer makes static instances or partial variable fonts; an axis can be pinned, limited to a range, moved, or dropped to its default; supports TrueType-flavoured (glyf+gvar) and CFF2 variable fonts; entry points instantiateVariableFont(varfont, axisLimits) and the CLI fonttools varLib.instancer. Disagreement: an older search snippet (S-d) said only TrueType-flavoured fonts were supported; this current page says both.
- Quote (fetch summary): "creates full static fonts from variable fonts" (shows)

### 6. fontTools on PyPI
- URL: https://pypi.org/project/fonttools/
- Date: latest release 4.69.1, dated 2026-11-25 on the page
- Shows: licence MIT; Requires-Python 3.11 or later; the project describes itself as tools for manipulating font files.
- Quote: "Tools to manipulate font files" (asserts)

### 7. uharfbuzz on PyPI (JSON API, because the HTML page failed to load)
- URL: https://pypi.org/pypi/uharfbuzz/json
- Date: upload date of 0.57.0 not in the fetched part; snippet only: a CERN mirror lists 0.57.0 as released Oct 23, 2026
- Shows: latest version 0.57.0; licence Apache License 2.0; requires Python >=3.11; Cython bindings for HarfBuzz. The fetched part did not show the feature API.
- Quote: "Streamlined Cython bindings for the harfbuzz shaping engine" (asserts)

### 8. freetype-py on PyPI
- URL: https://pypi.org/project/freetype-py/
- Date: latest release 2.5.1, dated 2024-08-29 on the page
- Shows: licence BSD; Requires-Python >=3.7; high-level FreeType bindings; examples for glyph outlines and bitmap rendering. The page does not mention kerning or variations. It may be out of date, since its last release is from 2024.
- Quote (fetch summary): "Python bindings for the FreeType font library" (asserts)

### 9. Blender source: node_geo_string_to_curves.cc, tag v5.3.1
- URL: https://raw.githubusercontent.com/blender/blender/v5.3.1/source/blender/nodes/geometry/nodes/node_geo_string_to_curves.cc
- Date: tag v5.3.1 (the file shows no release date)
- Shows: inputs String, Size, Font, Align X, Align Y, Pivot Point, Character Spacing, Word Spacing, Line Spacing, Overflow, Text Box Width, Text Box Height; outputs Curve Instances, Remainder, Line, Word, Pivot Point; Overflow modes Overflow, Scale To Fit, Truncate; Align X modes Left, Center, Right, Justify, Flush. The file references no kerning and no OpenType feature; Font is a datablock with a built-in default.
- Quote (fetch summary, identifier from code): "BKE_vfont_builtin_ensure()" (shows)

### 10. Blender source: vfont.cc, tag v5.3.1
- URL: https://raw.githubusercontent.com/blender/blender/v5.3.1/source/blender/blenkernel/intern/vfont.cc
- Date: tag v5.3.1
- Shows: the file manages VFont datablocks. Font parsing is delegated to BKE_vfontdata_from_freetypefont, whose implementation is not in this file. The file reads no kern table or GPOS data, performs no shaping, and references no variation axes. Whether the FreeType loader applies kerning is therefore not verified.
- Quote (identifier from code): "BKE_vfontdata_from_freetypefont" (shows)

### 11. Houdini Font SOP (Houdini 22.0)
- URL: https://www.sidefx.com/docs/houdini/nodes/sop/font.html
- Date: undated (version 22.0 shown)
- Shows: Font parameter lists system and file fonts; Tracking XY covers letter and line spacing (no separate line-spacing parameter); Oblique Angle; Automatic Kerning applies the font's kerning pairs; attributes textsymbol and textindex. No OpenType features, ligatures or variable axes appear in the first 100,000 of 244,054 characters read.
- Quote (fetch summary): "Applies the font's kerning pairs to adjust letter spacing." (shows)

### 12. Unreal Engine 5.9: Text 3D actor
- URL: https://dev.epicgames.com/documentation/unreal-engine/3d-text-actor-in-unreal-engine
- Date: undated (UE 5.9 shown)
- Shows: font asset TTF or OTF; kerning, line spacing and word spacing as added space; left/centre/right and vertical alignment; max width and height with proportional scaling; no OpenType feature controls are listed.
- Quote (fetch summary): "Adds extra space between each character." (shows)

### 13. SIL Open Font License
- URL: https://openfontlicense.org/
- Date: licence version 1.1 dated 26 February 2007; page undated
- Shows: fonts may be used in books, posters, artwork, logos and websites; 3D objects may be made from the outlines; no acknowledgement is required; fonts may be bundled in software subject to conditions; the page says nothing on video, broadcast or font embedding; a Reserved Font Name may force a renaming.
- Quote (fetch summary): "no acknowledgement is required" (shows)

### 14. Apple Motion User Guide: text behaviour index
- URL: https://support.apple.com/guide/motion/motn1607df2b/mac
- Date: undated; the version selector lists Motion 7.0 first
- Shows: the fetched text is a navigation index only. It lists "Sequence Text behavior controls" and "Add keyframes to a Sequence Text behavior"; the control list itself was not read.
- Quote (fetch summary): "Sequence Text behavior controls" (shows, index only)

## Snippets and refused pages (not counted as sources)

- S-a: Adobe After Effects Character panel, https://helpx.adobe.com/en/after-effects/using/formatting-characters-character-panel.html. Fetch refused (403). Snippet only: the Character panel covers font, style, size, leading, kerning, tracking and faux styles; a forum post reports the Ligatures checkbox had no visible effect for some fonts; users ask for stylistic sets and tabular figures; an Adobe engineer said in 2023 that After Effects supports OpenType.
- S-b: Adobe Fonts licensing FAQ, https://helpx.adobe.com/ca/fonts/web/font-licensing/font-licensing.html. Fetch refused (403). Snippet only: Adobe fonts may be used for film or video, in-house, commercial exhibition and broadcast; for other foundries' fonts, desktop licences and custom uses must be bought from the foundry.
- S-c: Cavalry, https://medium.com/cavalry-animation/clever-ways-to-work-with-text-in-cavalry-8e4ba578396b. Fetch refused (403). Snippet only: kerning is set with an Apply Character Spacing style behaviour; per-character or per-word animation uses a Sub-Mesh behaviour. Cavalry's official documentation was not reached.
- S-d: fontTools instancer, older docs. Snippet only: said only TrueType-flavoured variable fonts are supported. Superseded by source 5.
- S-e: Blender Text object manual, https://docs.blender.org/manual/en/5.2/modeling/texts/properties.html. Fetch refused (403). Snippet only: Character Spacing scales the space between characters as a global factor; each style needs its own font file; a text object holds at most 50,000 characters.
- S-f: After Effects variable font axes, https://helpx.adobe.com/after-effects/using/working-with-variable-font-axes.html. Fetch refused (403); no content seen.
- S-g: Google Fonts "Introducing variable fonts", https://fonts.google.com/knowledge/introducing_type/introducing_variable_fonts. Opened, but only the title came back; not counted.

## Patterns

- P1. Kerning comes as a per-pair or per-letter table, not as one global value. Maxon sets kerning per letter (1), Houdini applies the font's kerning pairs automatically (11), and Unreal adds space per character (12). The Blender node exposes only a global Character Spacing input (9). Sources: 1, 9, 11, 12.
- P2. None of the opened pages from the DCCs exposes OpenType feature switches. Maxon (1), Houdini 22 (11), Unreal 5.9 (12) and the Blender node (9) are silent on ligatures and stylistic sets. Users of After Effects ask for these features (S-a). Sources: 1, 9, 11, 12.
- P3. Per-unit animation works from one text object: a unit is a letter, word or line. Maxon handles and effectors (1), Blender's Line, Word and Curve Instances outputs (9), Apple Motion's Sequence Text behaviour (14, index only) and Cavalry's Sub-Mesh (S-c) all use the same unit model.
- P4. Shaping is a separate engine. HarfBuzz reads the GSUB and GPOS tables and applies default features per script (3, 4). Blender loads fonts through FreeType and does not shape in the files read (10). Sources: 3, 4, 10.
- P5. Vertical writing is a column layout with digit grouping. Maxon stacks each paragraph into a column and can group digits horizontally (2). HarfBuzz applies vert by default for vertical text (3). No opened source shows Arabic, Hebrew or Indic handling in a motion or 3D tool. Sources: 2, 3.
- P6. Variable-font axes are set before use, in a build step. fontTools pins or limits axes and produces static instances (5, 6). No DCC page opened shows animated axes (see gaps). Sources: 5, 6.
- P7. Licences differ by foundry and by font. The OFL allows 3D from outlines and bundling with software, and is silent on broadcast (13). Other foundries' licences decide broadcast use (S-b). Sources: 13, S-b.
- P8. The Python stack is small and permissively licensed: fontTools (MIT, Python 3.11 or later, 6), uharfbuzz (Apache-2.0, Python 3.11 or later, 7); freetype-py (BSD, last release 2024, 8). Sources: 6, 7, 8.

## Answers

1. Type controls. Maxon offers TrueType, OpenType and PostScript fonts, per-letter kerning with baseline shift, and viewport tracking; no OpenType feature list appears on its page (1). Houdini 22 has tracking, oblique and automatic kerning (11). Unreal 5.9 has kerning, line and word spacing, alignment and fit-to-width (12). The Blender node has character, word and line spacing, Justify and Flush alignment, and three overflow modes (9). After Effects' Character panel has kerning, tracking and faux styles; its OpenType support is disputed in user reports (S-a, snippet). Cavalry sets kerning with a style behaviour (S-c, snippet). Tab stops and per-character styles were not found in any opened source; Blender mixes no fonts inside one text, per the node's single Font input (9).

2. Variable fonts. No opened DCC source (1, 9, 11, 12) exposes variable axes. The After Effects axes page was refused (S-f), and the Google Fonts intro page returned only its title (S-g); so how DCCs animate weight and width is not verified. The only confirmed axis tool is fontTools, which pins or limits axes (5). A search snippet lists the registered axes as weight, width, optical size, slant and italic (snippet only, not checked against a page).

3. Complex scripts. HarfBuzz shapes OpenType and AAT text and applies vert by default for vertical text (3, 4). Its features page does not cover Arabic and says the Indic model disables liga (3). Its home page names no scripts (4). Maxon's vertical column layout is the only vertical-writing feature found (2). Which motion or 3D tool uses HarfBuzz is not verified. Blender's font loading goes through FreeType (10); no shaping call was seen in the files read.

4. Blender 5.3. The String to Curves node takes String, Font (a datablock), Size, Align X and Y, Pivot Point, Character, Word and Line Spacing, Overflow and a text box; it outputs Curve Instances, Remainder, Line, Word and Pivot Point (9). It reads no kerning table and no OpenType feature, and vfont.cc does not read kerning or axes either (9, 10). Character Spacing is a global factor (S-e, snippet). Font formats named in the manual: PostScript Type 1, OpenType and TrueType (snippet only, S-e). Limits: 50,000 characters per text object (S-e, snippet). The Python TextCurve reference was not retrieved.

5. Python libraries. fontTools 4.69.1: MIT, Python 3.11 or later, released 2026-11-25 (6); the instancer supports glyf/gvar and CFF2 (5). Its page does not say whether it reads kerning pairs; that is a guess, to be checked. uharfbuzz 0.57.0: Apache-2.0, Python 3.11 or later (7); its page did not show the feature API, so the hb_feature usage comes from the C documentation (3). freetype-py 2.5.1: BSD, Python 3.7 or later, released 2024-08-29; glyph outlines and bitmaps, no kerning or variations stated (8). Blender 5.3 runs Python 3.13 (per the brief; not verified on a page), which fits all three minimums.

6. Font management and licences. Houdini browses system and file fonts (11); Maxon's font menu shows previews (1). Favourites, families and missing-font handling were not found in any opened source; this is a gap. Licences: the OFL permits 3D outlines and bundling (13) and is silent on broadcast; Adobe's fonts cover film and broadcast, and other foundries' fonts need their own licence (S-b, snippet). Each font therefore needs its own licence check.

## What this means for the tool

- must | Per-font licence record, with a warning for film and broadcast use. Read each font's own licence; OFL is source 13, foundry licences are not in the opened set (S-b). Way: metadata field read at import, not a library.
- must | Per-character, per-word and per-line outputs as the effect API. Blender's node already outputs Curve Instances, Line and Word (9). Sources: 9, 1, S-c.
- must | Pair kerning from the font, computed once in Python and stored as a table, not recomputed in nodes. Way: fontTools for reading (6), uharfbuzz for advances (7); Houdini's automatic kerning is the benchmark (11). The reading route is a guess until checked.
- must | Explicit fallback for a missing or invalid font. Blender's Font input is a datablock with a built-in default (9), so the tool must report the substitution.
- should | OpenType feature choice (liga, smcp, tnum, ss01). Way: uharfbuzz with hb_feature (3, 7). Feasibility is a guess: the Blender node takes characters, not glyph IDs (9), so substituted glyphs would need their own path.
- should | Weight and width instances made in Python before use. Way: fontTools instancer (5, 6). Animating between instances is not verified (see gaps).
- should | Viewport handles for per-letter tracking and baseline shift, as Maxon offers (1). Way: custom gizmo in Blender Python; Blender's node has none (9).
- should | Column layout with digit grouping for vertical text (2). Way: node group placing instances per column, using the Line and Word outputs (9).
- nice | Kerning exposed as data, since Maxon cannot keyframe kerning (1). Way: per-pair attribute table (see the kerning must).
- nice | Per-unit styling (bold or italic per word) via one text per style, joined in the node graph. Blender needs one font file per style (S-e). Way: guess, not verified.
- nice | Oblique slider, as Houdini offers (11). Way: a shear transform in the node graph.
- nice | Font browser with previews and family grouping. Maxon previews (1) and Houdini's browser (11) are the references; way: a Python UI reading the font's name table (guess).
- nice | Complex-script shaping for Arabic, Indic and vertical CJK via HarfBuzz (3, 4). Not verified for any motion tool; treat as later work.

## Gaps and conflicts

- Refused (403): Adobe After Effects Character panel, variable axes and text animator pages; Adobe Fonts licence page; Cavalry Medium article; Blender Text manual (5.2 properties); Blender String to Curves manual page (dev URL). Snippets only.
- Conflict: fontTools instancer, current page (5) says glyf and CFF2 are supported; an older snippet (S-d) said TrueType only. Both reported; the current page is the one opened.
- Not found: DCC animation of variable axes; Arabic, Hebrew and Indic handling in motion or 3D tools; favourites and family management in any tool page; Blender's Python TextCurve API.
- Not verified: the HarfBuzz licence (page silent; not checked); the uharfbuzz upload date; Blender 5.3's Python version (brief states 3.13).
