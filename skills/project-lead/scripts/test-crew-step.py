#!/usr/bin/env python3
"""Seeded test of crew-step.py.

usage: python3 skills/project-lead/scripts/test-crew-step.py

It builds temporary git repos, bare remotes and records in one temporary
directory. It copies crew-step.py into a fake plugin tree, beside a copy of
the real crew-record.py, a stub spend.py and a stub crew-orch.py. The stubs
log their arguments. A stub `gh` and a stub `git` wrapper sit first on PATH.
The stub `git` refuses a path that starts with a prefix in
$STUB_GIT_REFUSE, and runs the real git for every other call. HOME points
into the temporary directory, so nothing reads ~/.claude/crew.

The last line is `N of M checks passed`. The exit code is 0 only when N
equals M.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "crew-step.py")
REAL_RECORD = os.path.join(HERE, "crew-record.py")
BOUNDED = os.path.join(HERE, "bounded-run.py")
PY = sys.executable
REAL_GIT = shutil.which("git")

T = os.path.realpath(tempfile.mkdtemp(prefix="crew-step-test-"))
SLUG = "goal-abcd"
SESSION = "sess-test"
PR_URL = "https://github.com/o/r/pull/7"
NO_REMOTE = "launch check 3: no remote"
# The text an older record holds, from before the triggers were numbered again.
OLD_NO_REMOTE = "launch check 3 (trigger 6): no remote"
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


# --- environment -----------------------------------------------------------

HOME = os.path.join(T, "home")
BIN = os.path.join(T, "bin")
os.makedirs(HOME)
os.makedirs(BIN)
open(os.path.join(HOME, ".gitconfig"), "w").close()

ENV = {k: v for k, v in os.environ.items()
       if not k.startswith("GIT_") and k not in ("CREW_RECORD_ROOT", "CREW_ORCH", "CLAUDE_CODE_SESSION_ID")}
ENV.update({
    "HOME": HOME,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": os.path.join(HOME, ".gitconfig"),
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.com",
    "CLAUDE_CODE_SESSION_ID": SESSION,
    "STUB_REAL_GIT": REAL_GIT,
})
STEP_ENV = dict(ENV, PATH=BIN + os.pathsep + ENV.get("PATH", ""))


def write(path, text, mode="w"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, mode) as f:
        f.write(text)


def stub(path, body):
    write(path, "#!" + PY + "\n" + body)
    os.chmod(path, 0o755)


LOGGER = """import json, os, sys
log = os.path.join(os.environ["STUB_LOG"], "%s.log")
with open(log, "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\\n")
code = int(os.environ.get("%s", "0"))
if code:
    sys.stderr.write("%s stub failed\\n")
sys.stdout.write(os.environ.get("STUB_OUT_" + os.path.basename(log).split(".")[0].upper(), ""))
sys.exit(code)
"""

stub(os.path.join(BIN, "gh"), """import json, os, sys
with open(os.path.join(os.environ["STUB_LOG"], "gh.log"), "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\\n")
code = int(os.environ.get("STUB_GH_EXIT", "0"))
if code:
    sys.stderr.write("gh: stub error\\n")
    sys.exit(code)
if sys.argv[1:3] == ["stack", "--version"]:
    if os.environ.get("STUB_GH_NO_STACK"):
        sys.stderr.write('unknown command "stack" for "gh"\\n')
        sys.exit(1)
    print("gh stack version 0.3.0")
    sys.exit(0)
if sys.argv[1:3] in (["issue", "view"], ["issue", "close"]):
    # The state of issue <n> is the file issue-<n> in STUB_LOG, OPEN when absent.
    if os.environ.get("STUB_GH_ISSUE_EXIT"):
        sys.stderr.write("gh: issue stub error\\n")
        sys.exit(int(os.environ["STUB_GH_ISSUE_EXIT"]))
    path = os.path.join(os.environ["STUB_LOG"], "issue-" + sys.argv[3])
    if sys.argv[2] == "close":
        open(path, "w").write("CLOSED")
        print("Closed issue " + sys.argv[3])
    else:
        print(open(path).read().strip() if os.path.exists(path) else "OPEN")
    sys.exit(0)
if sys.argv[1:3] == ["pr", "list"]:
    open_url = os.environ.get("STUB_GH_OPEN")
    print(json.dumps([{"url": open_url}] if open_url else []))
    sys.exit(0)
print("Creating draft pull request")
print("%s")
""" % PR_URL)

stub(os.path.join(BIN, "git"), """import os, sys
real = os.environ["STUB_REAL_GIT"]
refuse = [p for p in os.environ.get("STUB_GIT_REFUSE", "").split(":") if p]
for a in sys.argv[1:]:
    if any(a.startswith(p) for p in refuse):
        sys.stderr.write("fatal: refused by stub: %s\\n" % a)
        sys.exit(128)
os.execv(real, [real] + sys.argv[1:])
""")

# The stub lsof. STUB_LSOF is a JSON list of [pid, command, cwd], one per listening
# process; absent, no process listens. It answers the table form, the -F form of
# the listeners, and `-a -d cwd -p <pids> -Fn`. Like lsof, it exits 1 when it finds nothing.
stub(os.path.join(BIN, "lsof"), """import json, os, sys
procs = json.loads(os.environ.get("STUB_LSOF", "[]"))
args = sys.argv[1:]
if "-d" in args:
    pids = args[args.index("-p") + 1].split(",")
    found = [p for p in procs if str(p[0]) in pids]
    for pid, cmd, cwd in found:
        print("p%s" % pid)
        print("fcwd")
        print("n%s" % cwd)
    sys.exit(0 if found else 1)
if not procs:
    sys.exit(1)
if any(a.startswith("-F") for a in args):
    for pid, cmd, cwd in procs:
        print("p%s" % pid)
        print("c%s" % cmd)
        print("f5")
        print("n*:3000")
    sys.exit(0)
print("COMMAND PID USER FD TYPE DEVICE SIZE/OFF NODE NAME")
for pid, cmd, cwd in procs:
    print("%s %s u 5u IPv4 0x0 0t0 TCP *:3000 (LISTEN)" % (cmd, pid))
""".replace("for pid, cmd, cwd in", "for pid, cmd, cwd, *_ in"))

# The stub ps answers `-o pid=,args= -p <pids>` from STUB_LSOF: the fourth field of an
# entry is its args, and the command is the args when it has none. Every other call
# goes to the real ps, so the ancestors of the close stay real.
REAL_PS = shutil.which("ps")
stub(os.path.join(BIN, "ps"), """import json, os, sys
args = sys.argv[1:]
if "-o" in args and "args=" in args[args.index("-o") + 1]:
    pids = args[args.index("-p") + 1].split(",")
    for entry in json.loads(os.environ.get("STUB_LSOF", "[]")):
        if str(entry[0]) in pids:
            print("%%s %%s" %% (entry[0], entry[3] if len(entry) > 3 else entry[1]))
    sys.exit(0)
os.execv(%r, [%r] + args)
""" % (REAL_PS, REAL_PS))


# The stub window-watch.py logs its arguments, prints STUB_WW_OUT, and exits STUB_WW_EXIT.
WW_STUB = """import json, os, sys
with open(os.path.join(os.environ["STUB_LOG"], "window-watch.log"), "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\\n")
code = int(os.environ.get("STUB_WW_EXIT", "0"))
if code:
    sys.stderr.write("window-watch stub failed\\n")
    sys.exit(code)
print(os.environ.get("STUB_WW_OUT", "started pid 4242"))
"""


def make_plugin(name, record_wrapper=False):
    """A fake plugin tree. Return the path of its crew-step.py copy."""
    root = os.path.join(T, name)
    scripts = os.path.join(root, "skills", "project-lead", "scripts")
    orch = os.path.join(root, "skills", "orchestrator", "scripts")
    os.makedirs(scripts)
    os.makedirs(orch)
    if os.path.isfile(SRC):
        shutil.copy(SRC, os.path.join(scripts, "crew-step.py"))
    if os.path.isfile(BOUNDED):
        shutil.copy(BOUNDED, os.path.join(scripts, "bounded-run.py"))
    if record_wrapper:
        shutil.copy(REAL_RECORD, os.path.join(scripts, "crew-record-real.py"))
        write(os.path.join(scripts, "crew-record.py"), """import os, subprocess, sys
fail = os.environ.get("STUB_RECORD_FAIL")
if fail and fail in " ".join(sys.argv[1:]):
    sys.stderr.write("stub record failure\\n")
    sys.exit(1)
here = os.path.dirname(os.path.abspath(__file__))
sys.exit(subprocess.call([sys.executable, os.path.join(here, "crew-record-real.py")] + sys.argv[1:]))
""")
    else:
        shutil.copy(REAL_RECORD, os.path.join(scripts, "crew-record.py"))
    write(os.path.join(scripts, "spend.py"), LOGGER % ("spend", "STUB_SPEND_EXIT", "spend"))
    write(os.path.join(orch, "crew-orch.py"), LOGGER % ("orch", "STUB_ORCH_EXIT", "crew-orch"))
    window = os.path.join(root, "skills", "delivered-window", "scripts")
    os.makedirs(window)
    write(os.path.join(window, "window-watch.py"), WW_STUB)
    return os.path.join(scripts, "crew-step.py")


S = make_plugin("plugin")
S_WRAP = make_plugin("plugin-wrap", record_wrapper=True)


# --- helpers ---------------------------------------------------------------

def g(cwd, *args):
    r = subprocess.run([REAL_GIT, "-C", cwd] + list(args), env=ENV,
                       capture_output=True, text=True)
    return r.stdout.strip()


def g_raw(cwd, *args):
    return subprocess.run([REAL_GIT, "-C", cwd] + list(args), env=ENV,
                          capture_output=True, text=True).stdout


def rec_call(rec, *args):
    r = subprocess.run([PY, REAL_RECORD, rec] + list(args), env=ENV,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("seed failed: crew-record.py %s: %s" % (" ".join(args), r.stderr))


def step(*args, script=S, log=None, **extra):
    env = dict(STEP_ENV, **extra)
    env["STUB_LOG"] = log or T
    r = subprocess.run([PY, script] + list(args), env=env, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def lines(out):
    return out.splitlines()


def has(out, prefix):
    return any(line.startswith(prefix) for line in lines(out))


def section(out, name):
    """The lines under `--- <name>`, up to the next marker."""
    body, inside = [], False
    for line in lines(out):
        if line in ["--- " + n for n in EVIDENCE]:
            inside = line == "--- " + name
            continue
        if inside:
            body.append(line)
    return body


EVIDENCE = ("log", "stat", "untracked", "criterion", "tests", "suite", "red", "pattern", "compactions",
            "deliverable branch", "listeners", "diff", "results")


def markers(out):
    """The evidence marker lines. A diff's own `--- a/<path>` lines are not markers."""
    return [line for line in lines(out) if line in ["--- " + n for n in EVIDENCE]]


def state(rec):
    with open(os.path.join(rec, "state.json")) as f:
        return json.load(f)


def raw(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return f.read()


def wt_json(rec):
    path = os.path.join(rec, "worktrees.json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def log_calls(d, name):
    path = os.path.join(d, name + ".log")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def creates(d):
    """The `gh pr create` calls the stub gh logged."""
    return [c for c in log_calls(d, "gh") if c[:2] == ["pr", "create"]]


def deliverable(rec, did="deliverable-1"):
    found = [x for x in state(rec).get("deliverables", []) if x.get("id") == did]
    return found[0] if len(found) == 1 else None


def package(rec, pid):
    return [x for x in state(rec).get("packages", []) if x.get("id") == pid][0]


def entries_of(rec, name):
    """The step log entries (`run.steps`) with this step name."""
    return [x for x in state(rec)["run"].get("steps") or [] if x.get("step") == name]


def one_entry(rec, name, detail):
    """True when the step log holds one entry of this name, with this detail and a clock stamp."""
    found = entries_of(rec, name)
    return (len(found) == 1 and found[0].get("detail") == detail and set(found[0]) == {"step", "at", "detail"}
            and bool(found[0].get("at")))


def make_repo(name, remote=True, ignore=True):
    d = os.path.join(T, name)
    repo = os.path.join(d, "repo")
    os.makedirs(repo)
    subprocess.run([REAL_GIT, "init", "-q", "-b", "main", repo], env=ENV, check=True)
    write(os.path.join(repo, "README"), "hello\n")
    if ignore:
        write(os.path.join(repo, ".gitignore"), ".claude/\n")
    g(repo, "add", "-A")
    g(repo, "commit", "-qm", "init")
    bare = None
    if remote:
        bare = os.path.join(d, "remote.git")
        subprocess.run([REAL_GIT, "init", "-q", "--bare", bare], env=ENV, check=True)
        g(repo, "remote", "add", "origin", bare)
        g(repo, "push", "-q", "-u", "origin", "main")
        g(repo, "remote", "set-head", "origin", "main")
    return d, repo, bare


def commit(repo, path, text, msg):
    write(os.path.join(repo, path), text)
    g(repo, "add", path)
    g(repo, "commit", "-qm", msg)
    return g(repo, "rev-parse", "HEAD")


def make_record(d, repo, checkout=None, packages=(), deliverables=(), run=None):
    rec = os.path.join(d, "record")
    rec_call(rec, "init", "the goal", SLUG, SESSION)
    rec_call(rec, "run", "set", "repo", json.dumps(repo))
    if checkout:
        rec_call(rec, "run", "set", "checkout", json.dumps(checkout))
    for key, value in (run or {}).items():
        rec_call(rec, "run", "set", key, json.dumps(value))
    for p in packages:
        rec_call(rec, "package", "add", json.dumps(p))
    for x in deliverables:
        rec_call(rec, "deliverable", "add", json.dumps(x))
    return rec


def worktree_paths(repo):
    return [line[len("worktree "):] for line in g(repo, "worktree", "list", "--porcelain").splitlines()
            if line.startswith("worktree ")]


def script_exists(script=S):
    return os.path.isfile(script)


DEL_BRANCH = "crew/%s/deliverable-1" % SLUG


# --- launch-check: R1, R2, R3 ----------------------------------------------

d, repo, _ = make_repo("l1")
rec = make_record(d, repo)
rc, out, _ = step("launch-check", rec)
st = state(rec)
check("R1 default base passes, exit 0", rc == 0 and ("ok base: " + rec) in lines(out))
check("R1 default remote passes", has(out, "ok remote:"))
check("R1 default leaves no probe in git worktree list", "probe" not in g(repo, "worktree", "list"))
check("R1 default writes run.worktree_base", st["run"].get("worktree_base") == rec)
check("R1 default writes no decisions.md entry", raw(os.path.join(rec, "decisions.md")) is None)
check("step log: launch-check writes its entry with the chosen base", one_entry(rec, "launch-check", rec))
check("R1 default prints one record line, for the one crew-record.py call",
      len([x for x in lines(out) if x.startswith("ok record:")]) == 1
      and has(out, "ok record: run set worktree_base") and not has(out, "ok record: decision"))
check("R2 default base prints no ask collect line", not has(out, "ask collect:"))
check("R3 default writes no escalation", not st["run"].get("escalations"))

check("gh-stack: launch-check prints the version of gh stack", "ok gh-stack: 0.3.0" in lines(out))
check("gh-stack: launch-check records the result in run.gh_stack, in its one record call",
      (st["run"].get("gh_stack") or {}).get("ok") is True and st["run"]["gh_stack"].get("detail") == "0.3.0"
      and has(out, "ok record: run set worktree_base, run set gh_stack, step launch-check"))

d, repo, _ = make_repo("l1b")
rec = make_record(d, repo)
rc, out, _ = step("launch-check", rec, STUB_GH_NO_STACK="1")
st = state(rec)
asks = [x for x in lines(out) if x.startswith("ask gh-stack:")]
check("gh-stack: no gh stack prints one ask gh-stack line that names the install command",
      len(asks) == 1 and "gh extension install github/gh-stack" in asks[0] and not has(out, "ok gh-stack:"))
check("gh-stack: no gh stack keeps exit 0, because checks 1 and 2 passed", rc == 0 and not has(out, "FAIL"))
check("gh-stack: no gh stack is recorded with ok false",
      (st["run"].get("gh_stack") or {}).get("ok") is False and one_entry(rec, "launch-check", rec))

d, repo, _ = make_repo("l2")
rec = make_record(d, repo)
fallback = os.path.join(repo, ".claude", "worktrees", "crew", SLUG)
rc, out, _ = step("launch-check", rec, STUB_GIT_REFUSE=os.path.join(rec, "worktrees"))
st = state(rec)
check("R1 refused default base falls back and passes", rc == 0 and ("ok base: " + fallback) in lines(out))
check("R1 fallback leaves no probe in git worktree list", "probe" not in g(repo, "worktree", "list"))
check("R1 fallback writes run.worktree_base", st["run"].get("worktree_base") == fallback)
check("R1 fallback writes no decisions.md entry", raw(os.path.join(rec, "decisions.md")) is None)
check("step log: a fallback launch-check writes its entry with the fallback base",
      one_entry(rec, "launch-check", fallback))
check("R2 fallback base prints the ask collect line", has(out, "ask collect:"))
check("R3 fallback writes no escalation", not st["run"].get("escalations"))

d, repo, _ = make_repo("l2b", ignore=False)
rec = make_record(d, repo)
rc, out, _ = step("launch-check", rec, STUB_GIT_REFUSE=os.path.join(rec, "worktrees"))
check("R1 a fallback base that check-ignore does not match fails", rc == 1 and has(out, "FAIL base:"))
check("R1 not-ignored fallback leaves no probe", "probe" not in g(repo, "worktree", "list"))

d, repo, _ = make_repo("l3")
rec = make_record(d, repo)
rc, out, _ = step("launch-check", rec,
                  STUB_GIT_REFUSE=os.path.join(rec, "worktrees") + ":" + os.path.join(repo, ".claude"))
st = state(rec)
check("R1 both bases refused: exit 1 and FAIL base", rc == 1 and has(out, "FAIL base:"))
check("R1 both refused still prints the remote result", has(out, "ok remote:"))
check("R1 both refused leaves no probe", "probe" not in g(repo, "worktree", "list"))
check("R1 both refused writes no worktree_base", "worktree_base" not in st["run"])
check("R3 both refused writes no escalation", not st["run"].get("escalations"))
check("step log: a failed launch check writes no entry", not entries_of(rec, "launch-check"))

d, repo, _ = make_repo("l4", remote=False)
rec = make_record(d, repo)
rc, out, _ = step("launch-check", rec)
st = state(rec)
check("R1 no remote: exit 1 and FAIL remote", rc == 1 and has(out, "FAIL remote:"))
check("R1 no remote still passes the base", has(out, "ok base:") and st["run"].get("worktree_base") == rec)
check("R3 no remote writes no escalation", not st["run"].get("escalations"))
check("step log: a launch check with no remote writes no entry", not entries_of(rec, "launch-check"))


# --- branch: R4, R5, R6, PR2 -----------------------------------------------

d, repo, _ = make_repo("b1")
rec = make_record(d, repo)
head = g(repo, "rev-parse", "HEAD")
rc, out, _ = step("branch", rec, "deliverable-1")
dl = deliverable(rec)
check("R4 free: exit 0 and the branch is checked out",
      rc == 0 and g(repo, "branch", "--show-current") == DEL_BRANCH)
check("R4 free: step lines held, exists, switch",
      has(out, "ok held:") and has(out, "ok exists:") and has(out, "ok switch:"))
check("R4 free: the deliverable entry holds id, branch, base, state, pr_url",
      dl is not None and dl.get("branch") == DEL_BRANCH and dl.get("base") == head
      and dl.get("state") == "pending" and "pr_url" in dl and dl["pr_url"] is None)
check("R4 free: checkout_branch is the branch before the switch", dl is not None and dl.get("checkout_branch") == "main")
check("R4 free: run.checkout is run.repo", state(rec)["run"].get("checkout") == repo)
check("step log: branch writes its entry with the deliverable id and the branch",
      one_entry(rec, "branch", "deliverable-1 " + DEL_BRANCH))
check("R12a the copy runs the real crew-record.py",
      raw(os.path.join(os.path.dirname(S), "crew-record.py")) == raw(REAL_RECORD) and dl is not None)
rc, out, _ = step("branch", rec, "deliverable-1")
check("PR2 a rerun prints already done and adds no second entry",
      rc == 0 and has(out, "ok switch: already done") and len(state(rec)["deliverables"]) == 1)

d, repo, _ = make_repo("b2")
rec = make_record(d, repo)
g(repo, "switch", "--detach", "-q", "HEAD")
rc, out, _ = step("branch", rec, "deliverable-1")
dl = deliverable(rec)
check("R4 detached start gives checkout_branch null",
      rc == 0 and dl is not None and "checkout_branch" in dl and dl["checkout_branch"] is None)

d, repo, _ = make_repo("b3")
rec = make_record(d, repo)
g(repo, "branch", DEL_BRANCH)
before = raw(os.path.join(rec, "state.json"))
rc, out, _ = step("branch", rec, "deliverable-1")
check("R4 an unrecorded existing branch is FAIL exists, exit 1", rc == 1 and has(out, "FAIL exists:"))
check("R4 FAIL exists writes nothing", raw(os.path.join(rec, "state.json")) == before
      and g(repo, "branch", "--show-current") == "main")
check("step log: a failed branch writes no entry", not entries_of(rec, "branch"))

d, repo, _ = make_repo("b3b")
rec = make_record(d, repo)
rc, out, _ = step("branch", rec, "deliverable-1", "--branch", "feature/x")
dl = deliverable(rec)
check("R4 --branch names the branch", rc == 0 and g(repo, "branch", "--show-current") == "feature/x"
      and dl is not None and dl.get("branch") == "feature/x")

d, repo, _ = make_repo("b4")
main_head = g(repo, "rev-parse", "HEAD")
g(repo, "switch", "-q", "-c", "crew/other-run-9999/deliverable-1")
other_head = commit(repo, "other.txt", "other\n", "other run")
rec = make_record(d, repo)
rc, out, _ = step("branch", rec, "deliverable-1")
wt = os.path.join(rec, "worktrees", "deliverable-1")
dl = deliverable(rec)
entries = wt_json(rec) or {}
check("R5 held: exit 0 and held is detected", rc == 0 and has(out, "ok held: held"))
check("R5 held: the shared checkout stays on the other run's branch",
      g(repo, "branch", "--show-current") == "crew/other-run-9999/deliverable-1")
check("R5 held: the worktree starts at origin/HEAD, not the other branch",
      os.path.isdir(wt) and g(wt, "rev-parse", "HEAD") == main_head and main_head != other_head)
check("R5 held: the worktree is on the deliverable branch", os.path.isdir(wt) and g(wt, "branch", "--show-current") == DEL_BRANCH)
check("R5 held: worktrees.json holds the entry keyed by the deliverable id",
      entries.get("deliverable-1") == {"worktree": wt, "branch": DEL_BRANCH,
                                       "session_ids": [SESSION], "orphaned": False})
check("R5 held: run.checkout is the worktree", state(rec)["run"].get("checkout") == wt)
check("step log: a held branch writes its entry", one_entry(rec, "branch", "deliverable-1 " + DEL_BRANCH))
check("R5 held: checkout_branch null, checkout_restored null, base the start point",
      dl is not None and dl.get("checkout_branch") is None and dl.get("checkout_restored") is None
      and dl.get("base") == main_head)

d, repo, _ = make_repo("b5", remote=False)
g(repo, "switch", "-q", "-c", "crew/other-run-9999/deliverable-1")
rec = make_record(d, repo)
before = raw(os.path.join(rec, "state.json"))
rc, out, _ = step("branch", rec, "deliverable-1")
check("R5 held, no remote, no --start-point: FAIL start-point, exit 1", rc == 1 and has(out, "FAIL start-point:"))
check("R5 FAIL start-point cuts nothing", len(worktree_paths(repo)) == 1)
check("R5 FAIL start-point writes nothing", raw(os.path.join(rec, "state.json")) == before
      and wt_json(rec) is None)
rc, out, _ = step("branch", rec, "deliverable-1", "--start-point", "main")
check("R5 a rerun with --start-point cuts the worktree",
      rc == 0 and os.path.isdir(os.path.join(rec, "worktrees", "deliverable-1")))

d, repo, _ = make_repo("b5b", remote=False)
rec = make_record(d, repo)
rc, out, _ = step("branch", rec, "deliverable-1", "--held", "--start-point", "main")
check("R5 --held holds a free checkout", rc == 0 and g(repo, "branch", "--show-current") == "main"
      and os.path.isdir(os.path.join(rec, "worktrees", "deliverable-1")))

PKGS = [
    {"id": "p1", "deliverable": "deliverable-1", "territory": "alpha", "state": "pending",
     "file_set": ["src/a.py"], "ic_name": None, "base": None},
    {"id": "p2", "deliverable": "deliverable-1", "territory": "beta", "state": "pending",
     "file_set": ["src/b.py"], "ic_name": None, "base": None},
]
TERR = ["--territory", "alpha=ic-alpha-r1", "--territory", "beta=ic-beta-r1"]

d, repo, _ = make_repo("b6")
rec = make_record(d, repo, packages=PKGS)
rc, out, _ = step("branch", rec, "deliverable-1", *TERR)
entries = wt_json(rec) or {}
wa, wb = os.path.join(rec, "worktrees", "alpha"), os.path.join(rec, "worktrees", "beta")
check("R6 two territories: exit 0 and two worktrees", rc == 0 and os.path.isdir(wa) and os.path.isdir(wb))
check("R6 two worktrees.json entries keyed by IC name",
      entries.get("ic-alpha-r1") == {"worktree": wa, "branch": "crew/%s/alpha" % SLUG,
                                     "session_ids": [SESSION], "orphaned": False}
      and entries.get("ic-beta-r1") == {"worktree": wb, "branch": "crew/%s/beta" % SLUG,
                                        "session_ids": [SESSION], "orphaned": False})
check("R6 ic_name on each package", package(rec, "p1").get("ic_name") == "ic-alpha-r1"
      and package(rec, "p2").get("ic_name") == "ic-beta-r1")
heads = {g(repo, "rev-parse", b) for b in (DEL_BRANCH, "crew/%s/alpha" % SLUG, "crew/%s/beta" % SLUG)}
check("R6 all branches share one head", len(heads) == 1)
check("R6 worktree step lines name the slugs", has(out, "ok worktree: alpha") and has(out, "ok worktree: beta"))
check("step log: with territories the entry rides in the call of the ic_name writes",
      one_entry(rec, "branch", "deliverable-1 " + DEL_BRANCH)
      and any(x.startswith("ok record:") and "p1 set ic_name" in x and "p2 set ic_name" in x and "step branch" in x
              for x in lines(out)))

d, repo, _ = make_repo("b6b")
rec = make_record(d, repo, packages=PKGS)
rc, out, _ = step("branch", rec, "deliverable-1", "--held", "--branch", "feature/y", *TERR)
entries = wt_json(rec) or {}
dwt = os.path.join(rec, "worktrees", "deliverable-1")
check("R6 held with territories keeps the deliverable entry",
      rc == 0 and "deliverable-1" in entries and "ic-alpha-r1" in entries and "ic-beta-r1" in entries)
check("R6 territories branch from the deliverable checkout's head",
      os.path.isdir(dwt) and g(os.path.join(rec, "worktrees", "alpha"), "rev-parse", "HEAD") == g(dwt, "rev-parse", "HEAD"))
check("R6 territory branches keep crew's names whatever --branch says",
      g(os.path.join(rec, "worktrees", "alpha"), "branch", "--show-current") == "crew/%s/alpha" % SLUG
      and g(dwt, "branch", "--show-current") == "feature/y")

d, repo, _ = make_repo("b7")
base = g(repo, "rev-parse", "HEAD")
g(repo, "switch", "-q", "-c", DEL_BRANCH)
dhead = commit(repo, "src/work.py", "work\n", "deliverable work")
rec = make_record(d, repo, checkout=repo, packages=PKGS, deliverables=[
    {"id": "deliverable-1", "branch": DEL_BRANCH, "base": base, "state": "pending",
     "pr_url": None, "checkout_branch": "main", "checkout_restored": None}])
rc, out, _ = step("branch", rec, "deliverable-1", *TERR)
check("PR2 rerun with territories: exit 0 and the deliverable branch is already done",
      rc == 0 and has(out, "ok switch: already done"))
check("PR2 rerun with territories: territories start at the deliverable head",
      g(os.path.join(rec, "worktrees", "alpha"), "rev-parse", "HEAD") == dhead)
dl = deliverable(rec)
check("PR2 rerun with territories keeps base and one entry, and the checkout stays on its branch",
      dl is not None and dl.get("base") == base and len(state(rec)["deliverables"]) == 1
      and g(repo, "branch", "--show-current") == DEL_BRANCH)

d, repo, _ = make_repo("b8")
head = g(repo, "rev-parse", "HEAD")
rec = make_record(d, repo)
rc, out, _ = step("branch", rec, "deliverable-1", script=S_WRAP, STUB_RECORD_FAIL="set checkout")
check("PR2 a crew-record.py failure prints FAIL record and exits 1",
      rc == 1 and has(out, "FAIL record:") and deliverable(rec) is not None)
rc, out, _ = step("branch", rec, "deliverable-1", script=S_WRAP)
dl = deliverable(rec)
check("PR2 the rerun after a record failure completes",
      rc == 0 and g(repo, "branch", "--show-current") == DEL_BRANCH
      and state(rec)["run"].get("checkout") == repo and len(state(rec)["deliverables"]) == 1
      and dl.get("base") == head)

d, repo, _ = make_repo("b9")
rec = make_record(d, repo, packages=PKGS)
rc, out, _ = step("branch", rec, "deliverable-1", *TERR, script=S_WRAP, STUB_RECORD_FAIL="p1 set ic_name")
check("PR2 an ic_name write failure after a worktree add exits 1",
      rc == 1 and os.path.isdir(os.path.join(rec, "worktrees", "alpha")))
check("step log: a failed ic_name write writes no branch entry", not entries_of(rec, "branch"))
rc, out, _ = step("branch", rec, "deliverable-1", *TERR, script=S_WRAP)
check("PR2 the rerun reuses the worktree and writes ic_name",
      rc == 0 and has(out, "ok worktree: alpha: already done")
      and package(rec, "p1").get("ic_name") == "ic-alpha-r1"
      and package(rec, "p2").get("ic_name") == "ic-beta-r1")
check("step log: the rerun writes the one branch entry", one_entry(rec, "branch", "deliverable-1 " + DEL_BRANCH))

d, repo, _ = make_repo("b10")
rec = make_record(d, repo, packages=PKGS)
rc, out, _ = step("branch", rec, "deliverable-1", *TERR,
                  STUB_GIT_REFUSE=os.path.join(rec, "worktrees", "beta"))
check("PR2 a refused second territory: FAIL worktree, exit 1",
      rc == 1 and has(out, "FAIL worktree:") and os.path.isdir(os.path.join(rec, "worktrees", "alpha")))
rc, out, _ = step("branch", rec, "deliverable-1", *TERR)
entries = wt_json(rec) or {}
check("PR2 the rerun after a refused worktree completes",
      rc == 0 and os.path.isdir(os.path.join(rec, "worktrees", "beta"))
      and "ic-alpha-r1" in entries and "ic-beta-r1" in entries)


# --- verify: R7 to R14, PR1, PR5 -------------------------------------------

FILE_SET = ["src/a.py", "tests/test_a.py"]


def seed_verify(name, compactions=None, ic_name=None):
    d, repo, _ = make_repo(name, remote=False)
    base = g(repo, "rev-parse", "HEAD")
    g(repo, "switch", "-q", "-c", DEL_BRANCH)
    run = {"compactions": compactions} if compactions is not None else None
    rec = make_record(d, repo, checkout=repo, run=run, packages=[
        {"id": "p1", "deliverable": "deliverable-1", "territory": "alpha", "state": "in-flight",
         "file_set": FILE_SET, "ic_name": ic_name, "base": base}],
        deliverables=[{"id": "deliverable-1", "branch": DEL_BRANCH, "base": base, "state": "in-flight",
                       "pr_url": None, "checkout_branch": "main", "checkout_restored": None}])
    rec_call(rec, "decision", "precedent", "Seed entry", "--answer", "a", "--citation", "c",
             "--confidence", "high")
    return d, repo, rec, base


d, repo, rec, base = seed_verify("v1")
commit(repo, "src/a.py", "x = 1\n", "add a")
st_before, dec_before = raw(os.path.join(rec, "state.json")), raw(os.path.join(rec, "decisions.md"))
rc, out, _ = step("verify", rec, "p1", "--no-suite")
check("R7 clean tree passes, exit 0", rc == 0 and has(out, "ok clean-tree:") and has(out, "ok file-set:"))
check("R7 prints the log and the stat", any("add a" in x for x in section(out, "log"))
      and any("src/a.py" in x for x in section(out, "stat")) and has(out, "ok log:"))
mk = markers(out)
want_diff = g_raw(repo, "diff", base + "..HEAD")
patch = os.path.join(rec, "diffs", "p1-verify.patch")
check("R14 verify prints no diff body by default", "--- diff" not in mk and "--- diff\n" not in out)
check("R14 the whole diff is in <record>/diffs/<package>-verify.patch",
      (raw(patch) or b"").decode() == want_diff and bool(want_diff))
check("R14 ok diff: line names the patch file and its line count",
      "ok diff: %s (%d lines)" % (patch, len(want_diff.splitlines())) in lines(out))
rc2, out2, _ = step("verify", rec, "p1", "--no-suite", "--diff")
mk2 = markers(out2)
check("R14 --diff prints --- diff as the last marker", bool(mk2) and mk2[-1] == "--- diff")
body = out2.split("--- diff\n", 1)[1] if "--- diff\n" in out2 else None
check("R14 the --diff body equals git diff <base>..HEAD", body == want_diff)
check("R14 --diff still writes the patch file", (raw(patch) or b"").decode() == want_diff)
st_after = json.loads(raw(os.path.join(rec, "state.json")))
verify_entries = st_after["run"].pop("steps", None)
check("R14 decisions.md is byte-equal after verify, and state.json changes only by the step log",
      raw(os.path.join(rec, "decisions.md")) == dec_before and st_after == json.loads(st_before)
      and "steps" not in json.loads(st_before)["run"])
check("step log: each verify writes its entry, with the package id, pass and no suite",
      [(x["step"], x["detail"]) for x in verify_entries or []] == [("verify", "p1 pass, no suite")] * 2)
check("R9 --no-suite prints ok suite: no suite", "ok suite: no suite" in lines(out))
check("R9 no --criterion runs no command", has(out, "ok criterion: not given") and "--- criterion" not in mk)
check("R13 no compactions prints ok compactions: none", "ok compactions: none" in lines(out))

d, repo, rec, base = seed_verify("v2")
commit(repo, "src/a.py", "x = 1\n", "add a")
write(os.path.join(repo, "README"), "changed\n")
rc, out, _ = step("verify", rec, "p1", "--no-suite")
check("R7 a modified tracked file fails", rc == 1 and any(x.startswith("FAIL clean-tree:") and "README" in x
                                                         for x in lines(out)))
check("step log: a failed verify writes its entry with fail", one_entry(rec, "verify", "p1 fail, no suite"))

d, repo, rec, base = seed_verify("v3")
commit(repo, "src/a.py", "x = 1\n", "add a")
write(os.path.join(repo, "tests", "test_a.py"), "untracked\n")
rc, out, _ = step("verify", rec, "p1", "--no-suite")
check("R7 an untracked file in the set fails", rc == 1 and any(
    x.startswith("FAIL clean-tree:") and "tests/test_a.py" in x for x in lines(out)))

d, repo, rec, base = seed_verify("v4")
commit(repo, "src/a.py", "x = 1\n", "add a")
write(os.path.join(repo, "notes.txt"), "mine\n")
rc, out, _ = step("verify", rec, "p1", "--no-suite")
check("R7 an untracked file outside the set passes with a report line",
      rc == 0 and has(out, "ok clean-tree:") and any("notes.txt" in x for x in section(out, "untracked")))

d, repo, rec, base = seed_verify("v5")
commit(repo, "src/a.py", "x = 1\n", "add a")
commit(repo, "other.py", "y\n", "stray")
rc, out, _ = step("verify", rec, "p1", "--no-suite")
check("R7 a committed file outside the set fails and is named",
      rc == 1 and any(x.startswith("FAIL file-set:") and "other.py" in x for x in lines(out)))

d, repo, rec, base = seed_verify("v6")
commit(repo, "other.py", "y\n", "stray")
write(os.path.join(repo, "README"), "changed\n")
rc, out, _ = step("verify", rec, "p1", "--no-suite")
check("R8 a dirty tree and an out-of-set file both FAIL in one call, exit 1",
      rc == 1 and has(out, "FAIL clean-tree:") and has(out, "FAIL file-set:"))

d, repo, rec, base = seed_verify("v7")
commit(repo, "src/a.py", "x = 1\n", "add a")
rc, out, _ = step("verify", rec, "p1", "--criterion", "echo crit-out", "--no-suite")
check("R9 a passing criterion passes and prints its output",
      rc == 0 and "ok criterion: exit 0" in lines(out) and "crit-out" in section(out, "criterion"))
rc, out, _ = step("verify", rec, "p1", "--criterion", "seq 1 100; exit 3", "--no-suite")
crit = section(out, "criterion")
check("R9 a failing criterion is FAIL with its exit code", rc == 1 and has(out, "FAIL criterion: exit 3"))
check("R9 the criterion evidence is the last 40 lines", "100" in crit and "61" in crit and "60" not in crit)
rc, out, _ = step("verify", rec, "p1", "--suite", "exit 4")
check("R9 a failing suite is FAIL", rc == 1 and has(out, "FAIL suite: exit 4"))
check("step log: a verify with --suite names no suite in its entry",
      [x["detail"] for x in entries_of(rec, "verify")][-1:] == ["p1 fail"])
count = len(entries_of(rec, "verify"))
rc, out, err = step("verify", rec, "p1", "--suite", "true", "--no-suite")
check("R9 --suite with --no-suite is a usage error", rc == 2 and script_exists())
check("step log: a verify usage error writes no entry", len(entries_of(rec, "verify")) == count)

d, repo, rec, base = seed_verify("v8")
red = commit(repo, "tests/test_a.py", "test\n", "red test")
green = commit(repo, "src/a.py", "x = 1\n", "fix")
CRIT = "test -f src/a.py"
rc, out, _ = step("verify", rec, "p1", "--criterion", CRIT, "--no-suite", "--red", red)
check("R10 a red commit that fails passes", rc == 0 and has(out, "ok red:"))
check("R10 the branch is back after a passing red check", g(repo, "branch", "--show-current") == DEL_BRANCH)
rc, out, _ = step("verify", rec, "p1", "--criterion", CRIT, "--no-suite", "--red", green)
check("R10 a criterion that passes at the red commit is FAIL red", rc == 1 and has(out, "FAIL red:"))
check("R10 the branch is back after a FAIL red", g(repo, "branch", "--show-current") == DEL_BRANCH)
rc, out, _ = step("verify", rec, "p1", "--no-suite", "--red", red)
check("R10 --red without --criterion exits 2", rc == 2 and script_exists())
write(os.path.join(repo, "README"), "dirty\n")
reflog = g(repo, "reflog")
rc, out, _ = step("verify", rec, "p1", "--criterion", CRIT, "--no-suite", "--red", red)
check("R10 a dirty tree makes FAIL red and no switch",
      rc == 1 and has(out, "FAIL red:") and g(repo, "reflog") == reflog
      and g(repo, "branch", "--show-current") == DEL_BRANCH)
g(repo, "checkout", "-q", "--", "README")
reflog = g(repo, "reflog")
rc, out, _ = step("verify", rec, "p1", "--criterion", "echo more >> README; " + CRIT, "--no-suite", "--red", red)
check("PR5 a criterion that dirties the tree at HEAD makes FAIL red before the switch",
      rc == 1 and any(x.startswith("FAIL red:") and "before the switch" in x for x in lines(out))
      and g(repo, "reflog") == reflog and g(repo, "branch", "--show-current") == DEL_BRANCH)


def red_checks_of(rec):
    with open(os.path.join(rec, "state.json")) as f:
        pk = [p for p in json.load(f)["packages"] if p["id"] == "p1"][0]
    return pk.get("red_checks")


# R1: each verify --red keeps its result on the package. v8 ran four red checks
# above: one failed at the red sha (correct), one passed there, and two ran no
# criterion (dirty tree, dirty tree before the switch).
check("R1 the record holds both results, oldest first, and none for a check that ran no criterion",
      red_checks_of(rec) == ["failed", "passed"])
d, repo, rec, base = seed_verify("v8b")
red = commit(repo, "tests/test_a.py", "test\n", "red test")
green = commit(repo, "src/a.py", "x = 1\n", "fix")
check("R1 a record with no red check has no red_checks", red_checks_of(rec) is None)
rc, out_a, _ = step("verify", rec, "p1", "--criterion", CRIT, "--no-suite", "--red", green)
rc2, out_b, _ = step("verify", rec, "p1", "--criterion", CRIT, "--no-suite", "--red", red)
check("R1 a passed result is kept after a later failed one", red_checks_of(rec) == ["passed", "failed"])
check("R1 the output lines are the same as before: the result write adds no line",
      has(out_b, "ok red:") and rc == 1 and rc2 == 0
      and [x.split(":")[0] for x in lines(out_b) if x.split(" ")[0] in ("ok", "FAIL")]
      == [x.split(":")[0] for x in lines(out_b) if x.split(" ")[0] in ("ok", "FAIL")
          and "result" not in x]
      and sum(1 for x in lines(out_b) if x.startswith(("ok record:", "FAIL record:"))) == 1)
rc, out, _ = step("verify", rec, "p1", "--criterion", CRIT, "--no-suite", "--red", "0" * 40)
check("R1 a failed switch to the red sha writes no result",
      rc == 1 and has(out, "FAIL red:") and red_checks_of(rec) == ["passed", "failed"])
rc, out, _ = step("verify", rec, "p1", "--criterion", CRIT, "--no-suite", "--red", red,
                  script=S_WRAP, STUB_RECORD_FAIL="red_checks")
check("R1 a failed red_checks write is FAIL record that names the red result, exit 1, and adds no entry",
      rc == 1 and any(x.startswith("FAIL record:") and "red result" in x for x in lines(out))
      and red_checks_of(rec) == ["passed", "failed"])

d, repo, rec, base = seed_verify("v9")
commit(repo, "src/a.py", "# TODO one\nx = 1\n# TODO two\n", "add a")
rc, out, _ = step("verify", rec, "p1", "--no-suite", "--pattern", "TODO")
hits = section(out, "pattern")
check("R11 a pattern with 2 hits prints the count and both lines, exit 0",
      rc == 0 and "ok pattern: 2 hits" in lines(out)
      and any("TODO one" in x for x in hits) and any("TODO two" in x for x in hits))
rc, out, _ = step("verify", rec, "p1", "--no-suite", "--pattern", "NOPE_XYZ")
check("R11 a pattern with 0 hits, exit 0", rc == 0 and "ok pattern: 0 hits" in lines(out))
check("step log: --pattern puts the regex and its hit count in the entry",
      [x["detail"] for x in entries_of(rec, "verify")]
      == ["p1 pass, no suite, pattern TODO: 2 hits", "p1 pass, no suite, pattern NOPE_XYZ: 0 hits"])
rc, out, _ = step("verify", rec, "p1", "--no-suite", "--pattern", "TODO\none")
check("step log: a newline in a detail is written as \\n and the entry is written",
      rc == 0 and [x["detail"] for x in entries_of(rec, "verify")][-1:]
      == ["p1 pass, no suite, pattern TODO\\none: 0 hits"])

d, repo, rec, base = seed_verify("vp1", ic_name="ic-none")
rc, out, _ = step("verify", rec, "p1", "--no-suite", "--ic-branch", "--pattern", "TODO")
check("step log: a --pattern with no diff run writes pattern <regex>: not run",
      rc == 1 and one_entry(rec, "verify", "p1 fail, no suite, pattern TODO: not run"))

COMPACTIONS = [
    {"session_id": "s1", "agent_id": "a1", "agent": "ic-alpha-r1", "trigger": "auto", "at": "2026-01-01T00:00:00Z"},
    {"session_id": "s0", "agent_id": None, "agent": None, "trigger": "manual", "at": "2026-01-02T00:00:00Z"},
    {"session_id": "s2", "agent_id": "a2", "agent": "ic-other-r1", "trigger": "auto", "at": "2026-01-03T00:00:00Z"},
]
d, repo, rec, base = seed_verify("v10", compactions=COMPACTIONS, ic_name="ic-alpha-r1")
commit(repo, "src/a.py", "x = 1\n", "add a")
rc, out, _ = step("verify", rec, "p1", "--no-suite")
comp = section(out, "compactions")
check("R13 prints the IC's compaction", any("ic-alpha-r1" in x and "2026-01-01" in x for x in comp))
check("R13 prints the agent:null compaction as the project lead's own",
      any(x.startswith("project lead") and "2026-01-02" in x for x in comp))
check("R13 skips another agent's compaction and never fails",
      not any("ic-other-r1" in x for x in comp) and rc == 0 and "ok compactions: 2 entries" in lines(out))


# --- verify: the bound of a test run ----------------------------------------
#
# Each seeded process ends by itself after 15 s, and it holds the directory of its
# case in its arguments. sweep() ends what broken code left.

SLEEPER = "import time; time.sleep(15)"
write(os.path.join(T, "orphan.py"), """import subprocess, sys
subprocess.Popen([sys.executable, "-c", %r, sys.argv[1]], start_new_session=True, stdin=subprocess.DEVNULL,
                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
""" % SLEEPER)


def case_dir(name):
    where = os.path.join(T, "bounded-" + name)
    os.makedirs(where)
    return where


def orphan_cmd(where, hold=False):
    """A command that leaves an orphan in its own session, then makes `up`. With hold, the command then stays."""
    cmd = '"%s" "%s" "%s" && touch "%s/up"' % (PY, os.path.join(T, "orphan.py"), where, where)
    return cmd + ('; "%s" -c "%s" "%s"' % (PY, SLEEPER, where) if hold else "")


def is_up(where):
    return os.path.isfile(os.path.join(where, "up"))


def holders(where):
    """The live processes that hold the case directory in their arguments: the run, its guard included."""
    listed = subprocess.run([REAL_PS, "-axww", "-o", "pid=,stat=,args="], capture_output=True, text=True).stdout
    rows = [line.split(None, 2) for line in listed.splitlines()]
    return [int(x[0]) for x in rows if len(x) == 3 and where in x[2] and not x[1].startswith("Z")]


def sweep(where):
    """End what is left of the case. Return whether nothing was."""
    left = holders(where)
    for pid in left:
        try:
            os.kill(pid, 9)
        except ProcessLookupError:
            pass
    return not left


d, repo, rec, base = seed_verify("vb1")
commit(repo, "src/a.py", "x = 1\n", "add a")
where = case_dir("orphan")
rc, out, _ = step("verify", rec, "p1", "--criterion", orphan_cmd(where), "--no-suite")
check("bound: a criterion that leaves an orphan passes, and no process of it is alive after verify",
      sweep(where) and rc == 0 and is_up(where))
where = case_dir("orphan-limit")
rc, out, _ = step("verify", rec, "p1", "--criterion", orphan_cmd(where, hold=True), "--no-suite", "--timeout", "2")
check("bound: a criterion past its limit is FAIL criterion that names the time limit, and no process of it is alive",
      sweep(where) and rc == 1 and is_up(where)
      and any(x.startswith("FAIL criterion: exit 124") and "time limit of 2 s" in x for x in lines(out)))

d, repo, rec, base = seed_verify("vb2")
commit(repo, "src/a.py", "x = 1\n", "add a")
ran = case_dir("ci-suite")


def suite_calls(*extra):
    """verify with a tests command A and a suite command B. Return (exit code, output, which of them ran).

    B writes the arguments of its parent, the guard.
    """
    for name in ("A", "B"):
        if os.path.exists(os.path.join(ran, name)):
            os.remove(os.path.join(ran, name))
    rc, out, _ = step("verify", rec, "p1", "--tests", "touch %s/A" % ran,
                              "--suite", '"%s" -ww -o args= -p $PPID > %s/B' % (REAL_PS, ran), *extra)
    return rc, out, "".join(n for n in ("A", "B") if os.path.exists(os.path.join(ran, n)))


def memory_rule_off():
    with open(os.path.join(ran, "B")) as f:
        return "--no-memory-rule" in f.read()


write(os.path.join(rec, "scout.md"), "# Scout\n\nSuite: true\nCI suite: unit tests\n")
rc, out, which = suite_calls()
check("CI suite: verify runs the tests and leaves the suite to the CI check that scout.md names",
      rc == 0 and which == "A" and "ok tests: exit 0" in lines(out)
      and "ok suite: CI runs it (unit tests)" in lines(out))
rc, out, which = suite_calls("--local-suite")
check("CI suite: --local-suite runs the suite all the same, with the memory rule off",
      rc == 0 and which == "AB" and "ok suite: exit 0" in lines(out) and memory_rule_off())
write(os.path.join(rec, "scout.md"), "# Scout\n\nSuite: true\nCI suite: none\n")
rc, out, which = suite_calls()
check("CI suite: none runs the suite, with the memory rule on",
      rc == 0 and which == "AB" and "ok suite: exit 0" in lines(out) and not memory_rule_off())
rc, out, which = suite_calls("--local-suite")
check("CI suite: none with --local-suite turns the memory rule off", rc == 0 and which == "AB" and memory_rule_off())
check("step log: the entry tells a suite in CI from a suite that ran",
      [x["detail"] for x in entries_of(rec, "verify")] == ["p1 pass, suite in CI (unit tests)"] + ["p1 pass"] * 3)
rc, out, _ = step("verify", rec, "p1", "--local-suite")
check("--local-suite without --suite, and a --timeout that is no number, exit 2",
      rc == 2 and step("verify", rec, "p1", "--timeout", "1m")[0] == 2)

# A criterion that a limit stopped at the red commit proves nothing.
d, repo, rec, base = seed_verify("vb3")
red = commit(repo, "tests/test_a.py", "test\n", "red test")
commit(repo, "src/a.py", "x = 1\n", "fix")
where = case_dir("red")
hang = 'test -f src/a.py || "%s" -c "%s" "%s"' % (PY, SLEEPER, where)
rc, out, _ = step("verify", rec, "p1", "--criterion", hang, "--no-suite", "--red", red, "--timeout", "2")
check("red: a criterion that the limit stopped is FAIL red, names the limit, and appends nothing",
      rc == 1 and any(x.startswith("FAIL red:") and "time limit of 2 s" in x for x in lines(out))
      and package(rec, "p1").get("red_checks") is None and g(repo, "branch", "--show-current") == DEL_BRANCH)
sweep(where)
rc, out, _ = step("verify", rec, "p1", "--criterion", "test -f src/a.py || exit 124", "--no-suite", "--red", red)
check("red: a criterion that exits 124 by itself is an ordinary failure",
      rc == 0 and has(out, "ok red: the criterion exits 124") and package(rec, "p1").get("red_checks") == ["failed"])

# SIGKILL to crew-step.py during a suite, which has no time limit.
where = case_dir("killed")
caller = subprocess.Popen([PY, S, "verify", rec, "p1", "--suite", orphan_cmd(where, hold=True)],
                          env=dict(STEP_ENV, STUB_LOG=T), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
end = time.monotonic() + 10
while time.monotonic() < end and not is_up(where):
    time.sleep(0.05)
caller.kill()
caller.wait()
end = time.monotonic() + 10
while time.monotonic() < end and holders(where):
    time.sleep(0.05)
check("bound: SIGKILL to crew-step.py ends every process of the run", sweep(where) and is_up(where))

# The full path: the IC worktree and run.checkout hold different commits.
d, repo, _ = make_repo("v11", remote=False)
base = g(repo, "rev-parse", "HEAD")
g(repo, "switch", "-q", "-c", DEL_BRANCH)
rec = os.path.join(d, "record")
icwt = os.path.join(rec, "worktrees", "alpha")
g(repo, "worktree", "add", "-q", icwt, "-b", "crew/%s/alpha" % SLUG)
rec = make_record(d, repo, checkout=repo, packages=[
    {"id": "p1", "deliverable": "deliverable-1", "territory": "alpha", "state": "in-flight",
     "file_set": ["src/a.py"], "ic_name": "ic-alpha-r1", "base": base}],
    deliverables=[{"id": "deliverable-1", "branch": DEL_BRANCH, "base": base, "state": "in-flight",
                   "pr_url": None, "checkout_branch": "main", "checkout_restored": None}])
write(os.path.join(rec, "worktrees.json"), json.dumps({"ic-alpha-r1": {
    "worktree": icwt, "branch": "crew/%s/alpha" % SLUG, "session_ids": [SESSION], "orphaned": False}}))
commit(icwt, "src/a.py", "ic work\n", "ic commit")
commit(repo, "lead.txt", "stray\n", "stray commit on the deliverable branch")
rc, out, _ = step("verify", rec, "p1", "--ic-branch", "--criterion", "test -f src/a.py", "--no-suite", "--diff")
body = out.split("--- diff\n", 1)[1] if "--- diff\n" in out else None
check("R12 a worktree on its own branch passes", rc == 0 and has(out, "ok ic-branch:"))
check("PR1 --ic-branch runs the criterion in the IC worktree", "ok criterion: exit 0" in lines(out))
check("PR1 --ic-branch diffs the IC worktree", body == g_raw(icwt, "diff", base + "..HEAD") and "ic work" in (body or ""))
check("R12 a commit on run.checkout's branch prints under --- deliverable branch",
      any("stray commit" in x for x in section(out, "deliverable branch")))
rc, out, _ = step("verify", rec, "p1", "--ic-branch", "--repo", repo, "--no-suite")
check("PR1 a --repo other than the IC worktree exits 2", rc == 2 and script_exists())
g(icwt, "switch", "-q", "-c", "elsewhere")
rc, out, _ = step("verify", rec, "p1", "--ic-branch", "--no-suite")
check("R12 a worktree switched to another branch fails", rc == 1 and has(out, "FAIL ic-branch:"))

# --ic-branch with no worktrees.json entry fails early, and still writes its entry.
d, repo, rec, base = seed_verify("v12", ic_name="ic-none-r1")
rc, out, _ = step("verify", rec, "p1", "--ic-branch", "--no-suite")
check("--ic-branch with no worktrees.json entry is FAIL ic-branch, exit 1", rc == 1 and has(out, "FAIL ic-branch:"))
check("step log: the early --ic-branch fail writes its entry with fail", one_entry(rec, "verify", "p1 fail, no suite"))


# --- hand-over and cleanup: R15 to R18, PR3, PR4 ---------------------------

def seed_handover(name, remote=True, orchestrator=True, held_ic=False, handover=True):
    d, repo, bare = make_repo(name, remote=remote)
    base = g(repo, "rev-parse", "HEAD")
    g(repo, "switch", "-q", "-c", DEL_BRANCH)
    run = {"orchestrator": {"name": "orch-x", "item": "item-3"}} if orchestrator else None
    rec = make_record(d, repo, checkout=repo, run=run, deliverables=[
        {"id": "deliverable-1", "branch": DEL_BRANCH, "base": base, "state": "in-flight",
         "pr_url": None, "checkout_branch": "main", "checkout_restored": None}])
    commit(repo, "src/a.py", "x = 1\n", "the work")
    if held_ic:
        icwt = os.path.join(rec, "worktrees", "alpha")
        g(repo, "worktree", "add", "-q", icwt, "-b", "crew/%s/alpha" % SLUG)
        write(os.path.join(rec, "worktrees.json"), json.dumps({"ic-alpha-r1": {
            "worktree": icwt, "branch": "crew/%s/alpha" % SLUG, "session_ids": [SESSION], "orphaned": False}}))
    bodyfile = os.path.join(d, "body.md")
    write(bodyfile, "The body.\n")
    if handover:
        write(os.path.join(rec, "handover.md"), "## Findings not on GitHub\n\nnone\n")
    return d, repo, bare, rec, bodyfile


d, repo, bare, rec, bodyfile = seed_handover("h1")
head = g(repo, "rev-parse", "HEAD")
body_before = raw(bodyfile)
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "My title", log=d)
st = state(rec)
dl = deliverable(rec)
gh = creates(d)
check("R15 hand-over exits 0", rc == 0)
check("R15 the branch is on the remote", g(bare, "rev-parse", DEL_BRANCH) == head)
check("R15 gh saw the title and the body file, and no --draft",
      len(gh) == 1 and gh[0][:2] == ["pr", "create"] and "--draft" not in gh[0]
      and gh[0][gh[0].index("--title") + 1] == "My title"
      and gh[0][gh[0].index("--body-file") + 1] == bodyfile
      and gh[0][gh[0].index("--head") + 1] == DEL_BRANCH)
check("R15 state.json holds pr_url and run_state delivered, and no review_pending",
      dl.get("pr_url") == PR_URL and dl.get("state") == "pr-opened"
      and st["run"].get("run_state") == "delivered" and "review_pending" not in st["run"]
      and "unreviewed_heads" not in st["run"])
orch = log_calls(d, "orch")
check("R15 the stub orchestrator saw both calls",
      ["--orch", "orch-x", "item", "item-3", "pr", PR_URL] in orch
      and ["--orch", "orch-x", "stage", "item-3", "pr"] in orch)
check("R15 the stub spend.py saw --write", [rec, repo, "--write"] in log_calls(d, "spend"))
check("watch: window-watch.py start <record> ran once, with no --hold, after the PR opened",
      log_calls(d, "window-watch") == [["start", rec]] and "ok watch: started" in lines(out))
steps = [x for x in lines(out) if x.startswith(("ok ", "FAIL "))]
check("watch: the watcher start is the last step line, after orch, spend and restore",
      steps[-1].startswith("ok watch:") and [x.split(":")[0] for x in steps if x.startswith(("ok orch", "ok watch"))]
      == ["ok orch", "ok orch", "ok watch"] and any(x.startswith("ok spend") for x in steps[:-1])
      and any(x.startswith("ok restore") for x in steps[:-1]))
check("R15 prints the listeners evidence", "--- listeners" in markers(out) and has(out, "ok listeners:"))
check("R18 a clean tree with checkout_branch switches back and writes true",
      g(repo, "branch", "--show-current") == "main" and dl.get("checkout_restored") is True)
check("R19 the body file is unchanged", raw(bodyfile) == body_before)
check("step log: hand-over writes its entry with the deliverable id and the PR URL",
      one_entry(rec, "hand-over", "deliverable-1 " + PR_URL))
check("step log: hand-over writes no cleanup entry", not entries_of(rec, "cleanup"))
changed_at = dl.get("state_changed_at")
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "My title", log=d)
dl = deliverable(rec)
check("PR4 a rerun skips push, pr and deliver as already done",
      rc == 0 and "ok push: already done" in lines(out) and "ok pr: already done" in lines(out)
      and "ok deliver: already done" in lines(out))
check("PR4 a rerun makes one gh pr create call and one deliver write in all",
      len(creates(d)) == 1 and dl.get("state_changed_at") == changed_at
      and "review_pending" not in state(rec)["run"])
check("PR4 a rerun runs orch again", len(log_calls(d, "orch")) == 4)
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "My title", log=d,
                  STUB_WW_OUT="already running")
check("watch: a rerun on a live watcher is ok watch: already running, exit 0",
      rc == 0 and "ok watch: already running" in lines(out) and len(log_calls(d, "window-watch")) == 3)
# An old record holds `draft-pr-opened`: a rerun reads it as the same state.
# crew-record.py refuses a new write of that value, so the seed writes it into
# state.json directly, as an old record holds it.
old = state(rec)
next(x for x in old["deliverables"] if x["id"] == "deliverable-1")["state"] = "draft-pr-opened"
write(os.path.join(rec, "state.json"), json.dumps(old, indent=2))
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "My title", log=d)
check("an old record with draft-pr-opened reads as delivered, and the rerun writes no state",
      rc == 0 and "ok deliver: already done" in lines(out) and len(creates(d)) == 1
      and deliverable(rec).get("state") == "draft-pr-opened")

# --- hand-over: the conflict check before the PR opens (issue 261, R6) -------

def move_remote(repo, branch, path, text):
    """Commit <path> on <branch> of the remote, from the repo, and come back."""
    here = g(repo, "branch", "--show-current")
    if g(repo, "branch", "--list", branch):
        g(repo, "switch", "-q", branch)
    else:
        g(repo, "switch", "-q", "-c", branch, "main")
    commit(repo, path, text, "a change on " + branch)
    g(repo, "push", "-q", "origin", branch)
    g(repo, "switch", "-q", here)


d, repo, bare, rec, bodyfile = seed_handover("hc1", orchestrator=False)
move_remote(repo, "main", "src/a.py", "x = 2\n")
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d)
fail_line = [x for x in lines(out) if x.startswith("FAIL conflict:")]
check("conflict: a branch that conflicts with the base exits 1 with one FAIL conflict line naming the file",
      rc == 1 and len(fail_line) == 1 and "src/a.py" in fail_line[0] and "origin/main" in fail_line[0])
check("conflict: no gh pr create, no push, no deliver write and no watcher",
      creates(d) == [] and subprocess.run([REAL_GIT, "-C", bare, "rev-parse", "--verify", "-q", DEL_BRANCH],
                                          env=ENV, capture_output=True).returncode != 0
      and deliverable(rec).get("state") == "in-flight" and log_calls(d, "window-watch") == [])
check("conflict: the call stops before the push step", not any(x.startswith(("ok push", "FAIL push")) for x in lines(out)))
g(repo, "rebase", "-q", "-X", "theirs", "origin/main")
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d)
check("conflict: after a rebase onto the base, the rerun passes the check and opens the PR",
      rc == 0 and "ok conflict: none with origin/main" in lines(out) and len(creates(d)) == 1)

d, repo, bare, rec, bodyfile = seed_handover("hc2", orchestrator=False)
move_remote(repo, "main", "src/other.py", "y = 1\n")
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d)
check("conflict: a branch behind its base with no conflict passes and opens the PR",
      rc == 0 and "ok conflict: none with origin/main" in lines(out) and len(creates(d)) == 1)
steps_seen = [x.split(":")[0] for x in lines(out) if x.startswith(("ok ", "FAIL "))]
check("conflict: the check runs before push and pr",
      all(k in steps_seen for k in ("ok conflict", "ok push", "ok pr"))
      and steps_seen.index("ok conflict") < steps_seen.index("ok push") < steps_seen.index("ok pr"))

d, repo, bare, rec, bodyfile = seed_handover("hc3", orchestrator=False)
move_remote(repo, "lower", "src/a.py", "x = 3\n")
st3 = state(rec)
st3["deliverables"][0]["pr_base"] = "lower"
write(os.path.join(rec, "state.json"), json.dumps(st3, indent=2))
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d)
check("conflict: a deliverable with a pr_base is checked against that branch",
      rc == 1 and any(x.startswith("FAIL conflict:") and "origin/lower" in x for x in lines(out))
      and creates(d) == [])

d, repo, bare, rec, bodyfile = seed_handover("h2", remote=False, orchestrator=False)
rc, out, _ = step("hand-over", rec, "deliverable-1", "--local", log=d)
dl = deliverable(rec)
check("R15 --local: exit 0 and work-complete with pr_url null",
      rc == 0 and dl.get("state") == "work-complete" and dl.get("pr_url") is None
      and state(rec)["run"].get("run_state") == "delivered")
check("R15 --local: no push and no gh call", not has(out, "FAIL push") and log_calls(d, "gh") == [])
check("watch: --local skips the watch and calls window-watch.py never",
      "ok watch: skipped, --local" in lines(out) and log_calls(d, "window-watch") == [])
check("R15 --local: checkout_restored is written", dl.get("checkout_restored") is True)
check("step log: hand-over --local writes its entry with local", one_entry(rec, "hand-over", "deliverable-1 local"))

d, repo, bare, rec, bodyfile = seed_handover("h3", held_ic=True)
icwt = os.path.join(rec, "worktrees", "alpha")
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d, STUB_ORCH_EXIT="1")
check("R15 a failed crew-orch.py call: FAIL orch, exit 1", rc == 1 and has(out, "FAIL orch:"))
check("step log: a hand-over with a failed orch call writes no entry", not entries_of(rec, "hand-over"))
check("R15 after FAIL orch the spend, removal and restore steps still ran",
      log_calls(d, "spend") != [] and not os.path.isdir(icwt) and wt_json(rec) == {}
      and deliverable(rec).get("checkout_restored") is True)

d, repo, bare, rec, bodyfile = seed_handover("h4", held_ic=True)
icwt = os.path.join(rec, "worktrees", "alpha")
shutil.rmtree(bare)
before = raw(os.path.join(rec, "state.json"))
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d)
check("R16 a refused push with no entry prints FAIL push and escalation: none",
      rc == 1 and has(out, "FAIL push:") and "escalation: none" in lines(out))
check("R16 a refused push calls no gh and leaves state.json unchanged",
      log_calls(d, "gh") == [] and raw(os.path.join(rec, "state.json")) == before)
check("R16 a refused push runs nothing after it", os.path.isdir(icwt) and log_calls(d, "spend") == [])
check("step log: a refused push writes no hand-over entry", not entries_of(rec, "hand-over"))

d, repo, bare, rec, bodyfile = seed_handover("h5")
shutil.rmtree(bare)
rec_call(rec, "escalation", "add", NO_REMOTE, "No remote: keep it local?")
rec_call(rec, "escalation", "answer", "0", "Keep the work local")
before = raw(os.path.join(rec, "state.json"))
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d)
check("R16 a refused push with an entry prints its answer",
      rc == 1 and has(out, "FAIL push:") and "escalation: Keep the work local" in lines(out))
check("R16 with an entry: no gh call and state.json unchanged",
      log_calls(d, "gh") == [] and raw(os.path.join(rec, "state.json")) == before)

d, repo, bare, rec, bodyfile = seed_handover("h5old")
shutil.rmtree(bare)
rec_call(rec, "escalation", "add", OLD_NO_REMOTE, "No remote: keep it local?")
rec_call(rec, "escalation", "answer", "0", "Keep the work local")
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d)
check("R16 a refused push finds the entry of an older record by its old text",
      rc == 1 and has(out, "FAIL push:") and "escalation: Keep the work local" in lines(out))

d, repo, bare, rec, bodyfile = seed_handover("h6")
before = raw(os.path.join(rec, "state.json"))
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d, STUB_GH_EXIT="1")
check("R16 a gh that exits 1 prints FAIL pr and leaves state.json unchanged",
      rc == 1 and has(out, "FAIL pr:") and has(out, "escalation:")
      and raw(os.path.join(rec, "state.json")) == before)
check("step log: a refused PR writes no hand-over entry", not entries_of(rec, "hand-over"))

d, repo, bare, rec, bodyfile = seed_handover("h7")
g(repo, "remote", "rename", "origin", "a")
g(repo, "remote", "add", "b", bare)
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d)
check("R15 two remotes and no origin is FAIL push: no origin", rc == 1 and "FAIL push: no origin" in lines(out))

d, repo, bare, rec, bodyfile = seed_handover("h8", held_ic=True)
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d, STUB_SPEND_EXIT="1")
check("PR4 a failed spend.py prints FAIL spend and the sequence goes on",
      rc == 1 and has(out, "FAIL spend:") and wt_json(rec) == {}
      and deliverable(rec).get("checkout_restored") is True)

d9, repo9, bare9, rec9, body9 = seed_handover("h8b", held_ic=True)
rc, out, _ = step("hand-over", rec9, "deliverable-1", "--body", body9, "--title", "T", log=d9, STUB_WW_EXIT="1")
check("watch: a failing window-watch.py prints FAIL watch and the cleanup steps still run",
      rc == 1 and has(out, "FAIL watch:") and log_calls(d9, "spend") != [] and wt_json(rec9) == {}
      and deliverable(rec9).get("checkout_restored") is True)
check("step log: hand-over writes its entry before the watcher, so a failed watcher start keeps it",
      one_entry(rec9, "hand-over", "deliverable-1 " + PR_URL))

# No handover.md: hand-over stops before it pushes or opens a PR, and starts no watcher.
d, repo, bare, rec, bodyfile = seed_handover("hm", handover=False)
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d)
check("a missing handover.md is FAIL handover, exit 1, with no PR, no push and no watcher",
      rc == 1 and has(out, "FAIL handover:") and creates(d) == [] and log_calls(d, "window-watch") == []
      and not has(out, "ok push") and deliverable(rec).get("state") == "in-flight")
d, repo, bare, rec, bodyfile = seed_handover("hl", handover=False)
rc, out, _ = step("hand-over", rec, "deliverable-1", "--local", log=d)
check("--local needs no handover.md", rc == 0 and not has(out, "FAIL handover:"))

# The charter line `PR: draft` opens the PR as a draft. No other value does.
d, repo, bare, rec, bodyfile = seed_handover("hd")
write(os.path.join(rec, "charter.md"), "# Charter\n\nGoal: x\nPR: draft\n")
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d)
check("charter PR: draft opens the PR with --draft, and the watcher still starts with no --hold",
      rc == 0 and len(creates(d)) == 1 and "--draft" in creates(d)[0]
      and log_calls(d, "window-watch") == [["start", rec]])
d, repo, bare, rec, bodyfile = seed_handover("hr")
write(os.path.join(rec, "charter.md"), "# Charter\n\nGoal: x\nPR: ready\nNote: PR: draft in a sentence\n")
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d)
check("charter with PR: ready opens the PR with no --draft", rc == 0 and "--draft" not in creates(d)[0])

d, repo, bare, rec, bodyfile = seed_handover("h9")
rc, out, _ = step("hand-over", rec, "deliverable-1", "--local", "--body", bodyfile, log=d)
check("hand-over --local with --body is a usage error", rc == 2 and script_exists())
rc, out, _ = step("no-such-step", rec, log=d)
check("an unknown subcommand is a usage error", rc == 2 and script_exists())

# cleanup on a delivered record: removal order, refusal, ownership, restore.
d, repo, bare, rec, bodyfile = seed_handover("c1", orchestrator=False)
head = g(repo, "rev-parse", "HEAD")
rec_call(rec, "deliver", "deliverable-1", "pr-opened", "--pr-url", PR_URL)
wts = os.path.join(rec, "worktrees")
dwt, a_wt, b_wt, stray = (os.path.join(wts, x) for x in ("deliverable-1", "alpha", "beta", "stray"))
g(repo, "worktree", "add", "-q", dwt, "-b", "crew/%s/held" % SLUG)
g(dwt, "worktree", "add", "-q", a_wt, "-b", "crew/%s/alpha" % SLUG)
g(dwt, "worktree", "add", "-q", b_wt, "-b", "crew/%s/beta" % SLUG)
g(repo, "worktree", "add", "-q", stray, "-b", "not-ours")
write(os.path.join(b_wt, "uncommitted.txt"), "only here\n")
write(os.path.join(rec, "worktrees.json"), json.dumps({
    "deliverable-1": {"worktree": dwt, "branch": "crew/%s/held" % SLUG, "session_ids": [SESSION], "orphaned": False},
    "ic-alpha-r1": {"worktree": a_wt, "branch": "crew/%s/alpha" % SLUG, "session_ids": [SESSION], "orphaned": False},
    "ic-beta-r1": {"worktree": b_wt, "branch": "crew/%s/beta" % SLUG, "session_ids": [SESSION], "orphaned": False},
}))
dl_before = deliverable(rec)
rc, out, _ = step("cleanup", rec, "deliverable-1", log=d)
entries = wt_json(rec) or {}
check("R17 a clean worktree is removed and its entry deleted",
      ("ok worktree-remove: " + a_wt) in lines(out) and not os.path.isdir(a_wt) and "ic-alpha-r1" not in entries)
refusal = [x for x in lines(out) if x.startswith("FAIL worktree-remove: " + b_wt + ": ")]
check("R17 a worktree with an uncommitted file is refused with git's message, entry kept",
      rc == 1 and len(refusal) == 1 and len(refusal[0]) > len("FAIL worktree-remove: " + b_wt + ": ")
      and os.path.isdir(b_wt) and "ic-beta-r1" in entries)
check("R17 a worktree path absent from worktrees.json survives", os.path.isdir(stray))
order = [i for i, x in enumerate(lines(out)) if x.startswith("ok worktree-remove: ") or x.startswith("FAIL worktree-remove: ")]
targets = [lines(out)[i] for i in order]
check("R17 IC worktrees go first and the deliverable checkout last",
      len(targets) == 3 and dwt in targets[-1])
check("step log: a failed cleanup writes no entry", not entries_of(rec, "cleanup"))
check("PR3 cleanup leaves the deliverable state unchanged",
      deliverable(rec).get("state") == "pr-opened"
      and deliverable(rec).get("state_changed_at") == dl_before.get("state_changed_at"))
check("PR3 cleanup runs spend and restores the checkout",
      log_calls(d, "spend") != [] and deliverable(rec).get("checkout_restored") is True
      and g(repo, "branch", "--show-current") == "main")
if os.path.exists(os.path.join(b_wt, "uncommitted.txt")):
    os.remove(os.path.join(b_wt, "uncommitted.txt"))
rc, out, _ = step("cleanup", rec, "deliverable-1", log=d)
check("R17 worktrees.json ends as {} after a full clean-up",
      rc == 0 and wt_json(rec) == {} and not os.path.isdir(b_wt) and not os.path.isdir(dwt))
check("R18 restore on a restored checkout is already done", "ok restore: already done" in lines(out))
check("step log: cleanup writes its entry with the deliverable id", one_entry(rec, "cleanup", "deliverable-1"))
check("step log: cleanup already done with checkout_restored true writes its entry in a call of its own",
      "ok record: step cleanup" in lines(out))

d, repo, bare, rec, bodyfile = seed_handover("c2", orchestrator=False)
write(os.path.join(repo, "README"), "dirty\n")
rc, out, _ = step("cleanup", rec, "deliverable-1", log=d)
cr = deliverable(rec).get("checkout_restored")
check("R18 a dirty tree writes one sentence as checkout_restored",
      isinstance(cr, str) and "dirty" in cr and g(repo, "branch", "--show-current") == DEL_BRANCH)
check("step log: the cleanup entry rides in the call of the restore write",
      rc == 0 and one_entry(rec, "cleanup", "deliverable-1")
      and any(x.startswith("ok restore:") and "step cleanup" in x for x in lines(out)))

d, repo, bare, rec, bodyfile = seed_handover("c3", orchestrator=False)
rec_call(rec, "deliverable", "deliverable-1", "set", "checkout_branch", "null")
rc, out, _ = step("cleanup", rec, "deliverable-1", log=d)
check("R18 checkout_branch null does nothing and writes nothing",
      rc == 0 and has(out, "ok restore:") and deliverable(rec).get("checkout_restored") is None
      and g(repo, "branch", "--show-current") == DEL_BRANCH)
check("step log: cleanup with no checkout_branch writes its entry in a call of its own",
      one_entry(rec, "cleanup", "deliverable-1") and "ok record: step cleanup" in lines(out))

d, repo, bare, rec, bodyfile = seed_handover("c4", orchestrator=False)
rc, out, _ = step("cleanup", rec, "deliverable-1", log=d)
check("R17 a run with no worktrees.json removes nothing", rc == 0 and has(out, "ok worktree-remove:")
      and wt_json(rec) is None)
check("step log: a cleanup that switched the tree back carries its entry in the restore write",
      one_entry(rec, "cleanup", "deliverable-1") and "ok restore: switched to main, step cleanup" in lines(out)
      and "ok record: step cleanup" not in lines(out))

d, repo, bare, rec, bodyfile = seed_handover("c5", orchestrator=False)
g(repo, "switch", "-q", "main")
rc, out, _ = step("cleanup", rec, "deliverable-1", log=d)
check("step log: cleanup already done with checkout_restored unset carries its entry in the restore write",
      rc == 0 and one_entry(rec, "cleanup", "deliverable-1") and deliverable(rec).get("checkout_restored") is True
      and "ok restore: already done, step cleanup" in lines(out) and "ok record: step cleanup" not in lines(out))


# --- close: the close of a merged goal run (jerridan/crew#214) ---------------

S_CLOSE = make_plugin("plugin-close")
# The close's spend stub prints STUB_SPEND_OUT, so a test can give the output of a results failure.
write(os.path.join(os.path.dirname(S_CLOSE), "spend.py"), """import json, os, sys
with open(os.path.join(os.environ["STUB_LOG"], "spend.log"), "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\\n")
sys.stdout.write(os.environ.get("STUB_SPEND_OUT", "written to state.json\\n"))
sys.exit(int(os.environ.get("STUB_SPEND_EXIT", "0")))
""")
CLOSE_STEPS = ["stage-merged", "ship", "stage-shipped", "issues", "spend", "listeners", "worktrees", "say", "restore"]


def seed_close(name, orchestrator=True, merged=True, issues=("o/r#5",), kind=None):
    """A delivered record whose PR merged: the state at a ship word."""
    d, repo, bare, rec, _ = seed_handover(name, orchestrator=orchestrator)
    rec_call(rec, "deliver", "deliverable-1", "pr-opened", "--pr-url", PR_URL)
    if merged:
        rec_call(rec, "run", "set", "window", json.dumps({"merged_seen": "2026-01-01T00:00:00Z"}))
    if kind:
        rec_call(rec, "run", "set", "kind", json.dumps(kind))
    write(os.path.join(rec, "charter.md"), "Goal: x\n" + "".join("Issue: %s\n" % i for i in issues))
    return d, repo, rec


def close(rec, d, *args, **extra):
    return step("close", rec, *args, script=S_CLOSE, log=d, **extra)


def wclose(rec):
    return ((state(rec).get("run") or {}).get("window") or {}).get("close") or {}


def issue_calls(d, verb):
    return [c for c in log_calls(d, "gh") if c[:2] == ["issue", verb]]


d, repo, rec = seed_close("cl1", issues=("o/r#5", "o/r#6"))
write(os.path.join(d, "issue-6"), "CLOSED")
rc, out, _ = close(rec, d, "--word", "deployed")
st = state(rec)
check("close: a full close exits 0", rc == 0)
check("close: the orchestrator gets merged, then shipped",
      [c for c in log_calls(d, "orch")] == [["--orch", "orch-x", "stage", "item-3", "merged"],
                                             ["--orch", "orch-x", "stage", "item-3", "shipped"]])
check("close: run_state complete with completed_at", st["run"].get("run_state") == "complete"
      and bool(st["run"].get("completed_at")))
check("close: it reads each issue and closes only the open one",
      len(issue_calls(d, "view")) == 2 and [c[2] for c in issue_calls(d, "close")] == ["5"]
      and issue_calls(d, "close")[0][3:5] == ["--repo", "o/r"]
      and "Done in %s." % PR_URL in issue_calls(d, "close")[0])
check("close: spend.py runs with --write --results", log_calls(d, "spend") == [[rec, repo, "--write", "--results"]])
check("close: run.window.close holds the word, every step done in order, and ended_at",
      wclose(rec).get("word") == "deployed" and wclose(rec).get("done") == CLOSE_STEPS
      and bool(wclose(rec).get("ended_at")) and wclose(rec).get("failed") is None)
check("close: the merged stage mark is written", bool(st["run"]["window"].get("merged_stage_at")))
check("close: one step log entry names the close and the word", one_entry(rec, "close", "deployed deliverable-1"))
check("close: the listeners are reported and no process is stopped",
      has(out, "ok listeners:") and "--- listeners" in lines(out))
check("close: the step lines come in the close order",
      [x.split(":")[0][3:] for x in lines(out) if x.startswith("ok ") and x.split(":")[0][3:] in CLOSE_STEPS]
      == CLOSE_STEPS)
n_gh, n_orch, n_spend = len(log_calls(d, "gh")), len(log_calls(d, "orch")), len(log_calls(d, "spend"))
rc, out, _ = close(rec, d)
check("close: a rerun after the close prints already done and makes no call",
      rc == 0 and "ok close: already done" in lines(out) and len(log_calls(d, "gh")) == n_gh
      and len(log_calls(d, "orch")) == n_orch and len(log_calls(d, "spend")) == n_spend)
check("close: a rerun writes no second entry", one_entry(rec, "close", "deployed deliverable-1"))

d, repo, rec = seed_close("cl2")
rec_call(rec, "run", "set", "window.merged_stage_at", json.dumps("2026-01-01T00:00:00Z"))
rc, out, _ = close(rec, d, "--word", "no-deploy")
check("close: a merged stage the watcher wrote is not written again",
      rc == 0 and log_calls(d, "orch") == [["--orch", "orch-x", "stage", "item-3", "shipped"]]
      and one_entry(rec, "close", "no-deploy deliverable-1"))

d, repo, rec = seed_close("cl3", orchestrator=False)
rc, out, _ = close(rec, d, "--word", "merged")
check("close: with no orchestrator, no stage call, and the close ends",
      rc == 0 and log_calls(d, "orch") == [] and has(out, "ok stage-merged: skipped")
      and one_entry(rec, "close", "merged deliverable-1"))

d, repo, rec = seed_close("cl4")
rc, out, _ = close(rec, d, "--word", "deployed",
                   STUB_SPEND_OUT="FAIL results: %s: gh: no\nwritten to state.json\n" % PR_URL, STUB_SPEND_EXIT="1")
check("close: a results failure is logged and the close goes on",
      rc == 0 and ("FAIL results: %s: gh: no" % PR_URL) in section(out, "results")
      and one_entry(rec, "close", "deployed deliverable-1"))

d, repo, rec = seed_close("cl5")
rc, out, _ = close(rec, d, "--word", "deployed", STUB_SPEND_OUT="no transcripts\n", STUB_SPEND_EXIT="1")
check("close: a spend failure stops the close at spend",
      rc == 1 and has(out, "FAIL spend:") and (wclose(rec).get("failed") or {}).get("step") == "spend"
      and (wclose(rec).get("failed") or {}).get("session") is None)
check("close: no step after the failed one runs or writes",
      not has(out, "ok worktrees:") and not has(out, "ok restore:") and not entries_of(rec, "close")
      and deliverable(rec).get("checkout_restored") is None and not wclose(rec).get("ended_at")
      and "spend" not in (wclose(rec).get("done") or []))
check("close: ship ran before the failed spend", state(rec)["run"].get("run_state") == "complete")

d, repo, rec = seed_close("cl6")
rc, out, _ = close(rec, d, "--word", "deployed", STUB_ORCH_EXIT="1")
check("close: a failed stage call stops the close before ship",
      rc == 1 and (wclose(rec).get("failed") or {}).get("step") == "stage-merged"
      and state(rec)["run"].get("run_state") == "delivered" and issue_calls(d, "view") == [])
rc, out, _ = close(rec, d)
check("close: a rerun clears failed and ends the close from the record",
      rc == 0 and wclose(rec).get("failed") is None and bool(wclose(rec).get("ended_at"))
      and state(rec)["run"].get("run_state") == "complete" and len(issue_calls(d, "close")) == 1)

d, repo, rec = seed_close("cl7")
rc, out, _ = close(rec, d, "--word", "deployed", STUB_GH_ISSUE_EXIT="1")
check("close: a failed issue read stops the close at issues, after ship",
      rc == 1 and (wclose(rec).get("failed") or {}).get("step") == "issues"
      and state(rec)["run"].get("run_state") == "complete" and log_calls(d, "spend") == [])
rc, out, _ = close(rec, d)
check("close: the rerun closes the issue once and runs no done step again",
      rc == 0 and len(issue_calls(d, "close")) == 1
      and [c[2:] for c in log_calls(d, "orch")].count(["stage", "item-3", "shipped"]) == 1)

d, repo, rec = seed_close("cl8")
wt = os.path.join(rec, "worktrees", "alpha")
g(repo, "worktree", "add", "-q", wt, "-b", "crew/%s/alpha" % SLUG)
write(os.path.join(wt, "dirty.txt"), "x\n")
write(os.path.join(rec, "worktrees.json"), json.dumps({"ic-alpha-r1": {
    "worktree": wt, "branch": "crew/%s/alpha" % SLUG, "session_ids": [SESSION], "orphaned": False}}))
rc, out, _ = close(rec, d, "--word", "deployed")
check("close: a failed worktree removal stops the close: no say, no restore, no entry",
      rc == 1 and has(out, "FAIL worktrees:") and (wclose(rec).get("failed") or {}).get("step") == "worktrees"
      and not has(out, "ok say:") and not has(out, "ok restore:")
      and deliverable(rec).get("checkout_restored") is None and not entries_of(rec, "close"))
os.remove(os.path.join(wt, "dirty.txt"))
rc, out, _ = close(rec, d)
check("close: the rerun removes the worktree and ends", rc == 0 and not os.path.isdir(wt) and wt_json(rec) == {})

d, repo, rec = seed_close("cl9", kind="review")
before = raw(os.path.join(rec, "state.json"))
rc, out, err_ = close(rec, d, "--word", "merged")
check("close: a review run is refused with exit 2 and no write",
      rc == 2 and raw(os.path.join(rec, "state.json")) == before and log_calls(d, "gh") == [])

d, repo, rec = seed_close("cl10", merged=False)
before = raw(os.path.join(rec, "state.json"))
rc, out, _ = close(rec, d, "--word", "deployed")
check("close: a deploy word with no merge seen is refused with exit 2 and no write",
      rc == 2 and raw(os.path.join(rec, "state.json")) == before)
rc, out, _ = close(rec, d)
check("close: no word and no close in the record is a usage error", rc == 2)
rc, out, _ = close(rec, d, "--word", "principal")
check("close: the principal's word with no merge closes the run and no issue",
      rc == 0 and state(rec)["run"].get("run_state") == "complete" and issue_calls(d, "view") == []
      and has(out, "ok issues: skipped") and one_entry(rec, "close", "principal deliverable-1"))
rc, out, _ = close(rec, d, "--word", "bogus")
check("close: an unknown word is a usage error", rc == 2)

d, repo, rec = seed_close("clword")
rc, out, _ = close(rec, d, "--word", "deployed", STUB_ORCH_EXIT="1")
before = raw(os.path.join(rec, "state.json"))
rc, out, err_ = close(rec, d, "--word", "no-deploy")
check("close: a rerun with a word that differs from the recorded word is a usage error with no write",
      rc == 2 and "the record holds a close with the word deployed" in err_
      and raw(os.path.join(rec, "state.json")) == before)

d, repo, rec = seed_close("clissue", issues=("o/r#5 (the login bug)", "o/r#6"))
rc, out, _ = close(rec, d, "--word", "deployed")
check("close: an Issue line with text after the reference fails the issues step and names the line",
      rc == 1 and any(x.startswith("FAIL issues:") and "o/r#5 (the login bug)" in x for x in lines(out))
      and (wclose(rec).get("failed") or {}).get("step") == "issues" and issue_calls(d, "close") == [])

d, repo, rec = seed_close("clfailw")
rc, out, _ = step("close", rec, "--word", "deployed", script=S_WRAP, log=d, STUB_ORCH_EXIT="1",
                  STUB_RECORD_FAIL="window.close.failed {")
check("close: a failed write of failed prints a FAIL line that says the failure was not recorded",
      rc == 1 and has(out, "FAIL stage-merged:")
      and any(x.startswith("FAIL close:") and "not recorded" in x and "stage-merged" in x for x in lines(out))
      and wclose(rec).get("failed") is None)


def seed_slice_close(name):
    """A goal record with two parallel slices, and both slice records at their merge."""
    d, repo, bare = make_repo(name)
    root = os.path.join(d, "root")
    goal = os.path.join(root, "gx")
    rec_call(goal, "init", "the goal", "gx", SESSION, "--path", "change")
    args = []
    for sid in ("s1", "s2"):
        entry = {"id": sid, "record": "gx-" + sid, "reason": "slice " + sid, "stacks_on": None,
                 "package": {"id": "p-" + sid, "deliverable": "d1", "band": "standard",
                             "file_set": ["src/%s.py" % sid], "acceptance_criterion": "true"}}
        args += ["slice", "add", json.dumps(entry), "--then"]
    rec_call(goal, *(args + ["step", "plan", "--detail", "slices"]))
    recs = {}
    for sid in ("s1", "s2"):
        r = os.path.join(root, "gx-" + sid)
        rec_call(r, "init", "the goal", "gx-" + sid, SESSION)
        rec_call(r, "run", "set", "repo", json.dumps(repo))
        rec_call(r, "run", "set", "goal", json.dumps("gx"))
        rec_call(r, "run", "set", "slice", json.dumps(sid))
        rec_call(r, "deliverable", "add", json.dumps({"id": "d1", "branch": "crew/gx-%s/d1" % sid, "state": "pr-opened",
                                                     "pr_url": PR_URL}))
        rec_call(r, "run", "state", "delivered")
        rec_call(r, "run", "set", "window", json.dumps({"merged_seen": "2026-01-01T00:00:00Z"}))
        write(os.path.join(r, "charter.md"), "Goal: x\nIssue: o/r#9\n")
        recs[sid] = r
    return d, recs


d, recs = seed_slice_close("cl11")
rc, out, _ = close(recs["s1"], d, "--word", "deployed")
check("close: a slice that is not the last closes no issue",
      rc == 0 and issue_calls(d, "view") == [] and "ok issues: skipped, not the last slice" in lines(out)
      and state(recs["s1"])["run"].get("run_state") == "complete" and one_entry(recs["s1"], "close", "deployed d1"))
rc, out, _ = close(recs["s2"], d, "--word", "deployed")
check("close: the last slice closes the issue",
      rc == 0 and [c[2] for c in issue_calls(d, "close")] == ["9"]
      and state(recs["s2"])["run"].get("run_state") == "complete")


# The listeners step of close: a process whose working directory is the run's fails the step.
def lsof_env(*procs):
    return {"STUB_LSOF": json.dumps([list(p) for p in procs])}


d, repo, rec = seed_close("cl12")
os.makedirs(os.path.join(repo, "web"))
ours = (4101, "node", os.path.join(repo, "web"))
theirs = (4102, "postgres", HOME)
rc, out, _ = close(rec, d, "--word", "deployed", **lsof_env(ours, theirs))
fail_line = [x for x in lines(out) if x.startswith("FAIL listeners:")]
check("close: a listener whose cwd is in the run checkout fails the listeners step and names it",
      rc == 1 and len(fail_line) == 1 and "4101" in fail_line[0] and "node" in fail_line[0]
      and os.path.join(repo, "web") in fail_line[0])
check("close: the FAIL line does not name a listener outside the run",
      len(fail_line) == 1 and "4102" not in fail_line[0] and "postgres" not in fail_line[0])
check("close: the listeners failure is held with step listeners, and the close stops there",
      (wclose(rec).get("failed") or {}).get("step") == "listeners"
      and "4101" in ((wclose(rec).get("failed") or {}).get("error") or "")
      and "listeners" not in (wclose(rec).get("done") or []) and not has(out, "ok worktrees:")
      and not wclose(rec).get("ended_at"))
rc, out, _ = close(rec, d, **lsof_env(ours, theirs))
check("close: the rerun after a listeners failure passes the step and prints the list",
      rc == 0 and has(out, "ok listeners:") and any("4101" in x for x in section(out, "listeners"))
      and bool(wclose(rec).get("ended_at")) and wclose(rec).get("failed") is None
      and "listeners" in (wclose(rec).get("done") or []))

d, repo, rec = seed_close("cl13")
rc, out, _ = close(rec, d, "--word", "deployed", **lsof_env(theirs))
check("close: a listener outside the run passes the listeners step and is printed",
      rc == 0 and has(out, "ok listeners:") and any("4102" in x for x in section(out, "listeners"))
      and bool(wclose(rec).get("ended_at")))

d, repo, rec = seed_close("cl14")
rc, out, _ = close(rec, d, "--word", "deployed", **lsof_env((4103, "vite", rec)))
check("close: a listener whose cwd is the record dir fails the listeners step",
      rc == 1 and any(x.startswith("FAIL listeners:") and "4103" in x for x in lines(out)))

d, repo, rec = seed_close("cl16")
rc, out, _ = close(rec, d, "--word", "deployed", **lsof_env((os.getpid(), "claude", repo)))
check("close: a listener that is an ancestor of the close (the session that runs it) passes the listeners step",
      rc == 0 and has(out, "ok listeners:") and bool(wclose(rec).get("ended_at")))

# A Claude Code session lists its version as its command; its args start with `claude`.
def claude_session(repo):
    return (4104, "2.1.337", repo, "claude --name x --session-id s1 --model opus")


d, repo, rec = seed_close("cl17")
rc, out, _ = close(rec, d, "--word", "deployed", **lsof_env(claude_session(repo)))
check("close: a Claude Code session whose cwd is in the run checkout passes the listeners step",
      rc == 0 and has(out, "ok listeners:") and bool(wclose(rec).get("ended_at")))
d, repo, rec = seed_close("cl18")
rc, out, _ = close(rec, d, "--word", "deployed", **lsof_env(claude_session(repo), (4105, "node", repo, "node server.js")))
fail_line = [x for x in lines(out) if x.startswith("FAIL listeners:")]
check("close: beside a Claude Code session, a listener that is not Claude Code still fails the step",
      rc == 1 and len(fail_line) == 1 and "4105" in fail_line[0] and "4104" not in fail_line[0])

d, repo, bare, rec, bodyfile = seed_handover("cl15", orchestrator=False)
rc, out, _ = step("cleanup", rec, "deliverable-1", log=d, **lsof_env(ours[:2] + (repo,)))
check("cleanup: a listener in the run checkout only prints, and the listeners step passes",
      has(out, "ok listeners:") and not has(out, "FAIL listeners:"))


# --- the bot's round: pr-comments-r1 ---------------------------------------

# Item 2: a path that git quotes (non-ASCII, a space) still matches the file set.
NASTY = "src/é ü.py"
d, repo, _ = make_repo("q1", remote=False)
qbase = g(repo, "rev-parse", "HEAD")
g(repo, "switch", "-q", "-c", DEL_BRANCH)
rec = make_record(d, repo, checkout=repo, packages=[
    {"id": "p1", "deliverable": "deliverable-1", "territory": "alpha", "state": "in-flight",
     "file_set": [NASTY, "tests/ö.py"], "ic_name": None, "base": qbase}],
    deliverables=[{"id": "deliverable-1", "branch": DEL_BRANCH, "base": qbase, "state": "in-flight",
                   "pr_url": None, "checkout_branch": "main", "checkout_restored": None}])
commit(repo, NASTY, "x = 1\n", "add a quoted name")
rc, out, _ = step("verify", rec, "p1", "--no-suite")
check("a committed file with a quoted name in the file set passes file-set",
      rc == 0 and "ok file-set: 1 files, all in the file set" in lines(out))
write(os.path.join(repo, "tests", "ö.py"), "untracked\n")
rc, out, _ = step("verify", rec, "p1", "--no-suite")
check("an untracked file with a quoted name in the set fails clean-tree under its real name",
      rc == 1 and any(x.startswith("FAIL clean-tree:") and "tests/ö.py" in x for x in lines(out)))
os.remove(os.path.join(repo, "tests", "ö.py"))
write(os.path.join(repo, "notes ä.txt"), "mine\n")
rc, out, _ = step("verify", rec, "p1", "--no-suite")
check("an untracked quoted name outside the set is reported under its real name",
      rc == 0 and "notes ä.txt" in section(out, "untracked"))
os.remove(os.path.join(repo, "notes ä.txt"))
commit(repo, "stray é.py", "y\n", "stray")
rc, out, _ = step("verify", rec, "p1", "--no-suite")
check("a committed quoted name outside the set is named in FAIL file-set",
      rc == 1 and any(x.startswith("FAIL file-set:") and "stray é.py" in x for x in lines(out)))

# Item 3: a bad --start-point in the held case writes nothing.
d, repo, _ = make_repo("sp1", remote=False)
rec = make_record(d, repo)
before = raw(os.path.join(rec, "state.json"))
rc, out, _ = step("branch", rec, "deliverable-1", "--held", "--start-point", "no-such-ref")
check("a held call with a bad --start-point is FAIL start-point, exit 1", rc == 1 and has(out, "FAIL start-point:"))
check("a bad --start-point writes no worktrees.json and no state",
      wt_json(rec) is None and raw(os.path.join(rec, "state.json")) == before
      and len(worktree_paths(repo)) == 1)
rc, out, _ = step("branch", rec, "deliverable-1", "--held", "--start-point", "main")
check("a rerun with a good --start-point cuts the worktree",
      rc == 0 and os.path.isdir(os.path.join(rec, "worktrees", "deliverable-1")))

# Item 4: the restore failure path.
d, repo, bare, rec, bodyfile = seed_handover("rf1", orchestrator=False)
rc, out, _ = step("cleanup", rec, "deliverable-1", log=d, STUB_GIT_REFUSE="main")
cr = deliverable(rec).get("checkout_restored")
check("a failed switch back is FAIL restore, exit 1", rc == 1 and has(out, "FAIL restore: switch to main failed"))
check("a failed switch back writes the sentence to checkout_restored",
      isinstance(cr, str) and cr.startswith("switch to main failed"))
check("step log: a failed restore writes no cleanup entry", not entries_of(rec, "cleanup"))
d, repo, bare, rec, bodyfile = seed_handover("rf2", orchestrator=False)
rc, out, _ = step("cleanup", rec, "deliverable-1", script=S_WRAP, log=d, STUB_GIT_REFUSE="main",
                  STUB_RECORD_FAIL="checkout_restored")
check("a failed switch back whose sentence write fails says so in its FAIL line",
      rc == 1 and any(x.startswith("FAIL restore: switch to main failed") and "was not recorded" in x
                      for x in lines(out)))

# Items 5: a rerun after a failed deliver write reuses the open PR.
d, repo, bare, rec, bodyfile = seed_handover("pr1", orchestrator=False)
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d,
                  script=S_WRAP, STUB_RECORD_FAIL="deliver")
check("a failed deliver write leaves one created PR and exit 1",
      rc == 1 and has(out, "FAIL deliver:") and len(creates(d)) == 1)
rc, out, _ = step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", log=d,
                  script=S_WRAP, STUB_GH_OPEN=PR_URL)
check("the rerun reuses the open PR and calls gh pr create no second time",
      rc == 0 and ("ok pr: already open " + PR_URL) in lines(out) and len(creates(d)) == 1)
check("the rerun delivers with the open PR's url",
      deliverable(rec).get("state") == "pr-opened" and deliverable(rec).get("pr_url") == PR_URL)

# Item 6: a criterion that edits a tracked file at the red commit.
d, repo, rec, base = seed_verify("rd1")
red = commit(repo, "tests/test_a.py", "test\n", "red test")
commit(repo, "src/a.py", "x = 1\n", "fix")
crit = "if [ ! -f src/a.py ]; then echo edit >> README; fi; test -f src/a.py"
rc, out, _ = step("verify", rec, "p1", "--criterion", crit, "--no-suite", "--red", red)
check("a criterion that edits a tracked file at the red commit still passes the red check",
      rc == 0 and any(x.startswith("ok red:") for x in lines(out)))
check("the red step and the red evidence name the edited file",
      any(x.startswith("ok red:") and "README" in x for x in lines(out))
      and any("README" in x for x in section(out, "red")))
check("the edit does not reach the branch: the tree is clean and the branch is back",
      g(repo, "status", "--porcelain") == "" and g(repo, "branch", "--show-current") == DEL_BRANCH
      and raw(os.path.join(repo, "README")) == b"hello\n")

# Item 9: an id with / or .. is a usage error.
d, repo, _ = make_repo("id1")
rec = make_record(d, repo)
before = raw(os.path.join(rec, "state.json"))
for bad in ("../x", "a/b", ".."):
    rc, out, err = step("branch", rec, bad, "--held", "--start-point", "main")
    check("branch with the id %s is a usage error that runs nothing" % bad,
          rc == 2 and "deliverable id" in err and wt_json(rec) is None
          and raw(os.path.join(rec, "state.json")) == before and len(worktree_paths(repo)) == 1)
rc, out, err = step("branch", rec, "deliverable-1", "--territory", "..=ic-x")
check("branch with the territory slug .. is a usage error", rc == 2 and "--territory" in err)
rc, out, err = step("hand-over", rec, "a/b", "--local")
check("hand-over with the id a/b is a usage error", rc == 2 and "deliverable id" in err)
rc, out, err = step("cleanup", rec, "../x")
check("cleanup with the id ../x is a usage error", rc == 2 and "deliverable id" in err)

# A bad --branch name is a usage error that writes nothing.
rc, out, err = step("branch", rec, "deliverable-1", "--branch", "bad name~")
check("branch with an invalid --branch name is a usage error that writes nothing",
      rc == 2 and raw(os.path.join(rec, "state.json")) == before and g(repo, "branch", "--show-current") == "main")

# Item 10: cleanup's already-gone branch.
d, repo, bare, rec, bodyfile = seed_handover("ag1", orchestrator=False, held_ic=True)
icwt = os.path.join(rec, "worktrees", "alpha")
g(repo, "worktree", "remove", icwt)
rc, out, _ = step("cleanup", rec, "deliverable-1", log=d)
check("a worktree removed outside the script is already gone, and its entry is deleted",
      rc == 0 and ("ok worktree-remove: %s: already gone" % icwt) in lines(out) and wt_json(rec) == {})

# A rerun of launch-check writes no decision, the same base, and one more step entry.
d, repo, _ = make_repo("lr1")
rec = make_record(d, repo)
step("launch-check", rec)
rc, out, _ = step("launch-check", rec)
check("a launch-check rerun writes no decisions.md and keeps the base",
      rc == 0 and raw(os.path.join(rec, "decisions.md")) is None and state(rec)["run"].get("worktree_base") == rec)
check("step log: a launch-check rerun writes a second entry",
      [x["detail"] for x in entries_of(rec, "launch-check")] == [rec, rec])


# --- park and unpark: spec A1, A1b, plan review F1, F2, F3, F5 ---------------

import time

PARK_ROOT = os.path.join(T, "crew-root")
ORCH_NAME, ITEM = "o1", "i1"
OLD = "sess-old"
WAITER = "waiter-sid"
OLD_TAB = "tmux:%1"
WAITER_TAB = "tmux:%9"
SETTINGS_OUT = '{"statusLine": {"type": "command", "command": "wrap"}}'

# One log, calls.log, for the three stubs, so the order of calls shows.
CALL_LOG = """import json, os, sys
def log(tool):
    with open(os.path.join(os.environ["STUB_LOG"], "calls.log"), "a") as f:
        f.write(json.dumps([tool] + sys.argv[1:]) + "\\n")
"""

LAUNCHER_STUB = CALL_LOG + """import time
log("launcher")
args = sys.argv[1:]
def opt(name, default=None):
    return args[args.index(name) + 1] if name in args else default
if args[0] == "window":
    with open(os.path.join(os.environ["STUB_LOG"], "window-sid"), "w") as f:
        f.write(str(os.getsid(0)))
    time.sleep(float(os.environ.get("STUB_WINDOW_SLEEP", "0")))
    code = int(os.environ.get("STUB_WINDOW_EXIT", "0"))
    if code:
        sys.stderr.write("launcher: the tab did not open\\n")
        sys.exit(code)
    print(json.dumps({"session_name": opt("--name"), "model": opt("--model", "opus"),
                      "terminal": opt("--terminal", "tmux"), "tab": "%s",
                      "tab_group": opt("--group"), "session_id": "%s", "cwd": opt("--cwd")}))
if args[0] == "find":
    code = int(os.environ.get("STUB_FIND_EXIT", "0"))
    if code:
        sys.stderr.write("launcher: ps failed\\n")
        sys.exit(code)
    for line in os.environ.get("STUB_FIND_OUT", "").split("|"):
        if line:
            print(line)
sys.exit(0)
""" % (WAITER_TAB, WAITER)

USAGE_STUB = CALL_LOG + """log("usage")
code = int(os.environ.get("STUB_USAGE_EXIT", "0"))
if code:
    sys.stderr.write("crew-usage: no wrapper\\n")
    sys.exit(code)
print(%r)
""" % SETTINGS_OUT

ORCH_STUB = CALL_LOG + """import time
time.sleep(float(os.environ.get("STUB_ORCH_SLEEP", "0")))
log("orch")
fail = os.environ.get("STUB_ORCH_FAIL_ON")
if fail and fail in " ".join(sys.argv[1:]):
    sys.stderr.write("crew-orch: stub failure\\n")
    sys.exit(1)
"""


def make_park_plugin(name, record_wrapper=False):
    script = make_plugin(name, record_wrapper=record_wrapper)
    orch_dir = os.path.join(T, name, "skills", "orchestrator", "scripts")
    write(os.path.join(orch_dir, "launcher.py"), LAUNCHER_STUB)
    write(os.path.join(orch_dir, "crew-usage.py"), USAGE_STUB)
    write(os.path.join(orch_dir, "crew-orch.py"), ORCH_STUB)
    return script


SP = make_park_plugin("plugin-park")
SP_WRAP = make_park_plugin("plugin-park-wrap", record_wrapper=True)
PARK_MD = os.path.join(T, "plugin-park", "skills", "project-lead", "references", "park.md")


def launch_item(repo, **over):
    launch = {"session_name": "pl-1", "repo": "o/r", "worktree": repo, "branch": "b", "base": "origin/main",
              "model": "sonnet", "terminal": "tmux", "tab": OLD_TAB, "tab_group": "grp", "session_id": OLD}
    launch.update(over)
    return launch


def write_orch(launch, name=ORCH_NAME):
    path = os.path.join(PARK_ROOT, "orchestrators", name, "orchestrator.json")
    write(path, json.dumps({"name": name, "items": {ITEM: {"id": ITEM, "launch": launch}}}, indent=2) + "\n")
    return path


def seed_park(name, orchestrator=True, launch=None, run=None):
    """A repo, its record with run.orchestrator, and the orchestrator item. Return (d, repo, rec)."""
    d, repo, _ = make_repo(name, remote=False)
    extra = dict(run or {})
    if orchestrator:
        extra["orchestrator"] = {"name": ORCH_NAME, "item": ITEM}
    rec = make_record(d, repo, run=extra)
    write_orch(launch if launch is not None else launch_item(repo))
    logd = os.path.join(d, "logs")
    os.makedirs(logd)
    return d, repo, rec, logd


def park(rec, logd, *args, session=OLD, script=SP, **extra):
    return step("park", rec, *args, script=script, log=logd, CLAUDE_CODE_SESSION_ID=session,
                CREW_RECORD_ROOT=PARK_ROOT, **extra)


def unpark(rec, logd, *args, session=OLD, script=SP, **extra):
    return step("unpark", rec, *args, script=script, log=logd, CLAUDE_CODE_SESSION_ID=session,
                CREW_RECORD_ROOT=PARK_ROOT, **extra)


def park_log(rec):
    path = os.path.join(rec, "park", "park.log")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return f.read().splitlines()


def wait_helper(rec, seconds=20):
    """Wait for the helper's last line, `<time> end`. Return True when it came."""
    stop_at = time.time() + seconds
    while time.time() < stop_at:
        if any(line.endswith(" end") for line in park_log(rec)):
            return True
        time.sleep(0.1)
    return False


def calls(logd, tool=None):
    found = log_calls(logd, "calls")
    return [c for c in found if tool is None or c[0] == tool]


def stops(logd):
    return [c[1:] for c in calls(logd, "launcher") if c[1] == "stop"]


def windows(logd):
    return [c[1:] for c in calls(logd, "launcher") if c[1] == "window"]


def opt_of(argv, name):
    return argv[argv.index(name) + 1] if name in argv else None


def run_of(rec):
    return state(rec)["run"]


def wait_waiter(rec, seconds=20):
    """Wait until the helper has written run.park.waiter. Return True when it came."""
    stop_at = time.time() + seconds
    while time.time() < stop_at:
        if ((run_of(rec).get("park") or {}).get("waiter") or {}).get("session_id"):
            return True
        time.sleep(0.05)
    return False


def finds(logd):
    return [c[1:] for c in calls(logd, "launcher") if c[1] == "find"]


def orch_sets(logd):
    return [c[1:] for c in calls(logd, "orch")]


def item_set(key, value):
    return ["--orch", ORCH_NAME, "item", ITEM, "set", key, json.dumps(value)]


PARK_KEYS = {"reason", "by", "at", "until", "next", "from_session", "prompt", "waiter"}
NEXT = "Run the plan review of round 2."

# Usage errors: exit 2, no park, no call.
d, repo, rec, logd = seed_park("park-usage")
for label, args in (("a bad --reason", ["--reason", "nap", "--next", NEXT]),
                    ("pause with no --by", ["--reason", "pause", "--next", NEXT]),
                    ("usage with --by", ["--reason", "usage", "--by", "ann", "--next", NEXT]),
                    ("no --next", ["--reason", "usage"]),
                    ("no --reason", ["--next", NEXT]),
                    ("--until not an integer", ["--reason", "usage", "--next", NEXT, "--until", "soon"]),
                    ("a negative --delay", ["--reason", "usage", "--next", NEXT, "--delay", "-1"]),
                    ("the removed --name flag", ["--reason", "usage", "--next", NEXT, "--name", "x"])):
    rc, out, err = park(rec, logd, *args)
    check("park with %s exits 2 and writes no park" % label,
          rc == 2 and run_of(rec).get("park") is None and not calls(logd))

# Refusals: exit 1, one FAIL park line, nothing written, no call.
rc, out, err = park(os.path.join(T, "no-such-record"), logd, "--reason", "usage", "--next", NEXT)
check("park with no record exits 1 with FAIL park", rc == 1 and has(out, "FAIL park:"))


def refused_park(label, rec, logd, **extra):
    before = raw(os.path.join(rec, "state.json"))
    rc, out, err = park(rec, logd, "--reason", "usage", "--next", NEXT, "--delay", "0", **extra)
    check("park %s exits 1 with FAIL park, writes nothing and calls nothing" % label,
          rc == 1 and has(out, "FAIL park:") and raw(os.path.join(rec, "state.json")) == before
          and not calls(logd) and not os.path.exists(os.path.join(rec, "park", "park.log")))


d, repo, rec, logd = seed_park("park-no-orch", orchestrator=False)
refused_park("with no orchestrator", rec, logd)
rc, out, err = park(rec, logd, "--reason", "usage", "--next", NEXT)
check("the no-orchestrator refusal names the orchestrator", "orchestrator" in out)
d, repo, rec, logd = seed_park("park-set")
rec_call(rec, "run", "set", "park", json.dumps({"reason": "usage", "at": "x", "from_session": "s", "waiter": None}))
refused_park("with a park already set", rec, logd)
d, repo, rec, logd = seed_park("park-dirty")
write(os.path.join(repo, "new.txt"), "work\n")
refused_park("with a dirty tree", rec, logd)
d, repo, rec, logd = seed_park("park-other-wt", launch=launch_item("/somewhere/else"))
refused_park("when run.repo differs from launch.worktree", rec, logd)
d, repo, rec, logd = seed_park("park-no-tab")
write_orch(launch_item(repo, tab=None))
refused_park("when the item has no launch.tab", rec, logd)
d, repo, rec, logd = seed_park("park-no-orch-file")
os.remove(os.path.join(PARK_ROOT, "orchestrators", ORCH_NAME, "orchestrator.json"))
refused_park("when the orchestrator record is missing", rec, logd)

# A park that runs to the end.
d, repo, rec, logd = seed_park("park-good")
rc, out, err = park(rec, logd, "--reason", "usage", "--until", "1767000000", "--next", NEXT, "--delay", "0")
check("park exits 0 and prints the helper line", rc == 0 and has(out, "ok helper: started pid"))
p = run_of(rec).get("park") or {}
prompt = os.path.join(rec, "park", "prompt-1.md")
check("run.park has exactly the eight keys", set(p) == PARK_KEYS)
check("run.park: reason usage, by usage, until, next, from_session the old session, prompt-1",
      p.get("reason") == "usage" and p.get("by") == "usage" and p.get("until") == 1767000000
      and p.get("next") == NEXT and p.get("from_session") == OLD and p.get("prompt") == prompt)
check("the helper ends", wait_helper(rec))
seq = [c[0] + ":" + (c[1] if c[0] == "launcher" else c[-2] if c[0] == "orch" else c[1]) for c in calls(logd)]
check("the order is settings, window, launch.tab, launch.session_id, stop",
      seq == ["usage:settings", "launcher:window", "orch:launch.tab", "orch:launch.session_id", "launcher:stop"])
check("crew-usage.py settings runs with --cwd run.repo", calls(logd, "usage") == [["usage", "settings", "--cwd", repo]])
w = (windows(logd) or [[]])[0]
check("window gets the name, the cwd, the prompt file, the model, the group, the terminal and --settings",
      opt_of(w, "--name") == "pl-1" and opt_of(w, "--cwd") == repo and opt_of(w, "--prompt-file") == prompt
      and opt_of(w, "--model") == "sonnet" and opt_of(w, "--group") == "grp" and opt_of(w, "--terminal") == "tmux"
      and opt_of(w, "--settings") == SETTINGS_OUT)
check("window gets neither --full nor --lean, so the waiter keeps the user's plugins: a wake makes it the project lead",
      "--full" not in w and "--lean" not in w)
waiter = (run_of(rec).get("park") or {}).get("waiter") or {}
check("run.park.waiter is the launcher output",
      {k: waiter.get(k) for k in ("name", "session_id", "tab", "terminal", "tab_group", "model")}
      == {"name": "pl-1", "session_id": WAITER, "tab": WAITER_TAB, "terminal": "tmux", "tab_group": "grp",
          "model": "sonnet"} and bool(waiter.get("started_at")))
check("the orchestrator item gets launch.tab and launch.session_id of the waiter",
      [c[1:] for c in calls(logd, "orch")] == [
          ["--orch", ORCH_NAME, "item", ITEM, "set", "launch.tab", json.dumps(WAITER_TAB)],
          ["--orch", ORCH_NAME, "item", ITEM, "set", "launch.session_id", json.dumps(WAITER)]])
check("stop targets the old tab with --name and --session-id of the old session",
      stops(logd) == [["stop", OLD_TAB, "--name", "pl-1", "--session-id", OLD]])
text_p = open(prompt).read() if os.path.exists(prompt) else ""
check("the prompt names the record dir, the goal slug and park.md's The waiter, absolute",
      rec in text_p and SLUG in text_p and os.path.normpath(PARK_MD) in text_p and "## The waiter" in text_p)
steps_logged = [line.split(" ")[2].rstrip(":") for line in park_log(rec) if len(line.split(" ")) > 2]
check("park.log has one ok line per step and ends with end",
      steps_logged == ["prompt", "settings", "window", "record", "orch", "orch", "wait", "stop"]
      and all(line.split(" ")[1] == "ok" for line in park_log(rec)[:-1]) and park_log(rec)[-1].endswith(" end"))
sid_file = os.path.join(logd, "window-sid")
check("the helper runs in its own session, not the caller's",
      os.path.exists(sid_file) and open(sid_file).read() != str(os.getsid(0)))
check("the run stays active", run_of(rec).get("run_state") == "active")
check("step log: park writes its entry with the reason", one_entry(rec, "park", "usage"))

# by: question is project-lead; pause is the --by value.
d, repo, rec, logd = seed_park("park-question")
rc, out, err = park(rec, logd, "--reason", "question", "--next", NEXT, "--delay", "0")
wait_helper(rec)
check("--reason question writes by project-lead and until null",
      rc == 0 and run_of(rec)["park"]["by"] == "project-lead" and run_of(rec)["park"]["until"] is None)
d, repo, rec, logd = seed_park("park-pause")
rc, out, err = park(rec, logd, "--reason", "pause", "--by", "ann", "--next", NEXT, "--delay", "0")
wait_helper(rec)
check("--reason pause writes by the --by value", rc == 0 and run_of(rec)["park"]["by"] == "ann")
check("step log: park --reason pause writes the entry pause", one_entry(rec, "park", "pause"))

# The call returns before the stop: the helper waits --delay seconds.
d, repo, rec, logd = seed_park("park-delay")
began = time.time()
rc, out, err = park(rec, logd, "--reason", "usage", "--next", NEXT, "--delay", "2")
took = time.time() - began
check("park with --delay 2 returns at once, before any stop", rc == 0 and took < 1.5 and not stops(logd))
check("the helper stops the old session after the delay", wait_helper(rec) and len(stops(logd)) == 1)

# A wake during the delay: the helper reads the record again before it stops the old session.
d, repo, rec, logd = seed_park("park-delay-old-woke")
rc, out, err = park(rec, logd, "--reason", "usage", "--next", NEXT, "--delay", "3")
got_waiter = wait_waiter(rec)
rc2, out2, err2 = unpark(rec, logd, session=OLD, STUB_FIND_OUT=OLD_TAB + " name")
wait_helper(rec)
check("the old session unparks during the delay: the helper stops nothing more, and logs it",
      rc == 0 and got_waiter and rc2 == 0 and stops(logd) == [["stop", WAITER_TAB, "--session-id", WAITER]]
      and any(" ok stop: skipped" in x and OLD in x for x in park_log(rec)))
d, repo, rec, logd = seed_park("park-delay-waiter-woke")
rc, out, err = park(rec, logd, "--reason", "usage", "--next", NEXT, "--delay", "3")
got_waiter = wait_waiter(rec)
rc2, out2, err2 = unpark(rec, logd, session=WAITER)
wait_helper(rec)
check("the waiter unparks during the delay: the helper still stops the old session",
      rc == 0 and got_waiter and rc2 == 0 and stops(logd) == [["stop", OLD_TAB, "--name", "pl-1", "--session-id", OLD]])


# Failures roll the park back: the old session stays, no stop of it.
def rolled_back(label, name, step_name, waiter_stopped, script=SP, **extra):
    d, repo, rec, logd = seed_park(name)
    rc, out, err = park(rec, logd, "--reason", "usage", "--next", NEXT, "--delay", "0", script=script, **extra)
    ended = wait_helper(rec)
    r = run_of(rec)
    last = (r.get("parks") or [{}])[-1]
    want_stops = [["stop", WAITER_TAB, "--session-id", WAITER]] if waiter_stopped else []
    check("%s: run.park is null and run.parks ends with failed.step %s" % (label, step_name),
          rc == 0 and ended and r.get("park") is None and (last.get("failed") or {}).get("step") == step_name
          and bool(last["failed"].get("at")) and bool(last["failed"].get("error")) and last.get("from_session") == OLD)
    check("%s: the old session gets no stop%s" % (label, ", the waiter does" if waiter_stopped else ""),
          stops(logd) == want_stops)
    check("%s: park.log has a FAIL %s line" % (label, step_name),
          any(" FAIL %s:" % step_name in line for line in park_log(rec)))
    return logd


logd = rolled_back("a failed window", "park-fail-window", "window", False, STUB_WINDOW_EXIT="1")
check("a failed window: no orchestrator write", not calls(logd, "orch"))
logd = rolled_back("a failed settings call", "park-fail-settings", "settings", False, STUB_USAGE_EXIT="1")
check("a failed settings call: no window", not windows(logd))
rolled_back("a failed waiter write", "park-fail-waiter", "record", True, script=SP_WRAP,
            STUB_RECORD_FAIL="set park.waiter")

# The OSError path of the call: <record>/park is a plain file, so the helper cannot start.
d, repo, rec, logd = seed_park("park-fail-helper")
write(os.path.join(rec, "park"), "not a directory\n")
rc, out, err = park(rec, logd, "--reason", "usage", "--next", NEXT, "--delay", "0")
r = run_of(rec)
last = (r.get("parks") or [{}])[-1]
check("an OSError at the helper start exits 1 with FAIL helper, run.park null and failed.step helper",
      rc == 1 and has(out, "FAIL helper:") and r.get("park") is None
      and (last.get("failed") or {}).get("step") == "helper" and last.get("from_session") == OLD
      and not calls(logd))

# The waiter woke the run before a failed orch write: no rollback, the waiter stays, the old session stops.
d, repo, rec, logd = seed_park("park-fail-orch-woke")
rc, out, err = park(rec, logd, "--reason", "usage", "--next", NEXT, "--delay", "0",
                    STUB_ORCH_FAIL_ON="launch.tab", STUB_ORCH_SLEEP="2")
got_waiter = wait_waiter(rec)
rc2, out2, err2 = unpark(rec, logd, session=WAITER)
wait_helper(rec)
r = run_of(rec)
check("a failed orch write after the waiter woke: the waiter is not stopped, the old session is",
      rc == 0 and got_waiter and rc2 == 0 and stops(logd) == [["stop", OLD_TAB, "--name", "pl-1", "--session-id", OLD]])
check("a failed orch write after the waiter woke: run.parks holds one woke entry and no failed one",
      r.get("park") is None and len(r.get("parks") or []) == 1 and "failed" not in r["parks"][0]
      and r["parks"][0]["woke"]["session_id"] == WAITER)
rolled_back("a failed launch.tab write", "park-fail-tab", "orch", True, STUB_ORCH_FAIL_ON="launch.tab")
rolled_back("a failed launch.session_id write", "park-fail-sid", "orch", True, STUB_ORCH_FAIL_ON="launch.session_id")

# A wake during the window start: the waiter unparks before the helper's waiter write.
d, repo, rec, logd = seed_park("park-race-waiter")
rc, out, err = park(rec, logd, "--reason", "pause", "--by", "ann", "--next", NEXT, "--delay", "0",
                    STUB_WINDOW_SLEEP="2")
rc2, out2, err2 = unpark(rec, logd, "--by", "resume word", session=WAITER, STUB_WINDOW_SLEEP="2",
                         STUB_FIND_OUT=OLD_TAB + " name|" + WAITER_TAB + " name")
check("the waiter's early unpark exits 0 and clears run.park", rc == 0 and rc2 == 0 and run_of(rec).get("park") is None)
check("the helper ends", wait_helper(rec))
r = run_of(rec)
check("after the early wake the helper writes no run.park and no waiter into it",
      r.get("park") is None and len(r.get("parks") or []) == 1 and r["parks"][0].get("waiter") is None)
check("after the early wake the waiter's unpark is the one writer of the item: the waiter's id and tab",
      orch_sets(logd) == [item_set("launch.session_id", WAITER), item_set("launch.tab", WAITER_TAB)])
check("the early unpark finds the tab by the session name, the caller's id and the terminal",
      finds(logd) == [["find", "pl-1", "--session-id", WAITER, "--terminal", "tmux"]])
check("after the early wake the stop still targets the old session, and only it",
      stops(logd) == [["stop", OLD_TAB, "--name", "pl-1", "--session-id", OLD]])

# Another session unparks before the waiter write: the helper stops the waiter, not the old session.
d, repo, rec, logd = seed_park("park-race-old")
rc, out, err = park(rec, logd, "--reason", "usage", "--next", NEXT, "--delay", "0", STUB_WINDOW_SLEEP="2")
rc2, out2, err2 = unpark(rec, logd, session=OLD)
wait_helper(rec)
check("an unpark by the old session before the waiter write: the helper stops the waiter only",
      rc == 0 and rc2 == 0 and stops(logd) == [["stop", WAITER_TAB, "--session-id", WAITER]]
      and run_of(rec).get("park") is None)
check("an unpark by the old session: the item never gets the waiter's tab",
      not any("launch.tab" in c and json.dumps(WAITER_TAB) in c for c in calls(logd, "orch")))

# unpark.
WAITER_OBJ = {"name": "pl-1", "session_id": WAITER, "tab": WAITER_TAB, "terminal": "tmux", "tab_group": "grp",
              "model": "sonnet", "started_at": "2026-11-25T10:00:01Z"}
PARK_OBJ = {"reason": "pause", "by": "ann", "at": "2026-11-25T10:00:00Z", "until": None, "next": NEXT,
            "from_session": OLD, "prompt": "/x/prompt-1.md", "waiter": WAITER_OBJ}

d, repo, rec, logd = seed_park("unpark-none")
before = raw(os.path.join(rec, "state.json"))
rc, out, err = unpark(rec, logd)
check("unpark with no park exits 0, says so and changes nothing",
      rc == 0 and has(out, "ok unpark: no park") and raw(os.path.join(rec, "state.json")) == before and not calls(logd))
check("step log: unpark with no park writes no entry", not entries_of(rec, "unpark"))
rc, out, err = unpark(os.path.join(T, "no-such-record"), logd)
check("unpark with no record exits 1", rc == 1)

d, repo, rec, logd = seed_park("unpark-foreign", run={"park": PARK_OBJ})
rc, out, err = unpark(rec, logd, "--by", "resume word", session=OLD,
                      STUB_FIND_OUT=WAITER_TAB + " name|" + OLD_TAB + " name")
r = run_of(rec)
last = (r.get("parks") or [{}])[-1]
woke = last.get("woke") or {}
check("unpark moves the park to run.parks with woke and sets run.park null",
      rc == 0 and r.get("park") is None and len(r.get("parks") or []) == 1
      and {k: v for k, v in last.items() if k != "woke"} == PARK_OBJ
      and woke.get("by") == "resume word" and woke.get("session_id") == OLD and bool(woke.get("at")))
check("unpark by another session stops the waiter by its id", stops(logd) == [["stop", WAITER_TAB, "--session-id", WAITER]])
check("step log: unpark writes its entry with the --by text", one_entry(rec, "unpark", "resume word"))
check("unpark by another session finds its tab, skips the waiter's tab, and writes its id and tab",
      finds(logd) == [["find", "pl-1", "--session-id", OLD, "--terminal", "tmux"]]
      and orch_sets(logd) == [item_set("launch.session_id", OLD), item_set("launch.tab", OLD_TAB)])

for label, extra in (("prints no line", {"STUB_FIND_OUT": ""}), ("fails", {"STUB_FIND_EXIT": "6"})):
    d, repo, rec, logd = seed_park("unpark-nofind-" + label.split()[0], run={"park": PARK_OBJ})
    rc, out, err = unpark(rec, logd, session=OLD, **extra)
    check("unpark when find %s writes a null tab with an ok orch line that says so" % label,
          rc == 0 and orch_sets(logd) == [item_set("launch.session_id", OLD), item_set("launch.tab", None)]
          and any(x.startswith("ok orch: set launch.tab null") and "no tab" in x for x in lines(out)))

d, repo, rec, logd = seed_park("unpark-self", run={"park": PARK_OBJ})
rc, out, err = unpark(rec, logd, session=WAITER)
check("the waiter's own unpark moves the park, stops nothing and writes the waiter's id and tab",
      rc == 0 and run_of(rec).get("park") is None and run_of(rec)["parks"][-1]["woke"]["session_id"] == WAITER
      and not stops(logd) and not finds(logd)
      and orch_sets(logd) == [item_set("launch.session_id", WAITER), item_set("launch.tab", WAITER_TAB)])
check("step log: unpark with no --by writes its entry with detail null", one_entry(rec, "unpark", None))

d, repo, rec, logd = seed_park("unpark-no-waiter", run={"park": dict(PARK_OBJ, waiter=None)})
rc, out, err = unpark(rec, logd, session=OLD)
check("unpark with waiter null stops nothing", rc == 0 and run_of(rec).get("park") is None and not stops(logd))

d, repo, rec, logd = seed_park("unpark-rerun", run={"park": PARK_OBJ})
rc, out, err = unpark(rec, logd, session=WAITER, script=SP_WRAP, STUB_RECORD_FAIL="set park null")
check("a failed run.park write exits 1 and leaves the park", rc == 1 and run_of(rec).get("park") == PARK_OBJ
      and len(run_of(rec).get("parks") or []) == 1)
check("step log: a failed run.park write writes no unpark entry", not entries_of(rec, "unpark"))
rc, out, err = unpark(rec, logd, session=WAITER, script=SP_WRAP)
check("the rerun appends no second entry and clears the park",
      rc == 0 and run_of(rec).get("park") is None and len(run_of(rec)["parks"]) == 1)
check("step log: the rerun writes the one unpark entry", one_entry(rec, "unpark", None))


# The park drill (A1b): one per reason; every seeded fact stays on disk.
def snapshot(rec):
    files = {}
    for root, dirs, names in os.walk(rec):
        dirs[:] = [x for x in dirs if os.path.join(root, x) != os.path.join(rec, "park")]
        for n in names:
            path = os.path.join(root, n)
            if n in ("state.json", "state.json.lock") or n.endswith(".tmp"):
                continue
            files[os.path.relpath(path, rec)] = raw(path)
    st = state(rec)
    # park and unpark write `park`, `parks` and their step log entries by design.
    st["run"] = {k: v for k, v in st["run"].items() if k not in ("park", "parks", "steps")}
    return files, st


for reason in ("usage", "pause", "question"):
    d, repo, rec, logd = seed_park("drill-" + reason, run={
        "plan_review": {"round": 1, "state": "started", "plans": ["p1"]},
        "review_pending": {"head": "abc123", "round": 1}})
    rec_call(rec, "package", "add", json.dumps({"id": "p1", "state": "in-flight", "territory": "code"}))
    write(os.path.join(rec, "plans", "p1.md"), "# Plan: p1\n")
    write(os.path.join(rec, "handover.md"), "# Handover\n\n## Standing words\n\nShip on green, said ann.\n")
    if reason == "question":
        rec_call(rec, "escalation", "add", "plan review cannot run (trigger 6)", "Codex is logged out: try again?")
    seeded = snapshot(rec)
    args = ["--reason", reason, "--next", NEXT, "--delay", "0"] + (["--by", "ann"] if reason == "pause" else [])
    rc, out, err = park(rec, logd, *args, session=OLD)
    ended = wait_helper(rec)
    seq = [c[1] for c in calls(logd, "launcher")]
    check("drill %s: park exits 0, window comes before stop" % reason,
          rc == 0 and ended and seq == ["window", "stop"])
    check("drill %s: stop targets session A, the old session" % reason,
          stops(logd) == [["stop", OLD_TAB, "--name", "pl-1", "--session-id", OLD]])
    before_unpark = len(stops(logd))
    rc, out, err = unpark(rec, logd, "--by", "the wake", session=WAITER)
    r = run_of(rec)
    check("drill %s: unpark as the waiter clears run.park and run.parks holds the park with woke" % reason,
          rc == 0 and r.get("park") is None and len(r.get("parks") or []) == 1
          and r["parks"][0].get("reason") == reason and r["parks"][0].get("woke", {}).get("session_id") == WAITER)
    check("drill %s: no stop targeted the waiter" % reason,
          not any(WAITER in c or WAITER_TAB in c for c in stops(logd)) and len(stops(logd)) == before_unpark)
    check("drill %s: every seeded fact is unchanged on disk" % reason, snapshot(rec) == seeded)


# --- slices: spec R12 to R18, the three runs of "Done when" -----------------
#
# A second stub `gh`, in its own bin directory, answers `gh stack` and keeps
# its PRs and stacks in one JSON file (STUB_GHS). It runs the real git for a
# rebase, an abort and a push, so the remote shows the result.

BIN_STACK = os.path.join(T, "bin-stack")
os.makedirs(BIN_STACK)
stub(os.path.join(BIN_STACK, "gh"), r'''import json, os, subprocess, sys
args = sys.argv[1:]
with open(os.path.join(os.environ["STUB_LOG"], "gh.log"), "a") as f:
    f.write(json.dumps(args) + "\n")
git_bin = os.environ["STUB_REAL_GIT"]
path = os.environ["STUB_GHS"]
try:
    with open(path) as f:
        db = json.load(f)
except (OSError, ValueError):
    db = {"next": 1, "prs": {}, "stacks": [], "links": [], "saved": None}
def save():
    with open(path, "w") as f:
        json.dump(db, f)
def git(*a):
    return subprocess.run([git_bin] + list(a), capture_output=True, text=True)
def current():
    return git("branch", "--show-current").stdout.strip()
def stack_of(branch):
    for s in db["stacks"]:
        if branch in s["branches"]:
            return s
    return None
def by_url(url):
    for b, p in db["prs"].items():
        if p["url"] == url:
            return b, p
    return None, None
def opt(name):
    return args[args.index(name) + 1] if name in args else None
def done(code=0, text=None, err=None):
    save()
    if text is not None:
        print(text)
    if err is not None:
        sys.stderr.write(err + "\n")
    sys.exit(code)
if args[:1] == ["stack"]:
    sub = args[1] if len(args) > 1 else ""
    if sub in ("--version", "-v"):
        done(text="gh stack version 0.3.0")
    if sub == "init":
        names = [a for a in args[2:] if not a.startswith("--") and a != opt("--base")]
        for b in names:
            if stack_of(b):
                done(5, err='branch "%s" already exists in a stack' % b)
        for b in names:
            if git("rev-parse", "--verify", "--quiet", "refs/heads/" + b).returncode != 0:
                git("branch", b)
        db["stacks"].append({"trunk": opt("--base") or "main", "branches": names})
        if current() != names[-1]:
            git("switch", "-q", names[-1])
        done(text="Adopted %d branches" % len(names))
    if sub == "add":
        cur, s = current(), stack_of(current())
        if not s or s["branches"][-1] != cur:
            done(1, err="the current branch is not the top of a stack")
        b = args[2]
        if git("rev-parse", "--verify", "--quiet", "refs/heads/" + b).returncode != 0:
            git("branch", b)
        s["branches"].append(b)
        git("switch", "-q", b)
        done(text='Adopted existing branch "%s" into the stack' % b)
    if sub == "view":
        cur = current()
        s = stack_of(cur)
        if not s:
            done(1, err='current branch "%s" is not part of a stack' % cur)
        done(text=json.dumps({"trunk": s["trunk"], "currentBranch": cur, "branches": [
            {"name": b, "head": git("rev-parse", b).stdout.strip(), "isMerged":
             db["prs"].get(b, {}).get("state") == "MERGED"} for b in s["branches"]]}))
    if sub == "unstack":
        s = stack_of(current())
        if s:
            db["stacks"].remove(s)
        done(text="unstacked")
    if sub == "rebase" and "--abort" in args:
        saved = db.get("saved")
        if git("rev-parse", "--verify", "--quiet", "REBASE_HEAD").returncode == 0 or os.path.isdir(
                git("rev-parse", "--git-path", "rebase-merge").stdout.strip()):
            git("rebase", "--abort")
        if saved:
            for b, sha in saved["heads"].items():
                if b == current():
                    git("reset", "-q", "--hard", sha)
                else:
                    git("branch", "-f", b, sha)
            git("switch", "-q", saved["branch"])
        db["saved"] = None
        done(text="Rebase aborted and branches restored")
    def rebase_from(s, i, below):
        """Rebase the layers from index i up to the saved top. Stop with exit 3 on a conflict."""
        saved = db["saved"]
        bs = s["branches"]
        while i <= saved["top"]:
            b = bs[i]
            if db["prs"].get(b, {}).get("state") == "MERGED":
                below = b
                i += 1
                continue
            if i == 0 or (below is not None and bs[i - 1] == below):
                if saved["no_trunk"]:
                    i += 1
                    continue
                onto = s["trunk"]
                r = git("rebase", "-q", "--onto", onto, below, b) if below else git("rebase", "-q", onto, b)
            else:
                r = git("rebase", "-q", bs[i - 1], b)
            if r.returncode != 0:
                saved["at"] = [i, below]
                done(3, err="conflict rebasing %s\n%s" % (b, r.stdout + r.stderr))
            i += 1
        git("switch", "-q", saved["branch"])
        db["saved"] = None
        done(text="rebased")
    if sub == "rebase" and "--continue" in args:
        if os.environ.get("STUB_GH_CONTINUE_EXIT"):
            done(int(os.environ["STUB_GH_CONTINUE_EXIT"]), err="continue refused by stub")
        saved = db.get("saved")
        if not saved or not saved.get("at"):
            done(1, err="no rebase in progress")
        os.environ["GIT_EDITOR"] = os.environ.get("GIT_EDITOR") or "false"
        r = git("rebase", "--continue")
        if r.returncode != 0:
            done(3, err="conflict rebasing %s\n%s" % (current() or "?", r.stdout + r.stderr))
        rebase_from(stack_of(saved["branch"]), saved["at"][0] + 1, saved["at"][1])
    if sub == "rebase":
        cur = current()
        s = stack_of(cur)
        if not s:
            done(1, err="not in a stack")
        bs = s["branches"]
        top = bs.index(cur) if "--downstack" in args else len(bs) - 1
        db["saved"] = {"branch": cur, "heads": {b: git("rev-parse", b).stdout.strip() for b in bs},
                       "top": top, "no_trunk": "--no-trunk" in args}
        save()
        rebase_from(s, 0, None)
    if sub == "push":
        s = stack_of(current())
        remote = opt("--remote") or "origin"
        for b in s["branches"]:
            git("push", "-q", "--force-with-lease", remote, b)
        done(text="pushed")
    if sub == "link":
        if os.environ.get("STUB_GH_LINK_EXIT", "0") != "0":
            done(int(os.environ["STUB_GH_LINK_EXIT"]), err="link refused by stub")
        db["links"].append([a for a in args[2:] if not a.startswith("--")])
        done(text="linked")
    if sub == "merge":
        done(text="merged")
    done(1, err="stub gh stack: unknown " + sub)
if args[:2] == ["pr", "comment"]:
    if os.environ.get("STUB_GH_COMMENT_EXIT", "0") != "0":
        done(int(os.environ["STUB_GH_COMMENT_EXIT"]), err="comment refused by stub")
    db.setdefault("comments", []).append({"url": args[2], "body": opt("--body")})
    done(text="%s#issuecomment-%d" % (args[2], len(db["comments"])))
if args[:2] == ["pr", "create"]:
    head = opt("--head")
    n = db["next"]
    db["next"] = n + 1
    url = "https://github.com/o/r/pull/%d" % n
    db["prs"][head] = {"number": n, "url": url, "base": opt("--base") or "main", "state": "OPEN"}
    done(text="Creating pull request\n" + url)
if args[:2] == ["pr", "list"]:
    p = db["prs"].get(opt("--head"))
    if p and p.get("isCrossRepository") and "isCrossRepository" in opt("--json"):
        done(text=json.dumps([{"url": p["url"], "isCrossRepository": True}]))
    done(text=json.dumps([{"url": p["url"]}] if p and p["state"] == "OPEN" else []))
if args[:2] == ["pr", "view"]:
    b, p = by_url(args[2])
    if not p:
        done(1, err="no PR " + args[2])
    done(text=json.dumps({"state": p["state"], "baseRefName": p["base"], "number": p["number"],
                          "headRefName": b, "url": p["url"]}))
if args[:2] == ["pr", "edit"]:
    b, p = by_url(args[2])
    if p and "--base" in args:
        p["base"] = opt("--base")
    done(text=p["url"] if p else "")
done(text="")
''')

STACK_PATH = BIN_STACK + os.pathsep + ENV.get("PATH", "")


def stack_step(*args, d, **extra):
    """crew-step.py with the stack-aware stub gh first on PATH."""
    return step(*args, log=d, PATH=STACK_PATH, STUB_GHS=os.path.join(d, "ghs.json"), **extra)


def ghs(d):
    path = os.path.join(d, "ghs.json")
    if not os.path.exists(path):
        return {"prs": {}, "stacks": [], "links": []}
    with open(path) as f:
        return json.load(f)


def slice_pkg(pid, path):
    return {"id": pid, "deliverable": "d1", "band": "standard", "file_set": [path],
            "acceptance_criterion": "test -f " + path}


def seed_goal(name, goal_slug, slices, directory=None):
    """A repo with a remote, and a goal record under <d>/root with these slices.

    `slices` is a list of (slice id, stacks_on, file path). Each slice record is
    <d>/root/<goal_slug>-<slice id>. `directory` names the goal record directory
    when it differs from the slug. The calls run the real crew-record.py.
    """
    d, repo, bare = make_repo(name)
    root = os.path.join(d, "root")
    goal = os.path.join(root, directory or goal_slug)
    rec_call(goal, "init", "the goal", goal_slug, SESSION, "--path", "change")
    rec_call(goal, "run", "set", "repo", json.dumps(repo))
    write(os.path.join(goal, "charter.md"), "Goal: the goal\n")
    for name_ in ("scout.md", "spec.md", "split.md"):
        write(os.path.join(goal, name_), "# %s\n" % name_)
    args = []
    for sid, under, path in slices:
        entry = {"id": sid, "record": "%s-%s" % (goal_slug, sid), "reason": "slice " + sid,
                 "stacks_on": under, "package": slice_pkg("p-" + sid, path)}
        args += ["slice", "add", json.dumps(entry), "--then"]
    rec_call(goal, *(args + ["step", "plan", "--detail", "slices"]))
    return d, repo, bare, goal


def slice_dir(goal, sid):
    return os.path.join(os.path.dirname(goal), "%s-%s" % (os.path.basename(goal), sid))


def slice_branch(goal, sid):
    return "crew/%s-%s/d1" % (os.path.basename(goal), sid)


def build_slice(d, repo, goal, sid, path, text):
    """branch, one commit, handover.md and hand-over for one slice. Return the outputs."""
    rec = slice_dir(goal, sid)
    rc_b, out_b, _ = stack_step("branch", rec, "d1", d=d)
    if rc_b == 0:
        # The project lead sets the deliverable in-flight at the IC dispatch.
        rec_call(rec, "deliverable", "d1", "state", "in-flight")
    commit(repo, path, text, "slice " + sid)
    write(os.path.join(rec, "handover.md"), "## Findings not on GitHub\n\nnone\n")
    body = os.path.join(d, "body-%s.md" % sid)
    write(body, "Body of %s.\n" % sid)
    rc_h, out_h, _ = stack_step("hand-over", rec, "d1", "--body", body, "--title", "Slice " + sid, d=d)
    return rc_b, out_b, rc_h, out_h


def run_case(label, fn):
    """Run one case. An exception is one failed check that names it, not a crash of the test."""
    try:
        fn()
    except BaseException as exc:  # noqa: BLE001  a seed failure raises SystemExit
        check("%s (the case stopped: %s: %s)" % (label, type(exc).__name__, str(exc)[:200]), False)


def case_parallel():
    d, repo, bare, goal = seed_goal("sl-par", "goal-par", [("s1", None, "a.txt"), ("s2", None, "b.txt")])
    main_head = g(repo, "rev-parse", "main")
    rc, out, _ = stack_step("slices", goal, d=d)
    s1, s2 = slice_dir(goal, "s1"), slice_dir(goal, "s2")
    check("Done when: two parallel PRs — slices creates one slice record per slice",
          rc == 0 and os.path.isfile(os.path.join(s1, "state.json")) and os.path.isfile(os.path.join(s2, "state.json")))
    st1 = state(s1)
    check("Done when: two parallel PRs — a slice record links to its goal and holds its package and a plan step simple",
          st1["run"].get("goal") == "goal-par" and st1["run"].get("slice") == "s1"
          and st1["run"].get("repo") == repo and [p["id"] for p in st1["packages"]] == ["p-s1"]
          and [x.get("detail") for x in st1["run"]["steps"] if x["step"] == "plan"] == ["simple"])
    check("Done when: two parallel PRs — the slice charter names the slice and the goal record",
          "goal-par" in (raw(os.path.join(s1, "charter.md")) or b"").decode()
          and "s1" in (raw(os.path.join(s1, "charter.md")) or b"").decode().splitlines()[-1])
    check("Done when: two parallel PRs — slices writes its step entry in the goal record",
          len(entries_of(goal, "slices")) == 1)
    rc_b1, _, rc_h1, _ = build_slice(d, repo, goal, "s1", "a.txt", "a\n")
    check("Done when: two parallel PRs — the goal is not delivered after the first hand-over",
          rc_h1 == 0 and state(goal)["run"].get("run_state") != "delivered")
    rc_b2, _, rc_h2, _ = build_slice(d, repo, goal, "s2", "b.txt", "b\n")
    b1, b2 = slice_branch(goal, "s1"), slice_branch(goal, "s2")
    check("Done when: two parallel PRs — each branch starts from the default branch",
          rc_b1 == 0 and rc_b2 == 0 and deliverable(s1, "d1").get("base") == main_head
          and deliverable(s2, "d1").get("base") == main_head
          and g(repo, "merge-base", b1, b2) == main_head)
    made = creates(d)
    check("Done when: two parallel PRs — each hand-over opens a PR on the default branch",
          rc_h1 == 0 and rc_h2 == 0 and len(made) == 2 and all("--base" not in c for c in made)
          and ghs(d)["prs"].get(b1, {}).get("base") == "main" and ghs(d)["prs"].get(b2, {}).get("base") == "main")
    check("Done when: two parallel PRs — each slice deliverable has pr_base null",
          deliverable(s1, "d1").get("pr_base", "absent") is None and deliverable(s2, "d1").get("pr_base", "absent") is None)
    check("Done when: two parallel PRs — the goal record is delivered after the last hand-over",
          state(goal)["run"].get("run_state") == "delivered")
    check("Done when: two parallel PRs — no gh stack call ran for two parallel slices",
          not [c for c in log_calls(d, "gh") if c[:1] == ["stack"] and c[1:2] != ["--version"]])


STACK_STATE = {}


def case_stack():
    d, repo, bare, goal = seed_goal("sl-stk", "goal-stk", [("s1", None, "a.txt"), ("s2", "s1", "b.txt")])
    rc, out, _ = stack_step("slices", goal, d=d)
    s1, s2 = slice_dir(goal, "s1"), slice_dir(goal, "s2")
    b1, b2 = slice_branch(goal, "s1"), slice_branch(goal, "s2")
    rc_b1, _, rc_h1, _ = build_slice(d, repo, goal, "s1", "a.txt", "a\n")
    low_head = g(repo, "rev-parse", b1)
    rc_b2, out_b2, rc_h2, out_h2 = build_slice(d, repo, goal, "s2", "b.txt", "b\n")
    check("Done when: one stack of two PRs — the upper branch starts at the head of the lower branch",
          rc_b2 == 0 and deliverable(s2, "d1").get("base") == low_head
          and g(repo, "rev-parse", b2 + "~1") == low_head)
    check("Done when: one stack of two PRs — the upper deliverable's pr_base is the lower branch",
          deliverable(s2, "d1").get("pr_base") == b1)
    check("Done when: one stack of two PRs — branch registers both branches in one gh stack, bottom to top",
          any(c[:2] == ["stack", "init"] and c[-2:] == [b1, b2] for c in log_calls(d, "gh"))
          and any(s["branches"] == [b1, b2] for s in ghs(d)["stacks"]))
    upper = [c for c in creates(d) if c[c.index("--head") + 1] == b2]
    check("Done when: one stack of two PRs — the upper PR's base is the lower branch",
          rc_h2 == 0 and len(upper) == 1 and "--base" in upper[0] and upper[0][upper[0].index("--base") + 1] == b1)
    url1, url2 = deliverable(s1, "d1").get("pr_url"), deliverable(s2, "d1").get("pr_url")
    check("Done when: one stack of two PRs — gh stack link links the two PRs, bottom to top",
          bool(url1) and bool(url2) and [url1, url2] in ghs(d)["links"])
    check("Done when: one stack of two PRs — the goal record is delivered after the last hand-over",
          state(goal)["run"].get("run_state") == "delivered")
    STACK_STATE.update(d=d, repo=repo, bare=bare, goal=goal)


def case_patch_round():
    d, repo, bare, goal = (STACK_STATE[k] for k in ("d", "repo", "bare", "goal"))
    s1, s2 = slice_dir(goal, "s1"), slice_dir(goal, "s2")
    b1, b2 = slice_branch(goal, "s1"), slice_branch(goal, "s2")
    # The round on the bottom PR: get the branch back, one commit, the push, then cleanup.
    rc, out, _ = stack_step("branch", s1, "d1", d=d)
    fix = commit(repo, "a.txt", "a fixed\n", "the round on the bottom PR")
    g(repo, "push", "-q", "origin", b1)
    rc, out, _ = stack_step("cleanup", s1, "d1", d=d)
    says = [c for c in log_calls(d, "window-watch") if c[:1] == ["say"]]
    check("Done when: a patch round on the bottom PR — cleanup on the lower record wakes the upper record",
          rc == 0 and len(says) == 1 and says[0][1] == s2 and "--from" in says[0]
          and says[0][-1] == "restack d1 %s %s" % (b1, fix))
    # The upper record's window session: get the branch back, then restack.
    rc, out, _ = stack_step("branch", s2, "d1", d=d)
    rc, out, err = stack_step("restack", s2, "d1", d=d)
    head = g(repo, "rev-parse", b2)
    check("Done when: a patch round on the bottom PR — restack exits 0 and rebases through gh stack",
          rc == 0 and any(c[:2] == ["stack", "rebase"] and "--abort" not in c for c in log_calls(d, "gh")))
    check("Done when: a patch round on the bottom PR — the upper branch holds the lower round's commit",
          subprocess.run([REAL_GIT, "-C", repo, "merge-base", "--is-ancestor", fix, b2], env=ENV).returncode == 0)
    check("Done when: a patch round on the bottom PR — the remote upper branch is the rebased head",
          g(bare, "rev-parse", b2) == head)
    check("Done when: a patch round on the bottom PR — the new head is in the upper record's own run.window.own.pushes",
          head in (((state(s2)["run"].get("window") or {}).get("own") or {}).get("pushes") or [])
          and head not in str(state(s1)["run"].get("window")))
    check("Done when: a patch round on the bottom PR — restack writes its step entry",
          len(entries_of(s2, "restack")) == 1)


def case_old_full_record():
    """An older record: a plan step full and two packages on one deliverable still run."""
    d, repo, _ = make_repo("sl-old")
    rec = make_record(d, repo, packages=PKGS)
    path = os.path.join(rec, "state.json")
    st = state(rec)
    st["run"]["steps"] = [{"step": "plan", "at": "2026-11-01T00:00:00Z", "detail": "full"}]
    write(path, json.dumps(st))
    rc, out, _ = step("branch", rec, "deliverable-1", *TERR)
    check("old record: a plan step full with two packages on one deliverable still cuts its territories",
          rc == 0 and os.path.isdir(os.path.join(rec, "worktrees", "alpha"))
          and os.path.isdir(os.path.join(rec, "worktrees", "beta")))
    wa = os.path.join(rec, "worktrees", "alpha")
    pk = package(rec, "p1")
    rec_call(rec, "package", "p1", "set", "base", json.dumps(g(wa, "rev-parse", "HEAD")))
    commit(wa, "src/a.py", "a\n", "alpha work")
    rc, out, _ = step("verify", rec, "p1", "--ic-branch", "--no-suite")
    check("old record: verify --ic-branch still passes on it", rc == 0 and has(out, "ok ic-branch:"))
    check("old record: its plan step full is kept", [x.get("detail") for x in state(rec)["run"]["steps"]
                                                      if x["step"] == "plan"] == ["full"] and pk is not None)


run_case("Done when: two parallel PRs", case_parallel)
run_case("Done when: one stack of two PRs", case_stack)
if STACK_STATE:
    run_case("Done when: a patch round on the bottom PR", case_patch_round)
else:
    check("Done when: a patch round on the bottom PR (no stack to round on)", False)
run_case("old record: a plan step full", case_old_full_record)




# --- slices: the slice records, the three-slice restack (F1), the goal reconcile (F2),
# --- a refactor slice below (F4), a failed link (F5), a conflict and a merged slice below

def case_slices_records():
    d, repo, bare, goal = seed_goal("sl-rec", "goal-rec", [("s1", None, "a.txt"), ("s2", "s1", "b.txt")])
    rec_call(goal, "run", "set", "orchestrator", json.dumps({"name": "orch-x", "item": "item-4"}))
    rec_call(goal, "run", "set", "principal", json.dumps("orch-x"))
    fallback = os.path.join(repo, ".claude", "worktrees", "crew", "goal-rec")
    rec_call(goal, "run", "set", "worktree_base", json.dumps(fallback))
    os.remove(os.path.join(goal, "scout.md"))
    rc, out, _ = stack_step("slices", goal, d=d)
    s1 = slice_dir(goal, "s1")
    st = state(s1)
    check("slices: with an orchestrator, each slice record gets the item <goal item>-<slice id>",
          rc == 0 and st["run"].get("orchestrator") == {"name": "orch-x", "item": "item-4-s1"})
    check("slices: with an orchestrator, a slice record names no session of the goal record",
          st["run"].get("session_ids") == [])
    check("slices: run.principal and run.path come from the goal record",
          st["run"].get("principal") == "orch-x" and st["run"].get("path") == "change")
    check("slices: a fallback worktree base gives each slice a base of its own",
          st["run"].get("worktree_base") == os.path.join(repo, ".claude", "worktrees", "crew", "goal-rec-s1")
          and state(slice_dir(goal, "s2"))["run"].get("worktree_base")
          == os.path.join(repo, ".claude", "worktrees", "crew", "goal-rec-s2"))
    check("slices: a plan file the goal record lacks is named and not made",
          "ok copy: scout.md absent in the goal record" in lines(out)
          and not os.path.exists(os.path.join(s1, "scout.md")) and os.path.isfile(os.path.join(s1, "spec.md")))
    before = raw(os.path.join(s1, "state.json"))
    rc, out, _ = stack_step("slices", goal, d=d)
    check("slices: a rerun creates nothing twice and writes no second step entry",
          rc == 0 and "ok slice: s1: already done" in lines(out) and raw(os.path.join(s1, "state.json")) == before
          and len(entries_of(goal, "slices")) == 1)
    # A partial run: one slice record is gone; the rerun makes it again.
    shutil.rmtree(slice_dir(goal, "s2"))
    rc, out, _ = stack_step("slices", goal, d=d)
    check("slices: a rerun finishes a partial run",
          rc == 0 and os.path.isfile(os.path.join(slice_dir(goal, "s2"), "state.json")))
    rc, out, _ = stack_step("slices", s1, d=d)
    check("slices: a record with no run.slices is a usage error", rc == 2)
    other = slice_dir(goal, "s2")
    st2 = state(other)
    st2["run"]["slice"] = "zz"
    write(os.path.join(other, "state.json"), json.dumps(st2))
    rc, out, _ = stack_step("slices", goal, d=d)
    check("slices: a directory that holds another record is FAIL exists, exit 1", rc == 1 and has(out, "FAIL exists:"))


def case_slices_goal_dir():
    """#328: the goal record directory has a suffix that the goal slug lacks."""
    d, repo, bare, goal = seed_goal("sl-dir", "goal-dir", [("s1", None, "a.txt")], directory="goal-dir-1a2b")
    stack_step("slices", goal, d=d)
    s1 = os.path.join(os.path.dirname(goal), "goal-dir-s1")
    check("slices: run.goal and the slice charter name the goal record directory",
          state(s1)["run"].get("goal") == "goal-dir-1a2b"
          and (raw(os.path.join(s1, "charter.md")) or b"").decode().splitlines()[-1]
          == "Slice: s1 of the goal record goal-dir-1a2b.")
    rc, out, _ = stack_step("branch", s1, "d1", d=d)
    check("slices: a command on a slice record finds the goal record", rc == 0)
    for value, label in (("goal-dir-1a2b", "the directory name"), ("goal-dir", "the slug, from an older run")):
        st = state(s1)
        st["run"]["goal"] = value
        write(os.path.join(s1, "state.json"), json.dumps(st))
        rc, out, _ = stack_step("slices", goal, d=d)
        check("slices: a rerun accepts run.goal with " + label, rc == 0 and "ok slice: s1: already done" in lines(out))
    st["run"]["goal"] = "goal-other"
    write(os.path.join(s1, "state.json"), json.dumps(st))
    rc, out, _ = stack_step("slices", goal, d=d)
    check("slices: a record of another goal is FAIL exists", rc == 1 and has(out, "FAIL exists:"))


def case_three_slices():
    """F1: a restack touches only its own slice, pushes only its own branch, and wakes the next one."""
    d, repo, bare, goal = seed_goal("sl-three", "goal-thr",
                                    [("s1", None, "a.txt"), ("s2", "s1", "b.txt"), ("s3", "s2", "c.txt")])
    stack_step("slices", goal, d=d)
    for sid, path in (("s1", "a.txt"), ("s2", "b.txt"), ("s3", "c.txt")):
        rc_b, out_b, rc_h, out_h = build_slice(d, repo, goal, sid, path, sid + "\n")
    b1, b2, b3 = (slice_branch(goal, x) for x in ("s1", "s2", "s3"))
    s1, s2, s3 = (slice_dir(goal, x) for x in ("s1", "s2", "s3"))
    check("F1 three slices: the third branch joins the one stack with gh stack add",
          any(st["branches"] == [b1, b2, b3] for st in ghs(d)["stacks"])
          and any(c[:2] == ["stack", "add"] and c[2] == b3 for c in log_calls(d, "gh")))
    stack_step("branch", s1, "d1", d=d)
    fix = commit(repo, "a.txt", "a fixed\n", "the round on the bottom PR")
    g(repo, "push", "-q", "origin", b1)
    stack_step("cleanup", s1, "d1", d=d)
    top_before = g(repo, "rev-parse", b3)
    remote_top_before = g(bare, "rev-parse", b3)
    stack_step("branch", s2, "d1", d=d)
    n_gh = len(log_calls(d, "gh"))
    rc, out, _ = stack_step("restack", s2, "d1", d=d)
    mid = g(repo, "rev-parse", b2)
    calls = log_calls(d, "gh")[n_gh:]
    check("F1 the middle restack rebases with --downstack --no-trunk and never with gh stack push",
          rc == 0 and ["stack", "rebase", "--downstack", "--no-trunk"] in calls
          and not any(c[:2] == ["stack", "push"] for c in calls))
    check("F1 the middle restack leaves the top branch as it was, here and on the remote",
          g(repo, "rev-parse", b3) == top_before and g(bare, "rev-parse", b3) == remote_top_before)
    check("F1 the middle restack pushes the middle branch, which holds the bottom fix",
          g(bare, "rev-parse", b2) == mid
          and subprocess.run([REAL_GIT, "-C", repo, "merge-base", "--is-ancestor", fix, b2], env=ENV).returncode == 0)
    own = lambda r: ((state(r)["run"].get("window") or {}).get("own") or {}).get("pushes") or []
    check("F1 the middle head is in the middle record's own pushes and not in the top record's",
          mid in own(s2) and mid not in own(s3))
    says = [c for c in log_calls(d, "window-watch") if c[:1] == ["say"]]
    check("F1 the middle restack wakes the top slice with the middle's new head",
          says[-1][1] == s3 and says[-1][-1] == "restack d1 %s %s" % (b2, mid))
    stack_step("branch", s3, "d1", d=d)
    rc, out, _ = stack_step("restack", s3, "d1", d=d)
    top = g(repo, "rev-parse", b3)
    check("F1 the top restack pushes the top branch on the middle's new head",
          rc == 0 and g(bare, "rev-parse", b3) == top and g(repo, "rev-parse", b3 + "~1") == mid)
    check("F1 the top head is in the top record's own pushes only", top in own(s3) and top not in own(s2))
    rc, out, _ = stack_step("restack", s3, "d1", d=d)
    check("restack: a rerun with nothing to do is already done", rc == 0 and "ok push: already done" in lines(out))


def case_reconcile_order():
    """F2: the later of two hand-overs always sees both slices handed over."""
    d, repo, bare, goal = seed_goal("sl-rcn", "goal-rcn", [("s1", None, "a.txt"), ("s2", None, "b.txt")])
    stack_step("slices", goal, d=d)
    s1, s2 = slice_dir(goal, "s1"), slice_dir(goal, "s2")
    # Slice 1 wrote its deliver, but its reconcile has not run yet; then slice 2 hands over whole.
    for sid in ("s1", "s2"):
        rec = slice_dir(goal, sid)
        stack_step("branch", rec, "d1", d=d)
        rec_call(rec, "deliverable", "d1", "state", "in-flight")
        commit(repo, sid + ".txt", sid + "\n", "slice " + sid)
        g(repo, "switch", "-q", "main")
    rec_call(s1, "deliver", "d1", "pr-opened", "--pr-url", "https://github.com/o/r/pull/90")
    g(repo, "switch", "-q", slice_branch(goal, "s2"))
    write(os.path.join(s2, "handover.md"), "none\n")
    write(os.path.join(d, "b.md"), "body\n")
    rc, out, _ = stack_step("hand-over", s2, "d1", "--body", os.path.join(d, "b.md"), "--title", "t", d=d)
    check("F2 a hand-over after the other slice's deliver write leaves the goal delivered",
          rc == 0 and "ok goal: delivered, every slice handed over" in lines(out)
          and state(goal)["run"].get("run_state") == "delivered")
    d, repo, bare, goal = seed_goal("sl-rcn2", "goal-rcm", [("s1", None, "a.txt"), ("s2", None, "b.txt")])
    stack_step("slices", goal, d=d)
    rc_b, out_b, rc_h, out_h = build_slice(d, repo, goal, "s2", "b.txt", "b\n")
    check("F2 the first hand-over reads the other slice as not handed over",
          "ok goal: 1 of 2 slices handed over" in lines(out_h) and state(goal)["run"].get("run_state") == "active")
    rc_b, out_b, rc_h, out_h = build_slice(d, repo, goal, "s1", "a.txt", "a\n")
    check("F2 the later hand-over sees both and writes the goal delivered",
          rc_h == 0 and state(goal)["run"].get("run_state") == "delivered")


def case_refactor_below():
    """F4: a refactor slice inserted below a slice that has a branch with no commit."""
    d, repo, bare, goal = seed_goal("sl-ref", "goal-ref", [("s1", None, "a.txt"), ("s2", None, "b.txt")])
    stack_step("slices", goal, d=d)
    s2 = slice_dir(goal, "s2")
    stack_step("branch", s2, "d1", d=d)
    rec_call(s2, "package", "p-s2", "set", "base", json.dumps(g(repo, "rev-parse", "HEAD")))
    g(repo, "switch", "-q", "main")
    entry = {"id": "r", "record": "goal-ref-r", "reason": "refactor first", "stacks_on": None,
             "package": slice_pkg("p-r", "r.txt")}
    rec_call(goal, "slice", "add", json.dumps(entry), "--below", "s2")
    rc, out, _ = stack_step("slices", goal, d=d)
    check("F4 slices again makes the refactor slice's record and says the slice above waits",
          rc == 0 and os.path.isfile(os.path.join(slice_dir(goal, "r"), "state.json"))
          and "ok stacks: s2 waits for r" in lines(out))
    build_slice(d, repo, goal, "r", "r.txt", "r\n")
    rb = slice_branch(goal, "r")
    rc, out, _ = stack_step("branch", s2, "d1", d=d)
    dl = deliverable(s2, "d1")
    check("F4 branch cuts the slice again on the refactor slice's branch",
          rc == 0 and has(out, "ok stacks:") and g(repo, "rev-parse", slice_branch(goal, "s2")) == g(repo, "rev-parse", rb)
          and dl.get("pr_base") == rb and dl.get("base") == g(repo, "rev-parse", rb)
          and package(s2, "p-s2").get("base") == g(repo, "rev-parse", rb))
    check("F4 the slice is registered on the refactor slice in one stack",
          any(st["branches"] == [rb, slice_branch(goal, "s2")] for st in ghs(d)["stacks"]))
    # A slice with a commit cannot move.
    d, repo, bare, goal = seed_goal("sl-ref2", "goal-reg", [("s1", None, "a.txt"), ("s2", None, "b.txt")])
    stack_step("slices", goal, d=d)
    s2 = slice_dir(goal, "s2")
    stack_step("branch", s2, "d1", d=d)
    commit(repo, "b.txt", "work\n", "work on s2")
    g(repo, "switch", "-q", "main")
    rec_call(goal, "slice", "add", json.dumps(dict(entry, record="goal-reg-r")), "--below", "s2")
    rc, out, _ = stack_step("slices", goal, d=d)
    check("F4 slices refuses to move a slice whose branch holds a commit", rc == 1 and has(out, "FAIL stacks: s2"))
    build_slice(d, repo, goal, "r", "r.txt", "r\n")
    head = g(repo, "rev-parse", slice_branch(goal, "s2"))
    rc, out, _ = stack_step("branch", s2, "d1", d=d)
    check("F4 branch refuses too and leaves the branch as it was",
          rc == 1 and has(out, "FAIL stacks:") and g(repo, "rev-parse", slice_branch(goal, "s2")) == head)


def case_link_fails():
    """F5: a failed gh stack link stops the hand-over; a rerun retries only the link."""
    d, repo, bare, goal = seed_goal("sl-lnk", "goal-lnk", [("s1", None, "a.txt"), ("s2", "s1", "b.txt")])
    stack_step("slices", goal, d=d)
    build_slice(d, repo, goal, "s1", "a.txt", "a\n")
    s2 = slice_dir(goal, "s2")
    stack_step("branch", s2, "d1", d=d)
    rec_call(s2, "deliverable", "d1", "state", "in-flight")
    commit(repo, "b.txt", "b\n", "slice s2")
    write(os.path.join(s2, "handover.md"), "none\n")
    write(os.path.join(d, "b.md"), "body\n")
    n_ww = len(log_calls(d, "window-watch"))
    rc, out, _ = stack_step("hand-over", s2, "d1", "--body", os.path.join(d, "b.md"), "--title", "t", d=d,
                            STUB_GH_LINK_EXIT="1")
    dl = deliverable(s2, "d1")
    check("F5 a failed link is FAIL link, exit 1", rc == 1 and has(out, "FAIL link:"))
    check("F5 a failed link records the PR URL and leaves the deliverable not pr-opened",
          bool(dl.get("pr_url")) and dl.get("state") == "in-flight")
    check("F5 a failed link writes no goal state, starts no watcher and runs no cleanup",
          state(goal)["run"].get("run_state") == "active" and len(log_calls(d, "window-watch")) == n_ww
          and not has(out, "ok spend:"))
    n_create = len(creates(d))
    rc, out, _ = stack_step("hand-over", s2, "d1", "--body", os.path.join(d, "b.md"), "--title", "t", d=d)
    check("F5 a rerun finds the open PR, links it and hands over",
          rc == 0 and has(out, "ok pr: already open") and has(out, "ok link:") and len(creates(d)) == n_create
          and deliverable(s2, "d1").get("state") == "pr-opened"
          and state(goal)["run"].get("run_state") == "delivered")


def case_stacked_goal():
    """A record that is no slice, with pr_base set to the branch of another goal's open PR."""
    def seed(name, others):
        d, repo, bare, rec, bodyfile = seed_handover(name, orchestrator=False)
        move_remote(repo, "lower", "src/lower.py", "y = 1\n")
        g(repo, "rebase", "-q", "lower")
        st = state(rec)
        st["deliverables"][0]["pr_base"] = "lower"
        write(os.path.join(rec, "state.json"), json.dumps(st, indent=2))
        set_prs(d, others)
        return d, repo, rec, bodyfile

    def set_prs(d, others):
        db = ghs(d)
        db.update(next=db.get("next", 5), saved=None)
        db["prs"].update(others)
        write(os.path.join(d, "ghs.json"), json.dumps(db))

    def hand(d, rec, bodyfile):
        return stack_step("hand-over", rec, "deliverable-1", "--body", bodyfile, "--title", "T", d=d)

    low = "https://github.com/o/r/pull/1"
    lower = {"lower": {"number": 1, "url": low, "base": "main", "state": "OPEN"}}

    d, repo, rec, bodyfile = seed("sg1", lower)
    move_remote(repo, "main", "src/a.py", "x = 2\n")
    rc, out, _ = hand(d, rec, bodyfile)
    url = deliverable(rec).get("pr_url")
    made = creates(d)
    check("stacked goal: the PR opens on the branch of the other PR",
          len(made) == 1 and "--base" in made[0] and made[0][made[0].index("--base") + 1] == "lower")
    check("stacked goal: the conflict check uses that branch, not the default branch",
          "ok conflict: none with origin/lower" in lines(out))
    check("stacked goal: the two PRs are linked, the other PR first, and the deliverable is pr-opened",
          rc == 0 and bool(url) and [low, url] in ghs(d)["links"] and deliverable(rec).get("state") == "pr-opened")

    d, repo, rec, bodyfile = seed("sg2", {})
    rc, out, _ = hand(d, rec, bodyfile)
    dl = deliverable(rec)
    check("stacked goal: no PR on the branch is FAIL link that names it, exit 1",
          rc == 1 and any(x.startswith("FAIL link:") and "lower" in x for x in lines(out)) and ghs(d)["links"] == [])
    check("stacked goal: a failed link records the PR URL and leaves the deliverable not pr-opened",
          bool(dl.get("pr_url")) and dl.get("state") == "in-flight")
    set_prs(d, lower)
    rc, out, _ = hand(d, rec, bodyfile)
    check("stacked goal: a rerun after the other PR opened links, finishes and creates no second PR",
          rc == 0 and [low, dl.get("pr_url")] in ghs(d)["links"] and len(creates(d)) == 1
          and deliverable(rec).get("state") == "pr-opened")

    d, repo, rec, bodyfile = seed("sg3", {"lower": dict(lower["lower"], isCrossRepository=True)})
    rc, out, _ = hand(d, rec, bodyfile)
    check("stacked goal: a PR of a fork on the same branch name is not linked",
          rc == 1 and has(out, "FAIL link:") and ghs(d)["links"] == [])

    d, repo, rec, bodyfile = seed("sg4", {})
    hand(d, rec, bodyfile)
    own = deliverable(rec).get("pr_url")
    head = deliverable(rec).get("branch")
    set_prs(d, dict(lower, **{head: dict(ghs(d)["prs"][head], isCrossRepository=True)}))
    rc, out, _ = hand(d, rec, bodyfile)
    check("stacked goal: a rerun reuses its own cross-repository PR and creates no second PR",
          rc == 0 and ("ok pr: already open %s" % own) in lines(out) and len(creates(d)) == 1)


def case_conflict_and_merged():
    d, repo, bare, goal = seed_goal("sl-cfl", "goal-cfl", [("s1", None, "a.txt"), ("s2", "s1", "b.txt")])
    stack_step("slices", goal, d=d)
    build_slice(d, repo, goal, "s1", "a.txt", "a\n")
    build_slice(d, repo, goal, "s2", "b.txt", "b\n")
    s1, s2 = slice_dir(goal, "s1"), slice_dir(goal, "s2")
    b1, b2 = slice_branch(goal, "s1"), slice_branch(goal, "s2")
    stack_step("branch", s1, "d1", d=d)
    commit(repo, "b.txt", "the lower side\n", "a change of b.txt on the lower branch")
    g(repo, "push", "-q", "origin", b1)
    stack_step("cleanup", s1, "d1", d=d)
    stack_step("branch", s2, "d1", d=d)
    heads = (g(repo, "rev-parse", b1), g(repo, "rev-parse", b2), g(bare, "rev-parse", b2))
    rc, out, _ = stack_step("restack", s2, "d1", d=d)
    fails = [x for x in lines(out) if x.startswith("FAIL restack:")]
    check("restack: a conflict prints FAIL restack and exits 1", rc == 1 and len(fails) == 1 and "conflict" in fails[0])
    check("restack: a conflict aborts through gh stack and leaves every branch as it was",
          ["stack", "rebase", "--abort"] in log_calls(d, "gh")
          and (g(repo, "rev-parse", b1), g(repo, "rev-parse", b2), g(bare, "rev-parse", b2)) == heads
          and not os.path.exists(os.path.join(repo, ".git", "rebase-merge"))
          and g(repo, "branch", "--show-current") == b2)
    check("restack: a conflict writes no push and a step entry that says so",
          heads[1] not in str(state(s2)["run"].get("window")) and one_entry(s2, "restack", "d1 conflict"))
    # The slice below merged: restack goes onto the trunk, and the PR base becomes main.
    d, repo, bare, goal = seed_goal("sl-mrg", "goal-mrg", [("s1", None, "a.txt"), ("s2", "s1", "b.txt")])
    stack_step("slices", goal, d=d)
    build_slice(d, repo, goal, "s1", "a.txt", "a\n")
    build_slice(d, repo, goal, "s2", "b.txt", "b\n")
    s2 = slice_dir(goal, "s2")
    b1 = slice_branch(goal, "s1")
    db = ghs(d)
    db["prs"][b1]["state"] = "MERGED"
    write(os.path.join(d, "ghs.json"), json.dumps(db))
    g(repo, "switch", "-q", "main")
    g(repo, "merge", "-q", "--ff-only", b1)
    g(repo, "push", "-q", "origin", "main")
    stack_step("branch", s2, "d1", d=d)
    n_gh = len(log_calls(d, "gh"))
    rc, out, _ = stack_step("restack", s2, "d1", d=d)
    calls = log_calls(d, "gh")[n_gh:]
    url2 = deliverable(s2, "d1").get("pr_url")
    check("restack: after the PR below merged, it rebases with the trunk and sets the PR base to main",
          rc == 0 and ["stack", "rebase", "--downstack"] in calls and ["pr", "edit", url2, "--base", "main"] in calls
          and ghs(d)["prs"][slice_branch(goal, "s2")]["base"] == "main")
    check("restack: after the PR below merged, pr_base is null", deliverable(s2, "d1").get("pr_base", "x") is None)


def case_branch_after_merge():
    """After the PR below merged and restack wrote pr_base null, the slice with a PR needs no lower branch."""
    d, repo, bare, goal = seed_goal("sl-aft", "goal-aft", [("s1", None, "a.txt"), ("s2", "s1", "b.txt")])
    stack_step("slices", goal, d=d)
    build_slice(d, repo, goal, "s1", "a.txt", "a\n")
    build_slice(d, repo, goal, "s2", "b.txt", "b\n")
    s1, s2 = slice_dir(goal, "s1"), slice_dir(goal, "s2")
    b1, b2 = slice_branch(goal, "s1"), slice_branch(goal, "s2")
    db = ghs(d)
    db["prs"][b1]["state"] = "MERGED"
    write(os.path.join(d, "ghs.json"), json.dumps(db))
    g(repo, "switch", "-q", "main")
    g(repo, "merge", "-q", "--ff-only", b1)
    g(repo, "push", "-q", "origin", "main")
    stack_step("branch", s2, "d1", d=d)
    rc, out, _ = stack_step("restack", s2, "d1", d=d)
    check("after merge: restack writes pr_base null", rc == 0 and deliverable(s2, "d1").get("pr_base", "x") is None)
    # The merge deleted the lower branch.
    g(repo, "switch", "-q", "main")
    g(repo, "branch", "-q", "-D", b1)
    rc, out, _ = stack_step("branch", s2, "d1", d=d)
    check("after merge: branch on a slice with a PR, the lower branch deleted, exits 0 with the branch out",
          rc == 0 and g(repo, "branch", "--show-current") == b2 and not has(out, "FAIL stacks") and not has(out, "FAIL below"))
    check("after merge: branch keeps pr_base null", deliverable(s2, "d1").get("pr_base", "x") is None)
    # The lower branch still exists.
    g(repo, "branch", "-q", b1, "main")
    g(repo, "switch", "-q", "main")
    rc, out, _ = stack_step("branch", s2, "d1", d=d)
    check("after merge: branch with the lower branch still there never recuts",
          rc == 0 and g(repo, "branch", "--show-current") == b2 and not has(out, "FAIL stacks"))
    # A second restack, with pr_base null and the lower branch gone, is already done.
    g(repo, "branch", "-q", "-D", b1)
    rc, out, _ = stack_step("restack", s2, "d1", d=d)
    check("after merge: a second restack with pr_base null and no lower branch exits 0", rc == 0 and not has(out, "FAIL"))
    # A rerun of slices after the merge.
    rc, out, _ = stack_step("slices", goal, d=d)
    check("after merge: a rerun of slices does not refuse a slice with pr_base null", rc == 0 and not has(out, "FAIL stacks"))


# --- restack: a conflict resolves or reports (jerridan/crew#257) -------------
#
# Each case is a stack with README.md in both slices. The slice below writes a
# table, the slice above changes it, then a patch round below makes the conflict.

ROW = "| wordFrequency | counts words |\n"
TABLE = "# Roadmap\n\n| fn | what |\n|---|---|\n" + ROW + "| sortWords | sorts |\n"
TOP = "| topWords | the top n words |\n"
UPPER = TABLE.replace(ROW, ROW + TOP)
ROW_FIXED = "| wordFrequency | counts each word |\n"
PATCH_SAFE = TABLE.replace(ROW, ROW_FIXED)
MARKER_LINE = re.compile(r"^(<{7}( |$)|>{7}( |$)|={7}$|\|{7}( |$))")


def restack_seed(name, upper, patch, base=TABLE, three=False, scout=None, orch=False):
    """A stack whose upper slice conflicts with a patch round below. Return a dict of its parts."""
    slices = [("s1", None, "README.md"), ("s2", "s1", "README.md")] + ([("s3", "s2", "c.txt")] if three else [])
    d, repo, bare, goal = seed_goal(name, "goal-" + name, slices)
    stack_step("slices", goal, d=d)
    build_slice(d, repo, goal, "s1", "README.md", base)
    build_slice(d, repo, goal, "s2", "README.md", upper)
    if three:
        build_slice(d, repo, goal, "s3", "c.txt", "c\n")
    s1, s2 = slice_dir(goal, "s1"), slice_dir(goal, "s2")
    b1, b2 = slice_branch(goal, "s1"), slice_branch(goal, "s2")
    stack_step("branch", s1, "d1", d=d)
    fix = commit(repo, "README.md", patch, "the patch round below")
    g(repo, "push", "-q", "origin", b1)
    stack_step("cleanup", s1, "d1", d=d)
    stack_step("branch", s2, "d1", d=d)
    # A resolution runs the suite of scout.md, and a resolution with no Suite command takes the report.
    write(os.path.join(s2, "scout.md"), "# Scout\n\nSuite: true\n" if scout is None else scout)
    if orch:
        rec_call(s2, "run", "set", "orchestrator", json.dumps({"name": "o1", "item": "t1-s2"}))
    return {"d": d, "repo": repo, "bare": bare, "goal": goal, "s2": s2, "b1": b1, "b2": b2, "fix": fix,
            "url2": deliverable(s2, "d1").get("pr_url"),
            "heads": (g(repo, "rev-parse", b1), g(repo, "rev-parse", b2), g(bare, "rev-parse", b2))}


def heads_of(c):
    return (g(c["repo"], "rev-parse", c["b1"]), g(c["repo"], "rev-parse", c["b2"]), g(c["bare"], "rev-parse", c["b2"]))


def restack_escalations(c):
    return [e for e in state(c["s2"])["run"].get("escalations") or [] if e.get("trigger") == "restack conflict"]


def posted(c):
    """The comments the stub gh took, on the PR of the upper slice."""
    return [x for x in ghs(c["d"]).get("comments") or [] if x["url"] == c["url2"]]


def end_b(label, c, rc, out, names, orch=False):
    """The checks of end (b), then a rerun: one escalation, one comment, one ask."""
    esc = restack_escalations(c)
    question = esc[0].get("question") if len(esc) == 1 else ""
    check(label + ": exit 1 and one FAIL restack: conflict line",
          rc == 1 and len([x for x in lines(out) if x.startswith("FAIL restack: conflict")]) == 1)
    check(label + ": one escalation restack conflict whose question names " + ", ".join(names)
          + ", the branch, the target and the two answers",
          len(esc) == 1 and esc[0].get("answer") is None and all(n in question for n in names)
          and c["b2"] in question and c["b1"] in question and "by hand" in question and "window session" in question)
    check(label + ": run_state is blocked", state(c["s2"])["run"].get("run_state") == "blocked")
    com = posted(c)
    check(label + ": one comment on the upper PR that names " + ", ".join(names),
          len(com) == 1 and all(n in com[0]["body"] for n in names) and has(out, "ok comment: " + c["url2"]))
    check(label + ": no push, every head unchanged and no open rebase",
          heads_of(c) == c["heads"] and c["heads"][1] not in str(state(c["s2"])["run"].get("window"))
          and not os.path.exists(os.path.join(c["repo"], ".git", "rebase-merge"))
          and g(c["repo"], "branch", "--show-current") == c["b2"])
    check(label + ": the step entry d1 conflict", one_entry(c["s2"], "restack", "d1 conflict"))
    asks = [x for x in log_calls(c["d"], "orch") if "ask" in x]
    if orch:
        check(label + ": the ask call for the item, and its id in the output",
              len(asks) == 1 and asks[0][:4] == ["--orch", "o1", "ask", "t1-s2"] and asks[0][4] == question
              and has(out, "ok ask: q7"))
    else:
        check(label + ": no ask with no orchestrator", not asks and has(out, "ok ask: skipped"))
    rc2, out2, _ = stack_step("restack", c["s2"], "d1", d=c["d"], STUB_OUT_ORCH="q7")
    check(label + ": a rerun on the same conflict exits 1 and writes no second escalation, comment or ask",
          rc2 == 1 and len(restack_escalations(c)) == 1 and len(posted(c)) == 1
          and len([x for x in log_calls(c["d"], "orch") if "ask" in x]) == len(asks)
          and heads_of(c) == c["heads"])


def case_restack_resolved():
    """R1, R2, R3: a safe-class conflict resolves, passes its checks, and is pushed with both changes."""
    c = restack_seed("rs-safe", UPPER, PATCH_SAFE, three=True,
                     scout="# Scout\n\nSuite: touch %s\nGate: none in CI\n" % os.path.join(T, "rs-safe", "suite-ran"))
    d, s2, b1, b2 = c["d"], c["s2"], c["b1"], c["b2"]
    rc, out, _ = stack_step("restack", s2, "d1", d=d)
    head = g(c["repo"], "rev-parse", b2)
    remote = g(c["bare"], "rev-parse", b2)
    text = g_raw(c["bare"], "show", "%s:README.md" % b2)
    check("restack resolve: a safe-class conflict exits 0 with one ok resolve line",
          rc == 0 and "ok resolve: README.md (2 hunks)" in lines(out) and not has(out, "FAIL"))
    check("restack resolve: the remote upper branch is the new head, on the new lower head, with both changes",
          remote == head and subprocess.run([REAL_GIT, "-C", c["repo"], "merge-base", "--is-ancestor", c["fix"], remote],
                                            env=ENV).returncode == 0
          and text == PATCH_SAFE.replace(ROW_FIXED, ROW_FIXED + TOP))
    check("restack resolve: the pushed branch holds no conflict marker line",
          bool(text) and not any(MARKER_LINE.match(x) for x in text.splitlines()))
    check("restack resolve: the suite of scout.md ran before the push, and the Gate: none line ran nothing",
          os.path.exists(os.path.join(T, "rs-safe", "suite-ran")) and not has(out, "FAIL verify"))
    pushes = ((state(s2)["run"].get("window") or {}).get("own") or {}).get("pushes") or []
    check("restack resolve: the head is in run.window.own.pushes", head in pushes)
    check("restack resolve: the step entry names the resolved file",
          one_entry(s2, "restack", "d1 %s onto %s, resolved README.md" % (head[:12], b1)))
    com = posted(c)
    check("restack resolve: one comment on the upper PR names the file and says both changes are kept",
          len(com) == 1 and "README.md" in com[0]["body"] and "both" in com[0]["body"]
          and len([x for x in log_calls(d, "gh") if x[:3] == ["pr", "comment", c["url2"]]]) == 1)
    check("restack resolve: no escalation, and the restack entry of the window is cleared",
          not restack_escalations(c) and (state(s2)["run"].get("window") or {}).get("restack") is None)
    says = [x for x in log_calls(d, "window-watch") if x[:1] == ["say"]]
    check("restack resolve: the slice above hears the new head",
          bool(says) and says[-1][1] == slice_dir(c["goal"], "s3") and says[-1][-1] == "restack d1 %s %s" % (b2, head))
    rc, out, _ = stack_step("restack", s2, "d1", d=d)
    check("restack resolve: a rerun is already done and posts no second comment",
          rc == 0 and "ok push: already done" in lines(out) and len(posted(c)) == 1)


def case_restack_same_line():
    """R1, R4: both sides change the same line: end (b), with the ask of an orchestrator item."""
    c = restack_seed("rs-line", TABLE.replace(ROW, "| wordFrequency | counts words, case-blind |\n"),
                     PATCH_SAFE, orch=True)
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"], STUB_OUT_ORCH="q7")
    end_b("restack same line", c, rc, out, ["README.md", "line 5"], orch=True)
    # A new patch below makes another conflict: it is reported, and the open one stays.
    repo = c["repo"]
    stack_step("branch", slice_dir(c["goal"], "s1"), "d1", d=c["d"])
    commit(repo, "README.md", TABLE.replace(ROW, "| wordFrequency | counts all words |\n"), "a second patch below")
    g(repo, "push", "-q", "origin", c["b1"])
    stack_step("branch", c["s2"], "d1", d=c["d"])
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"], STUB_OUT_ORCH="q8")
    esc = restack_escalations(c)
    check("restack same line: another conflict while one is open writes a second escalation, comment and ask",
          rc == 1 and len(esc) == 2 and all(e.get("answer") is None for e in esc) and len(posted(c)) == 2
          and len([x for x in log_calls(c["d"], "orch") if "ask" in x]) == 2)


def case_restack_same_position():
    """R1, R4: both sides insert at one base position: end (b). A failed comment is its own FAIL line."""
    c = restack_seed("rs-pos", UPPER, TABLE.replace(ROW, ROW + "| uniqueWords | the unique words |\n"))
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"], STUB_GH_COMMENT_EXIT="1")
    check("restack same position: a failed comment prints FAIL comment and keeps the escalation",
          rc == 1 and has(out, "FAIL comment:") and len(restack_escalations(c)) == 1 and not posted(c))
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    check("restack same position: the rerun posts the comment of the open escalation once",
          rc == 1 and len(restack_escalations(c)) == 1 and len(posted(c)) == 1)
    c2 = restack_seed("rs-pos2", UPPER, TABLE.replace(ROW, ROW + "| uniqueWords | the unique words |\n"))
    rc, out, _ = stack_step("restack", c2["s2"], "d1", d=c2["d"])
    end_b("restack same position", c2, rc, out, ["README.md", "line 6"])


def case_restack_identical():
    """The patch below adds the same row as the upper slice and changes the row above it: end (b)."""
    c = restack_seed("rs-same", UPPER, PATCH_SAFE.replace(ROW_FIXED, ROW_FIXED + TOP))
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    end_b("restack identical row", c, rc, out, ["README.md", "line 6"])


def case_restack_marker_shaped():
    """A file that holds a marker-shaped line before the merge is outside the safe class."""
    base = TABLE.replace("# Roadmap\n", "Roadmap\n=======\n")
    c = restack_seed("rs-mark", base.replace(ROW, ROW + TOP), base.replace(ROW, ROW_FIXED))
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    end_b("restack marker-shaped line", c, rc, out, ["README.md", "marker"])


def case_restack_suite_fails():
    """R2: a failed suite after a resolution puts every branch back and takes end (b)."""
    c = restack_seed("rs-suite", UPPER, PATCH_SAFE, scout="# Scout\n\nSuite: false\n")
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    check("restack failed suite: the suite ran and failed", has(out, "FAIL verify:"))
    end_b("restack failed suite", c, rc, out, ["README.md", "false"])


def case_restack_killed():
    """A restack stopped after the resolution and before the push: the rerun checks, then pushes on the old lease."""
    c = restack_seed("rs-kill", UPPER, PATCH_SAFE)
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"], script=S_WRAP,
                            STUB_RECORD_FAIL="window.own.pushes")
    moved = g(c["repo"], "rev-parse", c["b2"])
    check("restack killed: a failed write before the push exits 1 with the branch rebased and not pushed",
          rc == 1 and moved != c["heads"][1] and g(c["bare"], "rev-parse", c["b2"]) == c["heads"][2])
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    check("restack killed: the rerun checks the resolved files, then pushes",
          rc == 0 and has(out, "ok verify:") and g(c["bare"], "rev-parse", c["b2"]) == moved and len(posted(c)) == 1)
    # The same stop, then another push to the remote branch: the rerun pushes nothing and reports.
    c = restack_seed("rs-moved", UPPER, PATCH_SAFE)
    stack_step("restack", c["s2"], "d1", d=c["d"], script=S_WRAP, STUB_RECORD_FAIL="window.own.pushes")
    old = c["heads"][1]
    other = g(c["repo"], "commit-tree", "-p", old, "-m", "a push by a person", old + "^{tree}")
    g(c["repo"], "push", "-q", "origin", "%s:refs/heads/%s" % (other, c["b2"]))
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    esc = restack_escalations(c)
    check("restack killed: after another push, the rerun keeps that push, puts the branch back and reports",
          rc == 1 and g(c["bare"], "rev-parse", c["b2"]) == other and g(c["repo"], "rev-parse", c["b2"]) == old
          and len(esc) == 1 and "moved" in esc[0].get("question", "")
          and state(c["s2"])["run"].get("run_state") == "blocked")


def case_safe_class_unit():
    """The classifier itself, loaded from the copied script."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("crew_step", S)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fixed, top = (b"fixed\n",), (b"top\n",)
    check("safe class: a change of one line and a row added under it are safe",
          mod.clash([(4, 5, 5, fixed)], [(5, 5, 6, top)]) == [])
    check("safe class: two changes of different lines next to each other are safe",
          mod.clash([(3, 4, 4, fixed)], [(4, 5, 5, top)]) == [])
    check("safe class: an identical change of one line is not safe",
          mod.clash([(4, 5, 5, fixed)], [(4, 5, 5, fixed)]) != [])
    check("safe class: an identical insertion at one position is not safe",
          mod.clash([(5, 5, 6, top)], [(5, 5, 6, top)]) != [])
    check("safe class: a changed line that grew, next to an insertion, is not safe",
          mod.clash([(4, 5, 5, fixed + top)], [(5, 5, 6, top)]) != [])
    check("safe class: an insertion inside a changed range is not safe",
          mod.clash([(3, 6, 4, fixed)], [(4, 4, 5, top)]) != [])


# --- restack: the patch round of PR #283 ------------------------------------
#
# A seed with any files and commits per slice. Each commit is a list of ops:
# ("w", path, bytes), ("rm", path), ("mv", old, new) or ("x", path) for a mode change.

def apply_ops(repo, ops, msg):
    for op in ops:
        if op[0] == "w":
            path = os.path.join(repo, op[1])
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(op[2])
        elif op[0] == "rm":
            g(repo, "rm", "-q", op[1])
        elif op[0] == "mv":
            g(repo, "mv", op[1], op[2])
        elif op[0] == "x":
            os.chmod(os.path.join(repo, op[1]), 0o755)
    g(repo, "add", "-A")
    g(repo, "commit", "-qm", msg)
    return g(repo, "rev-parse", "HEAD")


def ops_seed(name, slices, patch, target="s2", scout=None, orch=False):
    """A stack of slices built from ops, then a patch round on s1. `slices` is (sid, under, [commit ops]).

    The checkout ends on the target slice's branch. Return the parts, as restack_seed does.
    """
    d, repo, bare, goal = seed_goal(name, "goal-" + name, [(sid, under, "f-" + sid) for sid, under, _ in slices])
    stack_step("slices", goal, d=d)
    for sid, under, commits in slices:
        rec = slice_dir(goal, sid)
        stack_step("branch", rec, "d1", d=d)
        rec_call(rec, "deliverable", "d1", "state", "in-flight")
        for i, ops in enumerate(commits):
            apply_ops(repo, ops, "slice %s commit %d" % (sid, i + 1))
        write(os.path.join(rec, "handover.md"), "## Findings not on GitHub\n\nnone\n")
        body = os.path.join(d, "body-%s.md" % sid)
        write(body, "Body of %s.\n" % sid)
        stack_step("hand-over", rec, "d1", "--body", body, "--title", "Slice " + sid, d=d)
    s1, b1 = slice_dir(goal, "s1"), slice_branch(goal, "s1")
    stack_step("branch", s1, "d1", d=d)
    fix = apply_ops(repo, patch, "the patch round below")
    g(repo, "push", "-q", "origin", b1)
    stack_step("cleanup", s1, "d1", d=d)
    rec = slice_dir(goal, target)
    stack_step("branch", rec, "d1", d=d)
    write(os.path.join(rec, "scout.md"), "# Scout\n\nSuite: true\n" if scout is None else scout)
    if orch:
        rec_call(rec, "run", "set", "orchestrator", json.dumps({"name": "o1", "item": "t1-" + target}))
    b2 = slice_branch(goal, target)
    return {"d": d, "repo": repo, "bare": bare, "goal": goal, "s2": rec, "b1": b1, "b2": b2, "fix": fix,
            "url2": deliverable(rec, "d1").get("pr_url"),
            "heads": (g(repo, "rev-parse", b1), g(repo, "rev-parse", b2), g(bare, "rev-parse", b2)),
            "all": {sid: g(repo, "rev-parse", slice_branch(goal, sid)) for sid, _, _ in slices}}


def stack_step_git(*args, d, **extra):
    """stack_step with the stub git on PATH too, so STUB_GIT_REFUSE can refuse one git call."""
    return step(*args, log=d, PATH=BIN_STACK + os.pathsep + BIN + os.pathsep + ENV.get("PATH", ""),
                STUB_GHS=os.path.join(d, "ghs.json"), **extra)


def no_open_rebase(c):
    return not any(os.path.exists(os.path.join(c["repo"], ".git", x)) for x in ("rebase-merge", "rebase-apply"))


def reported(label, c, rc, out, cause):
    """The short checks of the report end: one escalation that names the cause, no push, no open rebase."""
    esc = restack_escalations(c)
    check(label + ": the report end, with one escalation that names " + cause,
          rc == 1 and len([x for x in lines(out) if x.startswith("FAIL restack: conflict")]) == 1
          and len(esc) == 1 and cause in esc[0].get("question", "")
          and state(c["s2"])["run"].get("run_state") == "blocked" and len(posted(c)) == 1)
    check(label + ": no push, every head unchanged and no open rebase",
          heads_of(c) == c["heads"] and no_open_rebase(c) and g(c["repo"], "branch", "--show-current") == c["b2"])


LINES10 = b"".join(b"line %d\n" % i for i in range(1, 11))


def case_restack_suite_source():
    """Item 1: the first scout.md that names a Suite command gives the checks; no Suite command takes the report."""
    marker = os.path.join(T, "rs-goal-suite", "goal-suite-ran")
    c = restack_seed("rs-goal-suite", UPPER, PATCH_SAFE, scout="# Scout\n\nGate: none\n")
    write(os.path.join(c["goal"], "scout.md"), "# Scout\n\nSuite: touch %s\n" % marker)
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    check("restack suite source: a slice scout.md with no Suite line runs the goal record's suite, then pushes",
          rc == 0 and os.path.exists(marker) and ("ok verify: suite touch %s" % marker) in lines(out)
          and g(c["bare"], "rev-parse", c["b2"]) == g(c["repo"], "rev-parse", c["b2"]))
    c = restack_seed("rs-no-suite", UPPER, PATCH_SAFE, scout="# Scout\n\nSuite: none\nGate: true\n")
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    check("restack no suite: no ok verify line when no suite ran",
          not any(x.startswith("ok verify") for x in lines(out)) and has(out, "FAIL verify:"))
    end_b("restack no suite", c, rc, out, ["README.md", "no Suite command"])
    ran = os.path.join(T, "rs-ci-suite", "ran-")
    scout = "# Scout\n\nSuite: touch %ssuite\nCI suite: %s\nGate: touch %sgate\n"
    c = restack_seed("rs-ci-suite", UPPER, PATCH_SAFE, scout=scout % (ran, "unit tests", ran))
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    check("restack CI suite: a named check runs the gate and not the suite, then pushes",
          rc == 0 and os.path.exists(ran + "gate") and not os.path.exists(ran + "suite")
          and "ok verify: CI runs the suite (unit tests)" in lines(out)
          and g(c["bare"], "rev-parse", c["b2"]) == g(c["repo"], "rev-parse", c["b2"]))
    ran = os.path.join(T, "rs-ci-none", "ran-")
    c = restack_seed("rs-ci-none", UPPER, PATCH_SAFE, scout=scout % (ran, "none", ran))
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    check("restack CI suite: none runs the suite and the gate",
          rc == 0 and os.path.exists(ran + "gate") and os.path.exists(ran + "suite")
          and not any("CI runs the suite" in x for x in lines(out)))


def case_restack_latin1():
    """Item 2: a Latin-1 file in the safe class resolves, and a suite that prints it does not crash the call."""
    base = b"caf\xe9\n\n| fn | what |\n|---|---|\n| na\xefve | counts |\n| sort | sorts |\n"
    upper = base.replace(b"| na\xefve | counts |\n", b"| na\xefve | counts |\n| top | the top \xe9 |\n")
    patch = base.replace(b"| na\xefve | counts |\n", b"| na\xefve | counts each |\n")
    c = ops_seed("rs-latin1", [("s1", None, [[("w", "README.md", base)]]),
                               ("s2", "s1", [[("w", "README.md", upper)]])],
                 [("w", "README.md", patch)], scout="# Scout\n\nSuite: cat README.md\n")
    rc, out, err = stack_step("restack", c["s2"], "d1", d=c["d"])
    pushed = subprocess.run([REAL_GIT, "-C", c["bare"], "show", "%s:README.md" % c["b2"]], env=ENV,
                            capture_output=True).stdout
    check("restack Latin-1: the conflict resolves and pushes both changes, with no crash and no open rebase",
          rc == 0 and "ok resolve: README.md (2 hunks)" in lines(out) and "Traceback" not in err
          and pushed == patch.replace(b"counts each |\n", b"counts each |\n| top | the top \xe9 |\n")
          and no_open_rebase(c))


def case_restack_no_remote():
    """Item 3: a rerun after a kill, with no remote branch, pushes with a lease that wants no remote ref."""
    c = restack_seed("rs-noremote", UPPER, PATCH_SAFE)
    g(c["bare"], "branch", "-D", c["b2"])
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"], script=S_WRAP, STUB_RECORD_FAIL="window.own.pushes")
    restack = (state(c["s2"])["run"].get("window") or {}).get("restack") or {}
    check("restack no remote: the kill leaves window.restack.remote null",
          rc == 1 and "remote" in restack and restack["remote"] is None)
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    head = g(c["repo"], "rev-parse", c["b2"])
    check("restack no remote: the rerun pushes the branch, with no false report",
          rc == 0 and g(c["bare"], "rev-parse", c["b2"]) == head and head != c["heads"][1]
          and not restack_escalations(c) and "moved" not in out and "None" not in out)


def case_restack_person_push():
    """Item 4: a person's push is never overwritten, on a first run or on a rerun after the report."""
    c = restack_seed("rs-moved2", UPPER, PATCH_SAFE)
    stack_step("restack", c["s2"], "d1", d=c["d"], script=S_WRAP, STUB_RECORD_FAIL="window.own.pushes")
    old = c["heads"][1]
    other = g(c["repo"], "commit-tree", "-p", old, "-m", "a push by a person", old + "^{tree}")
    g(c["repo"], "push", "-q", "origin", "%s:refs/heads/%s" % (other, c["b2"]))
    stack_step("restack", c["s2"], "d1", d=c["d"])
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    check("restack person push: a rerun after the report pushes nothing and writes no second escalation or comment",
          rc == 1 and g(c["bare"], "rev-parse", c["b2"]) == other and g(c["repo"], "rev-parse", c["b2"]) == old
          and len(restack_escalations(c)) == 1 and len(posted(c)) == 1)
    c = restack_seed("rs-person", UPPER, PATCH_SAFE)
    old = c["heads"][1]
    other = g(c["repo"], "commit-tree", "-p", old, "-m", "a push by a person", old + "^{tree}")
    g(c["repo"], "push", "-q", "origin", "%s:refs/heads/%s" % (other, c["b2"]))
    c["heads"] = (c["heads"][0], c["heads"][1], other)
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    reported("restack person push", c, rc, out, other[:12])
    check("restack person push: the call rebases nothing", not any(x.startswith("ok rebase") for x in lines(out)))
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    check("restack person push: a rerun pushes nothing and posts no second comment",
          rc == 1 and heads_of(c) == c["heads"] and len(restack_escalations(c)) == 1 and len(posted(c)) == 1)
    # Entry 4a: a clean rebase killed before its push. The rerun pushes it.
    c = restack_seed("rs-cleankill", UPPER, TABLE.replace("# Roadmap\n", "# The roadmap\n"))
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"], script=S_WRAP, STUB_RECORD_FAIL="window.own.pushes")
    moved = g(c["repo"], "rev-parse", c["b2"])
    rc2, out2, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    check("restack clean kill: the rerun of a clean rebase killed before its push pushes it",
          rc == 1 and moved != c["heads"][1] and rc2 == 0 and g(c["bare"], "rev-parse", c["b2"]) == moved
          and not restack_escalations(c))


def case_restack_pass_after_report():
    """Item 5: a rerun that passes after a report answers the escalation and sets run_state back to delivered."""
    c = restack_seed("rs-after", UPPER, PATCH_SAFE, scout="# Scout\n\nSuite: false\n")
    stack_step("restack", c["s2"], "d1", d=c["d"])
    before = state(c["s2"])["run"].get("run_state")
    write(os.path.join(c["s2"], "scout.md"), "# Scout\n\nSuite: true\n")
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    esc = restack_escalations(c)
    head = g(c["repo"], "rev-parse", c["b2"])
    check("restack pass after report: the rerun pushes, answers the escalation and sets run_state delivered",
          before == "blocked" and rc == 0 and g(c["bare"], "rev-parse", c["b2"]) == head
          and len(esc) == 1 and "resolved by a restack rerun at %s" % head[:12] in (esc[0].get("answer") or "")
          and state(c["s2"])["run"].get("run_state") == "delivered"
          and (state(c["s2"])["run"].get("window") or {}).get("restack") is None)


def case_restack_unsafe_causes():
    """Item 6: added on both sides, delete/modify, a rename, a mode change and binary each take the report."""
    readme = [("w", "README.md", TABLE.encode())]
    numbered = LINES10.replace(b"line 1\n", b"line one\n")
    second = LINES10.replace(b"line 2\n", b"line two\n")
    cases = [
        ("added on both sides", "rs-addadd", [], [("w", "y.txt", b"upper\n")], [("w", "y.txt", b"lower\n")]),
        ("deleted on one side", "rs-delmod", [("w", "x.txt", LINES10)], [("w", "x.txt", second)], [("rm", "x.txt")]),
        ("a rename", "rs-rename", [("w", "x.txt", LINES10)], [("w", "x.txt", second)],
         [("mv", "x.txt", "y.txt"), ("w", "y.txt", numbered)]),
        ("a mode or type change", "rs-mode", [("w", "x.txt", LINES10)], [("w", "x.txt", second)],
         [("w", "x.txt", numbered), ("x", "x.txt")]),
        ("binary", "rs-binary", [("w", "x.bin", b"\0a\n\0b\n\0c\n")], [("w", "x.bin", b"\0a\n\0B\n\0c\n")],
         [("w", "x.bin", b"\0A\n\0b\n\0c\n")]),
    ]
    for cause, name, base, upper, patch in cases:
        c = ops_seed(name, [("s1", None, [readme + base]), ("s2", "s1", [upper])], patch)
        rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
        reported("restack unsafe " + cause, c, rc, out, cause)


def case_merge_regions_unit():
    """Item 7: merge_regions on the regions of hunks, from a real git diff."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("crew_step_m", S)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    d, repo, _ = make_repo("merge-unit", remote=False)

    def blob(data):
        return subprocess.run([REAL_GIT, "-C", repo, "hash-object", "-w", "--stdin"], input=data, env=ENV,
                              capture_output=True).stdout.decode().strip()

    def merge(base, ours, theirs):
        b, o, t = blob(base), blob(ours), blob(theirs)
        ho, ht = mod.hunks(repo, b, o, ours), mod.hunks(repo, b, t, theirs)
        if ho is None or ht is None or mod.clash(ho, ht):
            return None
        return mod.merge_regions(mod.split_lines(base), ho, ht)

    base = b"a\nb\nc\nd\ne\nf\n"
    check("merge_regions: several hunks of both sides keep every change",
          merge(base, b"a\nB\nc\nd\ne\nF\n", b"a\nb\nc\nD\ne\nf\n") == b"a\nB\nc\nD\ne\nF\n")
    check("merge_regions: a deletion of the first line, with a change below",
          merge(base, b"b\nc\nd\ne\nf\n", b"a\nb\nC\nd\ne\nf\n") == b"b\nC\nd\ne\nf\n")
    check("merge_regions: a file with no final newline keeps none",
          merge(b"a\nb\nc", b"A\nb\nc", b"a\nb\nC") == b"A\nb\nC")
    check("merge_regions: CRLF line ends stay CRLF",
          merge(b"a\r\nb\r\nc\r\nd\r\n", b"A\r\nb\r\nc\r\nd\r\n", b"a\r\nb\r\nc\r\nD\r\n") == b"A\r\nb\r\nc\r\nD\r\n")


def case_resolve_loop():
    """Item 8: two stops in two commits, a stop on a branch below, a failed stage write, two stops on one commit."""
    sort = "| sortWords | sorts |\n"
    base = TABLE.replace(sort, "| a | a |\n| b | b |\n" + sort)
    patch = base.replace(ROW, ROW_FIXED).replace(sort, "| sortWords | sorts in order |\n")
    one = base.replace(ROW, ROW + TOP)
    two = one.replace(sort, sort + "| last | the last |\n")
    c = ops_seed("rs-two", [("s1", None, [[("w", "README.md", base.encode())]]),
                            ("s2", "s1", [[("w", "README.md", one.encode())], [("w", "README.md", two.encode())]])],
                 [("w", "README.md", patch.encode())])
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    want = patch.replace(ROW_FIXED, ROW_FIXED + TOP).replace("sorts in order |\n", "sorts in order |\n| last | the last |\n")
    check("restack two stops: both commits resolve, and the push holds every change",
          rc == 0 and has(out, "ok resolve: README.md") and g_raw(c["bare"], "show", "%s:README.md" % c["b2"]) == want
          and len(g(c["bare"], "rev-list", "%s..%s" % (c["b1"], c["b2"])).split()) == 2)
    # A stop on the branch below: restack of the top slice, whose lower slice conflicts with the patch.
    c = ops_seed("rs-below", [("s1", None, [[("w", "README.md", TABLE.encode())]]),
                              ("s2", "s1", [[("w", "README.md", UPPER.encode())]]),
                              ("s3", "s2", [[("w", "c.txt", b"c\n")]])],
                 [("w", "README.md", PATCH_SAFE.encode())], target="s3")
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    reported("restack stop below", c, rc, out, "a branch below this slice")
    check("restack stop below: the lower branch is as it was",
          g(c["repo"], "rev-parse", slice_branch(c["goal"], "s2")) == c["all"]["s2"])
    # A failed stage write.
    c = restack_seed("rs-stage", UPPER, PATCH_SAFE)
    rc, out, _ = stack_step_git("restack", c["s2"], "d1", d=c["d"], STUB_GIT_REFUSE="--cacheinfo")
    reported("restack failed stage write", c, rc, out, "could not stage")
    # Two stops on one commit: the continue fails and leaves the rebase where it was.
    c = restack_seed("rs-twice", UPPER, PATCH_SAFE)
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"], STUB_GH_CONTINUE_EXIT="3")
    reported("restack two stops on one commit", c, rc, out, "twice on one commit")


def case_report_reruns():
    """Item 9: a failed ask and its rerun; a resolved push whose comment failed, and its rerun."""
    c = restack_seed("rs-askfail", TABLE.replace(ROW, "| wordFrequency | counts words, case-blind |\n"),
                     PATCH_SAFE, orch=True)
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"], STUB_ORCH_EXIT="1")
    asks = lambda: [x for x in log_calls(c["d"], "orch") if "ask" in x]
    check("restack failed ask: FAIL ask, and the escalation stays", rc == 1 and has(out, "FAIL ask:")
          and len(restack_escalations(c)) == 1 and len(asks()) == 1)
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"], STUB_OUT_ORCH="q9")
    check("restack failed ask: the rerun asks once and posts no second comment",
          has(out, "ok ask: q9") and len(asks()) == 2 and len(posted(c)) == 1 and len(restack_escalations(c)) == 1)
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"], STUB_OUT_ORCH="q10")
    check("restack failed ask: a third run asks no more", len(asks()) == 2 and has(out, "ok ask: q9: already asked"))
    c = restack_seed("rs-comfail", UPPER, PATCH_SAFE)
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"], STUB_GH_COMMENT_EXIT="1")
    head = g(c["repo"], "rev-parse", c["b2"])
    check("restack failed resolution comment: the push is done, FAIL comment, exit 1",
          rc == 1 and has(out, "FAIL comment:") and g(c["bare"], "rev-parse", c["b2"]) == head and not posted(c))
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    rc3, out3, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    detail = "d1 %s onto %s, resolved README.md" % (head[:12], c["b1"])
    check("restack failed resolution comment: the rerun posts it once and writes the step entry once",
          rc == 0 and rc3 == 0 and len(posted(c)) == 1
          and len([x for x in entries_of(c["s2"], "restack") if x.get("detail") == detail]) == 1)


def case_put_back():
    """Item 10: a failed check puts a lower branch back with branch -f, or says that the branches need a person."""
    slices = [("s1", None, [[("w", "README.md", TABLE.encode())]]),
              ("s2", "s1", [[("w", "b.txt", b"b\n")]]),
              ("s3", "s2", [[("w", "README.md", UPPER.encode())]])]
    c = ops_seed("rs-putback", slices, [("w", "README.md", PATCH_SAFE.encode())], target="s3",
                 scout="# Scout\n\nSuite: false\n")
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    check("put_back: a failed check puts the moved lower branch back with branch -f",
          rc == 1 and g(c["repo"], "rev-parse", slice_branch(c["goal"], "s2")) == c["all"]["s2"]
          and g(c["repo"], "rev-parse", c["b2"]) == c["heads"][1] and has(out, "FAIL restack: conflict")
          and "every branch is as it was" in out)
    c = ops_seed("rs-putback2", slices, [("w", "README.md", PATCH_SAFE.encode())], target="s3",
                 scout="# Scout\n\nSuite: false\n")
    rc, out, _ = stack_step_git("restack", c["s2"], "d1", d=c["d"], STUB_GIT_REFUSE=c["all"]["s2"])
    esc = restack_escalations(c)
    check("put_back: a branch that cannot go back says that the branches need a person",
          rc == 1 and "the branches need a person" in out and len(esc) == 1
          and "need a person" in esc[0].get("question", "") and g(c["bare"], "rev-parse", c["b2"]) == c["heads"][2])


run_case("slices: the slice records", case_slices_records)
run_case("slices: the goal directory", case_slices_goal_dir)
run_case("F1 three slices", case_three_slices)
run_case("F2 the goal reconcile", case_reconcile_order)
run_case("F4 a refactor slice below", case_refactor_below)
run_case("F5 a failed link", case_link_fails)
run_case("stacked goal", case_stacked_goal)
run_case("restack: a conflict, and a merged slice below", case_conflict_and_merged)
run_case("branch after the slice below merged", case_branch_after_merge)
run_case("safe class: the classifier", case_safe_class_unit)
run_case("restack: a resolved conflict", case_restack_resolved)
run_case("restack: the same line", case_restack_same_line)
run_case("restack: the same position", case_restack_same_position)
run_case("restack: an identical row", case_restack_identical)
run_case("restack: a marker-shaped line", case_restack_marker_shaped)
run_case("restack: a failed suite", case_restack_suite_fails)
run_case("restack: a killed resolution", case_restack_killed)
run_case("restack: the suite source", case_restack_suite_source)
run_case("restack: a Latin-1 file", case_restack_latin1)
run_case("restack: no remote branch", case_restack_no_remote)
run_case("restack: a person's push", case_restack_person_push)
run_case("restack: a pass after a report", case_restack_pass_after_report)
run_case("restack: the causes outside the safe class", case_restack_unsafe_causes)
run_case("merge_regions: the unit checks", case_merge_regions_unit)
run_case("restack: the resolve loop", case_resolve_loop)
run_case("restack: the reruns of the report", case_report_reruns)
run_case("restack: put_back", case_put_back)


# --- a recorded path that is a plain directory inside the repo ---------------
# Git run in such a directory answers for the repo around it.

def make_plain(path):
    shutil.rmtree(path, ignore_errors=True)
    write(os.path.join(path, "left.txt"), "x\n")


def repo_facts(repo):
    return (raw(os.path.join(repo, "README")), g(repo, "branch", "--show-current"), g(repo, "rev-parse", "HEAD"),
            g(repo, "reflog"), g(repo, "for-each-ref"))


def refused(label, rc, out, repo, before):
    fails = [x for x in lines(out) if x.startswith("FAIL")]
    check(label + ": exit 1 and one FAIL work-tree line", rc == 1 and len(fails) == 1
          and fails[0].startswith("FAIL work-tree: "))
    check(label + ": the edit, the branch, HEAD and the refs of the repo stay", repo_facts(repo) == before)


def in_repo_base(repo):
    return os.path.join(repo, ".claude", "worktrees", "crew", SLUG)


def case_plain_branch():
    for label, target in (("held", "deliverable-1"), ("territory", "alpha")):
        d, repo, _ = make_repo("pl-" + label)
        rec = make_record(d, repo, packages=PKGS, run={"worktree_base": in_repo_base(repo)})
        rc, _, _ = step("branch", rec, "deliverable-1", "--held", *TERR)
        path = os.path.join(in_repo_base(repo), "worktrees", target)
        check("plain directory, %s: the seed cut the worktree inside the repo" % label,
              rc == 0 and g(path, "rev-parse", "--show-toplevel") == path)
        make_plain(path)
        write(os.path.join(repo, "README"), "EDIT\n")
        before = repo_facts(repo)
        rc, out, _ = step("branch", rec, "deliverable-1", "--held", *TERR)
        refused("plain directory, %s, branch" % label, rc, out, repo, before)


def case_plain_repo():
    d, repo, _ = make_repo("pl-repo")
    path = os.path.join(repo, ".claude", "worktrees", "item")
    make_plain(path)
    write(os.path.join(repo, "README"), "EDIT\n")
    before = repo_facts(repo)
    rec = make_record(d, path)
    rc, out, _ = step("branch", rec, "deliverable-1")
    refused("plain directory at run.repo, branch", rc, out, repo, before)
    check("plain directory at run.repo, branch: no record write", deliverable(rec) is None)

    d, repo, _ = make_repo("pl-restore")
    g(repo, "branch", "other")
    path = os.path.join(repo, ".claude", "worktrees", "item")
    make_plain(path)
    before = repo_facts(repo)
    rec = make_record(d, path, deliverables=[
        {"id": "deliverable-1", "branch": DEL_BRANCH, "base": g(repo, "rev-parse", "HEAD"), "state": "in-flight",
         "pr_url": None, "checkout_branch": "other", "checkout_restored": None}])
    rc, out, _ = step("cleanup", rec, "deliverable-1")
    check("plain directory at run.repo, cleanup: FAIL restore, and the repo keeps its branch",
          rc == 1 and has(out, "FAIL restore: ") and repo_facts(repo) == before)


def case_plain_verify():
    for label in ("run.checkout", "--repo", "--ic-branch"):
        d, repo, rec, base = seed_verify("pl-verify" + label.strip("-"), ic_name="ic-alpha-r1")
        red = commit(repo, "tests/test_a.py", "test\n", "red test")
        commit(repo, "src/a.py", "x = 1\n", "fix")
        path = os.path.join(in_repo_base(repo), "worktrees", "alpha")
        make_plain(path)
        args = ["--criterion", "test -f src/a.py", "--no-suite", "--red", red]
        if label == "run.checkout":
            rec_call(rec, "run", "set", "checkout", json.dumps(path))
        elif label == "--repo":
            args += ["--repo", path]
        else:
            write(os.path.join(rec, "worktrees.json"), json.dumps({"ic-alpha-r1": {
                "worktree": path, "branch": DEL_BRANCH, "session_ids": [SESSION], "orphaned": False}}))
            args += ["--ic-branch"]
        # The repo is clean, so only the check of the path can stop the red switch.
        before = repo_facts(repo)
        rc, out, _ = step("verify", rec, "p1", *args)
        refused("plain directory at %s, verify --red" % label, rc, out, repo, before)


def case_plain_restack():
    c = restack_seed("rs-plain", UPPER, PATCH_SAFE)
    path = os.path.join(in_repo_base(c["repo"]), "worktrees", "d1")
    make_plain(path)
    rec_call(c["s2"], "run", "set", "checkout", json.dumps(path))
    before = repo_facts(c["repo"])
    rc, out, _ = stack_step("restack", c["s2"], "d1", d=c["d"])
    refused("plain directory at run.checkout, restack", rc, out, c["repo"], before)
    check("plain directory at run.checkout, restack: every branch and the remote stay", heads_of(c) == c["heads"])


run_case("plain directory: branch", case_plain_branch)
run_case("plain directory: run.repo", case_plain_repo)
run_case("plain directory: verify", case_plain_verify)
run_case("plain directory: restack", case_plain_restack)


# --- greps of the script: R17, R19, R20 ------------------------------------

text = (raw(SRC) or b"").decode()
src_lines = text.splitlines()
force = [x for x in src_lines if "--force" in x and "--force-with-lease" not in x]
check("R17 --force appears only on the probe line", bool(force) and all("probe" in x for x in force))
lease = [x for x in src_lines if "--force-with-lease" in x]
check("restack: --force-with-lease appears only on the push of a restack, with the branch and its old remote head",
      len(lease) == 1 and "remote_old" in lease[0])
check("R19 no Skill call in the script", bool(text) and "Skill" not in text)
check("no test switch CREW_PARK_TEST_FAIL in the script", bool(text) and "CREW_PARK_TEST_FAIL" not in text)
check("R19 no open() of the body file", bool(text) and not any("open(" in x and "body" in x for x in src_lines))
write_open = re.compile(r"""open\([^)]*["'][wax]b?\+?["']""")
writes = [x for x in src_lines if write_open.search(x) or ".write_text(" in x or ".write_bytes(" in x]
# The files the script writes itself: worktrees.json, the verify patch file, the
# park's prompt file and log (park/prompt-<n>.md, park/park.log), and the plan
# files that `slices` copies into a slice record.
check("R20 every write-mode open() names worktrees, the verify patch, a park file or a slice copy",
      bool(text) and all("worktrees" in x or "patch" in x or "park" in x or "slice" in x for x in writes))
check("R20 no state.json line writes the file",
      bool(text) and not any("state.json" in x and (write_open.search(x) or ".write(" in x or "write_json" in x) for x in src_lines))
base_ref = None
for ref in ("origin/main",):
    if subprocess.run([REAL_GIT, "-C", HERE, "rev-parse", "--verify", "--quiet", ref], env=ENV,
                      capture_output=True).returncode == 0:
        base_ref = ref
if base_ref is None:
    print("skip R20 the command line of crew-record.py is unchanged: no origin/main in this checkout")
else:
    # R20 guards the command line that crew-step.py calls. crew-record.py may change inside
    # (a lock, a new field), but every usage line of the merge base must still be there.
    mb = subprocess.run([REAL_GIT, "-C", HERE, "merge-base", "HEAD", base_ref], env=ENV,
                        capture_output=True, text=True)
    old = subprocess.run([REAL_GIT, "-C", HERE, "show", mb.stdout.strip() + ":./crew-record.py"], env=ENV,
                         capture_output=True, text=True)
    usage = re.compile(r"^  crew-record\.py <record-dir> .*$", re.M)
    # The goal check cut the `--no-review` and `--past-cap` forms: no step calls them.
    # The plan shape `full` is refused for a new write (spec R12 of jerridan/crew#205): the
    # usage line that named it now names `simple|slices`.
    cut = ("--no-review accepted-round", "arm-review --head <sha> [--past-cap]",
           "step plan --detail <simple|full>")
    old_lines = [x for x in (usage.findall(old.stdout) if old.returncode == 0 else [])
                 if not any(c in x for c in cut)]
    new_lines = usage.findall((raw(REAL_RECORD) or b"").decode())
    check("R20 every usage line of crew-record.py at the merge base with " + base_ref + " is still there",
          bool(old_lines) and all(x in new_lines for x in old_lines))


# --- end -------------------------------------------------------------------

shutil.rmtree(T, ignore_errors=True)
print("%d of %d checks passed" % (passed, total))
sys.exit(0 if passed == total else 1)
