# Bucket 4: production workflows for 3D text and titles (web research, 2026-12-29)
"n/v" = not verified from a fetched page.

Method note: pages were read through a fetch tool that returns a model-made extract, so quotes and figures are not
checked word for word. "Needs" lines are this researcher's reading of each source unless the source says otherwise.
Durations and effects not listed for an entry were not on the page (n/v).

1. Aquaman main title, Filmograph interview (Art of the Title) - https://www.artofthetitle.com/title/aquaman
   - Workflow: Maya + Redshift (rented monthly), Houdini for dense elements, Cinema 4D + After Effects for the title-card transition. Pitch February 2018, delivered end of October; ten weeks of dedicated production. How the 3D type itself was built: n/v.
   - Effects and looks: underwater look from colour correction, bubbles and dust motes; bioluminescence; explosion with bubbles and fire.
   - Pain points: Houdini results can only be judged late; GPU, power and network strain near delivery; Mac/PC cross-rendering; late client requests forced a change from the previs.
   - Needs: cheap "atmosphere" (particles, grade) that sells a look without full simulation; early previews of heavy effects; changes that do not force a rebuild.

2. Spider-Man: Into the Spider-Verse end titles, Alma Mater (Art of the Title) - https://www.artofthetitle.com/title/spider-man-into-the-spider-verse
   - Workflow: Adobe + Cinema 4D + After Effects; two concept rounds; client asked for a simpler, more graphic second direction; each credit card tailored to its scene; stereo delivery via an After Effects plug-in.
   - Effects and looks: halftone, Kirby dots, overprint, spray paint and stencils, screen-print comic, hand-drawn sticker tags, black-and-white 1930s noir.
   - Pain points: flat textures had to survive stereo 3D without moire; a print-look plug-in made the work more tedious.
   - Needs: built-in print/grunge/halftone surface presets that stay stable in 3D and in motion; per-card style overrides on one shared layout.

3. Made in Frame: Imaginary Forces and the Foundation titles (Frame.io blog) - http://blog.frame.io/2022/09/12/made-in-frame-imaginary-forces-foundation/
   - Workflow: research and references first; After Effects, Photoshop, Cinema 4D, X-Particles, then Houdini for refinement; hundreds of simulation iterations; remote review with frame-accurate notes. Development took months.
   - Effects and looks: particle mural, typography moving to music, saturated red propaganda palette, hard angles, tuned shimmer and reflection.
   - Pain points: very large parameter space (density, reflectivity, motion); hard to decide when it is done; remote coordination.
   - Needs: saved variants that can be compared side by side; draft-quality particle preview.

4. Behind the scenes at OFFF Barcelona 2026, 55 titles (Maxon) - https://www.maxon.net/en/article/behind-the-scenes-at-offf-barcelona-2026-case-study
   - Workflow: Cinema 4D + Redshift (about 85% of the studio's 3D work), Houdini for one chapter; about 45 days for roughly 10 minutes of titles in three chapters; several artists, strongest iterations picked. Vendor source.
   - Effects and looks: bold saturated colour, graphic style, animated procedural noise textures in loops; 3D landscapes on a facade.
   - Pain points: 8K+ at 50 fps render load (rendered 4K at 25 fps and AI-upscaled); non-flat projection surface; scenes built about 35% wider than visible.
   - Needs: resolution/fps-independent setups; loopable procedural animation; safe-area and overscan controls; one look shared by many titles.

5. Kinetic typography in true 3D (Maxon solutions page) - https://www.maxon.net/en/solutions/kinetic-typography
   - Workflow: text object, kerning, extrude + bevel, staggered per-letter animation with effectors and fields, dynamics, then Redshift or live link into After Effects. Variants stored as "Takes" and batch-rendered. Vendor positioning.
   - Effects and looks: stagger/scale reveals, partial-phrase animation, shatter, bounce, inflate, burn; metal, wood, clay materials.
   - Pain points (as named): presets cannot follow custom moves; hand keyframing letters is slow; late copy changes break builds; 2D tools fake lighting.
   - Needs: changing the string must keep the animation; per-letter stagger with a range/field; variant sets plus batch render.

6. Viz Pilot and Viz Pilot Edge workflow (Vizrt documentation) - https://docs.vizrt.com/viz-pilot-guide/8.9/Workflows.html and https://docs.vizrt.com/viz-pilot-edge-guide/3.7/Introduction.html
   - Workflow: designer builds scenes in Viz Artist and exposes only the editable objects; a form is generated from them; scripts guide the person filling it; journalists fill, preview and save into the newsroom rundown; operator plays on air. Templates have variants and are grouped by show.
   - Effects and looks: n/v.
   - Pain points: not stated; the design implies that non-designers must not be able to break the design.
   - Needs: designer/filler separation, few exposed fields, fill form, preview before output, variants per template, grouping per show.

7. XPression real-time graphics (Ross Video product page) - https://www.rossvideo.com/live-production/graphics/xpression/
   - Workflow: templates for 2D and 3D graphics; live data bound through DataLinq; block-based visual logic for transitions; newsroom clients offer pull-downs and checkboxes; WYSIWYG preview. Vendor source.
   - Effects and looks: switchable 2D/3D text, any language and writing direction.
   - Pain points (implied): consistency under live pressure, data lag.
   - Needs: 2D/3D switch on the same text, data binding, menus instead of free parameters, what-you-see-is-what-airs preview, international scripts.

8. ManvsMachine, Nike Air Max Day identity and typeface (It's Nice That) - https://www.itsnicethat.com/features/nike-air-max-manvsmachine-30-years-airmax-day070417
   - Workflow: letterforms developed together with the graphics and tested early with texture and in 3D scenes; grew from one logotype into a full typeface so it could serve both 2D and 3D. Project tools include Cinema 4D, Houdini, After Effects, V-Ray. Timeline "tight", figure n/v.
   - Effects and looks: glossy metal, inflated (air bubble) forms, mesh panels, leather and stitching, construction diagrams.
   - Pain points: one type system had to hold up across many styles and media.
   - Needs: one text, many material styles; inflate/bubble profile; simple bold fonts that survive 3D.

9. Creating a cinematic title sequence in Cinema 4D and Redshift (The Rookies breakdown, student/junior work) - https://www.therookies.co/blog/breakdowns/creating-cinematic-title-sequence-cinema4d-redshift
   - Workflow: mind maps, music playlist, storyboard; 3D in Cinema 4D/Redshift; credits set in After Effects, not in 3D. Duration n/v.
   - Effects and looks: elegant serif standing alone, growing line, black/white with one red accent, slow motion, close-ups.
   - Pain points: lighting needed much trial and error; ideas too complex had to be cut; small hand fixes to finish the title.
   - Needs: ready light rigs with safe defaults; restrained "elegant serif on dark" preset.

10. How to automate lower thirds in After Effects (Plainly Videos blog, vendor) - https://www.plainlyvideos.com/blog/automate-lower-thirds-in-after-effects
    - Workflow: design once, mark dynamic layers, upload, map CSV columns (one row = one lower third), render several formats (horizontal, square, vertical) from one data file in the cloud; output delivered to Drive/Dropbox/Frame.io/API. Claimed: 80 names from about 4 hours to about 15 minutes (author's estimate).
    - Effects and looks: n/v.
    - Pain points: retyping, typos, local render locks the machine, manual export and renaming, every revision repeats the job.
    - Needs: CSV import, batch render with automatic file names, multi-aspect output, re-run after a spreadsheet edit.

11. "Batch create lower thirds in Premiere Pro" (Adobe community) - https://community.adobe.com/t5/premiere-pro-discussions/batch-create-lower-thirds-in-premiere-pro-in-windows/m-p/15541415
    - Workflow: 600 photos and an Excel list of 600 names; static name captions. Suggested fixes: a paid/extra extension or After Effects scripting.
    - Effects and looks: plain static lower third.
    - Pain points: no obvious built-in way; typing names one by one.
    - Needs: built-in spreadsheet-to-titles; no scripting required.

12. "Multiple names to multiple lower thirds" (Adobe community, After Effects) - https://community.adobe.com/t5/after-effects-discussions/multiple-names-or-texts-to-multiple-lower-thirds-or-compositions-to-multiple-render-queues/m-p/10417891
    - Workflow: animated lower third, 100+ names; type, render, wait, repeat. Recommended: third-party "Comps from Spreadsheet" script.
    - Effects and looks: n/v.
    - Pain points: repetition and render waiting.
    - Needs: list-driven batch render with unattended queue.

13. "Spreadsheet-driven MOGRT in Premiere Pro 2025" (Adobe community) - https://community.adobe.com/questions-729/spreadsheet-driven-mogrt-in-premiere-pro-2025-1413517
    - Workflow: After Effects builds a CSV-bound Motion Graphics template, editor uses it in Premiere.
    - Effects and looks: n/v.
    - Pain points: after a UI change the place to attach or swap the CSV was hard to find; documentation lagged.
    - Needs: one obvious, stable "data file" field with a reload button.

14. "Data-driven templates fail in non-English Premiere" (Adobe community, older CC 2019 thread) - https://community.adobe.com/questions-729/problem-with-new-data-driven-motion-graphics-templates-not-english-localized-premiere-1346243
    - Workflow: CSV expressions refer to property names; in the Italian UI the names differ.
    - Effects and looks: data-driven bar chart.
    - Pain points: template breaks by UI language; every expression retyped by hand.
    - Needs: data binding by stable identifiers, independent of UI language. Relevant to Blender, which can translate names of newly created data (behaviour for Easy Text n/v).

15. Multi-dimensional 3D typography in Cinema 4D (School of Motion) - https://www.schoolofmotion.com/blog/3d-typography-cinema-4d
    - Workflow: two extruded words, one turned 90 degrees, boolean intersection, parallel camera, two rotation keys.
    - Effects and looks: word-to-word flip illusion, flat emissive white faces/sides against black, orthographic camera.
    - Pain points: only works with even-height fonts; pivot fix and manual easing.
    - Needs: such tricks as one-click presets with the pivot handled and font limits explained.

16. BCON26 "Mathemagics" presentation source (BlenderArtists post, John Einselen's talk) - https://blenderartists.org/t/bcon26-mathemagics-presentation-source/1653968.md
    - Workflow: Blender 5.2; Geometry Nodes for text animation, shaders in Eevee; extra free extensions only for animation and output automation.
    - Effects and looks: UV scroll and displacement, shader line drawing, seamless radial loops, cheap volumetric clouds from looping 3D Voronoi.
    - Pain points: not stated on the page.
    - Needs: real-time (Eevee) looks; output automation next to the node setup; loopable effects.

### Weaker leads (search extract or listing only, all n/v)
- MOGRTizer lower-third set: portrait/square/landscape demands and per-clip result log (page returned 403) - https://digitalproduction.com/2026/11/26/mogrtizer-premiere-ograf-resolve-templates.md
- NBC Sports regional graphics: less 3D, flatter team-colour look, far fewer templates after moving to XPression (403) - https://www.newscaststudio.com/2024/09/26/nbc-sports-regional-networks-insert-graphics-cloud-workflow/
- Optus Sport rebrand: moved away from metal, shine and heavy 3D; designed for varying word lengths - https://www.behance.net/gallery/96498507/Optus-Sport
- Fox Sports MLB 2021 package: in-house, Cinema 4D + Octane, refreshed every three years - https://www.sportsvideo.org/2021/10/07/mlb-postseason-2021-foxs-new-graphics-package-showcases-gamification-natural-elements-of-baseball/
- Ross Video job "Graphic Designer - 3D Animation": Cinema 4D as core skill - https://designproject.io/jobs/jobs/graphic-designer-3d-animation-job-req-number2026-093-at-ross-video-v6u27d
- "Great looking 3D type and logos" (Greyscalegorilla): the basics are typeface choice, kerning, bevels, textures (page read, but only a topic list) - https://greyscalegorilla.com/great-looking-3d-type-and-logos-cinema-4d-tutorial

## Patterns across the bucket
The sample is small and search-driven; the ranking is a count within the 16 entries, not a market measurement.
No direct job-posting, Reddit or mograph.net thread was read, and no neon, liquid or glass title case study was found.

- **Looks, by how often they appear:** (1) extrude + bevel with solid PBR materials, especially metal/reflective (3, 5, 8, 15); (2) per-letter reveals and staggered or physical motion, including particles and simulation (1, 3, 5, 16); (3) procedural/animated or print textures: noise, halftone, spray, stencil (2, 4, 16); (4) clean flat lower thirds and captions (10, 11, 12, plus templates 6, 7); (5) inflated/soft forms (5, 8); (6) emissive or graphic orthographic looks (15) and restrained serif on dark (9).
- **Flat is competing with 3D** in daily broadcast work (Optus and NBC, both n/v), while hero titles and identities stay richly 3D (1-4, 8). A tool should make "clean, shallow, readable" as easy as "shiny and deep".
- **Top needs:** (1) text change never breaks animation or layout (5, 6, 10); (2) list/CSV input with batch render and automatic file names (10, 11, 12); (3) templates with few exposed fields plus variants (5, 6, 7); (4) preview and draft quality (1, 3, 6, 7); (5) several formats from one setup (4, 10, MOGRTizer n/v); (6) safe, language-independent data binding and international text (7, 14); (7) ready light and camera rigs and style presets (8, 9).
- **"Faster" means:** no retyping, unattended rendering, no rebuild after client notes, and seeing the result before the render. Name-list jobs are 60 to 600 items (11, 12; search extract mentions 61, n/v).
- **"Better" means:** one consistent system across many titles (4, 6, 8), readable type that fits any word length, and controlled lighting without trial and error (9).
- **Time scales:** hero sequences take weeks to months (1: ten weeks of production; 3: months; 4: about 45 days for 55 titles); routine captions are expected in minutes (10).
- **Realistic in a Blender node tool (Geometry Nodes):** extrude, bevel profiles, inflate-like profiles, material presets (metal, emissive, clay, halftone/grunge shaders), per-letter stagger and reveals with a range control, loopable noise, light/camera rigs, one text input that drives everything. These are feasibility judgements, not tested here.
- **Needs the add-on (Python):** CSV import, batch render with file naming, variant/preset save and load, output format presets (16:9, 1:1, 9:16) with safe areas, draft/final quality switch, auto-fit of long names (could also be partly in nodes), font and overflow checks.
- **Out of scope or unrealistic:** live playout and newsroom integration (Vizrt/Ross), MOGRT export, heavy fluid or particle work at Houdini level.
