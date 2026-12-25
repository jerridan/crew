#!/usr/bin/env python3
"""Seeded test of spend.py: the sessions it prices, the role of each
transcript, the Codex line and the two result counts of `--results`.

usage: python3 skills/project-lead/scripts/test-spend.py

It builds a temporary HOME with stub transcripts under
`.claude/projects/`, a machine file under `.claude/crew/`, and records whose
`run` names those sessions. A stub `gh` on PATH answers each `gh api` path
from a fixture and logs each call. It runs `spend.py <record> <checkout>
--write` and checks `state.json`. The last line is `N of M checks passed`.
The exit code is 0 only when N equals M.
"""

import contextlib
import fcntl
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "spend.py")
PY = sys.executable

T = tempfile.mkdtemp(prefix="crew-spend-test-")
passed = 0
total = 0

LEAD = "11111111-1111-4111-8111-111111111111"
WAITER_NOW = "22222222-2222-4222-8222-222222222222"
WAITER_OLD = "33333333-3333-4333-8333-333333333333"
WAITER_TWICE = "44444444-4444-4444-8444-444444444444"
FOREIGN = "55555555-5555-4555-8555-555555555555"
REVIEW = "66666666-6666-4666-8666-666666666666"
TEAM_IC = "77777777-7777-4777-8777-777777777777"
TEAM_SCOUT = "88888888-8888-4888-8888-888888888888"
WIN1 = "99999999-9999-4999-8999-999999999999"
WIN2 = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
CODEX_LEAD = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
RES_LEAD = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
PRICE_LEAD = "e1e1e1e1-e1e1-41e1-81e1-e1e1e1e1e1e1"
PLAN_LEAD = "f0f0f0f0-f0f0-40f0-80f0-f0f0f0f0f0f0"
PLAN_MATE = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"
SL_LEAD = "d1d1d1d1-d1d1-41d1-81d1-d1d1d1d1d1d1"
SL_WA = "d2d2d2d2-d2d2-42d2-82d2-d2d2d2d2d2d2"
SL_WB = "d3d3d3d3-d3d3-43d3-83d3-d3d3d3d3d3d3"

HOME = os.path.join(T, "home")
PROJ = os.path.join(HOME, ".claude", "projects", "-x-checkout")
BIN = os.path.join(T, "bin")
FIXTURE = os.path.join(T, "gh-fixture.json")
GH_LOG = os.path.join(T, "gh.log")


def check(label, ok):
    global passed, total
    total += 1
    if ok:
        passed += 1
        print("ok   " + label)
    else:
        print("FAIL " + label)


def write_lines(path, entries):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        for entry in entries:
            f.write(json.dumps(entry) + "\n")


def message(model, output, msg_id, **extra):
    return dict({"type": "assistant", "uuid": msg_id,
                 "message": {"id": msg_id, "model": model,
                             "usage": {"input_tokens": 1, "output_tokens": output, "cache_read_input_tokens": 0}}},
                **extra)


def transcript(sid, model, output, msg_id, **extra):
    write_lines(os.path.join(PROJ, sid + ".jsonl"), [message(model, output, msg_id, **extra)])


def subagent(sid, name, model, output, meta):
    path = os.path.join(PROJ, sid, "subagents", "agent-%s.jsonl" % name)
    write_lines(path, [message(model, output, "m-sub-" + name)])
    if meta is not None:
        with open(path[:-len(".jsonl")] + ".meta.json", "w") as f:
            json.dump(meta, f)


def load_spend():
    spec = importlib.util.spec_from_file_location("spend", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def request(model, msg_id, inp, w5, w1h, read, output):
    usage = {"input_tokens": inp, "output_tokens": output, "cache_read_input_tokens": read,
             "cache_creation_input_tokens": w5 + w1h,
             "cache_creation": {"ephemeral_5m_input_tokens": w5, "ephemeral_1h_input_tokens": w1h}}
    return {"type": "assistant", "uuid": msg_id, "message": {"id": msg_id, "model": model, "usage": usage}}


def unrounded(module, name, requests):
    """The dollars of the requests in one transcript, before any rounding, over all rows."""
    path = os.path.join(T, "price", name + ".jsonl")
    write_lines(path, requests)
    return sum(t["usd"] for t in module.price_files([path]).values())


def waiter(sid):
    return {"name": "pl-1", "session_id": sid, "tab": "tmux:%9", "terminal": "tmux", "tab_group": "g",
            "model": "sonnet", "started_at": "2026-11-25T10:00:01Z"}


def park(sid, **extra):
    return dict({"reason": "usage", "by": "usage", "at": "2026-11-25T10:00:00Z", "until": None, "next": "go on",
                 "from_session": LEAD, "prompt": "/x/prompt-1.md", "waiter": waiter(sid) if sid else None}, **extra)


def record(name, run, deliverables=None):
    d = os.path.join(T, name)
    os.makedirs(d)
    state = {"goal_slug": name, "run": dict({"created_at": "2026-11-25T09:00:00Z"}, **run),
             "deliverables": deliverables or [], "packages": []}
    with open(os.path.join(d, "state.json"), "w") as f:
        json.dump(state, f)
    return d


def read_state(d):
    with open(os.path.join(d, "state.json")) as f:
        return json.load(f)


def machine_file(text):
    d = os.path.join(HOME, ".claude", "crew")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, "config.md")
    if text is None:
        if os.path.exists(path):
            os.remove(path)
    else:
        with open(path, "w") as f:
            f.write(text)


def gh_calls():
    if not os.path.exists(GH_LOG):
        return []
    with open(GH_LOG) as f:
        return [json.loads(line) for line in f if line.strip()]


def spend(d, *flags, checkout="/x/checkout"):
    env = dict(os.environ, HOME=HOME, PATH=BIN + os.pathsep + os.environ.get("PATH", ""),
               GH_FIXTURE=FIXTURE, GH_LOG=GH_LOG)
    env.pop("CLAUDE_CONFIG_DIR", None)
    return subprocess.run([PY, SCRIPT, d, checkout, *flags], env=env, capture_output=True, text=True)


GH_STUB = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
with open(os.environ["GH_LOG"], "a") as f:
    f.write(json.dumps(args) + "\n")
path = next((a for a in args[1:] if not a.startswith("-")), None)
with open(os.environ["GH_FIXTURE"]) as f:
    fixture = json.load(f)
if path not in fixture:
    sys.stderr.write("HTTP 404: Not Found (%s)\n" % path)
    sys.exit(1)
answer = fixture[path]
if isinstance(answer, dict) and "__fail__" in answer:
    sys.stderr.write(answer["__fail__"] + "\n")
    sys.exit(1)
print(json.dumps([answer] if "--slurp" in args else answer))
'''

# --- transcripts -----------------------------------------------------------
transcript(LEAD, "claude-opus-4", 100, "m-lead")
subagent(LEAD, "ic1", "claude-sonnet-4", 20, {"name": "ic-p1-r1", "customAgentType": "crew:ic"})
subagent(LEAD, "ic2", "claude-sonnet-4", 21, {"name": "builder", "agentType": "crew:ic-instructions"})
subagent(LEAD, "ic3", "claude-sonnet-4", 22, {"name": "ic-p2-r1", "agentType": "ic-p2-r1"})
subagent(LEAD, "scout", "claude-haiku-4", 30, {"name": "scout-1", "customAgentType": "crew:scout"})
subagent(LEAD, "nometa", "claude-haiku-4", 31, None)
team = "session-" + LEAD[:8]
transcript(TEAM_IC, "claude-sonnet-4", 40, "m-team-ic", teamName=team, agentName="ic-p3-r1")
subagent(TEAM_IC, "lookup", "claude-haiku-4", 41, {"name": "lookup-1", "agentType": "Explore"})
transcript(TEAM_SCOUT, "claude-haiku-4", 50, "m-team-scout", teamName=team, agentName="scout-2")
transcript(REVIEW, "claude-opus-4", 60, "m-review")
subagent(REVIEW, "rsub", "claude-haiku-4", 61, {"name": "ic-x", "customAgentType": "crew:ic"})
transcript(WAITER_NOW, "claude-sonnet-4", 10, "m-now")
transcript(WAITER_OLD, "claude-haiku-4", 1, "m-old")
transcript(WAITER_TWICE, "claude-haiku-4", 1000, "m-twice")
transcript(FOREIGN, "claude-haiku-4", 5, "m-foreign")
transcript(WIN1, "claude-sonnet-4", 70, "m-win1")
transcript(WIN2, "claude-sonnet-4", 71, "m-win2")
subagent(WIN2, "wic", "claude-haiku-4", 72, {"name": "ic-p9-r1", "customAgentType": "crew:ic"})
transcript(CODEX_LEAD, "claude-opus-4", 3, "m-codex")
transcript(RES_LEAD, "claude-opus-4", 4, "m-res")
transcript(PLAN_LEAD, "claude-opus-4", 1000, "m-plan-lead")
subagent(PLAN_LEAD, "pp1", "claude-sonnet-4", 2, {"customAgentType": "crew:plan-phase"})
subagent(PLAN_LEAD, "pp2", "claude-sonnet-4", 4, {"name": "plan-phase-r1", "agentType": "general-purpose"})
subagent(PLAN_LEAD, "pp3", "claude-sonnet-4", 8, {"name": "plan-phase-r2", "spawnedAgentType": "general-purpose"})
subagent(PLAN_LEAD, "pplook", "claude-haiku-4", 16, {"agentType": "crew:scout", "spawnDepth": 1})
transcript(PLAN_MATE, "claude-sonnet-4", 32, "m-plan-mate", teamName="session-" + PLAN_LEAD[:8],
           agentName="plan-phase-r1")
subagent(PLAN_MATE, "mlook", "claude-haiku-4", 64, {"agentType": "crew:scout", "spawnDepth": 1})

os.makedirs(BIN)
with open(os.path.join(BIN, "gh"), "w") as f:
    f.write(GH_STUB)
os.chmod(os.path.join(BIN, "gh"), 0o755)

# --- gh fixture for --results ----------------------------------------------
HUMAN = {"login": "alice", "type": "User"}
BOT = {"login": "ci-bot", "type": "Bot"}
MARK = "Fixed.\n<!-- pr-review: pr-1 c9 -->"


def commit(sha, date):
    return {"sha": sha, "commit": {"committer": {"date": date}}}


PR1_COMMITS = [commit("c1", "2026-11-30T09:10:00Z"), commit("c2", "2026-11-30T09:50:00Z"),
               commit("c3", "2026-11-30T10:30:00Z"), commit("c4", "2026-11-30T09:30:00Z"),
               commit("c5", "2026-11-30T11:40:00Z")]
fixture = {
    "repos/o/r/pulls/1": {"state": "closed", "merged_at": "2026-11-30T12:00:00Z", "draft": False,
                          "created_at": "2026-11-30T09:00:00Z",
                          "head": {"ref": "feat/one", "sha": "c5", "repo": {"full_name": "o/r"}}},
    "repos/o/r/issues/1/timeline": [{"event": "committed", "sha": "c1"},
                                    {"event": "ready_for_review", "created_at": "2026-11-30T10:00:00Z"},
                                    {"event": "ready_for_review", "created_at": "2026-11-30T11:30:00Z"}],
    "repos/o/r/pulls/1/comments": [{"user": HUMAN, "body": "a"}, {"user": HUMAN, "body": "b"},
                                   {"user": BOT, "body": "lint"}, {"user": HUMAN, "body": MARK}],
    "repos/o/r/pulls/1/reviews": [{"user": HUMAN, "body": "Please change x.", "state": "COMMENTED"},
                                  {"user": HUMAN, "body": "", "state": "APPROVED"},
                                  {"user": {"login": "claude[bot]", "type": "User"}, "body": "Looks fine.",
                                   "state": "COMMENTED"}],
    "repos/o/r/issues/1/comments": [{"user": HUMAN, "body": "ship it?"}, {"user": HUMAN, "body": MARK}],
    "repos/o/r/pulls/1/commits": PR1_COMMITS,
    "repos/o/r/activity?ref=feat%2Fone&per_page=100": [
        {"timestamp": "2026-11-30T11:41:00Z", "activity_type": "force_push", "before": "c3x", "after": "c5"},
        {"timestamp": "2026-11-30T10:31:00Z", "activity_type": "push", "before": "c2", "after": "c3x"},
        {"timestamp": "2026-11-30T09:55:00Z", "activity_type": "push", "before": "c1", "after": "c2"},
        {"timestamp": "2026-11-30T09:00:00Z", "activity_type": "branch_creation", "before": "0", "after": "c1"}],
    "repos/o/r/compare/c2...c5": {"commits": [{"sha": "m1"}, {"sha": "c3"}, {"sha": "c4"}, {"sha": "c5"}]},
    # PR 2 opened ready, and its activity read fails: the committer dates count.
    "repos/o/r/pulls/2": {"state": "open", "merged_at": None, "draft": False, "created_at": "2026-11-30T08:00:00Z",
                          "head": {"ref": "two", "sha": "d2", "repo": {"full_name": "o/r"}}},
    "repos/o/r/issues/2/timeline": [],
    "repos/o/r/pulls/2/comments": [],
    "repos/o/r/pulls/2/reviews": [],
    "repos/o/r/issues/2/comments": [],
    "repos/o/r/pulls/2/commits": [commit("d1", "2026-11-30T07:00:00Z"), commit("d2", "2026-11-30T09:00:00Z")],
    "repos/o/r/activity?ref=two&per_page=100": {"__fail__": "HTTP 403: activity is off"},
    # PR 3 never left draft.
    "repos/o/r/pulls/3": {"state": "closed", "merged_at": None, "draft": True, "created_at": "2026-11-30T08:00:00Z",
                          "head": {"ref": "three", "sha": "e1", "repo": {"full_name": "o/r"}}},
    "repos/o/r/issues/3/timeline": [],
    "repos/o/r/pulls/3/comments": [],
    "repos/o/r/pulls/3/reviews": [],
    "repos/o/r/issues/3/comments": [{"user": HUMAN, "body": "closing"}],
    "repos/o/r/pulls/3/commits": [commit("e1", "2026-11-30T09:00:00Z")],
    # PR 9 fails at its first read.
    "repos/o/r/pulls/9": {"__fail__": "HTTP 502: Bad Gateway"},
}
# PR 4: the activity API answers, but its first entry is after ready, so it
# says nothing of the head at ready time: the committer dates count.
# PR 5: activity at ready time and no push after it: 0 commits by push.
for n, activity in ((4, [{"timestamp": "2026-11-30T10:30:00Z", "activity_type": "push", "before": "f1", "after": "f2"}]),
                    (5, [{"timestamp": "2026-11-30T09:00:00Z", "activity_type": "branch_creation", "before": "0",
                          "after": "f1"}])):
    fixture.update({
        "repos/o/r/pulls/%d" % n: {"state": "open", "merged_at": None, "draft": False,
                                   "created_at": "2026-11-30T08:00:00Z",
                                   "head": {"ref": "b%d" % n, "sha": "f2", "repo": {"full_name": "o/r"}}},
        "repos/o/r/issues/%d/timeline" % n: [{"event": "ready_for_review", "created_at": "2026-11-30T10:00:00Z"}],
        "repos/o/r/pulls/%d/comments" % n: [],
        "repos/o/r/pulls/%d/reviews" % n: [],
        "repos/o/r/issues/%d/comments" % n: [],
        "repos/o/r/pulls/%d/commits" % n: [commit("f1", "2026-11-30T09:00:00Z"), commit("f2", "2026-11-30T10:20:00Z")],
        "repos/o/r/activity?ref=b%d&per_page=100" % n: activity,
    })
with open(FIXTURE, "w") as f:
    json.dump(fixture, f)


def pr(n):
    return "https://github.com/o/r/pull/%d" % n


def deliverable(i, url):
    return {"id": "d%d" % i, "state": "pr-opened", "pr_url": url}


try:
    # --- roles, window sessions, by_session ----------------------------------
    main_rec = record("main", {
        "session_ids": [LEAD, WAITER_TWICE],
        "review_session_ids": [REVIEW],
        "park": park(WAITER_NOW),
        "parks": [park(WAITER_OLD, woke={"at": "2026-11-25T11:00:00Z", "by": None, "session_id": WAITER_OLD}),
                  park(WAITER_TWICE, woke={"at": "2026-11-25T12:00:00Z", "by": None, "session_id": WAITER_TWICE}),
                  park(None, failed={"step": "window", "at": "2026-11-25T13:00:00Z", "error": "x"})],
        "window": {"session": {"name": "w-2", "session_id": WIN1},
                   "sessions": [{"name": "w-1", "session_id": WIN2}, {"name": "w-0", "session_id": LEAD},
                                {"name": "w-c", "session_id": None}]},
        "other": "kept"})
    r = spend(main_rec, "--write")
    check("spend.py exits 0", r.returncode == 0)
    spent = read_state(main_rec)["run"].get("spend", {}).get("transcript") or {}
    by = spent.get("by_model") or {}
    roles = spent.get("by_role") or {}
    out = {role: row.get("output") for role, row in roles.items()}
    check("the run's own sessions are priced: 17 transcript files, the window sessions included",
          "priced from this run's own 17 transcript file(s)" in r.stdout)
    check("the lead session is priced", (by.get("opus") or {}).get("output") == 160)
    check("the waiter of run.park is priced", out.get("waiter") == 11)
    check("an IC is found by customAgentType, agentType and an ic- name, in-process, split-pane and under a window",
          out.get("ic") == 20 + 21 + 22 + 40 + 41 + 72)
    check("a scout, a subagent with no meta file and a split-pane scout are other subagents",
          out.get("other_subagent") == 30 + 31 + 50)
    check("a review session and its whole subtree are reviewer", out.get("reviewer") == 121)
    check("the window sessions are priced as window", out.get("window") == 141)
    check("the project lead holds its sessions, a waiter id in session_ids included",
          out.get("project_lead") == 1100)
    check("no foreign session is priced", sum(v for v in out.values()) == 1100 + 216 + 111 + 121 + 141 + 11)
    usd_roles = sum(row["usd"] for row in roles.values())
    check("the role dollars sum to the total", abs(usd_roles - spent.get("usd_list_price", -1)) < 0.011 * len(roles))
    sessions = spent.get("by_session") or {}
    check("by_session has one key per root session",
          sorted(sessions) == sorted([LEAD, WAITER_TWICE, REVIEW, WAITER_NOW, WAITER_OLD, WIN1, WIN2]))
    check("by_session names each root's role",
          sessions.get(LEAD, {}).get("role") == "project_lead" and sessions.get(WIN1, {}).get("role") == "window")
    check("the split-pane teammates count in their lead's session",
          abs(sessions.get(LEAD, {}).get("by_role", {}).get("ic", 0) - roles["ic"]["usd"]
              + sessions.get(WIN2, {}).get("by_role", {}).get("ic", 0)) < 0.02)
    check("the role table prints", "project lead" in r.stdout and "share" in r.stdout)
    check("a write keeps the other run keys", read_state(main_rec)["run"].get("other") == "kept")

    # --- the checkout fallback has no roles ----------------------------------
    fb = record("fallback", {"session_ids": ["dddddddd-dddd-4ddd-8ddd-dddddddddddd"]})
    r = spend(fb, "--write")
    spent = read_state(fb)["run"]["spend"]["transcript"]
    check("the checkout fallback exits 0", r.returncode == 0)
    check("the checkout fallback writes no by_role and no by_session",
          "by_role" not in spent and "by_session" not in spent)

    # --- Codex ---------------------------------------------------------------
    codex_run = {"session_ids": [CODEX_LEAD],
                 "plan_review": {"outcome": "ran", "tokens": 1000000},
                 "steps_substituted": [
                     {"step": "goal-check", "replacement": "use Codex for the goal check", "usage": {"tokens": 500000}},
                     {"step": "spec-critic", "replacement": "my own script", "usage": {"tokens": 7}},
                     {"step": "goal-check", "replacement": "CODEX again", "usage": {"tokens": 9, "usd": 1.5}},
                     {"step": "goal-check", "replacement": "codex, no usage", "usage": None}]}
    machine_file("# Machine\n\n## Codex price\n\n$2.00\n\n## Concurrency\n\n3\n")
    cx = record("codex", codex_run)
    r = spend(cx, "--write")
    run = read_state(cx)["run"]
    codex = run["spend"].get("codex") or {}
    check("Codex tokens are the plan review and the Codex replacements with no usd",
          codex.get("tokens") == 1500000 and codex.get("sources") == {"plan_review": 1000000, "substituted": 500000,
                                                               "skeptical_review": 0})
    check("a Codex price gives dollars", codex.get("usd_per_million") == 2.0 and codex.get("usd") == 3.0)
    check("the Codex line prints apart from the Claude total",
          "codex: 1500000 tokens, $3.00 at $2.00 per million" in r.stdout)
    check("the Codex cost is not in usd_list_price",
          run["spend"]["transcript"]["usd_list_price"] == round(sum(
              row["usd"] for row in run["spend"]["transcript"]["by_model"].values()), 2))
    # The Codex reviewer of a review run's skeptical rounds (#213): the
    # tokens of every attempt of each round, whatever runner the round ends on.
    skeptical_run = {"session_ids": [CODEX_LEAD], "kind": "review",
                     "review_reviewers": {
                         "1": {"runner": "codex", "model": "m", "effort": "medium", "source": "default",
                               "codex_tokens": 300000},
                         "2": {"runner": "claude", "model": "opus", "effort": "high", "source": "principal",
                               "codex_tokens": 200000},
                         "3": {"runner": "codex", "model": "m", "effort": "medium", "source": "default"},
                         "4": "unreadable"}}
    sk = record("codex-skeptical", skeptical_run)
    r = spend(sk, "--write")
    codex = read_state(sk)["run"]["spend"].get("codex") or {}
    check("Codex tokens of the skeptical rounds count under skeptical_review",
          codex.get("tokens") == 500000
          and codex.get("sources") == {"plan_review": 0, "substituted": 0, "skeptical_review": 500000})
    check("the skeptical Codex tokens are priced", codex.get("usd") == 1.0)
    machine_file(None)
    r = spend(cx, "--write")
    codex = read_state(cx)["run"]["spend"]["codex"]
    check("with no price the tokens stay and the cost is not measured",
          codex.get("tokens") == 1500000 and codex.get("usd") is None and codex.get("usd_per_million") is None
          and "no Codex price" in (codex.get("unmeasured") or ""))
    check("the no-price line says the cost is not measured",
          "codex: 1500000 tokens, cost not measured" in r.stdout)
    machine_file("## Codex price\n\ntwo dollars\n")
    r = spend(cx, "--write")
    codex = read_state(cx)["run"]["spend"]["codex"]
    check("a price that is not a number is not measured, with its reason",
          codex.get("usd") is None and "not a number" in (codex.get("unmeasured") or "") and "not a number" in r.stdout)
    machine_file("## Codex price\n\n2.5 USD per million tokens\n")
    r = spend(main_rec, "--write")
    codex = read_state(main_rec)["run"]["spend"]["codex"]
    check("a record with no Codex tokens prints so", "codex: no tokens in this record" in r.stdout
          and codex.get("tokens") == 0 and codex.get("usd") == 0.0)

    # --- results ---------------------------------------------------------------
    res = record("results", {"session_ids": [RES_LEAD]},
                 [deliverable(1, pr(1)), deliverable(2, pr(2)), deliverable(3, pr(3)), deliverable(4, None)])
    r = spend(res, "--write")
    check("--write with no --results calls no gh", r.returncode == 0 and gh_calls() == [])
    r = spend(res, "--write", "--results")
    check("--results exits 0", r.returncode == 0)
    dls = read_state(res)["deliverables"]
    one = dls[0].get("results") or {}
    check("person comments: two inline, one review with a body, one conversation; no bot, no crew reply",
          one.get("review_comments") == {"total": 4, "inline": 2, "reviews": 1, "conversation": 1})
    check("ready_at is the first ready_for_review event", one.get("ready_at") == "2026-11-30T10:00:00Z")
    check("push evidence counts the PR commits pushed after ready",
          one.get("commits_after_ready") == 3 and one.get("commits_after_ready_method") == "push")
    check("the pushes after ready are counted, the force push apart",
          one.get("pushes_after_ready") == 2 and one.get("force_pushes_after_ready") == 1)
    check("the PR state is merged", one.get("pr_state") == "merged" and one.get("pr_url") == pr(1))
    two = dls[1].get("results") or {}
    check("a PR opened ready is ready at its creation", two.get("ready_at") == "2026-11-30T08:00:00Z")
    check("with no push evidence the committer dates count, and say so",
          two.get("commits_after_ready") == 1 and two.get("commits_after_ready_method") == "committer_date"
          and two.get("pushes_after_ready") is None)
    three = dls[2].get("results") or {}
    check("a PR that never left draft has no ready time and no commit count",
          three.get("ready_at") is None and three.get("commits_after_ready") is None
          and three.get("commits_after_ready_method") is None and three.get("review_comments", {}).get("total") == 1)
    check("a deliverable with no pr_url gets no results", "results" not in dls[3])
    check("each list read is paginated", all("--paginate" in c for c in gh_calls() if c[1].endswith(("/comments", "/reviews", "/commits", "/timeline"))))

    edges = record("results-edges", {"session_ids": [RES_LEAD]}, [deliverable(4, pr(4)), deliverable(5, pr(5))])
    r = spend(edges, "--write", "--results")
    dls = read_state(edges)["deliverables"]
    four, five = dls[0].get("results") or {}, dls[1].get("results") or {}
    check("no activity at or before ready falls back to the committer dates",
          r.returncode == 0 and four.get("commits_after_ready_method") == "committer_date"
          and four.get("commits_after_ready") == 1 and four.get("pushes_after_ready") is None)
    check("activity at ready and no push after it gives 0 by push",
          five.get("commits_after_ready_method") == "push" and five.get("commits_after_ready") == 0
          and five.get("pushes_after_ready") == 0 and five.get("force_pushes_after_ready") == 0)
    check("no push after ready reads no compare", not [c for c in gh_calls() if "/compare/" in c[1] and "f1" in c[1]])

    bad = record("results-bad", {"session_ids": [RES_LEAD]}, [deliverable(1, pr(9)), deliverable(2, pr(2))])
    r = spend(bad, "--write", "--results")
    state = read_state(bad)
    check("a failed PR read exits 1 and prints FAIL results",
          r.returncode == 1 and ("FAIL results: " + pr(9)) in r.stdout + r.stderr)
    check("the failed PR gets no results, the other PR does",
          "results" not in state["deliverables"][0] and "results" in state["deliverables"][1])
    check("the price is still written after a failed read", "transcript" in state["run"].get("spend", {}))

    open(GH_LOG, "w").close()
    rv = record("review-run", {"session_ids": [RES_LEAD], "kind": "review"}, [deliverable(1, pr(1))])
    r = spend(rv, "--write", "--results")
    check("a review run reads no results", r.returncode == 0 and gh_calls() == []
          and "not read on a review run" in r.stdout and "results" not in read_state(rv)["deliverables"][0])

    # --- a goal split into slices: one goal, each shared session once --------
    transcript(SL_LEAD, "claude-haiku-4", 200000, "m-sl-lead")
    transcript(SL_WA, "claude-haiku-4", 400000, "m-sl-wa")
    transcript(SL_WB, "claude-haiku-4", 600000, "m-sl-wb")
    slices = [{"id": x, "record": "goal-s-" + x, "reason": "r", "stacks_on": None, "package": {"id": "p-" + x}}
              for x in ("a", "b", "c")]
    goal_rec = record("goal-s", {"session_ids": [SL_LEAD], "slices": slices})
    for x, w in (("a", SL_WA), ("b", SL_WB)):
        record("goal-s-" + x, {"session_ids": [SL_LEAD], "goal": "goal-s", "slice": x,
                               "window": {"sessions": [{"session_id": w}]}},
               [{"id": "d1", "state": "pr-opened", "pr_url": "https://github.com/o/r/pull/%s" % x}])
    r = spend(goal_rec, "--write")
    goal_lines = [x for x in r.stdout.splitlines() if x.startswith("goal:")]
    check("slices: spend.py on a goal record prints its slices, records and PRs",
          r.returncode == 0 and "goal: 3 slices, 2 slice records, 2 PRs" in goal_lines)
    check("slices: the goal cost counts the shared project lead session once, with the cost per PR",
          "goal: $6.00 with each shared session counted once, $3.00 per PR" in goal_lines)
    check("slices: a slice with no record yet gets its own line", "goal: slice c has no record yet" in goal_lines)
    stored = read_state(goal_rec)["run"]["spend"]["transcript"]
    check("slices: --write stores only the goal record's own sessions",
          abs(stored.get("usd_list_price", 0) - 1.0) < 0.01)
    r = spend(main_rec)
    check("slices: a record with no run.slices prints no goal line",
          r.returncode == 0 and not [x for x in r.stdout.splitlines() if x.startswith("goal:")])

    # --- the plan phase role ---------------------------------------------------
    pp = record("plan-phase", {"session_ids": [PLAN_LEAD]})
    r = spend(pp, "--write")
    pr_roles = {k: v.get("output") for k, v in (read_state(pp)["run"]["spend"]["transcript"].get("by_role") or {}).items()}
    check("plan phase: spend.py exits 0", r.returncode == 0)
    check("plan phase: a subagent named by meta, by name, and a split-pane teammate are plan_phase",
          pr_roles.get("plan_phase") == 2 + 4 + 8 + 32)
    check("plan phase: a lookup, nested or under the teammate, stays other_subagent",
          pr_roles.get("other_subagent") == 16 + 64)
    check("plan phase: the root stays project_lead", pr_roles.get("project_lead") == 1000)
    check("plan phase: no other role appears", set(pr_roles) == {"plan_phase", "other_subagent", "project_lead"})

    # --- the write waits for the record lock -----------------------------------
    lk = record("locked", {"session_ids": [RES_LEAD]})
    lock = open(os.path.join(lk, "state.json.lock"), "a")
    fcntl.flock(lock, fcntl.LOCK_EX)
    env = dict(os.environ, HOME=HOME, PATH=BIN + os.pathsep + os.environ.get("PATH", ""),
               GH_FIXTURE=FIXTURE, GH_LOG=GH_LOG)
    env.pop("CLAUDE_CONFIG_DIR", None)
    proc = subprocess.Popen([PY, SCRIPT, lk, "/x/checkout", "--write"], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(1.5)
    check("the write waits while another writer holds the lock", proc.poll() is None)
    state = read_state(lk)
    state["run"]["other"] = 1
    with open(os.path.join(lk, "state.json"), "w") as f:
        json.dump(state, f)
    fcntl.flock(lock, fcntl.LOCK_UN)
    lock.close()
    proc.wait(timeout=30)
    state = read_state(lk)
    check("a change made under the lock survives the write",
          state["run"].get("other") == 1 and "transcript" in state["run"].get("spend", {}))
    # --- the price of each model version ---------------------------------------
    sp = load_spend()

    def priced(label, requests, usd):
        check(label, abs(unrounded(sp, "p%d" % total, requests) - usd) < 1e-12)

    counts = (1000, 2000, 3000, 4000, 5000)
    for label, model, usd in (
            ("Opus 5.6", "claude-opus-5-6", 0.1388),
            ("Sonnet 5.6", "claude-sonnet-5-6", 0.0694),
            ("Sonnet 5.5", "claude-sonnet-5-5", 0.0694),
            ("Haiku 5.5, short prompt", "claude-haiku-5-5", 0.00349),
            ("Fable 5.2", "claude-fable-5-2", 0.2768)):
        priced("price: " + label, [request(model, "m-price", *counts)], usd)
    priced("price: Haiku 5.5, long prompt",
           [request("claude-haiku-5-5", "m-price", 100000, 2000, 3000, 4000, 5000)], 0.06695)
    priced("price: a Haiku 5.5 prompt of exactly 100,000 takes the lower price",
           [request("claude-haiku-5-5", "m-price", 40000, 10000, 20000, 30000, 5000)], 0.01205)
    priced("price: each part of the Haiku 5.5 prompt counts to the limit",
           [request("claude-haiku-5-5", "m-price", 60000, 1, 1, 39999, 5000)], 0.044501575)
    priced("price: the Haiku 5.5 limit holds for one request, not for a sum",
           [request("claude-haiku-5-5", "m-price-%d" % n, 30000, 10000, 10000, 10000, 5000) for n in (1, 2)],
           0.0177)
    for label, model, usd in (
            ("Opus 5.5", "claude-opus-5-5", 0.1388),
            ("Opus 5", "claude-opus-5", 0.1745),
            ("Sonnet 5", "claude-sonnet-5", 0.0698),
            ("Haiku 4.5", "claude-haiku-4-5-20251001", 0.0349),
            ("Fable 5.1", "claude-fable-5-1", 0.346)):
        priced("price: " + label + " keeps its price", [request(model, "m-price", *counts)], usd)

    write_lines(os.path.join(PROJ, PRICE_LEAD + ".jsonl"),
                [request("claude-haiku-5-5", "m-price-long", 200000, 2000, 3000, 4000, 50000)])
    write_lines(os.path.join(PROJ, PRICE_LEAD, "subagents", "agent-pic.jsonl"),
                [request("claude-haiku-5-5", "m-price-short", 50000, 2000, 3000, 4000, 50000)])
    with open(os.path.join(PROJ, PRICE_LEAD, "subagents", "agent-pic.meta.json"), "w") as f:
        json.dump({"name": "ic-p1-r1", "customAgentType": "crew:ic"}, f)
    pl = record("prices", {"session_ids": [PRICE_LEAD]})
    r = spend(pl, "--write")
    stored = read_state(pl)["run"]["spend"]["transcript"]
    total_usd = stored["usd_list_price"]
    row = stored["by_model"].get("haiku-5-5", {})
    check("price: both Haiku 5.5 prices are in one haiku-5-5 row",
          r.returncode == 0 and list(stored["by_model"]) == ["haiku-5-5"] and row.get("messages") == 2
          and abs(row.get("usd", 0) - 0.26) < 1e-9)
    check("price: the role dollars sum to the total",
          set(stored["by_role"]) == {"project_lead", "ic"}
          and abs(sum(v["usd"] for v in stored["by_role"].values()) - total_usd) <= 0.01)
    check("price: the session dollars sum to the total",
          abs(sum(v["usd"] for v in stored["by_session"].values()) - total_usd) <= 0.01)

    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        sp.report({"sonnet-5-5": {"messages": 1, "input": 1, "cache_write_5m": 1, "cache_write_1h": 1,
                                  "cache_read": 1, "output": 1, "usd": 1.0}})
    table = out.getvalue().splitlines()
    check("price: a 10-character row name keeps the table in line", len(table[0]) == len(table[1]))
except Exception as e:  # a crash counts as one failed check
    check("crashed: %r" % (e,), False)
finally:
    shutil.rmtree(T, ignore_errors=True)

print("%d of %d checks passed" % (passed, total))
sys.exit(0 if passed == total else 1)
