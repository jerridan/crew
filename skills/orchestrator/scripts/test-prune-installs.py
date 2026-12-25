#!/usr/bin/env python3
"""Seeded test of prune-installs.py.

usage: python3 skills/orchestrator/scripts/test-prune-installs.py

The first part puts a stub `claude` on PATH. The last part runs the real
`claude` of the PATH of this test, with no login, and prints a SKIP line when
there is none. Each command gets an environment that this file builds from
nothing, with HOME and CLAUDE_CONFIG_DIR in a temporary directory, so no
command reaches the real registry or settings, or an API credential. The last
line is `N of M checks passed`. The exit code is 0 only when N equals M.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "prune-installs.py")
LAUNCHER = os.path.join(HERE, "launcher.py")
PLUGIN_ID = "crew@crew"

T = os.path.realpath(tempfile.mkdtemp(prefix="prune-installs-test-"))
BIN = os.path.join(T, "bin")
STUB = os.path.join(T, "stub")
passed = 0
total = 0

STUB_CLAUDE = """#!%s
import json, os, subprocess, sys, time

stub = %r
cwd = os.getcwd()
cfg = os.environ.get("CLAUDE_CONFIG_DIR")
base = cfg or os.path.join(os.environ["HOME"], ".claude")


def flag(name):
    return os.path.exists(os.path.join(stub, name))


with open(os.path.join(stub, "log"), "a") as f:
    f.write(json.dumps({"cwd": cwd, "args": sys.argv[1:], "config": cfg, "empty": not os.listdir(cwd)}) + "\\n")
if flag("hang"):
    time.sleep(60)
if flag("fill"):
    os.chmod(cwd, 0o755)
    open(os.path.join(cwd, "new-file"), "w").close()
if flag("checkout"):
    with open(os.path.join(stub, "checkout")) as f:
        repo = f.read()
    rc = subprocess.run(["git", "-C", repo, "worktree", "add", "-q", "--detach", cwd], capture_output=True).returncode
    with open(os.path.join(stub, "checkout-rc"), "w") as f:
        f.write(str(rc))
if flag("appear"):
    with open(os.path.join(stub, "appear")) as f:
        os.makedirs(f.read(), exist_ok=True)
if flag("fail") and os.path.basename(cwd).startswith("fail"):
    print(json.dumps({"failureCode": "seeded"}))
    sys.exit(1)
path = os.path.join(base, "plugins", "installed_plugins.json")
with open(path) as f:
    reg = json.load(f)
scope = sys.argv[sys.argv.index("--scope") + 1]
reg["plugins"]["crew@crew"] = [
    e for e in reg["plugins"]["crew@crew"]
    if not (e["scope"] == scope and os.path.realpath(e.get("projectPath", "/")) == cwd)
]
with open(path, "w") as f:
    json.dump(reg, f)
"""


def check(label, ok, detail=""):
    global passed, total
    total += 1
    if ok:
        passed += 1
        print("ok   %s" % label)
    else:
        print("FAIL %s %s" % (label, detail))


def sh(cmd, env, cwd=T, timeout=120):
    return subprocess.run(cmd, env=env, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout)


def make_env(case, path):
    home = os.path.join(T, case, "home")
    cfg = os.path.join(T, case, "config")
    os.makedirs(home)
    os.makedirs(cfg)
    return {
        "PATH": path,
        "HOME": home,
        "CLAUDE_CONFIG_DIR": cfg,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }


def registry(env):
    return os.path.join(env["CLAUDE_CONFIG_DIR"], "plugins", "installed_plugins.json")


def write_registry(env, records, others=()):
    os.makedirs(os.path.dirname(registry(env)), exist_ok=True)
    entries = []
    for scope, path in records:
        entry = {"scope": scope, "version": "0"}
        if path is not None:
            entry["projectPath"] = path
        entries.append(entry)
    plugins = {PLUGIN_ID: entries}
    for other in others:
        plugins["other@other"] = [{"scope": "project", "projectPath": other}]
    with open(registry(env), "w") as f:
        json.dump({"version": 2, "plugins": plugins}, f)


def records(env, plugin=PLUGIN_ID):
    with open(registry(env)) as f:
        return sorted((e["scope"], e.get("projectPath")) for e in json.load(f)["plugins"].get(plugin, []))


def stub_case(name):
    """A new environment and a new stub directory state."""
    shutil.rmtree(STUB, ignore_errors=True)
    os.makedirs(STUB)
    env = make_env(name, BIN + os.pathsep + os.environ["PATH"])
    root = os.path.join(T, name, "work")
    os.makedirs(root)
    return env, root


def set_flag(name, text=""):
    with open(os.path.join(STUB, name), "w") as f:
        f.write(text)


def calls():
    try:
        with open(os.path.join(STUB, "log")) as f:
            found = [json.loads(line) for line in f]
    except FileNotFoundError:
        return []
    for c in found:
        if c["config"] is not None and not c["config"].startswith(T + os.sep):
            check("the stub got a config directory under the test directory", False, c["config"])
    return found


def prune(env, *args, cwd=T):
    return sh([sys.executable, SCRIPT] + list(args), env, cwd=cwd)


def out_lines(p):
    return p.stdout.splitlines()


def stub_part():
    # R1: which records go.
    env, root = stub_case("r1")
    live, gone, local = (os.path.join(root, n) for n in ("live", "gone", "local"))
    os.makedirs(live)
    write_registry(env, [("user", None), ("project", live), ("project", gone), ("local", local)], others=[gone])
    p = prune(env)
    check("no argument removes each stale record", p.returncode == 0 and records(env) == [("project", live), ("user", None)], p.stdout + p.stderr)
    check("another plugin keeps its record", records(env, "other@other") == [("project", gone)])
    got = sorted((c["cwd"], c["args"]) for c in calls())
    want = sorted(
        (path, ["plugin", "uninstall", PLUGIN_ID, "--scope", scope, "--keep-data", "--json"])
        for scope, path in (("project", gone), ("local", local))
    )
    check("each record goes through one uninstall at its scope, data kept, in its empty directory", got == want and all(c["empty"] for c in calls()), str(got))
    check("the made directories are gone and the live one stays", not os.path.exists(gone) and not os.path.exists(local) and os.path.isdir(live))
    check("one line for each removed record and one total line", len(out_lines(p)) == 3 and gone in p.stdout and local in p.stdout, p.stdout)

    # R2: directory arguments.
    env, root = stub_case("r2")
    live, gone, other = (os.path.join(root, n) for n in ("live", "gone", "other"))
    os.makedirs(live)
    link = os.path.join(root, "link")
    os.symlink(root, link)
    write_registry(env, [("project", live), ("project", gone), ("project", other)])
    p = prune(env, os.path.join(link, "gone"), live)
    check("arguments limit the run, compared as resolved paths", p.returncode == 0 and records(env) == [("project", live), ("project", other)], p.stdout + p.stderr)
    check("an existing directory keeps its record and gets a line", any(live in l and "kept" in l for l in out_lines(p)), p.stdout)
    check("an existing directory gets no uninstall", [c["cwd"] for c in calls()] == [gone])

    # R3: the script itself writes nothing.
    env, root = stub_case("r3")
    gone = os.path.join(root, "fail-gone")
    write_registry(env, [("project", gone)])
    with open(registry(env), "rb") as f:
        before = f.read()
    set_flag("fail")
    p = prune(env)
    with open(registry(env), "rb") as f:
        after = f.read()
    check("a failed uninstall leaves the registry bytes and no directory", p.returncode != 0 and after == before and not os.path.exists(gone), p.stdout)

    # R4: only a directory that the script made.
    env, root = stub_case("r4-appear")
    first, second = os.path.join(root, "a"), os.path.join(root, "b")
    write_registry(env, [("project", first), ("project", second)])
    set_flag("appear", second)
    p = prune(env)
    check("a path that appears after the read gets no uninstall", [c["cwd"] for c in calls()] == [first] and records(env) == [("project", second)], p.stdout)
    check("that directory stays and its record gets a kept line", p.returncode == 0 and os.path.isdir(second) and any(second in l and "kept" in l for l in out_lines(p)), p.stdout)

    env, root = stub_case("r4-parents")
    gone = os.path.join(root, "x", "y", "z")
    write_registry(env, [("project", gone)])
    p = prune(env)
    check("missing parents are made and removed again", p.returncode == 0 and records(env) == [] and not os.path.exists(os.path.join(root, "x")), p.stdout)

    env, root = stub_case("r4-fill")
    gone = os.path.join(root, "gone")
    write_registry(env, [("project", gone)])
    set_flag("fill")
    prune(env)
    check("a made directory that is not empty stays", os.path.exists(os.path.join(gone, "new-file")))

    env, root = stub_case("r4-checkout")
    repo = os.path.join(root, "repo")
    os.makedirs(repo)
    for args in (["init", "-q"], ["commit", "-q", "--allow-empty", "-m", "c"]):
        sh(["git"] + args, env, cwd=repo)
    gone = os.path.join(root, "gone")
    write_registry(env, [("project", gone)])
    set_flag("checkout", repo)
    prune(env)
    try:
        with open(os.path.join(STUB, "checkout-rc")) as f:
            rc = f.read()
    except FileNotFoundError:
        rc = "not run"
    check("a git worktree add at the made directory fails during the uninstall", rc not in ("0", "not run") and not os.path.exists(os.path.join(gone, ".git")), rc)

    env, root = stub_case("r4-hang")
    gone = os.path.join(root, "p", "gone")
    write_registry(env, [("project", gone)])
    set_flag("hang")
    p = prune(env, "--timeout", "1")
    check("a hung uninstall ends at the time limit, fails and leaves no directory", p.returncode != 0 and gone in p.stdout and not os.path.exists(os.path.join(root, "p")), p.stdout + p.stderr)

    # R5: the config directory, and nothing to do.
    env, root = stub_case("r5-none")
    p = prune(env)
    check("no registry: exit 0 and no claude", p.returncode == 0 and calls() == [] and len(out_lines(p)) == 1, p.stdout + p.stderr)
    write_registry(env, [("project", root), ("user", None)])
    p = prune(env)
    check("no stale record: exit 0 and no claude", p.returncode == 0 and calls() == [] and len(out_lines(p)) == 1, p.stdout + p.stderr)

    env, root = stub_case("r5-home")
    del env["CLAUDE_CONFIG_DIR"]
    home_env = dict(env, CLAUDE_CONFIG_DIR=os.path.join(env["HOME"], ".claude"))
    write_registry(home_env, [("project", os.path.join(root, "gone"))])
    p = prune(env)
    check("with no CLAUDE_CONFIG_DIR the registry is under ~/.claude", p.returncode == 0 and records(home_env) == [], p.stdout + p.stderr)
    check("an absent CLAUDE_CONFIG_DIR stays absent for claude", [c["config"] for c in calls()] == [None])

    env, root = stub_case("r5-relative")
    write_registry(env, [("project", os.path.join(root, "gone"))])
    base = os.path.dirname(env["CLAUDE_CONFIG_DIR"])
    p = prune(dict(env, CLAUDE_CONFIG_DIR="config"), cwd=base)
    check("a relative CLAUDE_CONFIG_DIR reaches claude as the same directory", p.returncode == 0 and records(env) == [] and [c["config"] for c in calls()] == [env["CLAUDE_CONFIG_DIR"]], p.stdout + p.stderr)

    # R6: failures.
    env, root = stub_case("r6")
    bad, good = os.path.join(root, "fail-a"), os.path.join(root, "good")
    blocker = os.path.join(root, "file")
    open(blocker, "w").close()
    blocked = os.path.join(blocker, "under")
    write_registry(env, [("project", bad), ("project", blocked), ("project", good)])
    set_flag("fail")
    p = prune(env)
    check("one failure does not stop the others", records(env) == sorted([("project", bad), ("project", blocked)]), p.stdout + p.stderr)
    check("a failed uninstall and an unmakeable directory each get a line, exit not 0", p.returncode != 0 and len(out_lines(p)) == 4 and bad in p.stdout and blocked in p.stdout, p.stdout)

    env, root = stub_case("r6-absent")
    gone = os.path.join(root, "gone")
    write_registry(env, [("project", gone)])
    p = prune(dict(env, PATH=os.path.join(T, "nothing")))
    check("claude absent is a failure that leaves no directory", p.returncode != 0 and gone in p.stdout and not os.path.exists(gone), p.stdout + p.stderr)

    env, root = stub_case("r6-parse")
    write_registry(env, [])
    for text in ("{", "[]"):
        with open(registry(env), "w") as f:
            f.write(text)
        p = prune(env)
        check("registry %r: one error line, exit not 0, no traceback" % text, p.returncode != 0 and len((p.stdout + p.stderr).splitlines()) == 1 and "Traceback" not in p.stderr, p.stdout + p.stderr)


def real_part(claude):
    env = make_env("real", os.environ["PATH"])
    env["DISABLE_AUTOUPDATER"] = "1"
    env["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"] = "1"
    env["CREW_RECORD_ROOT"] = os.path.join(T, "real", "records")
    market = os.path.join(T, "real", "market")
    repo = os.path.join(T, "real", "repo")

    def write(path, obj):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(obj, f)

    write(os.path.join(market, ".claude-plugin", "marketplace.json"), {"name": "crew", "owner": {"name": "t"}, "plugins": [{"name": "crew", "source": "./"}]})
    write(os.path.join(market, ".claude-plugin", "plugin.json"), {"name": "crew", "version": "0.0.1"})
    write(os.path.join(repo, ".claude", "settings.json"), {"enabledPlugins": {PLUGIN_ID: True}})

    def must(cmd, cwd=repo):
        p = sh(cmd, env, cwd=cwd)
        if p.returncode != 0:
            raise RuntimeError("%s: exit %d: %s%s" % (" ".join(cmd), p.returncode, p.stdout, p.stderr))
        return p.stdout

    must(["git", "init", "-q"])
    must(["git", "add", "-A"])
    must(["git", "commit", "-q", "-m", "c"])
    must([claude, "plugin", "marketplace", "add", market])
    must([claude, "plugin", "install", PLUGIN_ID, "--scope", "user"])
    trees = [os.path.join(repo, ".claude", "worktrees", n) for n in ("by-launcher", "by-command", "live")]
    by_launcher, by_command, live = trees
    for tree in trees:
        must(["git", "worktree", "add", "-q", "--detach", tree])
        # With no login the session fails, after Claude Code wrote the record.
        sh([claude, "-p", "hi"], env, cwd=tree)
    want = sorted([("user", None)] + [("project", t) for t in trees])
    check("real: a session in each worktree writes a project record in the temporary registry", records(env) == want, str(records(env)))
    status = must(["git", "status", "--porcelain"])

    p = sh([sys.executable, LAUNCHER, "remove", by_launcher], env, cwd=repo)
    check("real: launcher.py remove drops the record of its worktree", p.returncode == 0 and not os.path.exists(by_launcher) and ("project", by_launcher) not in records(env), p.stdout + p.stderr)
    check("real: remove keeps the live record and the other stale one", ("project", live) in records(env) and ("project", by_command) in records(env), str(records(env)))

    must(["git", "worktree", "remove", "--force", by_command])
    p = sh([sys.executable, SCRIPT], env, cwd=repo)
    check("real: the command with no argument drops the stale record", p.returncode == 0 and not os.path.exists(by_command), p.stdout + p.stderr)
    check("real: the live and the user record stay", records(env) == [("project", live), ("user", None)], str(records(env)))
    check("real: the checkout is as before", must(["git", "status", "--porcelain"]) == status)


def main():
    claude = shutil.which("claude")
    os.makedirs(BIN)
    stub = os.path.join(BIN, "claude")
    with open(stub, "w") as f:
        f.write(STUB_CLAUDE % (sys.executable, STUB))
    os.chmod(stub, 0o755)
    try:
        stub_part()
        if claude is None:
            print("SKIP real part: no claude on PATH")
        else:
            assert os.path.realpath(claude) != stub
            real_part(claude)
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("%d of %d checks passed" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
