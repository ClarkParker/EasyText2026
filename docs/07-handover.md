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

State 3.0.4 (2026-12-29): branch `claude/local-release-3.0.4` (cut from `fa55edb`), tag `v3.0.4`, released
by CI from the tag (`CHANGELOG.md`; docs/03, "Releases"). The bevel no longer folds at sharp corners
(`et_bevel_limit`), and the plate rim is clean with Relief on (grid top). Tested in 5.2.0 and 5.3.1 with
identical numbers; protocols and pictures stay on the owner's PC in `dist/test-3.0.4/`. Found and left open:
the plate's smooth shading near the rim, the euro sign of the built-in font (both in docs/06, Known limits),
and that a file made with an older version keeps its old node groups: the add-on reuses groups of the same
name, so a new version reaches an existing file only by replacing the groups in it.

A review of the release commit left four points for 3.0.5 (they change the add-on, so not under the number
3.0.4): `rigs._value_holder` falls back to a node socket on any tree, it should do so only on the `Easy Text`
panel; a panel toggle that is wired leaves its sidebar section without a title (`ui._draw_items`); the material
slots of a new text are a snapshot and do not follow a changed material input; `tools/blender_run.py` prints
a failed module but still ends with exit code 0.

Merging `claude/local-release-3.0.4` into `claude/lucid-babbage-9b3k4k` is not a text merge. Main got
`.ET Profile` and `.ET Layers` after `fa55edb`, and both sides rebuilt the bevel:

- `et_bevel.py`. Here: one Mesh Bevel whose four end offsets differ per edge end,
  `max(min(r, et_bevel_limit at that vertex), 0.05 * r)` (Start offsets from Vertex Index 1, End offsets from
  Vertex Index 2). Main: two Mesh Bevel nodes (front loop, back ring) with the profile curve, all four end
  offsets set to the one width `r_clamped`. Wanted: main's two passes and profile inputs, with the end offsets
  of both nodes taken from the limit as here. `et_outline.py` and `et_solid.py` (limit computed and carried to
  the mesh) and `et_plate.py` changed only here.
- `et_uv.py` (main) takes band V from one radius for the whole mesh (`r * length`). With the limit the width
  differs from corner to corner, so V needs the width that was applied there.
- `verify.py` (main), `check_profile`: expects the ring levels `k / SEGMENTS` exactly and band V equal to the
  arc length at `RADIUS`, with 5 % of the corners allowed off the profile. Where the limit narrows the bevel,
  these checks must measure against the applied width.
- `et_easy_text.py`, `et_mesh_generation.py`: here layout, labels, colours (`style.py`) and material slots;
  main added Profile Type, Profile Curve and the layer inputs. `CLAUDE.md`: keep main's session rules and the
  "Versions" section of this branch.
- Generated files (`assets/*.blend`, `assets/snapshots/*.json`, `docs/screenshots/*.png`): take either side,
  then rebuild. The merged state is a new version (3.0.5); main still carries 3.0.0 in the manifest.

## 2. Local setup on the PC

```bash
# in the allowed folder (PlugIn-DEV); reuse an existing working copy if there is one
git clone https://github.com/ClarkParker/EasyText2026 -b claude/lucid-babbage-9b3k4k
cd EasyText2026
python -m venv .venv && .venv\Scripts\activate          # Python 3.13
python -m pip install -e ".[dev,bpy]"                   # bpy 5.2.0 wheel, ~400 MB
python -m easytext_build.build && python -m easytext_build.smoke && python -m easytext_build.verify
python -m easytext_build.package                         # dist/easy_text-<version>.zip
```

Without Python on the PC (the state on 2026-12-28): an installed Blender 5.2 LTS does the same, see
`tools/blender_run.py`. nodebpy goes once into `dist/build-deps` with Blender's own Python; then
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

Note: the owner tests in Blender 5.3 (confirmed), not the 5.2.0 LTS the assets were built with. Checked here with
bpy 5.3.1: assets load, smoke and verify pass with identical numbers, a 5.3 rebuild differs only by the new
"Preserve Normals" input of Realize Instances. A file saved by 5.3 cannot be opened by 5.2 again: never save the
owner's 5.2 files in place from 5.3 (backup rule), and say so when the owner saves.

## 4. Rules on the owner's computer

See `CLAUDE.md`: back up before changing or deleting anything outside the tracked files (copy to
`<name>.backup-<YYYYMMDD-HHMM>`), never overwrite the owner's .blend files, reuse an existing working copy, no
commit or push without saying so. Repository in English, chat in German.

## 5. First things to do live

1. `get_addon_status`, `get_scene_info` through the bridge; stop and say so if port 9876 does not answer.
2. Open `assets/easytext_v3_demo.blend` (ask first if other work is open), run the logic of `tools/report.py`,
   `look` at frames 1 and 30 (material and rendered).
3. Install `dist/easy_text-<version>.zip` if the add-on is not enabled; Create Text, presets, rigs.
4. Report in German, short, with pictures; collect the owner's findings against `docs/06-test-guide.md`.
