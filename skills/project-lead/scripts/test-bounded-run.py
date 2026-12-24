#!/usr/bin/env python3
"""Seeded test of bounded-run.py.

usage: python3 skills/project-lead/scripts/test-bounded-run.py

The rules run first, on written tables, with no process and no signal. When one
of them fails, the test stops there: a broken rule in a real run could signal a
process of another session.

Each seeded process is a Python that ends by itself after 15 s, and it holds
the directory of its case in its arguments. So do the front and the guard of
the case. Each call has a time limit, and a CPU limit that every process of the
run inherits. sweep() ends each process that a case left. No case uses real
memory pressure.

The last line is `N of M checks passed`. The exit code is 0 only when N
equals M.
"""

import importlib.util
import os
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "bounded-run.py")
PY = sys.executable
REAL_PS = shutil.which("ps")
T = os.path.realpath(tempfile.mkdtemp(prefix="bounded-run-test-"))
passed = 0
total = 0


def check(label, ok):
    global passed, total
    total += 1
    passed += bool(ok)
    print(("ok   " if ok else "FAIL ") + label, flush=True)


def finish():
    shutil.rmtree(T, ignore_errors=True)
    print("%d of %d checks passed" % (passed, total))
    sys.exit(0 if passed == total else 1)


# --- the rules, on written tables ---------------------------------------------

spec = importlib.util.spec_from_file_location("bounded_run", SRC)
br = importlib.util.module_from_spec(spec)
spec.loader.exec_module(br)


def proc(ppid, start="s", zombie=False, marked=False):
    return br.Proc(ppid, start, 0, zombie, marked)


ROOT = 100
TABLE = {1: proc(0), ROOT: proc(1), 101: proc(ROOT), 102: proc(101), 103: proc(ROOT, zombie=True),
         200: proc(1), 201: proc(200), 300: proc(1, "new"), 400: proc(1, marked=True), 401: proc(400)}
found = br.members(TABLE, ROOT, set())
check("members: each descendant of the guard, and each marked process with its children",
      found == {(101, "s"), (102, "s"), (400, "s"), (401, "s")})
check("members: never the guard, pid 1, a zombie or an unrelated process",
      not {ROOT, 1, 103, 200, 201, 300} & {pid for pid, _ in found})
check("members: a known orphan and its child stay in the run", {(200, "s"), (201, "s")} <= br.members(TABLE, ROOT, {(200, "s")}))
check("members: a known pid with another start time is a reused pid, and is not in the run",
      br.members(TABLE, ROOT, {(300, "old")}) == found)
check("members: a table where pid 1 or the parent of the guard is known adds neither",
      not {1, ROOT} & {pid for pid, _ in br.members({1: proc(0), ROOT: proc(1)}, ROOT, {(1, "x")})})
why = br.memory_stop(3 << 20, 2 << 20)
check("memory rule: a run that holds more than the machine has left stops, and the reason names both figures",
      why is not None and "3 MB" in why and "2 MB" in why)
check("memory rule: a run that holds less does not stop", br.memory_stop(2 << 20, 3 << 20) is None)
if passed != total:
    finish()


# --- seeds -----------------------------------------------------------------------

SLEEPER = "import time; time.sleep(15)"
# orphan.py <case dir> [hold]: start a sleeper in its own session and exit. With hold, it keeps the output pipe.
ORPHAN = os.path.join(T, "orphan.py")
with open(ORPHAN, "w") as handle:
    handle.write("""import subprocess, sys
out = None if sys.argv[2:] else subprocess.DEVNULL
subprocess.Popen([sys.executable, "-c", %r, sys.argv[1]], start_new_session=True, stdin=subprocess.DEVNULL,
                 stdout=out, stderr=out)
""" % SLEEPER)
# chain.py <case dir> <n>: a process that starts the next one, n times, each in its own session.
CHAIN = os.path.join(T, "chain.py")
with open(CHAIN, "w") as handle:
    handle.write("""import os, subprocess, sys, time
where, left = sys.argv[1], int(sys.argv[2])
open(os.path.join(where, "n%d" % left), "w").close()
if left:
    subprocess.Popen([sys.executable, __file__, where, str(left - 1)], start_new_session=True)
time.sleep(15)
""")


def case_dir(name):
    where = os.path.join(T, name)
    os.makedirs(where)
    return where


def sleeper(where):
    return '"%s" -c "%s" "%s"' % (PY, SLEEPER, where)


def orphan(where, *extra):
    return " ".join(['"%s" "%s" "%s"' % (PY, ORPHAN, where)] + list(extra))


def holders(where):
    listed = subprocess.run([REAL_PS, "-axww", "-o", "pid=,stat=,args="], capture_output=True, text=True).stdout
    rows = [line.split(None, 2) for line in listed.splitlines()]
    return [int(x[0]) for x in rows if len(x) == 3 and where in x[2] and not x[1].startswith("Z")]


def sweep(where):
    for pid in holders(where):
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def wait_for(test, limit=10):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        if test():
            return True
        time.sleep(0.05)
    return False


def cpu_limit():
    resource.setrlimit(resource.RLIMIT_CPU, (20, 20))


def call(*args, script=(SRC,), env=None):
    """One run to its end. Return (exit code, stdout, stderr, seconds)."""
    start = time.monotonic()
    try:
        r = subprocess.run([PY] + list(script) + list(args), capture_output=True, text=True, timeout=40,
                           stdin=subprocess.DEVNULL, preexec_fn=cpu_limit, env=env)
    except subprocess.TimeoutExpired:
        return None, "", "", 40
    return r.returncode, r.stdout, r.stderr, time.monotonic() - start


def patched(lines):
    """The arguments of a Python that loads the script, runs `lines` on it as `m`, then calls its main."""
    return ("-c", """import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("m", %r)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
%s
sys.exit(m.main(sys.argv[1:]))
""" % (SRC, lines))


# --- the end of the run ----------------------------------------------------------

bystander_dir = case_dir("bystander")
bystander = subprocess.Popen([PY, "-c", "import time; time.sleep(120)", bystander_dir], start_new_session=True)

rc, out, err, _ = call("echo to-out; echo to-err >&2; exit 3")
check("a command keeps its exit code and its output", (rc, out, err) == (3, "to-out\n", "to-err\n"))
rc, out, err, _ = call("kill -9 $$")
check("a command that a signal ended exits 128 + n", rc == 137)
check("a usage error exits 2", call()[0] == 2 and call("--timeout", "x", "true")[0] == 2 and call("a", "b")[0] == 2)

where = case_dir("orphan")
rc, out, err, _ = call(orphan(where))
left = holders(where)
check("an orphan in its own session ends with the command, and the exit code stays 0", rc == 0 and not left)
check("a line gives the count of the processes that the command left", "bounded-run: ended 1 processes" in err)
sweep(where)

where = case_dir("pipe")
rc, out, err, took = call(orphan(where, "hold"))
check("an orphan that holds the output pipe does not hold the call", rc == 0 and took < 12 and not holders(where))
sweep(where)

where = case_dir("chain")
rc, out, err, _ = call("--timeout", "1", '"%s" "%s" "%s" 40' % (PY, CHAIN, where))
left = holders(where)
check("the time limit stops the run: exit 124, and one line names the limit",
      rc == 124 and len([x for x in err.splitlines() if "stopped: the time limit of 1 s passed" in x]) == 1)
check("a tree that keeps starting processes is gone after the limit", len(os.listdir(where)) > 1 and not left)
sweep(where)

# --- the caller ------------------------------------------------------------------

where = case_dir("front")
front = subprocess.Popen([PY, SRC, "--timeout", "0", orphan(where) + "; " + sleeper(where)], preexec_fn=cpu_limit,
                         stdin=subprocess.DEVNULL, start_new_session=True)
up = wait_for(lambda: len(holders(where)) >= 4)
front.kill()
front.wait()
check("SIGKILL to the front ends the orphan, the command and the guard", up and wait_for(lambda: not holders(where)))
sweep(where)

where = case_dir("caller")
gone = subprocess.Popen(["true"])
gone.wait()
touch = 'touch "%s/ran"' % where
rc, out, err, _ = call("--timeout", "0", "--caller", str(gone.pid), touch)
check("a caller that is gone at the start: exit 124, and the command never starts",
      rc == 124 and "stopped: the caller %d is gone" % gone.pid in err and not os.path.exists(where + "/ran"))
rc, out, err, _ = call("--timeout", "0", "--caller", str(os.getpid()), touch)
check("a caller that is the parent: the command runs", rc == 0 and os.path.exists(where + "/ran"))

# --- the memory rule ----------------------------------------------------------------

FIGURES = "m.available = lambda: %d << 20"
where = case_dir("memory")
rc, out, err, _ = call(orphan(where) + "; " + sleeper(where), script=patched(FIGURES % 0))
left = holders(where)
check("a run that holds more than the machine has left stops: exit 124, with both figures",
      rc == 124 and "stopped: the run held" in err and "the machine had 0 MB left" in err and not left)
sweep(where)
rc, out, err, _ = call("exit 5", script=patched(FIGURES % (1 << 30)))
check("a run that holds less goes on", rc == 5 and not err)
for name, broken in (("the available memory", "available"), ("the process table", "read_table")):
    where = case_dir("unread-" + broken)
    # The reading fails three times, then the real one answers, so that the clean-up can end.
    rc, out, err, _ = call(sleeper(where), script=patched("""real, calls = m.%s, []
def fails(*args):
    calls.append(1)
    if len(calls) < 4:
        raise OSError("no reading")
    return real(*args)
m.%s = fails""" % (broken, broken)))
    left = holders(where)
    check("a run stops when %s cannot be read, and its processes end" % name,
          rc == 124 and "stopped: the memory of the run cannot be read (no reading)" in err and not left)
    sweep(where)

# --- a process that refuses the signal ----------------------------------------------

where = case_dir("refused")
# The command leaves the output pipe, so that call() returns while the command is alive.
rc, out, err, _ = call("--timeout", "1", "exec >/dev/null 2>&1; " + sleeper(where), script=patched("""def kill(pid, sig):
    raise PermissionError
m.os.kill = kill"""))
left = holders(where)
check("a process that refuses the signal: exit 124, and the line names its pid",
      rc == 124 and "refused the signal and are alive" in err and bool(left) and all(str(pid) in err for pid in left))
sweep(where)

# --- the macOS way, with the ps of this machine ----------------------------------------

if br.LINUX:
    where = case_dir("mac")
    stub = os.path.join(T, "bin", "ps")
    os.makedirs(os.path.dirname(stub))
    with open(stub, "w") as handle:
        # `ps axe` of Linux shows the environment, as `ps -axE` of macOS does.
        handle.write('#!/bin/sh\nexec "%s" axeww -o "$3"\n' % REAL_PS)
    os.chmod(stub, 0o755)
    env = dict(os.environ, PATH=os.path.dirname(stub) + os.pathsep + os.environ["PATH"])
    mac = patched("m.LINUX = False\n" + FIGURES % (1 << 30))
    rc, out, err, _ = call(orphan(where), script=mac, env=env)
    left = holders(where)
    check("with no subreaper, the marker finds an orphan, and the loop ends", rc == 0 and "ended 1 " in err and not left)
    sweep(where)

check("an unrelated process that started before the runs is alive", bystander.poll() is None)
bystander.kill()
bystander.wait()
finish()
