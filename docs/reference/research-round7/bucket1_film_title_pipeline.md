# Bucket 1: film title pipeline (main titles, opening credits, end credits), web research 2027-01-01

Method note: sources were opened with a fetch tool that returns a model-made extract. Quotes are short and taken from that extract, so they are not checked word for word. "shows" = the source documents practice; "asserts" = a vendor, forum or secondary claim. Claims marked "snippet only" come from search results that were not opened. Netflix partner-help pages could not be read: the URLs redirect to a JavaScript "Knowledge Hub" shell, so Netflix figures below are snippet only.

## Sources

### 1. Endcrawl home page
- URL: https://endcrawl.com/ (undated; page shows copyright 2012-2026)
- Shows: a web service for end-credit rolls, with imports, shared review, and output up to DCI 4K (4096x2160) and anamorphic framing. Outputs listed: ProRes 4444 XQ/4444, DPX and TIFF sequences, straight alpha on some plans. Episodic plans list duration limits (60 s Pro, 300 s Plus per episode). No scroll speed stated.
- Quote: "Up to UHD and 4k." (extract)

### 2. DaVinci Resolve Club, rolling credits guide
- URL: https://davinciresolveclub.com/davinci-resolve-rolling-credits/ (updated 2026-12-15)
- Asserts (secondhand): Endcrawl help centre gives 3 px/frame for HD, 6 px/frame for UHD; Endcrawl blog gives 3 to 5 to 7 for UHD. Gives the duration formula (credits height + frame height) / px per frame / fps. Lists other forum figures (1 to 4 px/frame at 23.976 to 25 fps).
- Quote: "3 pixels per frame; stick to 3 or 4 if at all possible" (extract, Endcrawl help centre as quoted)

### 3. Frame.io blog, "The Gray Man" main-on-end titles (Sarofsky)
- URL: http://blog.frame.io/2022/11/03/made-in-frame-the-gray-man-netflix/ (2022-11-03, updated 2023-12-14)
- Shows: studio joined in script phase; storyboard thumbnails replaced by 3D scenes; Cinema 4D build and camera animation; After Effects for particles, glows and beauty passes; Frame.io review inside After Effects; locator titles in Heading Now Extra Bold, built in After Effects to read on dark and bright backgrounds. No delivery format given.
- Quote: "Frame-accurate comments and drawn annotations" (extract)

### 4. Adobe blog, The Suicide Squad titles (Sarofsky)
- URL: https://blog.adobe.com/en/publish/2022/01/14/packing-a-punch-with-the-suicide-squad-titles (2022-01-14)
- Shows: Illustrator for custom letterforms and typesetting, each name on its own layer, linked into After Effects so spelling or kerning changes flow into the timeline; Cinema 4D composition renderer for quick 3D extrusions inside After Effects.
- Quote: "a new and unique typeface for this project" (extract)

### 5. Art of the Title, Spider-Man: Into the Spider-Verse end titles (Alma Mater)
- URL: https://www.artofthetitle.com/title/spider-man-into-the-spider-verse (2019-04-15)
- Shows: After Effects as the hub; Photoshop, Illustrator, InDesign, Premiere and Cinema 4D; two concept rounds; each credit card designed for its scene's look; stereo composites made with a plug-in, with halftone and texture depth tested to avoid moire.
- Quote: "Two rounds of presentations" (extract)

### 6. School of Motion, Perception end titles for Lightyear
- URL: https://www.schoolofmotion.com/blog/perception-designs-the-end-titles-for-lightyear (undated; page shows copyright 2026)
- Shows: Cinema 4D (modelling, etching), Redshift (render), After Effects (comp), Nuke (final delivery, mattes embedded in EXR); black-and-white displacement passes per name; stereo rendered with an off-axis camera, extra render padding to adjust depth later.
- Quote: "off-axis camera" (extract)

### 7. Adobe blog, Agatha All Along titles (Perception)
- URL: https://blog.adobe.com/en/publish/2025/03/05/crafting-the-title-sequence-for-disneys-agatha-all-along-with-perceptions-christian-haberkern (2025-03-05)
- Shows: Premiere Pro and After Effects as main tools, Mocha Pro for tracking and masks, Dynamic Link between the two apps; several design directions presented, client chose one. Type and 3D making: not described.
- Quote: "Dynamic Link lets him move between the two Adobe apps" (extract)

### 8. WGA, Theatrical Credits Procedures (guild guide)
- URL: https://www.wga.org/contracts/credits/manuals/theatrical-credits-procedures (undated)
- Shows: the writing credit generally gets its own card next to the director's credit; main and end titles must go to the WGA for approval before prints are made; if personal names appear in the main titles, the writing credit must appear there too. Size and duration of credits: not addressed in this guide. The Screen Credits Manual itself was not opened.
- Quote: "before any prints are prepared" (extract)

### 9. Amazon Prime Video Tech Docs, Dolby Vision and Atmos delivery
- URL: https://videocentral.amazon.com/support/de_DE/dolby-delivery (2026-12-09)
- Shows: HDR master as ProRes 4444 XQ or 4444 in MOV with a separate Dolby Vision sidecar XML, Rec. 2020 or P3 primaries with D65 white, 12-bit 4:4:4; SDR mezzanine ProRes 422 HQ; Atmos as BWF-RF64; test-delivery phase before production.
- Quote: "requires a test delivery phase to validate content and delivery workflow" (extract)

### 10. Amazon Prime Video Tech Docs, dub cards
- URL: https://videocentral.amazon.com/support/de_DE/delivery-experience/dub-cards (undated; copyright 2027)
- Shows: one dub card per dubbed language, 3 to 6 seconds, crediting major voice actors; must match the feature's resolution and frame rate and carry a silent audio track; an SDR dub card is required for HDR titles.
- Quote: "Each dubbed language track needs its own dub card." (extract)

### 11. SMPTE, ST 2067 (IMF) standards page
- URL: https://www.smpte.org/standards/st2067 (undated)
- Shows: IMF as a suite (core constraints, composition playlist, essence, audio labels, sidecar map, application profiles); it exists for exchanging multiple versions (airline, foreign language) of one finished work. Some parts are still drafts.
- Quote: "a file-based media format that simplifies the delivery and storage" (extract)

Snippet only (search results, not opened):
- S-a. Netflix DCP spec page (https://partnerhelp.netflixstudios.com/hc/en-us/articles/4417542010387-Digital-Cinema-Package-DCP-Specifications-Requirements): 4K container 3996x2160 (flat) or 4096x1716 (scope); 2K only with approval; 4K at 24, 25 or 30 fps. Conflicts with the DCI original (24 fps at 4K, 48 fps at 2K only), which was not read from a primary.
- S-b. Netflix HDR pages: HDR master P3 D65 PQ, 12-bit; SDR BT.709, 10-bit; HDR IMF mezzanine as 16-bit TIFF, SDR as 10/16-bit DPX (https://backlothelp.netflix.com/hc/en-us/articles/360000599948-Dolby-Vision-HDR-Mastering-Guidelines).
- S-c. Netflix title-safe page (https://backlothelp.netflix.com/hc/en-us/articles/4406208331923-Title-Safe-and-Safe-Action-Best-Practices): "Title Safe - 90% of 16x9 full frame" (snippet). SMPTE classic values are 90% action-safe and 80% title-safe. ITU-R BT.1848 lists a 3.5% margin. Three figures disagree; all are reported, none is chosen.
- S-d. Netflix IMF glossary (https://partnerhelp.netflixstudios.com/hc/en-us/articles/360049545374-IMF-Glossary): a textless version is the texted package minus all titles and credits, sent only after QC approval of the texted version (snippet).

## Patterns
1. The title house works in a layered chain: design and type in Illustrator or Photoshop (3, 4), motion, comp and grade in After Effects (3, 4, 5, 6), 3D in Cinema 4D with Redshift (3, 6), final delivery from Nuke or a DCP/IMF tool (6, 9, 11).
2. The Cinema 4D composition renderer and the Adobe link let type changes flow into the timeline without a rebuild (4, 7).
3. Type is designed per project from period references, each name is its own layer, and each credit card is tailored to its scene look (4, 5).
4. Review is frame-accurate and inside the host app, with version notes carried forward (3, 2).
5. Roll speed is set in whole pixels per frame, and length is the only speed control (1, 2).
6. Delivery is fixed per platform: ProRes 4444 masters with sidecar metadata, separate SDR mezzanines, test-delivery phases, and per-language cards (9, 10, 11).
7. Stereo is a separate render path with depth padding and off-axis cameras (5, 6).
8. Guild rules fix the order and the writing-credit card position, and approvals come before prints (8). Duration and size rules were not found in the sources read.

## Answers
1. Screenplay to delivered titles: the studio joins in the script phase, storyboards and concept rounds follow, then 3D or 2D build, review and comp, then delivery (3, 5, 6, 8). Who does each step: the title designer or studio creative director leads concept and style (3, 4); the 3D or type artist builds (3, 4, 6); the comp artist finishes (3, 6, 7); the guild approves credit wording (8); the distributor and its spec set delivery (9, 10, 11). Snippet only: an editorial/VFX/finishing split for feature films is not confirmed by an opened source.
2. Deliverables: opened sources give DCI 4K containers and 2K only by approval (S-a, snippet), ProRes 4444 XQ/4444 and DPX/TIFF with alpha (1), ProRes 422 HQ SDR (9), P3 D65 PQ HDR with Dolby Vision XML (9, S-b), IMF packaging (11), and textless versions that are video-only (S-d). Frame-rate tables conflict (S-a against the DCI original, not read). ACES, P3 and Rec. 709 appear only in Netflix and Prime snippets (S-b, 9).
3. Text rules: the writing credit gets its own card near the director's credit and titles are approved before prints (8). Title-safe figures conflict: 80% and 90% (SMPTE, snippet), 90% (Netflix, S-c), 3.5% (ITU, snippet). Legal lines and guild size or duration rules: not verified.
4. Amount of text: Endcrawl lists episodic duration caps (1). Roll speed: 3 px/frame at HD, 6 at UHD (2, secondhand from Endcrawl). Length formula: (height + frame) / px per frame (2). Feature card counts per title: not found in the sources read.
5. Tools: After Effects is the common 2D and comp tool (3, 4, 5, 7); Cinema 4D with Redshift for 3D (3, 6); Nuke for final delivery (6); Houdini and Maya appear in earlier bucket 4 but not in these sources. Blender: not found in any source read.
6. Language versions and late changes: dub cards are per language (10). Netflix credit translations come from an approved reference document (snippet). A late name change must reach every version: no opened source describes that workflow.

## What this means for the tool
- must: text stays linked to its layout and animation, so that a changed name updates the rolls, cards and renders without a rebuild (4, 7, 3).
- must: a roll mode with speed in whole pixels per frame, frame-rate-aware duration, and a formula shown to the user (2).
- must: output sizes set per container (DCI flat, scope, 2K, 4K, and HD) with correct frame rates, and an alpha or matte export (1, S-a).
- must: export as image sequences (DPX, TIFF, EXR) and ProRes 4444 with alpha, since these are the delivered formats (1, 9).
- should: one text source feeding several language or name versions, with a per-version override list (10, 11, S-d).
- should: a title-safe and action-safe guide drawn on the canvas, with the margin set by the user, because sources disagree on the numbers (S-c).
- should: a card layout per credit (one name per layer, card-level style) so each card can be tailored (4, 5).
- should: a textless export (all text off, same timing) alongside the texted one (S-d).
- nice: stereo depth padding or an off-axis camera option for 3D text (6, 5).
- nice: a draft preview at low resolution before the final render (3, 9).

## Not verified
- Netflix DCP, IMF, title-safe and HDR pages: redirect to a shell; only snippets. Re-check with a reachable copy.
- DCI and SMPTE primary specs: the DCI page returned 404; not read.
- WGA Screen Credits Manual (size and order rules): not opened.
- No 2026 feature-film title case study was found; the sources are mostly TV and end-title work, 2019 to 2025.
- Guild and legal credit sizes and durations: not found.
- Endcrawl's speed figures are secondhand (source 2).
