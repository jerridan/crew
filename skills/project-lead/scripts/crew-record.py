#!/usr/bin/env python3
"""Write a crew record's state.json: one command, or several joined by
`--then`, timestamped, in one atomic replace, under one exclusive lock per
record (`state.json.lock`).

usage:
  crew-record.py <record-dir> <command> [--then <command>]...
  crew-record.py <record-dir> init <goal> <goal-slug> <session-id>
  crew-record.py <record-dir> init <goal> <goal-slug> <session-id> --path change|investigation
  crew-record.py <record-dir> session-id <id>
  crew-record.py <record-dir> deliverable add <json-object>
  crew-record.py <record-dir> deliverable <id> state <state> [--pr-url <url>]
  crew-record.py <record-dir> deliverable <id> state <state> --reconcile [--pr-url <url>]
  crew-record.py <record-dir> deliverable <id> set <field> <json>
  crew-record.py <record-dir> package add <json-object>
  crew-record.py <record-dir> package <id> state <state>
  crew-record.py <record-dir> package <id> state <state> --reconcile
  crew-record.py <record-dir> package <id> set <field> <json>
  crew-record.py <record-dir> run state <state>
  crew-record.py <record-dir> run state <state> --reconcile
  crew-record.py <record-dir> run set run_state <json> --reconcile
  crew-record.py <record-dir> run set <dotted.field> <json>
  crew-record.py <record-dir> run set <dotted.field> <json> --if <dotted.field>=<json> [--if ...]
  crew-record.py <record-dir> run append <dotted.field> <json>
  crew-record.py <record-dir> run append <dotted.field> <json> --if <dotted.field>=<json> [--if ...]
  crew-record.py <record-dir> run delete <dotted.field>
  crew-record.py <record-dir> run remove <dotted.field> <json>
  crew-record.py <record-dir> escalation add <trigger> <question>
  crew-record.py <record-dir> escalation answer <index> <answer>
  crew-record.py <record-dir> escalation <index> set <field> <json>
  crew-record.py <record-dir> integrate <package-id> [--review-head <sha>] [--published]
  crew-record.py <record-dir> deliver <deliverable-id> <deliverable-state> [--pr-url <url>] [--review-head <sha>]
  crew-record.py <record-dir> arm-review --head <sha>
  crew-record.py <record-dir> decision <route> "<title>" --answer "<text>" --citation "<text>" --confidence <high|medium|low> [--line "<Key>: <text>"]...
  crew-record.py <record-dir> decision <route> "<title>" --pending [--line "<Key>: <text>"]...
  crew-record.py <record-dir> decision update "<title>" --answer "<text>" --citation "<text>" --confidence <high|medium|low> [--line "<Key>: <text>"]...
  crew-record.py <record-dir> round open <round-id> --kind <ci|pr-comments|principal|skeptical> --ref "<ref>" --reply-to "<where>" [--gated] [--opened-at <ISO-8601 UTC>]
  crew-record.py <record-dir> round drop <round-id>
  crew-record.py <record-dir> round replied <round-id>
  crew-record.py <record-dir> round go-ahead <round-id>
  crew-record.py <record-dir> ship
  crew-record.py <record-dir> step <path|launch-check|sweep|branch|verify|hand-over|cleanup|park|unpark> [--detail "<one line>"]
  crew-record.py <record-dir> step <slices|restack> [--detail "<one line>"]
  crew-record.py <record-dir> step close [--detail "<one line>"]
  crew-record.py <record-dir> step plan --detail <simple|slices>
  crew-record.py <goal-record-dir> slice add <json-object> [--below <slice-id>]
  crew-record.py <goal-record-dir> slice reconcile

`--then` joins commands into one call. Each `<command>` is one of the forms
above without `<record-dir>`. The call takes one lock and loads state.json
once. It applies each command in order to that one state, so a command (an
`--if` too) reads the changes of the commands before it. Every check of every
command runs before the first write. Then the call writes `decisions.md` in
one atomic replace, and only after that state.json. So a step entry never
exists without a decision entry of its call. A refusal (exit 2), an
`--if` that does not hold (exit 3) or any other failure in any command writes
nothing, to state.json or to `decisions.md`. `init` may only be the first
command: `init` after `--then` exits 2 and creates nothing. An empty command (a
`--then` at the start, at the end, or twice in a row) exits 2. `--reconcile`
applies to the whole call, wherever it stands, and each command of the call
must be one that takes it. The call prints one line per command, in order:
`ok`, or the index for `escalation add`. A call with no `--then` is one
command. No argument may be the word `--then`.

`step <name>` appends one entry to the step log `run.steps`.
`record-format.md`'s `steps` row owns the entry and which commands may write
the list. A `run.steps` that is not a list exits 2 and writes nothing.
`step plan` records the shape of the split, and its `--detail` must be
`simple` or `slices`: with no detail or another one it exits 2 and writes
nothing, also inside a `--then` call. An older record can hold the shape
`full`; this script reads no step, so every other write on such a record
works as before, but a new `step plan --detail full` exits 2. The plan phase
writes the step in the same `--then` call as the `package add` commands of
its split, or the `slice add` commands of its slice list.

`slice add` appends one entry to the goal record's `run.slices`, the slice
list. The entry is a JSON object with exactly the keys `id`, `record`,
`reason`, `stacks_on` and `package`. `id` is a non-empty name with no `/`,
no `..` and no space, and no entry of the list holds it. `record` is
`<goal_slug>-<id>`. `reason` is one non-empty line. `stacks_on` is `null` or
the id of an earlier entry that no other entry stacks on, because a stack is
one line. `package` is a JSON object that `package add` takes. A missing or
unknown key, or a bad value, exits 2 and names the key. `--below <slice-id>`
inserts the entry just before that slice and sets that slice's `stacks_on` to
the new id, in the same write: the slice of an accepted refactor-first
finding, at the bottom of a stack. The target must stack on nothing, and the
new entry's `stacks_on` must be `null`. `run set|append|delete|remove
slices` exits 2: use `slice add`.
`slice reconcile` runs on a goal record. Under the goal record's lock it
reads the `state.json` of each slice record, `<parent of the goal
record>/<record>`, and writes nothing there. When every slice record holds
at least one deliverable and each of its deliverables is `pr-opened` or
`work-complete`, it sets the goal record's `run_state` to `delivered`, with
the transition check, and prints `delivered`. Otherwise it prints `<k> of <n>
slices handed over` and changes nothing. A record with no `run.slices` exits 2.

`package add` and `package <id> set band` accept the band `standard` or `deep`
only; an older record keeps a `light` band and a `band_history` list, which
`crew-stats.py` still reads.

`package add` and `package <id> set red_checks` accept a list of `failed` or
`passed` only (`record-format.md` owns the field).

`init` creates state.json with `created_at`. `--path` writes `run.path`,
`change` or `investigation`, and the first step entry,
`{"step": "path", "at": <created_at>, "detail": "<path>"}`, in that same
write. Another value, or no value, exits 2 and creates nothing. `init` with no
`--path` writes no `run.steps`. `integrate` sets a package
`integrated`, which is the delivered window's own state write. Its
`--published` flag stamps `pushed_at` in the same write, for a branch with no
remote, where the commit is the publication and no push is ever owed.
`deliver` sets the deliverable's terminal state and `run_state: delivered` in
one write, which `record-format.md` requires for `work-complete`. The state is
one of `pr-opened`, `work-complete` and `under-review`, the last for a
review run's one deliverable, the colleague's PR. The command checks the
state and the move, as "The checks" below says.
`--review-head <sha>` on either one writes `run.review_pending` in that same
write, so a state change and the review it owes cannot come apart
(`skeptical-review.md`). `arm-review --head` does the same arming on its own,
for recovery and supersession — never a follow-up's own integration, which
takes the flag on `integrate` instead. Only a review run, with `run.kind` set
to `"review"`, takes these: every head is armed, at any round count. A goal
run owes no review, so `--review-head` and `arm-review` exit 2 on it. The
value is `{head, round}`, and `round` is one more than `run.review_rounds`:
the round the owed review will run at, so the sha and the report name it
expects are written together. An older goal record may hold `review_pending`
or `unreviewed_heads`: this script leaves both as they are. `ship` sets
`run_state: complete`. The first write that sets `run_state` to `delivered`
stamps `run.delivered_at`, and a later one never moves it. A write that sets
`run_state` to `complete` — `ship`, `run state complete`, or
`run set run_state complete` — stamps `run.completed_at`.
`run set` takes a dotted path, so a nested key changes on its own and the
rest of the object stays. It creates each missing level on the way down, and
replaces a `null` level with an object. A level that holds a list, a string or
a number exits with a message, because no path runs through one.
`run append` adds one JSON value to the end of the list at a dotted path and
leaves the other values. It creates the list when the field is absent or
`null`. `run delete` removes one key of an object: the last part of the dotted
path is the key. `run remove` removes the first value in the list at a dotted
path that equals the JSON value in value and in JSON type. Each of the three runs under the same lock
and in the same atomic replace as `run set`, and each exits 2 and writes
nothing when the path is missing, when the field is not a list (`append` and
`remove`) or not under an object (`delete`), when `remove` finds no equal
value, or when the JSON does not parse.
`--if <dotted.field>=<json>` on `run set` or `run append` makes the write
conditional, in the same lock: every `--if` field of `run` must equal its
value, in value and in JSON type. A path that does not reach a field does
not match. When one does not match, the call writes nothing and exits 3, a
code no other failure uses. A `--if` with no `=`, bad JSON or on another
command exits 2.
`escalation add` appends one ask and stamps `asked_at`, so a batch is one
call per question and no earlier ask is lost; it prints the new entry's
index, which `escalation answer` takes. `escalation <index> set` writes one
field on that entry and leaves the rest, as `deliverable <id> set` does. An
index that is not an integer, or is out of range, exits with a message and
writes nothing.
`decision` writes one entry to `decisions.md` in the record, with the heading
`## <title>` and a `Timestamp:` from the clock. The route is `precedent`,
`council` or `preference`. A new entry needs `--answer`, `--citation` and
`--confidence`, and the script exits 2 and names the first one missing.
`--pending` writes `Answer: pending` and `Confidence: pending` with no
`Citation:`, for a council or a sweep that is not yet answered. It exits 2
with `--answer`, `--citation`, `--confidence` or `update`.
`decision` exits 2 and creates nothing when `<record-dir>/state.json` is
absent, unless an `init` earlier in the same call creates it. `--line` is optional and repeatable, and takes any key. The line order
is always `Route`, `Prior`, `Positions`, `Answer`, `Citation`, `Losing`,
`Confidence`, every other `--line` in the order given, then `Timestamp`. `decision update` is a
verb, not a route. It writes the whole most recent entry with that title again
in that order, with the new values and lines. It keeps the entry's `Timestamp:`
and writes `Updated:` from the clock as the last line, after it, and each later
update writes `Updated:` again. `--line` may not carry `Updated`. It exits 2
when no entry has the title. It never appends, and it may run on a completed
entry.
`round open` writes `run.rounds[<round-id>]` with `source`, `reply_to`,
`opened_at` and `replied_at: null`. `--gated` adds `go_ahead_at: null`.
`opened_at` is the clock, or `--opened-at` for a rebuilt round. `round drop`
removes a round. `round go-ahead` and `round replied` stamp `go_ahead_at` and
`replied_at` from the clock. `replied` exits 2 on a gated round that has no
`go_ahead_at`. Each `round` form but `open` exits 2 on a round id that is
absent, and `open` exits 2 on an id that exists.
Each command must have the shape of one form above, or the call exits 2 and
writes nothing. The check runs on every command of the call before `init`
makes a directory, and the line names the word: a word that starts with
`--` and is not a flag of that form, a flag with no value, a flag given twice
(only `--if` and `--line` repeat), a word more than the form takes, a word
too few, or words that no form has. So no argument is dropped in silence.
A flag may stand before, between or after the other words: the form reads
those words in their order. A value that is not a flag value may not start
with `--`.
A decision value (the title, `--answer`, `--citation`, `--line`) is one line:
a newline exits 2. `--opened-at` must read `YYYY-MM-DDTHH:MM:SSZ` and be no
later than the clock, or `round open` exits 2. A flag with no value exits 2.

The checks. Each check runs before the write. A refused call exits 2, writes
nothing (neither state.json nor decisions.md), and prints one line on stderr
that names the valid values or the valid command. `record-format.md`
describes each field. The lists in this script are the lists it checks.

- Field names. The first part of a `run set|append|delete|remove` path must
  be a field in `RUN_FIELDS`. A path in `escalations` is refused: use
  `escalation add`, `escalation answer` or `escalation <index> set`. A path in
  `steps` is refused: use `step`. A path
  `rounds.<id>.opened_at`, `.go_ahead_at` or `.replied_at` is refused: use
  `round open`, `round go-ahead` or `round replied`. `run append`,
  `run delete` and `run remove` of `run_state` are refused: use `run state`.
  A key of `deliverable add` and the field of `deliverable <id> set` must be
  in `DELIVERABLE_FIELDS`. A key of `package add` and the field of
  `package <id> set` must be in `PACKAGE_FIELDS`. `deliverable <id> set state`
  and `package <id> set state` are refused: use `deliverable <id> state` and
  `package <id> state`. The field of `escalation <index> set` is `draft` or
  `draft_changed`.
- Values. `run_state` is one of `RUN_STATES`. `kind` is `review`. `path` is
  `change` or `investigation`. Each value of `dispatch_modes` is `teammate`
  or `subagent`. The check reads the field after the change in memory, so it
  covers each path into the field. A deliverable state is one of
  `DELIVERABLE_STATES`, and a package state is one of `PACKAGE_STATES`. A band
  is `standard` or `deep`. A value is JSON: `3`, `"text"`, `null`, `["a"]`.
  A value that is not JSON exits 2. `deliverable add` and `package add` take
  a JSON object.
- Defaults. `deliverable add` and `package add` with no `state` write
  `pending`. `package add` needs an `id`. It fills each absent field:
  `fix_rounds_used` 0, `nudges_used` 0, `ic_name` null, `base` null,
  `plan_path` `plans/<id>.md` and `report_path` `reports/<id>.md`.
- Transitions. `run state`, `run set run_state`, `deliver`, `ship`,
  `deliverable <id> state`, `package <id> state` and `integrate` check each
  state change against `run_next` (`RUN_NEXT`, and `complete` from `blocked`
  or `interrupted` when `delivered_at` is set), `DELIVERABLE_NEXT` and
  `PACKAGE_NEXT`.
  The message names the current state and the states it can go to. A write
  that keeps the same state always passes, so a rerun is safe. An absent
  `run_state` reads as `active`. An absent deliverable or package state reads
  as `pending`. An old `draft-pr-opened` reads as `pr-opened`, and a new write
  of `draft-pr-opened` is refused. A stored state that no table holds can go
  to no state without `--reconcile`.
- `--reconcile` on `run state`, `run set run_state`, `deliverable <id> state`
  and `package <id> state` skips the transition check, for a reconciliation
  after a kill. It does not skip the value check. On each other command it
  exits 2. In a `--then` call it covers every command, so every command must
  be one of the four.
- Ids. An unknown package or deliverable id exits 2 and names the ids that
  the record holds.
"""

from __future__ import annotations

import datetime
import fcntl
import json
import os
import re
import sys
from pathlib import Path


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_json(path: Path, data) -> None:
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    os.replace(tmp, path)


def die(message: str) -> None:
    """Exit 2 with a one-line message: a usage error or a refused change."""
    print(message, file=sys.stderr)
    sys.exit(2)


def find(items, value, what: str):
    """Return the entry with this id, or exit 2 and name the ids the record holds."""
    for item in items:
        if item.get("id") == value:
            return item
    held = ", ".join(str(item.get("id")) for item in items) or "none"
    die(f"no {what} with id {value}: the record holds {held}")


# The names and values that a write may use. `record-format.md` describes each
# one; these lists are the ones the script checks.
RUN_FIELDS = (
    "run_state", "kind", "path", "dispatch_modes", "pr", "session_ids", "review_rounds", "review_pending",
    "unreviewed_heads", "review_results", "review_session_ids", "review_sessions", "repo", "rounds", "watch",
    "deploy", "window", "checkout", "worktree_base", "principal", "orchestrator", "park", "parks", "created_at",
    "delivered_at", "completed_at", "spend", "escalations", "compactions", "steps_skipped",
    "plan_review", "standing_instructions", "instruments_used", "steps",
    "slices", "goal", "slice", "gh_stack", "review_reviewers", "review_block", "review_block_history",
    "interruptions",
)
DELIVERABLE_FIELDS = (
    "id", "branch", "base", "state", "state_changed_at", "pr_url", "checkout_branch", "checkout_restored", "results",
    "pr_base",
)
PACKAGE_FIELDS = (
    "id", "deliverable", "territory", "state", "state_changed_at", "band", "file_set", "interface_contract",
    "acceptance_criterion", "base", "fix_rounds_used", "nudges_used", "ic_name", "round", "pushed_at", "plan_path",
    "report_path", "red_checks",
)
RED_RESULTS = ("failed", "passed")
ESCALATION_FIELDS = ("draft", "draft_changed")
RUN_STATES = ("active", "blocked", "delivered", "interrupted", "complete")
KINDS = ("review",)
PATHS = ("change", "investigation")
DISPATCH_MODES = ("teammate", "subagent")
DELIVERABLE_STATES = ("pending", "in-flight", "pr-opened", "work-complete", "under-review", "abandoned")
PACKAGE_STATES = ("pending", "in-flight", "integrated", "abandoned")
BANDS = ("standard", "deep")

# The states each state can go to. A write that keeps the same state always
# passes, so a rerun is safe.
RUN_NEXT = {
    "active": ("blocked", "delivered", "interrupted"),
    "blocked": ("active", "delivered", "interrupted"),
    "delivered": ("blocked", "complete"),
    "interrupted": ("active", "blocked", "delivered"),
    "complete": (),
}


def run_next(run: dict) -> dict:
    """The run state table for this run.

    A run that was handed over, so `delivered_at` is set, can go from
    `blocked` or `interrupted` to `complete`: an escalation or a crash in the
    delivered window must not stop the ship word. Every write of `run_state`
    uses this table.
    """
    table = dict(RUN_NEXT)
    if run.get("delivered_at"):
        for name in ("blocked", "interrupted"):
            table[name] = table[name] + ("complete",)
    return table


DELIVERABLE_NEXT = {
    "pending": ("in-flight", "under-review", "abandoned"),
    "in-flight": ("pr-opened", "work-complete", "under-review", "abandoned"),
    "pr-opened": (),
    "work-complete": (),
    "under-review": (),
    "abandoned": (),
}
PACKAGE_NEXT = {
    "pending": ("in-flight", "abandoned"),
    "in-flight": ("integrated", "abandoned"),
    "integrated": (),
    "abandoned": (),
}
# A stored state of an older record, and the state it reads as.
OLD_STATES = {"draft-pr-opened": "pr-opened"}
ROUND_STAMPS = ("opened_at", "go_ahead_at", "replied_at")
# The names of the step log (`run.steps`). Only the `step` command writes it.
STEP_NAMES = ("path", "launch-check", "sweep", "branch", "verify", "hand-over", "cleanup", "park", "unpark", "plan",
              "slices", "restack", "close")
# `full` is the shape of an older record: it is read, and a new write is refused.
PLAN_SHAPES = ("simple", "slices")
SLICE_KEYS = ("id", "record", "reason", "stacks_on", "package")
# The optional fields of a slice: `land_together` marks a stack that merges whole.
SLICE_OPTIONAL = ("land_together",)
# The states of a deliverable that a hand-over leaves; `draft-pr-opened` is an older record's.
HANDED_OVER = ("pr-opened", "work-complete", "draft-pr-opened")
RECONCILE_COMMANDS = "run state, run set run_state, deliverable <id> state or package <id> state"


def check_value(name: str, value, allowed: tuple) -> None:
    """Refuse a value that is not in the list, and name the list."""
    if not isinstance(value, str) or value not in allowed:
        die(f"{name} must be one of {', '.join(allowed)}: got {json.dumps(value)}")


def check_red_checks(value) -> None:
    """Refuse a red_checks value that is not a list of `failed` or `passed` (record-format.md)."""
    if not isinstance(value, list):
        die(f"red_checks must be a list of {' or '.join(RED_RESULTS)}: got {json.dumps(value)}")
    for item in value:
        check_value("red_checks item", item, RED_RESULTS)


def check_band(value) -> None:
    """Refuse a band other than the two a new package can take (band-rubric.md)."""
    check_value("band", value, BANDS)


def check_keys(what: str, keys, allowed: tuple) -> None:
    """Refuse a field name that is not in the list, and name the list."""
    for key in keys:
        if key not in allowed:
            die(f"{what} has no field {key}: the fields are {', '.join(allowed)}")


def check_move(what: str, current: str, new: str, table: dict, reconcile: bool) -> None:
    """Refuse a state change that the table does not allow.

    A write that keeps the same state passes. An old state reads as its new
    name. `--reconcile` skips this check, and only this check.
    """
    if reconcile:
        return
    current = OLD_STATES.get(current, current)
    if current == new:
        return
    if current not in table:
        die(f"{what} is {current}, which no transition leaves: use {RECONCILE_COMMANDS} with --reconcile")
    if new not in table[current]:
        die(f"{what} cannot go from {current} to {new}: {current} goes to {', '.join(table[current]) or 'none'}")


def check_run_path(verb: str, dotted: str) -> None:
    """Refuse a `run set|append|delete|remove` path that the contract does not allow."""
    parts = dotted.split(".")
    top = parts[0]
    if top == "steps":
        die(f'run {verb} steps is refused: use step <name> [--detail "<text>"]')
    if top == "slices":
        die(f"run {verb} slices is refused: use slice add")
    if top == "escalations":
        die(f"run {verb} escalations is refused: use escalation add, escalation answer or escalation <index> set")
    if top not in RUN_FIELDS:
        die(f"run has no field {top}: the fields are {', '.join(RUN_FIELDS)}")
    if top == "run_state" and verb != "set":
        die(f"run {verb} run_state is refused: use run state or run set run_state")
    if top == "rounds" and len(parts) >= 3 and parts[2] in ROUND_STAMPS:
        die(f"run {verb} {dotted} is refused: use round open, round go-ahead or round replied")


def check_run_field(run: dict, top: str, before, reconcile: bool) -> None:
    """Check the field that a run write changed, after the change in memory.

    Nothing is written yet, so a refusal here writes nothing. A field that the
    write removed is not checked.
    """
    if top not in run:
        return
    value = run[top]
    if top == "run_state":
        check_value("run_state", value, RUN_STATES)
        check_move("run_state", before or "active", value, run_next(run), reconcile)
    elif top == "kind":
        check_value("kind", value, KINDS)
    elif top == "path":
        check_value("path", value, PATHS)
    elif top == "dispatch_modes" and value is not None:
        if not isinstance(value, dict):
            die(f"dispatch_modes must be an object of session ids, each one of {', '.join(DISPATCH_MODES)}")
        for key, mode in value.items():
            check_value(f"dispatch_modes.{key}", mode, DISPATCH_MODES)


def take_reconcile(commands: list[list[str]]) -> tuple[list[list[str]], bool]:
    """Take `--reconcile` out of each command of the call.

    The flag applies to the whole call. Exit 2 when a command of the call is
    not one of the four that take it.
    """
    if not any("--reconcile" in command[1:] for command in commands):
        return commands, False
    commands = [command[:1] + [item for item in command[1:] if item != "--reconcile"] for command in commands]
    for command in commands:
        kind, rest = command[0], command[1:]
        if not ((kind == "run" and rest[:1] == ["state"])
                or (kind == "run" and rest[:2] == ["set", "run_state"])
                or (kind in ("deliverable", "package") and len(rest) >= 2 and rest[1] == "state")):
            die(f"--reconcile goes with {RECONCILE_COMMANDS} only")
    return commands, True


def json_object(command: str, text: str) -> dict:
    value = parse_json(text)
    if not isinstance(value, dict):
        die(f"{command} takes a JSON object: got {json.dumps(value)}")
    return value


def usage(words: list[str] | None = None) -> None:
    """Exit 2 with one line: no form has these words."""
    what = f"no command {' '.join(words)}" if words else "not a command"
    die(f"{what}: crew-record.py --help prints every form")


# The flags that take a value, and the flags that take none. A flag has the
# same kind in every form.
VALUED = ("--path", "--pr-url", "--if", "--review-head", "--head", "--answer", "--citation", "--confidence",
          "--line", "--kind", "--ref", "--reply-to", "--opened-at", "--detail", "--below")
BOOLEANS = ("--published", "--pending", "--gated", "--reconcile")
# The flags that a form may give more than once.
REPEATABLE = ("--if", "--line")


def form_of(kind: str, words: list[str]):
    """The form of a command from its words: (name, usage, flags). None for no form."""
    first = words[0] if words else None
    second = words[1] if len(words) > 1 else None
    if kind == "init":
        return "init", "<goal> <goal-slug> <session-id> [--path change|investigation]", ("--path",)
    if kind == "session-id":
        return "session-id", "<id>", ()
    if kind in ("deliverable", "package"):
        if first == "add":
            return f"{kind} add", "<json-object>", ()
        if second == "state":
            flags = ("--pr-url", "--reconcile") if kind == "deliverable" else ("--reconcile",)
            return f"{kind} <id> state", "<state>" + (" [--pr-url <url>]" if kind == "deliverable" else ""), flags
        if second == "set":
            return f"{kind} <id> set", "<field> <json>", ()
        return None
    if kind == "run":
        if first == "state":
            return "run state", "<state>", ("--reconcile",)
        if first in ("set", "append"):
            return (f"run {first}", "<dotted.field> <json> [--if <dotted.field>=<json>]...",
                    ("--if", "--reconcile") if first == "set" else ("--if",))
        if first == "delete":
            return "run delete", "<dotted.field>", ()
        if first == "remove":
            return "run remove", "<dotted.field> <json>", ()
        return None
    if kind == "escalation":
        if first == "add":
            return "escalation add", "<trigger> <question>", ()
        if first == "answer":
            return "escalation answer", "<index> <answer>", ()
        if second == "set":
            return "escalation <index> set", "<field> <json>", ()
        return None
    if kind == "integrate":
        return "integrate", "<package-id> [--review-head <sha>] [--published]", ("--review-head", "--published")
    if kind == "deliver":
        return ("deliver", "<deliverable-id> <deliverable-state> [--pr-url <url>] [--review-head <sha>]",
                ("--pr-url", "--review-head"))
    if kind == "arm-review":
        return "arm-review", "--head <sha>", ("--head",)
    if kind == "decision":
        return ("decision", '<route> "<title>" --answer|--pending ... [--line "<Key>: <text>"]...',
                ("--answer", "--citation", "--confidence", "--line", "--pending"))
    if kind == "round":
        if first == "open":
            return ("round open", '<round-id> --kind <kind> --ref "<ref>" --reply-to "<where>" [--gated] '
                    "[--opened-at <time>]", ("--kind", "--ref", "--reply-to", "--opened-at", "--gated"))
        if first in ("drop", "go-ahead", "replied"):
            return f"round {first}", "<round-id>", ()
        return None
    if kind == "ship":
        return "ship", "", ()
    if kind == "step":
        return "step", '<name> [--detail "<one line>"]', ("--detail",)
    if kind == "slice":
        if first == "add":
            return "slice add", "<json-object> [--below <slice-id>]", ("--below",)
        if first == "reconcile":
            return "slice reconcile", "", ()
        return None
    return None


# The count of words that each form takes, the verb words included.
COUNTS = {
    "init": 3, "session-id": 1, "deliverable add": 2, "deliverable <id> state": 3, "deliverable <id> set": 4,
    "package add": 2, "package <id> state": 3, "package <id> set": 4, "run state": 2, "run set": 3,
    "run append": 3, "run delete": 2, "run remove": 3, "escalation add": 3, "escalation answer": 3,
    "escalation <index> set": 4, "integrate": 1, "deliver": 2, "arm-review": 0, "decision": 2,
    "round open": 2, "round drop": 2, "round go-ahead": 2, "round replied": 2, "ship": 0, "step": 1,
    "slice add": 2, "slice reconcile": 1,
}


def shape(command: list[str]) -> list[str]:
    """Check the shape of one command, and return it with its words first.

    Every word that starts with `--` is a flag. A flag this form does not
    take, a flag with no value, a flag given twice that is not `--if` or
    `--line`, and a count of words that is not the form's count each exit 2
    with one line that names the word. So no argument is dropped in silence.
    The return value is the kind, the words in their order, then each flag
    with its value, so a flag before a word reads as one after it.
    """
    kind, rest = command[0], command[1:]
    words, flags = [], []
    i = 0
    while i < len(rest):
        item = rest[i]
        if not item.startswith("--"):
            words.append(item)
            i += 1
            continue
        if item in VALUED:
            value = rest[i + 1] if i + 1 < len(rest) else None
            if value in VALUED or value in BOOLEANS:
                value = None
            flags.append((item, value))
            i += 1 if value is None else 2
        else:
            flags.append((item, None))
            i += 1
    form = form_of(kind, words)
    if form is None:
        usage([kind] + words[:2])
    name, form_usage, allowed = form
    seen = set()
    for item, value in flags:
        # `--reconcile` goes with the whole call: `take_reconcile` checks it.
        if item not in allowed and item != "--reconcile":
            die(f"{name} does not take {item}: it takes {name} {form_usage}".rstrip())
        if item in VALUED and value is None:
            die(f"{item} needs a value")
        if item in seen and item not in REPEATABLE:
            die(f"{name} takes {item} once")
        seen.add(item)
    count = COUNTS[name]
    if len(words) > count:
        die(f"{name} does not take {' '.join(words[count:])}: it takes {name} {form_usage}".rstrip())
    if len(words) < count:
        die(f"{name} needs more words: it takes {name} {form_usage}".rstrip())
    out = [kind] + words
    for item, value in flags:
        out += [item] if value is None else [item, value]
    return out


def arg(rest: list[str], i: int) -> str:
    if i >= len(rest):
        usage()
    return rest[i]


def flag(rest: list[str], name: str):
    if name not in rest:
        return None
    i = rest.index(name)
    if i + 1 >= len(rest):
        die(f"{name} needs a value")
    return rest[i + 1]


def set_dotted(target: dict, dotted: str, value) -> None:
    keys = dotted.split(".")
    for depth, key in enumerate(keys[:-1]):
        if target.get(key) is None:
            target[key] = {}
        target = target[key]
        # A path through a string, a list or a number cannot be walked, and
        # assigning into it raises where every other error here exits with a
        # message.
        if not isinstance(target, dict):
            sys.exit(f"{'.'.join(keys[:depth + 1])} is not an object")
    target[keys[-1]] = value


def parse_json(text: str):
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        die(f"not JSON: {text} ({error.msg})")


def walk(target: dict, dotted: str):
    """Return the value at a dotted path, or exit 2 when no level holds it."""
    for key in dotted.split("."):
        if not isinstance(target, dict) or key not in target:
            die(f"no field {dotted}")
        target = target[key]
    return target


def append_dotted(run: dict, dotted: str, value) -> None:
    keys = dotted.split(".")
    parent = run if len(keys) == 1 else walk(run, ".".join(keys[:-1]))
    if not isinstance(parent, dict):
        die(f"{'.'.join(keys[:-1])} is not an object")
    if parent.get(keys[-1]) is None:
        parent[keys[-1]] = []
    if not isinstance(parent[keys[-1]], list):
        die(f"{dotted} is not a list")
    parent[keys[-1]].append(value)


def delete_dotted(run: dict, dotted: str) -> None:
    keys = dotted.split(".")
    parent = run if len(keys) == 1 else walk(run, ".".join(keys[:-1]))
    if not isinstance(parent, dict):
        die(f"{'.'.join(keys[:-1])} is not an object")
    if keys[-1] not in parent:
        die(f"no field {dotted}")
    del parent[keys[-1]]


def remove_dotted(run: dict, dotted: str, value) -> None:
    items = walk(run, dotted)
    if not isinstance(items, list):
        die(f"{dotted} is not a list")
    # Python equality treats 1, 1.0 and True as equal, but JSON does not, so
    # the match checks the type as well.
    for i, item in enumerate(items):
        if json.dumps(item, sort_keys=True) == json.dumps(value, sort_keys=True):
            del items[i]
            return
    die(f"{dotted} has no value {json.dumps(value)}")


# The exit code of a `--if` that does not hold. No other failure uses it.
NO_MATCH = 3


def take_conditions(rest: list[str]) -> tuple[list[str], list[tuple[str, object]]]:
    """Split the `--if <dotted.field>=<json>` pairs from the other arguments."""
    others, conditions = [], []
    i = 0
    while i < len(rest):
        if rest[i] != "--if":
            others.append(rest[i])
            i += 1
            continue
        if i + 1 >= len(rest):
            die("--if needs a value")
        field, sep, text = rest[i + 1].partition("=")
        if not sep or not field:
            die(f"--if {rest[i + 1]} is not <dotted.field>=<json>")
        conditions.append((field, parse_json(text)))
        i += 2
    return others, conditions


def check_conditions(run: dict, conditions: list[tuple[str, object]]) -> None:
    """Exit NO_MATCH and write nothing unless every field equals its value.

    The match checks the JSON type too, as `run remove` does. A path that does
    not reach a field is no match.
    """
    for field, value in conditions:
        target = run
        found = True
        for key in field.split("."):
            if not isinstance(target, dict) or key not in target:
                found = False
                break
            target = target[key]
        if not found or json.dumps(target, sort_keys=True) != json.dumps(value, sort_keys=True):
            print(f"--if {field}={json.dumps(value)} does not hold: nothing written", file=sys.stderr)
            sys.exit(NO_MATCH)


def arm_review(run: dict, head: str | None) -> None:
    """Record the head a review round is owed on.

    Only a review run (`run.kind` is `"review"`) owes a review, and it arms
    every head: `deliver --review-head` folds the arming into the hand-over
    write, `integrate --review-head` into a follow-up package's own
    integration write, and `arm-review --head` does it on its own, for
    recovery and supersession (`skeptical-review.md`). A goal run owes no
    review, so a head on any other run exits 2. A record of an older goal run
    may hold `review_pending` or `unreviewed_heads`: this script leaves both
    as they are and reads neither. A head equal to the `skipped_head` of
    round `review_rounds` arms nothing: the principal skipped that review
    (`review-runner.md`'s "When the reviewer cannot run").
    """
    if not head:
        return
    if run.get("kind") != "review":
        die("only a review run arms a review: this run is not a review run")
    rounds = run.get("review_rounds")
    rounds = rounds if isinstance(rounds, int) and not isinstance(rounds, bool) else 0
    last = (run.get("review_reviewers") or {}).get(str(rounds)) if isinstance(run.get("review_reviewers"), dict) else None
    if isinstance(last, dict) and last.get("skipped_by") and last.get("skipped_head") == head:
        # The principal skipped the review of this head. The skip settles it,
        # as a report would (`skeptical-review.md`'s "The last settled head").
        print(f"no review armed: the principal skipped the review of {head} in round {rounds}")
        return
    run["review_pending"] = {"head": head, "round": rounds + 1}


def take_path(rest: list[str]) -> tuple[list[str], str | None]:
    """Split `--path <value>` from the other `init` arguments.

    Exit 2 when the flag has no value or a value outside `PATHS`.
    """
    if "--path" not in rest:
        return rest, None
    i = rest.index("--path")
    if i + 1 >= len(rest) or rest[i + 1] not in PATHS:
        die(f"--path takes {' or '.join(PATHS)}")
    return rest[:i] + rest[i + 2:], rest[i + 1]


STAMPS = {"delivered": "delivered_at", "complete": "completed_at"}


def stamp_on_transition(run: dict, before: str | None) -> None:
    """Stamp `delivered_at` or `completed_at` when `run_state` becomes
    `delivered` or `complete`.

    `before` is the state before this write, so a write that leaves
    `run_state` where it was never moves a stamp. `delivered_at` is stamped
    once, on the first entry into `delivered`: a run that goes
    `delivered → blocked → delivered`, or through `interrupted` and back,
    keeps the stamp it already has, so the delivered window is measured from
    the hand-over. A run that goes `delivered → complete` keeps it too.
    """
    after = run.get("run_state")
    if after == before or after not in STAMPS:
        return
    if after == "delivered":
        # A key that is absent or `null` is a run that has not delivered yet.
        if run.get("delivered_at") is None:
            run["delivered_at"] = now()
    else:
        run[STAMPS[after]] = now()


ROUTES = ("precedent", "council", "preference")
CONFIDENCES = ("high", "medium", "low")
ROUND_KINDS = ("ci", "pr-comments", "principal", "skeptical")
LINE_KEY = re.compile(r"^([A-Z][A-Za-z]*(?: [A-Za-z]+)?):\s?(.*)$", re.S)
# These keys have their own flag or the clock, so `--line` may not carry them.
OWN_KEYS = ("Route", "Answer", "Citation", "Confidence", "Timestamp", "Updated")
# Keys with a fixed place in an entry. Every other key is an extra line.
FIXED_KEYS = OWN_KEYS + ("Prior", "Positions", "Losing")


def one_line(name: str, value: str) -> str:
    """A decision value is one line: a newline would break the entry."""
    if "\n" in value or "\r" in value:
        die(f"{name} must be one line")
    return value


def all_flags(rest: list[str], name: str) -> list[str]:
    """Every value of a repeatable flag, in the order given."""
    values = []
    for i, item in enumerate(rest):
        if item == name:
            if i + 1 >= len(rest):
                die(f"{name} needs a value")
            values.append(rest[i + 1])
    return values


def parse_lines(texts: list[str]) -> list[tuple[str, str]]:
    pairs = []
    for text in texts:
        one_line("--line", text)
        found = LINE_KEY.match(text)
        if not found or found.group(1) in OWN_KEYS:
            die(f'--line wants "<Key>: <text>" with a key other than {", ".join(OWN_KEYS)}: {text}')
        pairs.append((found.group(1), found.group(2)))
    return pairs


def parse_entry(block: list[str]) -> list[tuple[str, str]]:
    """Split an entry's lines (after the heading) into `(key, text)` pairs.

    A line that opens no key continues the one before it.
    """
    pairs = []
    for line in block:
        found = LINE_KEY.match(line)
        if found:
            pairs.append((found.group(1), found.group(2)))
        elif pairs:
            pairs[-1] = (pairs[-1][0], pairs[-1][1] + "\n" + line)
    return pairs


def render_entry(title: str, route: str, answer: str, citation: str | None, confidence: str,
                 lines: list[tuple[str, str]], timestamp: str | None = None,
                 updated: bool = False) -> list[str]:
    """One entry's lines in the fixed order, ending in `Timestamp:`.

    A new entry takes the clock for `Timestamp:`. An update passes the entry's
    own `timestamp` and `updated=True`, which adds `Updated:` from the clock
    as the last line.
    """
    def pick(key: str) -> list[tuple[str, str]]:
        return [(k, v) for k, v in lines if k == key]

    out = [("Route", route)] + pick("Prior") + pick("Positions") + [("Answer", answer)]
    if citation is not None:
        out.append(("Citation", citation))
    out += pick("Losing") + [("Confidence", confidence)]
    out += [(k, v) for k, v in lines if k not in FIXED_KEYS]
    out.append(("Timestamp", timestamp or now()))
    if updated:
        out.append(("Updated", now()))
    return [f"## {title}"] + "\n".join(f"{k}: {v}" for k, v in out).split("\n")


def decision(rest: list[str], existing_lines) -> list[str]:
    """Write or complete one `decisions.md` entry. The usage block says how.

    `existing_lines()` checks that the record exists and returns the file's
    lines as this call holds them, so an entry that an earlier command of the
    same call wrote is there. Return the new lines. The caller writes them
    after every command of the call passed.
    """
    route, title = arg(rest, 0), arg(rest, 1)
    one_line("the title", title)
    updating = route == "update"
    if not updating and route not in ROUTES:
        die(f"route must be one of {', '.join(ROUTES)}, got {route}")
    if "--pending" in rest:
        if updating:
            die("--pending writes a new entry: decision update takes --answer, --citation and --confidence")
        for name in ("--answer", "--citation", "--confidence"):
            if name in rest:
                die(f"--pending conflicts with {name}: a pending entry has no answer")
    lines = parse_lines(all_flags(rest, "--line"))
    existing = existing_lines()
    start = end = 0
    timestamp = None
    if updating:
        starts = [i for i, line in enumerate(existing) if line == f"## {title}"]
        if not starts:
            die(f"no decision entry titled {title}")
        start = starts[-1]
        end = next((i for i in range(start + 1, len(existing)) if existing[i].startswith("## ")), len(existing))
        # The blank line between entries is not part of this entry.
        while end > start + 1 and existing[end - 1] == "":
            end -= 1
        old = parse_entry(existing[start + 1:end])
        route = next((v for k, v in old if k == "Route"), "")
        # The entry keeps the Timestamp: its write gave it. A line that
        # continues the value (`Written by hand`) is not part of it.
        timestamp = next((v.split("\n")[0] for k, v in old if k == "Timestamp"), None)
        # Lines the entry already holds stay, unless this call gives the same key.
        given = {k for k, _ in lines}
        lines = [(k, v) for k, v in old if k not in OWN_KEYS and k not in given] + lines
    if "--pending" in rest:
        entry = render_entry(title, route, "pending", None, "pending", lines)
    else:
        values = {name: flag(rest, f"--{name}") for name in ("answer", "citation", "confidence")}
        for name, value in values.items():
            if not value:
                die(f"decision needs --{name}")
            if name != "confidence":
                one_line(f"--{name}", value)
        if values["confidence"] not in CONFIDENCES:
            die(f"--confidence must be one of {', '.join(CONFIDENCES)}, got {values['confidence']}")
        entry = render_entry(title, route, values["answer"], values["citation"], values["confidence"], lines,
                              timestamp, updating)
    if updating:
        tail = existing[end:]
        if tail and tail[0].startswith("## "):
            tail = [""] + tail
        return existing[:start] + entry + tail
    return existing + ([""] if existing else []) + entry


def check_package(what: str, entry) -> None:
    """The checks of `package add`, on a package that a slice carries."""
    if not isinstance(entry, dict):
        die(f"{what} takes a JSON object as its package: got {json.dumps(entry)}")
    if "id" not in entry:
        die(f"{what}: the package needs an id")
    check_keys(f"{what}: a package", entry, PACKAGE_FIELDS)
    if "band" in entry:
        check_band(entry["band"])


def slice_add(state: dict, run: dict, rest: list[str]) -> None:
    """`slice add <json> [--below <slice-id>]`: one entry of the slice list, checked."""
    below = None
    if "--below" in rest:
        at = rest.index("--below")
        if at + 1 >= len(rest):
            die("--below needs a slice id")
        below = rest[at + 1]
        rest = rest[:at] + rest[at + 2:]
    if len(rest) != 2:
        die("usage: slice add <json-object> [--below <slice-id>]")
    entry = json_object("slice add", rest[1])
    for key in SLICE_KEYS:
        if key not in entry:
            die(f"slice add needs the field {key}: a slice holds {', '.join(SLICE_KEYS)}")
    check_keys("a slice", entry, SLICE_KEYS + SLICE_OPTIONAL)
    if "land_together" in entry and not isinstance(entry["land_together"], bool):
        die(f"slice add: land_together must be a boolean, true or false: got {json.dumps(entry['land_together'])}")
    slices = run.get("slices")
    if slices is None:
        slices = []
    if not isinstance(slices, list):
        die("run.slices is not a list: the slice list cannot take an entry")
    held = [s.get("id") for s in slices if isinstance(s, dict)]
    sid = entry["id"]
    if not isinstance(sid, str) or not sid or "/" in sid or ".." in sid or any(c.isspace() for c in sid):
        die(f"slice add: id must be a non-empty name with no /, no .. and no space: got {json.dumps(sid)}")
    if sid in held:
        die(f"slice add: id {sid} is refused: the list holds it already ({', '.join(held)})")
    want = f"{state.get('goal_slug')}-{sid}"
    if entry["record"] != want:
        die(f"slice add: record must be {want}, the goal slug and the id: got {json.dumps(entry['record'])}")
    reason = entry["reason"]
    if not isinstance(reason, str) or not reason.strip() or "\n" in reason or "\r" in reason:
        die("slice add: reason must be one non-empty line")
    under = entry["stacks_on"]
    if under is not None:
        if under not in held:
            die(f"slice add: stacks_on {json.dumps(under)} names no earlier slice: the list holds "
                f"{', '.join(held) or 'none'}")
        uppers = [s.get("id") for s in slices if isinstance(s, dict) and s.get("stacks_on") == under]
        if uppers:
            die(f"slice add: stacks_on {under} is refused: slice {uppers[0]} already stacks on {under}, "
                f"and a stack is one line")
    check_package("slice add", entry["package"])
    if below is None:
        slices.append(entry)
    else:
        if below not in held:
            die(f"slice add --below {below} names no slice: the list holds {', '.join(held) or 'none'}")
        target = slices[held.index(below)]
        if target.get("stacks_on") is not None:
            die(f"slice add --below {below} is refused: {below} stacks on {target['stacks_on']}, and a "
                f"refactor slice goes at the bottom of a stack")
        if under is not None:
            die(f"slice add --below needs stacks_on null: got {json.dumps(under)}")
        target["stacks_on"] = sid
        slices.insert(held.index(below), entry)
    run["slices"] = slices


def slice_reconcile(record: Path, run: dict) -> str:
    """`slice reconcile`: the goal goes `delivered` once every slice record handed over."""
    slices = run.get("slices")
    if not isinstance(slices, list) or not slices:
        die("slice reconcile needs a goal record: this record has no run.slices")
    done = 0
    for entry in slices:
        path = record.parent / str(entry.get("record")) / "state.json"
        try:
            other = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        dls = [d for d in other.get("deliverables") or [] if isinstance(d, dict)]
        if dls and all(d.get("state") in HANDED_OVER for d in dls):
            done += 1
    if done < len(slices):
        return f"{done} of {len(slices)} slices handed over"
    before = run.get("run_state")
    check_move("run_state", before or "active", "delivered", run_next(run), False)
    run["run_state"] = "delivered"
    stamp_on_transition(run, before)
    return "delivered"


def step_cmd(run: dict, rest: list[str]) -> None:
    """Append one entry to `run.steps`: `{step, at, detail}`, `at` from the clock."""
    name = arg(rest, 0)
    if name not in STEP_NAMES:
        die(f"step must be one of {', '.join(STEP_NAMES)}: got {name}")
    extra = rest[1:]
    detail = None
    if extra:
        if extra[0] != "--detail" or len(extra) > 2:
            other = extra[0] if extra[0] != "--detail" else extra[2]
            die(f'step takes one flag, --detail "<one line>": got {other}')
        if len(extra) < 2:
            die("--detail needs a value")
        detail = one_line("--detail", extra[1])
    if name == "plan" and detail not in PLAN_SHAPES:
        die(f"step plan needs --detail {' or '.join(PLAN_SHAPES)}: got {detail}")
    steps = run.get("steps")
    if steps is None:
        steps = run["steps"] = []
    if not isinstance(steps, list):
        die("run.steps is not a list: the step log cannot take an entry")
    steps.append({"step": name, "at": now(), "detail": detail})


def round_cmd(run: dict, rest: list[str]) -> None:
    """The `round` forms. The clock writes every stamp."""
    verb, round_id = arg(rest, 0), arg(rest, 1)
    rounds = run.get("rounds")
    if not isinstance(rounds, dict):
        rounds = {}
        run["rounds"] = rounds
    if verb == "open":
        if round_id in rounds:
            die(f"round {round_id} exists")
        kind = flag(rest, "--kind")
        if kind not in ROUND_KINDS:
            die(f"--kind must be one of {', '.join(ROUND_KINDS)}, got {kind}")
        ref, reply_to = flag(rest, "--ref"), flag(rest, "--reply-to")
        if ref is None or reply_to is None:
            die("round open needs --ref and --reply-to")
        opened_at = flag(rest, "--opened-at")
        if opened_at is not None:
            try:
                datetime.datetime.strptime(opened_at, "%Y-%m-%dT%H:%M:%SZ")
            except ValueError:
                die(f"--opened-at must be YYYY-MM-DDTHH:MM:SSZ, got {opened_at}")
            if opened_at > now():
                die(f"--opened-at is later than the clock: {opened_at}")
        entry = {
            "source": {"kind": kind, "ref": ref},
            "reply_to": reply_to,
            "opened_at": opened_at or now(),
            "replied_at": None,
        }
        if "--gated" in rest:
            entry["go_ahead_at"] = None
        rounds[round_id] = entry
        return
    if verb not in ("drop", "go-ahead", "replied"):
        usage()
    if round_id not in rounds:
        die(f"no round {round_id}")
    entry = rounds[round_id]
    if verb == "drop":
        del rounds[round_id]
    elif verb == "go-ahead":
        entry["go_ahead_at"] = now()
    else:
        if "go_ahead_at" in entry and entry["go_ahead_at"] is None:
            die(f"round {round_id} is gated and has no go-ahead")
        entry["replied_at"] = now()


class Call:
    """What one call holds in memory: the state, the lines of `decisions.md`,
    and which of the two files a command changed. Nothing reaches disk until
    every command of the call passed.
    """

    def __init__(self, record: Path):
        self.record = record
        self.state_path = record / "state.json"
        self.state = None
        self.state_changed = False
        self.decision_lines = None

    def load(self) -> dict:
        """The state, read once. A missing state.json fails as it always did."""
        if self.state is None:
            self.state = json.loads(self.state_path.read_text(encoding="utf-8"))
        self.state_changed = True
        return self.state

    def existing_decisions(self) -> list[str]:
        """The lines of `decisions.md` as this call holds them, read once.

        A decision lands in a record that exists: a mistyped path must not
        create a directory. An `init` earlier in the call counts as a record.
        """
        if self.state is None and not self.state_path.is_file():
            die(f"no record at {self.record}: state.json is missing")
        if self.decision_lines is None:
            path = self.record / "decisions.md"
            self.decision_lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
        return self.decision_lines

    def write(self) -> None:
        """Write decisions.md, then state.json, each in one atomic replace.

        A crash between the two replaces leaves a decision entry with no step
        entry, never a step entry with no decision entry.
        """
        if self.decision_lines is not None:
            path = self.record / "decisions.md"
            tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
            tmp.write_text("\n".join(self.decision_lines) + "\n", encoding="utf-8")
            os.replace(tmp, path)
        if self.state_changed:
            write_json(self.state_path, self.state)


def init_state(rest: list[str]) -> dict:
    """The state that `init` creates. `--path` adds `run.path` and the first step entry."""
    rest, path = take_path(rest)
    created = now()
    state = {
        "goal": arg(rest, 0),
        "goal_slug": arg(rest, 1),
        "deliverables": [],
        "run": {
            "run_state": "active",
            "session_ids": [arg(rest, 2)],
            "created_at": created,
            "spend": {},
            "escalations": [],
        },
        "packages": [],
    }
    if path is not None:
        state["run"]["path"] = path
        state["run"]["steps"] = [{"step": "path", "at": created, "detail": path}]
    return state


def apply(call: Call, kind: str, rest: list[str], reconcile: bool) -> str:
    """Apply one command to the call's memory. Return the line it prints."""
    if kind == "init":
        call.state = init_state(rest)
        call.state_changed = True
        return "ok"

    if kind == "decision":
        call.decision_lines = decision(rest, call.existing_decisions)
        return "ok"

    if "--below" in rest and not (kind == "slice" and rest[:1] == ["add"]):
        die("--below goes with slice add only")

    state = call.load()
    run = state.setdefault("run", {})

    if kind == "session-id":
        ids = run.setdefault("session_ids", [])
        if arg(rest, 0) not in ids:
            ids.append(rest[0])
    elif kind == "deliverable":
        if arg(rest, 0) == "add":
            entry = json_object("deliverable add", arg(rest, 1))
            check_keys("a deliverable", entry, DELIVERABLE_FIELDS)
            entry.setdefault("state", "pending")
            check_value("deliverable state", entry["state"], DELIVERABLE_STATES)
            entry.setdefault("state_changed_at", now())
            state.setdefault("deliverables", []).append(entry)
        else:
            dl = find(state.get("deliverables", []), rest[0], "deliverable")
            if arg(rest, 1) == "state":
                new = arg(rest, 2)
                check_value("deliverable state", new, DELIVERABLE_STATES)
                check_move(f"deliverable {rest[0]}", dl.get("state") or "pending", new, DELIVERABLE_NEXT, reconcile)
                dl["state"] = new
                dl["state_changed_at"] = now()
                url = flag(rest, "--pr-url")
                if url:
                    dl["pr_url"] = url
            elif arg(rest, 1) == "set":
                if arg(rest, 2) == "state":
                    die("deliverable <id> set state is refused: use deliverable <id> state")
                check_keys("a deliverable", [rest[2]], DELIVERABLE_FIELDS)
                dl[rest[2]] = parse_json(arg(rest, 3))
            else:
                usage()
    elif kind == "package":
        if arg(rest, 0) == "add":
            entry = json_object("package add", arg(rest, 1))
            if "id" not in entry:
                die("package add needs an id")
            check_keys("a package", entry, PACKAGE_FIELDS)
            if "band" in entry:
                check_band(entry["band"])
            if "red_checks" in entry:
                check_red_checks(entry["red_checks"])
            entry.setdefault("state", "pending")
            check_value("package state", entry["state"], PACKAGE_STATES)
            for key, value in (("fix_rounds_used", 0), ("nudges_used", 0), ("ic_name", None), ("base", None),
                               ("plan_path", f"plans/{entry['id']}.md"),
                               ("report_path", f"reports/{entry['id']}.md")):
                entry.setdefault(key, value)
            entry.setdefault("state_changed_at", now())
            state.setdefault("packages", []).append(entry)
        else:
            pkg = find(state.get("packages", []), rest[0], "package")
            if arg(rest, 1) == "state":
                new = arg(rest, 2)
                check_value("package state", new, PACKAGE_STATES)
                check_move(f"package {rest[0]}", pkg.get("state") or "pending", new, PACKAGE_NEXT, reconcile)
                pkg["state"] = new
                pkg["state_changed_at"] = now()
            elif rest[1] == "set":
                if arg(rest, 2) == "state":
                    die("package <id> set state is refused: use package <id> state")
                check_keys("a package", [rest[2]], PACKAGE_FIELDS)
                value = parse_json(arg(rest, 3))
                if rest[2] == "band":
                    check_band(value)
                if rest[2] == "red_checks":
                    check_red_checks(value)
                pkg[rest[2]] = value
            else:
                usage()
    elif kind == "run":
        before = run.get("run_state")
        rest, conditions = take_conditions(rest)
        verb = arg(rest, 0)
        if verb in ("set", "append", "delete", "remove"):
            check_run_path(verb, arg(rest, 1))
        if conditions:
            if verb not in ("set", "append"):
                die("--if goes with run set and run append only")
            check_conditions(run, conditions)
        if verb == "state":
            new = arg(rest, 1)
            check_value("run_state", new, RUN_STATES)
            check_move("run_state", before or "active", new, run_next(run), reconcile)
            run["run_state"] = new
            stamp_on_transition(run, before)
        elif verb == "set":
            set_dotted(run, rest[1], parse_json(arg(rest, 2)))
            check_run_field(run, rest[1].split(".")[0], before, reconcile)
            stamp_on_transition(run, before)
        elif verb == "append":
            append_dotted(run, rest[1], parse_json(arg(rest, 2)))
            check_run_field(run, rest[1].split(".")[0], before, reconcile)
        elif verb == "delete":
            delete_dotted(run, rest[1])
            check_run_field(run, rest[1].split(".")[0], before, reconcile)
        elif verb == "remove":
            remove_dotted(run, rest[1], parse_json(arg(rest, 2)))
            check_run_field(run, rest[1].split(".")[0], before, reconcile)
        else:
            usage()
    elif kind == "escalation":
        asks = run.setdefault("escalations", [])
        if arg(rest, 0) == "add":
            asks.append({
                "trigger": arg(rest, 1),
                "question": arg(rest, 2),
                "asked_at": now(),
                "answer": None,
            })
            return str(len(asks) - 1)
        elif rest[0] == "answer":
            index = int(arg(rest, 1))
            if index < 0 or index >= len(asks):
                sys.exit(f"no escalation at index {index}")
            asks[index]["answer"] = arg(rest, 2)
        elif arg(rest, 1) == "set":
            try:
                index = int(rest[0])
            except ValueError:
                sys.exit(f"escalation index is not an integer: {rest[0]}")
            if index < 0 or index >= len(asks):
                sys.exit(f"no escalation at index {index}")
            check_keys("an escalation", [arg(rest, 2)], ESCALATION_FIELDS)
            asks[index][rest[2]] = parse_json(arg(rest, 3))
        else:
            usage()
    elif kind == "integrate":
        pkg = find(state.get("packages", []), arg(rest, 0), "package")
        check_move(f"package {rest[0]}", pkg.get("state") or "pending", "integrated", PACKAGE_NEXT, False)
        pkg["state"] = "integrated"
        pkg["state_changed_at"] = now()
        # A branch with no remote is published by the commit itself, so the
        # integration stamps it and no push is ever owed (`record-format.md`).
        if "--published" in rest:
            pkg["pushed_at"] = now()
        arm_review(run, flag(rest, "--review-head"))
    elif kind == "deliver":
        dl = find(state.get("deliverables", []), arg(rest, 0), "deliverable")
        new = arg(rest, 1)
        check_value("deliverable state", new, DELIVERABLE_STATES)
        check_move(f"deliverable {rest[0]}", dl.get("state") or "pending", new, DELIVERABLE_NEXT, False)
        before = run.get("run_state")
        check_move("run_state", before or "active", "delivered", run_next(run), False)
        dl["state"] = new
        dl["state_changed_at"] = now()
        url = flag(rest, "--pr-url")
        if url:
            dl["pr_url"] = url
        arm_review(run, flag(rest, "--review-head"))
        run["run_state"] = "delivered"
        stamp_on_transition(run, before)
    elif kind == "arm-review":
        head = flag(rest, "--head")
        if not head:
            usage()
        arm_review(run, head)
    elif kind == "round":
        round_cmd(run, rest)
    elif kind == "step":
        step_cmd(run, rest)
    elif kind == "slice":
        if arg(rest, 0) == "add":
            slice_add(state, run, rest)
        elif rest[0] == "reconcile" and len(rest) == 1:
            return slice_reconcile(call.record, run)
        else:
            usage()
    elif kind == "ship":
        before = run.get("run_state")
        check_move("run_state", before or "active", "complete", run_next(run), False)
        run["run_state"] = "complete"
        stamp_on_transition(run, before)
    else:
        usage()
    return "ok"


def main_locked(record: Path, commands: list[list[str]], reconcile: bool) -> None:
    """Apply each command in order to one load of the record, then write.

    Every check of every command runs before the first byte is written, so a
    refusal (exit 2), an `--if` that does not hold (exit 3) or any other exit
    writes nothing. decisions.md is written first, then state.json. Each
    command's line prints after both writes.
    """
    call = Call(record)
    lines = [apply(call, command[0], command[1:], reconcile) for command in commands]
    call.write()
    for line in lines:
        print(line)


# The word that joins the commands of one call.
THEN = "--then"


def split_commands(rest: list[str]) -> list[list[str]]:
    """Split the arguments at each `--then` into commands.

    Exit 2 on an empty command, and on `init` in any place but the first.
    """
    commands, current = [], []
    for item in rest + [THEN]:
        if item != THEN:
            current.append(item)
            continue
        if not current:
            die(f"{THEN} needs a command before it and after it")
        commands.append(current)
        current = []
    for command in commands[1:]:
        if command[0] == "init":
            die(f"init goes first only: it cannot follow {THEN}")
    return commands


def main(argv: list[str]) -> None:
    """Run the commands of one call under one exclusive lock per record.

    Two writers that read the same state.json would each write back their own
    copy, and the second replace would erase the first one's change. The lock
    covers the whole read, change and write, so a call waits for the one before
    it.
    """
    if argv and argv[0] in ("--help", "-h"):
        print(__doc__)
        sys.exit(0)
    if len(argv) < 2:
        usage()
    record = Path(argv[0])
    commands = split_commands(argv[1:])
    # A bad shape exits 2 before `init` makes a directory.
    commands = [shape(command) for command in commands]
    # A misplaced --reconcile exits 2 before `init` makes a directory.
    commands, reconcile = take_reconcile(commands)
    if commands[0][0] == "init":
        # A bad --path exits 2 before the directory exists.
        take_path(commands[0][1:])
        record.mkdir(parents=True, exist_ok=True)
    if record.is_dir():
        with (record / "state.json.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            main_locked(record, commands, reconcile)
    else:
        main_locked(record, commands, reconcile)


if __name__ == "__main__":
    main(sys.argv[1:])
