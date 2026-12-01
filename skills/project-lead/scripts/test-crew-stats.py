#!/usr/bin/env python3
"""Seeded test of the plan review and goal check figures of crew-stats.py.

usage: python3 skills/project-lead/scripts/test-crew-stats.py

It builds a temporary record root, runs `crew-stats.py --record-root <tmp>`
with `--json` and without, and checks the numbers. The last line is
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
seed("timeout-run", {"plan_review": {"status": "started", "outcome": "skipped", "reason": "timeout",
                                     "attempts": 1, "labels": {k: 0 for k in LABELS}, "accepted": 0,
                                     "recommendations": 0, "tokens": 500}})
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


# The goal checks (goal-check.md): a miss the project lead kept, a miss the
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


def run(args, root=None):
    return subprocess.run([PY, SCRIPT, "--record-root", root or T] + args, capture_output=True, text=True)


def skip_section(out):
    """The text between the "Steps skipped by rule" heading and the "Plan reviews" heading."""
    return out.split("Steps skipped by rule")[-1].split("Plan reviews")[0]


def main():
    try:
        r = run(["--json"])
        check("the run exits 0 with unreadable plan_review values", r.returncode == 0)
        data = json.loads(r.stdout)
        pr = data.get("plan_reviews", {})
        recs = {x["run"]: x for x in data["records"]}
        check("plan_reviews has exactly the contract keys",
              sorted(pr) == ["accepted", "labels", "outcomes", "recommendations", "skips_by_reason", "tokens"])
        check("outcomes are ran 1, skipped 1, off 0", pr.get("outcomes") == {"ran": 1, "skipped": 1, "off": 0})
        check("skips by reason is timeout 1", pr.get("skips_by_reason") == {"timeout": 1})
        check("labels sum the seeded counts", pr.get("labels") == LABELS)
        check("accepted is 3", pr.get("accepted") == 3)
        check("recommendations is 2", pr.get("recommendations") == 2)
        check("tokens sum is 1500", pr.get("tokens") == 1500)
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
        t = run([])
        out = t.stdout
        check("the text report counts the changed answers of both shapes",
              "changed (three-line entry)" in out and "overturned" in out)
        check("the text report has a Goal checks table with the reviewer's count row",
              "Goal checks" in out and "blocking findings in those reports" in out)
        check("the text report exits 0", t.returncode == 0)
        check("the text report has a Plan reviews section", "Plan reviews" in out)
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
    except Exception as e:  # a crash counts as one failed check
        check("crashed: %r" % (e,), False)
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("%d of %d checks passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
