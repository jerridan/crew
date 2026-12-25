#!/usr/bin/env python3
"""Run a fixed sequence of a crew project lead's commands and record writes in
one call.

usage:
  crew-step.py launch-check <record-dir>
  crew-step.py branch <record-dir> <deliverable-id> [--branch <name>] [--held] [--start-point <ref>] [--territory <slug>=<ic-name> ...]
  crew-step.py verify <record-dir> <package-id> [--repo <path>] [--criterion <cmd>] [--tests <cmd>] [--suite <cmd> [--local-suite] | --no-suite] [--timeout <s>] [--red <sha>] [--pattern <regex>] [--ic-branch] [--diff]
  crew-step.py hand-over <record-dir> <deliverable-id> --body <file> --title <t>
  crew-step.py hand-over <record-dir> <deliverable-id> --local
  crew-step.py cleanup <record-dir> <deliverable-id>
  crew-step.py close <record-dir> [--word deployed|no-deploy|merged|principal]
  crew-step.py slices <goal-record-dir>
  crew-step.py restack <record-dir> <deliverable-id>
  crew-step.py park <record-dir> --reason usage|pause|question --next "<text>" [--until <epoch>] [--by <name>] [--delay <seconds>]
  crew-step.py unpark <record-dir> [--by "<text>"]

`skills/project-lead/references/crew-step.md` owns what each subcommand and
flag does, and when the project lead runs it.

`skills/project-lead/references/crew-step.md` also owns the output lines, the
evidence markers and the exit codes.

Record writes. Every write to the record's state goes through
`crew-record.py`, which runs from this script's own directory, as `spend.py`
does. `crew-orch.py`, `launcher.py` and `crew-usage.py` run from
`../../orchestrator/scripts/`. This script writes one record file itself:
`worktrees.json`. A park writes its prompt file and its log in
`<record-dir>/park/`. `slices` copies the plan files of a goal record into
each slice record. It decides nothing that the project
lead judges: it reads no PR body, writes no `decisions.md` entry, and
escalates nothing, except a `restack` conflict outside the safe class, which
`crew-step.md`'s "restack" owns.

The step log. Each subcommand but `park-helper` appends one entry to
`run.steps` with `crew-record.py step`. `crew-step.md`'s "The step entry" owns
which call carries each entry and its `detail`. A newline in a detail is
written as the two characters `\\n`, because a detail is one line.

Slices. A goal record with `run.slices` has one slice record per slice,
`<parent of the goal record>/<goal-slug>-<slice-id>`, which holds `run.goal`
and `run.slice`. A slice record's session writes one thing into the goal
record: `crew-record.py slice reconcile` at the hand-over. It reads the goal
record and the record of the slice below, and writes neither. Every `gh
stack` call is a non-interactive form with its stdin closed.

Python 3 standard library only.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RECORD = os.path.join(HERE, "crew-record.py")
SPEND = os.path.join(HERE, "spend.py")
BOUNDED = os.path.join(HERE, "bounded-run.py")
ORCH = os.path.normpath(os.path.join(HERE, "..", "..", "orchestrator", "scripts", "crew-orch.py"))
ORCH_SCRIPTS = os.path.normpath(os.path.join(HERE, "..", "..", "orchestrator", "scripts"))
LAUNCHER = os.path.join(ORCH_SCRIPTS, "launcher.py")
USAGE = os.path.join(ORCH_SCRIPTS, "crew-usage.py")
PARK_MD = os.path.normpath(os.path.join(HERE, "..", "references", "park.md"))
PARK_REASONS = ("usage", "pause", "question")
PARK_DELAY = 20
NO_MATCH = 3
WINDOW_WATCH = os.path.normpath(os.path.join(HERE, "..", "..", "delivered-window", "scripts", "window-watch.py"))
# The fixed trigger text of a failed launch check 3. An older record holds the
# second text, from before the escalation triggers were numbered again.
NO_REMOTE = ("launch check 3: no remote", "launch check 3 (trigger 6): no remote")
TAIL = 40
# The limit of a criterion and of the tests of a package: the longest that one Bash call can last.
TIMEOUT = 600
STOPPED = "bounded-run: stopped: "


class Usage(Exception):
    """A usage error: the call exits 2 and runs nothing."""


class Out:
    """The step lines, then the evidence blocks, then the exit code."""

    def __init__(self):
        self.failed = False
        self.evidence = []

    def ok(self, step, detail):
        print("ok %s: %s" % (step, detail), flush=True)

    def fail(self, step, detail):
        self.failed = True
        self.last_fail = "%s: %s" % (step, detail)
        print("FAIL %s: %s" % (step, detail), flush=True)

    def line(self, text):
        print(text, flush=True)

    def add(self, name, text):
        self.evidence.append((name, text))

    def finish(self, diff=None):
        for name, text in self.evidence:
            sys.stdout.write("--- %s\n" % name)
            if text:
                sys.stdout.write(text if text.endswith("\n") else text + "\n")
        if diff is not None:
            # The diff prints byte for byte, with no word after it.
            sys.stdout.write("--- diff\n")
            sys.stdout.write(diff)
        sys.stdout.flush()
        return 1 if self.failed else 0


# --- commands ---------------------------------------------------------------

def run(cmd, cwd=None):
    try:
        # A byte that is not UTF-8, in a path or in file content, never stops the call.
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="surrogateescape")
    except OSError as exc:
        return subprocess.CompletedProcess(cmd, 127, "", str(exc))


def gh(args, cwd, env=None):
    """One `gh` call with its stdin closed, so no form can open a prompt or an editor."""
    try:
        return subprocess.run(["gh"] + list(args), cwd=cwd, capture_output=True, text=True,
                              errors="surrogateescape", stdin=subprocess.DEVNULL, env=dict(os.environ, **env) if env else None)
    except OSError as exc:
        return subprocess.CompletedProcess(["gh"] + list(args), 127, "", str(exc))


def git(where, *args):
    return run(["git", "-C", where] + list(args))


def err(result):
    """The command's own error text, on one line."""
    text = (result.stderr or "").strip() or (result.stdout or "").strip()
    text = " | ".join(line.strip() for line in text.splitlines() if line.strip())
    return text or "exit %d" % result.returncode


def record(rec, *args):
    return run([sys.executable, RECORD, rec] + list(args))


def record_step(out, rec, label, args, step="record"):
    """One crew-record.py call, one line. Return True when it passed."""
    result = record(rec, *args)
    if result.returncode == 0:
        out.ok(step, label)
        return True
    out.fail(step, "%s: %s" % (label, err(result)))
    return False


def step_args(name, detail):
    """The crew-record.py arguments of one step log entry.

    A newline in the detail is written as the two characters `\\n`, because
    a detail is one line.
    """
    args = ["step", name]
    if detail is not None:
        args += ["--detail", detail.replace("\r", "\\r").replace("\n", "\\n")]
    return args


def shell(cmd, cwd, timeout, *flags):
    """Run a criterion, test, suite or gate command through bounded-run.py.

    Return its exit code, its output, and why bounded-run.py stopped it, or
    None when the command ended by itself. The output goes to a file: a
    process that escaped can hold a pipe open.
    """
    with tempfile.TemporaryFile() as handle:
        code = subprocess.run([sys.executable, BOUNDED, "--timeout", str(timeout), *flags, cmd], cwd=cwd,
                              stdout=handle, stderr=subprocess.STDOUT).returncode
        handle.seek(0)
        text = handle.read().decode("utf-8", "replace")
    said = [line for line in text.splitlines() if line.startswith(STOPPED)]
    return code, text, said[-1][len(STOPPED):] if code == 124 and said else None


def exit_detail(code, stopped):
    return "exit %d%s" % (code, ", stopped: " + stopped if stopped else "")


def tail(text):
    return "\n".join(text.splitlines()[-TAIL:])


# --- the record -------------------------------------------------------------

def load_state(rec):
    path = os.path.join(rec, "state.json")
    if not os.path.isfile(path):
        raise Usage("no record at %s: state.json is missing" % rec)
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def find(items, wanted):
    for item in items or []:
        if item.get("id") == wanted:
            return item
    return None


def load_worktrees(rec):
    path = os.path.join(rec, "worktrees.json")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def save_worktrees(rec, data):
    """Write worktrees.json in one atomic replace."""
    worktrees_path = os.path.join(rec, "worktrees.json")
    worktrees_tmp = "%s.%d.tmp" % (worktrees_path, os.getpid())
    with open(worktrees_tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    os.replace(worktrees_tmp, worktrees_path)


def session_id(run_state):
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if sid:
        return sid
    ids = run_state.get("session_ids") or []
    return ids[-1] if ids else None


def real(path):
    return os.path.realpath(path)


def registered(repo):
    """Map each registered worktree's real path to its branch (or None)."""
    result = git(repo, "worktree", "list", "--porcelain")
    found, path = {}, None
    for line in result.stdout.splitlines():
        if line.startswith("worktree "):
            path = real(line[len("worktree "):])
            found[path] = None
        elif line.startswith("branch ") and path:
            found[path] = line[len("branch "):].replace("refs/heads/", "", 1)
    return found


def own_tree(path):
    """True when the path is the top level of its own work tree, the main one or a linked one.

    In a plain directory inside a repo, git answers for the repo around it, and
    `git worktree list` can still name a directory that was deleted and made again.
    """
    top = git(path, "rev-parse", "--show-toplevel")
    return top.returncode == 0 and real(top.stdout.rstrip("\n")) == real(path)


NOT_OWN_TREE = ("%s is not the top level of its own work tree, so git there can act on the repo around it. "
                "Nothing was changed in it")


def branch_exists(repo, name):
    return git(repo, "rev-parse", "--verify", "--quiet", "refs/heads/" + name).returncode == 0


def classify(status_text, file_set):
    """Split `status --porcelain -z` by the clean-tree definition.

    With -z, git quotes no path, and a rename names its source in the next record.
    """
    tracked, inside, outside = [], [], []
    records = status_text.split("\0")
    i = 0
    while i < len(records):
        record_text = records[i]
        i += 1
        if len(record_text) < 4:
            continue
        code, path = record_text[:2], record_text[3:]
        if "R" in code or "C" in code:
            i += 1
        if code == "??":
            (inside if path in file_set else outside).append(path)
        else:
            tracked.append(path)
    return tracked, inside, outside


def check_id(value, what):
    """A name that goes into a path or a branch holds no `/` and no `..`."""
    if not value or "/" in value or ".." in value:
        raise Usage("%s is not a valid %s: it holds a / or .. or is empty" % (value, what))


def check_branch_name(name):
    if run(["git", "check-ref-format", "--branch", name]).returncode != 0:
        raise Usage("%s is not a valid branch name" % name)


# --- argument parsing -------------------------------------------------------

def parse(argv, valued, flags, repeated=()):
    positional, opts = [], {}
    i = 0
    while i < len(argv):
        item = argv[i]
        if item in valued:
            if i + 1 >= len(argv):
                raise Usage("%s needs a value" % item)
            if item in repeated:
                opts.setdefault(item, []).append(argv[i + 1])
            elif item in opts:
                raise Usage("%s given twice" % item)
            else:
                opts[item] = argv[i + 1]
            i += 2
        elif item in flags:
            opts[item] = True
            i += 1
        elif item.startswith("--"):
            raise Usage("unknown flag %s" % item)
        else:
            positional.append(item)
            i += 1
    return positional, opts


def want(positional, count, form):
    if len(positional) != count:
        raise Usage("usage: crew-step.py " + form)
    return positional


# --- slices: the goal record and the slice below --------------------------

def goal_of(rec, run_state):
    """(goal record dir, its state, this slice's entry) for a slice record, else None."""
    goal, sid = run_state.get("goal"), run_state.get("slice")
    if not goal or not sid:
        return None
    gdir = os.path.join(os.path.dirname(os.path.abspath(rec)), goal)
    try:
        gstate = load_state(gdir)
    except (Usage, OSError, ValueError):
        raise Usage("the goal record %s of this slice cannot be read" % gdir)
    entry = find((gstate.get("run") or {}).get("slices"), sid)
    if not entry:
        raise Usage("the goal record %s has no slice %s" % (gdir, sid))
    return gdir, gstate, entry


def slice_record(gdir, entry):
    """(dir, state or None) of the slice record of one slice-list entry."""
    sdir = os.path.join(os.path.dirname(gdir), entry.get("record") or "")
    try:
        return sdir, load_state(sdir)
    except (Usage, OSError, ValueError):
        return sdir, None


def one_deliverable(st):
    dls = [d for d in (st or {}).get("deliverables") or [] if isinstance(d, dict)]
    return dls[0] if len(dls) == 1 else None


def below_of(rec, run_state):
    """The slice below this one: (slice id, record dir, its deliverable or None), or None."""
    found = goal_of(rec, run_state)
    if not found:
        return None
    gdir, gstate, entry = found
    under = entry.get("stacks_on")
    if not under:
        return None
    lower = find(gstate["run"].get("slices"), under)
    ldir, lstate = slice_record(gdir, lower)
    return under, ldir, one_deliverable(lstate), bool(lower.get("stacks_on"))


def remote_of(checkout):
    remotes = git(checkout, "remote").stdout.split()
    return "origin" if "origin" in remotes else (remotes[0] if len(remotes) == 1 else None)


def trunk_of(checkout, remote):
    """The default branch: the short name of <remote>/HEAD, or None."""
    if not remote:
        return None
    head = git(checkout, "rev-parse", "--abbrev-ref", remote + "/HEAD")
    name = head.stdout.strip()
    if head.returncode != 0 or not name.startswith(remote + "/"):
        return None
    return name[len(remote) + 1:]


def stack_branches(checkout):
    """The branches, bottom to top, of the local gh stack of the checked-out branch, or None."""
    view = gh(["stack", "view", "--json"], checkout)
    if view.returncode != 0:
        return None
    try:
        return [b.get("name") for b in json.loads(view.stdout).get("branches") or []]
    except (ValueError, AttributeError):
        return None


def register_stack(out, checkout, lower, name, lower_stacks):
    """Register `lower` and `name` in one local gh stack, bottom to top. Return True on a pass.

    `name` is checked out in `checkout`. A stack that holds `name` in another
    place loses its local tracking first, so a slice cut again on a new slice
    below registers again.
    """
    held = stack_branches(checkout)
    if held and lower in held and name in held and held.index(name) == held.index(lower) + 1:
        out.ok("stack", "already done")
        return True
    if held and name in held:
        dropped = gh(["stack", "unstack", "--local"], checkout)
        if dropped.returncode != 0:
            out.fail("stack", "unstack --local: %s" % err(dropped))
            return False
    remote = remote_of(checkout)
    trunk = trunk_of(checkout, remote)
    if not trunk:
        out.fail("stack", "no %s/HEAD names the trunk" % (remote or "remote"))
        return False
    if lower_stacks:
        # The slice below is already the top of a stack: add this branch on top of it.
        switched = git(checkout, "switch", "-q", lower)
        if switched.returncode != 0:
            out.fail("stack", "switch to %s: %s" % (lower, err(switched)))
            return False
        made = gh(["stack", "add", name], checkout)
        if made.returncode != 0:
            git(checkout, "switch", "-q", name)
            out.fail("stack", "gh stack add %s: %s" % (name, err(made)))
            return False
        out.ok("stack", "gh stack add %s, on %s" % (name, lower))
        return True
    made = gh(["stack", "init", "--base", trunk, lower, name], checkout)
    if made.returncode != 0:
        out.fail("stack", "gh stack init: %s" % err(made))
        return False
    if git(checkout, "branch", "--show-current").stdout.strip() != name:
        git(checkout, "switch", "-q", name)
    out.ok("stack", "gh stack init --base %s %s %s" % (trunk, lower, name))
    return True


def inbox_holds(rec, text):
    """True when the watcher inbox of a record holds this line word for word. A read only."""
    try:
        with open(os.path.join(rec, "window", "inbox.jsonl"), encoding="utf-8") as handle:
            for raw in handle:
                try:
                    if json.loads(raw).get("line") == text:
                        return True
                except ValueError:
                    continue
    except OSError:
        return False
    return False


def say_up(out, rec, state):
    """Wake the window session of each slice that stacks on this one and has an open PR."""
    run_state = state.get("run", {})
    found = goal_of(rec, run_state)
    if not found:
        return
    gdir, gstate, entry = found
    uppers = [e for e in gstate["run"].get("slices") or [] if e.get("stacks_on") == entry.get("id")]
    if not uppers:
        out.ok("say", "skipped, no slice stacks on this one")
        return
    dl = one_deliverable(state) or {}
    repo = run_state.get("repo")
    head = git(repo, "rev-parse", dl.get("branch") or "HEAD")
    if head.returncode != 0:
        out.fail("say", "rev-parse %s: %s" % (dl.get("branch"), err(head)))
        return
    for up in uppers:
        udir, ustate = slice_record(gdir, up)
        udl = one_deliverable(ustate)
        if not udl or not udl.get("pr_url"):
            out.ok("say", "skipped, %s has no open PR" % up.get("id"))
            continue
        viewed = gh(["pr", "view", udl["pr_url"], "--json", "state"], repo)
        try:
            pr_state = json.loads(viewed.stdout).get("state") if viewed.returncode == 0 else None
        except ValueError:
            pr_state = None
        if viewed.returncode != 0:
            out.fail("say", "gh pr view %s: %s" % (udl["pr_url"], err(viewed)))
            continue
        if pr_state != "OPEN":
            out.ok("say", "skipped, %s has no open PR" % up.get("id"))
            continue
        text = "restack %s %s %s" % (udl.get("id"), dl.get("branch"), head.stdout.strip())
        if inbox_holds(udir, text):
            out.ok("say", "%s: already said" % up.get("id"))
            continue
        said = run([sys.executable, WINDOW_WATCH, "say", os.path.abspath(udir), "--from",
                    str(state.get("goal_slug")), text])
        if said.returncode == 0:
            out.ok("say", "%s %s" % (up.get("id"), text))
        else:
            out.fail("say", "%s: %s" % (up.get("id"), err(said)))


# --- launch-check -----------------------------------------------------------

def probe(repo, base, log):
    """Probe one worktree base. Log each command's result. Return True on a pass."""
    probe_path = os.path.join(base, "worktrees", "probe")
    added = git(repo, "worktree", "add", "--detach", probe_path, "HEAD")
    if added.returncode != 0:
        log.append("%s: add refused (%s)" % (base, err(added)))
        return False
    passed = True
    status = git(probe_path, "status")
    if status.returncode != 0:
        log.append("%s: status refused (%s)" % (base, err(status)))
        passed = False
    # The probe is this script's own empty worktree: the one forced removal.
    removed = git(repo, "worktree", "remove", "--force", probe_path)
    if removed.returncode != 0:
        log.append("%s: remove of the probe refused (%s)" % (base, err(removed)))
        passed = False
    if passed:
        log.append("%s: add, status and remove passed" % base)
    return passed


def cmd_launch_check(argv):
    positional, _ = parse(argv, (), ())
    (rec,) = want(positional, 1, "launch-check <record-dir>")
    state = load_state(rec)
    run_state = state.get("run", {})
    repo, slug = run_state.get("repo"), state.get("goal_slug")
    if not repo or not slug:
        raise Usage("the record has no run.repo or goal_slug")
    out = Out()
    log = []
    chosen = None
    fallback = os.path.join(repo, ".claude", "worktrees", "crew", slug)
    if probe(repo, rec, log):
        chosen = rec
    elif probe(repo, fallback, log):
        ignored = git(repo, "check-ignore", "-v", fallback)
        if ignored.stdout.strip():
            log.append("%s: check-ignore matched (%s)" % (fallback, ignored.stdout.strip()))
            chosen = fallback
        else:
            log.append("%s: check-ignore printed no line" % fallback)
    if chosen:
        out.ok("base", chosen)
    else:
        out.fail("base", "; ".join(log))
    remotes = git(repo, "remote")
    names = remotes.stdout.split()
    if remotes.returncode != 0:
        out.fail("remote", err(remotes))
    elif names:
        out.ok("remote", ", ".join(names))
    else:
        out.fail("remote", "no remote")
    # gh stack: read on every run, and never a failure. Only a slice list that
    # holds a stack needs it, and the project lead decides that.
    version = gh(["stack", "--version"], repo)
    first = (version.stdout or "").strip().splitlines()
    if version.returncode == 0 and first:
        words = first[0].split()
        detail = words[words.index("version") + 1] if "version" in words[:-1] else first[0]
        out.ok("gh-stack", detail)
        stack_value = {"ok": True, "detail": detail, "at": utc_now()}
    else:
        detail = err(version)
        out.line("ask gh-stack: gh stack is not installed (%s). A slice list with a stack needs it: install it "
                 "with gh extension install github/gh-stack, or split with no stack." % detail)
        stack_value = {"ok": False, "detail": detail, "at": utc_now()}
    stack_args = ["run", "set", "gh_stack", json.dumps(stack_value)]
    if chosen:
        args, label = ["run", "set", "worktree_base", json.dumps(chosen), "--then"] + stack_args, \
            "run set worktree_base, run set gh_stack"
        # The step entry rides in the same write, once the base and the remote passed.
        if not out.failed:
            args, label = args + ["--then"] + step_args("launch-check", chosen), label + ", step launch-check"
        record_step(out, rec, label, args)
    else:
        record_step(out, rec, "run set gh_stack", stack_args)
    if chosen == fallback:
        out.line("ask collect: does the repo's test command collect files under %s? "
                 "Answer it, and escalate on a collect hit." % os.path.join(repo, ".claude"))
    return out.finish()


# --- branch -----------------------------------------------------------------

def cmd_branch(argv):
    positional, opts = parse(argv, ("--branch", "--start-point", "--territory"), ("--held",),
                             repeated=("--territory",))
    rec, did = want(positional, 2, "branch <record-dir> <deliverable-id> [--branch <name>] [--held] "
                                   "[--start-point <ref>] [--territory <slug>=<ic-name> ...]")
    check_id(did, "deliverable id")
    if opts.get("--branch"):
        check_branch_name(opts["--branch"])
    territories = []
    for item in opts.get("--territory", []):
        slug_part, sep, ic = item.partition("=")
        if not sep or not slug_part or not ic or "/" in slug_part or ".." in slug_part:
            raise Usage("--territory takes <slug>=<ic-name> with no / or .. in the slug, got %s" % item)
        territories.append((slug_part, ic))
    state = load_state(rec)
    run_state = state.get("run", {})
    repo, slug = run_state.get("repo"), state.get("goal_slug")
    if not repo or not slug:
        raise Usage("the record has no run.repo or goal_slug")
    for tslug, _ in territories:
        check_branch_name("crew/%s/%s" % (slug, tslug))
    worktree_base = run_state.get("worktree_base") or rec
    dl = find(state.get("deliverables"), did)
    wt = load_worktrees(rec) or {}
    sid = session_id(run_state)
    out = Out()

    # A slice record: the slice below, when this slice stacks on one.
    is_slice = goal_of(rec, run_state) is not None
    below = below_of(rec, run_state) if is_slice else None
    lower_branch = None
    if is_slice and dl and dl.get("pr_url"):
        # A slice with a PR: the base of the PR is the fact. The slice list can differ
        # from it (the PR below merged, and restack wrote pr_base null).
        lower_branch = dl.get("pr_base")
        if lower_branch:
            if not branch_exists(repo, lower_branch):
                out.fail("below", "the PR base %s of %s has no branch" % (lower_branch, did))
                return out.finish()
            out.ok("below", "%s, the base of the PR of %s" % (lower_branch, did))
    elif below:
        if territories:
            raise Usage("a slice that stacks on another takes no --territory")
        if opts.get("--start-point"):
            raise Usage("a slice that stacks on another starts at the branch below: --start-point is refused")
        lower_id, _, lower_dl, _ = below
        lower_branch = (lower_dl or {}).get("branch")
        if not lower_branch or not branch_exists(repo, lower_branch):
            out.fail("below", "the slice %s has no branch yet: run it first" % lower_id)
            return out.finish()
        out.ok("below", "%s, the branch of slice %s" % (lower_branch, lower_id))

    name = opts.get("--branch") or (dl.get("branch") if dl else None) or "crew/%s/%s" % (slug, did)
    current_r = git(repo, "branch", "--show-current")
    if current_r.returncode != 0:
        out.fail("held", err(current_r))
        return out.finish()
    if not own_tree(repo):
        out.fail("work-tree", NOT_OWN_TREE % repo)
        return out.finish()
    current = current_r.stdout.strip()

    # Held: the record says so, the flag says so, or another run's branch is out.
    parts = current.split("/")
    if did in wt:
        held, why = True, "held: recorded worktree %s" % wt[did].get("worktree")
    elif dl:
        held, why = False, "free, recorded deliverable on %s" % dl.get("branch")
    elif opts.get("--held"):
        held, why = True, "held: --held"
    elif current.startswith("crew/") and len(parts) > 2 and parts[1] != slug:
        held, why = True, "held: %s is another run's" % current
    else:
        held, why = False, ("free on %s" % current) if current else "free, detached"
    out.ok("held", why)

    deliverable_path = os.path.join(worktree_base, "worktrees", did)
    start_point = None
    if held:
        start_point = opts.get("--start-point") or lower_branch
        if not start_point:
            origin = git(repo, "rev-parse", "--abbrev-ref", "origin/HEAD")
            if origin.returncode == 0 and origin.stdout.strip():
                start_point = origin.stdout.strip()
        if not start_point and dl and dl.get("base"):
            start_point = dl["base"]
        if not start_point:
            out.fail("start-point", "no --start-point and no origin/HEAD")
            return out.finish()
        sha = git(repo, "rev-parse", "--verify", start_point + "^{commit}")
        if sha.returncode != 0:
            out.fail("start-point", err(sha))
            return out.finish()
        out.ok("start-point", start_point)

    # Exists: a branch or a worktree that git or the disk holds and the record does not name.
    if dl and opts.get("--branch") and dl.get("branch") != opts["--branch"]:
        out.fail("exists", "%s records branch %s, not %s" % (did, dl.get("branch"), opts["--branch"]))
        return out.finish()
    recorded_branches = {e.get("branch") for e in wt.values()}
    if dl:
        recorded_branches.add(dl.get("branch"))
    recorded_paths = {real(e.get("worktree", "")) for e in wt.values() if e.get("worktree")}
    conflicts = []
    if branch_exists(repo, name) and name not in recorded_branches:
        conflicts.append("branch %s" % name)
    if held and os.path.exists(deliverable_path) and real(deliverable_path) not in recorded_paths:
        conflicts.append("path %s" % deliverable_path)
    for tslug, ic in territories:
        tbranch = "crew/%s/%s" % (slug, tslug)
        tpath = os.path.join(worktree_base, "worktrees", tslug)
        entry = wt.get(ic)
        if entry and (real(entry.get("worktree", "")) != real(tpath) or entry.get("branch") != tbranch):
            conflicts.append("%s is recorded at %s on %s" % (ic, entry.get("worktree"), entry.get("branch")))
        if branch_exists(repo, tbranch) and tbranch not in recorded_branches:
            conflicts.append("branch %s" % tbranch)
        if os.path.exists(tpath) and real(tpath) not in recorded_paths:
            conflicts.append("path %s" % tpath)
    if conflicts:
        out.fail("exists", "not in the record: " + "; ".join(conflicts))
        return out.finish()
    out.ok("exists", "nothing outside the record")
    listed = registered(repo)
    names = ([did] if held else []) + [tslug for tslug, _ in territories]
    for path in [os.path.join(worktree_base, "worktrees", n) for n in names]:
        if real(path) in listed and not own_tree(path):
            out.fail("work-tree", NOT_OWN_TREE % path)
            return out.finish()

    def add_deliverable(base, checkout_branch):
        if dl:
            out.ok("record", "deliverable add: already done")
            return True
        entry = {"id": did, "branch": name, "base": base, "state": "pending", "pr_url": None,
                 "checkout_branch": checkout_branch, "checkout_restored": None}
        if is_slice:
            entry["pr_base"] = lower_branch
        return record_step(out, rec, "deliverable add", ["deliverable", "add", json.dumps(entry)])

    def set_checkout(path):
        if run_state.get("checkout") == path:
            out.ok("record", "run set checkout: already done")
            return True
        return record_step(out, rec, "run set checkout", ["run", "set", "checkout", json.dumps(path)])

    if held:
        checkout = deliverable_path
        if did not in wt:
            wt[did] = {"worktree": deliverable_path, "branch": name, "session_ids": [sid], "orphaned": False}
            save_worktrees(rec, wt)
        if not add_deliverable(sha.stdout.strip(), None) or not set_checkout(deliverable_path):
            return out.finish()
        if registered(repo).get(real(deliverable_path)) == name:
            out.ok("worktree", "%s: already done" % did)
        else:
            if branch_exists(repo, name):
                added = git(repo, "worktree", "add", deliverable_path, name)
            else:
                added = git(repo, "worktree", "add", deliverable_path, "-b", name, start_point)
            if added.returncode != 0:
                out.fail("worktree", "%s: %s" % (did, err(added)))
                return out.finish()
            out.ok("worktree", did)
    else:
        checkout = repo
        head = git(repo, "rev-parse", lower_branch or "HEAD")
        if head.returncode != 0:
            out.fail("switch", err(head))
            return out.finish()
        if not add_deliverable(head.stdout.strip(), current or None) or not set_checkout(repo):
            return out.finish()
        if current == name:
            out.ok("switch", "already done")
        else:
            if branch_exists(repo, name):
                switched = git(repo, "switch", name)
            elif lower_branch:
                switched = git(repo, "switch", "-c", name, lower_branch)
            else:
                switched = git(repo, "switch", "-c", name)
            if switched.returncode != 0:
                out.fail("switch", err(switched))
                return out.finish()
            out.ok("switch", name)

    if is_slice and dl and not dl.get("pr_url") and dl.get("pr_base") != lower_branch:
        if not recut(out, rec, state, dl, checkout, name, lower_branch):
            return out.finish()
    if lower_branch and not register_stack(out, checkout, lower_branch, name, bool(below and below[3])):
        return out.finish()

    due = []
    for tslug, ic in territories:
        tbranch = "crew/%s/%s" % (slug, tslug)
        tpath = os.path.join(worktree_base, "worktrees", tslug)
        if ic not in wt:
            wt[ic] = {"worktree": tpath, "branch": tbranch, "session_ids": [sid], "orphaned": False}
            save_worktrees(rec, wt)
        if registered(repo).get(real(tpath)) == tbranch:
            out.ok("worktree", "%s: already done" % tslug)
        else:
            if branch_exists(repo, tbranch):
                added = git(checkout, "worktree", "add", tpath, tbranch)
            else:
                added = git(checkout, "worktree", "add", tpath, "-b", tbranch)
            if added.returncode != 0:
                out.fail("worktree", "%s: %s" % (tslug, err(added)))
                return out.finish()
            out.ok("worktree", tslug)
        for pkg in state.get("packages") or []:
            if pkg.get("territory") != tslug:
                continue
            if pkg.get("ic_name") == ic:
                out.ok("record", "package %s set ic_name: already done" % pkg.get("id"))
            else:
                due.append((pkg.get("id"), ic))
    # The last record write: every ic_name write that is due, and the step
    # entry, in one call after the last worktree exists.
    args, labels = [], []
    for pid, ic in due:
        args += ["package", pid, "set", "ic_name", json.dumps(ic), "--then"]
        labels.append("package %s set ic_name" % pid)
    record_step(out, rec, ", ".join(labels + ["step branch"]),
                args + step_args("branch", "%s %s" % (did, name)))
    return out.finish()


def recut(out, rec, state, dl, checkout, name, lower_branch):
    """Cut a slice's branch again on the branch now below it, when it holds no work yet.

    The slice list changed under this slice (an accepted refactor-first
    finding put a new slice below it). With a PR or a commit past its base,
    the branch cannot move, and nothing changes.
    """
    did, old_base = dl.get("id"), dl.get("base")
    if dl.get("pr_url"):
        out.fail("stacks", "%s has a PR, and cannot move onto %s" % (did, lower_branch or "the default branch"))
        return False
    ahead = git(checkout, "rev-list", "--count", "%s..%s" % (old_base, name))
    if ahead.returncode != 0 or ahead.stdout.strip() != "0":
        out.fail("stacks", "%s has commits past its base, and cannot move onto %s"
                 % (did, lower_branch or "the default branch"))
        return False
    start = lower_branch or trunk_of(checkout, remote_of(checkout))
    if not start:
        out.fail("stacks", "no branch to cut %s from" % name)
        return False
    moved = git(checkout, "switch", "-q", "-C", name, start)
    if moved.returncode != 0:
        out.fail("stacks", "switch -C %s %s: %s" % (name, start, err(moved)))
        return False
    new_base = git(checkout, "rev-parse", "HEAD").stdout.strip()
    args = ["deliverable", did, "set", "base", json.dumps(new_base), "--then",
            "deliverable", did, "set", "pr_base", json.dumps(lower_branch)]
    for pkg in state.get("packages") or []:
        if pkg.get("deliverable") == did and pkg.get("base") == old_base:
            args += ["--then", "package", pkg.get("id"), "set", "base", json.dumps(new_base)]
    if not record_step(out, rec, "deliverable %s set base and pr_base" % did, args):
        return False
    out.ok("stacks", "%s cut again on %s" % (name, start))
    return True


# --- verify -----------------------------------------------------------------

def cmd_verify(argv):
    positional, opts = parse(argv, ("--repo", "--criterion", "--tests", "--suite", "--timeout", "--red", "--pattern"),
                             ("--local-suite", "--no-suite", "--ic-branch", "--diff"))
    rec, pid = want(positional, 2, "verify <record-dir> <package-id> [--repo <path>] [--criterion <cmd>] "
                                   "[--tests <cmd>] [--suite <cmd> [--local-suite] | --no-suite] [--timeout <s>] "
                                   "[--red <sha>] [--pattern <regex>] [--ic-branch] [--diff]")
    if "--suite" in opts and "--no-suite" in opts:
        raise Usage("--suite and --no-suite exclude each other")
    if opts.get("--local-suite") and "--suite" not in opts:
        raise Usage("--local-suite needs --suite")
    timeout = opts.get("--timeout", str(TIMEOUT))
    if not re.match(r"[0-9]+$", timeout):
        raise Usage("--timeout is a whole number of seconds, and 0 means no limit")
    if "--red" in opts and "--criterion" not in opts:
        raise Usage("--red needs --criterion")
    pattern = None
    if "--pattern" in opts:
        try:
            pattern = re.compile(opts["--pattern"])
        except re.error as exc:
            raise Usage("--pattern is not a valid regex: %s" % exc)
    state = load_state(rec)
    run_state = state.get("run", {})
    pkg = find(state.get("packages"), pid)
    if not pkg:
        raise Usage("no package %s in the record" % pid)
    base = pkg.get("base")
    if not base:
        raise Usage("package %s has no base" % pid)
    file_set = set(pkg.get("file_set") or [])
    dl = find(state.get("deliverables"), pkg.get("deliverable")) or {}
    checkout = run_state.get("checkout") or run_state.get("repo")
    repo = opts.get("--repo") or checkout
    ci_suite, _ = scout_commands(rec, run_state)
    if opts.get("--no-suite") or opts.get("--local-suite"):
        ci_suite = None
    out = Out()
    evidence = {}

    def write_step(hits=None):
        """The step entry, on a pass and on a fail: the fail is the step's outcome."""
        detail = "%s %s" % (pid, "fail" if out.failed else "pass")
        if ci_suite:
            detail += ", suite in CI (%s)" % ci_suite
        elif opts.get("--no-suite") or "--suite" not in opts:
            detail += ", no suite"
        if pattern is not None:
            detail += ", pattern %s: %s" % (opts["--pattern"], "not run" if hits is None else "%d hits" % hits)
        record_step(out, rec, "step verify", step_args("verify", detail))

    entry = None
    if opts.get("--ic-branch"):
        ic_name = pkg.get("ic_name")
        entry = (load_worktrees(rec) or {}).get(ic_name) if ic_name else None
        if entry and opts.get("--repo") and real(opts["--repo"]) != real(entry.get("worktree", "")):
            raise Usage("--repo %s is not the worktree of %s: %s" % (opts["--repo"], ic_name, entry.get("worktree")))
        if not entry:
            out.fail("ic-branch", "no worktrees.json entry for %s" % ic_name)
            write_step()
            return out.finish()
        repo = entry["worktree"]
    if not own_tree(repo):
        out.fail("work-tree", NOT_OWN_TREE % repo)
        write_step()
        return out.finish()

    # clean-tree
    status = git(repo, "status", "--porcelain", "-z", "--untracked-files=all")
    clean = False
    if status.returncode != 0:
        out.fail("clean-tree", err(status))
    else:
        tracked, inside, outside = classify(status.stdout, file_set)
        problems = []
        if tracked:
            problems.append("tracked changes: " + ", ".join(tracked))
        if inside:
            problems.append("untracked in the file set: " + ", ".join(inside))
        if problems:
            out.fail("clean-tree", "; ".join(problems))
        else:
            clean = True
            detail = "clean"
            if outside:
                detail += ", %d untracked outside the file set" % len(outside)
            out.ok("clean-tree", detail)
        if outside:
            evidence["untracked"] = "\n".join(outside)

    # log and stat
    log = git(repo, "log", "--oneline", base + "..HEAD")
    if log.returncode != 0:
        out.fail("log", err(log))
    else:
        out.ok("log", "%d commits since %s" % (len(log.stdout.splitlines()), base))
        evidence["log"] = log.stdout
        evidence["stat"] = git(repo, "diff", base + "..HEAD", "--stat").stdout

    # file-set
    names = git(repo, "diff", "-z", "--name-only", "--no-renames", base + "..HEAD")
    if names.returncode != 0:
        out.fail("file-set", err(names))
    else:
        files = [n for n in names.stdout.split("\0") if n]
        stray = [n for n in files if n not in file_set]
        if stray:
            out.fail("file-set", "outside the set: " + ", ".join(stray))
        else:
            out.ok("file-set", "%d files, all in the file set" % len(files))

    # ic-branch
    if entry:
        branch = git(entry["worktree"], "branch", "--show-current").stdout.strip()
        if branch == entry.get("branch"):
            out.ok("ic-branch", branch)
        else:
            out.fail("ic-branch", "the worktree is on %s, the entry names %s" % (branch or "a detached head",
                                                                              entry.get("branch")))
        if dl.get("base"):
            evidence["deliverable branch"] = git(checkout, "log", "--oneline", dl["base"] + "..HEAD").stdout

    # criterion, tests and suite
    for step, flag, limit in (("criterion", "--criterion", timeout), ("tests", "--tests", timeout),
                              ("suite", "--suite", 0)):
        if step == "suite" and ci_suite:
            out.ok("suite", "CI runs it (%s)" % ci_suite)
            continue
        if step == "suite" and opts.get("--no-suite"):
            out.ok("suite", "no suite")
            continue
        if flag not in opts:
            out.ok(step, "not given")
            continue
        code, text, stopped = shell(opts[flag], repo, limit,
                                    *["--no-memory-rule"] if step == "suite" and opts.get("--local-suite") else [])
        evidence[step] = tail(text)
        (out.ok if code == 0 else out.fail)(step, exit_detail(code, stopped))

    # red
    if "--red" in opts:
        result = red_check(out, repo, opts["--red"], opts["--criterion"], timeout, clean, file_set, evidence)
        if result:
            # One list per package keeps every result. The write adds no output line on a pass.
            kept = pkg.get("red_checks")
            kept = [x for x in kept if x in ("failed", "passed")] if isinstance(kept, list) else []
            written = record(rec, "package", pid, "set", "red_checks", json.dumps(kept + [result]))
            if written.returncode != 0:
                out.fail("record", "red result: %s" % err(written))

    # pattern
    hits = None
    if pattern is not None:
        dbase = dl.get("base") or base
        diff = git(repo, "diff", dbase + "..HEAD")
        if diff.returncode != 0:
            out.fail("pattern", err(diff))
        else:
            found = [line for line in diff.stdout.splitlines() if pattern.search(line)]
            hits = len(found)
            out.ok("pattern", "%d hits" % hits)
            evidence["pattern"] = "\n".join(found)

    # compactions
    ic_name = pkg.get("ic_name")
    found = []
    for c in run_state.get("compactions") or []:
        if ic_name and c.get("agent") == ic_name:
            found.append("ic %s: %s at %s (session %s)" % (ic_name, c.get("trigger"), c.get("at"), c.get("session_id")))
        elif c.get("agent") is None:
            found.append("project lead: %s at %s (session %s)" % (c.get("trigger"), c.get("at"), c.get("session_id")))
    if found:
        out.ok("compactions", "%d entries" % len(found))
        evidence["compactions"] = "\n".join(found)
    else:
        out.ok("compactions", "none")

    for name in ("log", "stat", "untracked", "criterion", "tests", "suite", "red", "pattern", "compactions",
                 "deliverable branch"):
        if name in evidence:
            out.add(name, evidence[name])
    diff = git(repo, "diff", base + "..HEAD")
    if diff.returncode != 0:
        out.fail("diff", err(diff))
    else:
        patch = os.path.join(rec, "diffs", "%s-verify.patch" % pid)
        try:
            os.makedirs(os.path.dirname(patch), exist_ok=True)
            with open(patch, "w", encoding="utf-8", newline="") as fh:
                fh.write(diff.stdout)
            out.ok("diff", "%s (%d lines)" % (patch, len(diff.stdout.splitlines())))
        except OSError as exc:
            out.fail("diff", "cannot write %s: %s" % (patch, exc))
    write_step(hits)
    return out.finish(diff=diff.stdout if opts.get("--diff") else None)


def red_check(out, repo, sha, criterion, timeout, clean, file_set, evidence):
    """Run the criterion at the red commit, then switch back, always.

    Return `failed` or `passed` (the criterion's result at the red sha), and
    None when the criterion did not run, or when bounded-run.py stopped it: a
    stopped criterion proves nothing.
    """
    if not clean:
        out.fail("red", "dirty tree, no switch")
        return None
    # The criterion and the suite ran at HEAD and can leave an edit: check again.
    status = git(repo, "status", "--porcelain", "-z", "--untracked-files=all")
    tracked, inside, outside_before = classify(status.stdout, file_set)
    if status.returncode != 0 or tracked or inside:
        out.fail("red", "dirty tree before the switch, no switch: %s"
                 % (", ".join(tracked + inside) or err(status)))
        return None
    branch = git(repo, "branch", "--show-current").stdout.strip()
    old_head = git(repo, "rev-parse", "HEAD").stdout.strip()
    code, text, stopped = None, "", None
    changed = []
    switched = git(repo, "switch", "--detach", sha, "-q")
    try:
        if switched.returncode == 0:
            code, text, stopped = shell(criterion, repo, timeout)
            # The tree was clean before the detach, so each change came from the criterion.
            after = git(repo, "status", "--porcelain", "-z", "--untracked-files=all")
            tracked, inside, outside = classify(after.stdout, file_set)
            changed = tracked + inside + [n for n in outside if n not in outside_before]
            if after.returncode != 0:
                changed = ["git status failed: " + err(after)]
    finally:
        # --discard-changes drops the criterion's edits, so none reaches the branch.
        flags = ["--discard-changes"] if switched.returncode == 0 else []
        back = (git(repo, "switch", "-q", *flags, branch) if branch
                else git(repo, "switch", "--detach", "-q", *flags, old_head))
    note = ""
    if changed:
        note = "; the criterion changed %s" % ", ".join(changed)
        text = text.rstrip("\n") + "\nthe criterion changed: " + ", ".join(changed)
    evidence["red"] = tail(text)
    if switched.returncode != 0:
        out.fail("red", "switch to %s failed: %s" % (sha, err(switched)))
    elif back.returncode != 0:
        out.fail("red", "switch back to %s failed: %s%s" % (branch or old_head, err(back), note))
    elif stopped:
        out.fail("red", "the criterion did not finish at %s, stopped: %s%s" % (sha, stopped, note))
    elif code == 0:
        out.fail("red", "the criterion passes at %s%s" % (sha, note))
    else:
        out.ok("red", "the criterion exits %d at %s%s" % (code, sha, note))
    if switched.returncode != 0 or stopped:
        return None
    return "passed" if code == 0 else "failed"


# --- hand-over and cleanup --------------------------------------------------

def escalation_line(out, run_state):
    found = [e for e in run_state.get("escalations") or [] if e.get("trigger") in NO_REMOTE]
    if not found:
        out.line("escalation: none")
    elif found[-1].get("answer") is None:
        out.line("escalation: unanswered")
    else:
        out.line("escalation: %s" % found[-1]["answer"])


def open_pr(checkout, branch, skip_forks=False):
    """The URL of an open PR on the branch, or None when there is none or gh cannot say.

    A PR of a fork can have the same branch name. `skip_forks` skips it. It is
    off by default, because the PR of a run that pushes to a fork is such a PR.
    """
    listed = run(["gh", "pr", "list", "--head", branch, "--state", "open", "--json", "url,isCrossRepository"],
                 cwd=checkout)
    if listed.returncode != 0:
        return None
    try:
        found = json.loads(listed.stdout or "[]")
    except ValueError:
        return None
    urls = [item.get("url") for item in found if isinstance(item, dict) and item.get("url")
            and not (skip_forks and item.get("isCrossRepository"))]
    return urls[0] if urls else None


def charter_wants_draft(rec):
    """True when the charter holds the line `PR: draft`. No charter or any other line is false."""
    try:
        with open(os.path.join(rec, "charter.md"), encoding="utf-8") as f:
            return any(re.match(r"PR:\s*draft\s*$", line.strip(), re.I) for line in f)
    except OSError:
        return False


def base_conflict(out, checkout, remote, branch, pr_base):
    """The `conflict` step of `hand-over`: does the branch merge into its base?

    The base is the deliverable's `pr_base`, else the remote's default branch.
    It is fetched first, so the check reads the base as the PR will. Returns
    True when the branch merges with no conflict, False after a `FAIL conflict`
    line, and None after a `FAIL push` line: a remote that cannot be read is
    the push's failure, and the caller prints its escalation line.
    """
    base = pr_base
    if not base:
        known = git(checkout, "symbolic-ref", "--short", "refs/remotes/%s/HEAD" % remote)
        if known.returncode == 0 and known.stdout.strip().startswith(remote + "/"):
            base = known.stdout.strip()[len(remote) + 1:]
        else:
            read = git(checkout, "ls-remote", "--symref", remote, "HEAD")
            found = re.search(r"^ref: refs/heads/(\S+)\s+HEAD$", read.stdout, re.M)
            if read.returncode != 0:
                out.fail("push", "git ls-remote %s: %s" % (remote, err(read)))
                return None
            if not found:
                out.fail("conflict", "cannot read the default branch of %s: no HEAD" % remote)
                return False
            base = found.group(1)
    target = "%s/%s" % (remote, base)
    fetched = git(checkout, "fetch", "-q", remote, "+refs/heads/%s:refs/remotes/%s" % (base, target))
    if fetched.returncode != 0:
        out.fail("push", "git fetch %s %s: %s" % (remote, base, err(fetched)))
        return None
    merged = git(checkout, "merge-tree", "--write-tree", "--name-only", "--no-messages",
                 "refs/remotes/" + target, branch)
    if merged.returncode == 0:
        out.ok("conflict", "none with " + target)
        return True
    files = [line.strip() for line in merged.stdout.splitlines()[1:] if line.strip()]
    if merged.returncode == 1 and files:
        out.fail("conflict", "%s conflicts with %s in %s; rebase the branch onto %s, then run hand-over again"
                 % (branch, target, ", ".join(sorted(set(files))), target))
    else:
        out.fail("conflict", "git merge-tree %s %s: %s" % (target, branch, err(merged)))
    return False


def cmd_hand_over(argv):
    positional, opts = parse(argv, ("--body", "--title"), ("--local",))
    rec, did = want(positional, 2, "hand-over <record-dir> <deliverable-id> --body <file> --title <t> | --local")
    check_id(did, "deliverable id")
    local = bool(opts.get("--local"))
    if local and ("--body" in opts or "--title" in opts):
        raise Usage("--local takes no --body or --title")
    if not local and not ("--body" in opts and "--title" in opts):
        raise Usage("hand-over needs --body and --title, or --local")
    state = load_state(rec)
    run_state = state.get("run", {})
    dl = find(state.get("deliverables"), did)
    if not dl:
        raise Usage("no deliverable %s in the record" % did)
    checkout = run_state.get("checkout") or run_state.get("repo")
    branch = dl.get("branch")
    out = Out()
    url = dl.get("pr_url")

    # A window session reads handover.md from its first prompt, so the project
    # lead writes it before this call. Without it, nothing is pushed or opened.
    if not local and not os.path.isfile(os.path.join(rec, "handover.md")):
        out.fail("handover", "handover.md is missing in %s: write it, then run hand-over again" % rec)
        return out.finish()

    if dl.get("state") in ("pr-opened", "draft-pr-opened", "work-complete"):
        out.ok("push", "already done")
        out.ok("pr", "already done")
        out.ok("deliver", "already done")
    else:
        if local:
            out.ok("push", "skipped, --local")
            out.ok("pr", "skipped, --local")
        else:
            remotes = git(checkout, "remote").stdout.split()
            remote = "origin" if "origin" in remotes else (remotes[0] if len(remotes) == 1 else None)
            pushed = None
            if not remotes:
                out.fail("push", "no remote")
            elif remote is None:
                out.fail("push", "no origin")
            else:
                # A conflict with the base stops the call before the push and the PR.
                clean = base_conflict(out, checkout, remote, branch, dl.get("pr_base"))
                if clean is False:
                    return out.finish()
                if clean:
                    pushed = git(checkout, "push", "-u", remote, branch)
                    if pushed.returncode != 0:
                        out.fail("push", err(pushed))
            if out.failed:
                escalation_line(out, run_state)
                return out.finish()
            out.ok("push", "%s to %s" % (branch, remote))
            # A rerun after a failed deliver write finds the PR it opened.
            url = open_pr(checkout, branch)
            if url:
                out.ok("pr", "already open " + url)
            else:
                draft = ["--draft"] if charter_wants_draft(rec) else []
                base = ["--base", dl["pr_base"]] if dl.get("pr_base") else []
                created = run(["gh", "pr", "create"] + draft + ["--title", opts["--title"],
                               "--body-file", os.path.abspath(opts["--body"]), "--head", branch] + base,
                              cwd=checkout)
                urls = [line.strip() for line in created.stdout.splitlines() if line.strip().startswith("http")]
                if created.returncode != 0 or not urls:
                    out.fail("pr", err(created))
                    escalation_line(out, run_state)
                    return out.finish()
                url = urls[-1]
                out.ok("pr", url)
            if dl.get("pr_base") and not link(out, rec, run_state, dl, url, checkout):
                return out.finish()
        if local:
            args = ["deliver", did, "work-complete"]
        else:
            args = ["deliver", did, "pr-opened", "--pr-url", url]
        if not record_step(out, rec, args[2], args, step="deliver"):
            return out.finish()

    # The goal record goes delivered when every slice record has handed over.
    # The reconcile reads every slice record under the goal record's lock,
    # after this record's own deliver write.
    found = goal_of(rec, run_state)
    if found:
        done = record(found[0], "slice", "reconcile")
        if done.returncode == 0:
            text = done.stdout.strip()
            out.ok("goal", "delivered, every slice handed over" if text == "delivered" else text)
        else:
            out.fail("goal", err(done))

    orch = run_state.get("orchestrator")
    if orch and url:
        for call in (["item", str(orch.get("item")), "pr", url], ["stage", str(orch.get("item")), "pr"]):
            result = run([sys.executable, ORCH, "--orch", str(orch.get("name"))] + call)
            if result.returncode == 0:
                out.ok("orch", " ".join(call))
            else:
                out.fail("orch", "%s: %s" % (" ".join(call), err(result)))
    elif not orch:
        out.ok("orch", "skipped, no orchestrator")
    else:
        out.ok("orch", "skipped, no PR")

    cleanup(out, rec, did)

    # The step entry is the hand-over's last record write. It comes before the
    # watcher, and only when every step before it passed.
    if not out.failed:
        record_step(out, rec, "step hand-over", step_args("hand-over", "%s %s" % (did, url or "local")))

    # The watcher starts last. Every record write of the hand-over is done by
    # now, so a window session that a first event starts finds a finished record.
    if local:
        out.ok("watch", "skipped, --local")
    elif not url:
        out.ok("watch", "skipped, no PR")
    else:
        result = run([sys.executable, WINDOW_WATCH, "start", os.path.abspath(rec)])
        if result.returncode != 0:
            out.fail("watch", err(result))
        elif result.stdout.strip() == "already running":
            out.ok("watch", "already running")
        else:
            out.ok("watch", "started")
    return out.finish()


def link(out, rec, run_state, dl, url, checkout):
    """Record the PR URL, then link the PR into a stack on GitHub with the PR below.

    The PR below is that of the slice below. On a record that is no slice, it
    is the open PR on the `pr_base` branch.

    The link is required: `gh stack merge` cannot merge a PR outside the
    stack. A failed link leaves the PR open, its URL recorded and the
    deliverable not `pr-opened`, so a rerun retries only the link.
    """
    did = dl.get("id")
    if dl.get("pr_url") != url and not record_step(
            out, rec, "deliverable %s set pr_url" % did, ["deliverable", did, "set", "pr_url", json.dumps(url)]):
        return False
    if goal_of(rec, run_state):
        below = below_of(rec, run_state)
        lower_url = ((below or (None, None, None, None))[2] or {}).get("pr_url")
        missing = "the slice below has no PR"
    else:
        lower_url = open_pr(checkout, dl["pr_base"], skip_forks=True)
        missing = "no open PR on %s, or gh cannot tell" % dl["pr_base"]
    if not lower_url:
        out.fail("link", missing)
        return False
    linked = gh(["stack", "link", lower_url, url], checkout)
    if linked.returncode != 0:
        out.fail("link", "gh stack link %s %s: %s" % (lower_url, url, err(linked)))
        return False
    out.ok("link", "%s on %s" % (url, lower_url))
    return True


def cmd_cleanup(argv):
    positional, _ = parse(argv, (), ())
    rec, did = want(positional, 2, "cleanup <record-dir> <deliverable-id>")
    check_id(did, "deliverable id")
    state = load_state(rec)
    if not find(state.get("deliverables"), did):
        raise Usage("no deliverable %s in the record" % did)
    out = Out()
    entry = step_args("cleanup", did)
    if not cleanup(out, rec, did, then=entry) and not out.failed:
        record_step(out, rec, "step cleanup", entry)
    return out.finish()


def cleanup(out, rec, did, then=None):
    """The spend, listeners, worktree-remove and restore steps. None stops the others.

    `then` is a step entry's crew-record.py arguments. It rides in the restore
    write when that write is due and every step before it passed. Return True
    when the restore write took it.
    """
    state = load_state(rec)
    run_state = state.get("run", {})
    repo = run_state.get("repo")
    checkout = run_state.get("checkout") or repo
    spend_step(out, rec, checkout)
    listeners_step(out)
    worktrees_step(out, rec, repo, did)
    say_up(out, rec, state)
    return restore_step(out, rec, repo, did, then=then)[1]


def spend_step(out, rec, checkout, results=False):
    """`spend.py --write`, with `--results` at the close. Return True when the spend was written.

    With `--results`, an exit 1 after `written to state.json` is a failed
    result read only: its `FAIL results:` lines go under `--- results`, and
    the step passes.
    """
    spent = run([sys.executable, SPEND, rec, checkout, "--write"] + (["--results"] if results else []))
    if spent.returncode == 0:
        out.ok("spend", "written")
        return True
    if results and spent.returncode == 1 and "written to state.json" in (spent.stdout or ""):
        fails = [line for line in spent.stdout.splitlines() if line.startswith("FAIL results:")]
        out.ok("spend", "written; %d result reads failed" % len(fails))
        out.add("results", "\n".join(fails))
        return True
    out.fail("spend", err(spent))
    return False


def listeners_step(out):
    """Print the listening processes. It stops none: no script can tell whose a process is."""
    listening = run(["lsof", "-iTCP", "-sTCP:LISTEN", "-n", "-P"])
    text = listening.stdout.strip()
    if text:
        out.ok("listeners", "%d lines; stop each process this run started" % (len(text.splitlines()) - 1))
    else:
        out.ok("listeners", "none")
    out.add("listeners", text)
    return True


def worktrees_step(out, rec, repo, did):
    """Remove each worktree of worktrees.json. Return True when none failed."""
    ok = True
    wt = load_worktrees(rec)
    if wt is None:
        out.ok("worktree-remove", "no worktrees.json")
    elif not wt:
        out.ok("worktree-remove", "no worktrees left")
    else:
        # IC worktrees branch from the deliverable checkout, so it goes last.
        keys = [k for k in wt if k != did] + ([did] if did in wt else [])
        for key in keys:
            path = wt[key].get("worktree", "")
            removed = git(repo, "worktree", "remove", path)
            if removed.returncode == 0:
                del wt[key]
                save_worktrees(rec, wt)
                out.ok("worktree-remove", path)
            elif not os.path.exists(path) and real(path) not in registered(repo):
                del wt[key]
                save_worktrees(rec, wt)
                out.ok("worktree-remove", "%s: already gone" % path)
            else:
                out.fail("worktree-remove", "%s: %s" % (path, err(removed)))
                ok = False
    return ok


def restore_step(out, rec, repo, did, then=None):
    """Switch the checkout back to `checkout_branch`. Return (passed, took the step entry)."""
    dl = find(load_state(rec).get("deliverables"), did) or {}
    target = dl.get("checkout_branch")
    if not target:
        out.ok("restore", "no checkout_branch")
        return True, False
    if not own_tree(repo):
        out.fail("restore", NOT_OWN_TREE % repo)
        return False, False
    take = bool(then) and not out.failed

    def restore(label, value):
        args = ["deliverable", did, "set", "checkout_restored", value]
        if take:
            args, label = args + ["--then"] + then, label + ", step " + then[1]
        return record_step(out, rec, label, args, step="restore"), take

    current = git(repo, "branch", "--show-current").stdout.strip()
    if current == target:
        if dl.get("checkout_restored") is not True:
            return restore("already done", "true")
        out.ok("restore", "already done")
        return True, False
    dirty = [line for line in git(repo, "status", "--porcelain", "--untracked-files=no").stdout.splitlines() if line]
    if dirty:
        sentence = "dirty tree, %d files modified" % len(dirty)
        return restore("not restored, " + sentence, json.dumps(sentence))
    switched = git(repo, "switch", target)
    if switched.returncode != 0:
        sentence = "switch to %s failed: %s" % (target, err(switched))
        written = record(rec, "deliverable", did, "set", "checkout_restored", json.dumps(sentence))
        if written.returncode != 0:
            sentence += "; checkout_restored was not recorded: %s" % err(written)
        out.fail("restore", sentence)
        return False, False
    return restore("switched to %s" % target, "true")


# --- slices and restack -----------------------------------------------------

SLICE_COPIES = ("charter.md", "scout.md", "spec.md", "split.md", "decisions.md")


def copy_slice_file(src, dst, extra=None):
    """Copy one plan file into a slice record by a temporary file and one rename."""
    slice_copy = "%s.%d.tmp" % (dst, os.getpid())
    shutil.copyfile(src, slice_copy)
    if extra:
        with open(slice_copy, "a", encoding="utf-8") as slice_file:
            slice_file.write(extra)
    os.replace(slice_copy, dst)


def cmd_slices(argv):
    positional, _ = parse(argv, (), ())
    (gdir,) = want(positional, 1, "slices <goal-record-dir>")
    gdir = os.path.abspath(gdir)
    gstate = load_state(gdir)
    grun = gstate.get("run", {})
    slices = grun.get("slices")
    if not isinstance(slices, list) or not slices:
        raise Usage("the record %s has no run.slices: it is not a goal record with slices" % gdir)
    slug = gstate.get("goal_slug")
    parent = os.path.dirname(gdir)
    # run.goal is a directory name: the readers join it to the record root. It can differ from the slug.
    name = os.path.basename(gdir)
    orch = grun.get("orchestrator")
    base = grun.get("worktree_base")
    out = Out()
    for entry in slices:
        sid, sdir = entry.get("id"), os.path.join(parent, entry.get("record") or "")
        check_id(entry.get("record"), "slice record")
        state_path = os.path.join(sdir, "state.json")
        if os.path.isfile(state_path):
            have = load_state(sdir).get("run", {})
            # An older slice record holds the slug.
            if have.get("goal") not in (name, slug) or have.get("slice") != sid:
                out.fail("exists", "%s holds another record" % sdir)
                continue
            # A slice already made: the slice below it can have changed (a slice added below it).
            dl = one_deliverable(load_state(sdir))
            lower = find(slices, entry.get("stacks_on")) if entry.get("stacks_on") else None
            want_base = None
            if lower:
                _, lstate = slice_record(gdir, lower)
                want_base = (one_deliverable(lstate) or {}).get("branch") or "crew/%s/%s" % (
                    lower.get("record"), (lower.get("package") or {}).get("deliverable"))
            if dl and dl.get("pr_url") and dl.get("pr_base") is None and want_base:
                # The PR below can have merged: restack then wrote pr_base null, and the PR is on the trunk.
                lower_url = (one_deliverable(lstate) or {}).get("pr_url")
                viewed = gh(["pr", "view", lower_url, "--json", "state"], have.get("repo")) if lower_url else None
                try:
                    merged_below = bool(viewed) and viewed.returncode == 0 and json.loads(viewed.stdout).get("state") == "MERGED"
                except ValueError:
                    merged_below = False
                if merged_below:
                    out.ok("stacks", "%s is on the trunk: the PR below merged" % sid)
                    out.ok("slice", "%s: already done" % sid)
                    continue
            if dl and dl.get("pr_base") != want_base:
                repo = have.get("repo")
                ahead = git(repo, "rev-list", "--count", "%s..%s" % (dl.get("base"), dl.get("branch")))
                if dl.get("pr_url") or ahead.returncode != 0 or ahead.stdout.strip() != "0":
                    out.fail("stacks", "%s has a PR or commits, and cannot move onto %s"
                             % (sid, entry.get("stacks_on") or "the default branch"))
                    continue
                out.ok("stacks", "%s waits for %s" % (sid, entry.get("stacks_on")))
            out.ok("slice", "%s: already done" % sid)
            continue
        os.makedirs(sdir, exist_ok=True)
        for copy in SLICE_COPIES:
            src, dst = os.path.join(gdir, copy), os.path.join(sdir, copy)
            if os.path.exists(dst):
                continue
            if not os.path.isfile(src):
                out.ok("copy", "%s absent in the goal record" % copy)
                continue
            extra = "\nSlice: %s of the goal record %s.\n" % (sid, name) if copy == "charter.md" else None
            copy_slice_file(src, dst, extra)
        sess = session_id(grun) or "none"
        args = ["init", "%s (slice %s)" % (gstate.get("goal") or slug, sid), entry["record"], sess]
        if grun.get("path"):
            args += ["--path", grun["path"]]
        sets = [("goal", name), ("slice", sid)]
        for key in ("repo", "standing_instructions", "principal"):
            if key in grun:
                sets.append((key, grun[key]))
        if orch:
            # The goal session ends after its report: its id must not mark this record interrupted.
            sets.append(("session_ids", []))
            sets.append(("orchestrator", dict(orch, item="%s-%s" % (orch.get("item"), sid))))
        if base and os.path.realpath(base) != os.path.realpath(gdir):
            # Two slices never share <base>/worktrees/<deliverable-id>.
            sets.append(("worktree_base", os.path.join(os.path.dirname(base), entry["record"])))
        for key, value in sets:
            args += ["--then", "run", "set", key, json.dumps(value)]
        args += ["--then", "package", "add", json.dumps(entry.get("package")),
                 "--then", "step", "plan", "--detail", "simple"]
        if record_step(out, sdir, "slice %s" % sid, args, step="record"):
            out.ok("slice", "%s %s" % (sid, sdir))
    if not out.failed:
        if any(x.get("step") == "slices" for x in grun.get("steps") or []):
            out.ok("record", "step slices: already done")
        else:
            record_step(out, gdir, "step slices", step_args("slices", "%d slice records" % len(slices)))
    return out.finish()


# The fixed trigger text of a restack conflict's escalation.
RESTACK_TRIGGER = "restack conflict"
# A line that a conflict marker can start, with a trailing \r removed.
MARKER = re.compile(rb"^(<{7}( |$)|>{7}( |$)|={7}$|\|{7}( |$))")
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def git_bytes(where, *args, data=None):
    """One git call with bytes in and out."""
    try:
        return subprocess.run(["git", "-C", where] + list(args), input=data, capture_output=True)
    except OSError as exc:
        return subprocess.CompletedProcess(args, 127, b"", str(exc).encode())


def safe_text(text):
    """Text that the record and GitHub can take: a byte that was not UTF-8 becomes an escape such as `\\udce9`."""
    return text.encode("utf-8", "backslashreplace").decode("utf-8")


def split_lines(blob):
    """The lines of a blob, each with its `\\n`. A last line with no `\\n` is a line too, as git counts it."""
    parts = blob.split(b"\n")
    return [p + b"\n" for p in parts[:-1]] + ([parts[-1]] if parts[-1] else [])


def has_marker(blob):
    return any(MARKER.match(line.rstrip(b"\n").rstrip(b"\r")) for line in split_lines(blob))


def hunks(checkout, base_sha, side_sha, side):
    """The changed regions from the base blob to a side blob, by git's own diff.

    Each region is (i1, i2, c, lines): base lines [i1, i2) become `lines`, an
    insertion at i1 when i1 == i2. `c` is git's first line number of the
    region in the side. Only the hunk headers are read: the lines come from
    the side blob. Return None when the diff fails.
    """
    # Bytes: the diff holds file content, which can be any encoding.
    diff = git_bytes(checkout, "diff", "--no-ext-diff", "--no-textconv", "--no-color", "-U0",
                     "--diff-algorithm=myers", base_sha, side_sha)
    if diff.returncode != 0:
        return None
    lines = split_lines(side)
    found = []
    for raw in diff.stdout.split(b"\n"):
        if not raw.startswith(b"@@ "):
            continue
        m = HUNK.match(raw.decode("ascii", "replace"))
        if not m:
            continue
        a, b = int(m.group(1)), int(m.group(2) or "1")
        c, d = int(m.group(3)), int(m.group(4) or "1")
        i1 = a - 1 if b else a
        found.append((i1, i1 + b, c, tuple(lines[c - 1:c - 1 + d] if d else ())))
    return found


def unsafe(one, other):
    """True when two regions of the two sides are outside the safe class.

    Safe: the two touch different base lines, and do not insert at one base
    position. A region that changes its line count inserts at its edges, so an
    insertion of the other side at such an edge is not safe. Equal text is not
    an exception: the order or the count is still a choice.
    """
    one_ins, other_ins = one[0] == one[1], other[0] == other[1]
    if one_ins and other_ins:
        return one[0] == other[0]
    if one_ins or other_ins:
        ins, rep = (one, other) if one_ins else (other, one)
        x = ins[0]
        if rep[0] < x < rep[1]:
            return True
        return x in (rep[0], rep[1]) and len(rep[3]) != rep[1] - rep[0]
    return one[0] < other[1] and other[0] < one[1]


def clash(ours, theirs):
    """The regions of `theirs` that are outside the safe class against a region of `ours`."""
    return [t for t in theirs if any(unsafe(o, t) for o in ours)]


def merge_regions(base, ours, theirs):
    """Both sides' regions on the base lines, or None when two regions overlap."""
    merged, pos = [], 0
    for region in sorted(ours + theirs, key=lambda r: (r[0], r[1])):
        if region[0] < pos:
            return None
        merged.extend(base[pos:region[0]])
        merged.extend(region[3])
        pos = region[1]
    merged.extend(base[pos:])
    return b"".join(merged)


def line_range(region):
    """The lines of a region in its side, 1-based."""
    c, n = region[2], len(region[3])
    if n == 0:
        return "after line %d" % c
    return "line %d" % c if n == 1 else "lines %d-%d" % (c, c + n - 1)


def classify_conflict(checkout, path):
    """Resolve one conflicted file of a stopped rebase, in memory.

    Return {file, why, merged, mode, n}. `why` is None when every hunk is in
    the safe class, and `merged` then holds the bytes with both sides' changes.
    """
    result = {"file": path, "why": None, "merged": None, "mode": None, "n": 0}
    stages = {}
    listed = git(checkout, "ls-files", "-u", "-z", "--", path).stdout
    for entry in listed.split("\0"):
        if not entry:
            continue
        meta = entry.partition("\t")[0].split()
        if len(meta) == 3:
            stages.setdefault(meta[2], []).append((meta[0], meta[1]))
    if "1" not in stages:
        result["why"] = "added on both sides"
    elif "2" not in stages or "3" not in stages:
        result["why"] = "deleted on one side"
    elif any(len(v) != 1 for v in stages.values()) or len(stages) != 3:
        result["why"] = "a rename"
    if result["why"]:
        return result
    modes = set(stages[s][0][0] for s in "123")
    if len(modes) != 1 or not modes <= {"100644", "100755"}:
        result["why"] = "a mode or type change"
        return result
    for stage, rev in (("1", "REBASE_HEAD^"), ("2", "HEAD"), ("3", "REBASE_HEAD")):
        at = git(checkout, "rev-parse", "--verify", "--quiet", "%s:%s" % (rev, path)).stdout.strip()
        if at != stages[stage][0][1]:
            result["why"] = "a rename"
            return result
    blobs = {}
    for stage in "123":
        got = git_bytes(checkout, "cat-file", "blob", stages[stage][0][1])
        if got.returncode != 0:
            result["why"] = "a blob git cannot read"
            return result
        blobs[stage] = got.stdout
    if any(b"\0" in blob for blob in blobs.values()):
        result["why"] = "binary"
        return result
    if any(has_marker(blob) for blob in blobs.values()):
        result["why"] = "a marker-shaped line"
        return result
    ours = hunks(checkout, stages["1"][0][1], stages["2"][0][1], blobs["2"])
    theirs = hunks(checkout, stages["1"][0][1], stages["3"][0][1], blobs["3"])
    if ours is None or theirs is None:
        result["why"] = "git diff failed"
        return result
    bad = clash(ours, theirs)
    merged = None if bad else merge_regions(split_lines(blobs["1"]), ours, theirs)
    if bad or merged is None:
        result["why"] = ", ".join(line_range(r) for r in bad) or "overlapping hunks"
        return result
    result.update(merged=merged, mode=modes.pop(), n=len(ours) + len(theirs))
    return result


def rebase_open(checkout):
    """(the branch ref of the open rebase, the commit it stopped on), or None."""
    where = git(checkout, "rev-parse", "--git-path", "rebase-merge").stdout.strip()
    path = os.path.join(checkout, where)
    if not os.path.isdir(path):
        return None
    try:
        with open(os.path.join(path, "head-name"), encoding="utf-8", errors="surrogateescape") as handle:
            name = handle.read().strip()
    except OSError:
        return None
    return name, git(checkout, "rev-parse", "--verify", "--quiet", "REBASE_HEAD").stdout.strip()


def resolve_rebase(out, rec, checkout, branch):
    """Resolve each stop of the rebase that failed, while every hunk is in the safe class.

    `run.window.restack` already holds the heads the restack started from.
    Return (resolved, None) when the rebase
    completed, with resolved = {file: hunks}, or (resolved, report) with
    report = {why, files} when the restack takes the report.
    """
    resolved, last = {}, None
    while True:
        stopped = rebase_open(checkout)
        if not stopped:
            return resolved, {"why": "the rebase stopped with no open rebase", "files": []}
        name, commit = stopped
        if name != "refs/heads/" + branch:
            return resolved, {"why": "the rebase stopped on %s, a branch below this slice"
                              % name.replace("refs/heads/", ""), "files": []}
        if not commit or commit == last:
            return resolved, {"why": "the rebase stopped twice on one commit", "files": []}
        last = commit
        files = [f for f in git(checkout, "diff", "--name-only", "--diff-filter=U", "-z").stdout.split("\0") if f]
        if not files:
            return resolved, {"why": "the rebase stopped on commit %s with no conflicted file" % commit[:12],
                              "files": []}
        results = [classify_conflict(checkout, f) for f in files]
        if any(r["why"] for r in results):
            return resolved, {"why": "a conflict in commit %s of this slice that is outside the safe class"
                              % commit[:12],
                              "files": ["%s: %s" % (r["file"], r["why"] or "every hunk is in the safe class")
                                        for r in results]}
        for r in results:
            resolved[r["file"]] = resolved.get(r["file"], 0) + r["n"]
        if not record_step(out, rec, "run set window.restack.resolved",
                           ["run", "set", "window.restack.resolved",
                            json.dumps({safe_text(k): v for k, v in resolved.items()})]):
            return resolved, {"why": "the record write before the resolution failed", "files": []}
        for r in results:
            blob = git_bytes(checkout, "hash-object", "-w", "--stdin", data=r["merged"])
            sha = blob.stdout.decode().strip()
            if blob.returncode != 0 or git(checkout, "update-index", "--cacheinfo",
                                           "%s,%s,%s" % (r["mode"], sha, r["file"])).returncode != 0 \
                    or git(checkout, "checkout-index", "-f", "--", r["file"]).returncode != 0:
                return resolved, {"why": "git could not stage the resolution of %s" % r["file"], "files": []}
        if gh(["stack", "rebase", "--continue"], checkout, env={"GIT_EDITOR": "true"}).returncode == 0:
            return resolved, None


def then_args(writes):
    """Join a flat list of `run set <path> <json>` triples with `--then`."""
    args = []
    for i in range(0, len(writes), 4):
        args += (["--then"] if args else []) + writes[i:i + 4]
    return args


def scout_commands(rec, run_state):
    """(the CI check that runs the suite or None, the commands) of the first scout.md that names a suite.

    It names one with a `Suite:` command or a `CI suite:` check. With no such
    file the answer is (None, []). The slice record's scout.md comes first,
    then the goal record's. The `Gate:` commands come from the same file.
    """
    paths = [os.path.join(rec, "scout.md")]
    found = goal_of(rec, run_state)
    if found:
        paths.append(os.path.join(found[0], "scout.md"))
    for path in paths:
        try:
            with open(path, encoding="utf-8", errors="replace") as handle:
                text = handle.read()
        except OSError:
            continue
        ci_suite, cmds = None, []
        for line in text.splitlines():
            m = re.match(r"^(CI suite|Suite|Gate):\s*(.*)$", line.strip())
            if not m:
                continue
            value = m.group(2).strip().strip("`").strip()
            if not value or value.lower().startswith("none"):
                continue
            if m.group(1) == "CI suite":
                ci_suite = value
            else:
                cmds.append((m.group(1).lower(), value))
        if ci_suite or any(kind == "suite" for kind, _ in cmds):
            return ci_suite, cmds
    return None, []


def restack_checks(out, rec, run_state, checkout, head, files):
    """The checks of a resolved rebase before its push. Return None on a pass, or (why, output).

    When `CI suite:` names a check, only the gates run, and CI runs the suite on
    the push. Else a pass needs a suite that ran: with no `Suite:` command, the
    check fails.
    """
    for path in sorted(files):
        blob = git_bytes(checkout, "cat-file", "blob", "%s:%s" % (head, path))
        if blob.returncode != 0:
            out.fail("verify", "%s cannot be read at %s" % (path, head[:12]))
            return "%s cannot be read after the resolution" % path, ""
        if has_marker(blob.stdout):
            out.fail("verify", "a conflict marker line in %s" % path)
            return "%s holds a conflict marker line after the resolution" % path, ""
    ci_suite, cmds = scout_commands(rec, run_state)
    if ci_suite:
        cmds = [(kind, cmd) for kind, cmd in cmds if kind == "gate"]
    elif not cmds:
        out.fail("verify", "no Suite command in the scout.md of the slice record or the goal record")
        return ("no Suite command in the scout.md of the slice record or the goal record, so no suite can "
                "check the resolution of %s" % ", ".join(sorted(files))), ""
    for kind, cmd in cmds:
        code, output, stopped = shell(cmd, checkout, 0)
        if code != 0:
            out.fail("verify", "%s %s: %s" % (kind, cmd, exit_detail(code, stopped)))
            out.add("verify", tail(output))
            return "the %s `%s` %s after the resolution of %s" % (
                kind, cmd, "did not finish (%s)" % stopped if stopped else "failed", ", ".join(sorted(files))), output
        out.ok("verify", "%s %s" % (kind, cmd))
    if ci_suite:
        out.ok("verify", "CI runs the suite (%s)" % ci_suite)
    return None


def put_back(checkout, branch, head, lower):
    """Put this branch and the branches below back after a rebase that completed. Return True when all are back."""
    git(checkout, "reset", "-q", "--keep", head)
    for name, sha in (lower or {}).items():
        if git(checkout, "rev-parse", name).stdout.strip() != sha:
            git(checkout, "branch", "-f", name, sha)
    return (git(checkout, "rev-parse", branch).stdout.strip() == head
            and all(git(checkout, "rev-parse", n).stdout.strip() == s for n, s in (lower or {}).items()))


def remote_head(checkout, remote, branch):
    """(the head of the branch on the remote itself, or None when the remote has no such branch, error text or None).

    A remote-tracking ref can be stale, so the remote is asked.
    """
    ref = "refs/heads/" + branch
    listed = git(checkout, "ls-remote", remote, ref)
    if listed.returncode != 0:
        return None, err(listed)
    for line in listed.stdout.splitlines():
        sha, _, name = line.partition("\t")
        if name.strip() == ref:
            return sha.strip(), None
    return None, None


def close_reports(run_state, head):
    """(the --then writes that close every open report after a pass, the text of the record line).

    Each `restack conflict` escalation with no answer gets one, and `run_state`
    goes from `blocked` back to `delivered` when no other escalation is open.
    """
    escs = run_state.get("escalations") or []
    shut = [i for i, e in enumerate(escs)
            if isinstance(e, dict) and e.get("trigger") == RESTACK_TRIGGER and e.get("answer") is None]
    if not shut:
        return [], ""
    args = []
    for i in shut:
        args += ["--then", "escalation", "answer", str(i), "resolved by a restack rerun at %s" % head[:12]]
    label = ", answered escalation %s" % ", ".join(str(i) for i in shut)
    others = [e for i, e in enumerate(escs) if i not in shut and isinstance(e, dict) and e.get("answer") is None]
    if run_state.get("run_state") == "blocked" and not others:
        args += ["--then", "run", "set", "run_state", json.dumps("delivered")]
        label += ", run_state delivered"
    return args, label


def open_report(run_state, key):
    """The report of this conflict when its escalation has no answer yet, else None."""
    report = ((run_state.get("window") or {}).get("restack") or {}).get("report")
    escs = run_state.get("escalations") or []
    if not isinstance(report, dict) or report.get("key") != key:
        return None
    index = report.get("escalation")
    if not isinstance(index, int) or not 0 <= index < len(escs):
        return None
    entry = escs[index]
    return report if entry.get("trigger") == RESTACK_TRIGGER and entry.get("answer") is None else None


def restack_report(out, rec, ctx, why, files, output=None):
    """End (b): the escalation, run_state blocked and the step entry in one call, then the comment and the ask."""
    did, branch, target = ctx["did"], ctx["branch"], ctx["target"]
    lines = "; ".join(files)
    question = ("Restack of %s onto %s stopped: %s.%s The PR stays on its old base, and nothing is pushed. "
                "Answers: resolve it by hand and push the branch, or tell the window session how to resolve it."
                % (branch, target, why, (" " + lines + ".") if lines else ""))
    if output:
        question += " Output: " + " / ".join(output.strip().splitlines()[-10:])
    question = safe_text(question)
    key = hashlib.sha256(json.dumps([did, branch, ctx["from"], target, ctx["target_head"], why, files])
                         .encode()).hexdigest()
    state = load_state(rec)
    run_state = state.get("run", {})
    report = open_report(run_state, key)
    if report:
        out.ok("record", "escalation %d: already open" % report["escalation"])
        record_step(out, rec, "step restack", step_args("restack", "%s conflict" % did)
                    + ["--then", "run", "set", "window.restack", json.dumps({"from": None, "report": report})])
    else:
        index = len(run_state.get("escalations") or [])
        report = {"key": key, "escalation": index, "comment": None, "ask": None}
        restack = {"from": None, "report": report}
        result = record(rec, "escalation", "add", RESTACK_TRIGGER, question,
                        "--then", "run", "set", "run_state", json.dumps("blocked"),
                        "--then", "run", "set", "window.restack", json.dumps(restack),
                        "--then", *step_args("restack", "%s conflict" % did))
        if result.returncode != 0:
            out.fail("record", "escalation add %s: %s" % (RESTACK_TRIGGER, err(result)))
            return
        printed = (result.stdout.splitlines() or [""])[0].strip()
        if printed != str(index) and printed.isdigit():
            report["escalation"] = int(printed)
            record_step(out, rec, "run set window.restack.report.escalation",
                        ["run", "set", "window.restack.report.escalation", printed])
        out.ok("record", "escalation %d %s, run_state blocked, step restack" % (report["escalation"], RESTACK_TRIGGER))
    url = ctx["dl"].get("pr_url")
    if report.get("comment"):
        out.ok("comment", "%s: already posted" % report["comment"])
    elif not url:
        out.ok("comment", "skipped, no PR")
    else:
        body = ("crew-step.py restack: the rebase of this PR onto `%s` stopped: %s.%s This PR stays on its old "
                "base, and nothing is pushed. The principal is asked to resolve it."
                % (target, why, (" " + lines + ".") if lines else ""))
        posted = gh(["pr", "comment", url, "--body", safe_text(body)], ctx["checkout"])
        if posted.returncode != 0:
            out.fail("comment", "gh pr comment %s: %s" % (url, err(posted)))
        else:
            link = (posted.stdout.strip().splitlines() or [url])[-1].strip()
            record_step(out, rec, "run set window.restack.report.comment",
                        ["run", "set", "window.restack.report.comment", json.dumps(link)])
            out.ok("comment", link)
    orch = run_state.get("orchestrator")
    if not isinstance(orch, dict) or not orch.get("name"):
        out.ok("ask", "skipped, no orchestrator")
    elif report.get("ask"):
        out.ok("ask", "%s: already asked" % report["ask"])
    else:
        asked = run([sys.executable, ORCH, "--orch", str(orch.get("name")), "ask", str(orch.get("item")), question])
        if asked.returncode != 0:
            out.fail("ask", "crew-orch.py ask %s: %s" % (orch.get("item"), err(asked)))
        else:
            qid = (asked.stdout.strip().splitlines() or [""])[-1].strip() or "asked"
            record_step(out, rec, "run set window.restack.report.ask",
                        ["run", "set", "window.restack.report.ask", json.dumps(qid)])
            out.ok("ask", qid)


def cmd_restack(argv):
    positional, _ = parse(argv, (), ())
    rec, did = want(positional, 2, "restack <record-dir> <deliverable-id>")
    check_id(did, "deliverable id")
    state = load_state(rec)
    run_state = state.get("run", {})
    dl = find(state.get("deliverables"), did)
    if not dl:
        raise Usage("no deliverable %s in the record" % did)
    below = below_of(rec, run_state)
    if not below:
        raise Usage("the record %s is no slice that stacks on another slice" % rec)
    lower_id, ldir, lower_dl, _ = below
    if not dl.get("pr_base") and not lower_dl:
        raise Usage("the deliverable %s has no pr_base and the slice below has no deliverable" % did)
    checkout = run_state.get("checkout") or run_state.get("repo")
    branch = dl.get("branch")
    out = Out()

    if not own_tree(checkout):
        out.fail("work-tree", NOT_OWN_TREE % checkout)
        return out.finish()
    current = git(checkout, "branch", "--show-current").stdout.strip()
    if current != branch:
        out.fail("branch", "%s is not checked out in %s: get the branch back first" % (branch, checkout))
        return out.finish()
    if [x for x in git(checkout, "status", "--porcelain", "--untracked-files=no").stdout.splitlines() if x]:
        out.fail("branch", "dirty tree in %s" % checkout)
        return out.finish()
    out.ok("branch", "%s in %s" % (branch, checkout))

    lower_branch = (lower_dl or {}).get("branch") or dl.get("pr_base")
    remote = remote_of(checkout)
    trunk = trunk_of(checkout, remote)
    if not remote or not trunk:
        out.fail("below", "no remote, or no %s/HEAD names the trunk" % (remote or "remote"))
        return out.finish()
    merged = False
    if (lower_dl or {}).get("pr_url"):
        viewed = gh(["pr", "view", lower_dl["pr_url"], "--json", "state"], checkout)
        if viewed.returncode != 0:
            out.fail("below", "gh pr view %s: %s" % (lower_dl["pr_url"], err(viewed)))
            return out.finish()
        try:
            merged = json.loads(viewed.stdout).get("state") == "MERGED"
        except ValueError:
            out.fail("below", "gh pr view %s printed no JSON" % lower_dl["pr_url"])
            return out.finish()
    if merged and dl.get("pr_base") is None and not branch_exists(checkout, lower_branch):
        # An earlier restack put this branch on the trunk, and the merge deleted the lower branch.
        out.ok("below", "%s merged and gone: already done" % lower_branch)
        return out.finish()
    target = trunk if merged else lower_branch
    out.ok("below", "%s merged, onto %s" % (lower_branch, trunk) if merged else "%s, slice %s" % (lower_branch, lower_id))
    if not register_stack(out, checkout, lower_branch, branch, below[3]):
        return out.finish()

    remote_now, failed = remote_head(checkout, remote, branch)
    if failed:
        out.fail("remote", "git ls-remote %s %s: %s" % (remote, branch, failed))
        return out.finish()
    if remote_now:
        git(checkout, "fetch", "-q", remote, branch)
    old_head = git(checkout, "rev-parse", branch).stdout.strip()
    old_lower = git(checkout, "rev-parse", lower_branch).stdout.strip()
    held = stack_branches(checkout) or []
    lower_heads = {b: git(checkout, "rev-parse", b).stdout.strip()
                   for b in (held[:held.index(branch)] if branch in held else [lower_branch])
                   if branch_exists(checkout, b)}
    window = run_state.get("window") or {}
    own = window.get("own") if isinstance(window.get("own"), dict) else {}
    pushes = own.get("pushes") if isinstance(own.get("pushes"), list) else []
    # A restack that a kill stopped before its push: its record holds the heads it started from.
    pending = window.get("restack")
    pending = pending if isinstance(pending, dict) and pending.get("from") and pending["from"] != old_head else None
    # A missing remote branch is None everywhere: in the record, in a compare and in the lease.
    remote_old = (pending.get("remote") or None) if pending else remote_now
    ctx = {"did": did, "branch": branch, "target": target, "checkout": checkout, "dl": dl,
           "from": pending["from"] if pending else old_head,
           "target_head": git(checkout, "rev-parse", target).stdout.strip()}
    # A remote head that is not on this branch, that this run did not push, and that is not the
    # remote head a pending restack started from, is a push of a person. It stays.
    if (remote_now and remote_now not in pushes and not (pending and remote_now == remote_old)
            and git(checkout, "merge-base", "--is-ancestor", remote_now, old_head).returncode != 0):
        back = put_back(checkout, branch, pending["from"], pending.get("lower")) if pending else True
        out.fail("restack", "conflict, %s onto %s; the remote branch holds a push that this run did not make, "
                 "so nothing is pushed%s" % (branch, target, "" if back else ", and the branches need a person"))
        restack_report(out, rec, ctx, "the remote branch %s moved to %s, a push that this run did not make; it "
                       "stays, and nothing is pushed over it%s"
                       % (branch, remote_now[:12], "" if back else "; the branches were not put back and need a person"),
                       [])
        return out.finish()
    if not pending:
        # Before every rebase: the heads it starts from, so a rerun after a kill finds them.
        start = ["run", "set", "window.restack.from", json.dumps(old_head),
                 "run", "set", "window.restack.lower", json.dumps(lower_heads),
                 "run", "set", "window.restack.remote", json.dumps(remote_now),
                 "run", "set", "window.restack.target", json.dumps(target),
                 "run", "set", "window.restack.resolved", "null",
                 "run", "set", "window.restack.verified", "null",
                 "run", "set", "window.restack.comment", "null"]
        if not record_step(out, rec, "run set window.restack from, lower, remote and target", then_args(start)):
            return out.finish()

    # Only this slice and the layers below it: never a branch above this one.
    rebase = ["stack", "rebase", "--downstack"] + ([] if merged else ["--no-trunk"])
    rebased = gh(rebase, checkout)
    resolved = {}
    if rebased.returncode != 0:
        resolved, report = resolve_rebase(out, rec, checkout, branch)
        if report is not None:
            aborted = gh(["stack", "rebase", "--abort"], checkout)
            heads = (git(checkout, "rev-parse", branch).stdout.strip(), git(checkout, "rev-parse", lower_branch).stdout.strip())
            open_rebase = any(os.path.exists(os.path.join(checkout, git(checkout, "rev-parse", "--git-path", d)
                                                          .stdout.strip())) for d in ("rebase-merge", "rebase-apply"))
            if aborted.returncode != 0 or heads != (old_head, old_lower) or open_rebase:
                out.fail("restack", "conflict, %s onto %s, and the abort did not restore every branch: %s"
                         % (branch, target, err(aborted) if aborted.returncode != 0 else "check the heads"))
                report["why"] += "; the abort did not restore every branch, and the branches need a person"
            else:
                out.fail("restack", "conflict, %s onto %s; the rebase is aborted and every branch is as it was"
                         % (branch, target))
            out.add("rebase", (rebased.stdout or "") + (rebased.stderr or ""))
            restack_report(out, rec, ctx, report["why"], report["files"])
            return out.finish()
        for path in sorted(resolved):
            out.ok("resolve", "%s (%d hunks)" % (path, resolved[path]))
    new_head = git(checkout, "rev-parse", branch).stdout.strip()
    out.ok("rebase", "already on %s" % target if new_head == old_head else "%s onto %s, %s" % (branch, target, new_head[:12]))

    if pending and not resolved:
        resolved = pending.get("resolved") or {}
    restack = (load_state(rec).get("run", {}).get("window") or {}).get("restack") or {}
    verified = restack.get("verified") if restack.get("from") else None
    if resolved and verified != new_head:
        failed = restack_checks(out, rec, run_state, checkout, new_head, resolved)
        if failed:
            back = put_back(checkout, branch, ctx["from"], restack.get("lower") or lower_heads)
            out.fail("restack", "conflict, %s onto %s; the resolution failed its check, and %s"
                     % (branch, target, "every branch is as it was" if back else "the branches need a person"))
            restack_report(out, rec, ctx, failed[0] + ("" if back else "; the branches were not put back and need a person"),
                           ["%s: resolved" % p for p in sorted(resolved)], failed[1])
            return out.finish()

    if new_head == remote_now:
        out.ok("push", "already done")
    else:
        verify_write = ["--then", "run", "set", "window.restack.verified", json.dumps(new_head)] if resolved else []
        if new_head in pushes:
            out.ok("record", "run.window.own.pushes holds %s: already done" % new_head[:12])
            if verify_write and not record_step(out, rec, "run set window.restack.verified", verify_write[1:]):
                return out.finish()
        elif isinstance(window.get("own"), dict):
            if not record_step(out, rec, "run append window.own.pushes",
                               ["run", "append", "window.own.pushes", json.dumps(new_head)] + verify_write):
                return out.finish()
        elif not record_step(out, rec, "run set window.own.pushes",
                             ["run", "set", "window.own.pushes", json.dumps([new_head])] + verify_write):
            return out.finish()
        # The lease is the remote head read before the first rebase, also on a rerun.
        # An empty expected value: the remote branch must not exist yet.
        pushed = git(checkout, "push", "-q", "--force-with-lease=%s:%s" % (branch, remote_old or ""), remote, branch)
        if pushed.returncode != 0:
            out.fail("push", err(pushed))
            return out.finish()
        out.ok("push", "%s to %s" % (branch, remote))

    if merged:
        url = dl.get("pr_url")
        if url:
            viewed = gh(["pr", "view", url, "--json", "baseRefName"], checkout)
            try:
                now_base = json.loads(viewed.stdout).get("baseRefName") if viewed.returncode == 0 else None
            except ValueError:
                now_base = None
            if now_base != trunk:
                edited = gh(["pr", "edit", url, "--base", trunk], checkout)
                if edited.returncode != 0:
                    out.fail("base", "gh pr edit %s --base %s: %s" % (url, trunk, err(edited)))
                    return out.finish()
            out.ok("base", "%s on %s" % (url, trunk))
        if dl.get("pr_base") is not None and not record_step(
                out, rec, "deliverable %s set pr_base null" % did, ["deliverable", did, "set", "pr_base", "null"]):
            return out.finish()

    if resolved:
        restack_comment(out, rec, dl, checkout, target, new_head, resolved)
    say_up(out, rec, load_state(rec))
    if not out.failed:
        detail = "%s %s onto %s" % (did, new_head[:12], target)
        if resolved:
            detail += ", resolved " + ", ".join(sorted(resolved))
        args = step_args("restack", safe_text(detail))
        now = load_state(rec).get("run", {})
        if (now.get("window") or {}).get("restack") is not None:
            args += ["--then", "run", "set", "window.restack", "null"]
        closed, label = close_reports(now, new_head)
        record_step(out, rec, "step restack" + label, args + closed)
    return out.finish()


def restack_comment(out, rec, dl, checkout, target, head, resolved):
    """End (a): one comment on this slice's PR that names the files the resolution edited."""
    restack = (load_state(rec).get("run", {}).get("window") or {}).get("restack") or {}
    url = dl.get("pr_url")
    if restack.get("comment"):
        out.ok("comment", "%s: already posted" % restack["comment"])
        return
    if not url:
        out.ok("comment", "skipped, no PR")
        return
    files = ", ".join("`%s`" % p for p in sorted(resolved))
    body = ("crew-step.py restack rebased this PR onto `%s` at %s. The rebase hit a conflict in %s, and the script "
            "resolved it with no model: every hunk was in the safe class, so the change of the PR below and the "
            "change of this PR are both kept. Check %s." % (target, head[:12], files, files))
    posted = gh(["pr", "comment", url, "--body", safe_text(body)], checkout)
    if posted.returncode != 0:
        out.fail("comment", "gh pr comment %s: %s" % (url, err(posted)))
        return
    link = (posted.stdout.strip().splitlines() or [url])[-1].strip()
    record_step(out, rec, "run set window.restack.comment", ["run", "set", "window.restack.comment", json.dumps(link)])
    out.ok("comment", link)


# --- park and unpark --------------------------------------------------------

def utc_now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def record_root():
    """The record root, by the rule of crew-orch.py's record_root()."""
    env = os.environ.get("CREW_RECORD_ROOT")
    return os.path.expanduser(env) if env else os.path.join(os.path.expanduser("~"), ".claude", "crew")


def orch_launch(run_state):
    """The orchestrator item's `launch`, read only. Return (launch, None) or (None, why)."""
    orch = run_state.get("orchestrator")
    if not isinstance(orch, dict) or not orch.get("name"):
        return None, "no orchestrator: a park needs run.orchestrator"
    path = os.path.join(record_root(), "orchestrators", str(orch.get("name")), "orchestrator.json")
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as exc:
        return None, "the orchestrator record %s cannot be read: %s" % (path, exc)
    item = (data.get("items") or {}).get(str(orch.get("item")))
    launch = (item or {}).get("launch") or {}
    if not launch:
        return None, "the orchestrator item %s has no launch" % orch.get("item")
    return launch, None


def launch_identity(run_state):
    """The launch values of the session that parks, or a refusal.

    Return (identity, None) or (None, why). The identity holds name, handle,
    terminal, group, model and worktree. Today the one source is the
    orchestrator item's `launch`. A later source goes here, and nowhere else.
    """
    launch, why = orch_launch(run_state)
    if why:
        return None, why
    orch = run_state.get("orchestrator")
    if not launch.get("tab"):
        return None, "the orchestrator item %s has no launch.tab" % orch.get("item")
    if not launch.get("session_name"):
        return None, "the orchestrator item %s has no launch.session_name" % orch.get("item")
    return {"name": launch.get("session_name"), "handle": launch.get("tab"), "terminal": launch.get("terminal"),
            "group": launch.get("tab_group"), "model": launch.get("model"),
            "worktree": launch.get("worktree")}, None


def park_conditions(at, from_session):
    """The --if pairs that hold only while run.park is this park."""
    return ["--if", "park.at=" + json.dumps(at), "--if", "park.from_session=" + json.dumps(from_session)]


def orch_set(orch, key, value):
    return run([sys.executable, ORCH, "--orch", str(orch.get("name")), "item", str(orch.get("item")),
                "set", key, json.dumps(value)])


def cmd_park(argv):
    positional, opts = parse(argv, ("--reason", "--next", "--until", "--by", "--delay"), ())
    rec, = want(positional, 1, 'park <record-dir> --reason usage|pause|question --next "<text>" '
                               "[--until <epoch>] [--by <name>] [--delay <seconds>]")
    reason = opts.get("--reason")
    if reason not in PARK_REASONS:
        raise Usage("--reason must be one of %s" % ", ".join(PARK_REASONS))
    if not (opts.get("--next") or "").strip():
        raise Usage("park needs --next with the next step")
    if reason == "pause" and not (opts.get("--by") or "").strip():
        raise Usage("--reason pause needs --by with the principal's name")
    if reason != "pause" and "--by" in opts:
        raise Usage("--by goes with --reason pause only")
    until = None
    if "--until" in opts:
        try:
            until = int(opts["--until"])
        except ValueError:
            raise Usage("--until must be epoch seconds")
    delay = PARK_DELAY
    if "--delay" in opts:
        try:
            delay = float(opts["--delay"])
        except ValueError:
            raise Usage("--delay must be a number of seconds")
        if delay < 0:
            raise Usage("--delay must not be negative")
    by = {"usage": "usage", "question": "project-lead"}.get(reason) or opts["--by"]

    out = Out()
    if not os.path.isfile(os.path.join(rec, "state.json")):
        out.fail("park", "no record at %s: state.json is missing" % rec)
        return out.finish()
    state = load_state(rec)
    run_state = state.get("run", {})
    if isinstance(run_state.get("park"), dict):
        out.fail("park", "a park is already set, from %s" % run_state["park"].get("at"))
        return out.finish()
    identity, why = launch_identity(run_state)
    if why:
        out.fail("park", why)
        return out.finish()
    repo = run_state.get("repo") or ""
    if not identity.get("worktree") or real(repo) != real(identity["worktree"]):
        out.fail("park", "run.repo %s differs from the item's launch.worktree %s" % (repo, identity.get("worktree")))
        return out.finish()
    checkout = run_state.get("checkout") or repo
    status = git(checkout, "status", "--porcelain")
    if status.returncode != 0:
        out.fail("park", "git status in %s: %s" % (checkout, err(status)))
        return out.finish()
    dirty = [line for line in status.stdout.splitlines() if line.strip()]
    if dirty:
        out.fail("park", "dirty tree in %s: %d paths; commit first" % (checkout, len(dirty)))
        return out.finish()

    rec = os.path.abspath(rec)
    park_dir = os.path.join(rec, "park")
    number = len(run_state.get("parks") or []) + 1
    park = {"reason": reason, "by": by, "at": utc_now(), "until": until, "next": opts["--next"],
            "from_session": session_id(run_state), "prompt": os.path.join(park_dir, "prompt-%d.md" % number),
            "waiter": None}
    # The step entry rides in the write that sets the park.
    if not record_step(out, rec, "run set park, step park",
                       ["run", "set", "park", json.dumps(park), "--then"] + step_args("park", reason)):
        return out.finish()
    inputs = {"rec": rec, "park": park, "identity": identity, "repo": repo, "delay": delay,
              "orchestrator": run_state.get("orchestrator"), "slug": state.get("goal_slug") or os.path.basename(rec)}
    try:
        os.makedirs(park_dir, exist_ok=True)
        with open(os.path.join(park_dir, "park.log"), "a", encoding="utf-8") as park_log:
            # A new session: the end of this Bash call and of the claude session
            # that parks sends the helper no signal.
            helper = subprocess.Popen([sys.executable, os.path.abspath(__file__), "park-helper", json.dumps(inputs)],
                                      stdin=subprocess.DEVNULL, stdout=park_log, stderr=subprocess.STDOUT,
                                      start_new_session=True, close_fds=True)
    except OSError as exc:
        out.fail("helper", str(exc))
        end_park(rec, park, {"step": "helper", "at": utc_now(), "error": str(exc)}, out.line)
        return out.finish()
    out.ok("helper", "started pid %d, log %s" % (helper.pid, os.path.join(park_dir, "park.log")))
    return out.finish()


def park_holder(rec, park):
    """Who holds the run after this park, read from the record now.

    Return ("park", None) while run.park is still this park, ("woke", <id>)
    when a wake ended it, with the id of the session that woke it, and
    ("gone", None) otherwise.
    """
    try:
        run_state = load_state(rec).get("run", {})
    except (Usage, OSError, ValueError):
        return "gone", None
    now = run_state.get("park")
    if isinstance(now, dict) and now.get("at") == park["at"] and now.get("from_session") == park["from_session"]:
        return "park", None
    mine = [p for p in run_state.get("parks") or [] if isinstance(p, dict) and p.get("at") == park["at"]
            and p.get("from_session") == park["from_session"]]
    woke = mine[-1].get("woke") if mine else None
    if isinstance(woke, dict):
        return "woke", woke.get("session_id")
    return "gone", None


def end_park(rec, park, failed, say):
    """Move this park to run.parks with `failed`, and set run.park null. Only while it is this park.

    Return "moved", "gone" when the park was not this park any more, or "failed".
    """
    entry = dict(park, failed=failed)
    conditions = park_conditions(park["at"], park["from_session"])
    moved = record(rec, "run", "append", "parks", json.dumps(entry), *conditions)
    if moved.returncode == NO_MATCH:
        say("%s ok rollback: the park is already gone" % utc_now())
        return "gone"
    if moved.returncode != 0:
        say("%s FAIL rollback: %s" % (utc_now(), err(moved)))
        return "failed"
    cleared = record(rec, "run", "set", "park", "null", *conditions)
    if cleared.returncode != 0:
        say("%s FAIL rollback: %s" % (utc_now(), err(cleared)))
        return "failed"
    return "moved"


def cmd_park_helper(argv):
    """The detached half of park. Its stdout is park/park.log: one line per step."""
    inputs = json.loads(argv[0])
    rec, park, identity = inputs["rec"], inputs["park"], inputs["identity"]
    orch = inputs.get("orchestrator")

    def say(text):
        print(text, flush=True)

    def log(kind, step, detail):
        say("%s %s %s: %s" % (utc_now(), kind, step, detail))

    def stop_waiter(waiter):
        stopped = run([sys.executable, LAUNCHER, "stop", waiter["tab"], "--session-id", waiter["session_id"]])
        if stopped.returncode == 0:
            log("ok", "stop", "the waiter %s" % waiter["tab"])
        else:
            log("FAIL", "stop", "the waiter %s: %s" % (waiter["tab"], err(stopped)))

    def stop_old():
        # Read the record again: a wake can come at any time before this stop.
        held, woke_by = park_holder(rec, park)
        if held == "woke" and woke_by == park.get("from_session"):
            log("ok", "stop", "skipped, the old session %s woke the run" % woke_by)
            return
        if held == "gone":
            log("ok", "stop", "skipped, the park is gone and no wake names who holds the run")
            return
        argv_stop = [sys.executable, LAUNCHER, "stop", identity["handle"], "--name", identity["name"]]
        if park.get("from_session"):
            argv_stop += ["--session-id", park["from_session"]]
        stopped = run(argv_stop)
        if stopped.returncode == 0:
            log("ok", "stop", "the old session %s" % identity["handle"])
        else:
            log("FAIL", "stop", "the old session %s: %s" % (identity["handle"], err(stopped)))

    def fail(step, error, waiter=None):
        log("FAIL", step, error)
        ended = end_park(rec, park, {"step": step, "at": utc_now(), "error": error}, say)
        if not waiter:
            return
        held, woke_by = park_holder(rec, park) if ended == "gone" else (None, None)
        if held == "woke" and woke_by == waiter["session_id"]:
            # The waiter woke the run first and holds it now: it stays, and the old session goes.
            log("ok", "rollback", "skipped, the waiter %s woke the run" % waiter["session_id"])
            stop_old()
            return
        stop_waiter(waiter)

    try:
        park_prompt = park["prompt"]
        try:
            with open(park_prompt, "w", encoding="utf-8") as handle:
                handle.write("Record directory: %s\nGoal slug: %s\n"
                             "Read `%s`, section `## The waiter`, and follow it.\n" % (rec, inputs["slug"], PARK_MD))
        except OSError as exc:
            return fail("prompt", str(exc))
        log("ok", "prompt", park_prompt)

        settings = None
        if orch:
            got = run([sys.executable, USAGE, "settings", "--cwd", inputs["repo"]])
            if got.returncode != 0 or not got.stdout.strip():
                return fail("settings", err(got))
            settings = got.stdout.strip().splitlines()[-1]
            log("ok", "settings", "crew-usage.py settings")

        argv_window = [sys.executable, LAUNCHER, "window", "--name", identity["name"], "--cwd", inputs["repo"],
                       "--prompt-file", park_prompt]
        for flag, value in (("--model", identity.get("model")), ("--group", identity.get("group")),
                            ("--terminal", identity.get("terminal")), ("--settings", settings)):
            if value:
                argv_window += [flag, value]
        started = run(argv_window)
        try:
            shown = json.loads(started.stdout.strip().splitlines()[-1]) if started.returncode == 0 else None
        except (ValueError, IndexError):
            shown = None
        if not isinstance(shown, dict) or not shown.get("tab") or not shown.get("session_id"):
            return fail("window", err(started) if started.returncode != 0 else "no JSON line from window")
        waiter = {"name": shown.get("session_name"), "session_id": shown["session_id"], "tab": shown["tab"],
                  "terminal": shown.get("terminal"), "tab_group": shown.get("tab_group"),
                  "model": shown.get("model"), "started_at": utc_now()}
        log("ok", "window", "%s %s" % (waiter["tab"], waiter["session_id"]))

        woke_early = False
        wrote = record(rec, "run", "set", "park.waiter", json.dumps(waiter),
                       *park_conditions(park["at"], park["from_session"]))
        if wrote.returncode == NO_MATCH:
            # The park is gone: a wake came before this write. Who woke it?
            parks = load_state(rec).get("run", {}).get("parks") or []
            mine = [p for p in parks if isinstance(p, dict) and p.get("at") == park["at"]
                    and p.get("from_session") == park["from_session"]]
            woke = (mine[-1].get("woke") or {}) if mine else {}
            if woke.get("session_id") != waiter["session_id"]:
                log("ok", "record", "the park ended in session %s: no waiter write" % woke.get("session_id"))
                stop_waiter(waiter)
                return 0
            woke_early = True
            log("ok", "record", "the waiter woke already: no waiter write")
        elif wrote.returncode != 0:
            return fail("record", err(wrote), waiter)
        else:
            log("ok", "record", "run set park.waiter")

        if orch and woke_early:
            # The waiter's own unpark writes its id and its tab into the item:
            # one writer, so the item cannot end with two different tabs.
            log("ok", "orch", "skipped, the waiter's unpark writes the item")
        elif orch:
            for key in ("launch.tab", "launch.session_id"):
                value = waiter["tab"] if key == "launch.tab" else waiter["session_id"]
                done = orch_set(orch, key, value)
                if done.returncode != 0:
                    return fail("orch", "%s: %s" % (key, err(done)), waiter)
                log("ok", "orch", "set %s" % key)

        time.sleep(float(inputs.get("delay") or 0))
        log("ok", "wait", "%s seconds" % inputs.get("delay"))
        stop_old()
        return 0
    finally:
        say("%s end" % utc_now())


def caller_tab(run_state, waiter, caller):
    """The tab of the session that unparks. Return (handle, None) or (None, why).

    The known waiter's tab is `run.park.waiter.tab`. Any other caller asks
    `launcher.py find`. The old session and the waiter carry the same
    session name, so a handle that the record gives to another session is
    skipped: the waiter's tab, and the item's tab when the item names another
    session id.
    """
    if isinstance(waiter, dict) and waiter.get("session_id") == caller and waiter.get("tab"):
        return waiter["tab"], None
    launch, why = orch_launch(run_state)
    if why:
        return None, why
    if not launch.get("session_name"):
        return None, "the item has no launch.session_name"
    argv = [sys.executable, LAUNCHER, "find", launch["session_name"]]
    if caller:
        argv += ["--session-id", caller]
    if launch.get("terminal"):
        argv += ["--terminal", launch["terminal"]]
    found = run(argv)
    if found.returncode != 0:
        return None, "launcher.py find failed: %s" % err(found)
    others = set()
    if isinstance(waiter, dict) and waiter.get("session_id") != caller and waiter.get("tab"):
        others.add(waiter["tab"])
    if launch.get("tab") and launch.get("session_id") != caller:
        others.add(launch["tab"])
    for line in found.stdout.splitlines():
        fields = line.split()
        if fields and fields[0] not in others:
            return fields[0], None
    return None, "launcher.py find printed no tab of this session"


def cmd_unpark(argv):
    positional, opts = parse(argv, ("--by",), ())
    rec, = want(positional, 1, 'unpark <record-dir> [--by "<text>"]')
    out = Out()
    if not os.path.isfile(os.path.join(rec, "state.json")):
        out.fail("unpark", "no record at %s: state.json is missing" % rec)
        return out.finish()
    run_state = load_state(rec).get("run", {})
    park = run_state.get("park")
    if not isinstance(park, dict):
        out.ok("unpark", "no park")
        return out.finish()
    caller = session_id(run_state)
    conditions = park_conditions(park.get("at"), park.get("from_session"))
    entry = dict(park, woke={"at": utc_now(), "by": opts.get("--by"), "session_id": caller})
    held = [p for p in run_state.get("parks") or [] if isinstance(p, dict) and p.get("at") == park.get("at")
            and p.get("from_session") == park.get("from_session")]
    if held:
        out.ok("record", "run.parks already holds this park")
    elif not record_step(out, rec, "run append parks", ["run", "append", "parks", json.dumps(entry)] + conditions):
        return out.finish()
    # The step entry rides in the write that ends the park.
    if not record_step(out, rec, "run set park null, step unpark",
                       ["run", "set", "park", "null"] + conditions + ["--then"]
                       + step_args("unpark", opts.get("--by"))):
        return out.finish()

    waiter = park.get("waiter")
    is_waiter = isinstance(waiter, dict) and waiter.get("session_id") == caller
    if not isinstance(waiter, dict):
        out.ok("stop", "skipped, no waiter")
    elif is_waiter:
        out.ok("stop", "skipped, the waiter is this session")
    elif not waiter.get("tab") or not waiter.get("session_id"):
        out.ok("stop", "skipped, the waiter has no tab")
    else:
        stopped = run([sys.executable, LAUNCHER, "stop", waiter["tab"], "--session-id", waiter["session_id"]])
        if stopped.returncode == 0:
            out.ok("stop", "the waiter %s" % waiter["tab"])
        else:
            out.fail("stop", "the waiter %s: %s" % (waiter["tab"], err(stopped)))

    orch = run_state.get("orchestrator")
    if not orch:
        out.ok("orch", "skipped, no orchestrator")
    else:
        tab, why = caller_tab(run_state, waiter, caller)
        for key, value in (("launch.session_id", caller), ("launch.tab", tab)):
            done = orch_set(orch, key, value)
            if done.returncode != 0:
                out.fail("orch", "%s: %s" % (key, err(done)))
            elif key == "launch.tab" and value is None:
                out.ok("orch", "set launch.tab null: no tab found, %s" % why)
            else:
                out.ok("orch", "set %s" % key)
    out.ok("unpark", "run.park moved to run.parks")
    return out.finish()


# --- close ------------------------------------------------------------------

CLOSE_WORDS = ("deployed", "no-deploy", "merged", "principal")
CLOSE_STEPS = ("stage-merged", "ship", "stage-shipped", "issues", "spend", "listeners", "worktrees", "say", "restore")
ISSUE_LINE = re.compile(r"^Issue:(.*)$", re.M)
ISSUE_REF = re.compile(r"^([\w.-]+/[\w.-]+)#(\d+)$")


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def cmd_close(argv):
    positional, opts = parse(argv, ("--word",), ())
    (rec,) = want(positional, 1, "close <record-dir> [--word deployed|no-deploy|merged|principal]")
    word = opts.get("--word")
    if word is not None and word not in CLOSE_WORDS:
        raise Usage("--word must be one of %s: got %s" % (", ".join(CLOSE_WORDS), word))
    state = load_state(rec)
    run_state = state.get("run") or {}
    if run_state.get("kind") == "review":
        raise Usage("a review run closes in its window session, not with close")
    dl = one_deliverable(state)
    if not dl:
        raise Usage("close needs a record with one deliverable")
    win = run_state.get("window") or {}
    held = win.get("close")
    out = Out()
    if held and held.get("ended_at"):
        out.ok("close", "already done")
        return out.finish()
    if held:
        if word and word != held.get("word"):
            raise Usage("the record holds a close with the word %s: run close with no --word" % held.get("word"))
        word = held.get("word")
        failed = held.get("failed")
        clear = ["run", "set", "window.close.failed", "null"]
        if failed and failed.get("step") == "listeners":
            # The session that this failure started was told; the rerun's listeners step passes.
            clear += ["--then", "run", "set", "window.close.listeners_told", "true"]
        if failed and not record_step(out, rec, "failed cleared", clear, step="close"):
            return out.finish()
    else:
        if not word:
            raise Usage("the record holds no close: pass --word")
        if word != "principal" and not win.get("merged_seen"):
            raise Usage("the record holds no merge (run.window.merged_seen): the word %s needs one" % word)
        held = {"word": word, "started_at": now_iso(), "done": [], "failed": None, "ended_at": None}
        if not record_step(out, rec, "started, word %s" % word, ["run", "set", "window.close", json.dumps(held)],
                           step="close"):
            return out.finish()
    done = list(held.get("done") or [])
    did = dl.get("id")
    for name in CLOSE_STEPS:
        if name in done:
            out.ok(name, "already done")
            continue
        try:
            passed = CLOSE_FUNCS[name](out, rec, did, word)
        except (Usage, OSError, ValueError) as exc:
            out.fail(name, str(exc))
            passed = False
        if not passed:
            failed = {"step": name, "at": now_iso(), "error": getattr(out, "last_fail", name), "session": None}
            written = record(rec, "run", "set", "window.close.failed", json.dumps(failed))
            if written.returncode != 0:
                out.fail("close", "the failure of %s was not recorded: %s" % (name, err(written)))
            return out.finish()
        if not record_step(out, rec, "%s done" % name, ["run", "append", "window.close.done", json.dumps(name)],
                           step="close"):
            return out.finish()
    record_step(out, rec, "ended, step close", ["run", "set", "window.close.ended_at", json.dumps(now_iso()),
                                               "--then"] + step_args("close", "%s %s" % (word, did)), step="close")
    return out.finish()


def close_state(rec):
    state = load_state(rec)
    return state, state.get("run") or {}


def orch_stage(out, rec, name, stage):
    _, run_state = close_state(rec)
    orch = run_state.get("orchestrator")
    if not orch:
        out.ok(name, "skipped, no orchestrator")
        return True
    call = ["stage", str(orch.get("item")), stage]
    result = run([sys.executable, ORCH, "--orch", str(orch.get("name"))] + call)
    if result.returncode != 0:
        out.fail(name, "%s: %s" % (" ".join(call), err(result)))
        return False
    out.ok(name, " ".join(call))
    return True


def close_stage_merged(out, rec, did, word):
    _, run_state = close_state(rec)
    win = run_state.get("window") or {}
    if not run_state.get("orchestrator"):
        out.ok("stage-merged", "skipped, no orchestrator")
        return True
    if win.get("merged_stage_at"):
        out.ok("stage-merged", "skipped, written at the merge")
        return True
    if not win.get("merged_seen"):
        out.ok("stage-merged", "skipped, no merge")
        return True
    if not orch_stage(out, rec, "stage-merged", "merged"):
        return False
    return record_step(out, rec, "merged_stage_at", ["run", "set", "window.merged_stage_at", json.dumps(now_iso())],
                       step="close")


def close_ship(out, rec, did, word):
    return record_step(out, rec, "run_state complete", ["ship"], step="ship")


def close_stage_shipped(out, rec, did, word):
    return orch_stage(out, rec, "stage-shipped", "shipped")


def close_issues(out, rec, did, word):
    state, run_state = close_state(rec)
    if not (run_state.get("window") or {}).get("merged_seen"):
        out.ok("issues", "skipped, the PR has no merge")
        return True
    found = goal_of(rec, run_state)
    if found:
        slices = (found[1].get("run") or {}).get("slices") or []
        if not slices or slices[-1].get("id") != found[2].get("id"):
            out.ok("issues", "skipped, not the last slice")
            return True
    try:
        with open(os.path.join(rec, "charter.md"), encoding="utf-8") as handle:
            charter = handle.read()
    except OSError:
        charter = ""
    refs = [ref.strip() for ref in ISSUE_LINE.findall(charter)]
    if not refs:
        out.ok("issues", "none named")
        return True
    url = (find(state.get("deliverables"), did) or {}).get("pr_url")
    said = []
    for ref in refs:
        m = ISSUE_REF.match(ref)
        if not m:
            out.fail("issues", "the Issue line %s is not <owner>/<repo>#<n>" % ref)
            return False
        repo_name, n = m.groups()
        viewed = gh(["issue", "view", n, "--repo", repo_name, "--json", "state", "-q", ".state"], None)
        if viewed.returncode != 0:
            out.fail("issues", "gh issue view %s: %s" % (ref, err(viewed)))
            return False
        if viewed.stdout.strip() != "OPEN":
            said.append("%s already %s" % (ref, viewed.stdout.strip().lower() or "closed"))
            continue
        closed = gh(["issue", "close", n, "--repo", repo_name, "--reason", "completed", "--comment",
                     "Done in %s." % url], None)
        if closed.returncode != 0:
            out.fail("issues", "gh issue close %s: %s" % (ref, err(closed)))
            return False
        said.append("closed %s" % ref)
    out.ok("issues", "; ".join(said))
    return True


def close_spend(out, rec, did, word):
    _, run_state = close_state(rec)
    return spend_step(out, rec, run_state.get("checkout") or run_state.get("repo"), results=True)


def close_listeners(out, rec, did, word):
    """Fail when a listening process works in the run's checkout, repo, worktrees or record.

    No session reads the list of a close that the watcher ran alone, so a
    process of the run fails the step, and the watcher starts a session that
    stops it or tells the principal. A rerun after that failure passes:
    `window.close.listeners_told` says the session was told.
    """
    _, run_state = close_state(rec)
    listening = run(["lsof", "-iTCP", "-sTCP:LISTEN", "-n", "-P"])
    text = listening.stdout.strip()
    out.add("listeners", text)
    if ((run_state.get("window") or {}).get("close") or {}).get("listeners_told"):
        out.ok("listeners", "a session was told of the run's listeners; %s" % listener_count(text))
        return True
    ours = run_listeners(rec, run_state)
    if ours:
        out.fail("listeners", "%d processes the run started still listen: %s; stop each one or tell the principal, "
                 "then run close again" % (len(ours), "; ".join("pid %s %s (cwd %s)" % p for p in ours)))
        return False
    out.ok("listeners", "none of the run's; %s" % listener_count(text))
    return True


def listener_count(text):
    return "%d lines" % (len(text.splitlines()) - 1) if text else "none listening"


def ancestors():
    """The pids of this process and its parents: the session that runs close is not a process to stop."""
    pids, pid = set(), os.getpid()
    while pid > 1 and str(pid) not in pids:
        pids.add(str(pid))
        parent = run(["ps", "-o", "ppid=", "-p", str(pid)]).stdout.strip()
        pid = int(parent) if parent.isdigit() else 0
    return pids


def claude_sessions(pids):
    """The pids whose program is Claude Code. Every session listens on TCP, and no session is a server to stop."""
    found = set()
    for line in run(["ps", "-o", "pid=,args=", "-p", ",".join(pids)]).stdout.splitlines():
        parts = line.split(None, 2)
        if len(parts) >= 2 and os.path.basename(parts[1]) == "claude":
            found.add(parts[0])
    return found


def run_listeners(rec, run_state):
    """The listening processes whose working directory is inside the run: a list of (pid, command, cwd)."""
    roots = [run_state.get("checkout"), run_state.get("repo"), rec]
    try:
        held = load_worktrees(rec) or {}
    except (OSError, ValueError):
        held = {}
    roots += [entry.get("worktree") for entry in held.values() if isinstance(entry, dict)]
    roots = {os.path.realpath(r) for r in roots if r}
    procs, pid = {}, None
    for line in run(["lsof", "-iTCP", "-sTCP:LISTEN", "-n", "-P", "-Fpc"]).stdout.splitlines():
        if line.startswith("p"):
            pid = line[1:]
            procs[pid] = ""
        elif line.startswith("c") and pid:
            procs[pid] = line[1:]
    if not procs:
        return []
    cwds, pid = {}, None
    for line in run(["lsof", "-a", "-d", "cwd", "-p", ",".join(procs), "-Fn"]).stdout.splitlines():
        if line.startswith("p"):
            pid = line[1:]
        elif line.startswith("n") and pid:
            cwds[pid] = line[1:]
    ours, mine, sessions = [], ancestors(), claude_sessions(procs)
    for pid, command in procs.items():
        cwd = cwds.get(pid)
        if not cwd or pid in mine or pid in sessions:
            continue
        real = os.path.realpath(cwd)
        if any(real == r or real.startswith(r.rstrip(os.sep) + os.sep) for r in roots):
            ours.append((pid, command, cwd))
    return ours


def close_worktrees(out, rec, did, word):
    _, run_state = close_state(rec)
    if not worktrees_step(out, rec, run_state.get("repo"), did):
        out.fail("worktrees", out.last_fail)
        return False
    out.ok("worktrees", "done")
    return True


def close_say(out, rec, did, word):
    state, run_state = close_state(rec)
    if not goal_of(rec, run_state):
        out.ok("say", "skipped, not a slice record")
        return True
    before = out.failed
    out.failed = False
    say_up(out, rec, state)
    ok = not out.failed
    out.failed = before or out.failed
    return ok


def close_restore(out, rec, did, word):
    _, run_state = close_state(rec)
    return restore_step(out, rec, run_state.get("repo"), did)[0]


CLOSE_FUNCS = {
    "stage-merged": close_stage_merged,
    "ship": close_ship,
    "stage-shipped": close_stage_shipped,
    "issues": close_issues,
    "spend": close_spend,
    "listeners": close_listeners,
    "worktrees": close_worktrees,
    "say": close_say,
    "restore": close_restore,
}


# --- main -------------------------------------------------------------------

COMMANDS = {
    "launch-check": cmd_launch_check,
    "branch": cmd_branch,
    "verify": cmd_verify,
    "hand-over": cmd_hand_over,
    "cleanup": cmd_cleanup,
    "close": cmd_close,
    "slices": cmd_slices,
    "restack": cmd_restack,
    "park": cmd_park,
    "park-helper": cmd_park_helper,
    "unpark": cmd_unpark,
}


def main(argv):
    # A path or an output line that is not UTF-8 prints escaped, and never stops the call.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    if argv and argv[0] in ("--help", "-h"):
        print(__doc__)
        return 0
    try:
        if not argv or argv[0] not in COMMANDS:
            raise Usage("unknown subcommand: %s" % (argv[0] if argv else "none"))
        return COMMANDS[argv[0]](argv[1:])
    except Usage as exc:
        sys.stderr.write("crew-step.py: %s\n%s" % (exc, __doc__))
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
