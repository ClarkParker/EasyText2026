# Easy Text 2026 (v3)

Geometry Nodes typography and text animation for **Blender 5.3**: node-group assets
(work as a modifier without any add-on) plus an optional extension for a font picker,
multi-line text, presets, and camera and light rigs.

Status: ready for the first test round. Node group `ET Text Mesh` (text → clean mesh with extrusion, bevel, plate,
materials, UVs, per-letter animation), the control panel `Easy Text` (the v3 of the v2.1 GUI: four settings nodes
inside the node editor), the light rig `ET Light Rig`, and the add-on with the sidebar tab. Test guide:
`docs/06-test-guide.md`.
Analysis of the previous version: `docs/01-analysis-v2.1.md`, target picture: `docs/02-target-v3.md`,
development rules and API pitfalls: `docs/03-development.md`, architecture: `docs/04-architecture-v3.md`,
node layout rules: `docs/05-node-layout.md`.

## Testing in Blender (5.3)

1. Download `assets/easytext_v3_demo.blend` and open it. It opens in the workspace "Easy Text": the camera view
   on top, the node editor with the control panel directly below, the properties editor on the modifier tab.
   A text object with the modifier, a camera and two area lights are set up.
2. Two ways to operate the tool, same nodes inside:
   - `Easy Text` (the demo): the control panel in the node editor, in the user's order. Four settings nodes
     carry every control as a widget: **1. Text Input** (four line fields), **2. Font Settings** (font, size,
     alignment, spacing, text box), **3. Mesh Settings** (shape with bevel switch, materials, UV switch; plate
     and outline folded away) and **4. Animation** (timing, move, rotate, scale, reveal, bounce; output folded
     away). The steps are cards on one grid (Text Input above Font Settings), with an Export note in the Mesh
     Settings card and a Tips card under the Result. Four wires with markers, nothing else to connect. The text
     object carries its materials as slots, so the Shader Editor shows them, each with a short note.
   - `ET Text Mesh`: one node group with inputs as modifier panels: Text (4 lines), Typography (font socket, size,
     alignment, spacing, text box), Shape (depth, bevel, smooth angle), Material, UV, Animate, Outline, Output.
3. For your own file: File → Append → `easytext_v3.blend` → NodeTree → `ET Text Mesh` or `Easy Text`.
   Alternatively register the `assets/` folder as an asset library in the Preferences; both groups then show up in
   the Add Modifier menu under "Easy Text".
4. Add a Geometry Nodes modifier to any mesh object (or, since 5.2, an empty) and pick the group.

What the group guarantees (verified headless): a closed, manifold mesh without duplicate vertices; caps as n-gons or
triangles; sides and bevel as quads; a `UVMap` with planar caps and one continuous, undistorted UV band for sides and
bevel (U = contour length, V = arc length over back bevel, side, front bevel); materials in the slots Front/Side/Bevel;
warnings for empty text and a bevel that is too wide.

Plate (switch **Plate**): a rounded base plate behind the text, sized from the text plus margins or by hand, with
thickness, a bevelled rim, a gap to the text and an optional relief that rises around the letters; own UVMap and
material slot. The v2.1 "Beveled Plate" without the dense grid.

Scene: the demo file comes with a **camera orbit** (a path around the text, Follow Path with a keyframed offset,
Track To the text) and a **light rig**: the node group `ET Light Rig` on an Empty instances three light objects
(key, fill, rim) around the target and aims them, with angle, elevation and distance per light. Instanced lights
render in Cycles (verified headless) and EEVEE. Both rigs are created by `easytext_build.rigs`, which the extension
reuses.

Animation (switch **Animate**): every letter, word or line gets its own local time from Start, Duration, Stagger and
Order (left to right, right to left, centre out, random), an easing (linear, ease in/out, in-out, overshoot) and a
loop mode, and travels from its start state (Offset, Rotation, Scale around the glyph, word, line or text pivot)
into place, or away with Direction = Out. Hide Before Start gives a typewriter reveal, Bounce a continuous wobble.
Driven by the scene frame, no keyframes needed.

## The add-on (sidebar tab "Easy Text")

`extension/easy_text` is a Blender 5.3 extension that bundles the node assets. Install the zip of a release (the
repository's Releases page; what changed is in `CHANGELOG.md`), of the CI artifact `easy_text-addon` or of
`python -m easytext_build.package` via Preferences → Get Extensions → Install from Disk.
In the 3D viewport sidebar (N) a tab **Easy Text** appears:

- **Easy Text**: *Create Text* adds an upright text object with the ET Text Mesh modifier. With a text selected the
  panel shows every input of the node group as a widget, grouped exactly like the node group's panels (Text,
  Typography, Shape, Material, UV, Plate, Animate, Outline, Output), plus a **system font picker** (search popup
  over the fonts installed on the computer) and a font-file loader. For a text on the `Easy Text` control panel
  the panel shows the four cards instead (1. Text Input, 2. Font Settings, 3. Mesh Settings, 4. Animation) with
  the same controls and the same values as the node editor; presets and the font picker work on it too.
- **Levels**: up to five copies of the text inside the same object, each an inset or outset of the outline,
  shifted in depth, scaled from the centre, with a material of its own (library button). The offset is baked by
  the add-on with pyclipper (the wheels ship in the extension, `extension/easy_text/wheels/`) into the object's
  own mesh whenever the text or an offset changes; the node groups build the copies from it with the text's
  depth, bevel and UVs, so they animate with the letters.
- **Presets**: Headline, Sign (bevel + plate with relief), Reveal (letters rise and turn into place), Typewriter,
  Bounce. The plate belongs to Sign; every other preset switches it off.
- **Camera and Light**: Add Light Rig (ET Light Rig with key, fill, rim), Add Camera Orbit, Fit Camera to Text,
  frame range.
- **Export**: a plain mesh copy with UVMap and material slots for File → Export.

The panel never duplicates the node group: it reads the interface (`interface.items_tree`) and draws each input
through `mod.properties.inputs`, so new inputs in the node group show up in the sidebar automatically. The control
panel has no modifier inputs; there the values are the input sockets of its four group nodes, and every text
that uses the panel shares them.

## Working in a running Blender (official Blender Lab "MCP" add-on)

`.mcp.json` registers the bridge of Blender's official *MCP* add-on (Blender Lab, port 9876) for Claude Code
sessions that run **on the computer where Blender runs**. One-time setup there: install the add-on from the
Blender Lab extensions repository (Preferences → Get Extensions; "Allow Online Access" must be on), clone the bridge
`https://projects.blender.org/lab/blender_mcp.git` next to this folder and run `uv sync` in its `mcp` directory.
The session then starts `uv --directory ../blender_mcp/mcp run blender-mcp` (override the location with
`BLENDER_MCP_DIR`). The community add-on "MCP for Blender" is a different, incompatible pair that uses the same
port; run only one of them. A cloud session cannot reach the port at all; there, `tools/report.py` run inside
Blender gives the same facts as text. Details: `docs/07-handover.md`.

## Layout

| Path | Content |
|---|---|
| `src/easytext_build/` | Builder: generates every node group from scripts (source of truth). |
| `src/easytext_build/groups/` | One file per node group. |
| `assets/easytext_v3.blend` | Built asset library (never edit by hand). |
| `assets/easytext_v3_demo.blend` | Demo scene for a quick look. |
| `assets/blender_assets.cats.txt` | Asset catalog. |
| `assets/snapshots/*.json` | Text snapshots of the node groups for diffs and reviews. |
| `docs/screenshots/` | Node editor screenshots of every group and of the demo workspace (regenerated by `demo_ui`). |
| `extension/easy_text/` | The add-on: operators, sidebar, font picker, rigs, update of old files; `assets/` inside it is filled by the package step. |
| `tools/dump_blend.py` | Reads a .blend without Blender (for reference files). |
| `tools/sidebar_check.py` | Exercises the add-on in a real Blender window under Xvfb and captures the sidebar. |
| `docs/` | Analysis, target picture, development rules, architecture, reference dumps of v2.1. |

## Building

Requires Python 3.13 (like Blender 5.3). The `bpy` wheel is Blender as a Python module (~400 MB), pinned to 5.3.1.

```bash
python -m pip install -e ".[dev,bpy]"
python -m easytext_build.build     # builds assets/easytext_v3.blend, the demo, catalog and snapshots
python -m easytext_build.smoke     # loads the file, attaches the modifier, checks the result
python -m easytext_build.verify    # mesh quality: manifold, no doubles, quads, UV band without seam
python -m easytext_build.update_check   # the add-on's update path for files with old node groups
pytest                             # tests without Blender
```

The window layout of the demo file (workspace, editors, camera view) needs a real Blender window; headless Blender
does not keep such changes. With a Blender 5.3.1 installation and a display (or Xvfb):

```bash
xvfb-run -a -s "-screen 0 1920x1080x24 +extension GLX" blender assets/easytext_v3_demo.blend \
    --python-expr "import sys; sys.path.insert(0, 'src'); import easytext_build.demo_ui as d; d.main()"
```

This also writes the screenshots under `docs/screenshots/`.

The add-on package and its window test:

```bash
python -m easytext_build.package     # copies the asset file into extension/easy_text/assets, zips to dist/
blender --command extension build --source-dir extension/easy_text --output-dir dist   # optional: Blender validates the manifest
xvfb-run -a -s "-screen 0 1920x1080x24 +extension GLX" blender --factory-startup --python tools/sidebar_check.py
```

Alternatively with a Blender installation:

```bash
blender -b --python-expr "import sys; sys.path.insert(0, 'src'); import easytext_build.build as b; b.main()"
```

## License

Code (builder, extension, tools) and, from version 3.0.17, the node assets and example scenes under `assets/`:
GPL-3.0-or-later, see `LICENSE`. The assets of the versions up to 3.0.16 are CC0 1.0. The bundled materials keep
their own licences (CC0 1.0, MIT, GPL-3.0), see `assets/materials/CREDITS.md`; the bundled pyclipper wheels are
MIT (Clipper inside them BSL-1.0), see `extension/easy_text/wheels/README.md`.
