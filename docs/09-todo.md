# To-do (living list; newest decisions on top of each block)

Updated 2026-12-29. Owner's standing rules: everything in the repo, nothing lost; research before building
("don't reinvent the wheel", bucket method: 5 buckets × 10 good hits, compare, dedupe, repeat until 10 good hits
overall); the owner does no git by hand; backups before touching anything on the PC.

## Now

- [x] **3.0.6 built on the owner's PC** (branch `claude/local-update-button-3.0.6`, `CHANGELOG.md`): the
      Update button brings a file made with an older version to the installed one (`docs/07-handover.md` §1).
      Next for the update path: rewrite the F-curve paths, so keyframed inputs no longer stop it; carry the
      wiring of a user's own tree that contains Easy Text groups.
- [x] **3.0.5 released** (tag `v3.0.5`, CI release with the zip, `CHANGELOG.md`), after 3.0.4 (tag `v3.0.4`).
      3.0.5 is the merge made on the owner's PC: main (`.ET Profile`, `.ET Layers`) plus the released line
      (control panel theme and layout, sidebar cards, bevel limit, plate relief top). Rebuilt with 5.2.0,
      checked in 5.2.0 and 5.3.1 (`docs/07-handover.md` §1).
- [ ] Known defects after 3.0.5 (`CHANGELOG.md`, Known limits): plate shading under glossy light, euro sign
      with Even-Odd, empty material slot, marks at very wide bevels, material slots do not follow a changed
      material.
- [ ] Owner's wishes from the local session (2026-12-28 and 29), not started: an update check at Blender start
      from the GitHub zip (its key stays on the PC, never in the repository or the zip); dialogs and GUI helpers
      after the functions (research report on the PC under `dist/research/reports/`); a control interface
      closer to v2.1, last of all.
- [x] **Local work on ClarkParker-PC arrived** as `claude/local-release-3.0.4`, `claude/local-merge-3.0.5` and
      main `a6506a3` (3.0.1 to 3.0.5, pushed from the PC with the owner's go-ahead); the cloud session re-checked
      main (lint, tests, build, smoke, verify: all pass) and fast-forwarded the docs commit `4c4ef41`. The
      card "local check (current rules)" is superseded by this work. Earlier local session left
      `O:/PlugIn-DEV/EasyText_v2.1_backup` and `dist/easytext_v3_demo_test.blend` (list, do not delete).
- [ ] **Owner's test round** per `docs/06-test-guide.md` (demo file, mesh quality and UVs, add-on). Collect findings.
- [x] Research round 2 (reuse, not reinvent): 50 hits in 5 buckets, 10 picks in concept §3c, reports under
      `docs/reference/research-round2/`.
- [x] `claude/proto-layers` (material layer engine) merged into main, re-verified (smoke, verify, lint, tests);
      plate faces now follow the Plate checkbox alone. Screenshots of the panel still to regenerate.
- [x] `claude/proto-profiles` (edge profile presets) merged into main at its green head 3ea641f and re-verified
      (lint, tests, smoke, verify incl. four profile cases). Open from its report: Profile Type / Profile Curve
      sit inside the Bevel panel, which shifts later socket identifiers against files saved before (no test
      round yet, so harmless now; the update path for old files covers it before any release); Ogee is a
      cyma recta meeting the side at 90 degrees, a tilted variant is a library entry later.
- [ ] Layers follow-ups: hide the eight slots in the modifier until the layer UI exists (L2); letter index
      counts spaces, so "every 2nd letter" counts positions, not visible letters (prefix count in Text Source);
      decide 1-based `et_layer` (current) vs 0-based.

## Decided, not yet built (see `docs/08-concept-upgrades.md`)

- [ ] v3.1 Look: material layers (L1–L5), edge profile presets + editor + front/back bevel (P1–P3), variants
      (V1–V2), fade/colour per letter (M1), user presets (A4). L1 + L3 prototyped headless on branch
      `claude/proto-layers` (`.ET Layers`, smoke check included); L2 (UI), L4, L5 open.
- [ ] **Levels (new wish 2026-12-28)**: stacked copies of the text inside one object, each level inset or outset
      from the outline, shifted in depth, scaled from a common centre (innermost smallest, growing outward or the
      reverse), each with its own profile, material and optional image; a large profile library plus a profile
      editor. Engine decided: pyclipper bake in the add-on (concept §3c). Goes into v3.1 Look after the layers.
- [ ] **Neon sign (new wish 2026-12-29, "for a later extension")**: tubes along the letter outlines with ends
      bent to the wall, stands on every Nth point, a sagging wire between the letters. Recorded only: no version
      assigned, nothing built. Outline and open points in `docs/reference/neon-sign-generator.md`.
- [ ] v3.1b Design track: image tiles for fonts and presets, Studio window (viewport + settings), slim sidebar,
      node-editor preview, painted branded surface; gizmos and Asset Shelf open.
- [ ] v3.2 Motion and flow: selectors, text on path, kinetic preset library, counters, CSV/render queue,
      keyframe helpers, draft mode and benchmarks.
- [ ] v3.3 Type: font browser, family index and filters, favourites, missing-glyph warning and licence check,
      shaping pipeline prototype. (The update path for old files is built: 3.0.6.)

## Guard rails added 2026-12-28

- Local sessions verify the remote (`github.com/ClarkParker/EasyText2026`) and the branch before every commit or
  push; a working copy that points elsewhere is reported, not used (CLAUDE.md, handover §5 step 0).

## UI split (owner's rule, 2026-12-28)

- Sidebar: at the top one big button that opens the work window (Studio). Below it only deep configuration that
  changes the workflow, not the look: folders, preview quality, render depth, defaults; everything collapsed and
  explained in plain text.
- The work itself (style, font, levels, copies, materials, animation) lives in the painted Studio surface: big
  preview, big controls, complete.
- Node-editor control panel stays the second full UI (v2.1 principle).

## Open decisions for the owner

1. Layer system fixed at 8 slots in the nodes?
2. OpenType shaping as a baked pipeline, or skip?
3. Variable fonts now or later?
4. Google Fonts download (network permission) yes or no?
5. Release order v3.1 Look → v3.1b Design → v3.2 → v3.3?
6. Studio window with live viewport as the main dialog (decided for now); gizmos and Asset Shelf later?
7. Who steers the next phases: this cloud session (default) or a local session on the PC (needs a prompt)?
   The owner in the local session, 2026-12-29: the local machine steers the cloud chats; the 3.0.5 merge went
   to main from the PC with the owner's go-ahead. Whether that becomes the standing rule in `CLAUDE.md` is
   still to confirm.

## Done (for the record)

- Phase 1–4 built and verified: ET Text Mesh, Easy Text control panel (v2.1 style), .ET Animation, .ET Plate,
  ET Light Rig, camera orbit, add-on with sidebar, package, CI, docs 01–08, 5.3 compatibility check, research
  reports under `docs/reference/`.
