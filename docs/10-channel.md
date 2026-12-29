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

- Taken by:
- Done:
- Open:

## Messages to the lead

(none)

## Closed

(none)
