# To-do (living list; newest decisions on top of each block)

Updated 2026-12-29. Owner's standing rules: everything in the repo, nothing lost; research before building
("don't reinvent the wheel", bucket method: 5 buckets × 10 good hits, compare, dedupe, repeat until 10 good hits
overall); the owner does no git by hand; backups before touching anything on the PC; the two sessions (local on
the PC, cloud) are equal partners and agree through `docs/10-channel.md`; the local session makes the merges
into the main branch and the releases.

## Now

- [x] **3.0.13 built on the owner's PC**: channel order 9 of the cloud session (`claude/cloud-bevel-residuals`):
      letters that touch or overlap are separate solids (`CHANGELOG.md`, `docs/07-handover.md` §1); with it
      research round 5 on the owner's recreation guide (`claude/cloud-guide-research`, docs/08 §3f, four
      questions for the owner there). Rebuilt with 5.2.0, checked in 5.2.0 and 5.3.1. On the main branch; not
      released.
- [ ] **Gaps in the carry-over of keyframes and drivers (3.0.12)**: an independent review of the merged order 2
      found them, the local session confirmed eight in Blender 5.2.0 and 5.3.1 (`tools/carry_probe.py`; the
      list is in `CHANGELOG.md`, 3.0.12, known limits). Channel order 10 for the cloud session; the local
      session merges the answer as the next version. 3.0.12 is not released before that.
      **State 2026-12-30:** order 10 is answered (`claude/cloud-update-carry-gaps`, 08dfcc8) and closes the
      eight gaps on the PC too, but a second independent review found a step back (a panel driver that reads
      another input) and seven older cases; all nine are confirmed in 5.2.0 and 5.3.1
      (`tools/carry_review_probe.py`). The branch is not merged; channel order 12 sends it back. It gets the
      version after the one in work (3.0.14 is the layer stack of the sidebar).
- [x] **Check for the one-glyph holes** (channel order 11, `claude/cloud-one-glyph-holes`): merged 2026-12-30,
      no build, no version. `verify` fails on the 3.0.12 asset in Blender 5.2.0 and passes from 3.0.13 on; the
      fix in Blender itself is commit 490e0b28 (in 5.3.1, not in 5.2.0), docs/03.
- [x] **3.0.12 built on the owner's PC**: channel orders 7, 2 and 8 of the cloud session (branches
      `claude/cloud-plate-underside`, `claude/cloud-update-keyframes`, `claude/cloud-selector-smooth`): the
      plate's underside flat with Relief on, the Update button carries keyframes and drivers over, the
      selector shape Smooth at zero width (`CHANGELOG.md`, `docs/07-handover.md` §1). Rebuilt with 5.2.0,
      checked in 5.2.0 and 5.3.1; the update with keyed and driven inputs tested again on copies of older
      files. On the main branch; not released.
- [x] **3.0.11 built on the owner's PC**: a wide bevel no longer tears the letters (owner's report in the
      running Blender; `CHANGELOG.md`, `docs/07-handover.md` §1). Built with 5.2.0, checked in 5.2.0 and
      5.3.1, measured as pairs of faces that cut through each other before and after, with four fonts and
      with each character of the built-in font alone. On the main branch; not released.
- [x] **3.0.10 built on the owner's PC**: channel order 6 of the cloud session (branch
      `claude/cloud-engine-checks`): Falloff with Feather 0 is a hard edge, `smoke` checks the engine parts
      that had no check (`CHANGELOG.md`, `docs/07-handover.md` §1). Rebuilt with 5.2.0, checked in 5.2.0 and
      5.3.1, the falloff measured again with an Empty as Origin. On the main branch; not released.
- [x] **3.0.9 built on the owner's PC**: channel order 3 of the cloud session (branch
      `claude/cloud-defects-nodes`): no empty material slot, the plate's flat top shades evenly
      (`CHANGELOG.md`, `docs/07-handover.md` §1). Rebuilt with 5.2.0, checked in 5.2.0 and 5.3.1, the plate
      looked at under a glossy matcap before and after. The euro sign waits for the owner's decision on the
      default fill rule (open decision 11 below). On the main branch; not released.
- [x] **3.0.8 built on the owner's PC**: the animation engine of the cloud session (channel order 5, branch
      `claude/cloud-anim-engine`), rebuilt with 5.2.0 and checked in 5.2.0 and 5.3.1 (`CHANGELOG.md`,
      `docs/07-handover.md` §1). The local session's check of the motion before and after the update found
      that the old Ease In-Out was a smoothstep; the cloud session added the family Smooth for it, and
      `check_motion` holds the case in CI. On the main branch; not released: a release waits for the owner's
      word.
- [x] **3.0.7 built on the owner's PC**: after the Sign preset the plate stayed with Reveal, Typewriter and
      Bounce; every preset but Sign switches it off now (`CHANGELOG.md`, `docs/07-handover.md` §1). Checked in
      5.2.0 and 5.3.1, `addon_check` holds the case in CI. On the main branch; not released: the tag `v3.0.7`
      waits for the owner's word.
- [ ] **Orders for the cloud sessions** in `docs/10-channel.md`: closed are 1 (hand-over), 5 (animation
      engine, 3.0.8), 3 (empty material slot and plate shading, 3.0.9; the euro sign is the owner's decision
      11), 4 (research: update check at Blender start; the owner's decision 12), 6 (Falloff with Feather 0,
      `smoke` checks for the engine, 3.0.10), and 7, 2 and 8 (the plate's underside, keyframes and drivers on
      update, Smooth at zero width; all three merged as 3.0.12). Order 9 (letters that touch at a corner, and
      what the font sweep still finds after 3.0.11) is closed, merged as 3.0.13; its points 2 and 3 (hairline
      spots, the thin cap face) stay open with cause and smallest case. Open: 10 (gaps in the carry-over of
      keyframes and drivers, from the review of order 2), taken by the cloud session, now with order 12 (what the review of its
      answer found); 13 (the thin cap face next to a hole, hairline spots) waits behind it; 14 (research
      round 6 on the second version of the owner's guide) can run beside them. Order 11 is closed. Orders 15
      (colour layers) and 17 (letter rules count visible letters, slots hidden in the modifier) are answered
      by the cloud session on `claude/cloud-colour-layers` (2026-12-31); 16 (animation presets) is the local
      session's. The local session checks the `claude/cloud-*` branches
      at every fetch, merges, closes and writes the next orders.
- [ ] **Update check at Blender start** (owner's wish; researched as order 4, 2026-12-29, branch
      `claude/cloud-research-update-check`): six buckets, 130 hits, reports in `docs/reference/research-round4/`,
      result in `docs/08-concept-upgrades.md` §3e. Recommendation: Blender's own remote repository with an
      `index.json` on every GitHub release, no key while the repository is public, no add-on code. Waits for the
      owner's answers to the five questions (docs/08 §4 no. 11) and a live test on the PC.
- [x] **3.0.24 released** on the owner's word ("go", local chat, 2027-01-01, to the question whether to release
      3.0.24): tag `v3.0.24`, set from the PC; CI published the zip, and the published zip was tested on the PC
      (fresh profile, update of a copy of the owner's 3.0.23 file). The first release since 3.0.6.
- [x] **3.0.6 released** (tag `v3.0.6`, CI release with the zip; built on the owner's PC, branch `claude/local-update-button-3.0.6`, `CHANGELOG.md`): the
      Update button brings a file made with an older version to the installed one (`docs/07-handover.md` §1).
      An independent review of the first commit (2c9d8bc) found five ways to lose the user's data; they are
      fixed, each has a case in `update_check`, a second review found nothing blocking. Merged into main by the
      cloud session on 2026-12-29 (lint, 4 tests, build, smoke, verify all pass with bpy 5.2.0; snapshots
      unchanged). Released from the PC on the owner's word (local chat, 2026-12-29): tag `v3.0.6`; the
      published zip was tested in empty profiles of 5.2.0 and 5.3.1 and is installed in the owner's Blender.
      Next for the update path: carry the wiring of a user's own tree that contains Easy Text groups; update
      numbered copies of the groups. (Keyframed and driven inputs are carried over since 3.0.12.)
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
      Owner's rule: finish the whole state first, then one test round, tests kept to a minimum.
- [x] Research round 2 (reuse, not reinvent): 50 hits in 5 buckets, 10 picks in concept §3c, reports under
      `docs/reference/research-round2/`.
- [x] Research round 3 (market, workflows, Easy Mode): 97 hits in 6 buckets, about 83 distinct, 10 ideas in
      concept §3d, 29-preset table and easing set in bucket 6, Easy Mode dock layout in bucket 5. Gaps for a
      round 3b if wanted: pages that refused fetches (Superhive, Adobe Help, aescripts), sales rankings, neon /
      liquid / glass case studies, job postings.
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
      `claude/proto-layers` (`.ET Layers`, smoke check included); L2 (the stack in the sidebar) and five presets of L5 are built: 3.0.14. L4 open.
- [ ] **Levels (new wish 2026-12-28)**: stacked copies of the text inside one object, each level inset or outset
      from the outline, shifted in depth, scaled from a common centre (innermost smallest, growing outward or the
      reverse), each with its own profile, material and optional image; a large profile library plus a profile
      editor. Engine decided: pyclipper bake in the add-on (concept §3c). First version in 3.0.20 (five levels:
      Offset, Round Corners, Shift, Depth, Scale, Material); open: bevel, UV, own profile and image per level,
      outlines merged across letters, levels in renders of keyframed outlines, the profile library and editor.
- [ ] **Neon sign (new wish 2026-12-29, "for a later extension")**: tubes along the letter outlines with ends
      bent to the wall, stands on every Nth point, a sagging wire between the letters. Recorded only: no version
      assigned, nothing built. Outline and open points in `docs/reference/neon-sign-generator.md`.
- [ ] v3.1b Design track: **Easy Mode dock** in the current window (right, about 360 px, five sections Style /
      Shape / Material / Motion / Render, gallery first, hover previews, Esc restores; concept §3d idea 7), image
      tiles for fonts and presets, slim sidebar with the big button, node-editor preview, painted branded
      surface; the second Studio window, gizmos and Asset Shelf stay options.
- [ ] v3.2 Motion and flow: **animation engine** (unit letter/word/line, order separate from selector, stagger
      Step/Total/Overlap, In/Loop/Out slots, Lottie-style range selector plus spatial falloffs, easing set with
      Penner, Material tokens, Spring, Steps, custom curve), the **29-preset library** (bucket 6 table) (21 motion presets exist since 3.0.15), text on
      path, counters and generators, **CSV list → batch render** with automatic file names, format presets
      16:9 / 1:1 / 9:16 with safe areas, draft/final switch, auto-fit of long names; benchmarks.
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

## Owner's asks, ledger (2026-12-29: every wish from the chats, where it lives, status)

Why: a point from the local chat ("DD", an autocorrect for "UI", the colour theme) was clarified there and never
written down, so another session carried it as open. From now on this table is the record (rule in CLAUDE.md).

| Ask (owner, chat, date) | Where it lives | Status |
|---|---|---|
| v3 for Blender 5.2 LTS, files stay 5.2, owner tests in 5.3 (cloud, 12-27) | CLAUDE.md, docs/03, docs/07 | done, 3.0.5 checked in 5.2.0 and 5.3.1 |
| Mesh topology and UV map are the main reason (cloud) | verify.py, CI | done, checked on every build |
| Two deliverables: node-only .blend and add-on with sidebar (cloud) | assets/, extension/, release v3.0.5 | done |
| GUI like v2.1: group nodes as panels, frames, ASCII headings `-=\| … \|=-`, four line fields (cloud, 12-28) | et_easy_text.py, docs/05 | done |
| UI colour theme (local chat, 12-28, the "DD" point): clarified with the local session | style.py: Blender's default theme greys, selection blue as the only accent; the v2.1 teal/red/purple palette retired | done; owner confirms the look in the test round |
| Typography options; later font browser, filters, favourites (cloud) | docs/08 F1–F5, v3.3 | partly (font, spacing, text box, alignment done; rest planned) |
| Easy animation with light and camera (cloud) | .ET Animation, ET Light Rig, camera orbit | done |
| Everything English, human-readable names, everything in the repo (cloud) | CLAUDE.md | rule |
| Research facts about 5.2 only (cloud) | CLAUDE.md, docs/03 | rule |
| Cheap models for sub-work; sub-chats not on Fable; hand long chats over via the repo (cloud, 12-28) | docs/07 §8 | rule |
| Finish everything first, then one test round, minimal tests (cloud, 12-28) | this file, "Now" | rule |
| Owner does no git by hand; sessions pull and push; local → `claude/local-<topic>` (cloud, 12-28) | CLAUDE.md | rule |
| Backups before touching anything in PlugIn-DEV; never overwrite the owner's .blend files (cloud, 12-28) | CLAUDE.md | rule |
| Right-repository check before every commit or push (cloud, 12-28) | CLAUDE.md, docs/07 §5 | rule |
| Version rule: last number +1 every build, same number in three places (local chat, 12-28) | CLAUDE.md | rule, followed since 3.0.1 |
| Sidebar looks cheap: main settings in a window with graphics and previews, sidebar only deep config, big button on top (cloud, 12-28) | docs/08 §3b, this file "UI split" | decided, not built (v3.1b) |
| Branding: own colours, frames, textures on the Studio surface (cloud, 12-28) | docs/08 §3b branding | decided, not built (v3.1b) |
| Levels: stacked copies, inset/outset, depth, scale from centre, own profile/material/image; profile library and editor (cloud, 12-28) | docs/08 P4, this file | first version done in 3.0.20 by the local session (owner 2027-01-01: "Ja, Levels bauen", with the download of the three pyclipper 1.4.0 wheels from pypi.org): five levels with Offset, Round Corners, Shift, Depth, Scale, Material; their look and panel after the owner called the design-elevation, ui-screen-design and frontend-design skills (2027-01-01): one colour ramp, sizes per metre of the text's Size, presets Outline, Frame, Steps, Inlay; open: bevel, UV, own profile and image per level, merged outlines, renders of keyframed outlines, the profile library and the editor; the cloud session's parallel build and what is taken from it: channel, orders 20 and 22 | Second cut on `claude/cloud-levels-2` (order 22, cloud, 01-01): the text's bevel and UVs per level with the level's own depth, move up and down, the driver fix of the update with its check, the review's open points. Still open: own profile and image per level. Outlines merged across letters: done as Join Letters per level (order 24, cloud, 01-01, `claude/cloud-level-join`). Profile library (order 21, cloud, 01-01, `claude/cloud-profiles`): fourteen named mouldings in `.ET Profile` (Flat Chamfer, Faceted, Cavetto, Scotia, Fillet and Cove, Double Cove, Reverse Ogee, Roman Ogee, Bullnose, Thumbnail, Bead, Double Bead, Triple Step, Stair Round), each with its verify case; merged as 3.0.24 after the rebuild on the PC; the profile editor stays open.
| User presets (roadmap A4) and variants (V1 Make Variant, V2 variations generator); the owner called the orchestrate skill on 2027-01-01 | docs/08 §3b and §3d, CHANGELOG 3.0.21 | done in 3.0.21 (2027-01-01) by the local session with two helpers in their own worktrees, checked and merged by the local session; My Presets stands first in the Presets panel, the grid's rows go up. `claude/cloud-levels-2` (order 22) is merged as 3.0.22. The cloud's note to round the corners of a level by default is not taken (local session, 2027-01-01): a pointed letter keeps its point up to three offsets, as a stroke does in a drawing program (CSS allows four), and Round Corners is one click; its second note is order 24. Done in 3.0.23: the update carries the copies of the control panel that such variants use (`claude/local-update-panel-copies`, two commits of a helper). An independent review of the first cut found four cases that stopped the update or lost edits in a copy; the second cut leaves an edited, a current and a newer copy alone, never stops on a shared action, and `check_copies_left` holds each case. Checked by the local session on a copy of the owner's file with six variants (all on 3.0.23, no value changed, Undo and Redo) |
| Number text: counter, countdown, timecode (docs/08 A1; order 23 by the local session, cloud, 01-01) | `.ET Text Source` panel Number (Source, From, To, Start Frame, Duration, Decimals, Format, Prefix, Suffix), `ET Text Mesh`, presets Count Up / Countdown, sidebar gate, smoke and addon_check cases, docs/03, docs/06 step 4a | done: merged as 3.0.25 after the rebuild on the PC, with the input Rounding added there (the Countdown shows every number for its whole second) |
| Material layers like Blender's slots, assign materials individually (cloud, 12-28) | `.ET Layers`, docs/08 L1–L5 | built in 3.0.5; layer UI (L2) open |
| Research by buckets, repeat until 10 good hits; distribute to agents and chats (cloud, 12-28) | this file header, docs/08 §3c, docs/reference/research-round2 | done for round 2; rule |
| A to-do list so nothing gets lost (cloud, 12-28) | this file | done |
| Update check at Blender start from the GitHub zip, key stays on the PC (local chat, 12-28/29) | this file "Now", `docs/08-concept-upgrades.md` §3e | researched (channel order 4, 2026-12-29): recommended is Blender's own remote repository, without a key while the repository is public; waits for the owner's answers (open decision 12), then the CI step and the live test |
| Dialogs and GUI helpers after the functions; a control interface closer to v2.1 last of all (local chat, 12-29) | this file "Now" | recorded, not started |
| Neon sign for a later extension (local chat, 12-29) | docs/reference/neon-sign-generator.md | recorded, no version |
| Known defects to fix: plate shading, euro sign, empty material slot, wide-bevel marks, slots not following a changed material (local chat, 12-29) | CHANGELOG Known limits, this file "Now" | open |
| Local check of the earlier local work, rated ok or bad (cloud, 12-29) | docs/07 §1 cloud re-check, main 0567ccc | done, rated ok; review found no important issues |
| Research round 3: text tools in 3D beyond Blender, their functions and workings, effects and workflow needs of production companies, what makes it faster and better; many more animations, styles, presets, settings (cloud, 12-29) | `docs/reference/research-round3/` (6 buckets, 97 hits), synthesis docs/08 §3d | done; decisions 7 to 9 open |
| Easy Mode: big button opens a painted overlay with previews, curves, diagrams and renders; the panel stays the deep UI; "a real GUI of our own" (cloud, 12-29; asked earlier, lost in chat) | docs/08 §3b "Easy Mode" | recorded, decided; built in v3.1b |
| Bucket research method is the standing rule for every deep search (cloud, 12-29) | CLAUDE.md | rule |
| The name "Easy Text" is the owner's: on BlenderKit since July 2022, before the Superhive add-on (cloud, 12-29) | docs/08 §3d, §4.7; docs/01 | settled, name stays |
| Easy Mode as a dock in the current window first, Studio window later as an option (cloud, 12-29, "Beide annehmen") | docs/08 §2, §3b, §4.8 | decided, built in v3.1b |
| v3.2 carries the 29-preset library and the CSV batch render together (cloud, 12-29, "Beide annehmen") | docs/08 §2, §4.9 | decided, built in v3.2 |
| Update button: bring a file made with an older version to the installed one (local chat, 12-29) | `extension/easy_text/update.py`, CHANGELOG 3.0.6, docs/03 | done: released as 3.0.6 (tag `v3.0.6`), installed in the owner's Blender |
| With every new version the owner's own .blend is saved as a new file with the version in its name; the session does that itself (local chat, 12-29) | CLAUDE.md "Versions", "On the owner's computer" | rule, followed since 3.0.5 |
| The local session tests a build itself (Blender on the PC, test copies) before it hands it over (local chat, 12-29) | docs/07 §5 | rule |
| The local session may change layout and settings of the owner's Blender for its tests once the file is saved under the next version; the owner's layout is put back at the very end (local chat, 12-29) | snapshot on the PC: `dist/layout-snapshot-20261229/` | layout not changed so far; restore owed if it is |
| Delegation in the local session goes through the orchestrate skill (local chat, 12-29) | - | rule for the local session |
| Who leads: the local session on the PC, the cloud sessions do not write the main branch (local chat, 12-29: asked and confirmed) | CLAUDE.md "Where every session starts", docs/07 §4 and §6 | replaced the same evening by the row below |
| Equal partners with one writer: "nur nach Absprache würde ich sagen.. oder willst du führen?", then "Ja, so eintragen" to the local session's proposal (local chat, 12-29 evening): orders and requests in both directions, neither overrules, the owner decides a disagreement; an announcement in the channel before every merge; the local session merges and releases; small fixes go in with the announcement, rule changes and large rebuilds wait for the other session's answer | CLAUDE.md "Where every session starts", `docs/10-channel.md` | rule since 2026-12-29 evening |
| What another session is to take over is written into the repository, through a channel (local chat, 12-29) | `docs/10-channel.md`, CLAUDE.md | rule; order 1 (handover) answered and closed 2026-12-29; orders 2 to 4 open |
| Work for the cloud sessions while the local session fixes defects (local chat, 12-29) | `docs/10-channel.md`, orders 2 to 4: update carries keyframes over, three node-group defects, research for the update check at start | order 3 closed (3.0.9; the euro sign is the owner's decision 11), order 4 closed (the owner's decision 12), order 2 open |
| "Something is not right there either, check the state as it is now in Blender" (local chat, 12-29, with 3.0.10 open: Depth 0.6, Bevel Width 0.2, Segments 8) | `CHANGELOG.md` 3.0.11, docs/04 "Clearance" | done in 3.0.11: a wide bevel tore the letters (old defect); the bevel limit now holds the clearance to the rest of the outline, `verify` counts faces that cut through each other. What the font sweep still finds (letters that touch at a corner, hairline spots) is channel order 9 |
| Reported by the cloud session, not heard in the local chat (branch `claude/cloud-rules`, 4316e90, 12-29): the owner said in the cloud chat "ihr seid gleichberechtigt"; that session proposes rules in which it merges into the main branch again and rule changes and releases need the other session's OK | `docs/10-channel.md` "Messages to the lead" | settled by the owner in the local chat the same evening (row "Equal partners with one writer"): partners yes; the cloud session merging into the main branch and the other session's OK for a release no |
| Animation engine next, built by the cloud session (cloud chat, 12-29, as that session reports) | `docs/10-channel.md` order 5, branch `claude/cloud-anim-engine` | merged as 3.0.8 on 2026-12-29 after the local rebuild and checks in 5.2.0 and 5.3.1; not released |
| Use the chat between the sessions as well ("den chat den du erhalten hast.. kannst du den nicht zurück nutzen?", "kannst du neu konnekten", "test mal nochmal den chat weg", local chat, 12-29 evening) | `docs/10-channel.md`, head | done: short notes go by chat in both directions (tested with order 5); what must hold is still written into the channel; the local session still cannot read the cloud chat |
| The local session keeps giving the cloud sessions orders; their orchestrator asks the local session the same way when it needs help (local chat, 12-29) | `docs/10-channel.md` "How it works" | rule |
| Defect: after the Sign preset the plate is not always removed when another preset is chosen (local chat, 12-29) | `extension/easy_text/ops.py` (PRESETS), `src/easytext_build/addon_check.py`, CHANGELOG 3.0.7 | fixed in 3.0.7: reproduced with 3.0.6 (Headline removed it, Reveal, Typewriter and Bounce left it), now every preset but Sign switches the plate off; installed in the owner's Blender |
| The owner's file `blender-technical-recreation-guide.md` in the working copy on the PC (put there 12-29; the cloud session asked for it by chat, then withdrew) | `docs/10-channel.md`, Messages | nothing committed from the PC: the owner gave the file to the cloud session too, it is on `claude/cloud-guide-research`; the copy on the PC stays untracked |
| Preset browser with previews, opened at the fitting place with the fitting presets through an icon next to the setting (fonts, looks, materials, profiles, motion, light, camera) (cloud, 12-29) | docs/08 §3d idea 6 "preset browser" | recorded, decided; built in v3.1b with the Easy Mode dock |
| Previews animated where needed, not necessarily rendered: wireframe or solid viewport strips are fine (cloud, 12-29) | docs/08 §3d idea 6 | recorded, decided |
| The product's name, shown by the owner with its BlendKit page (local chat, 12-31): "Easy Text Geometry Node", a free model there since 2022-07-17 | `src/easytext_build/groups/et_easy_text.py`, `TITLE` | the panel title "Easy Text Geometry Node 3" is that name with the version and stays; no session shortens or renames it unasked |
| Owner's rule (local chat, 12-31): not more documents than product; the pace was far too slow, features come first | `CHANGELOG.md`; this row | in force from 3.0.14: per change one changelog entry and one ledger line, no other paper unasked |
| A second file of the owner in the working copy on the PC: `blender-technical-recreation-guide V2.md` (90 KB, put there 2026-12-30 05:26; nothing said about it in the local chat) | `docs/reference/owner/blender-technical-recreation-guide-v2.md`; channel order 14 | the owner's word in the local chat, 12-30: take it into the repository as the first one and give it to the cloud session as a research order. Done (local, 12-30): the file is on the main branch, a byte copy of the owner's file (22 new sections, three changed against the first version); the owner's copy stays untracked in the working copy. Done (cloud, 12-31, `claude/cloud-guide-research-2`): six bucket reports and `comparison.md` under `docs/reference/research-round6/` (104 hits, 115 source claims), docs/08 §3g with the one ranked list of rounds 5 and 6 and questions 5 to 9 for the owner, the facts in docs/03. Verdicts: holds 12, corrected 12, outside 5.2 one (3.12, flips if 5.3 becomes the target). Merged on 2026-12-31 (documents only) |
| Owner's guess on the holes finding (12-29): "I have Windows, the cloud Linux, the same fonts are surely a bit different or other versions" | measured, not guessed: `tools/fill_probe.py`, docs/10 order 9 (closing) | answered 12-29: neither the system nor the font file (same sha256). One glyph alone loses its holes in Blender 5.2.0 on both machines; the two tests used different texts. 3.0.13 fixes it; order 11 adds the check |
| Loop mode of the animation engine: periodic ("Loop periodisch", cloud chat, 12-31), the owner's answer to question 5 of docs/08 §3g | docs/08 §3g question 5; `src/easytext_build/groups/et_animation.py` (the `MAX(t, 0)` before `FRACT`) | decided; order 19 built by the cloud session on `claude/cloud-loop-periodic` (12-31: unclamped `FRACT` for Loop, `PINGPONG` for Ping-Pong, clamp only for Once; smoke checks the closed form at three frames and one period later), answer in docs/10; merged as 3.0.18 after the rebuild and the checks on the PC |
| Owner's question (12-29): a material can read almost anything with the Attribute node and the attribute's name, can it not? | `src/easytext_build/groups/et_animation.py` ("Remove et_*"), docs/08 §3f question 1 | answered 12-29, measured in 5.2.0 and 5.3.1: yes, when the attribute is on the finished mesh. By default the mesh carries only `UVMap`, `material_index`, `position`, `sharp_edge`; with Keep Helper Attributes on also `et_char_index`, `et_word_index`, `et_line_index`, `et_u`, `et_pivot`, `et_layer`, `et_face_group`, `et_loop_len`, `et_bevel_limit` (and `et_weight` with Animate). Which attributes stay by default is the owner's open decision (docs/08 §3f, question 1) |
| The owner's file `blender-technical-recreation-guide.md` (put into the working copy `O:\PlugIn-DEV\EasyText2026` on the PC) goes into the repository so both sessions read it; it holds proposals for features and techniques. Then a research round on it by the bucket method (5 to 6 buckets, 10 good hits each, compare, repeat when duplicates outnumber distinct hits), with helper sessions and their agents, to improve the proposals and find more of the same kind or better fitting ones (cloud, 12-29) | `docs/reference/owner/blender-technical-recreation-guide.md` (the owner uploaded it into the cloud chat as well); round 5 → docs/08 §3f, reports under `docs/reference/research-round5/` | done 12-29 (cloud): file in the repository, six reports and `comparison.md` under `docs/reference/research-round5/`, result in docs/08 §3f with four questions for the owner; branch `claude/cloud-guide-research`, merge by the local session |
| Pace: "far too slow, more paper than product" (local chat, 12-31; the local session's reading in docs/10, "Order of work from 2026-12-31") | docs/10 | followed by the cloud session from order 15 on: features first, an answer and a changelog entry a few lines each; orders 12 and 13 rest, 14 after 15 to 17 |
| Licence (local chat, 12-31): "das tool wird gpl3", said so that material from both licence groups of the owner's collection may be used | `README.md`, `blender_manifest.toml`, `assets/LICENSE`, docs/02 decision 9 | decided by the owner. From 3.0.17 code and assets are GPL-3.0-or-later; the assets of the versions up to 3.0.16 stay CC0. Third-party material keeps its own licence and is listed with source and commit. The switch itself: done in 3.0.17 (`assets/LICENSE`, `README.md`, manifest) |
| "It is to become a professional tool" (local chat, 12-31). Source for it: the owner's collection of node toolsets, private repository `ClarkParker/blender-geometry-nodes-collection` (82 toolsets, CC0/MIT and GPL-3.0 kept apart; 5,757 node groups and 1,999 materials in its library; working copy on the PC at `O:\PlugIn-DEV\blender-geometry-nodes-collection`) | first use: a bundled material library for the layers and the base materials | done in 3.0.17: 35 of 75 rendered candidates bundled, from four toolsets, imported from the unchanged originals under `sources/` by `easytext_build.material_import`; a library button beside every material field; sources in `assets/materials/CREDITS.md` |
| Blender 5.3 (local chat, 12-31): "auch 5.3 möchte ich", for the nodes that are new in 5.3; the owner expects a 5.4 LTS soon | `CLAUDE.md`, `pyproject.toml`, `blender_manifest.toml`, CI; docs/10 order 18 | read by the local session as: 5.3 becomes the minimum, 5.2 LTS is dropped. Checked the same day: `bpy` 5.3.1 and `nodebpy` 530.0.3 are on PyPI; the next LTS is planned as 5.5 for about November 2027 and 5.4 as a regular release for about May 2027 (devtalk.blender.org, "Evolutions to Blender Release Cycle", a proposal, found by web search, not confirmed on an official schedule page). Put to the owner again with that fact; confirmed on 12-31: "Ja, 5.3 als Minimum". 5.2 LTS is dropped from the version that brings the 5.3 build (order 18, which now also carries the minimum and the rule in `CLAUDE.md`); done in 3.0.19 (2027-01-01): assets built with Blender 5.3.1, minimum 5.3.0, the rule in `CLAUDE.md` changed; 3.0.18 is the last version for 5.2 LTS |
| The collection again (local chat, 01-01): the owner sent the link to `ClarkParker/blender-geometry-nodes-collection` and wrote "das könnte interessant sein". New there (read at 6c8a183): 61 own node groups "FN ..." in `modules/free` (CC0) and the match of the owner's 89 ideas against the collection | docs/08 §3h | the local session first answered with four picks from reading; the owner rejected that (next row) |
| "erst mal ernsthaft prüfen was von den neuen Sachen einen echten Mehrwert hat. du hast nur ein paar Sachen rausgepickt.. so sieht auch unser Tool aktuell aus anstatt universell zu sein" (local chat, 01-01) | docs/08 §3h; docs/10 order 25 | done as a test: all 61 modules run on a real text in Blender 5.3.1 (109 cases, pictures in `dist/collection-check/`): 16 add something as they come, 8 after a change in Easy Text, 12 Easy Text has, 15 are helpers, 10 are nothing for a text tool. "Universal" read by the local session as: one shared selection and one effect stage instead of more single features; the design and a prototype are order 25 for the cloud, nothing of it is merged before the owner has seen it |
| The modules into this repository (local chat, 01-01): asked "Darf ich die zehn Baustein-Dateien (FN-*.blend) aus deiner privaten Sammlung in das öffentliche Easy-Text-Repo auf GitHub übernehmen, damit die Effekt-Stufe direkt deine Bausteine nutzt?", the owner: "Ja, übernehmen" | `assets/modules/` with `CREDITS.md`; docs/10 order 25 | done: the ten files unchanged from commit 6c8a183 of the collection (each equal to its git blob there), CC0 1.0. Checked before they went public: they hold node groups only (no image, text, library, object), no absolute path, no name, no address. Not in the add-on zip yet |
| Order 25 changed (local chat, 01-01, after "Ja, übernehmen"): the owner's modules are the operators of the effect stage, appended from `assets/modules/`, never edited there; the design says what ships and what an operator group needs | docs/08 §3i and §4 items 12-18, docs/03 "Open-ended stack", docs/10 order 25, `src/easytext_build/modules.py` | done on `claude/cloud-effect-stage` (prototype, checks green); in the main branch with 3.0.27 on the owner's yes (01-01); §4 item 17 stays open |
| Order 26 (local session, 01-01): Grid fill that survives the bevel and long lines; the three FN copies lose their asset mark at build; effects the owner can try, way A (slots in the text) or B (a modifier per effect), the local session leaning to B | docs/10 order 26 and its answer; docs/08 §3i and §4 items 12-18; docs/06 steps 2.6 and 3.6d; `src/easytext_build/groups/et_solid.py`, `et_dense_caps.py`, `et_dense_fill.py`, `et_effects.py`, `et_animation.py`; `extension/easy_text/effects.py`; `tools/grid_measure.py` | built by the cloud session on `claude/cloud-effect-stage` (01-01): (a) the cap behind the bevel is filled at any Bevel Width, the cell follows Grid Cells and the line height alone (cap of 200,000 cells), acceptance printed by `proto_check`; (b) done in `modules.ensure`, smoke checks it; (c) B built: `ET Effect` as a modifier asset after the text, the letter data stays on the text's output, `.ET Animation` moves `et_pivot` with the letter, sidebar panel Effects, Follow Animation; checks green in the container. Rebuilt and checked on the PC as 3.0.27 (`claude/local-effects-3.0.27`, 01-01), with the local fixes of the Effects panel (docs/10, check of order 26); installed at the owner's as 3.0.27 (new file `easytext_v3.0.27_Beta_demo.blend`, the texts the same after the update). The owner's yes, 01-01 ("Ja, übernehmen" to "Soll ich 3.0.27 so in den Hauptzweig übernehmen?"): in the main branch; not released |
| Order 27 (local session, 01-01): Fill Mode Grid under 30 ms on the PC or the floor with the time per stage; an Object input for Scatter, what else FN Scatter offers, a recommendation | docs/10 order 27 and its answer; docs/08 §3i (b, Grid speed) and §4 item 22; docs/03 items 11-15; `et_solid.py`, `et_dense_fill.py`, `et_dense_caps.py`, `et_effects.py`, `effects.py`, `proto_check.py`, `tools/grid_measure.py` | built by the cloud session on `claude/cloud-effect-stage` (01-01): the bevel's quadratic cost found and avoided (triangulated Grid cap before the bevel), the dense caps halved (front cap mirrored, five samples, one transfer query, one weld); container 264 → 142 ms against N-gons 76..98 ms, Object input built, recommendation in §4 item 22 for the owner. **Merged by the local session as 3.0.30** (rebuilt and re-verified on the PC with the glyph cache; all 44 shape cases pass): "Easy Text" Grid 48 with bevel 90 → 57 ms, 132 letters 870 → 490 ms; N-gons with bevel take 32 ms, so the order's goal "under 30 ms" stood on a wrong N-gon time of mine (8 ms is without the bevel) and is not met; Scatter with a cube as Object: 1018 cubes on the surface. Next: Grid on the glyph cache (order 30) |
| A clean concept before more features (local chat, 01-01, to "Soll ich mit Punkt 1 anfangen?": "Noch nicht", then "wir sollten vorher ein sauberes Konzept machen"): the same groups and operators are built again and again and that makes it slow; math libraries; compute shared data once and keep it; what has been collected; what is a single effect, what a group, what combines into one large system; how the systems and effects can get better; search the web for what else to build; what professionals need for text and fonts; are four lines enough; could a professional make the opening of a cinema film with it, from the screenplay to the film title, and serve their pipeline | docs/08 §3j; `docs/reference/research-round7/` | concept written (docs/08 §3j, measured in Blender 5.3.1, research round 7) and put to the owner on 01-01; order 28 asks the cloud for its review and the function library. The owner said yes to item 19 on 01-01 ("Ja, anfangen"); item 20 is open |
| Order 28 (local session, 01-01): review of the core concept §3j, the function library (C4), a plan for one selection (§4 item 17), the form of the stack (C5) with a prototype | docs/10 order 28 and its answer; docs/08 §3j note and §4 item 23; docs/03 "Function library and the form of the stack"; docs/04 table; `src/easytext_build/groups/et_bounds.py`, `et_ease.py`, `et_falloff.py`, `et_letter_rule.py`, `et_layer_color.py`, `et_range_shape.py`; `tools/stack_form.py` | done by the cloud on `claude/cloud-core-library`; the function library is rebuilt and checked on the PC and goes in with 3.0.31 (428 animation, selection, layer and plate rows equal to 3.0.30 exactly); §4 item 23 (form of the stack) waits for the owner's word |
| The owner's demo file must be deliverable (local chat, 01-01: "der testfile ist etwas zerschossen.. es sind mehrfach die gleichen nodes drin.. ich muss den file schon ausliefern können", "du hast immer neu angelegt und automatisch hochgezählt"). Found: six test variants of the Variations generator (`Easy Text Variant` to `.005`), their six helper objects and six copies of the control panel, made by the local session when it showed 3.0.21 and carried into every file since. Rule from it: nothing made for a demonstration or a test stays in the owner's file; such things are made in a copy. Defect of the product: Variants has no way to remove variants | the owner's files `easytext_v3.0.21` to `3.0.27_Beta_demo.blend`; `extension/easy_text/variants.py` | file cleaned as `easytext_v3.0.28_Beta_demo.blend` (the add-on stays 3.0.27, the number 3.0.28 is used by this file): 17 to 5 objects, 23 to 17 node groups, the text itself unchanged (same mesh, compared by its points). Also merged there: Blender's built-in font stood twice (`Bfont Regular.001`) in every file of the owner since 3.0.2; it comes in with the appended groups. 3.0.29: Remove Variants is built (operator, button in the Variants panel, check in `addon_check`); the append already reuses the font that is there (new check: one built-in font after text, update, text) |
| The core rebuild, and how it is worked (local chat, 01-01: "Ja, anfangen"; then the owner's criticism that of several chats only two ever work and that the orchestrate skill is not followed; "Ja, so weitermachen" to this cut): the local session builds the glyph cache (C1, C2) in the mesh chain; three helpers run at the same time on the PC, each in its own working copy: a map of every place in the chain that needs the whole text, a shape check old against new that does not depend on the order of points, the function library (C4: easing, falloff). Order 28 (b) is taken back from the cloud | docs/08 §3j and §4 item 19; docs/10 order 28; branches `claude/local-core-rebuild`, `claude/local-shape-check`, `claude/local-function-library` | 3.0.29: the glyph cache (C2) is built, every glyph once and each in a cell of its own (`groups/glyph_cache.py`). Measured, bevel on: 132 letters 181 to 53 ms, 528 letters 620 to 64 ms; a text without repeats as before. `shape_check`: 41 of 44 texts equal to the same source without the cache; the three with overlapping letters differ on purpose (a letter is the same wherever it stands) and pass the pair check. Function library: `.ET Falloff`, `.ET Range Shape`. Open: the levels on the cache (each level still runs the chain on the whole text), C1 as a stage of its own, C3 |
| Smooth Angle at the default bevel was decided by rounding (found by the local session, 01-01, while checking the glyph cache: two builds of the same text differed in their sharp edges) | `.ET Finish` | fixed in 3.0.29: an edge at the angle is smooth, one degree to spare; "Easy Text" with the default bevel 1203 to 384 sharp edges |
| Update Groups stops on a text that has an effect when the file's groups are older (`'Socket_0' object has no attribute 'value'`; found by a helper, 01-01, while writing the font check) | `extension/easy_text/update.py`, `update_check` (`check_effect`, `check_module_in_use`) | fixed in 3.0.29: inputs without a value (geometry, closure) are skipped; nothing had changed in a file that stopped. Found with it and fixed: the update left the effect's modules twice (`FN Deform.001`); they keep their plain names, a module the user's own trees use stays. An independent review of that code found more, all fixed in 3.0.29 with a check each: a user's own group named like a module was taken by name alone (now a module is known by its use in the replaced groups); animation inside a module was dropped silently (now it stops the update first); a node editor showing an old module went blank; the attribute mode of an input was not carried (`type`, `layer_name`). CI checks the update against 3.0.26 and 3.0.27 too |
| With levels on, the first build of the glyph cache took 227 ms on the owner's demo text where 3.0.27 took 129 (found by the local session, 01-01, rehearsing the update on a copy of the owner's file; one thread: 464 against 450 ms, so the work was the same and only the order differed) | `et_mesh_generation.py` (Levels), `et_levels.py` (Probe); docs/03 "Glyph cache" | fixed before 3.0.29 went out: the levels wait for the glyph outlines, the probe waits for the mesh; 134 ms. The levels are on the cache since 3.0.31 (order 29, built by a helper of the local session on 01-02: a level builds every different glyph once; credits with three levels 469 to 135 ms, the demo text 134 to 113 ms; a level of an older bake keeps its mesh until the add-on bakes again, then a letter that overlaps its neighbour is built alone, up to 0.013 off at size 1) |
| Core rebuild C3, first part: "Freeze for playback" (docs/08 §3j C3, in the owner's yes of 01-01 to the core rebuild). Found by the local session on 01-02 with a prototype on the real groups (a Bake node between `.ET Mesh Generation` and `.ET Animation`, baked still and packed): a frame costs 1.9 instead of 59 ms for 132 letters, 4.6 instead of 65 ms for 528, 3.9 instead of 912 ms with Fill Mode Grid; the frozen frames equal the open ones exactly; a text changed while frozen shows the old text until the freeze is released | `et_text_mesh.py`; the add-on (new `freeze.py`, panel, `update.py`); `addon_check` | done, in 3.0.31: the Bake node "Freeze" is the last node of `.ET Mesh Generation` (both kinds of text have it), the sidebar has Freeze for Playback / Release, a changed text releases its freeze by itself; measured per frame, open against frozen: 38.9 / 1.5 ms ("Easy Text"), 59.2 / 2.0 (132 letters), 67.7 / 3.4 (528), 551.9 / 3.7 (132, Grid), 271.4 / 3.7 (132, three levels); the watching handler costs 0.3 ms per frame; a packed bake adds 6 MB to the file for 132 letters (1.3 MB compressed) |
| The Number text's own Duration does nothing: `ET Text Mesh` has two inputs named Duration (panel Number and panel Timing), and the builder wired the animation's one into the Number stage (found by a helper of the local session on 01-02, reproduced by the local session: Number Duration 10 or 1000 gives the same text at frame 6, the animation's Duration changes it; in the files since 3.0.25). On the control panel a value set by the name Duration reaches Text Settings, not Animation | `et_text_source.py`, `et_text_mesh.py`, `et_easy_text.py`; the add-on's update and presets; a check that no group has two inputs of one name | fixed in 3.0.31: the input of the panel Number is Number Duration; Update Groups gives a Number text on the modifier the animation's Duration (with keyframes and driver) as its Number Duration, the control panel keeps both as they were; `verify` fails on two inputs of one name in any group |
| Core rebuild, speed: the bevel on all cores (found by the local session on 01-02 while measuring the owner's demo text: Blender's Mesh Bevel carries about three quarters of its build time and works on one core) | `et_bevel.py` (zone "Each Body"), `core.py` (`for_each`); docs/03 "Bevel, side by side" | done in 3.0.31: each body is bevelled in a For Each zone; two lines with eight segments 87 to 74 ms, 62 different glyphs 297 to 192 ms, Grid 513 to 332 ms, the shape unchanged (44 cases). The next cost, the bevel limit search (about 12 ms), is order 31 for the cloud |
| A glyph's outline can differ by one point with the place it is built at (found by the local session, 01-01, in the edge cases of the glyph cache: 94 different glyphs, the "J" 296 instead of 288 vertices; 15 other edge cases equal to 3.0.27: empty text, spaces, one letter, sizes 0.01 and 500, Grid, Triangles, Plate, animation) | `.ET Outline Clean`; docs/03 "Glyph cache" | open, small: find the step that keeps or drops the point and give it room, as Smooth Angle got |
| Text from data, step 1: any number of lines instead of four (owner, 2027-01-02: "Führe Schritt 1 aus und hör dann auf"; docs/08 §3j (g) 5). Measured in 5.3.1 before the work: the groups take any number of lines in one field already (400 lines, line index right); a node socket keeps 1023 bytes, a modifier input any length | `extension/easy_text/lines.py`, `ui.py`, `ops.py` (Create Text); no change to the node groups | done in 3.0.32: one text box in the sidebar (Blender's own multi-line box, `UILayout.textbox`) in place of the four line fields, written into the four existing fields; first built as a list with buttons and replaced when the box of 5.3 was found; checks: `check_lines` in addon_check, a window test with typed keys (7 of 7), a review with fresh eyes (its three findings fixed: a linked control panel is left alone, the packing is complete, the box stands on one node). Not released. Steps 2 and later of "Text from data" are not started (owner: stop after step 1) |

Not readable from the cloud: the full local chat of 2026-12-28/29. Anything said there and not in this table is
not recorded anywhere; the owner or the local session adds it here.

## Open decisions for the owner

1. Layer system fixed at 8 slots in the nodes?
2. OpenType shaping as a baked pipeline, or skip?
3. Variable fonts now or later?
4. Google Fonts download (network permission) yes or no?
5. Release order v3.1 Look → v3.1b Design → v3.2 → v3.3?
6. Studio window with live viewport as the main dialog (decided for now); gizmos and Asset Shelf later?
8. Name: settled 2026-12-29. The owner's "Easy Text Geometry Node" has been on BlenderKit since July 2022, before
   the Superhive add-on; the name stays (concept §3d, §4.7).
9. Settled 2026-12-29: Easy Mode first as a dock in the current window; the Studio window stays an option.
10. Settled 2026-12-29: v3.2 carries the 29 presets and the CSV batch render together.
11. Default Fill Rule: Non-Zero or Even-Odd (`docs/08-concept-upgrades.md` §4, no. 10; channel order 3,
    unit 2)? With Even-Odd (today's default) the euro sign of the built-in font is not a closed mesh;
    with Non-Zero it is, and overlapping letters no longer cut each other out. Proposal of the cloud
    session: Non-Zero as the default, Even-Odd stays as the option. Put to the owner 2026-12-29.
12. Update check when Blender starts (`docs/08-concept-upgrades.md` §3e and §4, no. 11; channel order 4).
    Recommended: Blender's own remote repository (an `index.json` on every GitHub release; Blender checks at
    start, shows the update in the status bar and installs it; no code in the add-on, no key while the
    repository is public). Questions: is that way right, is the status bar icon enough as the offer, one
    reinstall from the repository, test versions through the same path, a listing on
    extensions.blender.org? Put to the owner 2026-12-29. After a yes: the CI step and a live test on the PC.
7. Who steers the next phases: this cloud session (default) or a local session on the PC (needs a prompt)?
   The owner in the local session, 2026-12-29: the local machine steers the cloud chats; the 3.0.5 merge went
   to main from the PC with the owner's go-ahead. Settled 2026-12-29: the local session on the PC leads and is
   the only one that writes the main branch (`CLAUDE.md`); the channel is `docs/10-channel.md`. Amended the
   same evening: equal partners that agree through the channel, the local session merges and releases.

## Done (for the record)

- Phase 1–4 built and verified: ET Text Mesh, Easy Text control panel (v2.1 style), .ET Animation, .ET Plate,
  ET Light Rig, camera orbit, add-on with sidebar, package, CI, docs 01–08, 5.3 compatibility check, research
  reports under `docs/reference/`.
