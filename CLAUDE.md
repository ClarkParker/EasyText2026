# Working rules for this repository

- Everything in the repository is English: code, names, labels, node groups, docs, commits. Chat with the owner
  may be German.
- Blender 5.2 LTS is the target; research and API facts must be about 5.2 (see docs/03-development.md).
- The node groups are generated from `src/easytext_build/`; never edit `assets/*.blend` by hand. Rebuild with
  `python -m easytext_build.build`, check with `smoke` and `verify`, keep the snapshots committed.

## Versions (fixed rule of the owner)

- Every new version counts the last number up by one: 3.0.0 → 3.0.1 → 3.0.2 and so on. No build goes to the
  owner under a number that was used before.
- The first and the middle number change only on a jump, and a jump is the owner's call: never change them
  unasked.
- One version number, the same in three places: `extension/easy_text/blender_manifest.toml` (`version`, which
  also names the zip), `pyproject.toml` (`version`) and `src/easytext_build/__init__.py` (`__version__`).
- Test copies for the owner carry the number in their file name, for example `dist/easytext_v3.0.1_demo.blend`.

## On the owner's computer (local sessions, Remote Control)

- Before deleting or changing any file outside this repository's tracked files (the owner's own .blend files,
  fonts, folders in the allowed local folder such as `PlugIn-DEV`), make a backup copy first: copy the file or
  folder to a sibling named `<name>.backup-<YYYYMMDD-HHMM>` and say where it is. Never overwrite the owner's
  .blend files in place.
- Look for an existing working copy of this repository in the allowed local folder before cloning a new one;
  if one exists, fetch and check out the branch there instead of creating a second copy.
- The owner's running Blender is reached through the bridge in `.mcp.json` (Blender's official "MCP" add-on by
  Blender Lab, port 9876 on that computer; setup in docs/07-handover.md). Read-only inspection first (addon
  status, scene info, pictures); ask before opening another file or changing the scene when unsaved work may
  be lost. The owner tests in Blender 5.3: never save their 5.2 files in place from 5.3.
- Do not commit or push from the owner's computer without saying so.
