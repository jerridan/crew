#!/usr/bin/env python3
"""Read every crew record under the record root and print what the runs cost.

usage: crew-stats.py [--record-root <dir>] [--repo <slug>=<checkout>] [--json]

The record root is `--record-root`, or `$CREW_RECORD_ROOT`, or `~/.claude/crew/`
(`record-format.md`). One directory with a `state.json` is one run.

Prints cost per package by band, fix rounds by band, the red commit checks that ran and the ones that
passed where they should have failed (from `red_checks` of each package), councils and their spend, escalations, compactions, review
counts, the finding labels the reviewers proposed per review kind, the review
catch rate, the steps that older records skipped by rule, a `kind` column
(`review` for a run of `/crew:review`, `goal` otherwise), the untouched-draft
rate, the reviewer of each skeptical round of a review run with the source of
its setting ("Skeptical reviewers", from `run.review_reviewers`), the review
steps that the principal of an older record replaced with a runner of their
own, and the goal checks: how many ran, how many found a goal miss, how many
blocking findings those reports held, and how many were accepted.
The untouched-draft rate is the share of the answered go-ahead drafts that the
principal approved as they stood: over the escalations that carry `draft`, the
count with `draft_changed: false` divided by the count with `draft_changed` not
`null`, as a whole percentage, or `-` when no draft was answered. It prints per
run and in the totals, and `--json` carries it under `untouched_draft_rate`.
An escalation answered `"Gate: off"`, `"auto: findings answered"` or
`"auto: no findings"` is no ask the principal saw. The script leaves all three
out of the `escalations` count, and `read_drafts` skips them because the skill
writes their `draft_changed` as `null`. The last two are a skeptical round that
posted with no wait (`crew:delivered-window`'s "The go-ahead gate"); the script
counts those as `auto_posts`, per run and in the totals.
An older record's replaced step is not a Claude session, so `spend.py` cannot price it: its
cost prints as `unmeasured` unless the record's `usage` object carries a
dollar figure, and a `usage.tokens` count with no dollar figure prints in its
own `tokens` column instead. Design §8 asks for these numbers to turn the
band rubric from a guess into a measurement. No figure here gates anything.

One record shape is read, and only one: a run record with a `state.json`
(§15.88). The record root is scanned recursively for one, because a record
does not always sit one level down: a run launched with its own
`CREW_RECORD_ROOT` nests under the directory that launched it. Keeping to one
shape is what keeps one code path: a second shape is what T45's six defects
and this script's twin readers came from.

The decision count is the count of `decisions.md` entries that record a real
choice. It leaves out three titles that only showed that a step ran:
`Which path does this goal take?`, `Which worktree base does this run use?`
and any title that starts with `Preference sweep:`. An older record holds
them, and a newer record holds its step entries in `run.steps`, which this
script does not read. Both shapes then give the same count.

It also reads every council entry and reports the adversary entries: how many
kept the project lead's prior whole, and how many changed it. Two entry shapes
are read. The three-line entry holds `Prior:`, `Answer:` and `Losing:`, and an
answer that is not the prior reworded counts as changed. The old entry also
holds `Positions:` and `Models:`, and splits a change into in part and
overturned. An old entry with `Models:` of more than one advocate counts as a
council and as no adversary entry.

The catch rate is one number per review kind: the share of that kind's reviews
that returned an action verdict. A review file's `Verdict:` line gives the
verdict. On a skeptical round whose reply file holds a `Verdict after labels:`
line, that line gives it instead, because the project lead's labels decide the
round (the goal check, removed in design §15.176). The `skeptical review` kind
counts every `skeptical-r<n>.md`, a goal check's and a review run's alike, as
it did before the goal check existed. The record carries no
per-finding adjudication beyond that line, so a review that was accepted and
still produced a commit counts as no catch here (§15.57).

The plan review adds the review kind `plan review` (`plan-review-r<n>.md`, with
the verdicts `plans sound` and `plan revision needed`, the second an action
verdict) to the review tables, and `plan-review` to the steps a rule can skip.
It also prints a "Plan reviews" section, from `run.plan_review` of each record
(`record-format.md`): the runs per outcome, the blocked reviews, the skips by
reason (an older record's skip), the skips by the principal by reason, the findings by
the project lead's label, the accepted findings, the refactor recommendations
and the summed tokens. A "Plan review findings by tag" table gives the findings
and the accepted findings per tag, and one row for the reviews from before the
tags, with their findings, so the rows add up to every labelled finding.
`--json` carries it under `plan_reviews`, the tags as `findings_by_tag`,
`accepted_by_tag` and `untagged`. A record with
no `plan_review` counts nowhere, and an unreadable value gives a skip line. A
plan review's companion and retired attempt files are no review.

The finding labels are four totals per review kind: blocking, suggestion, nit
and unsure. They are the labels the reviewers proposed, read from the review
reports. They are not the project lead's final labels. A report's `Findings:`
closing line gives them (`review-output.md`).
A report written before that line existed has none, so the script counts its
finding tags instead: the Critical tag as blocking, the Concern tag as
suggestion and the Nit tag as nit. A new report that lacks the `Findings:`
line is counted from its `Severity:` lines. A report with none of these
shapes counts nothing.
`--json` carries the totals under `labels`.

A goal check is a `skeptical-r<n>.md` report whose header holds the line
`Check: goal` (the removed goal check, design §15.176). An older report has none and is no goal
check. A goal check found a goal miss when its verdict is `patch round
needed`: the reply file's `Verdict after labels:` line, or the report's own
`Verdict:` line when no reply file holds one. That check adds its report's
`Blocking count:` to `misses`: the reviewer's own count, which can differ
from the project lead's labels, because no ledger line format records
those labels for a script. It was accepted when that verdict is `accepted`. `--json`
carries the counts under `goal_checks`.

Dollars come from `spend.py`, which this script imports. It never holds a
second price table. A run is priced in this order:

1. `spend.py` over the checkout a `--repo <slug>=<checkout>` flag names. An
   explicit flag always wins, because a stored figure can be stale (§15.51).
2. `run.spend.transcript.usd_list_price`, when `spend.py --write` stored it
   and the record names no session that another record names. `--reprice`
   drops this step, so every run is measured again from its own sessions —
   which is how a figure stored before §15.90 is corrected.
3. Each root session the record names (`spend.run_roots`: `run.session_ids`,
   `run.review_session_ids`, the waiters and the window sessions), one at a
   time: live from its transcript, else from the stored `by_session`. When a
   root has neither, the stored total of step 2 stands if the record has one.
4. `spend.py` over the checkout the record names in `repo`.
5. Not priced. The run still counts everywhere else, and a skip line says so.

Step 3 prices two runs that shared one checkout apart, because a session
subtree belongs to one run (design §15.90). Step 4 cannot: it counts every
session that ran from the directory. So a run priced from a checkout closes
its window at `run.completed_at`, or at its latest `state_changed_at`, and a
run with no recorded end prices open-ended with a skip line to say so. That
bound under-counts by the run's own tail (§15.51), which step 3 keeps.

Step 3 prices a root live only when that session's own transcript exists,
and a complete stored figure is never dropped for a partial live one. Every
root that any record prices live is priced in one pass
(`spend.measure_roots`), so a message id counts one time in every total,
across the roots of one run and across records. It belongs to the root that
`spend.rank` puts first: the first role in `spend.ROLE_ORDER`, then the
earliest first timestamp of the root's own transcript, then the session id.
A session that records name in different fields takes the first role in
that same order, whatever the order of the records.

**A session that two or more records name counts one time in every total**
(design §15.171). A first pass over the record fields finds those sessions,
and each is priced once: live, or else the largest stored per-session figure.
A record with per-session figures gets its own sessions whole and an equal
share of each shared one. Records that hold only one stored total and share a
session count once when they all name the same sessions: the largest total,
in equal shares. Any other such record goes out of every total, and an
`unmeasured` line names it and its figure. Every table sums these attributed
figures, and `*` in the Runs table marks a run that holds a shared session.
An explicit `--repo` still wins, and its figure is one opaque total.

The "Cost by role" table gives each role's dollars and share over the runs
whose figure has a role split (`spend.py`'s roles); the first row is the
project lead's seat. The "Codex" table prices `spend.codex` at the machine
file's `Codex price`, apart from the Claude total, or says `unmeasured`. The
"Results" table sums the stored `deliverables[].results` per run, and says how
many runs counted the commits after ready from committer dates, an estimate.
"Paths" counts the goal runs per `run.path`, and "Fields old records lack"
counts the goal runs with no path, the priced runs with no role split and the
goal-run PRs with no results. `--json` carries them as `usd_total`,
`cost_by_role`, `shared_sessions`, `unmeasured`, `codex`, `results`, `paths`
and `missing`.

**A goal split into slices reports as one goal** (jerridan/crew#205). A goal
record holds `run.slices`, and each slice record, beside it under the same
parent, holds `run.goal`. Each record keeps its own row in the Runs table. The
"Goals with slices" table then gives one row per goal record with
`run.slices`: its slices, the slice records found, its PRs (each deliverable
with a `pr_url` in the goal record and its slice records), its cost (the sum
of the attributed figures of those records, so a session that they share
counts once) and its cost per PR. `--json` carries it as `goals`. "Paths" and
the missing `path` count leave out a slice record, so a goal counts as one
goal run. A record with no `run.slices` and no `run.goal` reads as before.

The "Feature use" table counts the use of each feature over the records, one
row each, in this order: goal runs (`run.kind` goal, or no kind), review runs
(`run.kind` review), plan reviews (the runs whose `run.plan_review` outcome is
`ran`, as "Plan reviews" counts them), councils (the `decisions.md` entries
with `Route: council`), window sessions (each entry of `run.window.sessions`,
plus a set `run.window.session` that the list does not hold), parks (each
entry of `run.parks`, plus a set `run.park`), subagent items (the items of an
orchestrator record whose `subagent` field is an object) and orchestrator
records (each `<record-root>/orchestrators/<name>/` that holds an
`orchestrator.json`). The script reads `orchestrator.json` for the last two
rows only, and reads no directory under `orchestrators/` as a goal record.
`--json` carries the rows under `feature_use`, as `{feature, count}` objects.

An older or partial record never stops the script. A missing field is skipped,
the record is still counted, and one line names what was skipped.

The script only reads. It writes nothing into the record root.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spend  # noqa: E402  the price table and the transcript pricing live there

# `light` is a band of older records; a new package takes `standard` or `deep`.
BANDS = ["light", "standard", "deep"]

def as_list(value) -> list:
    """The value when it is a list, and an empty list otherwise.

    An older record can hold a scalar, or nothing, where a list belongs.
    """
    return value if isinstance(value, list) else []


def red_results(package: dict) -> list:
    """The package's red check results (`failed` or `passed`); an older record or a bad entry gives none."""
    return [x for x in as_list(package.get("red_checks")) if x in ("failed", "passed")]


def fixes(package: dict) -> int:
    """The package's fix rounds, and 0 when the field is missing or not a number."""
    value = package.get("fix_rounds_used")
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


REVIEW_KINDS = [
    ("package review", re.compile(r"^(?P<subject>.+)-package-review-r\d+\.md$")),
    ("spec critic", re.compile(r"^spec-critic-r\d+\.md$")),
    ("split critic", re.compile(r"-split-critic-r\d+\.md$")),
    ("deliverable review", re.compile(r"-deliverable-review\.md$")),
    ("skeptical review", re.compile(r"^skeptical-r\d+\.md$")),
    # `plan-review.md`: one report per round, `plan-review-r1.md`, and
    # `plan-review-r2.md` when round 2 ran. Anchored, so no companion
    # file (`-instructions.md`, `-run.sh`, `-result.*`) can match it.
    ("plan review", re.compile(r"^plan-review-r\d+\.md$")),
]

# The package review and the deliverable review are retired (§15.94d), and so
# are the spec and split critics (§15.185). Their
# patterns stay above so an older record still parses, and
# their rows print only when a record holds one. A retired kind with no file
# left says nothing, and a row of zeroes reads as a step that failed to run.
RETIRED_KINDS = {"package review", "deliverable review", "spec critic", "split critic"}

# Files under `reviews/` that are not themselves a review (`record-format.md`):
# a review's inputs and its adjudication, and every file of a retried attempt,
# which a retry renames with an `-attempt<k>` infix. A retired attempt produced
# no usable report, so counting it would deflate the catch rate.
# `-result.txt` is a Codex reviewer's output in place of the Claude
# reviewer's `-result.json`, and `-result.exit` the exit status of either
# (`record-format.md`). `-result.stderr` is the runner's own stderr
# (`review-runner.md`'s "The run command"). `-resume.md` is a later round's
# resume prompt (`review-runner.md`'s "Resume the reviewer"), and `-run.sh`
# the run script of a round. Their
# `-attempt<k>` forms are caught by ATTEMPT below.
COMPANION_SUFFIXES = ("-instructions.md", "-reply.md", "-resume.md", "-run.sh", "-result.json", "-result.txt",
                      "-result.exit", "-result.stderr")
ATTEMPT = re.compile(r"-attempt\d+\.[A-Za-z0-9]+$")
# A review run's draft GitHub review is a draft, not a review (`record-format.md`).
DRAFT_REVIEW = re.compile(r"^github-r\d+\.md$")

# Each review names its own two verdict strings. The first of each pair
# accepts the artifact and the second sends it back for a fix (the spec
# and split critics ran one round, so a second verdict started no new round;
# older records may hold rounds 2 and 3, which are counted too)
# (the deleted `agents/spec-critic.md` and `split-critic.md`, which older
# records still hold reports of (§15.185), the removed `goal-check.md`,
# `references/skeptical-review.md`,
# and the two retired reviewers). A verdict outside these gets a skip line: it
# is a drifted string, not a clean review, and counting it as clean would
# deflate the catch rate without saying so.
ACTION_VERDICTS = ("fix round needed", "patch round needed", "re-spec needed", "re-split needed",
                   "plan revision needed")
CLEAN_VERDICTS = ("accepted", "ready to split", "dispatchable", "plans sound")
# `Verdict:` is not anchored to column 0. `record-format.md` lets the project
# lead transcribe a report whose write was denied, and a transcript can put the
# verdict mid-line.
VERDICT = re.compile(r"Verdict:\s*([^\n.]+)")

# The four labels a report's `Findings:` closing line counts, in its order
# (`review-output.md`). Not anchored, for the same reason as `VERDICT`, and the
# last match wins, because the closing line comes last.
LABELS = ("blocking", "suggestion", "nit", "unsure")
FINDINGS = re.compile(r"Findings:\s*" + r",\s*".join(rf"(\d+)\s+{label}" for label in LABELS))
# A report written before the `Findings:` closing line tagged each finding's
# heading with the Critical, Concern or Nit tag in square brackets. A tag
# counts only where it opens a line, after any heading, list or bold marks, an
# optional short id such as `C1.` and an optional backtick, so a tag quoted in
# prose is not a finding. Each old tag maps to one label.
OLD_TAGS = {"Critical": "blocking", "Concern": "suggestion", "Nit": "nit"}
OLD_TAG = re.compile(r"^[\s#>*\-\d.)]*(?:[A-Z]\d+[.)]?\s+)?[*`]*\[(" + "|".join(OLD_TAGS) + r")\]", re.M)

# A new report that lacks the `Findings:` line still gives each finding a
# `Severity:` line. The template line `Severity: blocking | suggestion | nit |
# unsure` that a transcribed output can quote is no finding, so a label
# followed by `|` does not count.
SEVERITY = re.compile(r"^Severity:\s*(" + "|".join(LABELS) + r")\b(?!\s*\|)", re.M)
# The reply file's closing line (the goal check, removed in design §15.176).
AFTER_LABELS = re.compile(r"Verdict after labels:\s*([^\n.]+)")
SKEPTICAL_REPORT = re.compile(r"^skeptical-r(\d+)\.md$")
# A goal check's header line, after `Reviewed:` and any `Source:` line
# (the removed goal check, design §15.176). Only the first lines of a report are its header.
CHECK_GOAL = re.compile(r"^Check:\s*goal\s*$", re.M | re.I)
HEADER_LINES = 5
# The last of the three closing lines (`review-output.md`).
BLOCKING_COUNT = re.compile(r"Blocking count:\s*(\d+)")

# `record-format.md`'s terminal deliverable states.
# `draft-pr-opened` is the name that an old record holds for `pr-opened`.
TERMINAL_DELIVERABLE = ("pr-opened", "draft-pr-opened", "work-complete", "under-review", "abandoned")


def delivered(state: dict) -> bool:
    """True when the record holds deliverables and every one is terminal."""
    entries = [d for d in as_list(state.get("deliverables")) if isinstance(d, dict)]
    return bool(entries) and all(d.get("state") in TERMINAL_DELIVERABLE for d in entries)


def run_end(state: dict) -> float | None:
    """The moment the run stopped changing, from the record's own timestamps.

    Two runs can share one checkout, so a run priced from that checkout must
    close its window or it absorbs its neighbours' cost. `run.completed_at` is
    the answer when the record carries it; the latest `state_changed_at`
    across the deliverables and the packages is the fallback. An
    `interrupted` run whose every deliverable holds a terminal state has ended
    as well — nobody resumed it, and nobody will — so it closes at its latest
    stamp, `delivered_at` included. A run that is still live has no end, and
    prices open-ended.
    """
    run = state.get("run")
    run = run if isinstance(run, dict) else {}
    stamps = [run.get("completed_at")]
    for key in ("deliverables", "packages"):
        for entry in as_list(state.get(key)):
            if isinstance(entry, dict):
                stamps.append(entry.get("state_changed_at"))
    ended = run.get("run_state") == "complete" or bool(run.get("completed_at"))
    if not ended and run.get("run_state") == "interrupted" and delivered(state):
        ended = True
        stamps.append(run.get("delivered_at"))
    if not ended:
        return None
    latest = max((s for s in stamps if isinstance(s, str)), default=None)
    if not latest:
        return None
    try:
        return datetime.datetime.fromisoformat(latest.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def interruption_of(state: dict) -> dict | None:
    """The group of an interrupted run: `after` or `before` the hand-over, and its last stage.

    `record-format.md` owns `run.interruptions`. When the list holds an entry,
    its last stage decides alone. A record with no list is an older record:
    `delivered_at`, or every deliverable terminal, puts it after the hand-over.
    """
    run = state.get("run")
    run = run if isinstance(run, dict) else {}
    if run.get("run_state") != "interrupted":
        return None
    entries = [e for e in as_list(run.get("interruptions")) if isinstance(e, dict)]
    if entries:
        stage = entries[-1].get("stage")
        stage = stage if isinstance(stage, str) else None
        return {"group": "after" if stage == "after-hand-over" else "before", "stage": stage or "unknown"}
    after = bool(run.get("delivered_at")) or delivered(state)
    return {"group": "after" if after else "before", "stage": None}


def role_usd(by_role) -> dict | None:
    """`{role: usd}` from a stored `by_role` (rows) or a per-session one (numbers)."""
    if not isinstance(by_role, dict) or not by_role:
        return None
    out = {}
    for role, value in by_role.items():
        usd = value.get("usd") if isinstance(value, dict) else value
        if not isinstance(usd, (int, float)) or isinstance(usd, bool):
            return None
        out[role] = float(usd)
    return out


def stored_session(entry) -> dict | None:
    """One stored `by_session` entry as `{usd, by_role}`, or None when it is unreadable."""
    if not isinstance(entry, dict):
        return None
    usd = entry.get("usd")
    if not isinstance(usd, (int, float)) or isinstance(usd, bool):
        return None
    return {"usd": float(usd), "by_role": role_usd(entry.get("by_role"))}


def stored_transcript(state: dict) -> dict:
    stored = ((state.get("run") or {}).get("spend") or {}).get("transcript") if isinstance(state.get("run"), dict) else None
    return stored if isinstance(stored, dict) else {}


def figure(usd, by_role=None, per_root=None) -> dict:
    """A priced run: `usd`, `by_role` (`{role: usd}` or None) and `per_root`.

    `per_root` maps each root session to `{usd, by_role}` when every priced
    session has its own figure, and is None when the figure is one opaque sum:
    a stored total, or a checkout scan.
    """
    return {"usd": usd, "by_role": by_role, "per_root": per_root}


def sum_roles(figures) -> dict | None:
    total = {}
    for f in figures:
        if f.get("by_role") is None:
            return None
        for role, usd in f["by_role"].items():
            total[role] = total.get(role, 0.0) + usd
    return total


def price_run(record: Path, state: dict, checkout: str | None, forced: bool, skips: list,
              reprice: bool = False, shared: dict | None = None, live: dict | None = None) -> dict:
    """Price one run, as `figure` shapes it. `usd` is None when nothing can price it.

    `shared` maps each session that two or more records name to its one
    figure, or to None when nothing prices it alone. Each root session is
    priced on its own: live only when its own transcript exists, else from the
    stored `by_session`. A complete stored figure is never dropped for a
    partial live one.
    """
    shared = shared or {}
    live = live or {}
    run = state.get("run") if isinstance(state.get("run"), dict) else {}
    stored = stored_transcript(state)
    stored_ok = isinstance(stored.get("usd_list_price"), (int, float)) and not isinstance(stored.get("usd_list_price"), bool)
    stored_sessions = stored.get("by_session") if isinstance(stored.get("by_session"), dict) else {}
    roots = spend.run_roots(run)
    names_shared = any(sid in shared for sid, _ in roots)
    # An explicit --repo, and --reprice, both win over a stored figure. §15.51
    # shows a stored figure can be stale, and a figure stored before §15.90
    # holds a neighbour run's cost as well as its own.
    if forced:
        return checkout_figure(record, state, checkout, skips)
    if stored_ok and not reprice and not names_shared:
        per = {sid: stored_session(e) for sid, e in stored_sessions.items()} if stored_sessions else None
        if per is not None and None in per.values():
            per = None
        return figure(float(stored["usd_list_price"]), role_usd(stored.get("by_role")), per)
    # A session subtree holds one run and nothing else, so this prices a run
    # that shared a checkout with another one (design §15.90). A transcript
    # that moves or fails to decode between the glob and the open costs this
    # run its price, never the other records their rows.
    per, missing = {}, []
    for sid, role in roots:
        found = None
        try:
            if sid in shared:
                found = shared[sid]
            else:
                if stored_ok and not reprice and sid in stored_sessions:
                    found = stored_session(stored_sessions[sid])
                if found is None:
                    found = live.get(sid)
                if found is None and sid in stored_sessions:
                    found = stored_session(stored_sessions[sid])
        except (OSError, ValueError) as err:
            skips.append(f"{record.name}: could not price session {sid} — {err}")
        if found is None:
            missing.append(sid)
        else:
            per[sid] = {"usd": found["usd"], "by_role": found.get("by_role")}
    if per and not missing:
        return figure(sum(f["usd"] for f in per.values()), sum_roles(per.values()), per)
    if stored_ok and (per or not reprice):
        if reprice:
            skips.append(f"{record.name}: kept the stored figure — session(s) {', '.join(missing)} have no "
                         f"transcript and no per-session figure, so a live price would be partial")
        return figure(float(stored["usd_list_price"]), role_usd(stored.get("by_role")), None)
    if per:
        skips.append(f"{record.name}: partial cost — session(s) {', '.join(missing)} have no transcript")
        return figure(sum(f["usd"] for f in per.values()), sum_roles(per.values()), per)
    # Only when the scan will actually run. With no checkout the "no cost"
    # line below says the same thing and says it better.
    if reprice and checkout and stored_ok:
        skips.append(f"{record.name}: --reprice found no transcript for this run's own "
                     f"sessions, so its figure is the checkout scan the flag asks to avoid")
    return checkout_figure(record, state, checkout, skips)


def checkout_figure(record: Path, state: dict, checkout: str | None, skips: list) -> dict:
    """Price a run from its checkout: one opaque sum, with no role split."""
    usd = price_checkout(record, state, checkout, skips)
    return figure(usd)


def price_checkout(record: Path, state: dict, checkout: str | None, skips: list) -> float | None:
    if not checkout:
        skips.append(f"{record.name}: no cost — no transcript for this run's own sessions, and the record names no checkout")
        return None
    checkout = os.path.expanduser(checkout)
    dirs = spend.project_dirs(checkout)
    if not dirs:
        skips.append(f"{record.name}: no cost — no transcripts for checkout {checkout}")
        return None
    try:
        until = run_end(state)
        totals = spend.collect(dirs, spend.start_time(record, state), until)
    except (OSError, ValueError) as err:
        skips.append(f"{record.name}: no cost — {err}")
        return None
    if until is None:
        skips.append(f"{record.name}: open-ended cost — the run records no end, so the price covers every later session in {checkout}")
    return sum(t["usd"] for t in totals.values())


# No run skips a step by rule now (§15.174). Older records still hold skips:
# `plan-gate` and `deliverable-review` from before T58 or T59 (§15.94d), and
# `spec-critic` and `plan-review` from before §15.174. Every name stays here so
# those records still parse, and every name is retired, so the table prints a
# row only for a step that some record skipped.
SKIPPABLE_STEPS = ["plan-gate", "deliverable-review", "spec-critic", "plan-review"]
RETIRED_STEPS = set(SKIPPABLE_STEPS)


def read_steps_skipped(name: str, run: dict, skips: list) -> dict:
    """Count the steps that this older run skipped by rule, by step name.

    `steps_skipped` is the only field that says a missing review file was
    missing by rule (`band-rubric.md`, §15.77). Without it the catch rate above
    reads a skipped review as a review that never ran. An entry naming a step
    outside the list is reported, never counted.
    """
    counts = {step: 0 for step in SKIPPABLE_STEPS}
    for entry in as_list(run.get("steps_skipped")):
        step = entry.get("step") if isinstance(entry, dict) else None
        if step in SKIPPABLE_STEPS:
            counts[step] += 1
        else:
            skips.append(f"{name}: unreadable steps_skipped entry — {step!r} is none of {', '.join(SKIPPABLE_STEPS)}")
    return counts


PLAN_OUTCOMES = ("ran", "skipped", "off")
PLAN_LABELS = ("blocking", "suggestion", "nit", "unsure", "don't post", "not real")


def count_of(value) -> int:
    """The value when it is an integer and not a bool, and 0 otherwise."""
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def read_plan_review(name: str, run: dict, skips: list) -> dict | None:
    """The run's plan review figures, or `None` when it counts nowhere.

    A record with no `plan_review` (an older record that skipped the step, or
    one from before the step) counts nowhere. An unreadable value gives a skip line and counts
    nowhere. An `outcome` of `null` is a run still in the planning step, and
    counts in no outcome (`record-format.md`).
    """
    if "plan_review" not in run:
        return None
    value = run.get("plan_review")
    if not isinstance(value, dict):
        skips.append(f"{name}: unreadable plan_review — it holds a {type(value).__name__}, not an object")
        return None
    if not isinstance(value.get("labels"), dict):
        skips.append(f"{name}: unreadable plan_review — its labels value is not an object")
        return None
    outcome = value.get("outcome")
    if outcome is not None and outcome not in PLAN_OUTCOMES:
        skips.append(f"{name}: unreadable plan_review — its outcome {outcome!r} is none of {', '.join(PLAN_OUTCOMES)}")
        return None
    reason = value.get("reason")
    tokens = value.get("tokens")
    by_tag = value.get("findings_by_tag")
    accepted_by_tag = value.get("accepted_by_tag")
    tagged = isinstance(by_tag, dict)
    return {
        # A review from before the tags (#212) holds no `findings_by_tag`.
        "tagged": tagged,
        "findings_by_tag": {str(k): count_of(n) for k, n in by_tag.items()} if tagged else {},
        "accepted_by_tag": ({str(k): count_of(n) for k, n in accepted_by_tag.items()}
                            if tagged and isinstance(accepted_by_tag, dict) else {}),
        "outcome": outcome,
        # A block waits for the principal: in round 1 with no outcome, and in
        # round 2 with the `ran` outcome of round 1. A skip by the principal
        # ends the wait.
        "blocked": value.get("status") == "blocked" and outcome in (None, "ran"),
        "by_principal": value.get("decided_by") == "principal",
        "reason": reason if isinstance(reason, str) and reason else "unknown",
        "labels": {label: count_of(value["labels"].get(label)) for label in PLAN_LABELS},
        "accepted": count_of(value.get("accepted")),
        "recommendations": count_of(value.get("recommendations")),
        "tokens": count_of(tokens),
    }


def plan_review_totals(records: list[dict]) -> dict:
    """The `plan_reviews` object: the plan review figures summed over every record."""
    totals = {
        "outcomes": {outcome: 0 for outcome in PLAN_OUTCOMES},
        "skips_by_reason": {},
        "principal_skips_by_reason": {},
        "blocked": 0,
        "labels": {label: 0 for label in PLAN_LABELS},
        "accepted": 0,
        "recommendations": 0,
        "tokens": 0,
        "findings_by_tag": {},
        "accepted_by_tag": {},
        # The reviews that ran before the tags, with their findings and their
        # accepted findings, so the tag rows and this row add up to every
        # labelled finding.
        "untagged": {"reviews": 0, "findings": 0, "accepted": 0},
    }
    for r in records:
        pr = r.get("plan_review")
        if not pr:
            continue
        if pr["blocked"]:
            totals["blocked"] += 1
        if pr["outcome"] == "skipped" and pr["by_principal"]:
            by = totals["principal_skips_by_reason"]
            by[pr["reason"]] = by.get(pr["reason"], 0) + 1
        elif pr["outcome"] in PLAN_OUTCOMES:
            totals["outcomes"][pr["outcome"]] += 1
        if pr["outcome"] == "skipped" and not pr["by_principal"]:
            totals["skips_by_reason"][pr["reason"]] = totals["skips_by_reason"].get(pr["reason"], 0) + 1
        for label, n in pr["labels"].items():
            totals["labels"][label] += n
        for key in ("accepted", "recommendations", "tokens"):
            totals[key] += pr[key]
        if pr["tagged"]:
            for key in ("findings_by_tag", "accepted_by_tag"):
                for tag, n in pr[key].items():
                    totals[key][tag] = totals[key].get(tag, 0) + n
        elif pr["outcome"] == "ran":
            totals["untagged"]["reviews"] += 1
            totals["untagged"]["findings"] += sum(pr["labels"].values())
            totals["untagged"]["accepted"] += pr["accepted"]
    return totals


# An older record names a review step that the principal replaced in plain
# words. No run writes `steps_substituted` now (design §15.197): the reviewer of a
# review run's skeptical round is the `Skeptical reviewer` setting, and
# `run.review_reviewers` names it. `goal-check` is a goal run's name for the
# step that a review run, and a goal run before T90, calls `skeptical-review`.
# The step ran, so it is not a skipped step and it never reaches the table above.
SUBSTITUTABLE_STEPS = ["spec-critic", "goal-check", "skeptical-review"]


def usage_usd(usage) -> float | None:
    """The dollars one `usage` object states, and `None` when it states none.

    The runner is not a Claude session, so no price table here fits it. A
    figure is read only when the record already holds one in dollars. A
    `tokens` count is not one: no price table here fits the runner that
    reported it (`record-format.md`).
    """
    if not isinstance(usage, dict):
        return None
    value = usage.get("usd")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


def usage_tokens(usage) -> int | None:
    """The token count one `usage` object states, and `None` when it states none.

    Read only to print beside an entry that carries no `usd` — a dollar
    figure, once the record holds one, is what `usd` reports (`record-format.md`).
    """
    if not isinstance(usage, dict):
        return None
    value = usage.get("tokens")
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def read_steps_substituted(name: str, run: dict, skips: list) -> list:
    """The review steps this run replaced, as `{step, replacement, usd, tokens}` rows.

    An entry naming a step outside the list is reported, never counted. The
    report must name every replaced step, because the cost of a replaced step
    lands in no other table (T61). `tokens` is read only when `usd` is absent,
    so a runner that reports both is not double-counted.
    """
    rows = []
    for entry in as_list(run.get("steps_substituted")):
        step = entry.get("step") if isinstance(entry, dict) else None
        if step not in SUBSTITUTABLE_STEPS:
            skips.append(f"{name}: unreadable steps_substituted entry — {step!r} is none of {', '.join(SUBSTITUTABLE_STEPS)}")
            continue
        replacement = entry.get("replacement")
        usage = entry.get("usage")
        usd = usage_usd(usage)
        rows.append({
            "step": step,
            "replacement": replacement if isinstance(replacement, str) and replacement else "unnamed",
            "usd": usd,
            "tokens": usage_tokens(usage) if usd is None else None,
        })
    return rows


def read_skeptical_reviewers(run: dict) -> list:
    """The reviewer of each skeptical round, from `run.review_reviewers`, by round.

    Each row is `{round, reviewer, source, skipped}`. `reviewer` is the line
    `<runner> <model> <effort>`. `skipped` is true for a round the principal
    skipped: no reviewer read it. An older record has no such field and gives
    no row.
    """
    rounds = run.get("review_reviewers")
    rows = []
    for key, entry in sorted((rounds or {}).items() if isinstance(rounds, dict) else [],
                             key=lambda kv: int(kv[0]) if str(kv[0]).isdigit() else 0):
        if not isinstance(entry, dict) or not str(key).isdigit():
            continue
        line = " ".join(str(entry.get(k)) for k in ("runner", "model", "effort") if entry.get(k))
        rows.append({"round": int(key), "reviewer": line or "unknown", "source": entry.get("source") or "unknown",
                     "skipped": bool(entry.get("skipped_by"))})
    return rows


def blank_catch() -> dict:
    return {"reviews": 0, "acted": 0, "unverdicted": 0}


def add_catch(total: dict, counts: dict) -> None:
    """Add one `blank_catch`-shaped dict's counts into another, in place."""
    for key, value in counts.items():
        total[key] += value


def fold_catch_by_band(sources: list[dict]) -> dict:
    """Merge several `catch_by_band`-shaped dicts (band -> `blank_catch`) into one."""
    per_band = {}
    for by_band in sources:
        for band, counts in by_band.items():
            add_catch(per_band.setdefault(band, blank_catch()), counts)
    return per_band


def blank_labels() -> dict:
    return {label: 0 for label in LABELS}


def count_labels(text: str) -> dict:
    """The label totals of one report: its last `Findings:` line, else its old
    tags, else its `Severity:` lines."""
    found = FINDINGS.findall(text)
    if found:
        return dict(zip(LABELS, (int(n) for n in found[-1])))
    totals = blank_labels()
    for tag in OLD_TAG.findall(text):
        totals[OLD_TAGS[tag]] += 1
    if not any(totals.values()):
        for label in SEVERITY.findall(text):
            totals[label] += 1
    return totals


def classify_verdict(verdict: str | None) -> tuple[bool, bool]:
    """`(acted, known)` for one lowercased, stripped `Verdict:` value.

    `acted` is true when the verdict sent the artifact back for another
    round; `known` is true when it is one of the strings the reviews name.
    """
    acted = bool(verdict and verdict.startswith(ACTION_VERDICTS))
    known = bool(verdict and verdict.startswith(ACTION_VERDICTS + CLEAN_VERDICTS))
    return acted, known


def blank_goal_checks() -> dict:
    return {"run": 0, "missed": 0, "misses": 0, "accepted": 0}


def read_goal_checks(record: Path) -> dict:
    """Count the record's goal checks, as `blank_goal_checks` shapes them.

    A goal check is a `skeptical-r<n>.md` report with `Check: goal` in its
    header. Its verdict is the reply file's `Verdict after labels:` line, or
    the report's last `Verdict:` line when no reply file holds one. A check
    with the verdict `patch round needed` found a goal miss, and adds its
    last `Blocking count:` to `misses`: the reviewer's count, not the
    project lead's labels. A check with `accepted` was accepted.
    A check with neither verdict counts as run and as nothing else: the
    catch rate's skip line already names it.
    """
    counts = blank_goal_checks()
    directory = record / "reviews"
    if not directory.is_dir():
        return counts
    for name in sorted(os.listdir(directory)):
        found = SKEPTICAL_REPORT.match(name)
        if not found:
            continue
        try:
            text = (directory / name).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if not CHECK_GOAL.search("\n".join(text.splitlines()[:HEADER_LINES])):
            continue
        counts["run"] += 1
        verdicts = VERDICT.findall(text)
        verdict = verdicts[-1].strip().lower() if verdicts else None
        reply = directory / f"skeptical-r{found.group(1)}-reply.md"
        try:
            after = AFTER_LABELS.findall(reply.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            after = []
        if after:
            verdict = after[-1].strip().lower()
        if verdict and verdict.startswith("patch round needed"):
            counts["missed"] += 1
            blocking = BLOCKING_COUNT.findall(text)
            counts["misses"] += int(blocking[-1]) if blocking else 0
        elif verdict and verdict.startswith("accepted"):
            counts["accepted"] += 1
    return counts


def read_reviews(record: Path, bands: dict, skips: list) -> tuple[dict, dict, dict, dict]:
    """Return the review counts, the catch counts by kind, the same by band,
    and the label totals by kind.

    A review "acted" when its verdict is one of `ACTION_VERDICTS`. The verdict
    is the report's `Verdict:` line. For a skeptical round it is the reply
    file's `Verdict after labels:` line instead, when that file holds one with
    a verdict the reviews name, because the project lead's labels decide the
    round. A file with no verdict, or with a verdict outside the ones
    the reviews name, is counted as a review and as `unverdicted`, never as a
    catch, and it gets a skip line that says which of the two it is.

    A skip line names the record by its directory name, which is unique under
    the record root.
    """
    label = record.name
    counts = {name: 0 for name, _ in REVIEW_KINDS}
    counts["other"] = 0
    by_kind = {name: blank_catch() for name, _ in REVIEW_KINDS}
    by_band = {}
    labels = {name: blank_labels() for name, _ in REVIEW_KINDS}
    directory = record / "reviews"
    if not directory.is_dir():
        skips.append(f"{label}: no reviews — the record has no reviews/ directory")
        return counts, by_kind, by_band, labels
    for name in sorted(os.listdir(directory)):
        # A skeptical review round leaves companions beside its report: the
        # instructions it was launched with, the child process's own JSON, and
        # the project lead's adjudication (`record-format.md`). Each is an
        # input to or an output of the review, not a review, and counting them
        # would inflate the "other" row several times per round.
        if name.endswith(COMPANION_SUFFIXES) or ATTEMPT.search(name) or DRAFT_REVIEW.match(name):
            continue
        for kind, pattern in REVIEW_KINDS:
            found = pattern.search(name)
            if found:
                break
        else:
            counts["other"] += 1
            continue
        counts[kind] += 1
        try:
            text = (directory / name).read_text(encoding="utf-8", errors="replace")
            reason = None
        except OSError as err:
            text = ""
            reason = str(err)
        # `review-output.md` puts the verdict at the end of the report, so the
        # last match wins. A report that quotes an earlier round's verdict in
        # its prose must not be read by that quote.
        found_verdicts = VERDICT.findall(text)
        verdict = found_verdicts[-1].strip().lower() if found_verdicts else None
        acted, known = classify_verdict(verdict)
        round_match = SKEPTICAL_REPORT.match(name)
        if round_match:
            reply = directory / f"skeptical-r{round_match.group(1)}-reply.md"
            try:
                after = AFTER_LABELS.findall(reply.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                after = []
            if after:
                after_acted, after_known = classify_verdict(after[-1].strip().lower())
                if after_known:
                    verdict, acted, known = after[-1].strip().lower(), after_acted, True
        if reason is None and verdict is None:
            reason = "the file states no Verdict: line"
        elif reason is None and not known:
            reason = f"its verdict {verdict!r} is none of the strings the reviews name"
        by_kind[kind]["reviews"] += 1
        for severity, value in count_labels(text).items():
            labels[kind][severity] += value
        if known:
            by_kind[kind]["acted"] += acted
        else:
            by_kind[kind]["unverdicted"] += 1
            skips.append(f"{label}/{name}: no catch — {reason}")
        if kind != "package review":
            continue
        # A package review's file name opens with its package id, so the band
        # comes from `state.json`. A review of a package the record does not
        # list gets `unknown`, the same word the band columns use.
        band = bands.get(found.group("subject"), "unknown")
        counts_for = by_band.setdefault(band, blank_catch())
        counts_for["reviews"] += 1
        if known:
            counts_for["acted"] += acted
        else:
            counts_for["unverdicted"] += 1
    return counts, by_kind, by_band, labels


# A field's value can wrap across several plain lines (`record-format.md`
# gives `Citation:` and `Losing:` no other way to hold a paragraph). It runs
# until the next line that opens a new field or the entry ends. A field name
# is one or two capitalized words, which is every name the format uses
# (`Prior`, `Positions`, `Answer`, `Models`, ...).
FIELD_START = re.compile(r"^[A-Z][A-Za-z]*(?: [A-Za-z]+)?:")

# `Positions:` lists each position as `<letter>. <text>`, in framing order —
# the prior first on an adversary entry (`record-format.md`). A label opens
# only at the start of the field or right after the previous position's own
# closing ". ", never mid-sentence — a position's prose can otherwise name a
# capital letter of its own (a variable, a lone-letter name) that reads like
# a label to a looser pattern.
POSITION_LABEL = re.compile(r"(?:^|(?<=\.\s))([A-Z])\.\s+")

# `Answer:` on a lettered entry opens with the winning letter, then a dash.
# An entry with no lettered positions (an older or a non-adversary shape)
# never matches, and is read as unlettered.
ANSWER_LETTER = re.compile(r"^\s*([A-Z])\s*[-—.]\s*(.*)$", re.S)

# `Prior:` and `Models:` shapes, from `record-format.md`'s council entry.
PRIOR_CONFIDENCE = re.compile(r"\s*\((?:high|medium|low)\)\s*$", re.I)
ONE_ADVOCATE = re.compile(r"^\s*1\s+advocate\b", re.I)


def field_text(entry: str, name: str) -> str | None:
    """The full text of a `<name>:` field, its wrapped lines joined by a space.

    `None` when the entry carries no such field — a `pending` council entry
    read before its adjudication, or an older record missing the field.
    """
    lines = entry.splitlines()
    collected = None
    for i, line in enumerate(lines):
        if collected is None:
            found = re.match(rf"^{re.escape(name)}:\s?(.*)", line)
            if found:
                collected = [found.group(1)]
            continue
        if FIELD_START.match(line) or line.startswith("#"):
            break
        collected.append(line)
    if collected is None:
        return None
    return re.sub(r"\s+", " ", " ".join(collected)).strip()


def normalize(text: str) -> str:
    """Fold case, punctuation and spacing so two renderings of one answer match."""
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).strip()


def positions_of(positions_text: str) -> list[tuple[str, str]]:
    """Split `Positions:` into `(letter, text)` pairs, in the order framed."""
    labels = list(POSITION_LABEL.finditer(positions_text))
    pairs = []
    for i, label in enumerate(labels):
        end = labels[i + 1].start() if i + 1 < len(labels) else len(positions_text)
        pairs.append((label.group(1), positions_text[label.end():end].strip()))
    return pairs


# Below this share of overlapping words, two answers read as different claims
# rather than the same one worded differently. Whole-word overlap forgives a
# rewording; it still catches a dropped guard or a dropped clause, which
# leaves fewer words shared than a rewording does (§15.64d's "prior kept,
# guard dropped" is what this threshold has to tell apart from a paraphrase).
# The number is a judgment call, not a measurement — there is no labelled
# adversary entry on this machine yet to calibrate it against.
SAME_CLAIM = 0.8


def same_claim(a: str, b: str) -> bool:
    words_a, words_b = set(a.split()), set(b.split())
    if not words_a or not words_b:
        return a == b
    return len(words_a & words_b) / len(words_a | words_b) >= SAME_CLAIM


def classify_three_line(entry: str) -> str | None:
    """`whole` or `changed` for a three-line entry, `None` when it will not parse.

    That entry holds `Prior:`, `Answer:` and `Losing:` and no lettered
    positions, so the answer is compared with the prior as words.
    """
    prior = field_text(entry, "Prior")
    answer = field_text(entry, "Answer")
    if not prior or not answer or prior.strip().lower() == "none":
        return None
    prior_answer = normalize(PRIOR_CONFIDENCE.sub("", prior))
    return "whole" if same_claim(normalize(answer), prior_answer) else "changed"


def classify_adversary(entry: str) -> str | None:
    """One of `whole`, `part`, `overturned`, or `None` when the shape will not parse.

    The comparison design §6.1 asks for: does `Answer:` read as the project
    lead's own `Prior:`, a rewording of it, or the position the advocate
    argued instead. `Positions:` puts the prior first on an adversary entry,
    so its letter is `positions[0]` and the advocate's is `positions[1]`.
    """
    prior = field_text(entry, "Prior")
    positions_text = field_text(entry, "Positions")
    answer = field_text(entry, "Answer")
    if not prior or not positions_text or not answer or prior.strip().lower() == "none":
        return None
    prior_answer = normalize(PRIOR_CONFIDENCE.sub("", prior))
    positions = positions_of(positions_text)
    if len(positions) != 2:
        return None
    prior_letter, adversary_letter = positions[0][0], positions[1][0]
    lettered = ANSWER_LETTER.match(answer)
    if not lettered:
        return None
    winner, answer_text = lettered.group(1), normalize(lettered.group(2))
    if winner == adversary_letter:
        return "overturned"
    if winner != prior_letter:
        return None
    return "whole" if same_claim(answer_text, prior_answer) else "part"


# The entries that only showed that a step ran. An older record holds them,
# and a new record holds a step entry in `run.steps` in their place. The
# decision count leaves them out, so both shapes count the same choices.
RITUAL_TITLES = ("Which path does this goal take?", "Which worktree base does this run use?")
RITUAL_PREFIX = "Preference sweep:"


def is_ritual(title: str) -> bool:
    return title in RITUAL_TITLES or title.startswith(RITUAL_PREFIX)


def read_decisions(record: Path, skips: list) -> tuple[int, int, int, dict]:
    """Return the decision count, the council count, the council tokens, and
    the one-advocate ("adversary") entries broken down by what happened to
    the prior: kept `whole`, changed `in part`, or `overturned`, plus how many
    could not be classified from the entry's text.

    The decision count leaves out the ritual entries (`RITUAL_TITLES`, and a
    title that starts with `RITUAL_PREFIX`). The council figures read every
    entry.
    """
    path = record / "decisions.md"
    if not path.is_file():
        skips.append(f"{record.name}: no decisions — the record has no decisions.md")
        return 0, 0, 0, blank_adversary()
    text = path.read_text(encoding="utf-8", errors="replace")
    entries = re.split(r"^## ", text, flags=re.M)[1:]
    councils = 0
    tokens = 0
    adversary = blank_adversary()
    for entry in entries:
        if not re.search(r"^Route:\s*council\b", entry, flags=re.M):
            continue
        councils += 1
        title = entry.splitlines()[0].strip()
        # An old-shape entry has a `Spend:` line. It reads `unmeasured` when
        # the dispatch reported no tokens, and an old entry still awaiting
        # adjudication has none. Both leave the token total short, so both
        # get a skip line. A three-line entry has no `Spend:` line and gets none.
        models = field_text(entry, "Models")
        old_shape = models is not None or field_text(entry, "Positions") is not None
        found = re.search(r"^Spend:[^\d\n]*([\d,]+)\s*tokens", entry, flags=re.M)
        if found:
            tokens += int(found.group(1).replace(",", ""))
        elif old_shape:
            skips.append(f"{record.name}: no council spend — the entry \"{title}\" states no token count")
        if old_shape:
            if not models or not ONE_ADVOCATE.match(models):
                continue
            outcome = classify_adversary(entry)
        else:
            answer = field_text(entry, "Answer")
            if field_text(entry, "Prior") is None or (answer or "").strip().lower() == "pending":
                continue
            outcome = classify_three_line(entry)
        adversary["entries"] += 1
        if outcome is None:
            adversary["unparsed"] += 1
            skips.append(f"{record.name}: adversary entry \"{title}\" does not parse — "
                         "its Prior or Answer line is missing, or its positions are unlettered")
        else:
            adversary[outcome] += 1
    decisions = sum(1 for entry in entries if not is_ritual((entry.splitlines() or [""])[0].strip()))
    return decisions, councils, tokens, adversary


# Three escalation answers mark a go-ahead no principal saw (`record-format.md`).
AUTO_POST = "auto: findings answered"
AUTO_NO_FINDINGS = "auto: no findings"
UNSEEN_ANSWERS = ("Gate: off", AUTO_POST, AUTO_NO_FINDINGS)


def read_drafts(run: dict) -> dict:
    """Count the go-ahead drafts a run's principal answered.

    `answered` counts the escalations that carry `draft` and a `draft_changed`
    that is not `null`. `untouched` counts those with `draft_changed: false`
    (`record-format.md`).
    """
    answered = untouched = 0
    for ask in as_list(run.get("escalations")):
        if not isinstance(ask, dict) or not ask.get("draft"):
            continue
        changed = ask.get("draft_changed")
        if changed is None:
            continue
        answered += 1
        untouched += changed is False
    return {"answered": answered, "untouched": untouched}


def blank_adversary() -> dict:
    return {"entries": 0, "whole": 0, "part": 0, "overturned": 0, "changed": 0, "unparsed": 0}


PATHS = ("change", "investigation")


def read_results(state: dict, goal: bool) -> tuple[dict | None, int]:
    """The run's result counts summed over its PRs, and the count of PRs with none stored.

    A review run reads no results, so it counts in neither.
    """
    if not goal:
        return None, 0
    prs = comments = commits = lacking = 0
    methods = {}
    for entry in as_list(state.get("deliverables")):
        if not isinstance(entry, dict) or not isinstance(entry.get("pr_url"), str):
            continue
        results = entry.get("results")
        if not isinstance(results, dict):
            lacking += 1
            continue
        prs += 1
        comments += count_of((results.get("review_comments") or {}).get("total")
                             if isinstance(results.get("review_comments"), dict) else None)
        commits += count_of(results.get("commits_after_ready"))
        method = results.get("commits_after_ready_method")
        if method in ("push", "committer_date"):
            methods[method] = methods.get(method, 0) + 1
    if not prs:
        return None, lacking
    return {"prs": prs, "review_comments": comments, "commits_after_ready": commits, "methods": methods}, lacking


def window_sessions(run: dict) -> int:
    """The window sessions of a run: each entry of `run.window.sessions`, plus a
    `run.window.session` that is set and whose name no entry of that list holds."""
    window = run.get("window")
    if not isinstance(window, dict):
        return 0
    ended = [e for e in as_list(window.get("sessions")) if isinstance(e, dict)]
    current = window.get("session")
    if isinstance(current, dict) and current.get("name") not in {e.get("name") for e in ended}:
        return len(ended) + 1
    return len(ended)


def parks_of(run: dict) -> int:
    """The parks of a run: each entry of `run.parks`, plus a `run.park` that is set."""
    return len(as_list(run.get("parks"))) + (1 if isinstance(run.get("park"), dict) else 0)


def read_orchestrators(root: Path) -> tuple[int, int]:
    """The orchestrator records and their subagent items.

    An orchestrator record is a directory `<root>/orchestrators/<name>/` that
    holds an `orchestrator.json`. A subagent item is an item of that file whose
    `subagent` field is an object. An unreadable file counts as a record with
    no subagent item.
    """
    records, subagents = 0, 0
    base = root / ORCHESTRATORS_DIR
    if not base.is_dir():
        return 0, 0
    for directory in sorted(base.iterdir()):
        path = directory / "orchestrator.json"
        if not path.is_file():
            continue
        records += 1
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        items = data.get("items") if isinstance(data, dict) else None
        if isinstance(items, dict):
            subagents += len([i for i in items.values() if isinstance(i, dict) and isinstance(i.get("subagent"), dict)])
    return records, subagents


def feature_use(records: list[dict], root: Path) -> list[dict]:
    """The `feature_use` list: one `{feature, count}` per feature, in a fixed order."""
    orchestrators, subagents = read_orchestrators(root)
    counts = [
        ("goal runs", len([r for r in records if r["kind"] != "review"])),
        ("review runs", len([r for r in records if r["kind"] == "review"])),
        ("plan reviews", len([r for r in records if r.get("plan_review") and r["plan_review"]["outcome"] == "ran"])),
        ("councils", sum(r["councils"] for r in records)),
        ("window sessions", sum(r["window_sessions"] for r in records)),
        ("parks", sum(r["parks"] for r in records)),
        ("subagent items", subagents),
        ("orchestrator records", orchestrators),
    ]
    return [{"feature": f, "count": n} for f, n in counts]


def read_record(record: Path, state: dict, checkout: str | None, forced: bool, skips: list,
                reprice: bool = False, shared: dict | None = None, price: tuple | None = None,
                live: dict | None = None) -> dict:
    run = state.get("run")
    run = run if isinstance(run, dict) else {}
    listed = as_list(state.get("packages"))
    packages = [p for p in listed if isinstance(p, dict)]
    if len(packages) != len(listed):
        skips.append(f"{record.name}: {len(listed) - len(packages)} package entries dropped — they are not objects")
    if not packages:
        skips.append(f"{record.name}: no packages — the record lists none")

    per_band = {}
    for package in packages:
        band = package.get("band")
        if band not in BANDS:
            skips.append(f"{record.name}/{package.get('id', '?')}: no band — the package records {band!r}")
            band = "unknown"
        counts = per_band.setdefault(band, {"packages": 0, "fix_rounds": 0})
        counts["packages"] += 1
        counts["fix_rounds"] += fixes(package)

    decisions, councils, council_tokens, adversary = read_decisions(record, skips)
    bands = {p.get("id"): (p.get("band") if p.get("band") in BANDS else "unknown") for p in packages}
    reviews, catch, catch_by_band, labels = read_reviews(record, bands, skips)
    priced = price_run(record, state, checkout, forced, skips, reprice, shared, live)
    drafts = read_drafts(run)
    kind = run.get("kind") if isinstance(run.get("kind"), str) and run.get("kind") else "goal"
    path = run.get("path") if run.get("path") in PATHS else None
    results, lacking = read_results(state, kind != "review")
    codex = spend.codex(run, price)
    slices = run.get("slices")
    return {
        "run": record.name,
        "kind": kind,
        "path": path,
        "goal": run.get("goal") if isinstance(run.get("goal"), str) else None,
        "slices": len(slices) if isinstance(slices, list) else None,
        "prs": len([d for d in as_list(state.get("deliverables"))
                    if isinstance(d, dict) and isinstance(d.get("pr_url"), str)]),
        "roots": sorted(sid for sid, _ in spend.run_roots(run)),
        "figure": priced,
        "codex": {"tokens": codex["tokens"], "usd": codex["usd"]},
        "results": results,
        "results_lacking": lacking,
        "run_state": run.get("run_state"),
        "interruption": interruption_of(state),
        "packages": len(packages),
        "by_band": per_band,
        "fix_rounds": sum(fixes(p) for p in packages),
        "red_checks_run": sum(len(red_results(p)) for p in packages),
        "red_checks_passed": sum(red_results(p).count("passed") for p in packages),
        "decisions": decisions,
        "councils": councils,
        "council_tokens": council_tokens,
        "adversary": adversary,
        "escalations": len([e for e in as_list(run.get("escalations"))
                            if not (isinstance(e, dict) and e.get("answer") in UNSEEN_ANSWERS)]),
        "auto_posts": len([e for e in as_list(run.get("escalations"))
                           if isinstance(e, dict) and e.get("answer") in (AUTO_POST, AUTO_NO_FINDINGS)]),
        "compactions": len(as_list(run.get("compactions"))),
        "steps_skipped": read_steps_skipped(record.name, run, skips),
        "steps_substituted": read_steps_substituted(record.name, run, skips),
        "skeptical_reviewers": read_skeptical_reviewers(run),
        "plan_review": read_plan_review(record.name, run, skips),
        "window_sessions": window_sessions(run),
        "parks": parks_of(run),
        "reviews": reviews,
        "catch": catch,
        "catch_by_band": catch_by_band,
        "labels": labels,
        "goal_checks": read_goal_checks(record),
        "usd": priced["usd"],
        "drafts": drafts,
        "untouched_draft_rate": percent(drafts["untouched"], drafts["answered"]),
    }


def naming_of(loaded: list) -> dict:
    """Each root session id, mapped to the `(record, state, role)` of every record that names it."""
    naming = {}
    for record, state in loaded:
        run = state.get("run") if isinstance(state.get("run"), dict) else {}
        for sid, role in spend.run_roots(run):
            naming.setdefault(sid, []).append((record, state, role))
    return naming


def live_figures(loaded: list, overrides: dict, reprice: bool, skips: list) -> dict:
    """Price, in one pass, every root session that a record may price live.

    A record may price live when no `--repo` flag names it and it has no
    stored figure, or `--reprice` is given, or it names a shared session.
    Each session takes the first role in `spend.ROLE_ORDER` that any record
    gives it, so the figure does not depend on the order of the records. One
    pass over all of them counts each message id one time
    (`spend.measure_roots`).
    """
    naming = naming_of(loaded)
    wanted = {}
    for record, state in loaded:
        if record.name in overrides:
            continue
        run = state.get("run") if isinstance(state.get("run"), dict) else {}
        stored = stored_transcript(state).get("usd_list_price")
        stored_ok = isinstance(stored, (int, float)) and not isinstance(stored, bool)
        roots = spend.run_roots(run)
        if stored_ok and not reprice and not any(len(naming[sid]) > 1 for sid, _ in roots):
            continue
        for sid, _ in roots:
            wanted[sid] = naming[sid]
    named = []
    for sid, names in wanted.items():
        role = spend.first_role([role for _, _, role in names])
        since = min(spend.since_of(state.get("run") if isinstance(state.get("run"), dict) else {})
                    for _, state, _ in names)
        named.append((sid, role, since))
    try:
        return spend.measure_roots(named)
    except (OSError, ValueError) as err:
        skips.append(f"could not price the sessions live — {err}")
        return {}


def shared_figures(loaded: list, live: dict, skips: list) -> dict:
    """Every session that two or more records name, mapped to its one figure.

    The figure is the session priced live from its own transcript, or else
    the largest stored `by_session` figure a record holds for it, or None when
    neither exists. One figure per session, so the records cannot disagree.
    """
    shared = {}
    for sid, names in naming_of(loaded).items():
        if len(names) < 2:
            continue
        found = live.get(sid)
        if found is None:
            stored = [stored_session((stored_transcript(state).get("by_session") or {}).get(sid))
                      for _, state, _ in names if isinstance(stored_transcript(state).get("by_session"), dict)]
            stored = [s for s in stored if s is not None]
            found = max(stored, key=lambda s: s["usd"]) if stored else None
        shared[sid] = None if found is None else {"usd": found["usd"], "by_role": found.get("by_role")}
    return shared


def scaled(by_role: dict | None, factor: float) -> dict | None:
    return None if by_role is None else {role: usd * factor for role, usd in by_role.items()}


def attribute(records: list[dict], shared: dict) -> tuple[list, list]:
    """Give each record its attributed cost, so every total counts a session one time.

    A record with a per-session figure gets its own sessions whole, and an
    equal share of each shared session among the records that price it the
    same way. Records with only one opaque stored figure that share a session
    are counted once when they all name the same sessions: the largest
    figure, in equal shares. Otherwise they go out of every total, into the
    `unmeasured` list. Returns the shared-session rows and that list.
    """
    by_name = {r["run"]: r for r in records}
    naming = {}
    for r in records:
        for sid in r["roots"]:
            naming.setdefault(sid, []).append(r["run"])
    shared_ids = {sid for sid, names in naming.items() if len(names) > 1}
    per_counts = {}
    for r in records:
        r["shared_sessions"] = sorted(set(r["roots"]) & shared_ids)
        per = r["figure"]["per_root"]
        if r["usd"] is not None and per is not None:
            for sid in per:
                if sid in shared_ids:
                    per_counts[sid] = per_counts.get(sid, 0) + 1
    for r in records:
        r["usd_attributed"] = None
        r["cost_by_role"] = None
        f = r["figure"]
        if r["usd"] is None:
            continue
        if f["per_root"] is not None:
            usd, roles = 0.0, {}
            for sid, part in f["per_root"].items():
                factor = 1 / per_counts[sid] if sid in shared_ids else 1.0
                usd += part["usd"] * factor
                if roles is not None and part.get("by_role") is not None:
                    for role, value in part["by_role"].items():
                        roles[role] = roles.get(role, 0.0) + value * factor
                else:
                    roles = None
            r["usd_attributed"] = usd
            r["cost_by_role"] = roles
        elif not r["shared_sessions"]:
            r["usd_attributed"] = r["usd"]
            r["cost_by_role"] = f["by_role"]

    # The records with one opaque figure that name a shared session, grouped
    # by the shared sessions that link them.
    opaque = [r for r in records if r["usd"] is not None and r["figure"]["per_root"] is None and r["shared_sessions"]]
    group = {r["run"]: r["run"] for r in opaque}

    def top(name):
        while group[name] != name:
            name = group[name]
        return name

    first = {}
    for r in opaque:
        for sid in r["shared_sessions"]:
            if sid in first:
                group[top(r["run"])] = top(first[sid])
            else:
                first[sid] = r["run"]
    components = {}
    for r in opaque:
        components.setdefault(top(r["run"]), []).append(r)
    unmeasured, how = [], {}
    for members in components.values():
        sids = set().union(*(set(r["shared_sessions"]) for r in members))
        same = len({frozenset(r["roots"]) for r in members}) == 1
        everyone = all(set(naming[sid]) <= {r["run"] for r in members} for sid in sids)
        if same and everyone and not any(per_counts.get(sid) for sid in sids):
            chosen = max(members, key=lambda r: r["usd"])
            for r in members:
                r["usd_attributed"] = chosen["usd"] / len(members)
                r["cost_by_role"] = scaled(chosen["figure"]["by_role"], 1 / len(members))
            for sid in sids:
                how[sid] = ("one stored figure", chosen["usd"])
        else:
            for r in members:
                unmeasured.append({"run": r["run"], "usd": r["usd"]})
            for sid in sids:
                how.setdefault(sid, ("unmeasured", None))

    rows = []
    for sid in sorted(shared_ids):
        found = shared.get(sid)
        counted, usd = how.get(sid, ("once", found["usd"] if found else None))
        if found is not None and counted == "unmeasured":
            counted, usd = "once, unmeasured records left out", found["usd"]
        if counted == "once" and found is None:
            counted = "not priced"
        rows.append({"session_id": sid, "usd": usd, "records": sorted(naming[sid]), "counted": counted})
    return rows, sorted(unmeasured, key=lambda x: x["run"])


def goals_of(records: list[dict], dirs: list[Path]) -> list[dict]:
    """One row per goal record with `run.slices`, with its slice records beside it.

    A slice record belongs to the goal record `<its parent>/<run.goal>`. The
    cost is the sum of the attributed figures, so a session that the records
    share counts once, as in every other total.
    """
    rows = []
    for r, d in zip(records, dirs):
        if not r.get("slices"):
            continue
        members = [m for m, md in zip(records, dirs) if m.get("goal") and md.parent / m["goal"] == d]
        group = [r] + members
        measured = [m["usd_attributed"] for m in group if m["usd_attributed"] is not None]
        usd = sum(measured) if measured else None
        prs = sum(m["prs"] for m in group)
        rows.append({"goal": r["run"], "slices": r["slices"], "records": len(members), "prs": prs, "usd": usd,
                     "usd_per_pr": usd / prs if usd is not None and prs else None,
                     "unmeasured_records": len(group) - len(measured)})
    return rows


def cost_totals(records: list[dict], price: tuple) -> dict:
    """The deduplicated totals: dollars, the cost by role, the gaps, the paths, Codex and the results."""
    measured = [r for r in records if r["usd_attributed"] is not None]
    with_roles = [r for r in measured if r["cost_by_role"] is not None]
    by_role = {}
    for r in with_roles:
        for role, usd in r["cost_by_role"].items():
            by_role[role] = by_role.get(role, 0.0) + usd
    # A slice record is part of its goal: the goal record counts as the one goal run.
    goal = [r for r in records if r["kind"] != "review" and r.get("goal") is None]
    codex_runs = [r for r in records if r["codex"]["tokens"]]
    codex_usd = [r["codex"]["usd"] for r in codex_runs if r["codex"]["usd"] is not None]
    results = [r["results"] for r in records if r["results"]]
    methods = {}
    for res in results:
        for method in res["methods"]:
            methods[method] = methods.get(method, 0) + 1
    interrupted = {"before": {"runs": 0, "unmeasured": 0, "usd": 0.0}, "after": {"runs": 0, "unmeasured": 0, "usd": 0.0},
                   "stages": {}}
    for r in records:
        found = r.get("interruption")
        if not found:
            continue
        group = interrupted[found["group"]]
        group["runs"] += 1
        if r["usd_attributed"] is None:
            group["unmeasured"] += 1  # its cost stays out of `usd`
        else:
            group["usd"] += r["usd_attributed"]
        if found["stage"]:
            interrupted["stages"][found["stage"]] = interrupted["stages"].get(found["stage"], 0) + 1
    return {
        "interrupted": interrupted,
        "red_checks": {"run": sum(r["red_checks_run"] for r in records),
                       "passed": sum(r["red_checks_passed"] for r in records)},
        "usd_total": sum(r["usd_attributed"] for r in measured) if measured else None,
        "cost_by_role": {"runs": len(with_roles), "usd": sum(r["usd_attributed"] for r in with_roles),
                         "by_role": by_role},
        "missing": {
            "path": len([r for r in goal if r["path"] is None]),
            "role_split": len([r for r in records if r["usd"] is not None and r["cost_by_role"] is None
                               and r["usd_attributed"] is not None]),
            "results": sum(r["results_lacking"] for r in records),
        },
        "paths": {"change": len([r for r in goal if r["path"] == "change"]),
                  "investigation": len([r for r in goal if r["path"] == "investigation"]),
                  "none": len([r for r in goal if r["path"] is None])},
        "codex": {"runs": len(codex_runs), "tokens": sum(r["codex"]["tokens"] for r in codex_runs),
                  "usd_per_million": price[0], "usd": sum(codex_usd) if price[0] is not None else None,
                  "unpriced_runs": len(codex_runs) - len(codex_usd), "unmeasured": price[2]},
        "results": {"runs": len(results), "prs": sum(x["prs"] for x in results),
                    "review_comments": sum(x["review_comments"] for x in results),
                    "commits_after_ready": sum(x["commits_after_ready"] for x in results),
                    "methods": methods},
    }


def table(header: list[str], rows: list[list[str]]) -> str:
    widths = [max(len(str(cell)) for cell in column) for column in zip(header, *rows)] if rows else [len(h) for h in header]
    def line(cells, first_left=True):
        parts = []
        for i, cell in enumerate(cells):
            parts.append(str(cell).ljust(widths[i]) if i == 0 and first_left else str(cell).rjust(widths[i]))
        return "  ".join(parts).rstrip()
    return "\n".join([line(header)] + [line(row) for row in rows])


def money(value) -> str:
    return "-" if value is None else f"{value:.2f}"


def rate(part: int, whole: int) -> str:
    # One decimal, because 4 of 32 is 12.5 and `.0f` would resolve that tie by
    # Python's rounding rule rather than by the data.
    return "-" if not whole else f"{100 * part / whole:.1f}%"


def percent(part: int, whole: int) -> str:
    """A whole-number percentage, or `-` when there is nothing to divide by."""
    return "-" if not whole else f"{100 * part / whole:.0f}%"


def run_usd(r: dict) -> str:
    """A run's attributed dollars, `*` when it holds a shared session, or `unmeasured`."""
    if r["usd"] is not None and r["usd_attributed"] is None:
        return "unmeasured"
    return money(r["usd_attributed"]) + ("*" if r["shared_sessions"] and r["usd_attributed"] is not None else "")


def report(records: list[dict], skips: list[str], shared_rows: list | None = None, unmeasured: list | None = None,
           totals: dict | None = None) -> None:
    shared_rows = shared_rows or []
    unmeasured = unmeasured or []
    totals = totals or {}
    print("Runs (* marks a run that holds a shared session: its usd is its share)\n")
    rows = [
        [r["run"], r["kind"], r["path"] or "-", r["packages"], r["fix_rounds"], r["decisions"],
         r["councils"], r["adversary"]["entries"], r["escalations"], r["auto_posts"], r["compactions"],
         sum(r["reviews"].values()), r["untouched_draft_rate"], run_usd(r)]
        for r in records
    ]
    print(table(["run", "kind", "path", "pkgs", "fixes", "decis", "councils", "advers", "escal", "auto",
                 "compact", "reviews", "untouched", "usd"],
                rows))

    stopped = totals.get("interrupted") or {}
    if stopped.get("before", {}).get("runs") or stopped.get("after", {}).get("runs"):
        print("\nInterrupted runs (each shared session counts once)\n")
        print(table(["group", "runs", "unmeasured", "usd"],
                    [[label, stopped[key]["runs"], stopped[key]["unmeasured"], money(stopped[key]["usd"])]
                     for label, key in (("before the hand-over", "before"), ("after the hand-over", "after"))]))
        if stopped["stages"]:
            print("\nStage of the last interruption (records with run.interruptions)\n")
            print(table(["stage", "runs"], [[k, v] for k, v in sorted(stopped["stages"].items())]))

    goals = totals.get("goals") or []
    if goals:
        print("\nGoals with slices (the goal record and its slice records; each shared session counts once)\n")
        rows = [[g["goal"], g["slices"], g["records"], g["prs"], money(g["usd"]), money(g["usd_per_pr"])]
                for g in goals]
        print(table(["goal", "slices", "records", "prs", "usd", "usd per PR"], rows))

    # The project lead's seat against every other role, over the runs whose
    # figure has a role split: a stored total from before the split, or a
    # checkout scan, has none.
    roles = totals.get("cost_by_role") or {"runs": 0, "usd": 0.0, "by_role": {}}
    print(f"\nCost by role (over the {roles['runs']} runs with a role split)\n")
    rows = [[label, money(roles["by_role"][role]), rate(roles["by_role"][role], roles["usd"])]
            for role, label in spend.ROLES.items() if role in roles["by_role"]]
    rows += [[role, money(usd), rate(usd, roles["usd"])] for role, usd in sorted(roles["by_role"].items())
             if role not in spend.ROLES]
    rows.append(["total", money(roles["usd"]), rate(roles["usd"], roles["usd"])])
    print(table(["role", "usd", "share"], rows))
    if roles["runs"]:
        print("\nA stored figure stops at the last `spend.py --write` of its run, so the turns of a window "
              "session after that write are not in it. `--reprice` counts them.")

    if shared_rows:
        print("\nShared sessions (each counts one time in every total)\n")
        rows = [[row["session_id"][:8], money(row["usd"]), row["counted"], ", ".join(row["records"])]
                for row in shared_rows]
        print(table(["session", "usd", "counted", "records"], rows))
    if unmeasured:
        print("\n  unmeasured: " + ", ".join(f"{x['run']} ${x['usd']:.2f}" for x in unmeasured)
              + " — each shares a session that has no per-session figure, so every total here leaves it out")

    # A run's dollars cover the whole run. Nothing in the record attributes
    # them to one package, so a priced run splits its cost evenly over its
    # packages. Read the band columns as an estimate, not a measurement.
    print("\nBy band (cost is the run total split evenly over its packages)\n")
    per_band = {}
    for r in records:
        share = None
        if r["usd_attributed"] is not None and r["packages"]:
            share = r["usd_attributed"] / r["packages"]
        for band, counts in r["by_band"].items():
            total = per_band.setdefault(band, {"packages": 0, "fix_rounds": 0, "usd": 0.0, "priced": 0})
            total["packages"] += counts["packages"]
            total["fix_rounds"] += counts["fix_rounds"]
            if share is not None:
                total["usd"] += share * counts["packages"]
                total["priced"] += counts["packages"]
    order = [b for b in BANDS if b in per_band] + [b for b in sorted(per_band) if b not in BANDS]
    rows = []
    for band in order:
        t = per_band[band]
        mean = f"{t['usd'] / t['priced']:.2f}" if t["priced"] else "-"
        rows.append([band, t["packages"], t["priced"], f"{t['fix_rounds'] / t['packages']:.2f}",
                     money(t["usd"] if t["priced"] else None), mean])
    print(table(["band", "pkgs", "priced", "fixes/pkg", "usd", "usd/pkg"], rows))

    # An adversary entry: did the answer keep the project lead's `Prior:`
    # whole, or change it. An old entry splits a change into in part and
    # overturned. A three-line entry counts it as changed.
    print("\nAdversary councils (one advocate against the project lead's Prior)\n")
    adversary = blank_adversary()
    for r in records:
        for key, value in r["adversary"].items():
            adversary[key] += value
    rows = [
        ["kept whole", adversary["whole"]],
        ["changed in part", adversary["part"]],
        ["overturned", adversary["overturned"]],
        ["changed (three-line entry)", adversary["changed"]],
        ["unparsed", adversary["unparsed"]],
        ["total", adversary["entries"]],
    ]
    print(table(["outcome", "count"], rows))

    # The label totals sit beside each kind's count. An "other" file is no
    # review kind, so its labels are not read, and its cells print `-`.
    print("\nReviews, with the finding labels the reviewers proposed for each kind\n")
    kinds = [name for name, _ in REVIEW_KINDS] + ["other"]
    rows = []
    for kind in kinds:
        row = [kind, sum(r["reviews"][kind] for r in records)]
        if kind == "other":
            row += ["-"] * len(LABELS)
        else:
            row += [sum(r["labels"][kind][name] for r in records) for name in LABELS]
        rows.append(row)
    rows = [row for row in rows if row[1] or row[0] not in RETIRED_KINDS]
    rows.append(["total", sum(sum(r["reviews"].values()) for r in records)]
                + [sum(r["labels"][kind][name] for r in records for kind, _ in REVIEW_KINDS) for name in LABELS])
    print(table(["kind", "count"] + list(LABELS), rows))

    # A review "acted" when its verdict is an action verdict. For a plan review
    # that is the reviewer's verdict, and the project lead may decline every
    # finding, so the Plan reviews section holds what was accepted.
    # That is the whole of what the record states. A review that was
    # accepted and still produced a commit is not counted (§15.57).
    print("\nCatch rate (share of reviews with an action verdict)\n")
    rows = []
    for kind, _ in REVIEW_KINDS:
        total = sum(r["catch"][kind]["reviews"] for r in records)
        if not total and kind in RETIRED_KINDS:
            continue
        acted = sum(r["catch"][kind]["acted"] for r in records)
        blank = sum(r["catch"][kind]["unverdicted"] for r in records)
        rows.append([kind, total, acted, rate(acted, total), blank])
    print(table(["kind", "reviews", "acted", "rate", "unscored"], rows))

    # The goal check is one round with one question (the removed goal check, design §15.176). Zero
    # rows are expected on records from before it, so the table always prints.
    print("\nGoal checks (skeptical-r<n>.md reports with Check: goal)\n")
    rows = [
        ["goal checks run", sum(r["goal_checks"]["run"] for r in records)],
        ["goal checks with a goal miss", sum(r["goal_checks"]["missed"] for r in records)],
        ["blocking findings in those reports", sum(r["goal_checks"]["misses"] for r in records)],
        ["goal checks accepted", sum(r["goal_checks"]["accepted"] for r in records)],
    ]
    print(table(["measure", "count"], rows))

    # A skipped review leaves no file, so it never reaches the catch rate
    # above. This table is what says the absence was by rule (§15.77, §15.174).
    print("\nSteps skipped by rule\n")
    rows = [[step, sum(r["steps_skipped"][step] for r in records)] for step in SKIPPABLE_STEPS]
    rows = [row for row in rows if row[1] or row[0] not in RETIRED_STEPS]
    print(table(["step", "count"], rows))

    # The plan review's own figures come from `run.plan_review`, the project
    # lead's labels and counts. The catch rate above holds the reviewer's verdict.
    plan = plan_review_totals(records)
    print("\nPlan reviews\n")
    rows = [[f"outcome: {o}", n] for o, n in plan["outcomes"].items()]
    rows += [["blocked, waiting for the principal", plan["blocked"]]]
    rows += [[f"skipped, {reason}", n] for reason, n in sorted(plan["skips_by_reason"].items())]
    rows += [[f"skipped by the principal, {reason}", n] for reason, n in sorted(plan["principal_skips_by_reason"].items())]
    rows += [[f"findings: {label}", n] for label, n in plan["labels"].items()]
    rows += [["accepted", plan["accepted"]], ["refactor recommendations", plan["recommendations"]],
             ["tokens", plan["tokens"]]]
    print(table(["measure", "value"], rows))

    # The accepted findings by tag (#212). An approach group that stays near
    # empty, while outside reviewers still find wrong approaches, is the signal
    # to give the approach its own reviewer. `none` is a finding with no tag in
    # a tagged review; the last row holds the reviews from before the tags.
    print("\nPlan review findings by tag\n")
    tags = sorted(set(plan["findings_by_tag"]) | set(plan["accepted_by_tag"]))
    rows = [[tag, plan["findings_by_tag"].get(tag, 0), plan["accepted_by_tag"].get(tag, 0)] for tag in tags]
    rows.append([f"reviews from before the tags: {plan['untagged']['reviews']}", plan["untagged"]["findings"],
                 plan["untagged"]["accepted"]])
    print(table(["tag", "findings", "accepted"], rows))

    # The reviewer of each skeptical round of a review run, with the source of
    # its setting. A round the principal skipped counts apart: no reviewer read it.
    reviewer_rows = [row for r in records for row in r.get("skeptical_reviewers") or []]
    if reviewer_rows:
        print("\nSkeptical reviewers\n")
        groups = {}
        for row in reviewer_rows:
            group = groups.setdefault((row["reviewer"], row["source"]), {"ran": 0, "skipped": 0})
            group["skipped" if row["skipped"] else "ran"] += 1
        print(table(["reviewer", "source", "rounds run", "rounds skipped by the principal"],
                    [[reviewer, source, g["ran"], g["skipped"]] for (reviewer, source), g in sorted(groups.items())]))

    # An older record's replaced step ran, so its report is on disk and the catch rate above
    # counts it. What no other table holds is what the replacement cost: the
    # runner is not a Claude session, so `spend.py` prices none of it (T61).
    replaced = [row for r in records for row in r["steps_substituted"]]
    if replaced:
        print("\nSteps the principal replaced\n")
        groups = {}
        for row in replaced:
            group = groups.setdefault((row["step"], row["replacement"]),
                                       {"count": 0, "usd": 0.0, "unpriced": 0, "tokens": 0})
            group["count"] += 1
            if row["usd"] is None:
                group["unpriced"] += 1
                if row["tokens"] is not None:
                    group["tokens"] += row["tokens"]
            else:
                group["usd"] += row["usd"]
        rows = []
        for (step, replacement), group in sorted(groups.items()):
            if group["unpriced"] == group["count"]:
                cost = "unmeasured"
            elif group["unpriced"]:
                cost = f"{money(group['usd'])} + unmeasured"
            else:
                cost = money(group["usd"])
            tokens = group["tokens"] or "-"
            rows.append([step, replacement, group["count"], cost, tokens])
        print(table(["step", "replacement", "count", "usd", "tokens"], rows))

    per_band = fold_catch_by_band([r["catch_by_band"] for r in records])
    if any(per_band[band]["reviews"] for band in per_band):
        print("\nPackage reviews by band, from records written before T58\n")
        order = [b for b in BANDS if b in per_band] + [b for b in sorted(per_band) if b not in BANDS]
        rows = [[band, per_band[band]["reviews"], per_band[band]["acted"],
                 rate(per_band[band]["acted"], per_band[band]["reviews"]),
                 per_band[band]["unverdicted"]] for band in order]
        print(table(["band", "reviews", "acted", "rate", "unscored"], rows))

    # Codex is priced apart from the Claude cost, from the machine file's
    # `Codex price` section, and never enters the Claude total.
    codex = totals.get("codex") or {}
    print("\nCodex (priced apart from the Claude cost)\n")
    codex_usd = money(codex.get("usd")) if codex.get("usd") is not None else "unmeasured"
    rows = [["runs with Codex tokens", codex.get("runs", 0)], ["tokens", codex.get("tokens", 0)],
            ["usd per million", money(codex.get("usd_per_million"))], ["usd", codex_usd],
            ["runs with tokens and no price", codex.get("unpriced_runs", 0)]]
    print(table(["measure", "value"], rows))
    if codex.get("usd") is None and codex.get("unmeasured"):
        print(f"  {codex['unmeasured']}")

    # Read from GitHub at the close of each run (`spend.py --results`).
    res = totals.get("results") or {}
    print("\nResults (per PR after the hand-over)\n")
    rows = [[r["run"], r["results"]["prs"], r["results"]["review_comments"], r["results"]["commits_after_ready"]]
            for r in records if r["results"]]
    rows.append(["total", res.get("prs", 0), res.get("review_comments", 0), res.get("commits_after_ready", 0)])
    print(table(["run", "prs", "comments by a person", "commits after ready"], rows))
    methods = res.get("methods") or {}
    print(f"  commits after ready from the push record: {methods.get('push', 0)} runs; from committer dates, "
          f"an estimate: {methods.get('committer_date', 0)} runs")

    paths = totals.get("paths") or {}
    print("\nPaths (goal runs)\n")
    print(table(["path", "runs"], [[p, paths.get(p, 0)] for p in ("change", "investigation", "none")]))

    missing = totals.get("missing") or {}
    print("\nFields old records lack\n")
    print(table(["field", "count"], [["path (goal runs)", missing.get("path", 0)],
                                     ["role split (priced runs)", missing.get("role_split", 0)],
                                     ["results (PRs of goal runs)", missing.get("results", 0)]]))

    print("\nTotals\n")
    priced = [r["usd_attributed"] for r in records if r["usd_attributed"] is not None]
    councils = sum(r["councils"] for r in records)
    council_tokens = sum(r["council_tokens"] for r in records)
    rows = [
        ["runs", len(records)],
        ["runs priced", len(priced)],
        ["packages", sum(r["packages"] for r in records)],
        ["fix rounds", sum(r["fix_rounds"] for r in records)],
        ["red checks run", sum(r["red_checks_run"] for r in records)],
        ["red checks passed", sum(r["red_checks_passed"] for r in records)],
        ["decisions", sum(r["decisions"] for r in records)],
        ["councils", councils],
        ["council tokens", council_tokens],
        ["adversary entries", adversary["entries"]],
        ["escalations", sum(r["escalations"] for r in records)],
        ["auto posts", sum(r["auto_posts"] for r in records)],
        ["compactions", sum(r["compactions"] for r in records)],
        ["untouched-draft rate", percent(sum(r["drafts"]["untouched"] for r in records),
                                         sum(r["drafts"]["answered"] for r in records))],
        ["usd, priced runs", money(sum(priced) if priced else None)],
        ["usd per priced run", money(sum(priced) / len(priced) if priced else None)],
        ["runs unmeasured", len(unmeasured)],
        ["codex tokens", codex.get("tokens", 0)],
        ["codex usd", codex_usd],
    ]
    print(table(["measure", "value"], rows))

    print("\nFeature use\n")
    print(table(["feature", "count"], [[f["feature"], f["count"]] for f in totals.get("feature_use", [])]))

    if skips:
        print("\nSkipped\n")
        for line in skips:
            print(f"  {line}")


# A directory crew fills with something other than a record. A target repo, an
# IC's worktree and a review worktree each hold a whole checkout, so a fixture
# `state.json` anywhere inside one would otherwise read as a run.
NOT_A_RECORD = ("checkout", "worktrees", "review-worktrees", ".git")

# The review queue, removed in design §15.138, kept its files in
# `<record-root>/queue/`: a small record per queued PR and the full clones of
# the repos it read. Old files can still be there, and none is a goal run. Only the top-level `queue/` is skipped, so a goal that has its own
# `queue` directory deeper down is still read.
QUEUE_DIR = "queue"

# An orchestrator record (`skills/orchestrator/references/orchestrator-record.md`)
# lives in `<record-root>/orchestrators/<name>/`. It is not a goal run, so the
# walk never goes into the top-level `orchestrators/` directory.
ORCHESTRATORS_DIR = "orchestrators"


def is_record(state_path: Path) -> bool:
    """`True` when this `state.json` is a run record, not some other file.

    A record is proved by `charter.md` beside it, or by a `run` object with a
    `run_state` (`record-format.md`). A file that parses as neither is still a
    record here, so `main` names it in the Skipped block instead of dropping
    it in silence.
    """
    if (state_path.parent / "charter.md").is_file():
        return True
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return True
    if not isinstance(state, dict):
        return True
    run = state.get("run")
    return isinstance(run, dict) and run.get("run_state") is not None


def candidates(root: Path) -> list[Path]:
    """Every goal record under the record root.

    The root is scanned recursively for a `state.json`, because a record does
    not always sit one level down: a run launched with its own
    `CREW_RECORD_ROOT` nests under the directory that launched it
    (`record-format.md`). One directory with a `state.json` is one record.

    Two rules keep a file that is not a record out. The walk never descends
    into a directory `NOT_A_RECORD` names, so nothing inside a checkout or a
    worktree is read at all, and neither is `<root>/queue/` or
    `<root>/orchestrators/`. `is_record` then
    checks the shape of each `state.json` the walk does reach.
    """
    found = []
    stack = [root]
    while stack:
        directory = stack.pop()
        try:
            children = sorted(directory.iterdir())
        except OSError:
            continue
        for child in children:
            if child.is_dir():
                if child.name in NOT_A_RECORD:
                    continue
                if directory == root and child.name in (QUEUE_DIR, ORCHESTRATORS_DIR):
                    continue
                stack.append(child)
            elif child.name == "state.json" and is_record(child):
                found.append(directory)
    return sorted(found)


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(description="Print crew statistics over every record.")
    parser.add_argument("--record-root", help="the record root; default $CREW_RECORD_ROOT or ~/.claude/crew/")
    parser.add_argument("--repo", action="append", default=[], metavar="SLUG=CHECKOUT",
                        help="price this run from this checkout, when the record names none; repeatable")
    parser.add_argument("--reprice", action="store_true",
                        help="ignore every stored spend.transcript and price each run from its own sessions")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON instead of tables")
    args = parser.parse_args(argv)

    root = Path(args.record_root or os.environ.get("CREW_RECORD_ROOT") or Path.home() / ".claude" / "crew").expanduser()
    if not root.is_dir():
        sys.exit(f"no record root at {root}")

    overrides = {}
    for item in args.repo:
        if "=" not in item:
            sys.exit(f"--repo wants SLUG=CHECKOUT, got {item}")
        slug, checkout = item.split("=", 1)
        overrides[slug] = checkout

    skips: list[str] = []
    loaded = []
    for record in candidates(root):
        try:
            state = json.loads((record / "state.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as err:
            skips.append(f"{record.name}: unreadable state.json — {err}")
            continue
        if not isinstance(state, dict):
            skips.append(f"{record.name}: unreadable state.json — it holds a {type(state).__name__}, not an object")
            continue
        loaded.append((record, state))

    # Pass 1, from the record fields alone: the sessions that two or more
    # records name, each priced one time.
    live = live_figures(loaded, overrides, args.reprice, skips)
    shared = shared_figures(loaded, live, skips)
    price = spend.codex_price()

    records, dirs = [], []
    for record, state in loaded:
        run = state.get("run")
        stored_repo = state.get("repo") or (run.get("repo") if isinstance(run, dict) else None)
        forced = record.name in overrides
        checkout = overrides.get(record.name) or stored_repo
        # One malformed record must not take the other ten down with it.
        try:
            read = read_record(record, state, checkout, forced, skips, args.reprice, shared, price, live)
        except (AttributeError, KeyError, TypeError, ValueError) as err:
            skips.append(f"{record.name}: unreadable record — {type(err).__name__}: {err}")
            continue
        records.append(read)
        dirs.append(record)

    if not records:
        sys.exit(f"no records under {root}")

    shared_rows, unmeasured = attribute(records, shared)
    totals = cost_totals(records, price)
    totals["goals"] = goals_of(records, dirs)
    totals["feature_use"] = feature_use(records, root)
    for r in records:
        del r["figure"]
    if args.json:
        print(json.dumps(dict({"record_root": str(root), "records": records,
                               "plan_reviews": plan_review_totals(records),
                               "shared_sessions": shared_rows, "unmeasured": unmeasured},
                              **totals, skipped=skips), indent=2))
    else:
        report(records, skips, shared_rows, unmeasured, totals)


if __name__ == "__main__":
    main(sys.argv[1:])
