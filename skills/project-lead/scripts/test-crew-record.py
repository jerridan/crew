#!/usr/bin/env python3
"""Seeded test of `run append`, `run delete`, `run remove`, the `--if` of
`run set` and `run append`, the two-band check of `package add` and
`package set band`, the `--path` of `init`, the go-ahead gate of
`round replied`, and the checks of a write, of crew-record.py: the field
names, the values, the defaults of `deliverable add` and `package add`, the
state transitions, `--reconcile`, the old `draft-pr-opened` and the unknown
ids, the `step` command and its `run.steps` list, and the `--then` form that
makes several writes in one call. Each refusal exits 2, prints one line that
names the valid values or the valid command, and writes neither `state.json`
nor `decisions.md`.

usage: python3 skills/project-lead/scripts/test-crew-record.py

It seeds a temporary record, runs each new command, and checks the result in
`state.json`, the exit code and that an error writes nothing. The last line is
`N of M checks passed`. The exit code is 0 only when N equals M.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "crew-record.py")
T = tempfile.mkdtemp(prefix="crew-record-test-")
passed = 0
total = 0


def check(label, ok):
    global passed, total
    total += 1
    passed += bool(ok)
    print(("ok   " if ok else "FAIL ") + label)


def rec(*args):
    return subprocess.run([sys.executable, SCRIPT, T, *args], capture_output=True, text=True)


def state():
    with open(os.path.join(T, "state.json"), encoding="utf-8") as handle:
        return json.load(handle)


def raw():
    with open(os.path.join(T, "state.json"), "rb") as handle:
        return handle.read()


def refused(label, *args):
    before = raw()
    result = rec(*args)
    check(label + ": exit 2", result.returncode == 2)
    check(label + ": a message", bool(result.stderr.strip()))
    check(label + ": no write", raw() == before)
    return result


def refused_with(label, word, *args):
    """A refusal whose message names the word that caused it."""
    result = refused(label, *args)
    check(label + ": names " + word, word in result.stderr)


try:
    for setup in (("init", "goal", "goal-slug", "s1"),
                  ("run", "set", "review_results", '{"a": 1, "b": {"c": 2}}'),
                  ("run", "set", "repo", '"text"'),
                  ("run", "set", "steps_skipped", "[true, 1, 1.0, \"1\"]")):
        check("setup " + " ".join(setup[:2]) + " exits 0", rec(*setup).returncode == 0)

    result = rec("run", "append", "session_ids", '"s2"')
    check("append adds a value", result.returncode == 0 and state()["run"]["session_ids"] == ["s1", "s2"])
    rec("run", "append", "session_ids", '"s2"')
    check("append keeps a duplicate", state()["run"]["session_ids"] == ["s1", "s2", "s2"])
    rec("run", "append", "session_ids", '{"k": [1]}')
    check("append takes an object value", state()["run"]["session_ids"][-1] == {"k": [1]})
    result = rec("run", "append", "instruments_used", "1")
    check("append creates an absent list", result.returncode == 0 and state()["run"]["instruments_used"] == [1])
    rec("run", "set", "parks", "null")
    rec("run", "append", "parks", "2")
    check("append replaces a null with a list", state()["run"]["parks"] == [2])
    rec("run", "append", "review_results.new", '"x"')
    check("append reaches a nested list", state()["run"]["review_results"]["new"] == ["x"])
    refused("append to a string", "run", "append", "repo", "1")
    refused("append to an object", "run", "append", "review_results", "1")
    refused("append under a missing level", "run", "append", "deploy.list", "1")
    refused("append under a string", "run", "append", "repo.list", "1")
    refused("append bad JSON", "run", "append", "session_ids", "bare words")

    result = rec("run", "delete", "review_results.new")
    check("delete removes a nested key", result.returncode == 0 and "new" not in state()["run"]["review_results"])
    rec("run", "delete", "review_results.a")
    check("delete keeps the other keys", state()["run"]["review_results"] == {"b": {"c": 2}})
    rec("run", "delete", "parks")
    check("delete removes a top key", "parks" not in state()["run"])
    refused("delete a missing key", "run", "delete", "review_results.a")
    refused("delete under a missing level", "run", "delete", "deploy.a")
    refused("delete under a string", "run", "delete", "repo.a")

    result = rec("run", "remove", "session_ids", '"s2"')
    check("remove drops the first equal value only",
          result.returncode == 0 and state()["run"]["session_ids"] == ["s1", "s2", {"k": [1]}])
    rec("run", "remove", "session_ids", '{"k": [1]}')
    check("remove matches an object value", state()["run"]["session_ids"] == ["s1", "s2"])
    rec("run", "remove", "steps_skipped", "1")
    check("remove 1 skips true", state()["run"]["steps_skipped"] == [True, 1.0, "1"])
    rec("run", "remove", "steps_skipped", "true")
    check("remove true skips numbers", state()["run"]["steps_skipped"] == [1.0, "1"])
    refused("remove two finds no value of any type", "run", "remove", "steps_skipped", '"2"')
    refused("remove an absent value", "run", "remove", "session_ids", '"zz"')
    refused("remove from an object", "run", "remove", "review_results", "1")
    refused("remove from a missing field", "run", "remove", "deploy", "1")
    refused("remove bad JSON", "run", "remove", "session_ids", "bare words")

    # run set and run append with --if: a write only when a field equals a value.
    rec("run", "set", "park", '{"at": "t1", "from_session": "A", "waiter": null}')
    result = rec("run", "set", "park.waiter", '{"name": "w"}', "--if", 'park.at="t1"')
    check("set --if writes when the field matches", result.returncode == 0
          and state()["run"]["park"]["waiter"] == {"name": "w"})
    result = rec("run", "set", "park.waiter", "null", "--if", 'park.at="t1"', "--if", 'park.from_session="A"')
    check("set with two matching --if writes", result.returncode == 0 and state()["run"]["park"]["waiter"] is None)

    def no_match(label, *args):
        before = raw()
        result = rec(*args)
        check(label + ": exit 3", result.returncode == 3)
        check(label + ": a message", bool(result.stderr.strip()))
        check(label + ": no write", raw() == before)

    no_match("set --if with another value", "run", "set", "park.waiter", '{"name": "w"}', "--if", 'park.at="t2"')
    no_match("set --if with one of two conditions false", "run", "set", "park.waiter", "1",
             "--if", 'park.at="t1"', "--if", 'park.from_session="B"')
    no_match("set --if with another JSON type", "run", "set", "park.waiter", "1", "--if", 'park.at=1')
    no_match("set --if on a missing field", "run", "set", "park.waiter", "1", "--if", 'nope.at="t1"')
    rec("run", "set", "orchestrator", "null")
    no_match("set --if through a null level", "run", "set", "principal", "1", "--if", 'orchestrator.at="t1"')
    result = rec("run", "set", "spend.flag", "true", "--if", "orchestrator=null")
    check("set --if matches a null value", result.returncode == 0 and state()["run"]["spend"]["flag"] is True)
    result = rec("run", "append", "parks", '{"at": "t1"}', "--if", 'park.at="t1"')
    check("append --if writes when the field matches", result.returncode == 0
          and state()["run"]["parks"] == [{"at": "t1"}])
    no_match("append --if with another value", "run", "append", "parks", '{"at": "t1"}', "--if", 'park.at="t9"')
    refused("--if with no =", "run", "set", "principal", "1", "--if", "park.at")
    refused("--if with bad JSON", "run", "set", "principal", "1", "--if", "park.at=bare words")
    refused("--if with no value", "run", "set", "principal", "1", "--if")
    refused_with("--if on run delete", "--if", "run", "delete", "spend.flag", "--if", "orchestrator=null")

    # init --path writes run.path in the write that creates the record.
    for value in ("change", "investigation"):
        d = os.path.join(T, "path-" + value)
        r = subprocess.run([sys.executable, SCRIPT, d, "init", "g", "g-slug", "s1", "--path", value],
                           capture_output=True, text=True)
        with open(os.path.join(d, "state.json"), encoding="utf-8") as handle:
            written = json.load(handle)
        check("init --path %s writes run.path" % value, r.returncode == 0 and written["run"].get("path") == value)
        check("init --path %s keeps the session id" % value, written["run"]["session_ids"] == ["s1"])
    for label, extra in (("another value", ["--path", "other"]), ("no value", ["--path"])):
        d = os.path.join(T, "path-bad-" + label.replace(" ", "-"))
        r = subprocess.run([sys.executable, SCRIPT, d, "init", "g", "g-slug", "s1"] + extra,
                           capture_output=True, text=True)
        check("init --path with %s: exit 2" % label, r.returncode == 2)
        check("init --path with %s: a message" % label, bool(r.stderr.strip()))
        check("init --path with %s: no record" % label, not os.path.exists(d))
    check("init with no --path writes no path", "path" not in state()["run"])

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda n: rec("run", "append", "compactions", str(n)), range(16)))
    check("parallel appends lose none", sorted(state()["run"]["compactions"]) == list(range(16)))
    check("no temp file is left", not [n for n in os.listdir(T) if n.endswith(".tmp")])

    # Two bands: a new package takes `standard` or `deep`, never `light`.
    refused("package add with the light band", "package", "add", '{"id": "pl", "band": "light"}')
    check("a refused package add adds no package", not state().get("packages"))
    check("package add with the standard band", rec("package", "add", '{"id": "ps", "band": "standard"}').returncode == 0)
    check("package add with the deep band", rec("package", "add", '{"id": "pd", "band": "deep"}').returncode == 0)
    check("package add with no band", rec("package", "add", '{"id": "pn"}').returncode == 0)
    refused("package set band light", "package", "ps", "set", "band", '"light"')
    check("package set band deep", rec("package", "ps", "set", "band", '"deep"').returncode == 0
          and state()["packages"][0]["band"] == "deep")

    # A goal run owes no review: no arming, and `deliver` writes no review_pending.
    rec("deliverable", "add", '{"id": "d1", "state": "in-flight"}')
    rec("package", "ps", "state", "in-flight")
    refused("arm-review on a goal run", "arm-review", "--head", "abc")
    refused("deliver --review-head on a goal run", "deliver", "d1", "pr-opened", "--review-head", "abc")
    refused_with("deliver --no-review on a goal run", "--no-review", "deliver", "d1", "pr-opened", "--no-review", "accepted-round")
    refused("integrate --review-head on a goal run", "integrate", "ps", "--review-head", "abc")
    check("deliver with no review flag writes no review_pending",
          rec("deliver", "d1", "pr-opened", "--pr-url", "u").returncode == 0
          and "review_pending" not in state()["run"] and "unreviewed_heads" not in state()["run"]
          and state()["run"]["run_state"] == "delivered"
          and state()["deliverables"][0]["state"] == "pr-opened")
    # A new write of the old value `draft-pr-opened` is refused.
    refused("deliver refuses a new draft-pr-opened", "deliver", "d1", "draft-pr-opened", "--pr-url", "u")
    # d1 is `pr-opened`, a terminal state, so the review run part uses d2.
    rec("deliverable", "add", '{"id": "d2", "state": "in-flight"}')
    # A review run arms every head.
    rec("run", "set", "kind", '"review"')
    check("arm-review on a review run writes review_pending, round one",
          rec("arm-review", "--head", "abc").returncode == 0
          and state()["run"]["review_pending"] == {"head": "abc", "round": 1})
    rec("run", "set", "review_rounds", "3")
    rec("arm-review", "--head", "def")
    check("arm-review on a review run arms at any round count",
          state()["run"]["review_pending"] == {"head": "def", "round": 4} and "unreviewed_heads" not in state()["run"])
    check("deliver --review-head on a review run arms the head",
          rec("deliver", "d2", "under-review", "--review-head", "ghi").returncode == 0
          and state()["run"]["review_pending"]["head"] == "ghi")
    # The reviewer fields of a review run (#213). No run writes the two old
    # fields of the plain-words reviewer now.
    for field in ("substitutions_requested", "steps_substituted"):
        refused_with("run set " + field + ": no run writes it now", field, "run", "set", field, "[]")
    check("run set review_block and review_block_history are fields",
          rec("run", "set", "review_block", "null", "--then", "run", "set", "review_block_history", "[]").returncode == 0)
    # A head the principal skipped owes no review: the arming leaves it.
    rec("run", "set", "review_pending", "null")
    rec("run", "set", "review_reviewers", json.dumps({"3": {"runner": "codex", "model": "m", "effort": "medium",
                                                            "source": "default", "skipped_by": "principal",
                                                            "skipped_word": "go on", "skipped_head": "sk1"}}))
    result = rec("arm-review", "--head", "sk1")
    check("arm-review on the skipped head of the last round arms nothing",
          result.returncode == 0 and state()["run"].get("review_reviewers", {}).get("3", {}).get("skipped_head") == "sk1"
          and state()["run"]["review_pending"] is None and "skip" in result.stdout + result.stderr)
    result = rec("deliver", "d2", "under-review", "--review-head", "sk1")
    check("deliver --review-head on the skipped head arms nothing",
          result.returncode == 0 and state()["run"]["review_pending"] is None)
    rec("arm-review", "--head", "new1")
    check("arm-review on another head after a skip arms the next round",
          state()["run"]["review_pending"] == {"head": "new1", "round": 4})
    refused_with("arm-review --past-cap", "--past-cap", "arm-review", "--head", "x", "--past-cap")
    refused_with("deliver --no-review on a review run", "--no-review", "deliver", "d2", "under-review", "--review-head", "x",
            "--no-review", "accepted-round")

    # The go-ahead gate is off by default on a goal run (#207): a round opened
    # with no --gated takes its reply at once. A gated round waits for its go-ahead.
    rec("run", "delete", "kind")
    check("round open with no --gated writes no go_ahead_at",
          rec("round", "open", "ci-r1", "--kind", "ci", "--ref", "run-1", "--reply-to", "u").returncode == 0
          and "go_ahead_at" not in state()["run"]["rounds"]["ci-r1"])
    check("round replied on an ungated round passes with no go-ahead",
          rec("round", "replied", "ci-r1").returncode == 0
          and state()["run"]["rounds"]["ci-r1"]["replied_at"] is not None)
    check("round open --gated writes go_ahead_at null",
          rec("round", "open", "principal-r1", "--kind", "principal", "--ref", "m1", "--reply-to", "u",
              "--gated").returncode == 0
          and state()["run"]["rounds"]["principal-r1"]["go_ahead_at"] is None)
    refused("round replied on a gated round with no go-ahead", "round", "replied", "principal-r1")
    check("round go-ahead stamps go_ahead_at",
          rec("round", "go-ahead", "principal-r1").returncode == 0
          and state()["run"]["rounds"]["principal-r1"]["go_ahead_at"] is not None)
    check("round replied after the go-ahead passes",
          rec("round", "replied", "principal-r1").returncode == 0
          and state()["run"]["rounds"]["principal-r1"]["replied_at"] is not None)
    # An older record: a round that an older run opened gated, before the default
    # changed, keeps its gate. The stored field decides, not the charter of today.
    st = state()
    st["run"]["rounds"]["pr-comments-r1"] = {
        "source": {"kind": "pr-comments", "ref": "c1"}, "reply_to": "u",
        "opened_at": "2026-11-01T00:00:00Z", "replied_at": None, "go_ahead_at": None}
    with open(os.path.join(T, "state.json"), "w", encoding="utf-8") as handle:
        json.dump(st, handle)
    refused("round replied on an old record's gated round with no go-ahead", "round", "replied", "pr-comments-r1")

    # ---- The checks of a write (spec R4). Each refusal exits 2, prints one
    # line that names the valid values or the valid command, and writes
    # neither state.json nor decisions.md.
    R = os.path.join(T, "r4")

    def at(d, *args):
        return subprocess.run([sys.executable, SCRIPT, d, *args], capture_output=True, text=True)

    def load(d):
        with open(os.path.join(d, "state.json"), encoding="utf-8") as handle:
            return json.load(handle)

    def snap(d):
        out = []
        for name in ("state.json", "decisions.md"):
            path = os.path.join(d, name)
            out.append(open(path, "rb").read() if os.path.exists(path) else None)
        return out

    def refused_naming(label, names, *args, d=None):
        d = d or R
        before = snap(d)
        result = at(d, *args)
        err = result.stderr.strip()
        check(label + ": exit 2", result.returncode == 2)
        check(label + ": one line on stderr", len(err.splitlines()) == 1)
        check(label + ": no traceback", "Traceback" not in result.stderr)
        missing = [n for n in names if n not in err]
        check(label + ": names " + "; ".join(names) + ("" if not missing else " (got: %s)" % err), not missing)
        check(label + ": no write", snap(d) == before)

    def passes(label, *args, d=None):
        result = at(d or R, *args)
        check(label + ": exit 0" + ("" if result.returncode == 0 else " (got %d: %s)" % (
            result.returncode, result.stderr.strip())), result.returncode == 0)

    RUN_STATES = ["active", "blocked", "delivered", "interrupted", "complete"]
    DL_STATES = ["pending", "in-flight", "pr-opened", "work-complete", "under-review", "abandoned"]
    PK_STATES = ["pending", "in-flight", "integrated", "abandoned"]
    ESC_CMDS = ["escalation add", "escalation answer", "escalation <index> set"]
    ROUND_CMDS = ["round open", "round go-ahead", "round replied"]
    REC_CMDS = ["run state", "run set run_state", "deliverable <id> state", "package <id> state"]

    passes("r4 setup init", "init", "g", "g-slug", "s1")
    passes("r4 setup decision", "decision", "precedent", "Seed", "--answer", "a", "--citation", "c",
           "--confidence", "high")
    passes("r4 setup deliverable add", "deliverable", "add", '{"id": "d1"}')
    passes("r4 setup package add", "package", "add", '{"id": "p1"}')
    passes("r4 setup package add with values", "package", "add",
           '{"id": "p2", "state": "in-flight", "fix_rounds_used": 2, "ic_name": "ic-x", "plan_path": "other.md"}')
    passes("r4 setup escalation add", "escalation", "add", "t", "q")
    passes("r4 setup round open", "round", "open", "r1", "--kind", "ci", "--ref", "x", "--reply-to", "y")

    # The defaults of deliverable add and package add.
    DEFAULT_KEYS = ("state", "fix_rounds_used", "nudges_used", "ic_name", "base", "plan_path", "report_path")
    check("deliverable add with no state writes pending", load(R)["deliverables"][0].get("state") == "pending")
    check("package add fills every default",
          {k: load(R)["packages"][0].get(k, "absent") for k in DEFAULT_KEYS}
          == {"state": "pending", "fix_rounds_used": 0, "nudges_used": 0, "ic_name": None, "base": None,
              "plan_path": "plans/p1.md", "report_path": "reports/p1.md"})
    check("package add keeps a given value and fills the rest",
          {k: load(R)["packages"][1].get(k, "absent") for k in DEFAULT_KEYS}
          == {"state": "in-flight", "fix_rounds_used": 2, "nudges_used": 0, "ic_name": "ic-x", "base": None,
              "plan_path": "other.md", "report_path": "reports/p2.md"})
    refused_naming("package add with no id", ["id"], "package", "add", '{"band": "deep"}')

    # An unknown first part of a run path.
    for form, args in (("set", ("bogus.x", "1")), ("append", ("bogus", "1")), ("delete", ("bogus",)),
                       ("remove", ("bogus", "1"))):
        refused_naming("run %s of an unknown field" % form, ["run_state", "instruments_used"], "run", form, *args)

    # escalations, in any form.
    for form, args in (("set", ("escalations", "[]")), ("append", ("escalations", "{}")),
                       ("delete", ("escalations.0",)), ("remove", ("escalations", "{}"))):
        refused_naming("run %s escalations" % form, ESC_CMDS, "run", form, *args)

    # The round stamps.
    for stamp in ("opened_at", "go_ahead_at", "replied_at"):
        refused_naming("run set rounds.r1.%s" % stamp, ROUND_CMDS,
                       "run", "set", "rounds.r1." + stamp, '"2026-01-01T00:00:00Z"')
        refused_naming("run delete rounds.r1.%s" % stamp, ROUND_CMDS, "run", "delete", "rounds.r1." + stamp)
    refused_naming("run append rounds.r1.replied_at", ROUND_CMDS, "run", "append", "rounds.r1.replied_at", "1")
    refused_naming("run remove rounds.r1.replied_at", ROUND_CMDS, "run", "remove", "rounds.r1.replied_at", "1")

    # run_state changes only through run state and run set run_state.
    refused_naming("run delete run_state", ["run state"], "run", "delete", "run_state")
    refused_naming("run append run_state", ["run state"], "run", "append", "run_state", '"active"')
    refused_naming("run remove run_state", ["run state"], "run", "remove", "run_state", '"active"')
    RC = os.path.join(T, "r4-complete")
    passes("complete setup init", "init", "g", "g-slug", "s1", d=RC)
    passes("complete setup delivered", "run", "state", "delivered", d=RC)
    passes("complete setup ship", "ship", d=RC)
    refused_naming("run delete run_state on a complete run", ["run state"], "run", "delete", "run_state", d=RC)
    refused_naming("run state active on a complete run", ["complete", "none"], "run", "state", "active", d=RC)

    # An unknown field.
    DL_NAMES = ["checkout_restored", "results"]
    PK_NAMES = ["report_path", "acceptance_criterion"]
    refused_naming("deliverable add with an unknown key", DL_NAMES, "deliverable", "add", '{"id": "dx", "color": 1}')
    refused_naming("deliverable set of an unknown field", DL_NAMES, "deliverable", "d1", "set", "color", "1")
    refused_naming("package add with an unknown key", PK_NAMES, "package", "add", '{"id": "px", "color": 1}')
    refused_naming("package set of an unknown field", PK_NAMES, "package", "p1", "set", "color", "1")
    refused_naming("escalation set of an unknown field", ["draft", "draft_changed"],
                   "escalation", "0", "set", "color", "1")

    # red_checks: the result of each `crew-step.py verify --red`, oldest first.
    RC = ["failed", "passed"]
    passes("package set red_checks accepts a list of results", "package", "p1", "set", "red_checks",
           '["failed", "passed"]')
    check("package set red_checks stores the list",
          [p for p in json.load(open(os.path.join(R, "state.json")))["packages"]
           if p["id"] == "p1"][0].get("red_checks") == ["failed", "passed"])
    refused_naming("package set red_checks with a bad result", RC, "package", "p1", "set", "red_checks", '["bad"]')
    refused_naming("package set red_checks with a non-list", RC, "package", "p1", "set", "red_checks", '"failed"')
    refused_naming("package set red_checks with a non-string item", RC, "package", "p1", "set", "red_checks", "[1]")
    refused_naming("package add with a bad red_checks", RC, "package", "add",
                   '{"id": "px", "red_checks": ["bad"]}')
    passes("package add with a good red_checks", "package", "add", '{"id": "pr", "red_checks": ["passed"]}')
    passes("package add with no red_checks", "package", "add", '{"id": "pn"}')
    check("package add gives no default red_checks",
          "red_checks" not in [p for p in json.load(open(os.path.join(R, "state.json")))["packages"]
                               if p["id"] == "pn"][0])

    # set state names the state command.
    refused_naming("deliverable set state", ["deliverable <id> state"],
                   "deliverable", "d1", "set", "state", '"in-flight"')
    refused_naming("package set state", ["package <id> state"], "package", "p1", "set", "state", '"in-flight"')

    # A bad value.
    refused_naming("run state with a bad value", RUN_STATES, "run", "state", "bogus")
    refused_naming("run set run_state with a bad value", RUN_STATES, "run", "set", "run_state", '"bogus"')
    refused_naming("run set kind with a bad value", ["review"], "run", "set", "kind", '"goal"')
    refused_naming("run set path with a bad value", ["change", "investigation"], "run", "set", "path", '"other"')
    refused_naming("run set dispatch_modes.<id> with a bad value", ["teammate", "subagent"],
                   "run", "set", "dispatch_modes.s1", '"bogus"')
    refused_naming("run set dispatch_modes with a bad value", ["teammate", "subagent"],
                   "run", "set", "dispatch_modes", '{"s1": "bogus"}')
    refused_naming("deliverable add with a bad state", DL_STATES, "deliverable", "add",
                   '{"id": "dx", "state": "bogus"}')
    refused_naming("deliverable state with a bad value", DL_STATES, "deliverable", "d1", "state", "bogus")
    refused_naming("deliver with a bad state", DL_STATES, "deliver", "d1", "bogus")
    refused_naming("package add with a bad state", PK_STATES, "package", "add", '{"id": "px", "state": "bogus"}')
    refused_naming("package state with a bad value", PK_STATES, "package", "p1", "state", "bogus")
    refused_naming("package add with a bad band", ["standard", "deep"], "package", "add", '{"id": "px", "band": "x"}')
    refused_naming("package set band with a bad value", ["standard", "deep"], "package", "p1", "set", "band", '"x"')

    # A value that is not JSON.
    for label, args in (("run set", ("run", "set", "repo", "bare words")),
                        ("deliverable add", ("deliverable", "add", "bare words")),
                        ("deliverable set", ("deliverable", "d1", "set", "base", "bare words")),
                        ("package add", ("package", "add", "bare words")),
                        ("package set", ("package", "p1", "set", "base", "bare words")),
                        ("escalation set", ("escalation", "0", "set", "draft", "bare words"))):
        refused_naming(label + " with a value that is not JSON", ["JSON"], *args)

    # An unknown id names the ids the record holds.
    refused_naming("deliverable set on an unknown id", ["d1"], "deliverable", "nope", "set", "base", "1")
    refused_naming("deliverable state on an unknown id", ["d1"], "deliverable", "nope", "state", "in-flight")
    refused_naming("deliver on an unknown id", ["d1"], "deliver", "nope", "pr-opened")
    refused_naming("package set on an unknown id", ["p1", "p2"], "package", "nope", "set", "base", "1")
    refused_naming("package state on an unknown id", ["p1", "p2"], "package", "nope", "state", "in-flight")
    refused_naming("integrate on an unknown id", ["p1", "p2"], "integrate", "nope")

    # State transitions, and a rerun with the same state.
    RT = os.path.join(T, "r4-moves")
    passes("moves setup init", "init", "g", "g-slug", "s1", d=RT)
    passes("moves setup deliverable", "deliverable", "add", '{"id": "d1"}', d=RT)
    passes("moves setup package", "package", "add", '{"id": "p1"}', d=RT)
    ACTIVE_NEXT = ["active", "blocked, delivered, interrupted"]
    refused_naming("run state active to complete", ACTIVE_NEXT, "run", "state", "complete", d=RT)
    refused_naming("run set run_state active to complete", ACTIVE_NEXT, "run", "set", "run_state", '"complete"', d=RT)
    refused_naming("ship from active", ACTIVE_NEXT, "ship", d=RT)
    PENDING_NEXT = ["pending", "in-flight, under-review, abandoned"]
    refused_naming("deliverable state pending to pr-opened", PENDING_NEXT, "deliverable", "d1", "state", "pr-opened",
                   d=RT)
    refused_naming("deliver from pending to pr-opened", PENDING_NEXT, "deliver", "d1", "pr-opened", d=RT)
    PK_PENDING_NEXT = ["pending", "in-flight, abandoned"]
    refused_naming("package state pending to integrated", PK_PENDING_NEXT, "package", "p1", "state", "integrated",
                   d=RT)
    refused_naming("integrate from pending", PK_PENDING_NEXT, "integrate", "p1", d=RT)
    passes("run state rerun with the same state", "run", "state", "active", d=RT)
    passes("run set run_state rerun with the same state", "run", "set", "run_state", '"active"', d=RT)
    passes("deliverable state rerun with the same state", "deliverable", "d1", "state", "pending", d=RT)
    passes("package state rerun with the same state", "package", "p1", "state", "pending", d=RT)
    passes("deliverable state pending to in-flight", "deliverable", "d1", "state", "in-flight", d=RT)
    passes("deliver in-flight to pr-opened", "deliver", "d1", "pr-opened", d=RT)
    passes("deliver rerun with the same state", "deliver", "d1", "pr-opened", d=RT)
    refused_naming("deliverable state out of a terminal state", ["pr-opened", "none"],
                   "deliverable", "d1", "state", "in-flight", d=RT)
    passes("package state pending to in-flight", "package", "p1", "state", "in-flight", d=RT)
    passes("integrate in-flight", "integrate", "p1", d=RT)
    passes("integrate rerun with the same state", "integrate", "p1", d=RT)
    passes("ship from delivered", "ship", d=RT)
    passes("ship rerun with the same state", "ship", d=RT)
    check("the moves wrote their states", load(RT)["run"]["run_state"] == "complete"
          and load(RT)["deliverables"][0]["state"] == "pr-opened" and load(RT)["packages"][0]["state"] == "integrated")

    # `ship` and `run state complete` pass from a delivered run, also when an
    # escalation made it `blocked` or a crash made it `interrupted`.
    def moved_run(name, *states):
        d = os.path.join(T, name)
        passes(name + " init", "init", "g", "g-slug", "s1", d=d)
        passes(name + " deliverable d1", "deliverable", "add", '{"id": "d1", "state": "in-flight"}', d=d)
        passes(name + " deliverable d2", "deliverable", "add", '{"id": "d2", "state": "in-flight"}', d=d)
        passes(name + " deliver", "deliver", "d1", "pr-opened", d=d)
        for new in states:
            passes(name + " run state " + new, "run", "state", new, d=d)
        return d

    NOT_DELIVERED = ["blocked goes to active, delivered, interrupted"]
    for state_name in ("blocked", "interrupted"):
        d = moved_run("ship-" + state_name, "blocked", *(["interrupted"] if state_name == "interrupted" else []))
        passes("ship from " + state_name + " with delivered_at set", "ship", d=d)
        check("ship from " + state_name + " wrote complete",
              load(d)["run"]["run_state"] == "complete" and load(d)["run"].get("completed_at"))
        d = moved_run("state-" + state_name, "blocked", *(["interrupted"] if state_name == "interrupted" else []))
        passes("run state complete from " + state_name + " with delivered_at set", "run", "state", "complete", d=d)
        d = moved_run("set-" + state_name, "blocked", *(["interrupted"] if state_name == "interrupted" else []))
        passes("run set run_state complete from " + state_name + " with delivered_at set",
               "run", "set", "run_state", '"complete"', d=d)

    d = os.path.join(T, "ship-undelivered")
    passes("ship-undelivered init", "init", "g", "g-slug", "s1", d=d)
    passes("ship-undelivered blocked", "run", "state", "blocked", d=d)
    refused_naming("ship from blocked with no delivered_at", NOT_DELIVERED, "ship", d=d)
    refused_naming("run state complete from blocked with no delivered_at", NOT_DELIVERED,
                   "run", "state", "complete", d=d)
    passes("ship-undelivered interrupted", "run", "state", "interrupted", d=d)
    refused_naming("ship from interrupted with no delivered_at", ["interrupted goes to active, blocked, delivered"],
                   "ship", d=d)

    # `deliver` checks the run state too.
    d = moved_run("deliver-complete", "complete")
    refused_naming("deliver on a complete run", ["complete goes to none"], "deliver", "d2", "pr-opened", d=d)
    d = moved_run("deliver-blocked", "blocked")
    passes("deliver from blocked", "deliver", "d2", "pr-opened", d=d)
    check("deliver from blocked wrote delivered", load(d)["run"]["run_state"] == "delivered")
    d = moved_run("deliver-interrupted", "blocked", "interrupted")
    passes("deliver from interrupted", "deliver", "d2", "pr-opened", d=d)
    check("deliver from interrupted wrote delivered", load(d)["run"]["run_state"] == "delivered")

    # --reconcile skips the transition check, not the value check.
    passes("run state --reconcile out of complete", "run", "state", "active", "--reconcile", d=RT)
    passes("run set run_state --reconcile active to complete", "run", "set", "run_state", '"complete"', "--reconcile",
           d=RT)
    passes("deliverable state --reconcile out of a terminal state", "deliverable", "d1", "state", "in-flight",
           "--reconcile", d=RT)
    passes("package state --reconcile out of integrated", "package", "p1", "state", "in-flight", "--reconcile", d=RT)
    check("--reconcile wrote the states", load(RT)["run"]["run_state"] == "complete"
          and load(RT)["deliverables"][0]["state"] == "in-flight" and load(RT)["packages"][0]["state"] == "in-flight")
    refused_naming("run state --reconcile with a bad value", RUN_STATES, "run", "state", "bogus", "--reconcile", d=RT)
    refused_naming("run set run_state --reconcile with a bad value", RUN_STATES,
                   "run", "set", "run_state", '"bogus"', "--reconcile", d=RT)
    refused_naming("deliverable state --reconcile with a bad value", DL_STATES,
                   "deliverable", "d1", "state", "bogus", "--reconcile", d=RT)
    refused_naming("package state --reconcile with a bad value", PK_STATES,
                   "package", "p1", "state", "bogus", "--reconcile", d=RT)
    for label, args in (("deliver", ("deliver", "d1", "pr-opened", "--reconcile")),
                        ("ship", ("ship", "--reconcile")),
                        ("integrate", ("integrate", "p1", "--reconcile")),
                        ("run set", ("run", "set", "repo", '"x"', "--reconcile")),
                        ("decision", ("decision", "precedent", "T", "--answer", "a", "--citation", "c",
                                      "--confidence", "high", "--reconcile"))):
        refused_naming("--reconcile on " + label, REC_CMDS, *args)
    fresh = os.path.join(T, "r4-reconcile-init")
    result = at(fresh, "init", "g", "g-slug", "s1", "--reconcile")
    check("--reconcile on init: exit 2", result.returncode == 2)
    check("--reconcile on init: names the four commands", all(n in result.stderr for n in REC_CMDS))
    check("--reconcile on init: no record", not os.path.exists(fresh))

    # An old draft-pr-opened reads as pr-opened. A new write of it is refused.
    RO = os.path.join(T, "r4-old")
    passes("old setup init", "init", "g", "g-slug", "s1", d=RO)
    passes("old setup deliverable", "deliverable", "add", '{"id": "dz", "state": "in-flight"}', d=RO)
    st = load(RO)
    st["deliverables"].append({"id": "dd", "state": "draft-pr-opened"})
    with open(os.path.join(RO, "state.json"), "w", encoding="utf-8") as handle:
        json.dump(st, handle)
    refused_naming("an old draft-pr-opened is terminal like pr-opened", ["pr-opened", "none"],
                   "deliverable", "dd", "state", "in-flight", d=RO)
    passes("deliver pr-opened on an old draft-pr-opened is a rerun", "deliver", "dd", "pr-opened", d=RO)
    check("the rerun writes pr-opened", load(RO)["deliverables"][1]["state"] == "pr-opened")
    refused_naming("deliverable add with draft-pr-opened", DL_STATES,
                   "deliverable", "add", '{"id": "dn", "state": "draft-pr-opened"}', d=RO)
    refused_naming("deliverable state draft-pr-opened", DL_STATES, "deliverable", "dz", "state", "draft-pr-opened",
                   d=RO)
    refused_naming("deliver draft-pr-opened", DL_STATES, "deliver", "dz", "draft-pr-opened", d=RO)

    # ---- The step log and the --then batch (#203, spec R1 to R4).
    RS = os.path.join(T, "steps")
    passes("steps setup init", "init", "g", "g-slug", "s1", d=RS)
    passes("steps setup decision", "decision", "precedent", "Seed", "--answer", "a", "--citation", "c",
           "--confidence", "high", d=RS)
    result = at(RS, "step", "branch", "--detail", "d1 crew/g-slug/d1")
    steps = load(RS)["run"].get("steps") or [{}]
    check("step appends one entry with step, at and detail",
          result.returncode == 0 and len(steps) == 1 and set(steps[0]) == {"step", "at", "detail"}
          and steps[0]["step"] == "branch" and steps[0]["detail"] == "d1 crew/g-slug/d1"
          and len(steps[0]["at"] or "") == 20 and steps[0]["at"].endswith("Z"))
    result = at(RS, "step", "sweep")
    steps = load(RS)["run"].get("steps") or [{}]
    check("step with no --detail writes detail null",
          result.returncode == 0 and len(steps) == 2 and steps[-1]["step"] == "sweep" and steps[-1]["detail"] is None)
    result = at(RS, "step", "close", "--detail", "deployed d1")
    steps = load(RS)["run"].get("steps") or [{}]
    check("step close appends the entry of a close, with its word",
          result.returncode == 0 and steps[-1]["step"] == "close" and steps[-1]["detail"] == "deployed d1")
    STEP_NAMES = ["path", "launch-check", "sweep", "branch", "verify", "hand-over", "cleanup", "park", "unpark", "plan",
                  "close"]
    refused_naming("step with an unknown name", STEP_NAMES, "step", "nope", d=RS)
    refused_naming("step with a newline in the detail", ["--detail", "one line"],
                   "step", "verify", "--detail", "a\nb", d=RS)
    refused_naming("step with --detail and no value", ["--detail"], "step", "verify", "--detail", d=RS)
    refused_naming("step with another argument", ["--detail"], "step", "verify", "extra", d=RS)
    for verb, extra in (("set", ["[]"]), ("append", ['{"step": "path"}']), ("delete", []),
                        ("remove", ['{"step": "sweep"}'])):
        refused_naming("run %s steps" % verb, ["step"], "run", verb, "steps", *extra, d=RS)
    refused_naming("run set steps.0", ["step"], "run", "set", "steps.0", "1", d=RS)

    # The plan step: its detail is the shape.
    RPL = os.path.join(T, "steps-plan")
    passes("init for the plan step", "init", "g", "g-slug", "s1", d=RPL)
    passes("step plan --detail simple", "step", "plan", "--detail", "simple", d=RPL)
    passes("step plan --detail slices", "step", "plan", "--detail", "slices", d=RPL)
    check("both plan steps are in run.steps with their detail",
          [(s["step"], s["detail"]) for s in load(RPL)["run"]["steps"]] == [("plan", "simple"), ("plan", "slices")])
    refused_naming("step plan --detail full, a shape no new run takes", ["simple", "slices"],
                   "step", "plan", "--detail", "full", d=RPL)
    refused_naming("step plan with no detail", ["simple", "slices"], "step", "plan", d=RPL)
    refused_naming("step plan with another detail", ["simple", "slices"], "step", "plan", "--detail", "other", d=RPL)
    RPT = os.path.join(T, "steps-plan-then")
    passes("init for the plan --then call", "init", "g", "g-slug", "s1", d=RPT)
    result = at(RPT, "package", "add", '{"id": "p1"}', "--then", "package", "add", '{"id": "p2"}',
                "--then", "step", "plan", "--detail", "simple")
    st = load(RPT)
    check("a --then call of two package add and step plan writes all three",
          result.returncode == 0 and [p["id"] for p in st["packages"]] == ["p1", "p2"]
          and [(s["step"], s["detail"]) for s in st["run"]["steps"]] == [("plan", "simple")])
    RPB = os.path.join(T, "steps-plan-bad")
    passes("init for the bad plan --then call", "init", "g", "g-slug", "s1", d=RPB)
    refused_naming("a --then call with a bad plan detail", ["simple", "slices"],
                   "package", "add", '{"id": "p1"}', "--then", "package", "add", '{"id": "p2"}',
                   "--then", "step", "plan", "--detail", "big", d=RPB)
    check("that call wrote no package", not load(RPB).get("packages"))

    RP = os.path.join(T, "steps-path")
    passes("init --path change", "init", "g", "g-slug", "s1", "--path", "change", d=RP)
    st = load(RP)
    check("init --path writes the path entry in the same write",
          st["run"].get("steps") == [{"step": "path", "at": st["run"]["created_at"], "detail": "change"}])

    # A --then call with three writes makes all three.
    result = at(RS, "run", "set", "principal", '"ann"', "--then", "package", "add", '{"id": "p1"}',
                "--then", "step", "sweep", "--detail", "none")
    st = load(RS)
    check("a --then call with three writes makes all three and prints one line each",
          result.returncode == 0 and st["run"].get("principal") == "ann"
          and [p["id"] for p in st["packages"]] == ["p1"] and st["run"]["steps"][-1]["detail"] == "none"
          and result.stdout.splitlines() == ["ok", "ok", "ok"])
    result = at(RS, "escalation", "add", "t", "q?", "--then", "step", "park", "--detail", "question")
    check("a --then call prints the index of escalation add, then ok",
          result.returncode == 0 and result.stdout.splitlines() == ["0", "ok"])

    # A refused last command writes nothing, to either file.
    before = snap(RS)
    result = at(RS, "decision", "precedent", "Batch", "--answer", "a", "--citation", "c", "--confidence", "high",
                "--then", "run", "set", "principal", '"bob"', "--then", "run", "set", "path", '"other"')
    check("a --then call whose last command is refused exits 2", result.returncode == 2)
    check("a refused --then call changes neither state.json nor decisions.md", snap(RS) == before)

    # An --if that does not hold writes nothing.
    result = at(RS, "run", "set", "principal", '"bob"', "--then", "run", "set", "repo", '"r"',
                "--if", 'principal="carl"', "--then", "decision", "precedent", "If", "--answer", "a",
                "--citation", "c", "--confidence", "high")
    check("a --then call whose --if does not hold exits 3", result.returncode == 3)
    check("a --then call whose --if does not hold changes nothing", snap(RS) == before)
    result = at(RS, "run", "set", "principal", '"bob"', "--then", "run", "set", "repo", '"r"',
                "--if", 'principal="bob"')
    check("an --if reads the state that the earlier commands of the call changed",
          result.returncode == 0 and load(RS)["run"]["repo"] == "r")

    # init first, then more writes.
    RI = os.path.join(T, "steps-init")
    result = at(RI, "init", "g", "g-slug", "s1", "--path", "change", "--then", "run", "set", "principal", '"ann"',
                "--then", "step", "sweep")
    st = load(RI) if os.path.exists(os.path.join(RI, "state.json")) else {"run": {}}
    check("init --then run set principal makes both writes",
          result.returncode == 0 and st["run"].get("principal") == "ann" and st["run"].get("path") == "change"
          and [s["step"] for s in st["run"].get("steps") or []] == ["path", "sweep"])
    RJ = os.path.join(T, "steps-init-late")
    result = at(RJ, "run", "set", "principal", '"ann"', "--then", "init", "g", "g-slug", "s1")
    check("init after --then exits 2", result.returncode == 2 and bool(result.stderr.strip()))
    check("init after --then creates no record", not os.path.exists(RJ))
    before = snap(RS)
    result = at(RS, "run", "set", "principal", '"zed"', "--then", "init", "g", "g-slug", "s1")
    check("init after --then on a record exits 2 and changes nothing", result.returncode == 2 and snap(RS) == before)
    for label, args in (("a trailing --then", ["step", "sweep", "--then"]),
                        ("a leading --then", ["--then", "step", "sweep"]),
                        ("two --then in a row", ["step", "sweep", "--then", "--then", "step", "sweep"])):
        result = at(RS, *args)
        check("%s exits 2 and changes nothing" % label, result.returncode == 2 and snap(RS) == before)

    # A decision and its update in one call.
    result = at(RS, "decision", "preference", "Two", "--pending", "--then", "decision", "update", "Two",
                "--answer", "b", "--citation", "c", "--confidence", "low")
    dec = open(os.path.join(RS, "decisions.md"), encoding="utf-8").read()
    check("a decision and its update in one call write the updated entry once",
          result.returncode == 0 and dec.count("## Two") == 1 and "Answer: b" in dec and "Updated:" in dec)

    # --reconcile applies to the whole call.
    passes("reconcile setup package p2", "package", "add", '{"id": "p2", "state": "in-flight"}', d=RS)
    passes("reconcile setup package p3", "package", "add", '{"id": "p3", "state": "in-flight"}', d=RS)
    result = at(RS, "package", "p2", "state", "pending", "--then", "package", "p3", "state", "pending",
                "--reconcile")
    check("--reconcile covers each command of the call",
          result.returncode == 0 and [p["state"] for p in load(RS)["packages"] if p["id"] in ("p2", "p3")]
          == ["pending", "pending"])
    refused_naming("--reconcile in a call with another command", REC_CMDS,
                   "package", "p2", "state", "in-flight", "--then", "step", "sweep", "--reconcile", d=RS)

    # A run.steps that is not a list: step exits 2 and writes nothing.
    RL = os.path.join(T, "steps-not-list")
    passes("steps-not-list setup init", "init", "g", "g-slug", "s1", d=RL)
    st = load(RL)
    st["run"]["steps"] = {"step": "sweep"}
    with open(os.path.join(RL, "state.json"), "w", encoding="utf-8") as handle:
        json.dump(st, handle)
    refused_naming("step on a run.steps that is not a list", ["run.steps"], "step", "sweep", d=RL)

    # A crash between the two writes of a call: decisions.md goes first, so a
    # step entry never exists without the decision entry of its call.
    RC = os.path.join(T, "steps-crash")
    passes("steps-crash setup init", "init", "g", "g-slug", "s1", d=RC)
    crash = (
        "import importlib.util, os, sys\n"
        "spec = importlib.util.spec_from_file_location('crew_record', sys.argv[1])\n"
        "m = importlib.util.module_from_spec(spec)\n"
        "spec.loader.exec_module(m)\n"
        "real, calls = os.replace, []\n"
        "def replace(src, dst):\n"
        "    calls.append(dst)\n"
        "    if len(calls) == 2:\n"
        "        raise OSError('crash between the two writes')\n"
        "    real(src, dst)\n"
        "m.os.replace = replace\n"
        "m.main(sys.argv[2:])\n"
    )
    result = subprocess.run([sys.executable, "-c", crash, SCRIPT, RC, "decision", "precedent", "Crash",
                             "--answer", "a", "--citation", "c", "--confidence", "high", "--then", "step", "sweep"],
                            capture_output=True, text=True)
    dec_path = os.path.join(RC, "decisions.md")
    dec = open(dec_path, encoding="utf-8").read() if os.path.exists(dec_path) else ""
    swept = [s for s in load(RC)["run"].get("steps") or [] if s.get("step") == "sweep"]
    check("a crash between the two writes of a call exits non-zero", result.returncode != 0)
    check("a crash between the two writes leaves no sweep entry without its decision entry",
          not swept or "## Crash" in dec)
    check("a crash between the two writes leaves the decision entry, written first", "## Crash" in dec)


    # --- slices: run.slices, slice add, slice add --below, slice reconcile (spec R12, R13) ---
    RG = os.path.join(T, "goal-x")
    passes("slices setup init", "init", "g", "goal-x", "s1", "--path", "change", d=RG)

    def pkg(pid):
        return {"id": pid, "deliverable": "d1", "band": "standard", "file_set": ["a.py"]}

    def entry(sid, under=None, **over):
        e = {"id": sid, "record": "goal-x-" + sid, "reason": "the reason of " + sid, "stacks_on": under,
             "package": pkg("p-" + sid)}
        e.update(over)
        return json.dumps(e)

    result = at(RG, "slice", "add", entry("a"), "--then", "slice", "add", entry("b", "a"),
                "--then", "step", "plan", "--detail", "slices")
    st = load(RG)
    check("slice add twice and step plan slices write in one call",
          result.returncode == 0 and [x["id"] for x in st["run"].get("slices") or []] == ["a", "b"]
          and [(x["step"], x["detail"]) for x in st["run"]["steps"] if x["step"] == "plan"] == [("plan", "slices")])
    check("slice add keeps the entry as given",
          (st["run"].get("slices") or [])[1:2] == [json.loads(entry("b", "a"))])
    check("slice add writes no package into the goal record", not st.get("packages"))
    FIELDS = ["id", "record", "reason", "stacks_on", "package"]
    refused_naming("slice add with no stacks_on", ["stacks_on"], "slice", "add",
                   json.dumps({k: v for k, v in json.loads(entry("c")).items() if k != "stacks_on"}), d=RG)
    refused_naming("slice add with no package", ["package"], "slice", "add",
                   json.dumps({k: v for k, v in json.loads(entry("c")).items() if k != "package"}), d=RG)
    refused_naming("slice add with an unknown field", ["colour"], "slice", "add", entry("c", colour="red"), d=RG)
    refused_naming("slice add with an id the list holds", ["id", "a"], "slice", "add", entry("a"), d=RG)
    refused_naming("slice add with a / in the id", ["id"], "slice", "add",
                   entry("c/d", record="goal-x-c/d"), d=RG)
    refused_naming("slice add with a record that is not <goal-slug>-<id>", ["record", "goal-x-c"],
                   "slice", "add", entry("c", record="other-c"), d=RG)
    refused_naming("slice add with an empty reason", ["reason"], "slice", "add", entry("c", reason=""), d=RG)
    refused_naming("slice add with a two-line reason", ["reason"], "slice", "add", entry("c", reason="a\nb"), d=RG)
    refused_naming("slice add that stacks on a slice the list lacks", ["stacks_on", "zz"],
                   "slice", "add", entry("c", "zz"), d=RG)
    refused_naming("slice add that stacks on a slice that already has an upper slice", ["stacks_on", "a", "b"],
                   "slice", "add", entry("c", "a"), d=RG)
    refused_naming("slice add with a package with no id", ["package", "id"], "slice", "add",
                   entry("c", package={"deliverable": "d1"}), d=RG)
    refused_naming("slice add with a package with an unknown field", ["package", "colour"], "slice", "add",
                   entry("c", package={"id": "p-c", "colour": "red"}), d=RG)
    refused_naming("slice add with a package with a bad band", ["band", "standard", "deep"], "slice", "add",
                   entry("c", package={"id": "p-c", "band": "light"}), d=RG)
    refused_naming("slice add that is not an object", ["object"], "slice", "add", "[1]", d=RG)
    refused_naming("a --then call with a bad slice and step plan", ["record"],
                   "slice", "add", entry("c", record="x"), "--then", "step", "plan", "--detail", "slices", d=RG)
    for verb, extra in (("set", ["[]"]), ("append", ["{}"]), ("delete", []), ("remove", ["{}"])):
        refused_naming("run %s slices" % verb, ["slice add"], "run", verb, "slices", *extra, d=RG)

    # --below: a refactor slice goes at the bottom of a stack, in one write.
    result = at(RG, "slice", "add", entry("r"), "--below", "a")
    sl = load(RG)["run"].get("slices") or []
    check("slice add --below puts the new slice before the target and stacks the target on it",
          result.returncode == 0 and [x["id"] for x in sl] == ["r", "a", "b"]
          and [x["stacks_on"] for x in sl] == [None, "r", "a"])
    refused_naming("slice add --below a slice that stacks on another", ["--below", "b", "a"],
                   "slice", "add", entry("q"), "--below", "b", d=RG)
    refused_naming("slice add --below a slice the list lacks", ["--below", "zz"],
                   "slice", "add", entry("q"), "--below", "zz", d=RG)
    refused_naming("slice add --below with a stacks_on of its own", ["stacks_on", "null"],
                   "slice", "add", entry("q", "b"), "--below", "r", d=RG)
    refused_naming("--below on another command", ["--below"], "run", "set", "repo", '"x"', "--below", "a", d=RG)

    # land_together: an optional boolean on a slice entry (issue 284, R1).
    RL = os.path.join(T, "goal-l")
    passes("land_together setup init", "init", "g", "goal-l", "s1", "--path", "change", d=RL)

    def lentry(sid, under=None, **over):
        e = {"id": sid, "record": "goal-l-" + sid, "reason": "the reason of " + sid, "stacks_on": under,
             "package": pkg("p-" + sid)}
        e.update(over)
        return json.dumps(e)

    passes("slice add with land_together true", "slice", "add", lentry("a", land_together=True), d=RL)
    passes("slice add with land_together false", "slice", "add", lentry("b", "a", land_together=False), d=RL)
    passes("slice add with no land_together", "slice", "add", lentry("c", "b"), d=RL)
    ls = load(RL)["run"].get("slices") or []
    check("slice add keeps land_together true, false and absent as given",
          [x.get("land_together", "absent") for x in ls] == [True, False, "absent"])
    refused_naming("slice add with a land_together that is a string", ["land_together", "boolean"],
                   "slice", "add", lentry("d", "c", land_together="yes"), d=RL)
    refused_naming("slice add with a land_together that is a number", ["land_together", "boolean"],
                   "slice", "add", lentry("d", "c", land_together=1), d=RL)
    refused_naming("slice add with a land_together that is null", ["land_together", "boolean"],
                   "slice", "add", lentry("d", "c", land_together=None), d=RL)

    # The other new fields and step names.
    passes("run set goal", "run", "set", "goal", '"goal-x"', d=RG)
    passes("run set slice", "run", "set", "slice", '"a"', d=RG)
    passes("run set gh_stack", "run", "set", "gh_stack", '{"ok": true, "detail": "0.3.0", "at": "x"}', d=RG)
    passes("deliverable add with pr_base", "deliverable", "add",
           '{"id": "d1", "branch": "crew/x/d1", "pr_base": "crew/y/d1"}', d=RG)
    passes("step slices", "step", "slices", "--detail", "3 slice records", d=RG)
    passes("step restack", "step", "restack", "--detail", "d1 abc onto main", d=RG)

    # slice reconcile: the goal goes delivered once every slice record handed over.
    RR = os.path.join(T, "rec-root")
    GR = os.path.join(RR, "goal-y")
    passes("reconcile setup init", "init", "g", "goal-y", "s1", "--path", "change", d=GR)
    passes("reconcile setup slices", "slice", "add", json.dumps(
        {"id": "a", "record": "goal-y-a", "reason": "r", "stacks_on": None, "package": pkg("p-a")}),
        "--then", "slice", "add", json.dumps(
        {"id": "b", "record": "goal-y-b", "reason": "r", "stacks_on": None, "package": pkg("p-b")}), d=GR)
    for sid in ("a", "b"):
        sd = os.path.join(RR, "goal-y-" + sid)
        passes("reconcile setup slice " + sid, "init", "g", "goal-y-" + sid, "s1", "--then", "run", "set", "goal",
               '"goal-y"', "--then", "run", "set", "slice", '"%s"' % sid, "--then", "deliverable", "add",
               '{"id": "d1", "branch": "b-%s", "state": "in-flight"}' % sid, d=sd)
    result = at(GR, "slice", "reconcile")
    check("slice reconcile with no slice handed over prints 0 of 2 and leaves the goal active",
          result.returncode == 0 and "0 of 2" in result.stdout and load(GR)["run"]["run_state"] == "active")
    passes("slice a delivers", "deliver", "d1", "pr-opened", "--pr-url", "https://x/pull/1",
           d=os.path.join(RR, "goal-y-a"))
    result = at(GR, "slice", "reconcile")
    check("slice reconcile with one of two prints 1 of 2", result.returncode == 0 and "1 of 2" in result.stdout
          and load(GR)["run"]["run_state"] == "active")
    passes("slice b delivers", "deliver", "d1", "pr-opened", "--pr-url", "https://x/pull/2",
           d=os.path.join(RR, "goal-y-b"))
    with ThreadPoolExecutor(max_workers=2) as pool:
        both = list(pool.map(lambda _: at(GR, "slice", "reconcile"), range(2)))
    st = load(GR)
    check("two slice reconcile calls at the same time leave the goal delivered",
          all(r.returncode == 0 for r in both) and st["run"]["run_state"] == "delivered"
          and bool(st["run"].get("delivered_at")))
    result = at(GR, "slice", "reconcile")
    check("a rerun of slice reconcile on a delivered goal prints delivered",
          result.returncode == 0 and "delivered" in result.stdout)
    refused_naming("slice reconcile on a record with no slices", ["run.slices"], "slice", "reconcile",
                   d=os.path.join(RR, "goal-y-a"))

    # An older record: a plan step full and two packages on one deliverable still take every write.
    RO = os.path.join(T, "old-full")
    passes("old record init", "init", "g", "old", "s1", d=RO)
    passes("old record packages", "package", "add", '{"id": "p1", "deliverable": "d1", "territory": "t1"}',
           "--then", "package", "add", '{"id": "p2", "deliverable": "d1", "territory": "t2"}',
           "--then", "deliverable", "add", '{"id": "d1", "branch": "b", "state": "in-flight"}', d=RO)
    st = load(RO)
    st["run"]["steps"] = [{"step": "plan", "at": "2026-11-01T00:00:00Z", "detail": "full"}]
    with open(os.path.join(RO, "state.json"), "w", encoding="utf-8") as handle:
        json.dump(st, handle)
    passes("old record: package state in-flight", "package", "p1", "state", "in-flight", d=RO)
    passes("old record: integrate", "integrate", "p1", d=RO)
    passes("old record: step verify", "step", "verify", "--detail", "p2 pass", d=RO)
    passes("old record: deliver", "deliver", "d1", "pr-opened", "--pr-url", "https://x/pull/3", d=RO)
    check("old record: its plan step full is kept",
          [x["detail"] for x in load(RO)["run"]["steps"] if x["step"] == "plan"] == ["full"])

    # ---- An argument a form does not take exits 2 (issue 253). Each case seeds
    # one record, copies it, shows that the form with no extra word passes on
    # one copy, then that the extra word is named and writes nothing on another.
    RA = os.path.join(T, "shape")
    ENTRY = '{"id": "a", "record": "g-slug-a", "reason": "r", "stacks_on": null, "package": {"id": "p"}}'
    SEEDS = {
        "dl": [["deliverable", "add", '{"id": "d1"}']],
        "dl-in-flight": [["deliverable", "add", '{"id": "d1", "state": "in-flight"}']],
        "pkg": [["package", "add", '{"id": "p1"}']],
        "pkg-in-flight": [["package", "add", '{"id": "p1", "state": "in-flight"}']],
        "repo": [["run", "set", "repo", '"x"']],
        "esc": [["escalation", "add", "t", "q"]],
        "review": [["run", "set", "kind", '"review"']],
        "round": [["round", "open", "r1", "--kind", "ci", "--ref", "x", "--reply-to", "y"]],
        "gated": [["round", "open", "r1", "--kind", "ci", "--ref", "x", "--reply-to", "y", "--gated"]],
        "delivered": [["deliverable", "add", '{"id": "d1", "state": "in-flight"}'],
                      ["deliver", "d1", "pr-opened"]],
        "slice": [["slice", "add", ENTRY]],
    }
    FORMS = [
        (None, ["session-id", "s2"]),
        (None, ["deliverable", "add", '{"id": "d2"}']),
        ("dl", ["deliverable", "d1", "state", "in-flight", "--pr-url", "u"]),
        ("dl", ["deliverable", "d1", "set", "branch", '"b"']),
        (None, ["package", "add", '{"id": "p2"}']),
        ("pkg", ["package", "p1", "state", "in-flight"]),
        ("pkg", ["package", "p1", "set", "band", '"deep"']),
        (None, ["run", "state", "blocked"]),
        (None, ["run", "set", "principal", '"p"', "--if", 'run_state="active"']),
        (None, ["run", "append", "session_ids", '"s2"']),
        ("repo", ["run", "delete", "repo"]),
        (None, ["run", "remove", "session_ids", '"s1"']),
        (None, ["escalation", "add", "t", "q"]),
        ("esc", ["escalation", "answer", "0", "a"]),
        ("esc", ["escalation", "0", "set", "draft", '"x"']),
        ("pkg-in-flight", ["integrate", "p1", "--published"]),
        ("dl-in-flight", ["deliver", "d1", "pr-opened", "--pr-url", "u"]),
        ("review", ["arm-review", "--head", "abc"]),
        (None, ["decision", "precedent", "T", "--answer", "a", "--citation", "c", "--confidence", "high",
                "--line", "Prior: p"]),
        (None, ["decision", "council", "P", "--pending"]),
        (None, ["round", "open", "r2", "--kind", "ci", "--ref", "x", "--reply-to", "y", "--gated"]),
        ("round", ["round", "drop", "r1"]),
        ("gated", ["round", "go-ahead", "r1"]),
        ("round", ["round", "replied", "r1"]),
        ("delivered", ["ship"]),
        (None, ["step", "verify", "--detail", "d"]),
        (None, ["slice", "add", ENTRY]),
        ("slice", ["slice", "reconcile"]),
    ]

    def seeded(seed, name):
        """A new record, seeded, then copied to <name>-good and <name>-bad-<n>."""
        base = os.path.join(RA, name)
        at(base, "init", "g", "g-slug", "s1")
        for command in SEEDS.get(seed) or []:
            at(base, *command)
        return base

    def copy_of(base, suffix):
        d = base + "-" + suffix
        shutil.copytree(base, d)
        return d

    for n, (seed, form) in enumerate(FORMS):
        base = seeded(seed, "f%d" % n)
        name = " ".join(form[:3])
        passes("%s passes on its seeded record" % name, *form, d=copy_of(base, "good"))
        refused_naming("%s with an extra word" % name, ["zz-extra"], *form, "zz-extra", d=copy_of(base, "bad1"))
        refused_naming("%s with an unknown flag" % name, ["--zz-flag"], *form, "--zz-flag", d=copy_of(base, "bad2"))

    # init: the extra word is refused before the record directory exists.
    passes("init passes", "init", "g", "g-slug", "s1", d=os.path.join(RA, "init-good"))
    for label, extra in (("an extra word", ["zz-extra"]), ("an unknown flag", ["--zz-flag"])):
        d = os.path.join(RA, "init-bad-" + label.replace(" ", "-"))
        result = at(d, "init", "g", "g-slug", "s1", *extra)
        err = result.stderr.strip()
        check("init with %s: exit 2, one line that names %s" % (label, extra[0]),
              result.returncode == 2 and len(err.splitlines()) == 1 and extra[0] in err)
        check("init with %s: no record directory" % label, not os.path.exists(d))
    d = os.path.join(RA, "init-short")
    result = at(d, "init", "g", "g-slug")
    check("init with a missing argument: exit 2, one line, no record directory",
          result.returncode == 2 and len(result.stderr.strip().splitlines()) == 1 and not os.path.exists(d))

    # The call of issue 253 on a copy that did not know --then: an unknown word
    # after a complete run set is refused, not dropped.
    base = seeded(None, "bogus")
    passes("run set repo passes", "run", "set", "repo", '"x"', d=copy_of(base, "good"))
    refused_naming("run set with --bogus and two more words", ["--bogus"],
                   "run", "set", "repo", '"x"', "--bogus", "step", "x", d=copy_of(base, "bad"))
    # A --then call whose second command has an extra word writes nothing of the first.
    refused_naming("a --then call with an extra word in its second command", ["zz-extra"],
                   "run", "set", "repo", '"x"', "--then", "step", "verify", "zz-extra", d=copy_of(base, "then"))

    # A flag before the positional words: the form reads its words in order.
    base = seeded("repo", "order")
    d = copy_of(base, "a")
    passes("step with --detail before its name", "step", "--detail", "d1", "verify", d=d)
    last = (load(d)["run"].get("steps") or [{}])[-1]
    check("step with --detail first writes step verify, detail d1",
          last.get("step") == "verify" and last.get("detail") == "d1")
    passes("run with --if before set", "run", "--if", 'repo="x"', "set", "principal", '"p"', d=d)
    check("run with --if first writes principal", load(d)["run"].get("principal") == "p")
    refused_naming("a flag with no value before the next flag", ["--kind"],
                   "round", "open", "r9", "--kind", "--ref", "x", "--reply-to", "y", d=copy_of(base, "b"))
    refused_naming("a flag with no value at the end", ["--detail"], "step", "verify", "--detail", d=copy_of(base, "c"))
    refused_naming("a flag given twice", ["--detail"],
                   "step", "verify", "--detail", "a", "--detail", "b", d=copy_of(base, "d"))
    passes("--line given twice passes", "decision", "precedent", "T2", "--answer", "a", "--citation", "c",
           "--confidence", "high", "--line", "Prior: p", "--line", "Losing: l", d=copy_of(base, "e"))
    passes("--if given twice passes", "run", "set", "principal", '"q"', "--if", 'repo="x"',
           "--if", 'run_state="active"', d=copy_of(base, "f"))

    # An unknown command and a missing argument exit 2 with one line.
    refused_naming("an unknown run verb", ["run frob"], "run", "frob", "x", d=copy_of(base, "g"))
    refused_naming("an unknown command", ["frob"], "frob", d=copy_of(base, "h"))
    refused_naming("run set with a missing argument", ["run set"], "run", "set", "repo", d=copy_of(base, "i"))
    d = copy_of(base, "j")
    before = snap(d)
    result = subprocess.run([sys.executable, SCRIPT, d], capture_output=True, text=True)
    check("a record directory with no command: exit 2, one line, no write",
          result.returncode == 2 and len(result.stderr.strip().splitlines()) == 1 and snap(d) == before)

    # The docstring states the checks.
    helptext =subprocess.run([sys.executable, SCRIPT, "--help"], capture_output=True, text=True).stdout
    check("--help names --then and the step command",
          "--then <command>" in helptext
          and "step <path|launch-check|sweep|branch|verify|hand-over|cleanup|park|unpark>" in helptext)
    check("--help names --reconcile, the transitions and exit 2",
          all(n in helptext for n in ("--reconcile", "transition", "exits 2")))
    check("--help no longer says the script checks no field or transition",
          "checks none of them" not in helptext and "checks no value" not in helptext)
    # A record that the SessionEnd hook wrote `run.interruptions` into: every
    # command still runs on it, and the field name is a known run field.
    R_INT = os.path.join(T, "interrupted-record")
    check("interruptions setup: init exits 0", at(R_INT, "init", "goal", "int-slug", "s1").returncode == 0)
    with open(os.path.join(R_INT, "state.json"), encoding="utf-8") as handle:
        seeded_state = json.load(handle)
    entry = {"at": "2026-12-05T10:00:00Z", "stage": "before-dispatch", "reason": "logout"}
    seeded_state["run"]["interruptions"] = [entry]
    with open(os.path.join(R_INT, "state.json"), "w", encoding="utf-8") as handle:
        json.dump(seeded_state, handle)
    passes("run set on a record that holds run.interruptions", "run", "set", "principal", '"q"', d=R_INT)
    after = json.load(open(os.path.join(R_INT, "state.json"), encoding="utf-8"))["run"]
    check("run set keeps the interruptions entry and writes the field",
          after.get("interruptions") == [entry] and after.get("principal") == "q")
    passes("run set run_state on that record", "run", "set", "run_state", '"active"', "--reconcile", d=R_INT)
    passes("run set interruptions is a known run field", "run", "set", "interruptions", "[]", d=R_INT)

finally:
    shutil.rmtree(T, ignore_errors=True)

print(f"{passed} of {total} checks passed")
sys.exit(0 if passed == total else 1)
