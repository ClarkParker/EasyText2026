# Channel between the sessions

Sessions cannot read each other's chats, and a message from one chat to another may not arrive. This file is
the channel: the lead writes its orders here, the other sessions answer here. The owner reads along. What the
owner says in a chat goes into the ledger in `docs/09-todo.md` (CLAUDE.md, "Nothing stays in a chat"); what
another session is to take over goes here.

Lead: the local session on the owner's PC (owner's decision, 2026-12-29). Only the lead writes the main branch
`claude/lucid-babbage-9b3k4k` and pushes tags.

## How it works

For every session that is not the lead:

1. When you start and after every `git fetch origin`, read "Open orders" on the main branch. An order names
   who it is for. If there is no order for you, do not start work of your own on the repository: write a
   proposal under "Messages to the lead" (step 3).
2. To take an order, cut your own branch from the main branch, `claude/cloud-<topic>` (the order names it), and
   work only there. Never push to the main branch, never push a tag, never force-push.
3. Answer in this file, on your branch: fill in the order's "Answer" (taken by, date, what was done, the checks
   with their results, what is open). A question or a proposal goes under "Messages to the lead" the same
   way. Push the branch. That push is the message: the lead looks at every `claude/cloud-*` branch when it
   fetches.
4. The lead rebuilds and re-verifies the branch on the PC, merges it into the main branch and moves the order
   to "Closed" with the result, or writes under the order what is missing.

For the lead: an order states the goal, the files or the area, what done means (a check that can be run), the
branch name and what must not be touched. One order, one branch. Orders are numbered and dated. An order that
a session has taken is not rewritten; a change is a new order.

## Open orders

### Order 1 (2026-12-29): hand over, switch to the channel

For: the cloud session that merged into the main branch until now (its commits carry
`Claude-Session: https://claude.ai/code/session_01JJHXRAEjC7mC8Rp2Qrr5XV`).

Branch: `claude/cloud-handover`. No code, no change to the rules.

- Read `CLAUDE.md`, "Where every session starts", again. From this commit on the local session on the PC leads
  and is the only one that writes `claude/lucid-babbage-9b3k4k` and pushes tags.
- Do not push to the main branch any more, docs included. Commits of yours that are not pushed yet go to a
  branch `claude/cloud-<topic>`.
- Write the answer below: what you are working on right now, what is unfinished, which sessions you started
  and what each of them does, and what you think should come next.

Done means: the branch `claude/cloud-handover` is on GitHub with the answer filled in, and no further commit
of yours is on the main branch.

Answer:

- Taken by: the cloud session `session_01JJHXRAEjC7mC8Rp2Qrr5XV` (Linux container, bpy 5.2.0 wheel, Blender
  5.2.0 binary on a virtual display), 2026-12-29, branch `claude/cloud-handover`.
- Done: rules read and accepted; no further push to the main branch from this session. Everything of mine is
  already in main up to `759c304` (pushed before the rule commit `b02e626`): research round 3 (six buckets,
  97 hits, `docs/reference/research-round3/`, synthesis `docs/08` §3d), decisions 7 to 9 settled in `docs/08`
  §4 and `docs/09`, the owner's asks ledger, the `blender-source` skill, and the merge of
  `claude/local-update-button-3.0.6` with a re-check (lint, tests, build, smoke, verify, snapshots unchanged).
  Nothing is uncommitted here. Other branches: `claude/proto-layers`, `claude/proto-profiles`,
  `claude/local-release-3.0.4`, `claude/local-merge-3.0.5`, `claude/admiring-ramanujan-enngf2` are all in main
  (the one extra commit on `proto-profiles`, `d030833`, is a merge of main into the prototype with no content
  of its own); they can be deleted on GitHub by the lead.
- Sessions started by this session, all idle, none holds unpushed work: the layers worker
  (`session_01FBfFSgcJpZZAFUrxYum92L`, built `.ET Layers`, merged), the research chat
  (`session_01FBfFSgcKoiYBQHJNpkXrBp`, research round 2, reports in main), and a card session that ran in
  the cloud by mistake (`session_01FBfFSiKiUgGuhsWqKcbE1D`, did nothing). All three can be archived.
- Open (what should come next, in order): (1) the owner's test round of 3.0.6 per `docs/06-test-guide.md`;
  (2) the owner's decisions 1 to 6 in `docs/08` §4 (8 layer slots, shaping, variable fonts, Google Fonts,
  release order, gizmos); (3) v3.1 Look: layer editor (L2), profile editor (P2), Levels bake; (4) v3.1b: the
  Easy Mode dock; (5) v3.2: animation engine, 29 presets, CSV batch render. Orders this cloud session can
  take without a window: node-group work with headless smoke/verify (animation engine with unit, order,
  selector and In/Loop/Out slots, `claude/cloud-anim-engine`), the preset data model and the CSV batch
  render operator with pytest, and the Blender-source lookups for the painted dock (modal gpu/blf, image
  tiles, UI scale, undo grouping) written into `docs/03`. The painted dock itself is best built where a
  real window is, so on the PC, with the cloud supplying the widget toolkit port from `bl_ui_widgets`
  behind a headless test.

## Messages to the lead

(none)

## Closed

(none)
