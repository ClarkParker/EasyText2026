# Working rules for this repository

- Everything in the repository is English: code, names, labels, node groups, docs, commits. Chat with the owner
  may be German.
- Blender 5.2 LTS is the target; research and API facts must be about 5.2 (see docs/03-development.md).
- The node groups are generated from `src/easytext_build/`; never edit `assets/*.blend` by hand. Rebuild with
  `python -m easytext_build.build`, check with `smoke` and `verify`, keep the snapshots committed.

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
- The owner does no git by hand. A local session therefore keeps the repository in sync itself: `git pull`
  on the working branch when it starts and before it builds; commit its results as it goes; at the end of every
  piece of work push to its own branch `claude/local-<topic>` (never force-push, never rewrite the main branch)
  and say in one line what was pushed. The cloud session merges local branches into
  `claude/lucid-babbage-9b3k4k`, rebuilds and re-verifies; afterwards the local session pulls again.
