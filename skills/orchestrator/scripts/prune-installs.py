#!/usr/bin/env python3
"""Remove the crew@crew install records of directories that no longer exist.

usage: prune-installs.py [--timeout <seconds>] [<directory> ...]

With no directory it handles each project and local record whose directory is
gone. With directories it handles only the records of those. It keeps the
record of a directory that exists.

Claude Code owns installed_plugins.json, so this script only reads it. Each
record goes through `claude plugin uninstall`, which works on the record of
its working directory: the script makes that directory again for the call, and
then removes it. It exits 1 when the registry cannot be read or a record
failed. This file uses the standard library only.
"""

import argparse
import json
import os
import subprocess
import sys

PLUGIN_ID = "crew@crew"
# The limit of one uninstall. Eight of them took 1.7 s in a trial, so this
# only stops a `claude` that hangs.
TIMEOUT = 30
# The mode of the made directory: no write permission, so that a `git worktree
# add` at the same path fails and does not become the target of the uninstall.
# Root ignores the mode.
LEAF_MODE = 0o555


def stale_records(path, directories):
    """The (scope, projectPath) pairs to handle, from the registry at path."""
    try:
        with open(path, encoding="utf-8") as f:
            entries = json.load(f)["plugins"].get(PLUGIN_ID, [])
        found = [(e["scope"], e.get("projectPath")) for e in entries]
    except FileNotFoundError:
        return []
    found = dict.fromkeys(
        (scope, p) for scope, p in found if scope in ("project", "local") and isinstance(p, str)
    )
    if directories:
        wanted = set(os.path.realpath(d) for d in directories)
        return [r for r in found if os.path.realpath(r[1]) in wanted]
    return [r for r in found if not os.path.lexists(r[1])]


def make(path, made):
    """Make path and its missing parents. Add each directory it made to made.

    os.mkdir fails on a path that exists, so made holds no directory of another
    process. Returns False when path itself exists.
    """
    missing = [path]
    while True:
        parent = os.path.dirname(missing[-1])
        if parent == missing[-1] or os.path.lexists(parent):
            break
        missing.append(parent)
    for p in reversed(missing):
        try:
            os.mkdir(p, LEAF_MODE if p == path else 0o777)
        except FileExistsError:
            if p == path:
                return False
        else:
            made.append(p)
    return True


def uninstall(scope, path, env, timeout):
    """Run the uninstall in path. Returns None, or why it failed."""
    cmd = ["claude", "plugin", "uninstall", PLUGIN_ID, "--scope", scope, "--keep-data", "--json"]
    try:
        p = subprocess.run(
            cmd,
            cwd=path,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return "claude did not end in %g seconds" % timeout
    except OSError as e:
        return "cannot run claude: %s" % e.strerror
    if p.returncode == 0:
        return None
    lines = (p.stdout + p.stderr).strip().splitlines()
    return "claude exit %d: %s" % (p.returncode, lines[-1] if lines else "no message")


def prune(scope, path, env, timeout):
    """Handle one record. Returns its state and its line."""
    what = "the %s record of %s" % (scope, path)
    if os.path.lexists(path):
        return "kept", "kept %s: the directory exists" % what
    made = []
    try:
        if not make(path, made):
            return "kept", "kept %s: the directory exists" % what
        why = uninstall(scope, path, env, timeout)
    except OSError as e:
        why = "cannot make the directory: %s" % e.strerror
    finally:
        for p in reversed(made):
            try:
                os.rmdir(p)  # removes only an empty directory
            except OSError:
                pass
    if why:
        return "failed", "failed to remove %s: %s" % (what, why)
    return "removed", "removed %s" % what


def main(argv):
    parser = argparse.ArgumentParser(prog="prune-installs.py")
    parser.add_argument("--timeout", type=float, default=TIMEOUT)
    parser.add_argument("directory", nargs="*")
    a = parser.parse_args(argv)

    env = dict(os.environ)
    config = env.get("CLAUDE_CONFIG_DIR")
    if config:
        # claude runs in another directory, where a relative value is wrong.
        config = env["CLAUDE_CONFIG_DIR"] = os.path.abspath(config)
    registry = os.path.join(
        config or os.path.join(os.path.expanduser("~"), ".claude"), "plugins", "installed_plugins.json"
    )
    try:
        records = stale_records(registry, a.directory)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print("prune-installs: cannot read %s: %r" % (registry, e))
        return 1

    states = []
    for scope, path in records:
        state, line = prune(scope, path, env, a.timeout)
        states.append(state)
        print(line)
    print(
        "prune-installs: %d removed, %d kept, %d failed"
        % (states.count("removed"), states.count("kept"), states.count("failed"))
    )
    return 1 if "failed" in states else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
