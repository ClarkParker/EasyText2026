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

## 5. First things to do live

1. `get_addon_status`, `get_scene_info` through the bridge; stop and say so if port 9876 does not answer.
2. Open `assets/easytext_v3_demo.blend` (ask first if other work is open), run the logic of `tools/report.py`,
   `look` at frames 1 and 30 (material and rendered).
3. Install `dist/easy_text-3.0.0.zip` if the add-on is not enabled; Create Text, presets, rigs.
4. Report in German, short, with pictures; collect the owner's findings against `docs/06-test-guide.md`.
