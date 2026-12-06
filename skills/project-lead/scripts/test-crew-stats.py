#!/usr/bin/env python3
"""Seeded test of crew-stats.py: the plan review and goal check figures, a
session that several records share, the cost by role, the paths, the Codex
cost, the result counts, the escalation count of an older record, and the
decision count of a record with the step log and of an older record with the
ritual entries, and the feature-use table.

usage: python3 skills/project-lead/scripts/test-crew-stats.py

It builds temporary record roots and a temporary HOME with stub transcripts,
runs `crew-stats.py --record-root <tmp>` with `--json` and without, and checks
the numbers. The last line is
`N of M checks passed`. The exit code is 0 only when N equals M.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "crew-stats.py")
PY = sys.executable

T = tempfile.mkdtemp(prefix="crew-stats-test-")
passed = 0
total = 0


def check(label, ok):
    global passed, total
    total += 1
    if ok:
        passed += 1
        print("ok   " + label)
    else:
        print("FAIL " + label)


def seed(name, run, files=None, decisions=None):
    d = os.path.join(T, name)
    os.makedirs(os.path.join(d, "reviews"))
    run = dict(run, run_state="delivered")
    state = {"run": run, "packages": [{"id": "p1", "band": "standard"}]}
    with open(os.path.join(d, "state.json"), "w") as f:
        json.dump(state, f)
    with open(os.path.join(d, "charter.md"), "w") as f:
        f.write("charter\n")
    for fname, text in (files or {}).items():
        with open(os.path.join(d, "reviews", fname), "w") as f:
            f.write(text)
    if decisions is not None:
        with open(os.path.join(d, "decisions.md"), "w") as f:
            f.write(decisions)


def report(verdict, counts):
    return ("Plans reviewed: 2\nSource: codex output\n\n### F1. A\nSeverity: blocking\n\n"
            "Findings: %s\nVerdict: %s\nBlocking count: 1\n" % (counts, verdict))


LABELS = {"blocking": 1, "suggestion": 2, "nit": 1, "unsure": 0, "don't post": 1, "not real": 0}
SEED_FILES = {
    "plan-review-r1.md": report("plan revision needed", "1 blocking, 2 suggestion, 1 nit, 0 unsure"),
}
for n in ("plan-review-r1-instructions.md", "plan-review-r1-run.sh", "plan-review-r1-result.txt",
          "plan-review-r1-result.stderr", "plan-review-r1-result.exit", "plan-review-r1-attempt1.md",
          "plan-review-r1-instructions-attempt1.md", "plan-review-r1-result-attempt1.txt",
          "plan-review-r1-result-attempt1.stderr", "plan-review-r1-result-attempt1.exit"):
    SEED_FILES[n] = "x\n"

seed("ran-run", {"plan_review": {"status": "started", "outcome": "ran", "reason": None, "attempts": 1,
                                 "labels": LABELS, "accepted": 3, "recommendations": 2, "tokens": 1000}},
     SEED_FILES)
# A record with tags (#212): two tagged findings of approach, one of design and
# one with the tag none, which is an untagged finding of a tagged review.
TAGGED_LABELS = {"blocking": 1, "suggestion": 2, "nit": 0, "unsure": 0, "don't post": 1, "not real": 0}
seed("tagged-run", {"plan_review": {"status": "started", "outcome": "ran", "reason": None, "attempts": 1,
                                    "labels": TAGGED_LABELS, "accepted": 1, "recommendations": 0, "tokens": None,
                                    "findings_by_tag": {"approach": 2, "design": 1, "none": 1},
                                    "accepted_by_tag": {"approach": 1}}})
# A critic report of an older record: its review kind still parses.
seed("old-critic-run", {}, {"spec-critic-r1.md": "### F1. A\nSeverity: nit\n\nFindings: 0 blocking, 0 suggestion, 1 nit, "
                                               "0 unsure\nVerdict: ready to split\nBlocking count: 0\n"})
seed("timeout-run", {"plan_review": {"status": "started", "outcome": "skipped", "reason": "timeout",
                                     "attempts": 1, "labels": {k: 0 for k in LABELS}, "accepted": 0,
                                     "recommendations": 0, "tokens": 500}})
seed("blocked-run", {"plan_review": {"status": "blocked", "outcome": None, "reason": "quota", "attempts": 1,
                                      "blocked_at": "2026-12-02T00:00:00Z", "evidence": "usage limit",
                                      "labels": {k: 0 for k in LABELS}, "accepted": 0,
                                      "recommendations": 0, "tokens": 200}})
# A block in round 2 keeps `outcome: ran` from round 1: it still waits for the principal.
seed("blocked-r2-run", {"plan_review": {"status": "blocked", "outcome": "ran", "round": 2, "reason": "quota",
                                        "attempts": 2, "labels": {k: 0 for k in LABELS}, "accepted": 0,
                                        "recommendations": 0, "tokens": None, "findings_by_tag": {},
                                        "accepted_by_tag": {}}})
seed("principal-run", {"plan_review": {"status": "started", "outcome": "skipped", "reason": "not logged in",
                                       "decided_by": "principal", "attempts": 1,
                                       "labels": {k: 0 for k in LABELS}, "accepted": 0,
                                       "recommendations": 0, "tokens": 300}})
OLD_SKIPS = [{"step": step, "package": None, "deliverable": None, "reason": "older record: no spec",
              "at": "2026-10-01T00:00:00Z"} for step in ("spec-critic", "plan-review")]
seed("old-skip-run", {"steps_skipped": OLD_SKIPS})
seed("bad-run", {"plan_review": "broken"})
seed("badlabels-run", {"plan_review": {"outcome": "ran", "labels": "none"}})
seed("sound-run", {}, {"plan-review-r1.md": report("plans sound", "0 blocking, 0 suggestion, 0 nit, 0 unsure")})


def goal_report(verdict, blocking, check=True):
    return ("Reviewed: abc123\n" + ("Check: goal\n" if check else "") +
            "\n### F1. A\nSeverity: blocking\n\nFindings: %d blocking, 0 suggestion, 0 nit, 0 unsure\n"
            "Verdict: %s\nBlocking count: %d\n" % (blocking, verdict, blocking))


# The goal checks (removed, design §15.176): a miss the project lead kept, a miss the
# project lead relabelled to accepted, and an older skeptical report with no
# `Check: goal` line, which is no goal check.
seed("goal-miss-run", {}, {"skeptical-r1.md": goal_report("patch round needed", 2),
                           "skeptical-r1-reply.md": "ledger\n\nVerdict after labels: patch round needed\n"})
seed("goal-relabel-run", {}, {"skeptical-r1.md": goal_report("patch round needed", 1),
                              "skeptical-r1-reply.md": "ledger\n\nVerdict after labels: accepted\n"})
seed("old-skeptical-run", {}, {"skeptical-r1.md": goal_report("patch round needed", 1, check=False)})


def council(title, *lines):
    return "## %s\nRoute: council\n%s\nTimestamp: 2026-12-01T10:00:00Z\n" % (title, "\n".join(lines))


# The council entries. The three-line entry is `Prior`, `Answer` and `Losing`,
# the rebuttal. The old entry shape adds `Positions`, `Models` and `Spend`.
NEW_KEPT = council("Q1", "Prior: the client owns it (medium)", "Answer: The client owns it.",
                   "Citation: src/a.ts:1", "Losing: the call-site case fails on src/a.ts:61.",
                   "Confidence: high")
NEW_CHANGED = council("Q2", "Prior: a flag (low)", "Answer: a column on the record table.",
                      "Citation: src/b.ts:2", "Losing: the flag cannot hold two values.",
                      "Confidence: medium")
NEW_PENDING = council("Q3", "Prior: a flag (low)", "Answer: pending", "Confidence: pending")
OLD_KEPT = council("Q4", "Prior: the client owns it (medium)", "Positions: A. the client owns it. B. each call site owns it.",
                   "Answer: A - the client owns it.", "Citation: src/c.ts:3", "Losing: B lost.", "Confidence: high",
                   "Models: 1 advocate, sonnet. Adjudicated at opus.", "Spend: 1,000 tokens")
OLD_OVERTURNED = council("Q5", "Prior: a flag (low)", "Positions: A. a flag. B. a column.",
                         "Answer: B - a column.", "Citation: src/d.ts:4", "Losing: A lost.", "Confidence: medium",
                         "Models: 1 advocate, sonnet. Adjudicated at opus.", "Spend: 2,000 tokens")
OLD_MANY = council("Q6", "Prior: a (low)", "Positions: A. a. B. b.", "Answer: B - b.",
                    "Citation: src/e.ts:5", "Losing: A lost.", "Confidence: medium",
                    "Models: 2 advocates, sonnet. Adjudicated at opus.", "Spend: 4,000 tokens")
NEW_NONE = council("Q7", "Prior: none", "Answer: a column.", "Citation: src/f.ts:6", "Losing: x.", "Confidence: low")
NEW_NO_ANSWER = council("Q8", "Prior: a flag (low)", "Citation: src/g.ts:7", "Confidence: low")
OLD_NO_SPEND = council("Q9", "Prior: a (low)", "Positions: A. a. B. b.", "Answer: A - a.", "Citation: src/h.ts:8",
                       "Losing: B lost.", "Confidence: low", "Models: 1 advocate, sonnet. Adjudicated at opus.")
seed("edge-council-run", {}, decisions=NEW_NONE + "\n" + NEW_NO_ANSWER + "\n" + OLD_NO_SPEND)
seed("new-council-run", {}, decisions=NEW_KEPT + "\n" + NEW_CHANGED + "\n" + NEW_PENDING)
seed("old-council-run", {}, decisions=OLD_KEPT + "\n" + OLD_OVERTURNED + "\n" + OLD_MANY)

# The step log (#203): a new record holds `run.steps` and no ritual entry; an
# older record holds the three ritual entries. Both hold the same council, the
# same preference and the same skipped step, so both count the same choices.
PREFERENCE = ("## Which name does the flag take?\nRoute: preference\nAnswer: --fast\nCitation: the principal\n"
              "Confidence: high\nTimestamp: 2026-12-01T10:00:00Z\n")
RITUAL = ("## Which path does this goal take?\nRoute: precedent\nAnswer: change\nCitation: SKILL.md\n"
          "Confidence: high\nTimestamp: 2026-12-01T09:00:00Z\n\n"
          "## Preference sweep: what does the principal want that the repo cannot say?\nRoute: preference\n"
          "Answer: none\nCitation: charter\nConfidence: high\nTimestamp: 2026-12-01T09:01:00Z\n\n"
          "## Which worktree base does this run use?\nRoute: precedent\nAnswer: /r\nCitation: full-path.md\n"
          "Confidence: high\nTimestamp: 2026-12-01T09:02:00Z\n")
SHAPE_SKIP = [{"step": "plan-review", "package": None, "deliverable": None, "reason": "older record: no spec",
               "at": "2026-12-01T09:03:00Z"}]
NEW_STEPS = [{"step": "path", "at": "2026-12-01T09:00:00Z", "detail": "change"},
             {"step": "sweep", "at": "2026-12-01T09:01:00Z", "detail": "Which name does the flag take?"},
             {"step": "launch-check", "at": "2026-12-01T09:02:00Z", "detail": "/r"}]
seed("new-shape-run", {"path": "change", "steps": NEW_STEPS, "steps_skipped": SHAPE_SKIP},
     decisions=NEW_KEPT + "\n" + PREFERENCE)
seed("old-shape-run", {"steps_skipped": SHAPE_SKIP}, decisions=RITUAL + "\n" + NEW_KEPT + "\n" + PREFERENCE)


# An older record: a `light` package, a package that moved up a band with a
# `band_history` list, and a two-band package. crew-stats.py still reads all
# three, and no longer prints a promotion count (design section 15.175).
d = os.path.join(T, "old-band-run")
os.makedirs(os.path.join(d, "reviews"))
with open(os.path.join(d, "state.json"), "w") as f:
    json.dump({"run": {"run_state": "delivered"}, "packages": [
        {"id": "a", "band": "light", "band_history": [{"predicted": "light", "actual": "light", "cause": None}],
         "fix_rounds_used": 1},
        {"id": "b", "band": "deep", "fix_rounds_used": 2, "band_history": [
            {"predicted": "standard", "actual": "standard", "cause": None},
            {"predicted": "standard", "actual": "deep", "cause": "BLOCKED"}]},
        {"id": "c", "band": "standard"}]}, f)
with open(os.path.join(d, "charter.md"), "w") as f:
    f.write("charter\n")


def skip_section(out):
    """The text between the "Steps skipped by rule" heading and the "Plan reviews" heading."""
    return out.split("Steps skipped by rule")[-1].split("Plan reviews")[0]


# The cost scenarios live apart from the record root above, so neither run
# reads the other's records.
T2 = tempfile.mkdtemp(prefix="crew-stats-cost-")
HOME = os.path.join(T2, "home")
PROJECTS = os.path.join(HOME, ".claude", "projects")
ROOTS = os.path.join(T2, "roots")


def env():
    e = dict(os.environ, HOME=HOME)
    e.pop("CLAUDE_CONFIG_DIR", None)
    e.pop("CREW_RECORD_ROOT", None)
    return e


def run(args, root=None):
    return subprocess.run([PY, SCRIPT, "--record-root", root or T] + args, capture_output=True, text=True, env=env())


# --- the cost scenarios: shared sessions, roles, Codex, results ---------------
# One haiku message prices at $5 per million output tokens, so `usd` dollars
# is `usd * 200000` output tokens.

def sid(n):
    return "%08x-0000-4000-8000-%012x" % (n, n)


def session(n, usd, checkout="-x-checkout"):
    path = os.path.join(PROJECTS, checkout, sid(n) + ".jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    entry = {"type": "assistant", "uuid": "m%d" % n,
             "message": {"id": "msg-%d-%s" % (n, checkout), "model": "claude-haiku-4",
                         "usage": {"input_tokens": 0, "output_tokens": int(usd * 200000)}}}
    with open(path, "w") as f:
        f.write(json.dumps(entry) + "\n")


def scenario(root, name, run_fields, state=None):
    d = os.path.join(ROOTS, root, name)
    os.makedirs(d)
    full = dict({"run": dict({"run_state": "delivered", "created_at": "2026-01-01T00:00:00Z"}, **run_fields),
                 "packages": [{"id": "p1", "band": "standard"}], "deliverables": []}, **(state or {}))
    with open(os.path.join(d, "state.json"), "w") as f:
        json.dump(full, f)
    with open(os.path.join(d, "charter.md"), "w") as f:
        f.write("charter\n")


def stored(usd, by_session=None, by_role=None):
    t = {"measured_at": "2026-01-02T00:00:00Z", "total_tokens": 1, "usd_list_price": usd, "by_model": {}}
    if by_session is not None:
        t["by_session"] = by_session
    if by_role is not None:
        t["by_role"] = {role: {"usd": v} for role, v in by_role.items()}
    return {"transcript": t}


def stats(root, *flags):
    r = run(["--json"] + list(flags), os.path.join(ROOTS, root))
    data = json.loads(r.stdout) if r.returncode == 0 else {}
    return r, data, {x["run"]: x for x in data.get("records", [])}


def text(root, *flags):
    return run(list(flags), os.path.join(ROOTS, root))


def state_name_checks():
    """A new record holds `pr-opened` and an old one `draft-pr-opened`: both end an interrupted run."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("crew_stats", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for name in ("pr-opened", "draft-pr-opened"):
        state = {"run": {"run_state": "interrupted", "delivered_at": "2026-01-01T00:00:00Z"},
                 "deliverables": [{"id": "d1", "state": name}]}
        check("an interrupted run with a %s deliverable has ended" % name, mod.run_end(state) is not None)
    open_state = {"run": {"run_state": "interrupted", "delivered_at": "2026-01-01T00:00:00Z"},
                  "deliverables": [{"id": "d1", "state": "in-flight"}]}
    check("an interrupted run with an in-flight deliverable has not ended", mod.run_end(open_state) is None)


def near(a, b):
    return a is not None and b is not None and abs(a - b) < 0.01


A, B, A2, B2, C, D, E, F, G, U, S, V, FS, H, PM = (sid(n) for n in range(1, 16))
session(1, 40)
session(2, 30)
session(9, 8)
session(10, 2)
session(12, 2)
session(13, 2)
session(14, 8)
session(16, 7, "-x-fco")
session(17, 4, "-x-pco")

# The seven records of the issue, with their transcripts: four name A, three name B.
for i in range(4):
    scenario("seven-live", "a%d" % i, {("review_session_ids" if i == 3 else "session_ids"): [A],
                                       "spend": stored(40)})
for i in range(3):
    scenario("seven-live", "b%d" % i, {"session_ids": [B], "spend": stored(30)})
# The same seven with no transcript and no by_session: identical root sets.
for i in range(4):
    scenario("seven-stored", "a%d" % i, {"session_ids": [A2], "spend": stored(41 if i == 2 else 40)})
for i in range(3):
    scenario("seven-stored", "b%d" % i, {"session_ids": [B2], "spend": stored(30)})
# Shared C, different root sets, no figure for C: both out of every total.
scenario("differ", "x1", {"session_ids": [C, D], "spend": stored(50)})
scenario("differ", "x2", {"session_ids": [C], "spend": stored(20)})
scenario("differ", "z", {"session_ids": [sid(90)], "spend": stored(5)})
# Shared E with stored per-session figures and no transcript.
scenario("by-session", "y1", {"session_ids": [E], "spend": stored(12, {E: {"role": "project_lead", "usd": 12}})})
scenario("by-session", "y2", {"session_ids": [E, F], "spend": stored(15, {E: {"role": "project_lead", "usd": 12},
                                                                       F: {"role": "project_lead", "usd": 3}})})
# One record holds shared and unshared cost.
scenario("mix", "m1", {"session_ids": [G, U]})
scenario("mix", "m2", {"session_ids": [G]})
# The shared root S has no transcript, the unshared root V has one.
scenario("partial", "q1", {"session_ids": [S, V], "spend": stored(9)})
scenario("partial", "q2", {"session_ids": [S], "spend": stored(7)})
scenario("partial", "z", {"session_ids": [sid(91)], "spend": stored(5)})
# --repo wins, also for a record that shares a session.
scenario("repo", "f", {"session_ids": [FS]})
scenario("repo", "g1", {"session_ids": [H]})
scenario("repo", "g2", {"session_ids": [H]})
# --reprice with no session transcript falls back to the checkout.
scenario("reprice", "p1", {"session_ids": [PM], "spend": stored(3, by_role={"project_lead": 3})},
         {"repo": "/x/pco"})
# Roles, paths, results and Codex.
RESULT_PUSH = {"pr_url": "u1", "review_comments": {"total": 4, "inline": 2, "reviews": 1, "conversation": 1},
               "commits_after_ready": 3, "commits_after_ready_method": "push"}
RESULT_DATE = {"pr_url": "u3", "review_comments": {"total": 1, "inline": 0, "reviews": 0, "conversation": 1},
               "commits_after_ready": 2, "commits_after_ready_method": "committer_date"}
scenario("misc", "k1", {"path": "change", "plan_review": {"outcome": "ran", "labels": {}, "tokens": 1000000},
                        "spend": stored(8, by_role={"project_lead": 6, "ic": 2})},
         {"deliverables": [{"id": "d1", "pr_url": "u1", "results": RESULT_PUSH}]})
scenario("misc", "k2", {"path": "investigation", "spend": stored(2)},
         {"deliverables": [{"id": "d1", "pr_url": "u2"}]})
scenario("misc", "k3", {"spend": stored(1, by_role={"project_lead": 1})},
         {"deliverables": [{"id": "d1", "pr_url": "u3", "results": RESULT_DATE}]})
scenario("planphase", "pp1", {"spend": stored(5, by_role={"project_lead": 3, "plan_phase": 2})},
         {"deliverables": [{"id": "d1", "pr_url": "u5"}]})
scenario("misc", "k4", {"kind": "review", "spend": stored(1, by_role={"reviewer": 1})},
         {"deliverables": [{"id": "d1", "pr_url": "u4"}]})


# Interrupted runs (jerridan/crew#218), in two groups: before and after the
# hand-over. The costs are powers of two, so each sum names its members.
DONE = [{"id": "d1", "state": "pr-opened", "pr_url": "https://x/pull/1"}]
OPEN = [{"id": "d1", "state": "in-flight"}]
def stop(stage):
    return {"at": "2026-01-03T00:00:00Z", "stage": stage, "reason": "logout"}
scenario("interrupted", "i-before", {"run_state": "interrupted", "spend": stored(1),
                                     "interruptions": [stop("before-dispatch")]}, {"deliverables": OPEN})
scenario("interrupted", "i-after", {"run_state": "interrupted", "spend": stored(2),
                                    "interruptions": [stop("package-in-flight"), stop("after-hand-over")]},
         {"deliverables": OPEN})
scenario("interrupted", "i-old-delivered-at", {"run_state": "interrupted", "spend": stored(4),
                                               "delivered_at": "2026-01-02T00:00:00Z"}, {"deliverables": OPEN})
scenario("interrupted", "i-old-terminal", {"run_state": "interrupted", "spend": stored(8)}, {"deliverables": DONE})
scenario("interrupted", "i-old-before", {"run_state": "interrupted", "spend": stored(16)}, {"deliverables": OPEN})
# The history decides: a run that was interrupted before the hand-over, then
# resumed and delivered, stays in the group before it.
scenario("interrupted", "i-history", {"run_state": "interrupted", "spend": stored(32),
                                      "delivered_at": "2026-01-02T00:00:00Z",
                                      "interruptions": [stop("package-in-flight")]}, {"deliverables": DONE})
scenario("interrupted", "i-delivered", {"spend": stored(64)}, {"deliverables": DONE})
# The red commit check: `red_checks` holds each result of `verify --red`.
scenario("red", "r-two", {}, {"packages": [{"id": "p1", "band": "standard", "red_checks": ["passed", "failed"]}]})
scenario("red", "r-one", {}, {"packages": [{"id": "p1", "band": "standard", "red_checks": ["failed"]},
                                           {"id": "p2", "band": "standard", "red_checks": ["passed", "failed"]}]})
scenario("red", "r-old", {})
scenario("red", "r-bad", {}, {"packages": [{"id": "p1", "band": "standard", "red_checks": ["failed", 7, "x"]}]})
# Interrupted runs with no measured cost, and a last entry whose stage is
# null or not a string, which `session-end.py` writes when it fails to read it.
scenario("interrupted-gap", "g-measured", {"run_state": "interrupted", "spend": stored(1),
                                           "interruptions": [stop("before-dispatch")]}, {"deliverables": OPEN})
scenario("interrupted-gap", "g-null-stage", {"run_state": "interrupted",
                                             "interruptions": [stop(None)]}, {"deliverables": OPEN})
scenario("interrupted-gap", "g-number-stage", {"run_state": "interrupted", "spend": stored(2),
                                               "interruptions": [stop(7)]}, {"deliverables": OPEN})
scenario("interrupted-gap", "g-after-unmeasured", {"run_state": "interrupted",
                                                   "interruptions": [stop("after-hand-over")]}, {"deliverables": DONE})


def entries(n, messages, checkout="-x-checkout", **extra):
    """A transcript of session `n`: each message is `(id, usd, timestamp)`."""
    path = os.path.join(PROJECTS, checkout, sid(n) + ".jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        for msg_id, usd, at in messages:
            f.write(json.dumps(dict({"type": "assistant", "uuid": msg_id, "timestamp": at,
                                     "message": {"id": msg_id, "model": "claude-haiku-4",
                                                 "usage": {"input_tokens": 0, "output_tokens": int(usd * 200000)}}},
                                    **extra)) + "\n")


# Two roots of one run share message ids: the later session copies the
# earlier one's history. And two records, each with one root, do the same.
entries(20, [("m-a", 4, "2026-01-02T00:00:00Z"), ("m-b", 1, "2026-01-02T00:01:00Z")])
entries(21, [("m-a", 4, "2026-01-02T00:00:00Z"), ("m-b", 1, "2026-01-02T00:01:00Z"),
             ("m-c", 2, "2026-01-03T00:00:00Z")])
scenario("dup", "d1", {"session_ids": [sid(21), sid(20)]})
entries(22, [("m-x", 3, "2026-01-02T00:00:00Z")])
entries(23, [("m-x", 3, "2026-01-02T00:00:00Z"), ("m-y", 1, "2026-01-03T00:00:00Z")])
scenario("dup-records", "xr", {"session_ids": [sid(22)]})
scenario("dup-records", "yr", {"session_ids": [sid(23)]})
# One session that two records name in different fields, with a split-pane
# teammate. The project-lead role wins in both record orders, so the
# teammate counts in both.
entries(24, [("m-lead", 5, "2026-01-02T00:00:00Z")])
entries(25, [("m-mate", 3, "2026-01-02T00:00:00Z")], teamName="session-" + sid(24)[:8], agentName="ic-p1-r1")
scenario("order-a", "a1", {"review_session_ids": [sid(24)]})
scenario("order-a", "a2", {"session_ids": [sid(24)]})
scenario("order-b", "b1", {"session_ids": [sid(24)]})
scenario("order-b", "b2", {"review_session_ids": [sid(24)]})


# A goal split into two slices (jerridan/crew#205): the goal record and two
# slice records. The project lead session is named by all three, and each
# slice has its own window session. And an older record with no run.steps
# and no run.slices.
PL_S, W_A, W_B, OLD_S = sid(40), sid(41), sid(42), sid(43)
session(40, 6)
session(41, 1)
session(42, 2)
session(43, 3)
SLICE_LIST = [{"id": x, "record": "goal-s-" + x, "reason": "r", "stacks_on": None, "package": {"id": "p-" + x}}
              for x in ("a", "b")]
scenario("slices", "goal-s", {"path": "change", "session_ids": [PL_S], "slices": SLICE_LIST},
         {"packages": []})
for x, w in (("a", W_A), ("b", W_B)):
    scenario("slices", "goal-s-" + x, {"path": "change", "goal": "goal-s", "slice": x, "session_ids": [PL_S],
                                       "window": {"sessions": [{"session_id": w}]}},
             {"deliverables": [{"id": "d1", "state": "pr-opened", "pr_url": "https://x/pull/" + x}]})
scenario("slices", "old", {"session_ids": [OLD_S]})


def slices_checks():
    r, data, recs = stats("slices")
    goals = {g["goal"]: g for g in data.get("goals", [])}
    row = goals.get("goal-s", {})
    check("slices: a goal record and its slice records report as one goal row",
          r.returncode == 0 and list(goals) == ["goal-s"] and row.get("slices") == 2 and row.get("records") == 2)
    check("slices: the goal row counts its PRs", row.get("prs") == 2)
    check("slices: the goal cost counts the shared project lead session once",
          near(row.get("usd"), 9) and near(data.get("usd_total"), 12))
    check("slices: the goal row gives the cost per PR", near(row.get("usd_per_pr"), 4.5))
    check("slices: each record keeps its own row, and a slice record names its goal",
          recs.get("goal-s-a", {}).get("goal") == "goal-s" and recs.get("goal-s", {}).get("slices") == 2)
    check("slices: the slice records count in no path, so the goal counts as one goal run",
          data.get("paths") == {"change": 1, "investigation": 0, "none": 1} and data["missing"]["path"] == 1)
    check("slices: an older record with no run.steps and no run.slices reads as before",
          near(recs.get("old", {}).get("usd_attributed"), 3) and recs["old"].get("goal") is None
          and recs["old"].get("slices") is None)
    out = text("slices").stdout
    check("slices: the text report prints the Goals with slices table",
          "Goals with slices" in out and "goal-s" in out.split("Goals with slices")[1].split("\n\n")[1])
    r, data, recs = stats("misc")
    check("slices: a root with no slices prints an empty goals list", data.get("goals") == [])


def interrupted_checks():
    r, data, recs = stats("interrupted")
    got = data.get("interrupted") or {}
    before, after = got.get("before") or {}, got.get("after") or {}
    check("interrupted: before the hand-over, an old record and a run with a history give 3 runs and $49",
          before.get("runs") == 3 and near(before.get("usd"), 1 + 16 + 32))
    check("interrupted: after the hand-over, a last stage, delivered_at and the terminal rule give 3 runs and $14",
          after.get("runs") == 3 and near(after.get("usd"), 2 + 4 + 8))
    check("interrupted: the stage counts hold the records with the field only",
          got.get("stages") == {"before-dispatch": 1, "after-hand-over": 1, "package-in-flight": 1})
    out = run([], os.path.join(ROOTS, "interrupted")).stdout
    lines = [line.split() for line in out.splitlines()]
    check("interrupted: the text report names both groups with count and cost",
          ["before", "the", "hand-over", "3", "0", "49.00"] in lines and ["after", "the", "hand-over", "3", "0", "14.00"] in lines)
    check("interrupted: the text report counts each stage",
          ["after-hand-over", "1"] in lines and ["package-in-flight", "1"] in lines and ["before-dispatch", "1"] in lines)


def interrupted_gap_checks():
    r, data, recs = stats("interrupted-gap")
    got = data.get("interrupted") or {}
    before, after = got.get("before") or {}, got.get("after") or {}
    check("interrupted-gap: a null or non-string stage puts the run before the hand-over, stage unknown",
          before.get("runs") == 3 and got.get("stages", {}).get("unknown") == 2)
    check("interrupted-gap: the unmeasured runs count apart and add nothing to usd",
          before.get("unmeasured") == 1 and near(before.get("usd"), 3)
          and after.get("runs") == 1 and after.get("unmeasured") == 1 and near(after.get("usd"), 0))
    out = run([], os.path.join(ROOTS, "interrupted-gap")).stdout
    lines = [line.split() for line in out.splitlines()]
    check("interrupted-gap: the text report prints the unmeasured count of each group",
          ["before", "the", "hand-over", "3", "1", "3.00"] in lines
          and ["after", "the", "hand-over", "1", "1", "0.00"] in lines)
    check("interrupted-gap: the text report counts the stage unknown", ["unknown", "2"] in lines)


def red_check_checks():
    r, data, recs = stats("red")
    tot = data.get("red_checks") or {}
    check("red: the totals count 6 red checks run, 2 passed at the red commit, over every record",
          tot.get("run") == 6 and tot.get("passed") == 2)
    check("red: a package with two results counts both",
          recs["r-two"]["red_checks_run"] == 2 and recs["r-two"]["red_checks_passed"] == 1)
    check("red: a record from before the field adds nothing and does not fail the report",
          r.returncode == 0 and recs["r-old"]["red_checks_run"] == 0 and recs["r-old"]["red_checks_passed"] == 0)
    check("red: a malformed field adds nothing",
          recs["r-bad"]["red_checks_run"] == 1 and recs["r-bad"]["red_checks_passed"] == 0)
    out = run([], os.path.join(ROOTS, "red")).stdout
    lines = [line.split() for line in out.splitlines()]
    check("red: the text report shows both counts",
          ["red", "checks", "run", "6"] in lines and ["red", "checks", "passed", "2"] in lines)


FEATURES = ["goal runs", "review runs", "plan reviews", "councils", "window sessions", "parks",
            "subagent items", "orchestrator records"]


def seed_features():
    """Root `features`: each feature used, and two orchestrator directories, one with no state file."""
    council = "## A council\nRoute: council\nTokens: 10\nTimestamp: 2026-12-01T10:00:00Z\n\n"
    scenario("features", "g-absent", {
        "plan_review": {"outcome": "ran", "labels": {}},
        "window": {"session": {"name": "g-absent-w3"},
                   "sessions": [{"name": "g-absent-w1"}, {"name": "g-absent-w2"}]},
        "parks": [{"reason": "usage"}], "park": {"reason": "pause"}})
    with open(os.path.join(ROOTS, "features", "g-absent", "decisions.md"), "w") as f:
        f.write(council + council.replace("A council", "B council")
                + "## A choice\nRoute: preference\nTimestamp: 2026-12-01T10:00:00Z\n")
    scenario("features", "g-goal", {
        "kind": "goal", "plan_review": {"outcome": "skipped", "reason": "x", "labels": {}},
        "window": {"session": {"name": "g-goal-w1"}, "sessions": [{"name": "g-goal-w1"}]},
        "park": None})
    scenario("features", "r-review", {
        "kind": "review", "plan_review": {"outcome": None, "status": "blocked", "labels": {}}})
    orch = os.path.join(ROOTS, "features", "orchestrators")
    os.makedirs(os.path.join(orch, "o1"))
    os.makedirs(os.path.join(orch, "o2"))
    with open(os.path.join(orch, "o1", "orchestrator.json"), "w") as f:
        json.dump({"items": {"t1": {"subagent": {"name": "t1-sub", "model": "sonnet"}},
                             "t2": {"subagent": None}, "t3": {}}}, f)
    # Root `features-none`: one goal record that uses no feature.
    scenario("features-none", "g-plain", {})


def feature_use_checks():
    r, data, recs = stats("features")
    got = data.get("feature_use")
    check("features: --json carries feature_use, eight rows in order",
          isinstance(got, list) and [x.get("feature") for x in got] == FEATURES)
    counts = {x.get("feature"): x.get("count") for x in got or []}
    check("features: goal runs count a record with no kind and one with kind goal: 2", counts.get("goal runs") == 2)
    check("features: review runs: 1", counts.get("review runs") == 1)
    check("features: plan reviews count only the review that ran: 1", counts.get("plan reviews") == 1)
    check("features: councils count the Route: council entries: 2", counts.get("councils") == 2)
    check("features: window sessions count the list and a set session not in it: 4",
          counts.get("window sessions") == 4)
    check("features: parks count the list and a set park: 2", counts.get("parks") == 2)
    check("features: subagent items count an object subagent only: 1", counts.get("subagent items") == 1)
    check("features: orchestrator records count a directory with orchestrator.json: 1, and none reads as a goal record",
          counts.get("orchestrator records") == 1 and sorted(recs) == ["g-absent", "g-goal", "r-review"])
    out = text("features").stdout
    lines = [line.split() for line in out.splitlines()]
    check("features: the text report has the heading Feature use", "Feature use" in out.splitlines())
    check("features: the text report has a row for each feature with its count",
          all(f.split() + [str(counts.get(f))] in lines for f in FEATURES))
    r, data, recs = stats("features-none")
    got = data.get("feature_use") or []
    check("features-none: an unused feature counts 0",
          [x.get("count") for x in got] == [1, 0, 0, 0, 0, 0, 0, 0])
    out = text("features-none").stdout
    lines = [line.split() for line in out.splitlines()]
    check("features-none: the text report still prints each row",
          all(f.split() + ["0"] in lines for f in FEATURES[1:]))


def dedup_checks():
    r, data, recs = stats("dup")
    check("dup: a message id that two roots of one run hold counts once", near(data.get("usd_total"), 7))
    probe = os.path.join(T2, "probe")
    shutil.copytree(os.path.join(ROOTS, "dup", "d1"), probe)
    s = subprocess.run([PY, os.path.join(HERE, "spend.py"), probe, "/x/none", "--write"], capture_output=True,
                       text=True, env=env())
    with open(os.path.join(probe, "state.json")) as f:
        spent = json.load(f)["run"]["spend"]["transcript"]
    check("dup: the crew-stats.py total equals the spend.py total", s.returncode == 0
          and near(spent["usd_list_price"], data.get("usd_total")))
    sessions = spent.get("by_session") or {}
    check("dup: the by_session figures sum to the total",
          near(sum(e["usd"] for e in sessions.values()), spent["usd_list_price"]))
    check("dup: a copied message belongs to the root whose transcript starts first",
          near(sessions.get(sid(20), {}).get("usd"), 5) and near(sessions.get(sid(21), {}).get("usd"), 2))
    r, data, recs = stats("dup-records")
    check("dup records: a message id that the roots of two records hold counts once",
          near(data.get("usd_total"), 4) and near(recs["xr"]["usd"], 3) and near(recs["yr"]["usd"], 1))
    totals = []
    for root in ("order-a", "order-b"):
        r, data, recs = stats(root)
        totals.append(data.get("usd_total"))
    check("a shared session takes the project-lead role in either record order, with its teammate",
          near(totals[0], 8) and near(totals[1], 8))


def machine_price(value):
    d = os.path.join(HOME, ".claude", "crew")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, "config.md")
    if value is None:
        if os.path.exists(path):
            os.remove(path)
    else:
        with open(path, "w") as f:
            f.write(value)


def cost_checks():
    r, data, recs = stats("seven-live")
    check("seven live: exits 0", r.returncode == 0)
    check("seven live: the two sessions add to the total one time each", near(data.get("usd_total"), 70))
    check("seven live: each record gets an equal share",
          all(near(recs["a%d" % i]["usd_attributed"], 10) for i in range(4))
          and all(near(recs["b%d" % i]["usd_attributed"], 10) for i in range(3)))
    shared = {x["session_id"]: x for x in data.get("shared_sessions", [])}
    check("seven live: the shared sessions list their records",
          sorted(shared.get(A, {}).get("records", [])) == ["a0", "a1", "a2", "a3"]
          and sorted(shared.get(B, {}).get("records", [])) == ["b0", "b1", "b2"])
    out = text("seven-live").stdout
    check("seven live: the text has a Shared sessions table that names every record",
          "Shared sessions" in out and all(n in out.split("Shared sessions")[1]
                                           for n in ["a0", "a1", "a2", "a3", "b0", "b1", "b2"]))
    check("seven live: the band table sums to the same total",
          "70.00" in out.split("By band")[1].split("Adversary")[0])

    r, data, recs = stats("seven-stored")
    check("seven stored: one stored figure, the largest, counts one time per session",
          near(data.get("usd_total"), 71))
    check("seven stored: each record gets an equal share of it",
          near(recs["a0"]["usd_attributed"], 41 / 4) and near(recs["b0"]["usd_attributed"], 10))
    check("seven stored: nothing is unmeasured", data.get("unmeasured") == [])

    r, data, recs = stats("differ")
    check("differ: the records with no per-session figure are out of every total",
          near(data.get("usd_total"), 5) and recs["x1"]["usd_attributed"] is None
          and recs["x2"]["usd_attributed"] is None)
    check("differ: the unmeasured list names the records and their amounts",
          sorted((x["run"], x["usd"]) for x in data.get("unmeasured", [])) == [("x1", 50), ("x2", 20)])
    out = text("differ").stdout
    check("differ: the text has an unmeasured line with the names and the amounts",
          "unmeasured" in out and "x1 $50.00" in out and "x2 $20.00" in out)
    check("differ: no line says a total is double-counted", "times" not in out)

    r, data, recs = stats("by-session")
    check("by session: a stored per-session figure counts the shared session once",
          near(data.get("usd_total"), 15) and near(recs["y1"]["usd_attributed"], 6)
          and near(recs["y2"]["usd_attributed"], 9))

    r, data, recs = stats("mix")
    check("mix: a record gets its own cost and its share of the shared session",
          near(recs["m1"]["usd_attributed"], 6) and near(recs["m2"]["usd_attributed"], 4)
          and near(data.get("usd_total"), 10))

    r, data, recs = stats("partial")
    check("partial: a complete stored figure is not dropped for a partial live one", recs["q1"]["usd"] == 9)
    check("partial: the records whose shared root has no figure are unmeasured",
          sorted(x["run"] for x in data.get("unmeasured", [])) == ["q1", "q2"] and near(data.get("usd_total"), 5))

    r, data, recs = stats("repo", "--repo", "f=/x/fco", "--repo", "g2=/x/fco")
    check("repo: an explicit --repo wins over the run's own transcripts", near(recs["f"]["usd"], 7))
    check("repo: the checkout figure has no role split", recs["f"]["cost_by_role"] is None)
    check("repo: a --repo record that shares a session is unmeasured, and the session counts once",
          recs["g2"]["usd_attributed"] is None and near(recs["g1"]["usd_attributed"], 8)
          and near(data.get("usd_total"), 15))

    r, data, recs = stats("reprice")
    check("reprice: without the flag the stored figure and its roles stand",
          near(recs["p1"]["usd"], 3) and data["missing"]["role_split"] == 0)
    r, data, recs = stats("reprice", "--reprice")
    check("reprice: with no session transcript the checkout prices the run", near(recs["p1"]["usd"], 4))
    check("reprice: that checkout figure counts as lacking a role split",
          recs["p1"]["cost_by_role"] is None and data["missing"]["role_split"] == 1)

    machine_price("## Codex price\n\n2\n")
    r, data, recs = stats("misc")
    roles = data.get("cost_by_role", {})
    check("roles: the role split sums the runs that have one",
          roles.get("runs") == 3 and near(roles.get("usd"), 10) and near(roles["by_role"].get("project_lead"), 7))
    check("missing: one goal run lacks a path, one run a role split, one PR its results",
          data.get("missing") == {"path": 1, "role_split": 1, "results": 1})
    check("paths: one change, one investigation, one goal run with none",
          data.get("paths") == {"change": 1, "investigation": 1, "none": 1})
    res = data.get("results", {})
    check("results: summed per run and in total",
          res.get("prs") == 2 and res.get("review_comments") == 5 and res.get("commits_after_ready") == 5
          and recs["k1"]["results"]["review_comments"] == 4)
    check("results: the runs per method", res.get("methods") == {"push": 1, "committer_date": 1})
    cx = data.get("codex", {})
    check("codex: the tokens and the dollars at the machine price",
          cx.get("tokens") == 1000000 and near(cx.get("usd"), 2.0) and cx.get("unpriced_runs") == 0)
    check("codex: the Claude total does not hold the Codex cost", near(data.get("usd_total"), 12))
    out = text("misc").stdout
    check("text: the project lead's seat share prints", "project lead" in out and "70.0%" in out)
    check("text: the Results table says a committer-date count is an estimate",
          "Results" in out and "estimate" in out)
    check("text: the fields old records lack print", "Fields old records lack" in out)
    note = out.split("Cost by role")[1].split("\n\n")[2] if "Cost by role" in out else ""
    check("text: a note after the role table says a stored figure stops at its last write and --reprice counts later turns",
          "stored" in note and "--reprice" in note)
    check("text: the Codex rows print the dollars", "Codex" in out and "2.00" in out.split("\nCodex")[1])
    machine_price(None)
    r, data, recs = stats("planphase")
    pp_roles = data.get("cost_by_role", {}).get("by_role", {})
    pp_out = text("planphase").stdout.split("Cost by role")[1].split("\n\n")[1]
    check("plan phase: the role total holds its cost", near(pp_roles.get("plan_phase"), 2))
    check("plan phase: the Cost by role table prints a 'plan phase' row, in order after the project lead",
          "plan phase" in pp_out and "plan_phase" not in pp_out
          and pp_out.index("project lead") < pp_out.index("plan phase"))
    r, data, recs = stats("misc")
    check("plan phase: an old record prints no plan phase row", "plan phase" not in text("misc").stdout)
    check("codex: with no price the cost is unmeasured and the tokens stay",
          data["codex"].get("usd") is None and data["codex"].get("tokens") == 1000000
          and data["codex"].get("unpriced_runs") == 1)
    check("text: with no price the Codex rows say unmeasured",
          "unmeasured" in text("misc").stdout.split("\nCodex")[1])


# An older record holds the trigger numbers and texts from before #207 renumbered
# the triggers. Its escalations count by their answer, never by their trigger.
seed("old-escalation-run", {"escalations": [
    {"trigger": "preference question with no instruction (trigger 2)", "question": "q1",
     "asked_at": "2026-11-01T00:00:00Z", "answer": "lowercase"},
    {"trigger": "launch check 3 (trigger 6): no remote", "question": "q2",
     "asked_at": "2026-11-01T00:00:01Z", "answer": "Keep the work local"},
    {"trigger": "go-ahead (round principal-r1)", "question": "q3",
     "asked_at": "2026-11-01T00:00:02Z", "answer": "go"},
    {"trigger": "go-ahead (round pr-comments-r1)", "question": "q4",
     "asked_at": "2026-11-01T00:00:03Z", "answer": "Gate: off"},
    {"trigger": "go-ahead (round skeptical-r2)", "question": "q5",
     "asked_at": "2026-11-01T00:00:04Z", "answer": "auto: findings answered"},
    {"trigger": "go-ahead (round skeptical-r1)", "question": "q6",
     "asked_at": "2026-11-01T00:00:05Z", "answer": "auto: no findings"},
    {"trigger": "launch check 3: no remote", "question": "q7",
     "asked_at": "2026-11-01T00:00:06Z", "answer": None}]})


def reviewer_checks():
    """The reviewer of each skeptical round (#213), and the replaced steps of an older record."""
    scenario("reviewers", "new-review-run", {
        "kind": "review", "review_rounds": 3,
        "review_reviewers": {
            "1": {"runner": "codex", "model": "gpt-x", "effort": "medium", "source": "default", "at": "t",
                  "codex_tokens": 10},
            "2": {"runner": "claude", "model": "opus", "effort": "high", "source": "principal",
                  "principal_word": "use claude opus", "at": "t", "codex_tokens": 0},
            "3": {"runner": "codex", "model": "gpt-x", "effort": "medium", "source": "default", "at": "t",
                  "skipped_by": "principal", "skipped_word": "go on", "skipped_head": "abc"}}})
    scenario("reviewers", "old-substituted-run", {
        "kind": "review",
        "substitutions_requested": [{"step": "skeptical-review", "replacement": "use Codex for the review",
                                     "source": "launch"}],
        "steps_substituted": [{"step": "skeptical-review", "round": 1, "replacement": "use Codex for the review",
                               "at": "t", "usage": {"tokens": 41233}, "display": "headless",
                               "report_source": "output"}]})
    r, data, recs = stats("reviewers")
    check("reviewers: the run exits 0", r.returncode == 0)
    new = recs.get("new-review-run", {})
    check("reviewers: a new record lists the reviewer of each round, the skipped round marked",
          new.get("skeptical_reviewers") == [
              {"round": 1, "reviewer": "codex gpt-x medium", "source": "default", "skipped": False},
              {"round": 2, "reviewer": "claude opus high", "source": "principal", "skipped": False},
              {"round": 3, "reviewer": "codex gpt-x medium", "source": "default", "skipped": True}])
    old = recs.get("old-substituted-run", {})
    check("reviewers: an old record still reports its steps_substituted entry",
          old.get("steps_substituted") == [{"step": "skeptical-review", "replacement": "use Codex for the review",
                                            "usd": None, "tokens": 41233}])
    check("reviewers: an old record has no reviewer rows", old.get("skeptical_reviewers") == [])
    out = text("reviewers").stdout
    part = out.split("Skeptical reviewers")[-1].split("\n\n\n")[0] if "Skeptical reviewers" in out else ""
    rows = [line.split() for line in part.splitlines()]
    check("reviewers: the text report has a Skeptical reviewers table, one row per reviewer and source",
          ["codex", "gpt-x", "medium", "default", "1", "1"] in rows
          and ["claude", "opus", "high", "principal", "1", "0"] in rows)
    check("reviewers: the text report still lists the replaced steps of the old record",
          "Steps the principal replaced" in out and "use Codex for the review" in out)


def main():
    try:
        r = run(["--json"])
        check("the run exits 0 with unreadable plan_review values", r.returncode == 0)
        data = json.loads(r.stdout)
        pr = data.get("plan_reviews", {})
        recs = {x["run"]: x for x in data["records"]}
        check("plan_reviews has exactly the contract keys",
              sorted(pr) == ["accepted", "accepted_by_tag", "blocked", "findings_by_tag", "labels", "outcomes",
                             "principal_skips_by_reason", "recommendations", "skips_by_reason", "tokens", "untagged"])
        check("outcomes are ran 3, skipped 1, off 0", pr.get("outcomes") == {"ran": 3, "skipped": 1, "off": 0})
        check("findings by tag sum the tagged records, the tag none included",
              pr.get("findings_by_tag") == {"approach": 2, "design": 1, "none": 1}
              and pr.get("accepted_by_tag") == {"approach": 1})
        check("a review from before the tags counts apart, with its findings and its accepted ones",
              pr.get("untagged") == {"reviews": 1, "findings": sum(LABELS.values()), "accepted": 3})
        check("the tag rows and the untagged row add up to every labelled finding",
              sum(pr.get("findings_by_tag", {}).values()) + pr.get("untagged", {}).get("findings", 0)
              == sum(pr.get("labels", {}).values()))
        check("the critic report of an older record still parses as its review kind",
              recs["old-critic-run"]["reviews"]["spec critic"] == 1)
        check("skips by reason is timeout 1", pr.get("skips_by_reason") == {"timeout": 1})
        check("a blocked review counts in blocked, a round 2 block too", pr.get("blocked") == 2)
        check("a skip by the principal counts apart, by reason, and not in the skipped outcome",
              pr.get("principal_skips_by_reason") == {"not logged in": 1})
        check("labels sum the seeded counts",
              pr.get("labels") == {k: LABELS[k] + TAGGED_LABELS[k] for k in LABELS})
        check("accepted is 4", pr.get("accepted") == 4)
        check("recommendations is 2", pr.get("recommendations") == 2)
        check("tokens sum is 2000", pr.get("tokens") == 2000)
        check("the older skip record counts nowhere in plan_reviews", recs["old-skip-run"].get("plan_review") is None)
        check("the plan review count is 1 for the ran record", recs["ran-run"]["reviews"]["plan review"] == 1)
        check("companion and retired files are not counted as reviews",
              recs["ran-run"]["reviews"]["other"] == 0 and sum(recs["ran-run"]["reviews"].values()) == 1)
        check("proposed labels of the plan review come from its Findings line",
              recs["ran-run"]["labels"]["plan review"] == {"blocking": 1, "suggestion": 2, "nit": 1, "unsure": 0})
        check("plan revision needed is the action verdict",
              recs["ran-run"]["catch"]["plan review"] == {"reviews": 1, "acted": 1, "unverdicted": 0})
        check("plans sound is a known verdict and no catch",
              recs["sound-run"]["catch"]["plan review"] == {"reviews": 1, "acted": 0, "unverdicted": 0})
        check("steps skipped counts spec-critic and plan-review for the older record",
              recs["old-skip-run"]["steps_skipped"]["spec-critic"] == 1
              and recs["old-skip-run"]["steps_skipped"]["plan-review"] == 1)
        skipped = " ".join(data["skipped"])
        check("an unreadable plan_review gives a skip line", "bad-run" in skipped and "plan_review" in skipped)
        check("a labels value that is not an object gives a skip line",
              "badlabels-run" in skipped and "plan_review" in skipped)
        check("the unreadable records count nowhere",
              recs["bad-run"].get("plan_review") is None and recs["badlabels-run"].get("plan_review") is None)
        check("a kept goal miss counts as run, missed, and its report's blocking count",
              recs["goal-miss-run"]["goal_checks"] == {"run": 1, "missed": 1, "misses": 2, "accepted": 0})
        check("the reply file's verdict after labels wins over the report's verdict",
              recs["goal-relabel-run"]["goal_checks"] == {"run": 1, "missed": 0, "misses": 0, "accepted": 1})
        check("a skeptical report with no Check: goal line is no goal check",
              recs["old-skeptical-run"]["goal_checks"] == {"run": 0, "missed": 0, "misses": 0, "accepted": 0})
        new, old = recs["new-council-run"], recs["old-council-run"]
        check("a three-line council entry counts as a council, a pending one too",
              new["councils"] == 3 and new["decisions"] == 3)
        check("a three-line entry that keeps the Prior counts as kept whole, one that changes it as changed",
              new["adversary"] == {"entries": 2, "whole": 1, "part": 0, "overturned": 0, "changed": 1, "unparsed": 0})
        check("a three-line entry has no spend and gives no skip line",
              new["council_tokens"] == 0 and not [x for x in data["skipped"]
                                                  if x.startswith("new-council-run:") and not x.startswith("new-council-run: no cost")])
        edge = recs["edge-council-run"]
        edge_skips = [x for x in data["skipped"] if x.startswith("edge-council-run:")]
        check("a three-line entry with Prior: none or no answer is unparsed, with a skip line each, and the old entry is read",
              edge["adversary"] == {"entries": 3, "whole": 1, "part": 0, "overturned": 0, "changed": 0, "unparsed": 2}
              and sum("adversary entry" in x and "does not parse" in x for x in edge_skips) == 2)
        check("an old entry with no Spend line gives a no-spend skip line, a three-line entry none",
              sum("no council spend" in x for x in edge_skips) == 1 and "Q9" in " ".join(edge_skips))
        check("an old one-advocate entry still counts kept whole and overturned",
              old["adversary"] == {"entries": 2, "whole": 1, "part": 0, "overturned": 1, "changed": 0, "unparsed": 0})
        check("an old entry of two advocates still counts as a council and is no adversary entry",
              old["councils"] == 3 and old["council_tokens"] == 7000)
        new_shape, old_shape = recs["new-shape-run"], recs["old-shape-run"]
        check("a new-shape record counts 2 decisions and 1 council",
              new_shape["decisions"] == 2 and new_shape["councils"] == 1)
        check("an old-shape record leaves the three ritual entries out: 2 decisions and 1 council",
              old_shape["decisions"] == 2 and old_shape["councils"] == 1)
        check("the skipped steps of both shapes are the same, and run.steps adds none",
              new_shape["steps_skipped"] == old_shape["steps_skipped"]
              and new_shape["steps_skipped"].get("plan-review") == 1
              and not any(new_shape["steps_skipped"].get(x["step"]) for x in NEW_STEPS))
        t = run([])
        out = t.stdout
        check("the text report counts the changed answers of both shapes",
              "changed (three-line entry)" in out and "overturned" in out)
        check("the text report has a Goal checks table with the reviewer's count row",
              "Goal checks" in out and "blocking findings in those reports" in out)
        check("the text report exits 0", t.returncode == 0)
        check("the text report has a Plan reviews section", "Plan reviews" in out)
        tag_part = out.split("Plan review findings by tag")[-1].split("\n\n\n")[0] if "Plan review findings by tag" in out else ""
        check("the text report has a table of findings by tag, with the untagged reviews on their own row",
              "approach" in tag_part and "none" in tag_part and "reviews from before the tags: 1" in tag_part)
        check("the text report names the blocked review and the skip by the principal",
              "blocked, waiting for the principal" in out and "skipped by the principal, not logged in" in out)
        check("the text report lists spec-critic and plan-review under steps skipped",
              "spec-critic" in skip_section(out) and "plan-review" in skip_section(out))
        bare = tempfile.mkdtemp(prefix="crew-stats-test-bare-")
        try:
            d = os.path.join(bare, "no-skip-run")
            os.makedirs(os.path.join(d, "reviews"))
            with open(os.path.join(d, "state.json"), "w") as f:
                json.dump({"run": {"run_state": "delivered"}, "packages": []}, f)
            with open(os.path.join(d, "charter.md"), "w") as f:
                f.write("charter\n")
            b = run([], bare)
            section = skip_section(b.stdout)
            check("a root with no skip prints no zero row for a removed step",
                  b.returncode == 0 and "Steps skipped by rule" in b.stdout
                  and "spec-critic" not in section and "plan-review" not in section)
        finally:
            shutil.rmtree(bare, ignore_errors=True)
        check("the text report lists the plan review kind", "plan review" in out)
        old = recs["old-band-run"]
        check("an old record keeps its light band", old["by_band"].get("light", {}).get("packages") == 1
              and old["by_band"].get("deep", {}).get("fix_rounds") == 2 and "unknown" not in old["by_band"])
        check("an old record's band_history gives no skip", not [x for x in data.get("skips", []) if "old-band-run" in x])
        check("no promotion count is reported", "promotions" not in old and "promos" not in out
              and "promotions" not in out)
        check("the text report has a light row", any(line.startswith("light") for line in out.splitlines()))
        esc = recs["old-escalation-run"]
        check("an old record's escalations count by answer, whatever their trigger number: 4",
              esc["escalations"] == 4)
        check("an old record's auto posts count: 2", esc["auto_posts"] == 2)
        check("the text totals count the old record's escalations and auto posts",
              any(line.split()[:2] == ["escalations", "4"] for line in out.splitlines())
              and any(line.split()[:3] == ["auto", "posts", "2"] for line in out.splitlines()))
        cost_checks()
        slices_checks()
        dedup_checks()
        interrupted_checks()
        red_check_checks()
        interrupted_gap_checks()
        state_name_checks()
        reviewer_checks()
        seed_features()
        feature_use_checks()
    except Exception as e:  # a crash counts as one failed check
        check("crashed: %r" % (e,), False)
    finally:
        shutil.rmtree(T, ignore_errors=True)
        shutil.rmtree(T2, ignore_errors=True)
    print("%d of %d checks passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
