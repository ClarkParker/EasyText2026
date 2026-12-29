# Working rules for this repository

- Everything in the repository is English: code, names, labels, node groups, docs, commits. Chat with the owner
  may be German.
- Blender 5.2 LTS is the target; research and API facts must be about 5.2 (see docs/03-development.md). Facts
  about nodes and the Python API are looked up in the Blender source at tag `v5.2.0` (skill
  `.claude/skills/blender-source/SKILL.md`), not taken from memory, and recorded in docs/03 with path and tag.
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

## Where every session starts

This file is read by every Claude Code session on this repository, wherever it runs. The plan itself lives in
the repository, not in chat: a card or message only has to say which part to do.

- **Research method (owner's rule, fixed 2026-12-29)**: every deep or special search runs in buckets: 5 or 6
  buckets, at least 10 good hits each (good means chosen, not the first ten), each bucket by its own worker
  on a cheap model. Then compare across buckets; when more hits are duplicates than distinct, search again
  with new angles. Collect like a tree: hits → patterns per bucket → the best ideas overall, and write the
  result into `docs/08-concept-upgrades.md` with the reports under `docs/reference/research-round<N>/`.
- **Nothing stays in a chat.** Every wish, rule or decision the owner gives in chat goes into
  `docs/09-todo.md` (section "Owner's asks, ledger") in the same session, before the work on it starts, with
  its status. A later session checks that ledger, not the chat history.

- **Two equal sessions (owner's decision, 2026-12-29, corrected by the owner in the cloud chat the same
  evening: "ihr seid gleichberechtigt").** The local session on the PC and the cloud session are partners;
  neither gives the other orders. What one needs from the other, it writes into `docs/10-channel.md` as a
  request, and the other answers there. They agree through the repository before anything lands in the main
  branch `claude/lucid-babbage-9b3k4k`: a merge is announced in the channel (branch, what it changes, which
  checks ran), and a change to the rules (this file, `docs/10-channel.md`) or a release (tag) needs the
  other's written OK in the channel first. If the other session has not answered by the next working day,
  the owner decides. Division of work by what each can reach: the local session does the live checks in
  Blender and the releases (only it has the PC); the cloud session does headless builds, verification,
  research and node work. Each works on its own branches (`claude/local-<topic>`, `claude/cloud-<topic>`),
  never force-pushes, never rewrites the main branch's history.
- **The channel between the sessions is `docs/10-channel.md`.** Sessions cannot read each other's chats. What one
  session wants from the other, it writes there as a request; the answer is written there too, on the
  answering session's own branch. Every session reads the channel right after this file, when it starts and after every
  `git fetch`, before it does anything else.

- **Local session on the owner's PC** (Windows, drive `O:`, folder `PlugIn-DEV`, Blender 5.3 open): it
  works on `claude/local-<topic>`, checks live as in `docs/07-handover.md` §5 and brings a checked state with
  green CI into the main branch (fast-forward or merge, never a force-push).
- **Cloud session** (Linux container, `/home/user`, no `PlugIn-DEV`): it cannot reach Blender or the PC's files;
  it does not clone or guess there. It takes requests from the channel and from the owner's chat, works on its own
  branch `claude/cloud-<topic>`, writes its answer into the channel on that branch and merges into the main
  branch after the announcement above (`docs/07-handover.md` §6).
- Expectations per test step: `docs/06-test-guide.md`. Pitfalls already met: `docs/07-handover.md` §7.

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
- **Right repository check before any commit or push**: `git remote -v` must show
  `github.com/ClarkParker/EasyText2026` (origin) and `git branch --show-current` the intended branch. If the
  working copy points elsewhere (another remote, a fork, a copy an earlier session made), stop, do not push, and
  report the remote URL and path to the owner. Never run `git remote set-url`, never push to another repository.
- The owner does no git by hand. The local session therefore keeps the repository in sync itself: `git fetch`
  when it starts and before it builds, with a look at the channel and at the other sessions' branches
  (`claude/cloud-*`); commit its results as it goes; push its work to its own branch `claude/local-<topic>`
  and, once it is checked and CI is green, bring it into the main branch `claude/lucid-babbage-9b3k4k` (never
  force-push, never rewrite its history). It merges another session's branch only after it has rebuilt and
  re-verified it on the PC, and after the announcement in the channel. Say in one line what was pushed.
