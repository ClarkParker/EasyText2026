# Handover: continuing on the owner's computer

State of the repository at this handover: branch `claude/lucid-babbage-9b3k4k`, everything built, verified and
pushed (CI green). Nothing lives outside the repository except generated files (`dist/`, the add-on's `assets/`
copy) and the local tooling below.

## 1. What exists

| Deliverable | Where | Verified how |
|---|---|---|
| Node asset library (15 groups: ET Text Mesh, Easy Text control panel, ET Light Rig, 12 internal) | `assets/easytext_v3.blend` | build, smoke, verify (manifold, no doubles, quads, UV band) |
| Demo scene: text on a plate, per-letter animation, camera orbit, light rig, workspace "Easy Text" | `assets/easytext_v3_demo.blend` | real Blender 5.2.0 window on a virtual display, screenshots in `docs/screenshots/` |
| Add-on with sidebar tab "Easy Text" | `extension/easy_text/`, zip via `python -m easytext_build.package` (CI artifact `easy_text-addon`) | installed into an empty 5.2.0 config with `extension install-file`, operators run, sidebar drawn |
| Docs | `docs/01…06`, `docs/reference/`, `README.md`, `CLAUDE.md` | |

Open items: the owner's own test round (`docs/06-test-guide.md`), kerning/shaping (v3.1), feedback-driven UI
tweaks.

State 3.0.4 (2026-12-29): tag `v3.0.4`, released by CI from the tag (`CHANGELOG.md`; docs/03, "Releases");
branch `claude/local-release-3.0.4`. The bevel no longer folds at sharp corners (`et_bevel_limit`), and the
plate rim is clean with Relief on (grid top).

State 3.0.5 (2026-12-29): the released line and main (`.ET Profile`, `.ET Layers`) merged on the owner's PC,
built with 5.2.0, checked in 5.2.0 and 5.3.1 with the same results; protocols and test scripts stay on the PC
in `dist/test-3.0.5/`. Tag `v3.0.5`, released by CI from the tag on the owner's go-ahead; the published zip
was checked in 5.2.0 and 5.3.1 and is installed in the owner's Blender 5.3.1.
Cloud re-check of main at `a6506a3` (2026-12-29, Linux container, bpy 5.2.0 wheel): ruff format and check,
pytest, build, smoke and verify all pass; a rebuild leaves the snapshots unchanged and only the `.blend` bytes
differ. `claude/local-merge-3.0.5` (docs only) fast-forwarded into main afterwards.

- `.ET Bevel`: main's two passes (front loop, back loop with the mirrored profile) and profile inputs; each
  edge end takes the width of its vertex (`corner_width`: the radius or `et_bevel_limit`, never below a
  twentieth of the radius).
- `.ET Text UV` and `verify.py` measure positions in that width and keep V in units of the radius (docs/03,
  "Edge profiles", last point). The limited corners are checked like all others.
- Fold scan, every character alone: the counts of 3.0.4 hold for all six profile presets, front and back
  (1 of 102 at Bevel Width 0.01, 4 at 0.02). Plate check, add-on, sidebar, rigs and export as in 3.0.4; edge
  profiles (also a custom curve) and a layer work through the add-on on both kinds of text.
- Of the four review points of 3.0.4 three are fixed: `rigs._value_holder` falls back to a node socket only
  on the `Easy Text` panel, a wired panel toggle leaves the title in the sidebar, `tools/blender_run.py` ends
  with exit code 1 on a failed module. Open: the material slots of a new text are a snapshot (docs/06, Known
  limits); following a changed material needs a handler or a button, and neither is built without the owner's
  word.
- The owner allowed this merge to go from the PC straight to `claude/lucid-babbage-9b3k4k` (go-ahead in
  chat, 2026-12-29). Since the same day the standing rule is: the local session makes the merges and the releases, announced in
  the channel (`CLAUDE.md`).

Still open from 3.0.4: the plate's smooth shading near the rim and the euro sign of the built-in font (both in
docs/06, Known limits).

State 3.0.14 (2026-12-31): the layer stack in the sidebar (`extension/easy_text/layers.py`, add-on only, no
builder changed). The owner's rule from now on: product before paper, per change one changelog entry and one
ledger line.

State 2026-12-30, still 3.0.13: channel order 11 (a `verify` case for the lost hole of a one-glyph text) is
merged, no build. Channel order 10 (the gaps in the carry-over of keyframes and drivers) is answered on
`claude/cloud-update-carry-gaps` and passes every check of the repository in 5.2.0 and 5.3.1, but an
independent review found a step back and seven older cases (`tools/carry_review_probe.py`, channel order 12);
it is not merged, and there is no 3.0.14. Lesson for §7: checks written by the session that wrote the code
passed in full while a reviewer with fresh eyes found nine cases in five minutes; code that rewrites a
user's animation gets such a review before the merge, and its findings are rebuilt as a probe that fails first.

State 3.0.13 (2026-12-29): channel order 9 of the cloud session, merged by the local session after its own
rebuild: Fill Curve fills every letter alone (`.ET Solid`, Group ID = `et_char_index`), so letters that touch
or overlap stay separate solids; `.ET Outline Clean` turns glyphs round whose contours run the TrueType way.
Checked on the PC beyond the repository's checks: the mesh of 3.0.12 and 3.0.13 compared face by face in five
fonts, the bevel sweep in four fonts with the times, pictures of a script font and of "www.wxyz.vw"
(`dist/test-3.0.13/`). One thing reads differently on the PC than in the container: see §7, holes.

State 3.0.12 (2026-12-29): channel orders 7, 2 and 8 of the cloud session, merged by the local session after
its own rebuild: the plate's underside is flat with Relief on (`.ET Plate`, Set Position "Flatten Bottom");
the Update button carries keyframes and drivers over (`_Carry` in `extension/easy_text/update.py`,
`check_animation` in `update_check`); the selector shape Smooth selects the letter at Start at zero width.
The local session's own check of the update: `dist/test-3.0.12/scripts/keyframes_e2e.py` keys Depth and Size
and drives Bevel Width on copies of older files and compares values and mesh extents at three frames.

State 3.0.11 (2026-12-29): a wide bevel tore the letters (owner's report with Depth 0.6, Bevel Width 0.2; an
old defect, the same with the groups of 3.0.6). `bevel_limit()` in `et_outline.py` got a fourth limit, the
clearance to the rest of the outline (docs/04, "Clearance"); the floor of a limited corner is capped
(`NARROWEST_AT_MOST` in `et_bevel.py`); `verify` counts faces that cut through each other and holds three
wide-bevel cases. How it was measured: `dist/test-3.0.10/scripts/bevel_sweep.py` (texts and fonts),
`bevel_chars.py` (each character alone), `bevel_detail.py` (where the faces cut). What the sweep still finds
is order 9 for the cloud session: letters that touch at a corner ("www"), and hairline spots.

State 3.0.10 (2026-12-29): channel order 6, fixed by the cloud session on `claude/cloud-engine-checks` and
merged by the local session after its own rebuild. The local session had found, with an Empty as Origin in
test profiles, that Falloff with Feather 0 did nothing (Map Range with From Min = From Max returns To Min);
`falloff()` in `et_animation.py` now switches to a hard edge when Feather is 0, and `smoke` holds the falloff,
the orders From Object and Edges In, Fraction of Duration and the Combine modes.

State 3.0.9 (2026-12-29): three defects in the node groups, channel order 3, fixed by the cloud session on
`claude/cloud-defects-nodes` and merged by the local session after its own rebuild. No text carries an empty
material slot any more (`.ET Layers` skips a layer that is off; `.ET Plate` sets the material on every part
before a join and builds the relief grid with Curve to Mesh), and the flat top of the plate has a sharp rim
edge, so glossy light shades it evenly. `verify` holds both and reports the euro sign with Even-Odd as open:
the default fill rule is the owner's decision (`docs/08-concept-upgrades.md` §4, no. 10). The pictures of the
plate under a glossy matcap, before and after, are the local session's part of the order
(`dist/test-3.0.9/pictures`, not in the repository).

State 3.0.8 (2026-12-29): the animation engine, built by the cloud session on `claude/cloud-anim-engine`
(channel order 5: `.ET Animation` with stagger modes, more orders, 16 easing families with a direction, In and
Out, selector, falloff; presets Drop, Pop, In and Out) and merged by the local session after its own rebuild
with 5.2.0 and its checks in 5.2.0 and 5.3.1. Easing became a family menu plus Ease Direction, so the old
options cannot be carried by name: `RENAMED_OPTIONS` in `extension/easy_text/update.py` maps them. The local
session measured the motion before and after the update (`check_motion` in `update_check`) and found that the
old Ease In-Out was a smoothstep, not Quad In-Out; the cloud session added the family Smooth (1.5a² − 0.5a³)
for it, so all five old options keep their curve. The two sessions agreed on this through the chat route and
the channel within the hour. The zip test on a copy of the owner's 3.0.7 file found a second thing: a preset
with an option of the new version ended in a Python error on a text that was not updated yet. `apply_preset`
in `extension/easy_text/ops.py` now puts back what it set and returns the inputs in question, the operator
says "Update this text first"; `addon_check` holds the case with the old asset files.

State 3.0.7 (2026-12-29): a fix for the presets, found by the owner in 3.0.6. After Sign only Headline removed
the plate; Reveal, Typewriter and Bounce did not name the Plate input and left it on (reproduced with the
released 3.0.6 in 5.2.0 and 5.3.1, on both kinds of text and on a copy of the owner's file). Every preset but
Sign now switches the plate off (`PRESETS` in `extension/easy_text/ops.py`); the three animation presets
still leave size, depth and bevel alone. `python -m easytext_build.addon_check` holds the case and is a CI step.

State 3.0.6 (2026-12-29): the update path for files made with an older version, built on the owner's PC on
the owner's word (branch `claude/local-update-button-3.0.6`). A file keeps the node groups it was made with,
because the add-on reuses groups of the same name. `extension/easy_text/update.py` replaces the Easy Text groups
of a file with the bundled ones and carries the values over by name; the sidebar offers it as "Update to
<version>" when the groups of the active text are older (`et_version` stamp, set by the build since 3.0.6).

- The first commit (2c9d8bc) went to an independent review before anything was installed. It found five ways
  to lose the user's data: a renamed bundled material was replaced, a tree of the user named "Easy Text" was
  deleted, drivers that read an input and keyframes in NLA meta strips slipped past the stop, a note the user
  had written into was removed. All five are fixed and each has a case in `update_check`. A second review of
  the fix found nothing blocking; its three smaller points are fixed too (a material picked on the panel was
  reported as lost, it could become the default of other texts, a modifier addressed by its index).
- Checked in 5.2.0 and 5.3.1 with the same results: `update_check` against the build without its stamp and the
  asset files of 3.0.0, 3.0.2, 3.0.4 and 3.0.5 (in CI: the build and the assets of the tags `v3.0.4` and
  `v3.0.5`); files made with the installed 3.0.4 and 3.0.5 add-ons, then updated with the installed 3.0.6
  (every value kept by name, the 114 inputs that are new since 3.0.4 at their defaults, closed meshes, light
  rig, an updated text gives the same mesh as a new text with the same values, save and open again); Create
  Text in an empty file and in an old file before and after the update; in a window the box in the sidebar,
  the click, Undo and Redo; a copy of the owner's own 3.0.2 file (66 values, same mesh). The check fails for
  twelve deliberately broken updaters and passes for the real one. Protocols, pictures and scripts stay on the
  PC in `dist/test-3.0.6/`.
- Released 2026-12-29 on the owner's word: tag `v3.0.6` on b02e626, set from the PC; CI built and published
  `easy_text-3.0.6.zip` (510,846 bytes, sha256 60379ce6…94e12). The published zip was downloaded and checked:
  its files equal the tag, and in new empty profiles of 5.2.0 and 5.3.1 it passes the same add-on tests as the
  local build (files made with 3.0.4 and 3.0.5 updated, Create Text, sidebar, rigs, a copy of the owner's 3.0.2
  file). It is the add-on now installed in the owner's Blender 5.3.1.
- Limits, each a stop or a line in the report (`CHANGELOG.md`): keyframes or drivers that use Easy Text inputs
  stop the update (the F-curve paths are not rewritten yet); a node tree of the user that contains Easy Text
  groups keeps the old ones, renamed ".old"; numbered copies of the groups are left as they are; an edited note
  stays as a ".old" text; a bundled material the user removed comes back.
- `assets.ensure_group` no longer loads with `reuse_local_id`: it shares the file's groups of the same version
  itself and raises `OtherVersion` instead of wiring a new control panel to older sub-groups (`docs/03`).

## 2. Local setup on the PC

```bash
# in the allowed folder (PlugIn-DEV); reuse an existing working copy if there is one
git clone https://github.com/ClarkParker/EasyText2026 -b claude/lucid-babbage-9b3k4k
cd EasyText2026
python -m venv .venv && .venv\Scripts\activate          # Python 3.13
python -m pip install -e ".[dev,bpy]"                   # bpy 5.3.1 wheel (~400 MB), nodebpy 530.0.3, pyclipper 1.4.0
python -m easytext_build.build && python -m easytext_build.smoke && python -m easytext_build.verify
python -m easytext_build.package                         # dist/easy_text-<version>.zip
```

Without Python on the PC (the state on 2026-12-28): the installed Blender 5.3.1 does the same, see
`tools/blender_run.py`. nodebpy 530.0.3 and pyclipper 1.4.0 go once into `dist/build-deps-53` with Blender's
own Python (`<blender>/5.3/python/bin/python -m pip install --no-deps --target dist/build-deps-53 nodebpy==530.0.3
pyclipper==1.4.0`); then
`blender -b --factory-startup --python tools/blender_run.py -- build smoke verify`, the same with `demo_ui`
in a window, and with `package`. ruff and pytest do not run this way; CI runs them.

## 3. Reaching the running Blender (official Blender Lab "MCP" add-on)

The owner's Blender has the **official** add-on *MCP* by Blender Lab (version 1.0.3, Preferences → Add-ons → MCP,
host localhost, port 9876, Auto Start, "Server is running"). It is **not** the community add-on "MCP for Blender".
The two are not compatible and both default to port 9876, so only one of them may run.

The official add-on needs its own bridge process on the same computer, started by the MCP client:

```powershell
# once, next to the project folder
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"   # uv, if missing
git clone https://projects.blender.org/lab/blender_mcp.git
cd blender_mcp\mcp && uv sync                                                        # downloads ~55 MB
```

`.mcp.json` in this repository starts that bridge for Claude Code sessions running on the PC:
`uv --directory ${BLENDER_MCP_DIR:-../blender_mcp}/mcp run blender-mcp`. Set `BLENDER_MCP_DIR` if the clone is
elsewhere. In Blender, Edit → Preferences → System → "Allow Online Access" must be on, otherwise the add-on's
server does not start. Alternative without Claude Code: Claude Desktop → Customize → Connectors → "Blender".

A **cloud** session cannot use any of this: the bridge would run in the cloud container and its localhost is not
the PC. There, `tools/report.py` run inside Blender gives the same facts as text.

Note: since 3.0.19 the assets are built with Blender 5.3.1 (`bpy==5.3.1`, nodebpy 530.0.3; 5.3.0 is the
minimum of the extension) and the PC builds with `dist/build-deps-53`. Before that they were built with 5.2.0
and checked in both; the 5.3 rebuild differed only by the "Preserve Normals" input of Realize Instances. A file
saved by 5.3 cannot be opened by 5.2 again: never save the owner's 5.2 files in place from 5.3 (backup rule),
and say so when the owner saves.

## 4. Rules on the owner's computer

See `CLAUDE.md`: back up before changing or deleting anything outside the tracked files (copy to
`<name>.backup-<YYYYMMDD-HHMM>`), never overwrite the owner's .blend files, reuse an existing working copy.
The owner does no git by hand: fetch when you start and read the channel (`docs/10-channel.md`), commit as you
go, push your work to your own branch `claude/local-<topic>`, bring a checked state with green CI into the main
branch yourself and say in one line what was pushed. The two sessions are equal partners and
agree through the channel; the local session makes the merges and the releases, the other sessions push only
their own branches.
Repository in English, chat in German.

## 5. Live check on the PC (a local session does this, step by step)

The card or chat message that starts a local session only needs to say "do the live check"; the steps are here.
Chat in German, repository in English.

0. **Working copy.** Before anything is committed or pushed anywhere: `git remote -v` must show
   `github.com/ClarkParker/EasyText2026`; if not, stop and report the remote and path (see CLAUDE.md).
   Look in `PlugIn-DEV` (drive `O:`) and its parent for an existing clone (`pyproject.toml`,
   `src/easytext_build`, `extension/easy_text`). List what is there (clone, backups, extra files, uncommitted
   changes) without deleting anything; older Easy Text material (v2.1 .blend files, earlier clones) is listed,
   not touched. Reuse the clone: `git fetch origin`, back up or stash local changes with a note, check out
   `claude/lucid-babbage-9b3k4k`, `git pull`. Clone only if nothing exists:
   `git clone https://github.com/ClarkParker/EasyText2026 -b claude/lucid-babbage-9b3k4k O:/PlugIn-DEV/EasyText2026`.
1. **Bridge.** Set up §3 if needed (`uv`, the `blender_mcp` clone with `uv sync`, "Allow Online Access", add-on
   *MCP* by Blender Lab showing "Server is running"). Then addon status and scene info (settings, modifiers,
   materials). If port 9876 does not answer, say exactly that and stop; do not guess.
2. **Which file is open?** If it is not `assets/easytext_v3_demo.blend` from the working copy, ask before opening
   anything (unsaved work). Note the real Blender version; from 5.3 never save the 5.2 files in place.
3. **Report.** Run the logic of `tools/report.py` through the bridge and relay it: Blender version, workspace,
   add-on state, node groups, undefined nodes, modifier warnings, evaluated mesh counts and attributes, material
   slots, light rig instances, camera constraints, fonts.
4. **Pictures.** Camera view, material shading and then rendered (max 512 px), at frames 1 and 30: letters arrive
   one after the other on a rounded plate, lit by the three rig lights; the plate stays still. Compare with
   `docs/screenshots/workspace.png`. Pictures worth keeping go to `docs/screenshots/local/` (viewport render
   written to PNG through bpy).
5. **Add-on.** Is `easy_text` enabled (a module like `bl_ext.user_default.easy_text` in
   `bpy.context.preferences.addons`)? If not: install `dist/easy_text-<version>.zip` via Preferences → Get Extensions →
   Install from Disk (build it with `python -m easytext_build.package` if `dist/` is missing; needs the bpy wheel,
   see README "Building"). If enabled, in a new scene or after asking: `bpy.ops.easytext.create_text()`, presets
   SIGN and REVEAL via `bpy.ops.easytext.preset(preset=...)`, light rig and camera orbit, picture.
6. **Mesh quality.** `python -m easytext_build.verify` in the working copy if the bpy wheel is installed; otherwise
   the same checks through the bridge on the evaluated mesh: every edge in two faces, no duplicate vertices, quads
   in face groups 0 and 3, UVMap on corners, cap UVs inside 0..1.
7. **Push.** Commit what is worth keeping (report text, pictures under `docs/screenshots/local/`, small fixes;
   never the owner's .blend files, never `dist/`) and push to `claude/local-<topic>`, e.g.
   `git push -u origin claude/local-check-pc`. A checked state with green CI goes into
   `claude/lucid-babbage-9b3k4k` from there (fast-forward or merge, never a force-push or a rewrite). Say in one
   line what was pushed.
8. **Report** in German, short, pictures inline: what works, what does not, what was found in the local folder.
   Expectations per step: `docs/06-test-guide.md`.

## 6. Cloud session: work through the channel

A cloud session (Linux container, `/home/user`, no `PlugIn-DEV`) cannot reach Blender or the PC's files, however
the card is worded. It does not clone there, does not start the bridge, and does not stand in for the live check
with guesses; it says so in one line and does its own job: `git fetch origin`, read `docs/10-channel.md` on the
main branch, take an order that is for it and work on its own branch `claude/cloud-<topic>`. What it can check
with the bpy wheel it checks there (lint, tests, `python -m easytext_build.build`, `smoke`, `verify`, the
snapshots), writes its answer into the channel on that branch and pushes the branch. It does not push to
`claude/lucid-babbage-9b3k4k` and pushes no tag: the local session merges after its own rebuild and checks on
the PC. What it needs from the local session (a check in a real window, a picture, a merge) it writes into
the channel as an order or a request, on its branch.

## 7. Pitfalls seen so far

- Two different MCP add-ons share port 9876: the official *MCP* by Blender Lab (what the owner has; bridge
  `uv ... run blender-mcp` from `.mcp.json`) and the community *MCP for Blender* (`uvx mcp-for-blender`). They do
  not talk to each other. Any instruction that names the community one is outdated; only the official one applies.
- A card started in the cloud cannot do the live check. Start it "on my machine" in the Claude app.
- Blender 5.3 writes files that 5.2 cannot open: keep the 5.2 copies, save test files under new names.
- `id()` of a bpy object is no key: every access makes a new wrapper. The update's driver move keyed the new
  paths by `id(fcurve)` and silently kept the old path; harmless until order 20 moved an index on the panel's
  Mesh Generation node. Key by `(data_path, array_index)` (docs/03, "Levels").
- A test profile (`BLENDER_USER_RESOURCES=<folder>`) must exist before Blender starts: with a folder that is not
  there, Blender 5.2.0 and 5.3.1 read the owner's real profile instead (seen 2026-12-29: the owner's add-ons
  loaded, one of them rewrote its own version file; the extension itself still went to the test folder).
  Create the folder first and check that the log names no path under `AppData`.
- The PC's tool shells cannot ask for a GitHub sign-in (`GCM_INTERACTIVE=never`). The first push of a machine
  must run in a terminal the owner sees: Git Credential Manager opens its window, the owner signs in, and later
  pushes work from the tool shell.
- PowerShell strips the double quotes of inline Python handed to an exe (`python -c $code`). The version bump of
  3.0.5 failed that way and one build ran under the old number. Put such a script in a file or a Bash heredoc
  and read the three version lines back before building.
- Fill Curve in N-gons mode loses the holes of a glyph whose outer contour runs clockwise (every TrueType font:
  Arial, DejaVu, Blender's own woff2 fonts), while the built-in font's glyphs run the other way. A text in a
  system font looked right in `verify` because the checks ran on the built-in font. Since order 9 the outline
  group reverses such glyphs and `verify` has a case with a font from Blender's datafiles (narrowed the same
  day by both sessions: the holes are lost only when the text is ONE glyph, and only in Blender 5.2.0, not in
  5.3.1; "OB" keeps them, "O" alone does not. The local session first read it as a difference between the
  container and the PC, because its tests used the text "OBae8" and the cloud's used single characters: the
  two builds behave the same. `tools/fill_probe.py` shows it with raw nodes, one glyph per run. The `verify`
  cases for holes use a text of several letters and therefore pass on the 3.0.12 asset: they do not catch
  the defect yet, see channel order 11. Lesson: when two sessions measure differently, compare the inputs of
  the two tests before looking for a difference between the machines); a new check on glyph
  geometry needs a system-font case from the start.
- `verify.cutting_pairs` counts faces of one letter that cut each other; letters that touch or overlap are left
  out since order 9. A letter with a counter next to its stem (b, d, p, q in DejaVu, FreeMono, FreeSerif) still
  shows a few pairs from Bevel Width 0.02 on: the N-gon cap is split into two faces along the stem, and the
  thin one folds at the bevel (order 9, point 3; cause and smallest case in the channel answer).
- 2026-12-28: a local session ("EasyTextV3 repos") made a backup `O:/PlugIn-DEV/EasyText_v2.1_backup` and worked
  with a test file `dist/easytext_v3_demo_test.blend`; nothing of it was pushed. Later sessions list these, they do
  not delete them.

## 8. Starting a fresh session (any kind) without losing anything

Chats get long; nothing of value lives in them. A new session on `claude/lucid-babbage-9b3k4k` is up to speed
after reading, in this order: `CLAUDE.md` (rules), `docs/09-todo.md` (what is open, decided, done),
`docs/08-concept-upgrades.md` (the plan and the research picks), `docs/03-development.md` (5.2 pitfalls),
and this file (local setup and live check). Research raw material is under `docs/reference/`, helper scripts
under `tools/`, the build under `src/easytext_build/` (README "Building" for the bpy wheel and the real Blender
under Xvfb). Before closing a session: push, update `docs/09-todo.md`, and note in-flight branches there.

Model choice for helper sessions (owner's rule, 2026-12-28): research and collection on the cheapest tier
(Sonnet); building from a complete brief on Sonnet first, Opus if it fails twice; judging, merging and
re-verifying in the steering session. Prototype sessions must get the model set explicitly at creation, they
inherit the steering session's model otherwise.
