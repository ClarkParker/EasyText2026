# Changelog

Easy Text v3, a Geometry Nodes text tool for Blender 5.2 LTS and newer. The last number counts up by one with
every version (rule in `CLAUDE.md`). A release is the tag `v<version>`; its notes are the section below.

## 3.0.4 - 2026-12-29

First published release. Built with Blender 5.2.0 LTS, checked in 5.2.0 and 5.3.1.

Fixed

- The bevel no longer folds at sharp corners and in narrow strokes: its width is limited corner by corner
  (attribute `et_bevel_limit`). Of the 102 characters of the built-in font, 1 instead of 17 still shows a fold
  at Bevel Width 0.01, and 4 instead of 35 at 0.02.
- The plate rim is clean with Relief on: the plate top is an even grid inside a flat band.

Known limits

- Very wide bevels still leave marks on some characters (at 0.02 on `!`, `?` and `r`, more from 0.04 on).
- The euro sign of the built-in font is closed only with Fill Rule "Non-Zero".
- The plate's smooth shading shows near the rim under glossy light.
- The mesh carries an empty, unused material slot between "ET Bevel" and "ET Plate".
- A file made with an older version keeps its old node groups; the add-on does not update them yet.

## 3.0.3 - 2026-12-28

- The sidebar tab shows a text on the `Easy Text` control panel as four cards (Text Input, Font Settings, Mesh
  Settings, Animation) with the same values as the node editor. Presets and the font picker work on it too.

## 3.0.2 - 2026-12-28

- First build of the new control panel from the sources; a tip that was cut off in the demo view is shorter.
- `tools/blender_run.py` builds, checks and packages with an installed Blender, without a Python setup.

## 3.0.1 - 2026-12-28

- Control panel in the node editor: new colours, the steps as cards on one grid, an Export note and a Tips card.
- A new text carries its four materials as slots, so the Shader Editor shows them, each with a short note.

## 3.0.0

- Node asset library (13 groups), demo scene and the add-on with the sidebar tab "Easy Text".
