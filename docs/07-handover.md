# Handover: continuing on the owner's computer

State of the repository at this handover: branch `claude/lucid-babbage-9b3k4k`, everything built, verified and
pushed (CI green). Nothing lives outside the repository except generated files (`dist/`, the add-on's `assets/`
copy) and the local tooling below.

## 1. What exists

| Deliverable | Where | Verified how |
|---|---|---|
| Node asset library (13 groups: ET Text Mesh, Easy Text control panel, ET Light Rig, 10 internal) | `assets/easytext_v3.blend` | build, smoke, verify (manifold, no doubles, quads, UV band) |
| Demo scene: text on a plate, per-letter animation, camera orbit, light rig, workspace "Easy Text" | `assets/easytext_v3_demo.blend` | real Blender 5.2.0 window on a virtual display, screenshots in `docs/screenshots/` |
| Add-on with sidebar tab "Easy Text" | `extension/easy_text/`, zip via `python -m easytext_build.package` (CI artifact `easy_text-addon`) | installed into an empty 5.2.0 config with `extension install-file`, operators run, sidebar drawn |
| Docs | `docs/01…06`, `docs/reference/`, `README.md`, `CLAUDE.md` | |

Open items: the owner's own test round (`docs/06-test-guide.md`), kerning/shaping (v3.1), feedback-driven UI
tweaks.

## 2. Local setup on the PC

```bash
# in the allowed folder (PlugIn-DEV); reuse an existing working copy if there is one
git clone https://github.com/ClarkParker/EasyText2026 -b claude/lucid-babbage-9b3k4k
cd EasyText2026
python -m venv .venv && .venv\Scripts\activate          # Python 3.13
python -m pip install -e ".[dev,bpy]"                   # bpy 5.2.0 wheel, ~400 MB
python -m easytext_build.build && python -m easytext_build.smoke && python -m easytext_build.verify
python -m easytext_build.package                         # dist/easy_text-3.0.0.zip
```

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

Note: the owner tests in Blender 5.3 (confirmed), not the 5.2.0 LTS the assets were built with. Checked here with
bpy 5.3.1: assets load, smoke and verify pass with identical numbers, a 5.3 rebuild differs only by the new
"Preserve Normals" input of Realize Instances. A file saved by 5.3 cannot be opened by 5.2 again: never save the
owner's 5.2 files in place from 5.3 (backup rule), and say so when the owner saves.

## 4. Rules on the owner's computer

See `CLAUDE.md`: back up before changing or deleting anything outside the tracked files (copy to
`<name>.backup-<YYYYMMDD-HHMM>`), never overwrite the owner's .blend files, reuse an existing working copy.
The owner does no git by hand: pull when you start, commit as you go, push your results to your own branch
`claude/local-<topic>` and say so in one line; the cloud session merges and re-verifies, then you pull again.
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
   `bpy.context.preferences.addons`)? If not: install `dist/easy_text-3.0.0.zip` via Preferences → Get Extensions →
   Install from Disk (build it with `python -m easytext_build.package` if `dist/` is missing; needs the bpy wheel,
   see README "Building"). If enabled, in a new scene or after asking: `bpy.ops.easytext.create_text()`, presets
   SIGN and REVEAL via `bpy.ops.easytext.preset(preset=...)`, light rig and camera orbit, picture.
6. **Mesh quality.** `python -m easytext_build.verify` in the working copy if the bpy wheel is installed; otherwise
   the same checks through the bridge on the evaluated mesh: every edge in two faces, no duplicate vertices, quads
   in face groups 0 and 3, UVMap on corners, cap UVs inside 0..1.
7. **Push.** Commit what is worth keeping (report text, pictures under `docs/screenshots/local/`, small fixes;
   never the owner's .blend files, never `dist/`) and push to `claude/local-<topic>`, e.g.
   `git push -u origin claude/local-check-pc`. Never push to or rewrite `claude/lucid-babbage-9b3k4k`. Say in one
   line what was pushed.
8. **Report** in German, short, pictures inline: what works, what does not, what was found in the local folder.
   Expectations per step: `docs/06-test-guide.md`.

## 6. Cloud session: merging local work

A cloud session (Linux container, `/home/user`, no `PlugIn-DEV`) cannot reach Blender or the PC's files, however
the card is worded. It does not clone there, does not start the bridge, and does not stand in for the live check
with guesses; it says so in one line and does its own job: `git fetch origin`, merge each `claude/local-*` branch
into `claude/lucid-babbage-9b3k4k`, rebuild (`python -m easytext_build.build`), `smoke`, `verify`, keep the
snapshots, push, and say what was merged. The local session then pulls again.

## 7. Pitfalls seen so far

- Two different MCP add-ons share port 9876: the official *MCP* by Blender Lab (what the owner has; bridge
  `uv ... run blender-mcp` from `.mcp.json`) and the community *MCP for Blender* (`uvx mcp-for-blender`). They do
  not talk to each other. Any instruction that names the community one is outdated; only the official one applies.
- A card started in the cloud cannot do the live check. Start it "on my machine" in the Claude app.
- Blender 5.3 writes files that 5.2 cannot open: keep the 5.2 copies, save test files under new names.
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
