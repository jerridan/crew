#!/usr/bin/env python3
"""Run one round of the headless review, from the startup check to the
recorded result, in one call.

usage:
  review-run.py <record-dir> [--reviewer-paragraph <file>] [--allow-extra "<rule>"]
  review-run.py <record-dir> record --denials-ok true|false [same options]
  review-run.py <record-dir> --principal-word "<words>" [--reviewer "<codex|claude> <model> [<effort>]"] [same options]
  review-run.py <record-dir> skip --principal-word "<words>"

`skills/project-lead/references/review-runner.md` owns how the project lead
uses this script and what it does on each output prefix and exit status. It
also holds the line `Default skeptical reviewer: <runner> <model> <effort>`,
which this script reads. The script holds no model name. This script runs a
review run's skeptical review only: it refuses a goal run.

The steps, in order: stop at an open block, look for a saved attempt, resolve
the reviewer (the principal's answer, then the charter's `Skeptical reviewer:`
line, then the `Skeptical reviewer` section of the repo file, then of the
machine file, then the default line), check that the runner exists, find the
timeout tool, run the startup check, set `review_rounds`, cut or move the
review worktree, resolve the round's resume and base, write the instructions
file, record the reviewer and the session id, write and run
`reviews/skeptical-r<n>-run.sh`, run the four checks, and write
`run.review_results[<n>]`. A failed check retires the attempt and runs the
round once more in the same call. The runner is `codex` (`codex exec`, with a
read-only sandbox) or `claude` (`claude -p`).

A reviewer that cannot run is never a skip, and no other reviewer takes its
place. The script writes `run.review_block` with the cause (`setting`,
`absent`, `not logged in`, `quota`, `timeout` or `failed`), the evidence and
the time, adds it to `run.review_block_history`, and prints the words for the
principal. From a blocked record, a run needs `--principal-word`: it is the
principal's "try again", and with `--reviewer` the principal's word to use
another reviewer for this run. `skip --principal-word` closes the round with
no review, on the principal's word.

`--allow-extra "<rule>"` adds one read-only rule to the allow list of a
Claude reviewer, and may repeat.

The reviewer blocks are files in `references/reviewer-blocks/`. This script
reads them at run time and keeps no copy.

Exit status, and the line that starts the output:
  0   PASSED, or SKIPPED after `skip`
  10  `ESCALATE:`        the review worktree path belongs to another run or
                         holds something else, or the worktree cannot be cut
                         or moved
  12  `CANNOT VERIFY:`   the report holds a `Cannot verify` line: judge it,
                         then run `record`
  13  `REFUSED:`         the run is not a review run, no review is pending, an
                         answer has no `--principal-word`, or the review is
                         not blocked
  14  `RECORD ERROR:`    a `crew-record.py` call failed
  22  `BLOCKED:`         the reviewer cannot run: tell the principal and wait

The last lines are the summary: `round`, `report`, `exit`, `denials_ok`,
`report_ok`, `denied`, each `fallback:` and `retry:` taken, and `status`.

Test option: `--startup-interval <seconds>` replaces the one-minute wait
between startup check retries.
"""

from __future__ import annotations

import argparse
import datetime
import glob
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
REFS = HERE.parent / "references"
BLOCKS = REFS / "reviewer-blocks"
RECORD = HERE / "crew-record.py"

OK, ESCALATE, CANNOT, REFUSED, ERROR, BLOCKED = 0, 10, 12, 13, 14, 22
STATUS = {OK: "PASSED", ESCALATE: "ESCALATE", CANNOT: "CANNOT-VERIFY",
          REFUSED: "REFUSED", ERROR: "RECORD-ERROR", BLOCKED: "BLOCKED"}

PROMPT = ("Review the finished change on this detached head, following every instruction in your system prompt. "
          "Write your report to the absolute path your instructions name.")
ALLOW = ("Read,Glob,Grep,Bash(git diff *),Bash(git log *),Bash(git show *),Bash(git rev-parse *),"
         "Bash(npm view *),Bash(npm ls *),Bash(pnpm ls *),Bash(pnpm why *),Bash(yarn why *),Bash(pip show *),"
         "Edit(//%s/reviews/**)")
# The cap of one reviewer process, in seconds, for both runners.
CAP = 2700
# The effort of a runner when the setting names none. These are not model names.
EFFORTS = {"codex": "medium", "claude": "high"}
WORD = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/\[\]-]*$")
REVIEWER_TITLE = "Skeptical review: which reviewer runs?"
SKIP_TITLE = "Skeptical review: does the round go on with no review?"
CHARTER_KEYS = ("Base:", "Assist:", "Gate:", "Rounds:", "Re-review:", "PR:", "Skeptical reviewer:")
VERDICT = re.compile(r"^Verdict: (accepted|patch round needed)$")
COUNT = re.compile(r"^Blocking count: \d+$")
RETIRE = [("skeptical-r{n}.md", "skeptical-r{n}-attempt{k}.md"),
          ("skeptical-r{n}-instructions.md", "skeptical-r{n}-instructions-attempt{k}.md"),
          ("skeptical-r{n}-resume.md", "skeptical-r{n}-resume-attempt{k}.md"),
          ("skeptical-r{n}-result.json", "skeptical-r{n}-result-attempt{k}.json"),
          ("skeptical-r{n}-result.txt", "skeptical-r{n}-result-attempt{k}.txt"),
          ("skeptical-r{n}-result.stderr", "skeptical-r{n}-result-attempt{k}.stderr"),
          ("skeptical-r{n}-result.exit", "skeptical-r{n}-result-attempt{k}.exit")]


class Stop(Exception):
    def __init__(self, code, lines, word=None):
        self.code = code
        self.lines = lines
        self.word = word


def say(text):
    print(text, flush=True)


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def one_line(text, limit=600):
    return " ".join(str(text).split())[:limit]


def read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def fill(text, mapping):
    for key, value in mapping.items():
        text = text.replace(key, value)
    return text


def pair_at_end(text):
    lines = [x for x in text.rstrip().split("\n") if x.strip()]
    return len(lines) >= 2 and bool(VERDICT.match(lines[-2].strip())) and bool(COUNT.match(lines[-1].strip()))


class Round:
    """One call's context: the record, the options and the summary."""

    def __init__(self, args):
        self.args = args
        self.rec = Path(os.path.abspath(args.record_dir))
        self.reviews = self.rec / "reviews"
        self.events = []
        self.summary = {}
        self.tool = None
        self.cut = False
        self.noprompt = False
        self.prev_head = None
        self.plan = {}
        self.reviewer = None
        self.runner = None

    def load(self):
        return json.loads((self.rec / "state.json").read_text(encoding="utf-8"))

    @property
    def run(self):
        return self.load().get("run", {})

    def deliverable(self):
        return self.load()["deliverables"][0]

    def p(self, suffix, n=None):
        return self.reviews / ("skeptical-r%d%s" % (n or self.n, suffix))

    def crew(self, *argv):
        r = subprocess.run([sys.executable, str(RECORD), str(self.rec), *argv], capture_output=True, text=True)
        if r.returncode != 0:
            raise Stop(ERROR, ["RECORD ERROR: crew-record.py %s failed: %s" % (" ".join(argv[:3]),
                                                                              one_line(r.stderr or r.stdout))])

    def run_set(self, field, value):
        self.crew("run", "set", field, json.dumps(value))

    def decision(self, title, answer, citation, lines=()):
        argv = ["decision", "precedent", one_line(title), "--answer", one_line(answer), "--citation", one_line(citation),
                "--confidence", "high"]
        for line in lines:
            argv += ["--line", one_line(line)]
        self.crew(*argv)

    def event(self, kind, text):
        line = "%s: %s" % (kind, text)
        self.events.append(line)
        say(line)


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


# ---- the refusals and the basics -------------------------------------------

def basics(ctx):
    state = ctx.load()
    run = state.get("run", {})
    if run.get("kind") != "review":
        raise Stop(REFUSED, ["REFUSED: this run is not a review run. A goal run has no headless review, and this "
                             "script runs a review run's skeptical review only."])
    # An older record can hold `run.substitutions_requested`. It is history:
    # the reviewer comes from the setting's sources (`review-runner.md`).
    pending = run.get("review_pending")
    if not isinstance(pending, dict) or not pending.get("head") or not pending.get("round"):
        raise Stop(REFUSED, ["REFUSED: run.review_pending is null. No review is owed. Arm a head first."])
    ctx.n = int(pending["round"])
    ctx.head = pending["head"]
    ctx.summary["round"] = ctx.n
    ctx.summary["report"] = str(ctx.p(".md"))
    ctx.repo = run["repo"]
    ctx.did = state["deliverables"][0]["id"]
    ctx.wt = Path(run["checkout"])
    ctx.cap = CAP
    ctx.reviews.mkdir(parents=True, exist_ok=True)


# ---- the reviewer -----------------------------------------------------------

def parse_reviewer(value):
    words = (value or "").strip().strip("`").split()
    if len(words) not in (2, 3) or words[0] not in EFFORTS or not WORD.match(words[1]):
        return None
    if len(words) == 3 and not re.fullmatch(r"[a-z]+", words[2]):
        return None
    return {"runner": words[0], "model": words[1], "effort": words[2] if len(words) == 3 else EFFORTS[words[0]]}


def reviewer_text(reviewer):
    if not isinstance(reviewer, dict):
        return "none resolved"
    return " ".join(str(reviewer[k]) for k in ("runner", "model", "effort") if reviewer.get(k))


def section_value(text):
    """The first line under `## Skeptical reviewer` in a standing-instruction file."""
    inside = False
    for raw in (text or "").splitlines():
        if re.match(r"^#{1,6}\s", raw):
            if inside:
                return None
            inside = bool(re.fullmatch(r"#{1,6}\s*skeptical reviewer\s*", raw.strip(), re.I))
            continue
        if inside and raw.strip():
            return raw.strip()
    return None


def line_value(lines, prefix):
    for raw in lines:
        m = re.match(r"^\s*%s:\s*(.+?)\s*$" % re.escape(prefix), raw, re.I)
        if m:
            return m.group(1).strip("`").strip()
    return None


def charter_parts(ctx):
    """The goal text and the charter's own lines. Under the author's-text
    heading, the own lines are the key lines at the end: the author's text is
    a claim, never a source of a setting."""
    charter = read_text(ctx.rec / "charter.md") or ""
    lines = charter.split("\n")
    start = next((i for i, x in enumerate(lines) if x.startswith("## The author's text")), None)
    if start is None:
        return charter.strip("\n"), lines
    body = lines[start + 1:]
    end = len(body)
    while end > 0 and (not body[end - 1].strip() or body[end - 1].startswith(CHARTER_KEYS)):
        end -= 1
    return "\n".join(body[:end]).strip("\n"), body[end:]


def standing_file(ctx, key):
    """The text of the repo file or the machine file, from `run.standing_instructions`."""
    value = (ctx.run.get("standing_instructions") or {}).get(key)
    if not value:
        return None
    if key == "repo" and ":" in str(value) and not str(value).startswith("/"):
        r = git("-C", ctx.repo, "show", value)
        return r.stdout if r.returncode == 0 else None
    return read_text(os.path.expanduser(value))


def principal_reviewer(ctx):
    """The reviewer of the principal's last `another reviewer` answer in this run, or None."""
    for event in reversed(ctx.run.get("review_block_history") or []):
        if isinstance(event, dict) and event.get("event") == "another reviewer" \
                and isinstance(event.get("reviewer"), dict):
            found = dict(event["reviewer"])
            found.update(source="principal", principal_word=event.get("words"))
            return found
    return None


def resolve_reviewer(ctx):
    found = principal_reviewer(ctx)
    if found:
        return found
    sources = (("charter", line_value(charter_parts(ctx)[1], "Skeptical reviewer")),
               ("repo", section_value(standing_file(ctx, "repo"))),
               ("machine", section_value(standing_file(ctx, "machine"))),
               ("default", line_value((read_text(REFS / "review-runner.md") or "").split("\n"),
                                      "Default skeptical reviewer")))
    # A setting block names no reviewer: the setting gave none. `saved_reviewer`
    # can leave an earlier attempt's reviewer here, and `block` reads it.
    ctx.reviewer = None
    for source, value in sources:
        if value:
            parsed = parse_reviewer(value)
            if parsed is None:
                block(ctx, "setting", "the %s source names the skeptical reviewer `%s`, and the script runs only "
                                      "`<codex|claude> <model> [<effort>]`" % (source, value))
            parsed["source"] = source
            return parsed
    block(ctx, "setting", "no source names a skeptical reviewer, and review-runner.md has no "
                          "`Default skeptical reviewer:` line")


def write_reviewer(ctx):
    """Write `run.review_reviewers[<n>]` at a launch. The Codex tokens of the
    round's earlier attempts stay in the sum."""
    before = (ctx.run.get("review_reviewers") or {}).get(str(ctx.n))
    before = before if isinstance(before, dict) else {}
    entry = {k: ctx.reviewer.get(k) for k in ("runner", "model", "effort", "source")}
    if ctx.reviewer.get("source") == "principal":
        entry["principal_word"] = ctx.reviewer.get("principal_word")
    entry.update(at=now(), codex_tokens=int(before.get("codex_tokens") or 0))
    ctx.run_set("review_reviewers.%d" % ctx.n, entry)


# ---- the block and the principal's answers ----------------------------------

def word_of(ctx):
    return " ".join((ctx.args.principal_word or "").split())


def block_lines(ctx, b):
    me = "python3 %s %s" % (shlex.quote(str(HERE / "review-run.py")), shlex.quote(str(ctx.rec)))
    return ["BLOCKED: %s. The skeptical review of round %s could not run. Reviewer: %s. The record holds "
            "`run.review_block`. Tell the principal now: the skeptical review could not run, the reviewer, the "
            "cause, and the evidence below. Under an orchestrator, write the same words as a question for the "
            "principal. Start no round and post no review. Wait for the principal. The principal has three "
            "answers. \"Try again\": run `%s --principal-word \"<the principal's words>\"` with your other options. "
            "Another reviewer for this run: add `--reviewer \"<codex|claude> <model> [<effort>]\"` to that command. "
            "Go on with no review of this round: run `%s skip --principal-word \"<the principal's words>\"`. "
            "Evidence: %s" % (b.get("cause"), b.get("round"), reviewer_text(b.get("reviewer")), me, me,
                              one_line(b.get("evidence") or "", 300))]


def block(ctx, cause, evidence, tail=()):
    rv = ctx.reviewer
    reviewer = {k: rv.get(k) for k in ("runner", "model", "effort", "source")} if isinstance(rv, dict) else None
    b = {"round": ctx.n, "reviewer": reviewer, "cause": cause, "evidence": one_line(evidence),
         "blocked_at": now()}
    event = {"at": b["blocked_at"], "event": "blocked", "round": ctx.n, "cause": cause, "evidence": b["evidence"],
             "reviewer": reviewer}
    ctx.crew("run", "set", "review_block", json.dumps(b), "--then", "run", "append", "review_block_history",
             json.dumps(event))
    raise Stop(BLOCKED, block_lines(ctx, b) + list(tail))


def gate(ctx):
    """Stop at an open block, or take the principal's answer to it."""
    b = ctx.run.get("review_block")
    word = word_of(ctx)
    if not isinstance(b, dict):
        if ctx.args.mode == "skip" or ctx.args.reviewer or ctx.args.principal_word:
            raise Stop(REFUSED, ["REFUSED: the review is not blocked. `skip`, `--reviewer` and `--principal-word` "
                                 "answer a block, and only the principal gives them."])
        return
    if ctx.args.mode == "record":
        raise Stop(REFUSED, ["REFUSED: the review is blocked, so no result waits for a judgment. Wait for the "
                             "principal."])
    if ctx.args.mode == "skip" or ctx.args.reviewer:
        if not word:
            raise Stop(REFUSED, ["REFUSED: an answer to a block needs the principal's own words in "
                                 "--principal-word. You never decide a skip, a retry or another reviewer. Wait "
                                 "for the principal."])
    if not word:
        raise Stop(BLOCKED, block_lines(ctx, b))
    if ctx.args.mode == "skip":
        skip(ctx, b, word)
    answer(ctx, word)


def answer(ctx, word):
    """The principal's "try again", or another reviewer for this run."""
    reviewer = None
    if ctx.args.reviewer:
        reviewer = parse_reviewer(ctx.args.reviewer)
        if reviewer is None:
            raise Stop(REFUSED, ["REFUSED: --reviewer must read `<codex|claude> <model> [<effort>]`: %s"
                                 % one_line(ctx.args.reviewer, 80)])
    if any(ctx.p(suffix).exists() for suffix in (".md", "-instructions.md", "-resume.md", "-result.json",
                                                 "-result.txt", "-result.stderr", "-result.exit")):
        retire_attempt(ctx)
    event = {"at": now(), "event": "another reviewer" if reviewer else "try again", "round": ctx.n, "words": word}
    if reviewer:
        event["reviewer"] = reviewer
        ctx.decision(REVIEWER_TITLE, "%s, for this run" % reviewer_text(reviewer), word,
                     ["Round: %d" % ctx.n])
    ctx.crew("run", "set", "review_block", "null", "--then", "run", "append", "review_block_history",
             json.dumps(event))
    ctx.event("retry", "the blocked attempt is retired, and round %d runs again on the principal's word" % ctx.n)


def skip(ctx, b, word):
    """Close the round with no review, on the principal's word."""
    n = ctx.n
    entry = (ctx.run.get("review_reviewers") or {}).get(str(n))
    entry = dict(entry) if isinstance(entry, dict) else dict(b.get("reviewer") or {})
    at = now()
    entry.update(skipped_by="principal", skipped_word=word, skipped_at=at, skipped_head=ctx.head)
    event = {"at": at, "event": "skip", "round": n, "words": word}
    argv = ["run", "set", "review_reviewers.%d" % n, json.dumps(entry),
            "--then", "run", "set", "review_block", "null",
            "--then", "run", "append", "review_block_history", json.dumps(event),
            "--then", "run", "set", "review_pending", "null"]
    rounds = ctx.run.get("review_rounds")
    if not isinstance(rounds, int) or isinstance(rounds, bool) or rounds < n:
        argv += ["--then", "run", "set", "review_rounds", str(n)]
    ctx.crew(*argv)
    ctx.decision(SKIP_TITLE, "go on with no review of round %d, on the principal's word" % n, word,
                 ["Round: %d" % n, "Cause: %s" % b.get("cause")])
    raise Stop(OK, ["SKIPPED: round %d has no review, on the principal's word. No reviewer read %s. Post no "
                    "review for this round, and write no ledger for it." % (n, ctx.head)], "SKIPPED")


# ---- steps 1 and 2: the timeout tool and the startup check ------------------

def find_timeout(ctx):
    for name in ("timeout", "gtimeout"):
        if shutil.which(name):
            ctx.tool = name
            return
    ctx.tool = None
    ctx.event("fallback", "GNU timeout is not installed, so this round runs with no cap.")


def startup_check(ctx):
    cmd = [ctx.runner, "--version"]
    if ctx.tool:
        cmd = [ctx.tool, "15"] + cmd
    fault = ""
    for attempt in range(4):
        try:
            r = subprocess.run(cmd, capture_output=True, text=True)
            fault = "exit %d: %s" % (r.returncode, one_line(r.stderr or r.stdout)) if r.returncode else ""
        except OSError as e:
            fault = str(e)
        if not fault:
            return
        if attempt < 3:
            ctx.event("retry", "startup check fault (%s), attempt %d of 4" % (fault, attempt + 1))
            time.sleep(ctx.args.startup_interval)
    block(ctx, "failed", "the startup check `%s` failed four times, three retries at %s seconds: %s. No round "
                         "launched." % (" ".join(cmd), ctx.args.startup_interval, fault))


# ---- step 3: the round table ------------------------------------------------

def round_table(ctx):
    rounds = ctx.run.get("review_rounds")
    rounds = rounds if isinstance(rounds, int) and not isinstance(rounds, bool) else 0
    ctx.rounds_before = rounds
    if rounds < ctx.n:
        ctx.run_set("review_rounds", ctx.n)


# ---- step 4: the worktree ---------------------------------------------------

def listed(ctx):
    r = git("-C", ctx.repo, "worktree", "list", "--porcelain")
    want = os.path.realpath(ctx.wt)
    return any(line.startswith("worktree ") and os.path.realpath(line[9:].strip()) == want
               for line in r.stdout.splitlines())


def tree_at(ctx):
    """What holds the review path: `ours`, `other` or `plain`.

    `ours` is a linked worktree of the repo, at its own top level. `other` is
    never removed: a symlink, a file or a repo of its own. `plain` is any other
    directory. Git run there answers for the repo around it, so a git command
    that passes there proves nothing.
    """
    wt = str(ctx.wt)
    if os.path.islink(wt) or not os.path.isdir(wt):
        return "other"

    def ask(where, what):
        r = git("-C", where, "rev-parse", what)
        return os.path.realpath(os.path.join(where, r.stdout.rstrip("\n"))) if r.returncode == 0 else None

    here, git_dir, common = os.path.realpath(wt), ask(wt, "--git-dir"), ask(wt, "--git-common-dir")
    if ask(wt, "--show-toplevel") == here:
        ours = git_dir != common and common == ask(ctx.repo, "--git-common-dir") and listed(ctx)
        return "ours" if ours else "other"
    # A bare repo has no top level, and git passes over a damaged .git directory.
    return "other" if git_dir == here or os.path.isdir(os.path.join(wt, ".git")) else "plain"


def prepare_worktree(ctx):
    run = ctx.run
    wt = ctx.wt
    owned = ctx.rounds_before >= 1
    ctx.cut = False
    pr = run.get("pr") or {}
    git("-C", ctx.repo, "worktree", "prune")
    argv = ["fetch", "origin", pr.get("base_ref") or "main"]
    if pr.get("cross_repository"):
        argv2 = ["fetch", "origin", "pull/%s/head" % pr.get("number")]
        if git("-C", ctx.repo, *argv2).returncode:
            ctx.event("notice", "fetch of pull/%s/head failed" % pr.get("number"))
    else:
        argv += [pr["head_ref"]] if pr.get("head_ref") else []
    if git("-C", ctx.repo, *argv).returncode:
        ctx.event("notice", "`git fetch origin` failed: the commits may be missing locally")
    exists = os.path.lexists(wt)
    found = tree_at(ctx) if exists else None
    if exists and found != "ours":
        if not owned:
            raise Stop(ESCALATE, ["ESCALATE: %s exists and is no worktree of %s, and this record did not cut it. "
                                  "Another run may hold it. Nothing was removed." % (wt, ctx.repo)])
        if found == "other":
            raise Stop(ESCALATE, ["ESCALATE: %s is a symlink, a file or another repo, and not the review worktree of "
                                  "this record. Nothing was removed." % wt])
        # No `worktree remove --force` here: git can resolve the path to another tree.
        shutil.rmtree(wt, ignore_errors=True)
        git("-C", ctx.repo, "worktree", "prune")
        ctx.event("fallback", "the worktree path was broken, so it was removed and is cut again: %s" % wt)
        exists = False
    if not owned and listed(ctx):
        raise Stop(ESCALATE, ["ESCALATE: `git worktree list` already lists %s, and this record did not cut it. "
                              "Another run reviews this PR in this checkout. Nothing was cut or removed." % wt])
    if exists:
        r = git("-C", str(wt), "switch", "--detach", "--discard-changes", ctx.head)
        if r.returncode:
            raise Stop(ESCALATE, ["ESCALATE: the review worktree could not move to %s: %s" % (ctx.head,
                                                                                               one_line(r.stderr))])
        return
    if str(wt).startswith(os.path.join(ctx.repo, ".claude", "worktrees") + os.sep):
        if git("-C", ctx.repo, "check-ignore", "-q", ".claude/worktrees/").returncode != 0:
            ctx.event("notice", ".claude/worktrees/ is not ignored in %s. Tell the principal once." % ctx.repo)
    wt.parent.mkdir(parents=True, exist_ok=True)
    r = git("-C", ctx.repo, "worktree", "add", "--detach", str(wt), ctx.head)
    if r.returncode:
        raise Stop(ESCALATE, ["ESCALATE: the review worktree could not be cut at %s: %s" % (ctx.head,
                                                                                            one_line(r.stderr))])
    ctx.cut = True


# ---- steps 5 and 6: the round, its resume and its base ----------------------

def head_of(ctx, k):
    text = read_text(ctx.p(".md", k))
    m = re.match(r"Reviewed: (\S+)", text or "")
    return m.group(1) if m else None


def last_reported(ctx):
    """The highest round below this one whose report names its head, or None.
    A round the principal skipped has no report."""
    for k in range(ctx.n - 1, 0, -1):
        if head_of(ctx, k):
            return k
    return None


def resolve_round(ctx, force=None):
    run = ctx.run
    base = ctx.deliverable().get("base")
    plan = {"resume": False, "fresh_reason": None, "base": base, "prev_head": None, "ancestor": False,
            "session": None, "last": None}
    if ctx.n > 1:
        prev = ctx.n - 1
        prev_round = "skeptical-r%d" % prev
        last = last_reported(ctx)
        prev_head = head_of(ctx, last) if last else None
        entry = (run.get("review_sessions") or {}).get(prev_round)
        prior = (run.get("review_reviewers") or {}).get(str(prev))
        wt = str(ctx.wt)
        ancestor = bool(prev_head) and git("-C", wt, "merge-base", "--is-ancestor", prev_head, ctx.head).returncode == 0
        reasons = []
        if not isinstance(entry, dict):
            reasons.append("no session recorded for %s" % prev_round)
        elif entry.get("runner") != ctx.runner:
            reasons.append("the runner of %s is %s, not %s" % (prev_round, entry.get("runner"), ctx.runner))
        elif not entry.get("session_id"):
            reasons.append("no session id recorded for %s" % prev_round)
        if not isinstance(prior, dict):
            reasons.append("no reviewer recorded for round %d" % prev)
        elif prior.get("model") != ctx.reviewer.get("model"):
            reasons.append("the model of round %d is %s, not %s" % (prev, prior.get("model"),
                                                                     ctx.reviewer.get("model")))
        if last != prev:
            reasons.append("round %d has no report" % prev)
        if not ancestor:
            reasons.append("previous head %s is not an ancestor of the pending head" % prev_head)
        if glob.glob(str(ctx.reviews / ("skeptical-r%d-resume-attempt*.md" % ctx.n))):
            reasons.append("a resume attempt of this round was retired")
        if force:
            reasons = [force]
        resume = not reasons
        pr = run.get("pr") or {}
        mb = git("-C", wt, "merge-base", ctx.head, "origin/%s" % pr.get("base_ref")).stdout.strip()
        new_base = prev_head if (resume and mb == base) else (mb or base)
        plan.update(resume=resume, fresh_reason="; ".join(reasons) or None, prev_head=prev_head, ancestor=ancestor,
                    session=entry if resume else None, base=new_base, last=last)
        if new_base != base:
            ctx.crew("deliverable", ctx.did, "set", "base", json.dumps(new_base))
    ctx.plan = plan
    return plan


def goal_text(ctx):
    return charter_parts(ctx)[0]


def standing_text(ctx):
    return [text for text in (standing_file(ctx, "repo"), standing_file(ctx, "machine")) if text]


def earlier_replies(ctx, last):
    """The ledger of every round before the last one with a report, oldest
    first: each reply file, and one line for a round the principal skipped."""
    out = []
    rounds = ctx.run.get("review_reviewers") or {}
    for k in range(1, ctx.n):
        if k == last:
            continue
        entry = rounds.get(str(k)) if isinstance(rounds, dict) else None
        if isinstance(entry, dict) and entry.get("skipped_by"):
            out.append("Round %d: skipped by the principal. No review ran." % k)
            continue
        reply = read_text(ctx.p("-reply.md", k))
        if reply and (last is None or k < last):
            out.append("Round %d:\n\n%s" % (k, reply.strip("\n")))
    return "\n\n".join(out)


def later_block(ctx):
    plan = ctx.plan
    last = plan.get("last")
    mapping = {"<previous head sha>": plan["prev_head"] or "unknown", "<base>": plan["base"]}
    reading = fill((BLOCKS / ("reading-delta.md" if plan["ancestor"] else "reading-whole.md")).read_text(), mapping)
    reply = ctx.p("-reply.md", last) if last else None
    if reply and reply.exists():
        line, content = (BLOCKS / "reply-line.md").read_text(), reply.read_text()
    else:
        line, content = (BLOCKS / "no-reply-line.md").read_text(), (read_text(ctx.p(".md", last)) if last else "") or ""
    paragraphs = (BLOCKS / "later-round.md").read_text().split("\n\n")
    earlier = earlier_replies(ctx, last)
    at = next((i for i, x in enumerate(paragraphs) if x.strip() == "<earlier replies>"), None)
    if at is not None:
        if earlier:
            paragraphs[at] = earlier
        else:
            del paragraphs[at - 1:at + 1]
    frame = "\n\n".join(paragraphs)
    frame = frame.replace("<reading paragraph>", reading.strip("\n")).replace("<reply line>", line.strip("\n"))
    return frame.replace("<reply file>", content.strip("\n")).strip("\n") + "\n"


def build_instructions(ctx):
    plan = ctx.plan
    out_path = str(ctx.p(".md"))
    mapping = {"<goal text>": "", "<pending head sha>": ctx.head, "<base>": plan["base"],
               "<absolute output path>": out_path}
    parts = [(REFS / "review-output.md").read_text()]
    parts += standing_text(ctx)
    block = (BLOCKS / "review.md").read_text()
    block = fill(block, {k: v for k, v in mapping.items() if k != "<goal text>"})
    parts.append(block.replace("<goal text>", goal_text(ctx)))
    later = None
    if ctx.n > 1:
        later = later_block(ctx)
        parts.append(fill(later, {k: v for k, v in mapping.items() if k in ("<pending head sha>", "<absolute output path>")}))
    if ctx.args.reviewer_paragraph:
        text = read_text(ctx.args.reviewer_paragraph)
        if text is None:
            raise Stop(REFUSED, ["REFUSED: the reviewer paragraph file %s is missing" % ctx.args.reviewer_paragraph])
        parts.append(text)
    codex_sentence = fill((BLOCKS / "codex-sentence.md").read_text(), {"<absolute output path>": out_path})
    if ctx.runner == "codex":
        parts.append(codex_sentence)
    ctx.p("-instructions.md").write_text("\n".join(x if x.endswith("\n") else x + "\n" for x in parts), encoding="utf-8")
    if plan["resume"]:
        skeleton = (BLOCKS / "resume-prompt.md").read_text()
        sentence = codex_sentence.strip("\n") if ctx.runner == "codex" else \
            "Write your whole report to %s before you finish." % out_path
        skeleton = fill(skeleton, {"<previous head sha>": plan["prev_head"], "<pending head sha>": ctx.head,
                                   "<output sentence>": sentence,
                                   "<previous report path>": str(ctx.p(".md", ctx.n - 1))})
        ctx.p("-resume.md").write_text(skeleton.replace("<later-round block>", (later or "").strip("\n")),
                                       encoding="utf-8")


# ---- step 8: the session id -------------------------------------------------

def new_session(ctx):
    """A Claude round's session id, recorded before the launch. A Codex round
    records its session after the run (`codex_session`)."""
    plan = ctx.plan
    n = ctx.n
    if ctx.runner == "codex":
        # An earlier attempt's entry goes, so an absent entry means this
        # attempt's tokens and session are not recorded yet (`saved_codex_session`).
        if "skeptical-r%d" % n in (ctx.run.get("review_sessions") or {}):
            ctx.crew("run", "delete", "review_sessions.skeptical-r%d" % n)
        return plan["session"]["session_id"] if plan["resume"] else None
    if plan["resume"]:
        sid = plan["session"]["session_id"]
        entry = {"runner": "claude", "session_id": sid, "resumed_from": "skeptical-r%d" % (n - 1),
                 "fresh_reason": None}
    else:
        try:
            r = subprocess.run(["uuidgen"], capture_output=True, text=True)
            sid = r.stdout.strip().lower() if r.returncode == 0 and r.stdout.strip() else None
        except OSError:
            sid = None
        if not sid:
            sid = str(uuid.uuid4())
            ctx.event("fallback", "uuidgen is not available, so the id came from Python")
        ids = list(ctx.run.get("review_session_ids") or [])
        ids.append(sid)
        ctx.run_set("review_session_ids", ids)
        entry = {"runner": "claude", "session_id": sid, "resumed_from": None,
                 "fresh_reason": plan["fresh_reason"] if n > 1 else None}
    ctx.run_set("review_sessions.skeptical-r%d" % n, entry)
    return sid


def prompt_lines(ctx):
    """Every line of this round's instructions and resume prompt. The Codex
    runner echoes the prompt to stderr, so a match on the output skips them."""
    text = (read_text(ctx.p("-instructions.md")) or "") + "\n" + (read_text(ctx.p("-resume.md")) or "")
    return {x.strip() for x in text.split("\n") if x.strip()}


def own_lines(ctx):
    """The runner's own output lines, with no prompt line: stderr, and the
    `result` text of a Claude reviewer's JSON."""
    lines = (read_text(ctx.p("-result.stderr")) or "").split("\n")
    raw = read_text(ctx.p("-result.json"))
    if raw:
        try:
            data = json.loads(raw)
            lines += str((data or {}).get("result") or "").split("\n") if isinstance(data, dict) else []
        except ValueError:
            lines += raw.split("\n")
    prompt = prompt_lines(ctx)
    return [x for x in lines if x.strip() and x.strip() not in prompt]


ERROR_PREFIX = re.compile(r"^(?:\x1b\[[0-9;]*m)*(?:ERROR|Error):")


def error_lines(ctx):
    """The runner's own error lines, with no prompt line, no review text and no
    command output. Claude: stderr, and the JSON `result` only when `is_error`
    is true. Codex: the stderr lines that start with its error prefix `ERROR:`
    (an error event) or `Error:` (a fatal exit), and that the report on stdout
    does not hold. Codex writes its messages and command output to stderr too."""
    stderr = (read_text(ctx.p("-result.stderr")) or "").split("\n")
    prompt = prompt_lines(ctx)
    if ctx.runner == "codex":
        report = {x.strip() for x in (read_text(ctx.p("-result.txt")) or "").split("\n") if x.strip()}
        lines = [x for x in stderr if ERROR_PREFIX.match(x.strip()) and x.strip() not in report]
    else:
        lines = list(stderr)
        raw = read_text(ctx.p("-result.json"))
        if raw:
            try:
                data = json.loads(raw)
            except ValueError:
                data = None
                lines += raw.split("\n")
            if isinstance(data, dict) and data.get("is_error") is True:
                lines += str(data.get("result") or "").split("\n")
    return [x for x in lines if x.strip() and x.strip() not in prompt]


def codex_session(ctx):
    """After a Codex run: add its token count to the round, and record its session."""
    n = ctx.n
    lines = (read_text(ctx.p("-result.stderr")) or "").split("\n")
    value = None
    for i, line in enumerate(lines):
        if line.strip() == "tokens used":
            value = lines[i + 1] if i + 1 < len(lines) else ""
    digits = re.sub(r"[^0-9]", "", value or "")
    tokens = None
    if digits:
        tokens = dict((ctx.run.get("review_reviewers") or {}).get(str(n)) or {})
        tokens["codex_tokens"] = int(tokens.get("codex_tokens") or 0) + int(digits)
    plan = ctx.plan
    if plan["resume"]:
        entry = {"runner": "codex", "session_id": plan["session"]["session_id"],
                 "resumed_from": "skeptical-r%d" % (n - 1), "fresh_reason": None}
    else:
        prompt = prompt_lines(ctx)
        sid = next((x.strip()[len("session id:"):].strip() for x in lines
                    if x.strip().startswith("session id:") and x.strip() not in prompt), None)
        entry = {"runner": "codex", "session_id": sid or None, "resumed_from": None,
                 "fresh_reason": plan["fresh_reason"] if n > 1 else None}
    # One atomic write: the session entry marks the tokens as counted, so a
    # settle of the saved attempt never adds them a second time.
    argv = ["run", "set", "review_sessions.skeptical-r%d" % n, json.dumps(entry)]
    if tokens is not None:
        argv += ["--then", "run", "set", "review_reviewers.%d" % n, json.dumps(tokens)]
    ctx.crew(*argv)


def saved_codex_session(ctx):
    """A Codex attempt on disk whose session ended before `codex_session` ran:
    record its tokens and its session now. The plan comes from the files, as
    the launch is over: a `-resume.md` means the round resumed the session of
    round <n-1>."""
    n = ctx.n
    if ctx.runner != "codex" or "skeptical-r%d" % n in (ctx.run.get("review_sessions") or {}):
        return
    resume = ctx.p("-resume.md").exists()
    prev = (ctx.run.get("review_sessions") or {}).get("skeptical-r%d" % (n - 1))
    if resume and not (isinstance(prev, dict) and prev.get("session_id")):
        resume = False
    ctx.plan = {"resume": resume, "session": prev if resume else None,
                "fresh_reason": "not known: the session ended before the script recorded the round"}
    codex_session(ctx)
    ctx.event("fallback", "the saved Codex attempt of round %d had no session record, so its tokens and its "
                          "session are recorded now" % n)


# ---- step 9: the run script -------------------------------------------------

def run_script(ctx, sid):
    q = shlex.quote
    rv = ctx.reviewer
    prefix = "%s %d " % (ctx.tool, ctx.cap) if ctx.tool else ""
    if ctx.runner == "codex":
        out = "> %s 2> %s; echo $? > %s" % (q(str(ctx.p("-result.txt"))), q(str(ctx.p("-result.stderr"))),
                                              q(str(ctx.p("-result.exit"))))
        if ctx.plan["resume"]:
            cmd = "cd %s && %scodex exec resume -c sandbox_mode=read-only %s - < %s %s" % (
                q(str(ctx.wt)), prefix, q(sid), q(str(ctx.p("-resume.md"))), out)
        else:
            cmd = "cd %s && %scodex exec --sandbox read-only -m %s -c model_reasoning_effort=%s -C %s - < %s %s" % (
                q(str(ctx.wt)), prefix, q(rv["model"]), q(rv["effort"]), q(str(ctx.wt)),
                q(str(ctx.p("-instructions.md"))), out)
    else:
        allow = ",".join([ALLOW % str(ctx.rec).lstrip("/")] + list(ctx.args.allow_extra or []))
        tail = "--append-system-prompt-file %s --allowedTools %s" % (q(str(ctx.p("-instructions.md"))), q(allow))
        out = "> %s 2> %s; echo $? > %s" % (q(str(ctx.p("-result.json"))), q(str(ctx.p("-result.stderr"))),
                                              q(str(ctx.p("-result.exit"))))
        if ctx.plan["resume"]:
            cmd = "cd %s && %sclaude -p --resume %s --model %s --effort %s --output-format json %s < %s %s" % (
                q(str(ctx.wt)), prefix, q(sid), q(rv["model"]), q(rv["effort"]), tail, q(str(ctx.p("-resume.md"))), out)
        else:
            cmd = "cd %s && printf '%%s\\n' \"%s\" | %sclaude -p --model %s --effort %s --output-format json " \
                  "--session-id %s %s %s" % (q(str(ctx.wt)), PROMPT, prefix, q(rv["model"]), q(rv["effort"]), q(sid),
                                             tail, out)
    path = ctx.p("-run.sh")
    path.write_text(cmd + "\n", encoding="utf-8")
    return path


def retire_attempt(ctx):
    n = ctx.n
    ks = [int(m.group(1)) for f in os.listdir(ctx.reviews)
          for m in [re.match(r"skeptical-r%d(?:-[a-z]+)?-attempt(\d+)" % n, f)] if m]
    k = max(ks or [0]) + 1
    for old, new in RETIRE:
        src = ctx.reviews / old.format(n=n)
        if src.exists():
            src.rename(ctx.reviews / new.format(n=n, k=k))
    return k


def run_once(ctx):
    build_instructions(ctx)
    write_reviewer(ctx)
    sid = new_session(ctx)
    script = run_script(ctx, sid)
    subprocess.run(["bash", str(script)])
    if ctx.runner == "codex":
        codex_session(ctx)


def fault_cause(ctx, code):
    """The cause of a block that a non-zero exit names, or None for a plain failure."""
    if code == 124:
        return "timeout"
    if code in (None, 0):
        return None
    text = " ".join(error_lines(ctx)[-20:]).lower()
    if re.search(r"usage limit|rate limit", text):
        return "quota"
    if re.search(r"not logged in|invalid api key|please run /login\b", text):
        return "not logged in"
    return None


def exit_code(ctx):
    text = read_text(ctx.p("-result.exit"))
    return int(text.strip()) if text and text.strip().lstrip("-").isdigit() else None


def launch(ctx):
    """Steps 5 to 9 for one launch, with the resume fallback. Returns nothing."""
    ctx.plan = resolve_round(ctx)
    run_once(ctx)
    if ctx.plan["resume"]:
        code = exit_code(ctx)
        if code != 0 and not fault_cause(ctx, code):
            status = "none" if code is None else str(code)
            retire_attempt(ctx)
            ctx.event("fallback", "the resume exited %s, so the round launches fresh" % status)
            ctx.plan = resolve_round(ctx, force="resume exited %s" % status)
            run_once(ctx)


def run_round(ctx):
    ctx.reviewer = resolve_reviewer(ctx)
    ctx.runner = ctx.reviewer["runner"]
    if not shutil.which(ctx.runner):
        block(ctx, "absent", "command -v %s printed nothing" % ctx.runner)
    find_timeout(ctx)
    startup_check(ctx)
    round_table(ctx)
    prepare_worktree(ctx)
    launch(ctx)


# ---- step 10 to 12: the checks ----------------------------------------------

def denied_list(data):
    out = []
    for item in (data or {}).get("permission_denials") or []:
        ti = item.get("tool_input") if isinstance(item, dict) else item
        if isinstance(ti, dict):
            ti = ti.get("command") or ti.get("file_path") or json.dumps(ti, sort_keys=True)
        out.append(str(ti))
    return out


def is_cannot_mark(line):
    """A line marks a check `Cannot verify` when it is no heading and holds the
    words outside a backtick span that names only them."""
    if line.lstrip().startswith("#"):
        return False
    return "Cannot verify" in re.sub(r"`Cannot verify`", "", line)


def evaluate(ctx):
    n = ctx.n
    reasons = []
    cannot = []
    codex = ctx.runner == "codex"
    code = exit_code(ctx)
    data = None
    if not codex:
        raw = read_text(ctx.p("-result.json"))
        try:
            data = json.loads(raw) if raw else None
            data = data if isinstance(data, dict) else None
        except ValueError:
            data = None
    stderr = read_text(ctx.p("-result.stderr")) or ""
    ev = {"exit": code, "denied": "not applicable: codex" if codex else denied_list(data), "denials_ok": False,
          "report_ok": False, "prev_mismatch": False, "cause": fault_cause(ctx, code)}
    if code is None:
        reasons.append("the exit file is missing")
    elif code != 0:
        reasons.append("exit %d%s" % (code, " (the timeout cap stopped it)" if code == 124 else ""))
    if codex:
        if read_text(ctx.p("-result.txt")) is None:
            reasons.append("the result text is missing")
    elif data is None:
        reasons.append("the result JSON is missing or not JSON")
    elif data.get("is_error"):
        reasons.append("is_error is true in the result JSON")
    if not codex and (data is None or not str(data.get("result") or "").strip()) and "Input must be provided" in stderr:
        reasons.append("the prompt never reached the child (Input must be provided)")
        ctx.noprompt = True
    report_path = ctx.p(".md")
    text = read_text(report_path)
    if text is None and codex:
        out = read_text(ctx.p("-result.txt")) or ""
        m = re.search(r"^Reviewed: (\S+)[^\n]*\n", out, re.M)
        if m and pair_at_end(out[m.start():]):
            body = out[m.end():].strip("\n")
            report_path.write_text("Reviewed: %s\nSource: codex output\n\n%s\n" % (m.group(1), body), encoding="utf-8")
            text = read_text(report_path)
    if text is None and data is not None:
        result = str(data.get("result") or "").strip()
        if pair_at_end(result):
            m = re.search(r"^Reviewed: (\S+)", result, re.M)
            sha = m.group(1) if m else ctx.head
            body = re.sub(r"\A\s*Reviewed: \S+\n", "", result + "\n").strip("\n")
            head = "Reviewed: %s\nSource: result field\n" % sha
            report_path.write_text(head + "\n" + body + "\n", encoding="utf-8")
            text = read_text(report_path)
            ctx.event("fallback", "the report file was missing, so it was written from the result field")
    if text is None:
        reasons.append("no report came back, from the file or from the result field")
    else:
        first = text.split("\n", 1)[0].strip()
        bad = []
        if first != "Reviewed: %s" % ctx.head:
            bad.append("the report opens with `%s`, not `Reviewed: %s`" % (first, ctx.head))
        if not pair_at_end(text):
            bad.append("the report does not end with the verdict pair")
        entry = (ctx.run.get("review_sessions") or {}).get("skeptical-r%d" % n)
        resumed = bool(isinstance(entry, dict) and entry.get("resumed_from"))
        if resumed:
            resume_text = read_text(ctx.p("-resume.md")) or ""
            m = re.search(r"you reviewed (\S+)\.", resume_text)
            ctx.prev_head = m.group(1) if m else ctx.prev_head
            prev = (read_text(ctx.p(".md", n - 1)) or "").split("\n", 1)[0].strip()
            if ctx.prev_head and prev != "Reviewed: %s" % ctx.prev_head:
                bad.append("the previous round's report opens with `%s`, so the resumed reviewer overwrote it" % prev)
                ev["prev_mismatch"] = True
        reasons += bad
        ev["report_ok"] = not bad
        cannot = [x.strip() for x in text.split("\n") if is_cannot_mark(x)]
    ev["denials_ok"] = text is not None
    ev["reasons"] = reasons
    ev["cannot"] = cannot
    return ev


def restore_previous(ctx):
    n = ctx.n
    prev_report = ctx.p(".md", n - 1)
    raw = read_text(ctx.p("-result.json", n - 1))
    try:
        result = str((json.loads(raw) or {}).get("result") or "").strip() if raw else ""
    except ValueError:
        result = ""
    if result and pair_at_end(result):
        body = re.sub(r"\A\s*Reviewed: \S+\n", "", result + "\n").strip("\n")
        prev_report.write_text("Reviewed: %s\nSource: result field\n\n%s\n" % (ctx.prev_head, body), encoding="utf-8")
        ctx.event("fallback", "the previous report was overwritten and is restored from its result field")
    else:
        ctx.event("fallback", "the previous report was overwritten and its result field holds no report: lost")
        ctx.decision("Review round %d report lost" % (n - 1), "recorded, and the round goes on",
                     "skeptical-r%d.md was overwritten by the resumed reviewer of round %d" % (n - 1, n),
                     ["Round: %d" % (n - 1)])


def failure_count(ctx, title):
    text = read_text(ctx.rec / "decisions.md") or ""
    return text.split("\n").count("## " + title)


def failure_path(ctx, ev, reasons):
    n = ctx.n
    title = "Review round %d failed" % n
    prior = failure_count(ctx, title)
    lines = ["Reason: " + "; ".join(reasons)]
    if ctx.noprompt:
        lines.append("Command: " + (read_text(ctx.p("-run.sh")) or "").strip())
    if ev and ev.get("prev_mismatch"):
        restore_previous(ctx)
    ctx.decision(title, "block: the second failure" if prior else "retire the attempt and run the round once more",
                 "reviews/skeptical-r%d-result.* and its siblings" % n, lines)
    if prior:
        tail = own_lines(ctx)[-20:]
        block(ctx, "failed", "the review could not produce a report. Round %d failed a second time: %s. %s"
              % (n, "; ".join(reasons), " ".join(" ".join(tail).split())[-300:]), tail)
    k = retire_attempt(ctx)
    results = dict(ctx.run.get("review_results") or {})
    if str(n) in results:
        del results[str(n)]
        ctx.run_set("review_results", results)
    ctx.event("retry", "round %d failed (%s). The attempt is retired as attempt%d. The round runs once more." % (
        n, "; ".join(reasons), k))
    ctx.noprompt = False
    run_round(ctx)
    settle(ctx)


def write_entry(ctx, ev, denials_ok):
    entry = {"exit": ev["exit"], "denials_ok": denials_ok, "report_ok": ev["report_ok"], "denied": ev["denied"],
             "at": now()}
    ctx.run_set("review_results.%d" % ctx.n, entry)
    ctx.summary.update(exit=ev["exit"], denials_ok=denials_ok, report_ok=ev["report_ok"], denied=ev["denied"])


def settle(ctx, judged=None):
    """Check the attempt on disk and act on the outcome."""
    ev = evaluate(ctx)
    ctx.summary.update(exit=ev["exit"], denials_ok=ev["denials_ok"], report_ok=ev["report_ok"], denied=ev["denied"])
    if ev["cause"]:
        tail = own_lines(ctx)[-20:]
        evidence = " ".join(" ".join(tail).split())[-600:] or "the runner exited %s with no output" % ev["exit"]
        if ev["cause"] == "timeout":
            evidence = "result.exit holds 124: the cap of %d seconds stopped the reviewer. %s" % (ctx.cap, evidence)
        block(ctx, ev["cause"], evidence, tail)
    if ev["reasons"]:
        return failure_path(ctx, ev, ev["reasons"])
    if judged is False:
        return failure_path(ctx, ev, ["the report holds a Cannot verify line that bears on the verdict (judged by "
                                      "the project lead)"])
    if ev["cannot"] and judged is None:
        opts = ""
        if ctx.args.reviewer_paragraph:
            opts += " --reviewer-paragraph %s" % shlex.quote(ctx.args.reviewer_paragraph)
        for rule in ctx.args.allow_extra or []:
            opts += " --allow-extra %s" % shlex.quote(rule)
        lines = ["CANNOT VERIFY: %s" % x for x in ev["cannot"]]
        lines.append("No review_results entry was written. Judge whether each line bears on the verdict, then run: "
                     "python3 %s %s record --denials-ok true|false%s" % (shlex.quote(str(HERE / "review-run.py")),
                                                                         shlex.quote(str(ctx.rec)), opts))
        raise Stop(CANNOT, lines)
    write_entry(ctx, ev, True)


def saved_reviewer(ctx):
    """The reviewer of the round's saved attempt, from `run.review_reviewers[<n>]`.
    The checks of a saved attempt read the files of the runner that made them."""
    entry = (ctx.run.get("review_reviewers") or {}).get(str(ctx.n))
    if isinstance(entry, dict) and entry.get("runner") in EFFORTS:
        ctx.reviewer = dict(entry)
        ctx.runner = entry["runner"]
    elif ctx.p("-result.txt").exists() and not ctx.p("-result.json").exists():
        ctx.runner = "codex"
    else:
        ctx.runner = "claude"


def saved_attempt(ctx):
    """Return True when a saved attempt settled the round with no launch."""
    results = ctx.run.get("review_results") or {}
    rr = results.get(str(ctx.n))
    if isinstance(rr, dict) and rr.get("denials_ok") is True and rr.get("report_ok") is True \
            and ctx.p(".md").exists():
        ctx.event("fallback", "a passing result for round %d is already recorded, so nothing launches" % ctx.n)
        ctx.summary.update(exit=rr.get("exit"), denials_ok=True, report_ok=True, denied=rr.get("denied", []))
        return True
    if ctx.p("-result.json").exists() or ctx.p("-result.txt").exists():
        ctx.event("fallback", "a saved result for round %d is on disk, so the checks run over it before any launch"
                  % ctx.n)
        saved_codex_session(ctx)
        settle(ctx)
        return True
    if ctx.p("-instructions.md").exists():
        k = retire_attempt(ctx)
        ctx.event("retry", "an attempt died before its process finished. It is retired as attempt%d" % k)
    return False


# ---- the output -------------------------------------------------------------

def finish(ctx, code, lines, word=None):
    for line in lines:
        say(line)
    s = ctx.summary
    say("---")
    say("round: %s" % s.get("round", "unknown"))
    say("report: %s" % s.get("report", "unknown"))
    say("exit: %s" % s.get("exit"))
    say("denials_ok: %s" % json.dumps(s.get("denials_ok")))
    say("report_ok: %s" % json.dumps(s.get("report_ok")))
    say("denied: %s" % json.dumps(s.get("denied", [])))
    for line in ctx.events:
        if line.startswith(("fallback:", "retry:")):
            say(line)
    say("status: %s" % (word or STATUS[code]))
    sys.exit(code)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("record_dir")
    ap.add_argument("mode", nargs="?", choices=["run", "record", "skip"], default="run")
    ap.add_argument("--reviewer-paragraph")
    ap.add_argument("--denials-ok", choices=["true", "false"])
    ap.add_argument("--principal-word", help="the principal's own words, for an answer to a block")
    ap.add_argument("--reviewer", help="another reviewer for this run: \"<codex|claude> <model> [<effort>]\"")
    ap.add_argument("--allow-extra", action="append")
    ap.add_argument("--startup-interval", type=float, default=60.0)
    args = ap.parse_args(argv)
    ctx = Round(args)
    try:
        basics(ctx)
        gate(ctx)
        saved_reviewer(ctx)
        if args.mode == "record":
            if args.denials_ok is None:
                raise Stop(REFUSED, ["REFUSED: record needs --denials-ok true|false"])
            if not (ctx.p("-result.json").exists() or ctx.p("-result.txt").exists()):
                raise Stop(REFUSED, ["REFUSED: no saved result for round %d. Run the script without `record`." % ctx.n])
            saved_codex_session(ctx)
            settle(ctx, judged=(args.denials_ok == "true"))
        elif not saved_attempt(ctx):
            run_round(ctx)
            settle(ctx)
    except Stop as stop:
        finish(ctx, stop.code, stop.lines, stop.word)
    finish(ctx, OK, [])


if __name__ == "__main__":
    main(sys.argv[1:])
