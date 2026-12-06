#!/usr/bin/env python3
"""Run the plan review, and write its record.

usage:
  plan-review.py <record-dir> run --plan <id>:<territory>:<k>/<m> [--plan ...]
                 [--principal-word "<words>"] [--reviewer "<codex|claude> <model> [<effort>]"]
  plan-review.py <record-dir> skip --principal-word "<the principal's words>"
  plan-review.py <record-dir> decide --finding "<line>" [--finding ...] [--refactor "<line>" ...] [--owe <id> ...]
  plan-review.py <record-dir> planning
  plan-review.py <record-dir> off
  plan-review.py <record-dir> started

`skills/project-lead/references/plan-review.md` owns how the project lead uses
this script and what it does on each output prefix and exit status. It also
holds the line `Default plan reviewer: <runner> <model> <effort>`, which this
script reads. The script holds no model name.

`run` resolves the reviewer (the charter's `Plan reviewer:` line, then the
`Plan reviewer` section of the repo file, then of the machine file, then the
default line), checks that the runner exists, builds the instructions file from
files, writes `status: reviewing` just before the launch, runs the runner
under a wall clock, reads the exit, the verdict pair and the Codex token count,
and transcribes the report. A review that cannot run is never a skip. `run`
writes `status: blocked` with the cause (`absent`, `not logged in`, `quota`,
`timeout`, `failed` or `setting`), the evidence and the time, adds the block to
`history`, and prints the words for the principal. From a blocked record,
`run` needs `--principal-word`: it is the principal's "try again", and with
`--reviewer` the principal's word to use another reviewer for this run.

In a slice record (`run.goal` and `run.slice`, jerridan/crew#205), the
instructions add one block after `split.md`, `source="slice list"`: one line
per slice of the goal record, `<id>: <reason>; stacks on <id>` or `stacks on
the default branch`, and each plan block names its slice. A record with no
`run.goal` builds the same file as before.

Round 1 reads every plan that exists. `decide` writes `owed`: each plan that
the reviewer cut short (`Review stopped: <id>`), each missing plan, and each
`--owe`. From `decided` with plans owed, `run` is round 2: it reads only the
owed plans, once. No round 3 runs. `started` refuses while a plan is owed, while
a block waits, and before any decision. `skip` needs the principal's words: on
a round 1 block it skips the review, and after round 2 it lets the owed plans
start with no review. `planning` and `off` refuse a record that is past
`planning`.

`decide` writes the counts of its round under `rounds`, and the totals over
the rounds: `labels`, `accepted`, `recommendations`, `findings_by_tag` and
`accepted_by_tag`. Each `--finding` line has the form `Finding: F<k> <label>
(reviewer: <label>, tag: <tag>) — sent to <ic> | declined: <reason>`.

Exit status, and the line that starts the output:
  0   `PLAN REVIEW RAN:`  the report is `reviews/plan-review-r<round>.md`. The
                          `skip`, `decide` and simple commands also exit 0
  22  `BLOCKED:`          `run` wrote the blocked state: tell the principal and wait
  2   usage error or a record that is in the wrong state
  14  `RECORD ERROR:`     a `crew-record.py` call failed

Test options: `--wall-clock <seconds>` replaces the 600-second limit, and
`--poll <seconds>` replaces the 10-second poll of the run script and the wait
for a live script.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
REFS = HERE.parent / "references"
RUBRIC = HERE.parent.parent / "review" / "references" / "severity-rubric.md"
RECORD = HERE / "crew-record.py"
TITLES = {1: "Plan review: which findings does the run act on?",
          2: "Plan review r2: which findings does the run act on?"}
REVIEWER_TITLE = "Plan review: which reviewer runs?"
OWED_TITLE = "Plan review: which plans start with no review?"
LABELS = ("blocking", "suggestion", "nit", "unsure", "don't post", "not real")
TAGS = ("approach", "root-cause", "refactor", "coverage", "split", "design", "boundary", "edge-case", "scope",
        "performance", "security-tradeoff", "interface", "none")
# The effort of a runner when the setting names none. These are not model names.
EFFORTS = {"codex": "medium", "claude": "high"}
WORD = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/\[\]-]*$")
VERDICT = re.compile(r"^Verdict: (plans sound|plan revision needed)$")
COUNT = re.compile(r"^Blocking count: \d+$")
STOPPED = re.compile(r"^\s*Review stopped:\s*(.+?)\s*$", re.M)
ROUND_LINE = ("Round: 2. Each plan above had no whole review in round 1. Answer every question for each plan. "
              "Do not stop on an approach finding, and write no `Review stopped:` line.\n")


class Stop(Exception):
    def __init__(self, code, lines):
        self.code = code
        self.lines = lines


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


def initial():
    return {"status": "planning", "outcome": None, "reason": None, "at": None, "started_at": None, "attempts": 0,
            "try_launches": 0, "tokens_prior": 0, "blocked_at": None, "evidence": None, "decided_by": None,
            "labels": {k: 0 for k in LABELS}, "accepted": 0, "recommendations": 0, "tokens": None, "round": 1,
            "reviewer": None, "history": [], "owed": [], "missing": [], "rounds": {}, "findings_by_tag": {},
            "accepted_by_tag": {}}


def round_of(o):
    value = (o or {}).get("round")
    return value if isinstance(value, int) and value in (1, 2) else 1


def runner_of(o):
    # An older record has no `reviewer`: its review ran on Codex.
    reviewer = (o or {}).get("reviewer")
    return reviewer.get("runner", "codex") if isinstance(reviewer, dict) else "codex"


def reviewer_text(reviewer):
    if not isinstance(reviewer, dict):
        return "none resolved"
    return " ".join(x for x in (reviewer.get("runner"), reviewer.get("model"), reviewer.get("effort")) if x)


class Review:
    def __init__(self, args):
        self.args = args
        self.rec = Path(os.path.abspath(args.record_dir))
        self.reviews = self.rec / "reviews"
        self.round = 1

    @property
    def r(self):
        return self.reviews / ("plan-review-r%d" % self.round)

    def f(self, suffix):
        return Path(str(self.r) + suffix)

    def state(self):
        return json.loads((self.rec / "state.json").read_text(encoding="utf-8"))

    def obj(self):
        o = self.state().get("run", {}).get("plan_review")
        if not isinstance(o, dict):
            return None
        o = dict(o)
        for key in ("history", "owed", "missing"):
            o[key] = list(o.get(key) or [])
        self.round = round_of(o)
        return o

    def crew(self, *argv):
        r = subprocess.run([sys.executable, str(RECORD), str(self.rec), *argv], capture_output=True, text=True)
        if r.returncode != 0:
            raise Stop(14, ["RECORD ERROR: crew-record.py %s failed: %s" % (" ".join(argv[:3]),
                                                                           one_line(r.stderr or r.stdout))])

    def write(self, obj):
        self.crew("run", "set", "plan_review", json.dumps(obj))

    def decision(self, title, answer, citation, lines=()):
        argv = ["decision", "precedent", title, "--answer", one_line(answer), "--citation", one_line(citation),
                "--confidence", "high"]
        for line in lines:
            argv += ["--line", line]
        self.crew(*argv)

    def has_entry(self, title):
        return ("## " + title) in (read_text(self.rec / "decisions.md") or "")


def word_of(rv):
    return " ".join((rv.args.principal_word or "").split())


# ---- the reviewer -----------------------------------------------------------

def parse_reviewer(value):
    words = (value or "").strip().strip("`").split()
    if len(words) not in (2, 3) or words[0] not in EFFORTS or not WORD.match(words[1]):
        return None
    if len(words) == 3 and not re.fullmatch(r"[a-z]+", words[2]):
        return None
    return {"runner": words[0], "model": words[1], "effort": words[2] if len(words) == 3 else EFFORTS[words[0]]}


def section_value(path):
    """The first line under `## Plan reviewer` in a standing-instruction file."""
    text = read_text(os.path.expanduser(path)) if path else None
    inside = False
    for raw in (text or "").splitlines():
        if re.match(r"^#{1,6}\s", raw):
            if inside:
                return None
            inside = bool(re.fullmatch(r"#{1,6}\s*plan reviewer\s*", raw.strip(), re.I))
            continue
        if inside and raw.strip():
            return raw.strip()
    return None


def line_value(path, prefix):
    for raw in (read_text(path) or "").splitlines():
        m = re.match(r"^\s*%s:\s*(.+?)\s*$" % re.escape(prefix), raw, re.I)
        if m:
            return m.group(1).strip("`").strip()
    return None


def resolve_reviewer(rv, o):
    current = o.get("reviewer")
    if isinstance(current, dict) and current.get("source") == "principal":
        return current
    si = rv.state().get("run", {}).get("standing_instructions") or {}
    sources = (("charter", line_value(rv.rec / "charter.md", "Plan reviewer")),
               ("repo", section_value(si.get("repo"))),
               ("machine", section_value(si.get("machine"))),
               ("default", line_value(REFS / "plan-review.md", "Default plan reviewer")))
    for source, value in sources:
        if value:
            parsed = parse_reviewer(value)
            if parsed is None:
                block(rv, "setting", "the %s source names the plan reviewer `%s`, and the script runs only "
                                     "`<codex|claude> <model> [<effort>]`" % (source, value), o)
            parsed["source"] = source
            return parsed
    block(rv, "setting", "no source names a plan reviewer, and plan-review.md has no `Default plan reviewer:` line", o)


# ---- the block --------------------------------------------------------------

def block(rv, cause, evidence, o=None, tail=()):
    o = o or rv.obj()
    o.update(status="blocked", reason=cause, blocked_at=now(), evidence=one_line(evidence), decided_by=None)
    if round_of(o) == 1:
        o["outcome"] = None
    o["history"] = list(o.get("history") or []) + [
        {"at": o["blocked_at"], "event": "blocked", "round": round_of(o), "attempt": int(o.get("attempts") or 0),
         "reason": cause, "evidence": o["evidence"], "reviewer": reviewer_text(o.get("reviewer"))}]
    rv.write(o)
    raise Stop(22, ["BLOCKED: %s. The plan review could not run. Reviewer: %s. The record says `blocked`. Tell the "
                    "principal now: the plan review could not run, the reviewer, the cause, and the evidence below. "
                    "Under an orchestrator, write the same words as a question for the principal. Do not send the "
                    "start word. The ICs stay stopped. Wait for the principal. The principal has three answers. "
                    "\"Try again\": run `run` again with the same arguments and `--principal-word \"<the principal's "
                    "words>\"`. Another reviewer for this run: add `--reviewer \"<codex|claude> <model> [<effort>]\"` "
                    "to that command. Go on with no plan review: run `skip --principal-word \"<the principal's "
                    "words>\"`. Evidence: %s" % (cause, reviewer_text(o.get("reviewer")), one_line(evidence, 300))]
               + list(tail) + ["status: BLOCKED"])


ERROR_PREFIX = re.compile(r"^(?:\x1b\[[0-9;]*m)*(?:ERROR|Error):")


def cause_of(lines, rv, runner, report):
    # Read the cause only from lines that state a fault of the runner. The
    # stderr of Codex holds its messages and the output of its commands, and
    # the stdout of Claude holds the review when it wrote one. A line of
    # that text can say "usage limit" and state no fault. Codex starts a
    # fault line with `ERROR:` or `Error:`. Claude prints a fault alone: a
    # stdout with a `Plans reviewed:` line is a review, so it states none.
    # The runner echoes the prompt to stderr, so the match skips every line
    # that the instructions file holds.
    prompt = {x.strip() for x in (read_text(rv.f("-instructions.md")) or "").split("\n")}
    if runner == "codex":
        said = {x.strip() for x in report if x.strip()}
        lines = [x for x in lines if ERROR_PREFIX.match(x.strip()) and x.strip() not in said]
    elif any(x.startswith("Plans reviewed: ") for x in report):
        lines = [x for x in lines if x not in report]
    own = [x for x in lines if x.strip() and x.strip() not in prompt][-20:]
    text = " ".join(own).lower()
    if re.search(r"usage limit|rate limit", text):
        return "quota"
    if re.search(r"not logged in|invalid api key|please run /login\b", text):
        return "not logged in"
    return "failed"


def skip_checks(rv, o):
    # No login check. `codex login status` can hang on a machine where
    # `codex exec` works (design §15.181), so the review call reports a
    # logged-out account itself, through its exit status and its output.
    runner = o["reviewer"]["runner"]
    if not shutil.which(runner):
        block(rv, "absent", "command -v %s printed nothing" % runner, o)


# ---- the instructions and the run script ------------------------------------

def standing_text(rv):
    si = rv.state().get("run", {}).get("standing_instructions") or {}
    out = []
    for key in ("repo", "machine"):
        path = si.get(key)
        text = read_text(os.path.expanduser(path)) if path else None
        if text:
            out.append(text)
    return out


def goal_slices(rec, run):
    """The slice list of the goal record of a slice record, or [] when it cannot be read."""
    try:
        goal = json.loads((rec.parent / run["goal"] / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    slices = (goal.get("run") or {}).get("slices")
    return [e for e in slices if isinstance(e, dict)] if isinstance(slices, list) else []


def slice_line(entry):
    under = entry.get("stacks_on")
    return "%s: %s; stacks on %s\n" % (entry.get("id"), entry.get("reason"), under or "the default branch")


def build_instructions(rv, o):
    def blk(path, attrs, text=None):
        ident = secrets.token_hex(8)
        text = read_text(path) or "" if text is None else text
        return "<data-%s %s>\n%s%s\n</data-%s>\n\n" % (ident, attrs, text, "" if text.endswith("\n") else "\n", ident)

    parts = [read_text(REFS / "plan-reviewer.md"), read_text(REFS / "review-output.md"), read_text(RUBRIC)]
    parts += standing_text(rv)
    out = "".join(x if x.endswith("\n") else x + "\n" for x in parts) + "\n"
    for name in ("charter", "spec", "split"):
        out += blk(rv.rec / (name + ".md"), 'source="%s.md"' % name)
    if (rv.rec / "diagnosis.md").exists():
        out += blk(rv.rec / "diagnosis.md", 'source="diagnosis.md"')
    run = rv.state().get("run") or {}
    slice_attr = ""
    if run.get("goal") and run.get("slice"):
        slice_attr = ' slice="%s"' % run["slice"]
        out += blk(None, 'source="slice list"', "".join(slice_line(e) for e in goal_slices(rv.rec, run)))
    missing, given = [], []
    for spec in rv.args.plan:
        pid, territory, order = (spec.split(":") + ["", ""])[:3]
        given.append(pid)
        k, _, m = order.partition("/")
        path = rv.rec / "plans" / (pid + ".md")
        if not path.exists():
            missing.append(pid)
            continue
        out += blk(path, 'source="plans/%s.md" package="%s" territory="%s" order="%s of %s"%s'
                   % (pid, pid, territory, k, m, slice_attr))
    if rv.round == 2:
        missing += [x for x in o.get("owed") or [] if x not in given]
    if missing:
        out += "Missing plans: %s.\n" % ", ".join(missing)
    if rv.round == 2:
        out += ROUND_LINE
    o["missing"] = missing
    o["plans"] = given
    rv.reviews.mkdir(parents=True, exist_ok=True)
    rv.f("-instructions.md").write_text(out, encoding="utf-8")


CD_FAILED = "crew: cd to the checkout failed"


def runner_command(reviewer, checkout, sid):
    q = shlex.quote
    tail = '< "$r-instructions.md" > "$r-result.txt" 2> "$r-result.stderr" &'
    if reviewer["runner"] == "claude":
        # The reviewer reads plan text that is not trusted. `--tools` makes the
        # three read tools the only built-in tools, `--strict-mcp-config` with
        # no `--mcp-config` loads no MCP server, `--setting-sources ''` loads
        # no settings file, so no allow rule, hook or plugin of the machine
        # applies, and `dontAsk` denies what is not approved in advance.
        return ("claude -p --model %s --effort %s --session-id %s --tools Read,Grep,Glob "
                "--allowedTools Read,Grep,Glob --strict-mcp-config --setting-sources '' --disable-slash-commands "
                "--permission-mode dontAsk --output-format text %s"
                % (q(reviewer["model"]), q(reviewer["effort"]), q(sid), tail))
    return ("codex exec --sandbox read-only -m %s -c model_reasoning_effort=%s -C %s - %s"
            % (q(reviewer["model"]), q(reviewer["effort"]), q(str(checkout)), tail))


def write_script(rv, checkout, reviewer, sid):
    wall, poll = rv.args.wall_clock, rv.args.poll
    r, qcheckout = shlex.quote(str(rv.r)), shlex.quote(str(checkout))
    text = f'''r={r}
: > "$r-result.txt"; : > "$r-result.stderr"; rm -f "$r-result.exit"
cd {qcheckout} || {{ echo "{CD_FAILED}" > "$r-result.stderr"; echo 1 > "$r-result.exit"; exit 1; }}
{runner_command(reviewer, checkout, sid)}
pid=$!
start=$(date +%s)
while kill -0 "$pid" 2>/dev/null; do
  sleep {poll}
  if [ $(( $(date +%s) - start )) -ge {wall} ]; then
    pkill -P "$pid"; kill "$pid"; sleep 5; kill -9 "$pid" 2>/dev/null
    echo "wall clock: not done {wall} seconds after launch" >> "$r-result.stderr"
    echo 124 > "$r-result.exit"
    exit 124
  fi
done
wait "$pid"
echo $? > "$r-result.exit"
'''
    rv.f("-run.sh").write_text(text, encoding="utf-8")


def launch(rv, o, checkout):
    o["reviewer"] = resolve_reviewer(rv, o)
    skip_checks(rv, o)
    build_instructions(rv, o)
    sid = None
    if o["reviewer"]["runner"] == "claude":
        # `spend.py` prices a Claude session from its transcript, as a reviewer.
        sid = str(uuid.uuid4())
        ids = list(rv.state().get("run", {}).get("review_session_ids") or [])
        rv.crew("run", "set", "review_session_ids", json.dumps(ids + [sid]))
    write_script(rv, checkout, o["reviewer"], sid)
    o.update(status="reviewing", at=now(), attempts=int(o.get("attempts") or 0) + 1,
             try_launches=int(o.get("try_launches", o.get("attempts")) or 0) + 1)
    rv.write(o)
    subprocess.run(["sh", str(rv.f("-run.sh"))], stdout=subprocess.DEVNULL)


# ---- the result -------------------------------------------------------------

def token_count(rv):
    value = None
    lines = (read_text(rv.f("-result.stderr")) or "").split("\n")
    for i, line in enumerate(lines):
        if line == "tokens used":
            value = lines[i + 1] if i + 1 < len(lines) else ""
    digits = re.sub(r"[^0-9]", "", value or "")
    return int(digits) if digits else None


def pgrep(rv):
    # The ids of a run script that still runs. With no `pgrep` on the PATH,
    # none: the script cannot tell, and the next launch writes over nothing live.
    try:
        r = subprocess.run(["pgrep", "-f", str(rv.f("-run.sh"))], capture_output=True, text=True)
    except OSError:
        return []
    return r.stdout.split() if r.returncode == 0 else []


def live(rv):
    return bool(pgrep(rv))


def wait_for_exit(rv):
    # A live script ends itself at the wall clock, so the wait has a bound.
    end = time.time() + rv.args.wall_clock + 60
    while time.time() < end and not rv.f("-result.exit").exists() and live(rv):
        time.sleep(rv.args.poll)


def stop_script(rv):
    # Stop a run script that still runs, and its child, so that no second
    # script writes the result files of the next attempt.
    pids = pgrep(rv)
    for pid in pids:
        subprocess.run(["pkill", "-P", pid], capture_output=True)
        subprocess.run(["kill", pid], capture_output=True)
    time.sleep(0.3)
    for pid in pids:
        subprocess.run(["pkill", "-9", "-P", pid], capture_output=True)
        subprocess.run(["kill", "-9", pid], capture_output=True)


def retire(rv, o):
    # The files of attempt N get the suffix `-attemptN`, so no later retire
    # overwrites an earlier one. The Codex tokens of the retired attempt stay
    # in `tokens_prior`. A Claude attempt has none: its transcript prices it.
    n = max(int(o.get("attempts") or 0), 1)
    prior = int(o.get("tokens_prior") or 0)
    name = rv.r.name
    for old in (name + ".md", name + "-instructions.md", name + "-result.txt", name + "-result.stderr",
                name + "-result.exit"):
        src = rv.reviews / old
        if src.exists():
            if old.endswith("-result.stderr") and runner_of(o) == "codex":
                prior += token_count(rv) or 0
            stem, ext = os.path.splitext(old)
            src.rename(rv.reviews / ("%s-attempt%d%s" % (stem, n, ext)))
    o["tokens_prior"] = prior


def total_tokens(rv, o):
    now_count = token_count(rv) if runner_of(o) == "codex" else None
    prior = int(o.get("tokens_prior") or 0)
    return None if now_count is None and not prior else prior + (now_count or 0)


def pair_at_end(text):
    lines = [x for x in text.rstrip().split("\n") if x.strip()]
    return len(lines) >= 2 and bool(VERDICT.match(lines[-2].strip())) and bool(COUNT.match(lines[-1].strip()))


# ---- the commands -----------------------------------------------------------

def answer_block(rv, o):
    """The principal's answer to a block: "try again", or another reviewer."""
    if o.get("outcome") == "skipped":
        raise Stop(2, ["The principal decided to skip this review. Give the start word with no findings."])
    word = word_of(rv)
    if not word:
        raise Stop(2, ["The review is blocked. It runs again only on the principal's word: give the principal's own "
                       "words in --principal-word. Wait for the principal."])
    reviewer = None
    if rv.args.reviewer:
        reviewer = parse_reviewer(rv.args.reviewer)
        if reviewer is None:
            raise Stop(2, ["--reviewer must read `<codex|claude> <model> [<effort>]`: %s" % rv.args.reviewer[:80]])
    if live(rv):
        stop_script(rv)
    retire(rv, o)
    event = {"at": now(), "event": "another reviewer" if reviewer else "try again", "round": rv.round, "words": word}
    if reviewer:
        reviewer.update(source="principal", principal_word=word)
        o["reviewer"] = reviewer
        event["reviewer"] = reviewer_text(reviewer)
        rv.decision(REVIEWER_TITLE, "%s, for this run" % reviewer_text(reviewer), word)
    o["history"].append(event)
    say("retry: the blocked attempt is retired and the review runs again.")
    o.update(reason=None, blocked_at=None, evidence=None, decided_by=None, try_launches=0)


def cmd_run(rv):
    if not rv.args.plan:
        raise Stop(2, ["run needs --plan <id>:<territory>:<k>/<m> for each package"])
    o = rv.obj()
    if o is None:
        raise Stop(2, ["run.plan_review is absent. Run `planning` first."])
    status = o.get("status")
    if rv.args.reviewer and status != "blocked":
        raise Stop(2, ["--reviewer is the principal's answer to a block, and the review is not blocked."])
    checkout = rv.state().get("run", {}).get("checkout")
    if not checkout:
        raise Stop(2, ["run.checkout is absent in the record"])
    if status == "blocked":
        answer_block(rv, o)
        launch(rv, o, checkout)
    elif status == "planning":
        launch(rv, o, checkout)
    elif status == "decided" and o.get("owed"):
        if rv.round >= 2:
            raise Stop(2, ["Round 2 is the last review. No review read these plans: %s. Tell the principal, and wait. "
                           "On a word to start them with no review, run `skip --principal-word \"<the principal's "
                           "words>\"`." % ", ".join(o["owed"])])
        ids = [x.split(":")[0] for x in rv.args.plan]
        extra = [x for x in ids if x not in o["owed"]]
        if extra:
            raise Stop(2, ["Round 2 reads only the owed plans (%s), and %s is not one." % (
                ", ".join(o["owed"]), ", ".join(extra))])
        rv.round = 2
        # The Codex tokens of round 1 stay in the total of every attempt.
        o.update(round=2, try_launches=0, reason=None, blocked_at=None, evidence=None,
                 tokens_prior=int(o.get("tokens") or 0))
        launch(rv, o, checkout)
    elif status == "reviewing":
        if not rv.f("-result.exit").exists():
            if live(rv):
                say("wait: %s still runs, so the script waits for its exit file" % rv.f("-run.sh").name)
                wait_for_exit(rv)
            if not rv.f("-result.exit").exists() and not live(rv):
                if int(o.get("try_launches", o.get("attempts")) or 0) >= 2:
                    block(rv, "failed", "the run script died with the session twice since the last start or "
                                        "try again", o)
                retire(rv, o)
                say("retry: the run script died with the session. The attempt is retired and the review runs once more.")
                launch(rv, o, checkout)
            elif not rv.f("-result.exit").exists():
                stop_script(rv)
                block(rv, "timeout", "the live run script left no exit file", o)
    else:
        raise Stop(2, ["run.plan_review.status is %s, and run needs planning, reviewing, blocked, or decided with "
                       "owed plans." % status])
    code_text = read_text(rv.f("-result.exit")) or ""
    code = int(code_text.strip()) if code_text.strip().lstrip("-").isdigit() else None
    o = rv.obj()
    o["tokens"] = total_tokens(rv, o)
    if code == 124:
        block(rv, "timeout", "result.exit holds 124: not done at the wall clock", o)
    if code == 1 and CD_FAILED in (read_text(rv.f("-result.stderr")) or ""):
        block(rv, "failed", CD_FAILED + ": " + str(checkout), o)
    if code != 0:
        lines_all = (read_text(rv.f("-result.stderr")) or "").rstrip("\n").split("\n")
        report = (read_text(rv.f("-result.txt")) or "").rstrip("\n").split("\n")
        if runner_of(o) == "claude":
            # `claude -p` prints its own errors to stdout.
            lines_all += report
        lines_all = [x for x in lines_all if x.strip()]
        tail = lines_all[-20:]
        evidence = " ".join(" ".join(tail).split())[-600:] or "the runner exited %s with no output" % code
        block(rv, cause_of(lines_all, rv, runner_of(o), report), evidence, o, tail)
    result = read_text(rv.f("-result.txt")) or ""
    if not pair_at_end(result):
        block(rv, "failed", "result.txt ends with no Verdict and Blocking count pair", o)
    lines = result.split("\n")
    start = next((i for i, x in enumerate(lines) if re.match(r"Plans reviewed: ", x)), None)
    note = []
    if start is None:
        note.append("notice: result.txt has no `Plans reviewed:` line, so the whole text is the report")
        lines = ["Plans reviewed: unknown"] + lines
        start = 0
    report = [lines[start], "Source: %s output" % runner_of(o)] + lines[start + 1:]
    rv.f(".md").write_text("\n".join(report), encoding="utf-8")
    rv.write(o)
    raise Stop(0, note + ["PLAN REVIEW RAN: read %s, label every finding, then run `decide`. tokens: %s" % (
        rv.f(".md"), o["tokens"]), "status: RAN"])


def cmd_skip(rv):
    word = word_of(rv)
    if not word:
        raise Stop(2, ["skip needs --principal-word with the principal's own words. Only the principal can decide "
                       "to go on with no plan review."])
    o = rv.obj()
    if o is None:
        raise Stop(2, ["run.plan_review is absent. Run `planning` first."])
    status = o.get("status")
    event = {"at": now(), "event": "skip", "round": rv.round, "words": word}
    if status == "blocked" and rv.round == 1:
        if o.get("outcome") is not None and o.get("decided_by") != "principal":
            raise Stop(2, ["run.plan_review.outcome is already %s." % o["outcome"]])
        o.update(outcome="skipped", decided_by="principal")
        o["history"].append(event)
        rv.write(o)
        rv.decision(TITLES[1], "skipped by the principal: %s" % o.get("reason"), word)
        raise Stop(0, ["ok: the record and the decisions.md entry are written. Add the hand-over line, then give the "
                       "start word with no findings."])
    if (status == "blocked" and rv.round == 2) or (status == "decided" and rv.round == 2 and o.get("owed")):
        ids = list(o.get("owed") or [])
        event["plans"] = ids
        o["history"].append(event)
        o.update(status="decided", owed=[])
        rv.write(o)
        rv.decision(OWED_TITLE, "the principal starts %s with no review" % (", ".join(ids) or "no plan"), word)
        raise Stop(0, ["ok: no plan is owed a review now. Give the start word to the ICs that wait."])
    raise Stop(2, ["skip needs a blocked review, or plans owed a review after round 2, and the status is %s." % status])


def round_plans(rv, o):
    """The package ids that this round read. An older record names none: then
    the package ids of `state.json`."""
    plans = o.get("plans")
    if isinstance(plans, list) and plans:
        return [str(x) for x in plans]
    return [str(p.get("id")) for p in rv.state().get("packages") or [] if isinstance(p, dict) and p.get("id")]


def owed_ids(rv, o):
    """The plans that the reviewer stopped on, and each `--owe`, as known ids.

    The ids of a `Review stopped:` line are free model output, so each loses
    its backticks, quotes, brackets and end punctuation first. An `--owe` id
    must name a plan of the round. A stopped id that still names no plan stops
    `decide` with no write, unless `--owe` names the plans that the reviewer
    stopped on: then the project lead has said which plans they are. So no
    plan loses its review, and the run is never stuck.
    """
    plans = round_plans(rv, o)
    owe = list(rv.args.owe or [])
    bad = [x for x in owe if plans and x not in plans]
    if bad:
        raise Stop(2, ["--owe %s names no plan of this round (%s)." % (", ".join(bad), ", ".join(plans))])
    found, unknown = set(), []
    if rv.round == 1:
        for m in STOPPED.finditer(read_text(rv.f(".md")) or ""):
            for raw in re.split(r"[,\s]+", m.group(1)):
                pid = raw.strip("`'\"*_()[]<>.,;:!?")
                if not pid:
                    continue
                if not plans or pid in plans:
                    found.add(pid)
                else:
                    unknown.append(raw)
    if unknown and not owe:
        raise Stop(2, ["The report has `Review stopped:` %s, which names no plan of this round (%s). Nothing is "
                       "written. Read the report, then run `decide` again with --owe <id> for each plan that the "
                       "reviewer stopped on." % (", ".join(unknown), ", ".join(plans))])
    return found | set(owe)


FINDING = re.compile(r"^Finding: F\d+ (.+?) \(reviewer: ([^,)]*), tag: ([a-z-]+)\)")


def cmd_decide(rv):
    findings = rv.args.finding or []
    refactors = rv.args.refactor or []
    counts = {k: 0 for k in LABELS}
    by_tag, accepted_by_tag = {}, {}
    accepted = 0
    for line in findings:
        m = FINDING.match(line)
        if not m or m.group(1) not in counts or m.group(3) not in TAGS:
            raise Stop(2, ["a --finding line must read `Finding: F<k> <label> (reviewer: <label>, tag: <tag>) — ...` "
                           "with a label of %s and a tag of %s: %s" % (", ".join(LABELS), ", ".join(TAGS), line[:80])])
        counts[m.group(1)] += 1
        by_tag[m.group(3)] = by_tag.get(m.group(3), 0) + 1
        rest = line.split("—", 1)[-1]
        if "sent to" in rest and "declined:" not in rest:
            accepted += 1
            accepted_by_tag[m.group(3)] = accepted_by_tag.get(m.group(3), 0) + 1
    for line in refactors:
        if not line.startswith("Refactor:"):
            raise Stop(2, ["a --refactor line must start `Refactor:`: %s" % line[:80]])
    o = rv.obj()
    if o is None or o.get("status") not in ("reviewing", "decided"):
        raise Stop(2, ["run.plan_review.status is %s, and decide needs reviewing." % (o or {}).get("status")])
    stopped_and_owe = owed_ids(rv, o)
    title = TITLES[rv.round]
    if o["status"] == "decided" and rv.has_entry(title):
        raise Stop(2, ["Round %d is already decided." % rv.round])
    rounds = dict(o.get("rounds") or {})
    rounds[str(rv.round)] = {"labels": counts, "accepted": accepted, "recommendations": len(refactors),
                             "findings_by_tag": by_tag, "accepted_by_tag": accepted_by_tag}
    total = {"labels": {k: 0 for k in LABELS}, "accepted": 0, "recommendations": 0, "findings_by_tag": {},
             "accepted_by_tag": {}}
    for part in rounds.values():
        for k in LABELS:
            total["labels"][k] += part["labels"].get(k, 0)
        total["accepted"] += part["accepted"]
        total["recommendations"] += part["recommendations"]
        for key in ("findings_by_tag", "accepted_by_tag"):
            for tag, n in part[key].items():
                total[key][tag] = total[key].get(tag, 0) + n
    owed = set(o.get("missing") or []) | owed_ids(rv, o)
    o.update(total, outcome="ran", status="decided", rounds=rounds, owed=sorted(owed))
    rv.write(o)
    rv.decision(title, "%d of %d findings sent to the ICs" % (accepted, len(findings)),
                "reviews/plan-review-r%d.md" % rv.round, list(findings) + list(refactors))
    if not o["owed"]:
        raise Stop(0, ["ok: the record and the decisions.md entry are written. Send the start words."])
    if rv.round == 1:
        raise Stop(0, ["ok: the record and the decisions.md entry are written. Plans owed a review: %s. Send no start "
                       "word to an IC whose territory holds an owed plan: send it `Revise <id>` with the accepted "
                       "findings, or `Write <id>` for a missing plan, and wait for `Plans written:`. Send the start "
                       "word to every other IC. Then run `run` with one --plan for each owed plan." % ", ".join(o["owed"])])
    raise Stop(0, ["ok: the record and the decisions.md entry are written. No review read these plans: %s. Tell the "
                   "principal, and wait. On a word to start them with no review, run `skip --principal-word \"<the "
                   "principal's words>\"`. Send the start word to every IC with no such plan." % ", ".join(o["owed"])])


def cmd_simple(rv, name):
    o = rv.obj()
    if name in ("planning", "off"):
        if o is not None and o.get("status") != "planning":
            raise Stop(2, ["run.plan_review.status is %s, so %s would erase it. A block waits for the principal." % (
                o.get("status"), name)])
        o = initial()
        if name == "off":
            o.update(status="started", outcome="off", started_at=now())
        rv.write(o)
        raise Stop(0, ["ok"])
    if o is None:
        raise Stop(2, ["run.plan_review is absent. Run `planning` or `off` first."])
    if o.get("status") == "blocked" and o.get("outcome") != "skipped":
        raise Stop(2, ["The plan review is blocked. Wait for the principal."])
    if o.get("outcome") is None:
        raise Stop(2, ["No decision yet: run the review and `decide`, or wait for the principal."])
    if o.get("owed"):
        raise Stop(2, ["Plans are owed a review: %s. They start only after their review or the principal's word."
                       % ", ".join(o["owed"])])
    o.update(status="started", started_at=now())
    rv.write(o)
    raise Stop(0, ["ok"])


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("record_dir")
    ap.add_argument("command", choices=["run", "skip", "decide", "planning", "off", "started"])
    ap.add_argument("--plan", action="append")
    ap.add_argument("--principal-word")
    ap.add_argument("--reviewer")
    ap.add_argument("--finding", action="append")
    ap.add_argument("--refactor", action="append")
    ap.add_argument("--owe", action="append")
    ap.add_argument("--wall-clock", type=int, default=600)
    ap.add_argument("--poll", type=int, default=10)
    args = ap.parse_args(argv)
    rv = Review(args)
    try:
        {"run": cmd_run, "skip": cmd_skip, "decide": cmd_decide}.get(args.command, lambda r: cmd_simple(r, args.command))(rv)
    except Stop as stop:
        for line in stop.lines:
            say(line)
        sys.exit(stop.code)


if __name__ == "__main__":
    main(sys.argv[1:])
