# Record commands

This file is your read of the goal record. Read it before you create the
record. `record-format.md` is the spec of every file, field, value and
transition, for the scripts and for a person. Read one of its sections only
when "What you read in record-format.md" below or a step names it.

The docstring of `scripts/crew-record.py` owns the exact rules of each
command: the field names, the values, the transitions and the defaults that
it checks. Read it when a refusal does not tell you enough.

## Where the record is

The record of a goal is `<record-root>/<goal-slug>/`. The root is
`$CREW_RECORD_ROOT` when that variable is set, and `~/.claude/crew/`
otherwise. A relative path in `state.json` resolves against the record
directory.

## How to call crew-record.py

Run `python3 <skill-dir>/scripts/crew-record.py <record-dir> <command> ...`.
Chain more commands into the same call with `--then`: `<command> [--then
<command>]...`. The call runs each command in order, under one lock, and is
atomic. `init` can only be the first command.

- **Write every path as a literal.** A worktree-isolated session refuses a
  command it cannot parse, such as one that builds a path from a shell
  variable or loops over files. Put a long command that names git in a
  script file in the record, and run it with `bash <file>`.
- **A value is JSON.** A string carries its own quotes inside the shell
  quotes: `'"dirty tree, 3 files modified"'`. A bare sentence is refused.
- **Batch only the writes that are due at the same moment**, with `--then`.
  Never hold a write back to batch it with a later one. A crash then loses
  at most the writes of one moment.
- **Change one part of a list or an object with `run append`, `run delete`
  or `run remove`.** `run set` replaces the whole value.

| Exit | Meaning | You |
|---|---|---|
| 0 | written | go on |
| 2 | refused: nothing written. The one stderr line names the valid values, the command to use, or the word that the form does not take | correct the call and run it again |
| 3 | an `--if` condition did not hold: nothing written | read the record again before you decide |

In a `--then` call, exit 2 or 3 from any command writes nothing of the call,
to `state.json` or to `decisions.md`.

**`--reconcile` skips the transition check**, and never the value check. It
works on `run state`, `run set run_state`, `deliverable <id> state` and
`package <id> state`. It covers every command of the call. Use it only in
the reconciliation that `resume.md` owns.

## The commands

| Command | What it writes | Where you call it |
|---|---|---|
| `init "<goal>" <goal-slug> "$CLAUDE_CODE_SESSION_ID" --path change\|investigation` | creates `state.json`, with `created_at`, `run.path` and the `path` step entry | `SKILL.md`'s "Take the goal" |
| `session-id "$CLAUDE_CODE_SESSION_ID"` | appends to `run.session_ids` | each `--resume` (`resume.md`) |
| `deliverable add '<json>'` | one `deliverables[]` entry | `investigation-path.md`'s "Open the deliverable" |
| `deliverable <id> state <state>`, `package <id> state <state>`, `run state <state>` | the state, and `state_changed_at` on an entry | at each transition |
| `package add '<json>'` | one `packages[]` entry | at the split, and for each package the delivered window adds |
| `slice add '<json>' [--below <slice-id>]` | one `run.slices` entry of a goal record, `{"id", "record", "reason", "stacks_on", "package"}`. `--below` puts the new slice under that slice, and sets that slice's `stacks_on` to it, in one write | at the split (`plan-phase.md`'s "Write the split"), and `--below` at a refactor-first slice (`plan-review.md`) |
| `deliverable <id> set <field> '<json>'`, `package <id> set <field> '<json>'` | one field of the entry | where the field's step says |
| `run set <dotted.field> '<json>' [--if <dotted.field>='<json>']` | one field of `run` | where the field's step says |
| `run append`, `run delete`, `run remove` | one value of a list, or one key of an object | where the field's step says |
| `escalation add "<trigger>" "<question>"` | one ask, with `asked_at`. Prints its index | `autonomy-contract.md`'s "How to escalate" |
| `escalation answer <index> "<answer>"` | the answer | when the answer lands |
| `escalation <index> set <field> '<json>'` | `draft` or `draft_changed` | a review run's gate |
| `integrate <package-id> [--published] [--review-head <sha>]` | the package `integrated` | the last act of a delivered-window package's "Integrate" |
| `deliver <deliverable-id> <state> [--pr-url <url>] [--review-head <sha>]` | the deliverable's terminal state and `run_state: delivered`, in one write | `crew-step.py hand-over`, a report ending, a review run |
| `arm-review --head <sha>` | `run.review_pending`, on a review run only | `skeptical-review.md` |
| `ship` | `run_state: complete`, from `delivered`, or from `blocked` or `interrupted` when `run.delivered_at` is set | `crew:delivered-window`'s ship word |
| `step <name> [--detail "<one line>"]` | one entry of the step log, `run.steps`, with `at`. `run set`, `run append`, `run delete` and `run remove` on `steps` exit 2 | the plan phase writes `sweep`, as `autonomy-contract.md`'s "The preference sweep" says, and `plan`, with the shape as `--detail simple` or `--detail slices`, in the split's mirror call (`plan-phase.md`'s "Write the split"). `crew-step.py` writes the others (`crew-step.md`) |
| `decision`, `decision update` | one `decisions.md` entry. Write none only to show that a step ran: the step log holds that | "The decision forms" below |
| `round open`, `round go-ahead`, `round replied`, `round drop` | one `run.rounds` entry or its stamps | `crew:delivered-window`'s patch rounds |

## The fields you write by hand

| Field | Command | Shape |
|---|---|---|
| `run.principal` | `run set principal` | `"<from-name>"` |
| `run.repo` | `run set repo` | `"<absolute path>"` |
| `run.standing_instructions` | `run set standing_instructions` | `{"repo": <path or null>, "machine": <path or null>}` |
| `run.dispatch_modes.<session id>` | `run set` | `"teammate"` or `"subagent"` |
| `run.orchestrator` | `run set orchestrator` | `{"name": "<name>", "item": "<id>"}` |
| `run.instruments_used` | `run append instruments_used` | `{"instrument", "dispatched_by": "project-lead", "purpose", "at"}` |
| a deliverable | `deliverable add` | `{"id", "branch": null, "base": null, "pr_url": null, "checkout_branch": null, "checkout_restored": null}` |
| a package | `package add` | `{"id", "deliverable", "territory", "band", "file_set", "interface_contract": {"consumes", "produces"}, "acceptance_criterion"}`. Add `"round"` for a patch-round package. The script fills the other fields |
| a package's `ic_name`, `base`, `fix_rounds_used`, `nudges_used`, `pushed_at` | `package <id> set` | a string, a sha, an integer, an integer, an ISO-8601 UTC time |
| a deliverable's `checkout_branch`, `checkout_restored` | `deliverable <id> set` | a branch or `null`; `true` or one sentence |

A review run's own fields that you write are `kind` and `pr`. Their rows in
`record-format.md` give their shapes. `scripts/review-run.py` writes the
reviewer fields: `review_reviewers`, `review_block` and
`review_block_history`.

## The decision forms

Write every `decisions.md` entry with `decision`. The route is `precedent`,
`council` or `preference`, and the confidence `high`, `medium` or `low`.

- **One call** writes an entry that is complete when you write it:
  `decision <route> "<title>" --answer "<text>" --citation "<text>"
  --confidence <level> [--line "<Key>: <text>"]...`.
- **`--pending`, then `decision update`,** writes a council entry, and the
  sweep entry of an older record. `update` keeps `Timestamp:`, which proves
  that the routing came first.

`pending` is the only placeholder. Exit 2 names the missing field or the
wrong route.

**Write an entry by hand only when the script cannot run.** Use the line
order of the docstring. Read `Timestamp:` from `date -u
+%Y-%m-%dT%H:%M:%SZ`, never from memory: a guessed stamp leaves a trail that
nobody can put in order. End the entry with the line `Written by hand`.

## What you read in record-format.md

| Section or row | When |
|---|---|
| "What a delivered-window round still owes" | a resume in `delivered` |
| the `window`, `watch` and `deploy` rows | a window session |
| the `park` and `parks` rows | a park |
| the rows of `kind`, `pr`, `review_pending`, `review_results`, `review_sessions` and `rounds`, and the `draft` and `draft_changed` rows of Escalations | a review run |
| the `reviews/` entry and its reply-file header | a round's reply file, and a file under `reviews/` |
| "An older sweep entry", "Entries no run writes now", and the deliverable `state`, `band`, `steps_skipped` and `unreviewed_heads` rows | an older record |
| the worked examples | when a shape is not clear to you |
