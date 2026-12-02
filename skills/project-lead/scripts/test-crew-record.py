#!/usr/bin/env python3
"""Seeded test of `run append`, `run delete`, `run remove`, the `--if` of
`run set` and `run append`, the two-band check of `package add` and
`package set band`, the `--path` of `init`, and the go-ahead gate of
`round replied`, of crew-record.py.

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


try:
    for setup in (("init", "goal", "goal-slug", "s1"),
                  ("run", "set", "results", '{"a": 1, "b": {"c": 2}}'),
                  ("run", "set", "name", '"text"'),
                  ("run", "set", "types", "[true, 1, 1.0, \"1\"]")):
        check("setup " + " ".join(setup[:2]) + " exits 0", rec(*setup).returncode == 0)

    result = rec("run", "append", "session_ids", '"s2"')
    check("append adds a value", result.returncode == 0 and state()["run"]["session_ids"] == ["s1", "s2"])
    rec("run", "append", "session_ids", '"s2"')
    check("append keeps a duplicate", state()["run"]["session_ids"] == ["s1", "s2", "s2"])
    rec("run", "append", "session_ids", '{"k": [1]}')
    check("append takes an object value", state()["run"]["session_ids"][-1] == {"k": [1]})
    result = rec("run", "append", "fresh", "1")
    check("append creates an absent list", result.returncode == 0 and state()["run"]["fresh"] == [1])
    rec("run", "set", "empty", "null")
    rec("run", "append", "empty", "2")
    check("append replaces a null with a list", state()["run"]["empty"] == [2])
    rec("run", "append", "results.new", '"x"')
    check("append reaches a nested list", state()["run"]["results"]["new"] == ["x"])
    refused("append to a string", "run", "append", "name", "1")
    refused("append to an object", "run", "append", "results", "1")
    refused("append under a missing level", "run", "append", "nope.list", "1")
    refused("append under a string", "run", "append", "name.list", "1")
    refused("append bad JSON", "run", "append", "session_ids", "bare words")

    result = rec("run", "delete", "results.new")
    check("delete removes a nested key", result.returncode == 0 and "new" not in state()["run"]["results"])
    rec("run", "delete", "results.a")
    check("delete keeps the other keys", state()["run"]["results"] == {"b": {"c": 2}})
    rec("run", "delete", "empty")
    check("delete removes a top key", "empty" not in state()["run"])
    refused("delete a missing key", "run", "delete", "results.a")
    refused("delete under a missing level", "run", "delete", "nope.a")
    refused("delete under a string", "run", "delete", "name.a")

    result = rec("run", "remove", "session_ids", '"s2"')
    check("remove drops the first equal value only",
          result.returncode == 0 and state()["run"]["session_ids"] == ["s1", "s2", {"k": [1]}])
    rec("run", "remove", "session_ids", '{"k": [1]}')
    check("remove matches an object value", state()["run"]["session_ids"] == ["s1", "s2"])
    rec("run", "remove", "types", "1")
    check("remove 1 skips true", state()["run"]["types"] == [True, 1.0, "1"])
    rec("run", "remove", "types", "true")
    check("remove true skips numbers", state()["run"]["types"] == [1.0, "1"])
    refused("remove two finds no value of any type", "run", "remove", "types", '"2"')
    refused("remove an absent value", "run", "remove", "session_ids", '"zz"')
    refused("remove from an object", "run", "remove", "results", "1")
    refused("remove from a missing field", "run", "remove", "nope", "1")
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
    rec("run", "set", "gone", "null")
    no_match("set --if through a null level", "run", "set", "x", "1", "--if", 'gone.at="t1"')
    result = rec("run", "set", "flag", "true", "--if", "gone=null")
    check("set --if matches a null value", result.returncode == 0 and state()["run"]["flag"] is True)
    result = rec("run", "append", "parks", '{"at": "t1"}', "--if", 'park.at="t1"')
    check("append --if writes when the field matches", result.returncode == 0
          and state()["run"]["parks"] == [{"at": "t1"}])
    no_match("append --if with another value", "run", "append", "parks", '{"at": "t1"}', "--if", 'park.at="t9"')
    refused("--if with no =", "run", "set", "x", "1", "--if", "park.at")
    refused("--if with bad JSON", "run", "set", "x", "1", "--if", "park.at=bare words")
    refused("--if with no value", "run", "set", "x", "1", "--if")
    refused("--if on run delete", "run", "delete", "flag", "--if", "gone=null")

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
        list(pool.map(lambda n: rec("run", "append", "many", str(n)), range(16)))
    check("parallel appends lose none", sorted(state()["run"]["many"]) == list(range(16)))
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
    rec("deliverable", "add", '{"id": "d1", "state": "in-progress"}')
    refused("arm-review on a goal run", "arm-review", "--head", "abc")
    refused("deliver --review-head on a goal run", "deliver", "d1", "pr-opened", "--review-head", "abc")
    refused("deliver --no-review on a goal run", "deliver", "d1", "pr-opened", "--no-review", "accepted-round")
    refused("integrate --review-head on a goal run", "integrate", "ps", "--review-head", "abc")
    check("deliver with no review flag writes no review_pending",
          rec("deliver", "d1", "pr-opened", "--pr-url", "u").returncode == 0
          and "review_pending" not in state()["run"] and "unreviewed_heads" not in state()["run"]
          and state()["run"]["run_state"] == "delivered"
          and state()["deliverables"][0]["state"] == "pr-opened")
    # An older caller still passes the old value, and `deliver` writes it as given.
    check("deliver still accepts draft-pr-opened from an older caller",
          rec("deliver", "d1", "draft-pr-opened", "--pr-url", "u").returncode == 0
          and state()["deliverables"][0]["state"] == "draft-pr-opened")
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
          rec("deliver", "d1", "under-review", "--review-head", "ghi").returncode == 0
          and state()["run"]["review_pending"]["head"] == "ghi")
    refused("arm-review --past-cap", "arm-review", "--head", "x", "--past-cap")
    refused("deliver --no-review on a review run", "deliver", "d1", "under-review", "--review-head", "x",
            "--no-review", "accepted-round")

    # The go-ahead gate is off by default on a goal run (#207): a round opened
    # with no --gated takes its reply at once. A gated round waits for its go-ahead.
    rec("run", "set", "kind", '"goal"')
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
finally:
    shutil.rmtree(T, ignore_errors=True)

print(f"{passed} of {total} checks passed")
sys.exit(0 if passed == total else 1)
