# Research round 7, bucket 2: data and interchange formats for a 3D title tool

Research date: 2027-01-01. Method: WebSearch to find sources, WebFetch to open them. A fetch tool returns a model-made extract, so quotes are as the extract gave them, not checked word for word against the page. Sources marked "snippet only" were seen in search results and not opened. Blocked pages are listed under "Not verified".

Sources opened: 21. Sources that could not be opened: docs.blender.org (HTTP 403 for the latest and 5.2 manual pages), ampas.github.io/ACES (HTTP 404), openusd and cryptomatte.io (see notes), tech.ebu.ch PDF (unreadable).

## Sources

### 1. Fountain syntax (fountain.io)
- URL: https://fountain.io/syntax
- Date: undated (page shows a 2023 copyright; latest changelog entry version 1.1, 2014-03-14)
- Shows: plain-text screenplay format. Title page is optional and comes first, with `key: value` entries such as Title, Credit, Author, Source, Draft date, Contact. Scene headings start with INT, EXT, EST, I/E or a forced `.`.
- Quote: "make it look like a screenplay" (golden rule of Fountain)

### 2. OpenTimelineIO on PyPI
- URL: https://pypi.org/project/OpenTimelineIO/
- Date: newest version 0.18.1, released 2025-11-09
- Shows: licence Apache 2.0; Requires Python >3.9.0; classifiers list Python 3.9 to 3.13.
- Quote: "OpenTimelineIO is an interchange format and API for editorial cut information."

### 3. WebVTT: The Web Video Text Tracks Format (W3C)
- URL: https://www.w3.org/TR/webvtt1/
- Date: 2026-05-20 (Candidate Recommendation Draft, not yet a Recommendation)
- Shows: file starts with `WEBVTT`; cues have `-->` timing with milliseconds; cues in start-time order; cue settings such as align, position, line, region.
- Quote: "This specification defines WebVTT, the Web Video Text Tracks format."

### 4. IMSC 1.2 Text and Image Profiles (W3C)
- URL: https://www.w3.org/TR/ttml-imsc1.2/
- Date: 2020-08-04 (W3C Recommendation)
- Shows: two profiles of TTML2, a text profile and an image profile; compatible with IMSC 1.1.
- Quote: "These profiles are intended to be used across subtitle and caption delivery applications worldwide"

### 5. IMSC 1.3 Text Profile (W3C)
- URL: https://www.w3.org/TR/2026/REC-ttml-imsc1.3-20260521/
- Date: 2026-05-21 (W3C Recommendation)
- Shows: improves on IMSC 1.2 (Annex L lists changes); the image profile is no longer specified in this version (from the Annex L heading list). Sources 4 and 5 disagree in scope: 4 has two profiles, 5 has only text.
- Quote: "intended for subtitle and caption delivery applications worldwide."

### 6. OpenTimelineIO documentation
- URL: https://opentimelineio.readthedocs.io/en/latest/
- Date: undated
- Asserts: OTIO is an API and interchange format for editorial cut data, often compared to an EDL. It holds clips, tracks, transitions, markers and metadata, but not embedded media; media is referenced.
- Quote: "OpenTimelineIO (OTIO) is an API and interchange format for editorial cut information."

### 7. OpenTimelineIO adapters (tutorial page)
- URL: https://opentimelineio.readthedocs.io/en/latest/tutorials/adapters.html
- Date: undated
- Shows: adapters for editorial formats are plugins in "Batteries-Included": AAF, ALE, cmx_3600 (CMX 3600 EDL), fcp_xml (Final Cut Pro XML). fcpx_xml is in "Additional Adapters", a separate repository. The page does not say which adapters are read-only or write-only.
- Quote: "These adapters are supported by the broader OpenTimelineIO community."

### 8. OpenTimelineIO releases (GitHub)
- URL: https://github.com/AcademySoftwareFoundation/OpenTimelineIO/releases
- Date: newest tag v0.18.1, 09 Nov (year 2025 from the heading)
- Shows: the v0.18.0 notes add Python 3.13 support (VFX Platform 2026) and disable 32-bit Python builds. The v0.18.1 notes give no Python range.
- Quote: "add support for python 3.13 (vfx platform 2026)"

### 9. pysubs2 on PyPI
- URL: https://pypi.org/project/pysubs2/
- Date: newest version 1.9.1, 2026-10-30
- Shows: licence MIT; Requires Python >=3.12; reads and writes SubStation Alpha, SubRip (SRT), MicroDVD, MPL2, TMP, WebVTT, TTML, SAMI and Whisper captions.
- Quote: "pysubs2 is a Python library for editing subtitle files"

### 10. pycaption on PyPI
- URL: https://pypi.org/project/pycaption/
- Date: newest version 2.3.17, 2026-11-17
- Shows: licence Apache 2.0; Requires Python >=3.10, <4.0. The PyPI text names no caption formats, so SCC, SRT, WebVTT and DFXP support is not confirmed from this page.
- Quote: "caption reading/writing module"

### 11. srt on PyPI
- URL: https://pypi.org/project/srt/
- Date: newest version 3.5.3, 2023-03-28
- Shows: MIT licence; Requires Python >=2.7; parses, modifies and composes SRT files. Last release is from 2023.
- Quote: "A tiny library for parsing, modifying, and composing SRT files."

### 12. pyaaf2 on PyPI
- URL: https://pypi.org/project/pyaaf2/
- Date: newest version 1.7.1, 2023-09-17
- Shows: MIT licence; the Requires-Python field lists old versions (>=2.7, excluding 3.0 to 3.6), so it is not a current 3.13 statement. Reads and writes AAF. Last release is from 2023.
- Quote: "A python module for reading and writing Advanced Authoring Format (AAF) files"

### 13. OpenColorIO documentation
- URL: https://opencolorio.readthedocs.io/en/latest/
- Date: undated (page lists "OCIO 2.6 Release")
- Asserts: OCIO is a colour management toolkit for motion picture production, and "compatible with" ACES. It supports many LUT formats. The page does not explain config roles.
- Quote: "OCIO is compatible with the Academy Color Encoding Specification (ACES)."

### 14. OpenColorIO on PyPI
- URL: https://pypi.org/project/opencolorio/
- Date: newest version 2.6.0, 2026-10-01
- Shows: licence BSD-3-Clause; no Requires-Python on the page; classifiers list CPython 3.10 to 3.14 with wheels for those versions.
- Quote: "OpenColorIO (OCIO) is a complete color management solution geared towards motion picture production"

### 15. OpenEXR (openexr.com)
- URL: https://openexr.com/en/latest/
- Date: latest version 3.5.5, 2026-11-22 (as shown on the page)
- Asserts: OpenEXR is the Academy Software Foundation file format for scene-linear HDR image data. It has "strong support" for multi-part and multi-channel files. The page does not name AOVs or deep images in detail.
- Quote: "OpenEXR files have strong support for multi-part, multi-channel use cases."

### 16. Cryptomatte (GitHub project page)
- URL: https://github.com/Psyop/Cryptomatte
- Date: undated (latest release shown as 1.4.0, no date)
- Shows: open-source ID-matte tool with a specification; BSD-3-Clause licence. The page does not say how IDs are stored in EXR channels. The cryptomatte.io site could not be resolved (DNS error).
- Quote: "Cryptomatte is licenced using the BSD 3-clause license."

### 17. OpenUSD release page (openusd.org)
- URL: https://openusd.org/release/index.html
- Date: undated (latest release shown as v26.11)
- Asserts: USD is an extensible platform for building animated 3D scenes. The page states no licence; only a Pixar copyright line and a Terms of Use link.
- Quote: "USD is a high-performance extensible software platform for collaboratively constructing animated 3D scenes"

### 18. glTF (KhronosGroup GitHub repository)
- URL: https://github.com/KhronosGroup/glTF
- Date: undated (the page notes the spec moved to AsciiDoc on 2021-09-23)
- Asserts: glTF is an extensible publishing format for 3D content. The page does not describe animation, PBR material mapping or custom attributes in its text; licence type is not named in the extract.
- Quote: "glTF defines an extensible, common publishing format for 3D content tools and services."

### 19. Netflix Timed Text Style Guide, general requirements
- URL: https://partnerhelp.netflixstudios.com/hc/en-us/articles/215758617-Timed-Text-Style-Guide-General-Requirements
- Date: undated; latest changelog entry 2022-10-07; an earlier entry (2021-03-02) added IMSC to the file-format section.
- Shows: TTML (section 13) and IMSC are named for subtitles and SDH. SCC, STL and SRT are not named on the page. The page sends readers to the current delivery spec for format details.
- Quote: "Always refer to the most recent Netflix delivery spec documentation for more information."

### 20. Endcrawl (end-credit software)
- URL: http://endcrawl.com/ (HTTPS URL redirected to HTTP)
- Date: undated
- Shows: imports rough credits from Excel or Word at no charge; video export depends on plan: H.264 or ProRes HQ on the entry tier; DPX, TIFF and ProRes 4444 XQ on higher tiers; alpha for TIFF and some ProRes 4444. The page gives no column specification.
- Quote: "Endcrawl imports them at no charge."

### 21. PRONOM record: Final Draft Document (The National Archives)
- URL: https://pronom.nationalarchives.gov.uk/fmt/1845
- Date: record added 2023-05-10
- Shows: FDX is XML-based from Final Draft version 8 on, developed by Final Draft Inc. The record does not describe the TitlePage or Paragraph elements.
- Quote: "fdx files are generated by Final Draft, software for writing and formatting screenplays."

## Snippet only (seen in search results, not opened)
- CMX 3600 EDL: TITLE and FCM header lines; `*` comment lines; a 1982 SMPTE Journal article (search result: journal.smpte.org) describes the line types. Source: search result only.
- pycmx (PyPI): the search result names version 1.2.2 and MIT licence; the PyPI page failed to load twice. Reads CMX 3600 and transitions. Source: search result only.
- EBU Tech 3264 (STL subtitle exchange, dated February 1991) and Tech 3360 (STL to EBU-TT mapping): the Tech 3264 PDF opened but could not be read as text.
- SMPTE ST 2075:2013: wraps STL inside MXF. Search result only.
- Blender Alembic: bug report 89649 (2021) says Alembic export lost Geometry Nodes output; current status unknown. Blender 5.2 manual lines about modifier evaluation. Search results only; docs.blender.org returned HTTP 403.
- Blender USD manual: search result says only armature-skinned meshes skip modifiers on export; Geometry Nodes not mentioned. Search result only.
- Blender OCIO manual: search result says the built-in config covers ACES and includes an ACES 2.0 view transform. Search result only.

## Patterns
1. Text interchange is XML or plain text and versioned per profile: the W3C profiles are current (3, 4, 5), and the streaming delivery spec points to TTML/IMSC (19). Both sources 4 and 5 show that profiles change between versions.
2. Subtitle Python libraries are permissive (MIT or Apache) and recently maintained: 9 (MIT, 2026), 10 (Apache, 2026). Older ones are stale: 11 (2023), 12 (2023).
3. Editorial exchange is mediated by OTIO and its plugins: editorial formats (cmx_3600, fcp_xml, AAF) are plugins, not core (6, 7). OTIO's Python reach is 3.9 to 3.13 (2, 8).
4. Colour and image: OCIO is BSD-3 and has wheels for 3.10 to 3.14 (14), with ACES compatibility (13). EXR is the carrier for multi-channel image data (15). ID mattes are BSD-3 (16).
5. Screenplays are plain text or XML: Fountain is plain text with optional title page keys (1); FDX is XML from version 8 (21). No source here gives a Python parser for either.
6. Credit lists enter as spreadsheets or documents and leave as picture formats with alpha (20); no source gives a column standard.
7. Scene exchange specs exist (17, 18) but their pages do not state how modifiers or Geometry Nodes output survive; this is the open question for 3D text.
8. Several sources are from 2023 or undated (1, 6, 7, 11, 12, 13, 16, 17, 18, 20), so their versions should be checked before a release decision.

## Answers
1. Screenplay formats: Fountain is plain text; its title page is optional and holds keys such as Title, Credit, Author, Source and Draft date, and scene headings begin with INT, EXT or EST (1). FDX is an XML file from Final Draft version 8 on (21); the record does not give its element names. A Python Fountain or FDX parser was not searched: gap.

2. Credit lists: Endcrawl takes rough credits from Excel or Word and exports picture formats with alpha (20). The page does not list the columns a production should use. The earlier bucket 4 report (production workflows, 2026-12-29) describes spreadsheet-driven lower-third batches, but its sources were not reopened here.

3. Subtitles and captions: WebVTT starts with `WEBVTT` and uses `-->` timings (3). IMSC 1.2 and 1.3 are the current TTML profiles (4, 5); Netflix refers to TTML and IMSC (19). pysubs2 (9) reads SRT, WebVTT, TTML and SAMI, with an MIT licence and Python 3.12 or later. srt (11) is MIT and last released 2023. pycaption (10) is Apache 2.0, but its PyPI text does not name the formats, so it is not confirmed for SCC. EBU STL and SCC: snippet only.

4. Editorial exchange: OTIO is an API and interchange format for editorial cuts (6), version 0.18.1, Apache 2.0, Python 3.9 to 3.13 (2, 8). OTIO reaches CMX 3600, FCP XML and AAF through plugins (7). pyaaf2 (12) is MIT and reads and writes AAF, but its last release is from 2023. For CMX 3600 parsing, the only source is the search snippet for pycmx (not opened).

5. Colour and image: OCIO 2.6 is BSD-3 with wheels for Python 3.10 to 3.14 (14), and it states ACES compatibility (13). OpenEXR 3.5.5 is the multi-channel carrier (15). Cryptomatte is BSD-3 and has a specification (16); its EXR layout was not read. Straight versus premultiplied alpha was not searched: gap. Blender's ACES configuration: snippet only.

6. Scene exchange: OpenUSD (17) and glTF (18) are open formats, but neither page states how modifier results, materials or attributes survive. Alembic: bug 89649 (snippet only) reports lost Geometry Nodes output in 2021, with no confirmed fix. The Blender USD manual text is available only as a search snippet and does not cover Geometry Nodes. The 5.3 behaviour must be tested in Blender on the PC.

## What this means for the tool
| Format | Read or write | What for | Library | Licence | Must / should / nice |
|---|---|---|---|---|---|
| SRT | read and write | subtitle and title timing | srt 3.5.3 (11) | MIT | must |
| WebVTT | read and write | web subtitle timing | pysubs2 1.9.1 (9) | MIT | should |
| TTML / IMSC | write | streaming delivery | pysubs2 (9) reads TTML; IMSC not checked as a library | MIT for pysubs2 | should |
| EBU STL | read and write | European broadcast subtitles | none verified | n/v | nice |
| SCC | read and write | US broadcast captions | none verified | n/v | nice |
| CMX 3600 EDL | read and write | place titles on the cut | pycmx (snippet only) | MIT (snippet only) | should |
| OpenTimelineIO | read and write | editorial cut interchange | OpenTimelineIO 0.18.1 (2, 8) | Apache 2.0 (2) | should |
| AAF | read | Avid or Pro Tools cut data | pyaaf2 1.7.1 (12) | MIT | nice |
| FCP XML | read and write | Final Cut cut data | via OTIO adapter (7) | see OTIO | nice |
| Fountain | read | scene headings and title page | none verified | n/v | should |
| FDX | read | screenplay title page and scenes | none verified | n/v | nice |
| CSV / spreadsheet | read | batch of names for renders | none verified (standard library not checked) | n/v | must |
| OpenEXR multilayer | write | title passes for compositing | OpenEXR 3.5.5 (15) | licence not on page | must |
| OCIO config | read | colour of titles over picture | OpenColorIO 2.6.0 (14) | BSD-3 (14) | should |
| Cryptomatte | write | matte per text object | specification (16) | BSD-3 (16) | nice |
| USD | write | scene exchange | OpenUSD v26.11 (17) | licence not on page | should |
| glTF | write | real-time scene exchange | Khronos spec (18) | n/v | nice |
| Alembic | write | animated mesh cache | none verified | n/v | nice |

Grades are this report's judgement, not sourced. Where "none verified" is written, the source search did not reach a library page.

## Not verified
- Blender manual pages (USD, glTF, Alembic, OCIO/ACES) returned HTTP 403; only search snippets were seen.
- ACES site (ampas.github.io/ACES) returned HTTP 404.
- EBU Tech 3264 PDF could not be read as text; STL fields are unconfirmed.
- pycmx PyPI page failed to load twice; version and licence are from a search snippet.
- SCC format, Fountain Python parsers, FDX Python parsers, and straight versus premultiplied alpha were not searched.
- Licence of OpenEXR, OpenUSD and glTF is not stated on the pages read.
- Cryptomatte.io did not resolve; the GitHub page was used.
