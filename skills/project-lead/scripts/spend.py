#!/usr/bin/env python3
"""Price a crew run from its own transcripts: its project-lead session, and
every subagent and teammate that session spawned.

usage: spend.py <record-dir> <checkout-path> [--write] [--results]

Sums usage per model family and per role, and prints both tables and the
Codex line. With `--write`, stores the result in `state.json` as
`run.spend.transcript` and `run.spend.codex`. This is the only count that
includes the project lead's own session and the IC teammates. With `--results`
as well, it reads the two result counts of each
deliverable's PR from GitHub and stores them as `deliverables[].results`
(below). `record-format.md` owns every field.

**The run's own sessions are the window.** `run.session_ids` in `state.json`
names them, and `run.review_session_ids` names each headless skeptical review
the run started (`review-run.py` writes the ids), and each plan review that a
Claude reviewer ran (`plan-review.py` writes those ids).
`run.park.waiter` and each `run.parks[].waiter` name the waiter session of a
park (`park.md`). `run.window.session` and each `run.window.sessions[]` name
a window session (`crew:delivered-window`).
Claude Code writes each session as `<session-id>.jsonl` with its subagents
and its in-process teammates under `<session-id>/`. So a run is priced by
that subtree, wherever it sits under `~/.claude/projects/` (and
under `$CLAUDE_CONFIG_DIR/projects/` when that variable is set). Two runs that
share one checkout are then priced apart, which the checkout window could not
do.

**A split-pane teammate is its own session, outside that subtree.** Under
`--teammate-mode tmux` or `iterm2` it writes a top-level transcript whose
entries carry `teamName: session-<first 8 characters of the lead's session
id>`. So each transcript modified since `run.created_at` whose team name
matches a project-lead or window session of the run is priced too, with its
own subtree. Its id never goes in `run.session_ids`: `hooks/session-end.py`
marks the whole run `interrupted` when an id there ends.

**Each transcript gets one role.** A root session takes the role of the field
that names it: `project_lead`, `reviewer`, `waiter` or `window`, and the first
field wins for an id that two fields name. A file under a reviewer root is
`reviewer`. Any other subagent or teammate is `plan_phase` when its `.meta.json`
names `crew:plan-phase` or its name starts with `plan-phase`, `ic` when its
`.meta.json` names `crew:ic` or `crew:ic-instructions` or its name starts with
`ic-`, and `other_subagent` otherwise. `plan_phase` is never a root role. A
split-pane teammate takes its role from its `agentName`, and its subtree takes
the same role, except under a plan-phase teammate: there only the teammate's
own transcript is `plan_phase`, and its lookups are `other_subagent`. A lookup that an
in-process IC starts names no parent, so it is `other_subagent`.

**A message id counts one time.** A resumed session can copy the earlier
history, so two roots can hold one message. It belongs to the root that
`rank` puts first: the first role in `ROLE_ORDER`, then the earliest first
timestamp of the root's own transcript, then the session id. `by_session`
and `by_role` count it there and nowhere else.

**The checkout is the fallback**, for a record written before
`run.session_ids` existed or one whose sessions wrote no transcript. It reads
`~/.claude/projects/<escaped checkout path>/**/*.jsonl` and counts every
session that ran from that directory, the run's own or not. The start time is
`run.created_at`, which `crew-record.py init` writes; files last modified
before it are skipped. That count has no role split and no per-session split.

**Codex is priced apart.** The tokens come from three sources:
`run.plan_review.tokens`, the Codex tokens of every plan review attempt; the
`codex_tokens` of each `run.review_reviewers` round, the Codex tokens of a
review run's skeptical rounds; and, in an older record, the `usage.tokens`
of each `run.steps_substituted` entry whose `replacement` names Codex and
whose `usage` has no `usd`. The price is the `## Codex price` section of the
machine file, `~/.claude/crew/config.md`: one number, US dollars
per million tokens. With no price the line gives the tokens and says the
cost is not measured. The Codex cost never enters `usd_list_price`.

**`--results` reads each PR once, at the close.** It counts the review
comments by a person (inline comments, reviews with a body and conversation
comments, with no bot and no comment that carries crew's `<!-- pr-review:`
marker) and the commits pushed after the PR went ready. The push times come
from the repo activity API; when it gives none, the committer dates count,
and `commits_after_ready_method` says which. A review run reads none.

**A goal split into slices is one goal** (jerridan/crew#205). On a goal
record with `run.slices`, the script prints one more block after its tables:
the slices, the slice records found beside it (`<parent>/<record>`), their
PRs, and the cost of the goal record's roots and every slice record's roots,
priced together through `measure_roots`, so a session that several of the
records name counts once. It gives the cost per PR, and one line for each
slice whose record does not exist yet. `--write` stores only this record's
own figure, so `crew-stats.py` counts no slice twice.

The write takes `state.json.lock`, the lock `crew-record.py` takes, reads
`state.json` again, and changes only the fields above.

Prices are USD per million tokens at Anthropic list price, by model family,
or by version when a version has its own price. Haiku 5.5 has two prices by
the prompt length of the request: the higher price when the input, the cache
writes and the cache reads together are over 100,000 tokens. Cache writes are
priced by TTL. Update the table when prices change.
"""

from __future__ import annotations

import datetime
import fcntl
import glob
import json
import os
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

PRICE = {  # input, 5m cache write, 1h cache write, cache read, output
    # A version gets its own row when its price differs from its family's.
    # `family()` takes the first match, so it goes above the family row.
    "fable-5-2": (8, 10, 16, 0.2, 40),
    "fable": (10, 12.5, 20, 0.25, 50),
    "opus-5-6": (4, 5, 8, 0.2, 20),
    "opus-5-5": (4, 5, 8, 0.2, 20),
    "opus": (5, 6.25, 10, 0.5, 25),
    "sonnet-5-6": (2, 2.5, 4, 0.1, 10),
    "sonnet-5-5": (2, 2.5, 4, 0.1, 10),
    "sonnet": (2, 2.5, 4, 0.2, 10),
    "haiku-5-5": (0.1, 0.125, 0.2, 0.01, 0.5),
    "haiku": (1, 1.25, 2, 0.1, 5),
}
# The price of a request whose prompt is over the limit, by row.
LONG_PROMPT = 100_000
LONG_PRICE = {"haiku-5-5": (0.5, 0.625, 1, 0.05, 2.5)}

# The roles of a priced transcript, in report order, with their labels.
ROLES = {
    "project_lead": "project lead",
    "plan_phase": "plan phase",
    "ic": "IC",
    "other_subagent": "other subagent",
    "reviewer": "reviewer",
    "window": "window session",
    "waiter": "waiter",
}
IC_TYPES = ("crew:ic", "crew:ic-instructions")
PLAN_PHASE_TYPE = "crew:plan-phase"
# Roots whose sessions dispatch split-pane teammates.
DISPATCHING = ("project_lead", "window")


def family(model: str) -> str:
    for name in PRICE:
        if name in (model or ""):
            return name
    return "opus"


# A session id is a UUID. Checked before it reaches a glob, because `*`, `?`
# or `[` in a hand-edited `state.json` would otherwise match transcripts this
# run never wrote.
SESSION_ID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def project_roots() -> list[Path]:
    roots = [Path.home() / ".claude" / "projects"]
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR")
    if config_dir:
        roots.append(Path(config_dir) / "projects")
    return [r for r in roots if r.is_dir()]


def project_dirs(checkout: str) -> list[Path]:
    # Claude Code names the transcript directory by replacing every
    # non-alphanumeric character of the absolute checkout path with "-".
    escaped = re.sub(r"[^A-Za-z0-9]", "-", os.path.abspath(checkout))
    found = []
    for root in project_roots():
        candidate = (root / escaped).resolve()
        if candidate.is_dir() and candidate not in found:
            found.append(candidate)
    return found


def own_files(session_id: str, roots: list[Path]) -> list[Path]:
    """The top-level transcript of one session, `<session-id>.jsonl`."""
    found = []
    for root in roots:
        found.extend(sorted(root.glob(f"**/{session_id}.jsonl")))
    return found


def subtree_files(session_id: str, roots: list[Path]) -> list[Path]:
    """Every transcript under `<session-id>/`: its subagents and its in-process teammates."""
    found = []
    for root in roots:
        found.extend(sorted(root.glob(f"**/{session_id}/**/*.jsonl")))
    return found


def session_files(session_ids, roots: list[Path]) -> list[Path]:
    """Every transcript the named sessions wrote, wherever they ran.

    A session writes `<session-id>.jsonl`, and its subagents and its in-process
    teammates write under `<session-id>/`. That subtree is the whole run and
    nothing else, so it prices a run that shares a checkout with another one.
    A session id that names no file contributes nothing.
    """
    found = []
    for session_id in session_ids or []:
        if not isinstance(session_id, str) or not SESSION_ID.match(session_id):
            continue
        found.extend(own_files(session_id, roots) + subtree_files(session_id, roots))
    unique = []
    for path in found:
        resolved = path.resolve()
        if resolved not in unique:
            unique.append(resolved)
    return unique


def team_header(path: Path) -> tuple[str | None, str | None]:
    """`(teamName, agentName)` from a split-pane teammate's transcript.

    A split-pane teammate writes its own top-level transcript, and every
    entry after the first few settings lines carries both:
    `teamName` is `session-<the first 8 characters of the lead's session id>`.
    `hooks/pre-compact.py` reads it the same way.
    """
    try:
        with open(path, encoding="utf-8", errors="ignore") as handle:
            for n, line in enumerate(handle):
                if n >= 50:
                    return None, None
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                if isinstance(entry, dict) and entry.get("teamName"):
                    return entry["teamName"], entry.get("agentName")
    except OSError:
        return None, None
    return None, None


def team_name(path: Path) -> str | None:
    """The `teamName` a teammate's transcript carries, or None."""
    return team_header(path)[0]


def teammates(session_id: str, roots: list[Path], since: float) -> list[tuple[Path, str | None]]:
    """The top-level transcripts of the split-pane teammates one session spawned.

    A teammate is a top-level session, so only files one directory deep are
    read, and only those modified since the run began. Each comes with its
    `agentName`.
    """
    team = f"session-{session_id[:8]}"
    found = []
    for root in roots:
        for path in sorted(root.glob("*/*.jsonl")):
            if path.name == f"{session_id}.jsonl":
                continue
            try:
                if path.stat().st_mtime < since:
                    continue
            except OSError:
                continue
            name, agent = team_header(path)
            if name == team:
                found.append((path, agent))
    return found


def teammate_files(session_ids, roots: list[Path], since: float) -> list[Path]:
    """The transcripts of split-pane teammates the named sessions spawned, with their subtrees."""
    found = []
    for s in session_ids or []:
        if isinstance(s, str) and SESSION_ID.match(s):
            for path, _ in teammates(s, roots, since):
                found.append(path)
                found.extend(sorted(path.with_suffix("").glob("**/*.jsonl")))
    return found


def waiter_ids(run: dict) -> list:
    """The session id of the waiter of `run.park` and of each `run.parks` entry.

    A waiter is a session of the run that `crew-step.py park` started, so it
    is this run's cost. Its id never goes in `run.session_ids`, and another
    session can stop it, so this is the only place that names it.
    """
    parks = [run.get("park")] + (run.get("parks") if isinstance(run.get("parks"), list) else [])
    found = []
    for park in parks:
        waiter = park.get("waiter") if isinstance(park, dict) else None
        if isinstance(waiter, dict) and isinstance(waiter.get("session_id"), str):
            found.append(waiter["session_id"])
    return found


def window_ids(run: dict) -> list:
    """The session id of `run.window.session` and of each `run.window.sessions` entry.

    `window-watch.py` writes them. A slot taken with `claim` has no id.
    """
    window = run.get("window")
    if not isinstance(window, dict):
        return []
    entries = [window.get("session")] + (window.get("sessions") if isinstance(window.get("sessions"), list) else [])
    return [e["session_id"] for e in entries if isinstance(e, dict) and isinstance(e.get("session_id"), str)]


def run_roots(run) -> list[tuple[str, str]]:
    """Every root session the record names, once each, as `(session id, role)`.

    The first field that names an id gives its role: `session_ids`, then
    `review_session_ids`, then the waiters, then the window sessions. An id
    that is not a UUID is no session.
    """
    run = run if isinstance(run, dict) else {}
    named = []
    for key, role in (("session_ids", "project_lead"), ("review_session_ids", "reviewer")):
        value = run.get(key)
        if isinstance(value, list):
            named.extend((i, role) for i in value)
    named.extend((i, "waiter") for i in waiter_ids(run))
    named.extend((i, "window") for i in window_ids(run))
    roots = {}
    for sid, role in named:
        if isinstance(sid, str) and SESSION_ID.match(sid) and sid not in roots:
            roots[sid] = role
    return list(roots.items())


def subagent_role(path: Path) -> str:
    """`plan_phase`, `ic` or `other_subagent`, from the `.meta.json` beside a subagent transcript.

    A lookup that the plan phase starts has `spawnDepth` 1 and a lookup type,
    so it stays `other_subagent`.
    """
    try:
        meta = json.loads(path.with_suffix(".meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "other_subagent"
    if not isinstance(meta, dict):
        return "other_subagent"
    types = [meta.get(k) for k in ("customAgentType", "spawnedAgentType", "agentType")]
    name = meta.get("name")
    if PLAN_PHASE_TYPE in types or (isinstance(name, str) and name.startswith("plan-phase")):
        return "plan_phase"
    if any(t in IC_TYPES for t in types) or (isinstance(name, str) and name.startswith("ic-")):
        return "ic"
    return "other_subagent"


def root_tagged(session_id: str, role: str, roots: list[Path], since: float) -> list[tuple[Path, str]]:
    """The transcripts of one root session, each with its role."""
    tagged = [(p, role) for p in own_files(session_id, roots)]
    for path in subtree_files(session_id, roots):
        tagged.append((path, "reviewer" if role == "reviewer" else subagent_role(path)))
    if role in DISPATCHING:
        for path, agent in teammates(session_id, roots, since):
            if isinstance(agent, str) and agent.startswith("plan-phase"):
                # Only the teammate's own transcript is the plan phase. Its lookups are not.
                tagged.append((path, "plan_phase"))
                tagged.extend((p, "other_subagent") for p in sorted(path.with_suffix("").glob("**/*.jsonl")))
                continue
            mate = "ic" if isinstance(agent, str) and agent.startswith("ic-") else "other_subagent"
            tagged.append((path, mate))
            tagged.extend((p, mate) for p in sorted(path.with_suffix("").glob("**/*.jsonl")))
    return tagged


def since_of(run: dict) -> float:
    created = run.get("created_at") if isinstance(run, dict) else None
    if isinstance(created, str):
        try:
            return datetime.datetime.fromisoformat(created.replace("Z", "+00:00")).timestamp()
        except ValueError:
            pass
    return 0.0


def root_found(session_id: str, roots: list[Path] | None = None) -> bool:
    """True when the root session's own transcript exists."""
    return bool(own_files(session_id, project_roots() if roots is None else roots))


def run_tagged(state: dict) -> list[tuple[Path, str, str]]:
    """Every transcript of this run, as `(path, role, root session id)`.

    Only a root whose own transcript exists is read. Each file comes once,
    with the first root and role that found it.
    """
    run = state.get("run")
    run = run if isinstance(run, dict) else {}
    roots = project_roots()
    since = since_of(run)
    seen = set()
    tagged = []
    for sid, role in run_roots(run):
        if not root_found(sid, roots):
            continue
        for path, file_role in root_tagged(sid, role, roots, since):
            resolved = path.resolve()
            if resolved not in seen:
                seen.add(resolved)
                tagged.append((resolved, file_role, sid))
    return tagged


def run_files(state: dict) -> list[Path]:
    """The transcripts of this run's own sessions, or an empty list.

    A skeptical review is a separate headless session, so its id sits in
    `run.review_session_ids` and never in `run.session_ids`: the `SessionEnd`
    hook reads the latter and would mark the whole run interrupted when the
    review ended. It is still this run's cost, so it
    is priced here. So is the waiter of each park (`waiter_ids`), each window
    session (`window_ids`), and each split-pane teammate a lead session
    spawned, found by its team name. Each id is priced once.
    """
    return [path for path, _, _ in run_tagged(state)]


def stamp(entry: dict) -> float | None:
    """The entry's own wall-clock time, or None when it carries none."""
    value = entry.get("timestamp")
    if not value:
        return None
    try:
        return datetime.datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


# The order of the root roles. `run_roots` gives an id that two fields name
# the first of these roles, and `rank` puts a message that two roots hold in
# the root that comes first.
ROLE_ORDER = ("project_lead", "reviewer", "waiter", "window")


def first_role(roles) -> str:
    """The role of a session that several fields or records name: the first in `ROLE_ORDER`."""
    known = [r for r in roles if r in ROLE_ORDER]
    return min(known, key=ROLE_ORDER.index) if known else next(iter(roles))


def root_start(session_id: str, roots: list[Path]) -> float:
    """The first timestamp in a root session's own transcript, or infinity when it has none."""
    for path in own_files(session_id, roots):
        try:
            with open(path, encoding="utf-8", errors="ignore") as handle:
                for n, line in enumerate(handle):
                    if n >= 200:
                        break
                    try:
                        at = stamp(json.loads(line))
                    except (ValueError, AttributeError):
                        continue
                    if at is not None:
                        return at
        except OSError:
            continue
    return float("inf")


def rank(session_id: str, role: str, roots: list[Path]) -> tuple:
    """The fixed order of root sessions: the role in `ROLE_ORDER`, then the
    first timestamp of the session's own transcript, then the session id.

    A message id that two roots hold belongs to the root that comes first.
    The order depends on no record and no field order, so `spend.py` and
    `crew-stats.py` put a message in the same root.
    """
    position = ROLE_ORDER.index(role) if role in ROLE_ORDER else len(ROLE_ORDER)
    return position, root_start(session_id, roots), session_id


def read_messages(tagged, since: float = 0.0, until: float | None = None, ranks: dict | None = None) -> dict:
    """Every assistant message in the files, keyed by its own id.

    `tagged` is a list of `(path, role, root)`. `since` drops a whole file
    whose last modification is older than it. `until`, when given, closes the
    window at the entry level: an entry stamped after it is dropped, and so is
    one stamped before `since`. An entry that carries no timestamp stays,
    because nothing places it. One message can appear in two files, and it
    counts once. With `ranks`, a map of root to `rank`, the copy in the root
    that comes first wins. Inside one root, or with no `ranks`, the largest
    copy wins. The winning copy keeps its file's role and root.
    """
    messages = {}
    for f, role, root in tagged:
        f = str(f)
        if since and os.path.getmtime(f) < since:
            continue
        with open(f, encoding="utf-8") as handle:
            for line in handle:
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                msg = entry.get("message") or {}
                usage = msg.get("usage")
                if entry.get("type") != "assistant" or not usage:
                    continue
                if until is not None:
                    at = stamp(entry)
                    if at is not None and not since <= at <= until:
                        continue
                key = msg.get("id") or (f, entry.get("uuid"))
                cache = usage.get("cache_creation") or {}
                w5 = cache.get("ephemeral_5m_input_tokens", 0) if cache else usage.get("cache_creation_input_tokens", 0)
                rec = (
                    family(msg.get("model")),
                    usage.get("input_tokens", 0),
                    w5,
                    cache.get("ephemeral_1h_input_tokens", 0),
                    usage.get("cache_read_input_tokens", 0),
                    usage.get("output_tokens", 0),
                    role,
                    root,
                )
                old = messages.get(key)
                if old is None:
                    messages[key] = rec
                elif ranks and old[7] != root and old[7] in ranks and root in ranks:
                    if ranks[root] < ranks[old[7]]:
                        messages[key] = rec
                elif sum(rec[1:6]) > sum(old[1:6]):
                    messages[key] = rec
    return messages


def price_files(paths, since: float = 0.0, until: float | None = None) -> dict:
    """Price every assistant message in the named transcript files, by model family."""
    return totals_of(read_messages([(p, None, None) for p in paths], since, until))


def usd_of(rec) -> float:
    """The dollars of one request. Its prompt is the input, the cache writes and the cache reads."""
    p = PRICE[rec[0]]
    if sum(rec[1:5]) > LONG_PROMPT:
        p = LONG_PRICE.get(rec[0], p)
    return (rec[1] * p[0] + rec[2] * p[1] + rec[3] * p[2] + rec[4] * p[3] + rec[5] * p[4]) / 1e6


def totals_of(messages: dict, index: int = 0) -> dict:
    """Sum the messages into rows, keyed by the field at `index`: 0 the family, 6 the role."""
    totals = {}
    for rec in messages.values():
        t = totals.setdefault(rec[index], {"messages": 0, "input": 0, "cache_write_5m": 0, "cache_write_1h": 0,
                                           "cache_read": 0, "output": 0, "usd": 0.0})
        t["messages"] += 1
        t["input"] += rec[1]
        t["cache_write_5m"] += rec[2]
        t["cache_write_1h"] += rec[3]
        t["cache_read"] += rec[4]
        t["output"] += rec[5]
        t["usd"] += usd_of(rec)
    return totals


def measure(tagged, ranks: dict | None = None) -> dict:
    """Price tagged transcripts: `{by_model, by_role, by_session}`.

    `by_session` is keyed by root session id, each `{role, usd, by_role}`,
    with `by_role` mapping a role to dollars. Each message id counts once, in
    the root that `ranks` puts first.
    """
    messages = read_messages(tagged, ranks=ranks)
    by_session = {}
    for rec in messages.values():
        entry = by_session.setdefault(rec[7], {"role": None, "usd": 0.0, "by_role": {}})
        usd = usd_of(rec)
        entry["usd"] += usd
        entry["by_role"][rec[6]] = entry["by_role"].get(rec[6], 0.0) + usd
    return {"by_model": totals_of(messages), "by_role": totals_of(messages, 6), "by_session": by_session}


def measure_run(state: dict) -> dict | None:
    """`measure` over the run's own transcripts, with each root's role, or None when none exist."""
    tagged = run_tagged(state)
    if not tagged:
        return None
    roles = dict(run_roots(state.get("run")))
    roots = project_roots()
    measured = measure(tagged, {sid: rank(sid, role, roots) for sid, role in roles.items()})
    for sid, entry in measured["by_session"].items():
        entry["role"] = roles.get(sid)
    measured["files"] = len(tagged)
    return measured


def measure_roots(named) -> dict:
    """Price many root sessions together: `{session id: {role, usd, by_role}}`.

    `named` is a list of `(session id, role, since)`. Only a root whose own
    transcript exists is priced, and it maps to a figure even when another
    root owns every message it holds. Each message id counts once over all of
    them, in the root that `rank` puts first. `crew-stats.py` prices every
    live root of every record through one call, so a message that the roots
    of two records hold counts once in its totals.
    """
    roots = project_roots()
    tagged, ranks, seen = [], {}, set()
    for session_id, role, since in named:
        if session_id in ranks or not root_found(session_id, roots):
            continue
        ranks[session_id] = rank(session_id, role, roots)
        for path, file_role in root_tagged(session_id, role, roots, since):
            resolved = path.resolve()
            if resolved not in seen:
                seen.add(resolved)
                tagged.append((resolved, file_role, session_id))
    by_session = measure(tagged, ranks)["by_session"] if tagged else {}
    roles = {session_id: role for session_id, role, _ in named}
    return {session_id: {"role": roles[session_id],
                         "usd": by_session.get(session_id, {}).get("usd", 0.0),
                         "by_role": by_session.get(session_id, {}).get("by_role", {})}
            for session_id in ranks}


def collect(dirs: list[Path], since: float, until: float | None = None) -> dict:
    """Price every transcript under the checkout's project directories.

    Pass `until` to price one run of several that share a checkout; leave it
    out to price everything since `since`, which is what this script's own
    command line does.
    """
    paths = []
    for d in dirs:
        paths.extend(glob.glob(str(d / "**" / "*.jsonl"), recursive=True))
    return price_files(paths, since, until)


def start_time(record: Path, state: dict) -> float:
    created = (state.get("run") or {}).get("created_at")
    if created:
        return datetime.datetime.fromisoformat(created.replace("Z", "+00:00")).timestamp()
    return (record / "charter.md").stat().st_mtime


def report(totals: dict) -> tuple[float, int]:
    """Print one row per model family, and return the dollars and the tokens."""
    print(f"{'model':10} {'msgs':>5} {'input':>9} {'w5m':>10} {'w1h':>10} {'read':>12} {'output':>8} {'usd':>8}")
    grand = 0.0
    total_tokens = 0
    for fam, t in sorted(totals.items(), key=lambda kv: -kv[1]["usd"]):
        print(f"{fam:10} {t['messages']:5d} {t['input']:9d} {t['cache_write_5m']:10d} {t['cache_write_1h']:10d} {t['cache_read']:12d} {t['output']:8d} {t['usd']:8.2f}")
        grand += t["usd"]
        total_tokens += t["input"] + t["cache_write_5m"] + t["cache_write_1h"] + t["cache_read"] + t["output"]
    print(f"total ${grand:.2f}  tokens {total_tokens}")
    return grand, total_tokens


def report_roles(by_role: dict, grand: float) -> None:
    """Print one row per role, with its share of the Claude cost."""
    print(f"\n{'role':16} {'msgs':>5} {'usd':>8} {'share':>7}")
    for role, label in ROLES.items():
        t = by_role.get(role)
        if not t:
            continue
        share = f"{100 * t['usd'] / grand:.1f}%" if grand else "-"
        print(f"{label:16} {t['messages']:5d} {t['usd']:8.2f} {share:>7}")


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def transcript(totals: dict, grand: float, total_tokens: int, measured: dict | None = None) -> dict:
    """The stored shape `record-format.md` calls `spend.transcript`.

    `by_role` and `by_session` are there only when the run's own sessions
    were priced: the checkout fallback cannot tell one session from another.
    """
    out = {
        "measured_at": now(),
        "total_tokens": total_tokens,
        "usd_list_price": round(grand, 2),
        "by_model": {fam: {k: (round(v, 2) if k == "usd" else v) for k, v in t.items()} for fam, t in totals.items()},
    }
    if measured:
        out["by_role"] = {role: {k: (round(v, 4) if k == "usd" else v) for k, v in t.items()}
                          for role, t in measured["by_role"].items()}
        out["by_session"] = {sid: {"role": e["role"], "usd": round(e["usd"], 4),
                                   "by_role": {r: round(v, 4) for r, v in e["by_role"].items()}}
                             for sid, e in measured["by_session"].items()}
    return out


# --- Codex --------------------------------------------------------------------

CODEX_PRICE = re.compile(r"^\$?\s*(\d+(?:\.\d+)?)(?:\s|$)")


def machine_file() -> Path:
    return Path.home() / ".claude" / "crew" / "config.md"


def codex_price() -> tuple[float | None, str | None, str | None]:
    """`(usd per million tokens, source path, reason)` from the machine file.

    The price is the first non-empty line of its `## Codex price` section.
    With none, the price is `None` and the reason says why.
    """
    path = machine_file()
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None, None, f"no Codex price section in {path}"
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"^##\s+Codex price\s*$", line, re.I):
            for body in lines[i + 1:]:
                if body.startswith("#"):
                    break
                if body.strip():
                    found = CODEX_PRICE.match(body.strip())
                    if found:
                        return float(found.group(1)), str(path), None
                    return None, None, f'the Codex price "{body.strip()}" is not a number'
            return None, None, f"the Codex price section in {path} is empty"
    return None, None, f"no Codex price section in {path}"


def codex_tokens(run) -> dict:
    """The Codex tokens the record holds, by source.

    `plan_review` is `run.plan_review.tokens`. `skeptical_review` sums the
    `codex_tokens` of each `run.review_reviewers` round: the Codex tokens of
    every attempt of a review run's skeptical round. `substituted` sums the
    `usage.tokens` of each `run.steps_substituted` entry of an older record
    whose `replacement` names Codex and whose `usage` has no `usd`: an entry
    with a `usd` is already priced in `crew-stats.py`'s table of replaced
    steps. No run writes that field now.
    """
    run = run if isinstance(run, dict) else {}

    def count(value) -> int:
        return value if isinstance(value, int) and not isinstance(value, bool) else 0

    plan = run.get("plan_review")
    plan_tokens = count(plan.get("tokens")) if isinstance(plan, dict) else 0
    substituted = 0
    entries = run.get("steps_substituted")
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict):
            continue
        replacement = entry.get("replacement")
        usage = entry.get("usage")
        if (isinstance(replacement, str) and "codex" in replacement.lower()
                and isinstance(usage, dict) and usage.get("usd") is None):
            substituted += count(usage.get("tokens"))
    skeptical = 0
    rounds = run.get("review_reviewers")
    for entry in rounds.values() if isinstance(rounds, dict) else []:
        if isinstance(entry, dict):
            skeptical += count(entry.get("codex_tokens"))
    return {"plan_review": plan_tokens, "substituted": substituted, "skeptical_review": skeptical}


def codex(run, price: tuple | None = None) -> dict:
    """The stored shape `record-format.md` calls `spend.codex`."""
    sources = codex_tokens(run)
    tokens = sum(sources.values())
    rate, source, reason = price if price is not None else codex_price()
    out = {"measured_at": now(), "tokens": tokens, "sources": sources,
           "usd_per_million": rate, "usd": None if rate is None else round(tokens * rate / 1e6, 2),
           "price_source": source}
    if rate is None:
        out["unmeasured"] = reason
    return out


def codex_line(c: dict) -> str:
    if not c["tokens"]:
        return "codex: no tokens in this record"
    if c["usd"] is None:
        return f"codex: {c['tokens']} tokens, cost not measured: {c['unmeasured']}"
    return (f"codex: {c['tokens']} tokens, ${c['usd']:.2f} at ${c['usd_per_million']:.2f} per million "
            f"(not in the total above)")


# --- results --------------------------------------------------------------------

PR_URL = re.compile(r"^https://github\.com/([^/]+)/([^/]+)/pull/(\d+)")
MARKER = "<!-- pr-review:"


class GhError(Exception):
    pass


def gh(path: str, paginate: bool = False):
    command = ["gh", "api", path] + (["--paginate", "--slurp"] if paginate else [])
    try:
        out = subprocess.run(command, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as err:
        raise GhError(f"{path}: {err}")
    if out.returncode != 0:
        lines = (out.stderr or out.stdout).strip().splitlines()
        raise GhError(f"{path}: {lines[0] if lines else f'exit {out.returncode}'}")
    try:
        data = json.loads(out.stdout)
    except ValueError as err:
        raise GhError(f"{path}: not JSON ({err})")
    if paginate:
        items = []
        for page in data if isinstance(data, list) else []:
            items.extend(page if isinstance(page, list) else [])
        return items
    return data


def when(value) -> datetime.datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def by_person(item) -> bool:
    """True for a comment or review that a person wrote, and crew did not post."""
    if not isinstance(item, dict):
        return False
    user = item.get("user") if isinstance(item.get("user"), dict) else {}
    login = user.get("login") or ""
    if user.get("type") == "Bot" or login.endswith("[bot]"):
        return False
    return MARKER not in (item.get("body") or "")


def push_count(pr: dict, base_repo: str, ready: datetime.datetime, commits: list):
    """`(commits, pushes, force pushes)` after ready, from the repo activity API.

    The head at ready time is the `after` of the last activity at or before
    it. The commits pushed after ready are the PR's commits in the compare of
    that head with the PR head. None when the API gives no push evidence.
    """
    head = pr.get("head") if isinstance(pr.get("head"), dict) else {}
    repo = (head.get("repo") or {}).get("full_name") if isinstance(head.get("repo"), dict) else None
    repo = repo or base_repo
    ref, sha = head.get("ref"), head.get("sha")
    if not ref or not sha:
        return None
    try:
        activity = gh(f"repos/{repo}/activity?ref={urllib.parse.quote(ref, safe='')}&per_page=100", paginate=True)
    except GhError:
        return None
    timed = [(when(a.get("timestamp")), a) for a in activity if isinstance(a, dict) and when(a.get("timestamp"))]
    before = [(t, a) for t, a in timed if t <= ready]
    if not before:
        return None
    ready_head = max(before, key=lambda pair: pair[0])[1].get("after")
    after = [a for t, a in timed if t > ready and a.get("activity_type") in ("push", "force_push")]
    forced = sum(1 for a in after if a.get("activity_type") == "force_push")
    if not after:
        return 0, 0, 0
    try:
        compare = gh(f"repos/{repo}/compare/{ready_head}...{sha}")
    except GhError:
        return None
    pr_shas = {c.get("sha") for c in commits if isinstance(c, dict)}
    new = [c for c in compare.get("commits") or [] if isinstance(c, dict) and c.get("sha") in pr_shas]
    return len(new), len(after), forced


def pr_results(url: str) -> dict:
    """The two result counts of one PR, as `record-format.md` shapes `results`."""
    found = PR_URL.match(url)
    if not found:
        raise GhError(f"{url} is not a GitHub PR URL")
    owner, repo, number = found.groups()
    base = f"repos/{owner}/{repo}"
    pr = gh(f"{base}/pulls/{number}")
    timeline = gh(f"{base}/issues/{number}/timeline", paginate=True)
    inline = [c for c in gh(f"{base}/pulls/{number}/comments", paginate=True) if by_person(c)]
    reviews = [r for r in gh(f"{base}/pulls/{number}/reviews", paginate=True)
               if by_person(r) and (r.get("body") or "").strip()]
    conversation = [c for c in gh(f"{base}/issues/{number}/comments", paginate=True) if by_person(c)]
    commits = gh(f"{base}/pulls/{number}/commits", paginate=True)
    readies = sorted(e.get("created_at") for e in timeline
                     if isinstance(e, dict) and e.get("event") == "ready_for_review" and when(e.get("created_at")))
    if readies:
        ready_at = readies[0]
    elif not pr.get("draft"):
        ready_at = pr.get("created_at")
    else:
        ready_at = None
    out = {
        "read_at": now(),
        "pr_url": url,
        "pr_state": "merged" if pr.get("merged_at") else pr.get("state"),
        "ready_at": ready_at,
        "review_comments": {"total": len(inline) + len(reviews) + len(conversation), "inline": len(inline),
                            "reviews": len(reviews), "conversation": len(conversation)},
        "commits_after_ready": None,
        "commits_after_ready_method": None,
        "pushes_after_ready": None,
        "force_pushes_after_ready": None,
    }
    ready = when(ready_at)
    if ready is None:
        return out
    pushed = push_count(pr, f"{owner}/{repo}", ready, commits)
    if pushed is not None:
        out["commits_after_ready"], out["pushes_after_ready"], out["force_pushes_after_ready"] = pushed
        out["commits_after_ready_method"] = "push"
    else:
        dates = [when(((c.get("commit") or {}).get("committer") or {}).get("date")) for c in commits
                 if isinstance(c, dict)]
        out["commits_after_ready"] = sum(1 for d in dates if d is not None and d > ready)
        out["commits_after_ready_method"] = "committer_date"
    return out


def read_results(state: dict) -> tuple[dict, list[str]]:
    """`({deliverable id: results}, [failure lines])` for every deliverable with a PR."""
    found, failures = {}, []
    for entry in state.get("deliverables") or []:
        if not isinstance(entry, dict) or not isinstance(entry.get("pr_url"), str) or not entry.get("id"):
            continue
        try:
            found[entry["id"]] = pr_results(entry["pr_url"])
        except GhError as err:
            failures.append(f"FAIL results: {entry['pr_url']}: {err}")
    return found, failures


def write_record(state_path: Path, transcript_value: dict, codex_value: dict, results: dict) -> None:
    """Write the spend fields and the results under the record lock, in one replace.

    `state.json` is read again under the lock, so a `crew-record.py` write
    that landed while this script priced is kept.
    """
    with state_path.with_name("state.json.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = json.loads(state_path.read_text(encoding="utf-8"))
        spend = state.setdefault("run", {}).setdefault("spend", {})
        spend["transcript"] = transcript_value
        spend["codex"] = codex_value
        for entry in state.get("deliverables") or []:
            if isinstance(entry, dict) and entry.get("id") in results:
                entry["results"] = results[entry["id"]]
        tmp = state_path.with_name(f"state.json.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, state_path)


def goal_block(record: Path, state: dict) -> None:
    """Print the goal lines of a goal record with `run.slices`: one goal, each session once."""
    run = state.get("run") if isinstance(state.get("run"), dict) else {}
    slices = run.get("slices")
    if not isinstance(slices, list) or not slices:
        return
    named = [(sid, role, since_of(run)) for sid, role in run_roots(run)]
    found, prs, missing = 0, 0, []
    for entry in slices:
        path = record.parent / str((entry or {}).get("record")) / "state.json"
        try:
            other = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            missing.append(str((entry or {}).get("id")))
            continue
        found += 1
        orun = other.get("run") if isinstance(other.get("run"), dict) else {}
        named += [(sid, role, since_of(orun)) for sid, role in run_roots(orun)]
        prs += len([d for d in other.get("deliverables") or []
                    if isinstance(d, dict) and isinstance(d.get("pr_url"), str)])
    priced = measure_roots(named)
    total = sum(entry["usd"] for entry in priced.values())
    print(f"\ngoal: {len(slices)} slices, {found} slice records, {prs} PRs")
    per = f"${total / prs:.2f} per PR" if prs else "- per PR"
    print(f"goal: ${total:.2f} with each shared session counted once, {per}")
    for sid in missing:
        print(f"goal: slice {sid} has no record yet")


def main(argv: list[str]) -> None:
    if len(argv) < 2:
        sys.exit(__doc__)
    record = Path(argv[0])
    state_path = record / "state.json"
    state = json.loads(state_path.read_text(encoding="utf-8"))
    measured = measure_run(state)
    if measured:
        print(f"priced from this run's own {measured['files']} transcript file(s)")
        totals = measured["by_model"]
    else:
        dirs = project_dirs(argv[1])
        if not dirs:
            sys.exit(f"no transcripts for checkout {argv[1]}")
        print(f"no transcript for this run's own sessions; priced from {argv[1]}")
        totals = collect(dirs, start_time(record, state))
    grand, total_tokens = report(totals)
    if measured:
        report_roles(measured["by_role"], grand)
    run = state.get("run") if isinstance(state.get("run"), dict) else {}
    codex_value = codex(run)
    print(codex_line(codex_value))
    goal_block(record, state)
    results, failures = {}, []
    if "--results" in argv:
        if run.get("kind") == "review":
            print("results: not read on a review run")
        else:
            results, failures = read_results(state)
            for line in failures:
                print(line)
            for deliverable_id, r in results.items():
                print(f"results: {r['pr_url']}: {r['review_comments']['total']} review comments by a person, "
                      f"{r['commits_after_ready']} commits after ready ({r['commits_after_ready_method']})")
    if "--write" in argv:
        write_record(state_path, transcript(totals, grand, total_tokens, measured), codex_value, results)
        print("written to state.json")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
