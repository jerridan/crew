#!/usr/bin/env python3
"""Run one test command, and end every process that it started.

usage: bounded-run.py [--timeout <s>] [--no-memory-rule] <command>

The command is one string, and /bin/sh runs it. Its output and its exit code
are the output and the exit code of this script.

--timeout <s>      The time limit in seconds. The default is 600, the longest
                   that one Bash call can last. 0 means no limit.
--no-memory-rule   For a full run that a person asked for.

Every process of the run ends when the command ends, when the time limit
passes, when the caller of this script goes away, or at the memory rule: the run
holds more memory than the machine has left. A tree that doubles needs its own
size again, so past that point the next doubling does not fit.

A run that this script stopped exits 124, with a line on stderr that starts
with `bounded-run: stopped:`. A process that the command left behind does not
change the exit code: a line gives the count.

Two processes do the work. The front waits for the result and watches its
caller. The guard runs the command and ends its processes. The guard is in no
process tree and no group of the front, so a SIGKILL to the whole tree of a
Bash call does not reach it. The end of the front closes a pipe, and the guard
then ends the run.

On Linux the guard is a subreaper: each orphan becomes its child, so it finds
every process of the run. macOS has no subreaper. There, a process belongs to
the run when it descends from the guard, when an earlier sample held it, or
when its environment holds the marker of the run. An orphan escapes when it
left the tree between two samples, and it cleared its environment or is a
system binary whose environment macOS hides.

Python 3 standard library only.
"""

import collections
import ctypes
import os
import re
import select
import signal
import subprocess
import sys
import time
import uuid

LINUX = sys.platform.startswith("linux")
DEFAULT_TIMEOUT = 600  # The longest that one Bash call can last.
STOPPED = 124  # The code of GNU `timeout`.
SAMPLE = 1.0  # Seconds between two samples. The memory of a runaway grew by about 0.2 GB in that time.
PR_SET_CHILD_SUBREAPER = 36

Proc = collections.namedtuple("Proc", "ppid start rss zombie marked")


# --- what the machine says --------------------------------------------------

def linux_table():
    page = os.sysconf("SC_PAGE_SIZE")
    table = {}
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        try:
            with open("/proc/%s/stat" % name, "rb") as handle:
                fields = handle.read().rsplit(b")", 1)[1].split()
        except (FileNotFoundError, ProcessLookupError):
            continue  # The process ended during the scan.
        table[int(name)] = Proc(int(fields[1]), fields[19], int(fields[21]) * page, fields[0] in b"ZX", False)
    return table


def output(args, limit):
    """The (pid, output) of one command. A TimeoutExpired when it takes more than `limit` seconds."""
    child = subprocess.Popen(args, env=dict(os.environ, LC_ALL="C"), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        return child.pid, child.communicate(timeout=limit)[0]
    except subprocess.TimeoutExpired:
        child.kill()  # Guard.reap() collects it. A wait here could hang too.
        raise


def mac_table(marker, limit):
    ps, listed = output(["ps", "-axEww", "-o", "pid=,ppid=,rss=,stat=,lstart=,command="], limit)
    table = {}
    for line in listed.splitlines():
        fields = line.split(None, 9)
        # The ps is a child of the guard, and it is not of the run.
        if len(fields) >= 9 and int(fields[0]) != ps:
            table[int(fields[0])] = Proc(int(fields[1]), b" ".join(fields[4:9]), int(fields[2]) * 1024,
                                         fields[3].startswith(b"Z"), marker.encode() in fields[-1])
    return table


def read_table(marker, limit):
    """Each process of the machine, by pid."""
    table = linux_table() if LINUX else mac_table(marker, limit)
    if os.getpid() not in table:
        raise OSError("the process table does not hold this process")
    return table


def available(limit):
    """The memory in bytes that the machine has left."""
    if LINUX:
        with open("/proc/meminfo") as handle:
            return int(re.search(r"^MemAvailable:\s+(\d+) kB", handle.read(), re.M).group(1)) * 1024
    text = output(["vm_stat"], limit)[1].decode()
    pages = [int(re.search(r"^Pages %s:\s+(\d+)" % kind, text, re.M).group(1))
             for kind in ("free", "inactive", "speculative")]
    return sum(pages) * int(re.search(r"page size of (\d+)", text).group(1))


# --- the rules ----------------------------------------------------------------

def members(table, root, known):
    """The (pid, start time) of each live process of the run, never the root or pid 1.

    `known` holds the pairs of an earlier table. A pair with another start time is
    a reused pid, and does not count.
    """
    children = collections.defaultdict(list)
    for pid, proc in table.items():
        children[proc.ppid].append(pid)
    todo = [root] + [pid for pid, start in known if pid in table and table[pid].start == start]
    todo += [pid for pid, proc in table.items() if proc.marked]
    seen = set()
    while todo:
        pid = todo.pop()
        if pid not in seen and pid > 1:
            seen.add(pid)
            todo += children[pid]
    return {(pid, table[pid].start) for pid in seen if pid != root and pid in table and not table[pid].zombie}


def memory_stop(rss, first, left):
    """The reason to stop a run that holds more memory than the machine has left, else None.

    The run holds the smaller of two figures. The sum of the resident memory
    counts a shared page once for each process. The fall of the available memory
    since the first reading also counts what other programs took.
    """
    held = min(rss, first - left)
    if held > left:
        return "the run held %d MB and the machine had %d MB left" % (held >> 20, left >> 20)
    return None


# --- the guard ------------------------------------------------------------------

class Guard:
    def __init__(self, command, timeout, memory_rule, life):
        self.command, self.timeout, self.memory_rule, self.life = command, timeout, memory_rule, life
        self.limit = SAMPLE  # The time limit of one reading.
        self.first = None  # The first reading of the available memory.
        self.marker = "CREW_BOUNDED_RUN_" + uuid.uuid4().hex
        self.known = set()
        self.status = None  # The wait status of the command, once it ended.
        self.no_child = False
        self.shell = None

    def reap(self):
        """Collect each ended child, the adopted orphans included."""
        try:
            while True:
                pid, status = os.waitpid(-1, os.WNOHANG)
                if pid == 0:
                    return
                if self.shell and pid == self.shell.pid:
                    self.status = status
        except ChildProcessError:
            self.no_child = True

    def read(self, reader, *args):
        """One reading of the machine, or None. After a reading that was too late, the next ones get twice the time."""
        try:
            return reader(*args, self.limit)
        except subprocess.TimeoutExpired:
            self.limit *= 2
        except (OSError, AttributeError, LookupError, ValueError):
            pass
        return None

    def sample(self):
        """Read the members of the run. Return the reason to stop, or None. A failed reading stops nothing."""
        table = self.read(read_table, self.marker)
        if table is None:
            return None
        self.known = members(table, os.getpid(), self.known)
        left = self.read(available) if self.memory_rule else None
        if left is None:
            return None
        if self.first is None:
            self.first = left
        return memory_stop(sum(table[pid].rss for pid, _ in self.known), self.first, left)

    def watch(self):
        """Run the command. Return the reason that stopped it, or None when it ended by itself."""
        if LINUX and ctypes.CDLL(None).prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) != 0:
            return "this system gives no subreaper; the command did not start"
        start = time.monotonic()
        self.shell = subprocess.Popen(["/bin/sh", "-c", self.command], start_new_session=True,
                                      env=dict(os.environ, **{self.marker: "1"}))
        due = start
        while True:
            self.reap()
            if self.status is not None:
                return None
            now = time.monotonic()
            if self.timeout and now - start >= self.timeout:
                return "the time limit of %d s passed" % self.timeout
            if now >= due:
                why = self.sample()
                if why:
                    return why
                due = time.monotonic() + SAMPLE
            if select.select([self.life], [], [], 0.05)[0]:
                return "the caller went away"

    def end_all(self):
        """End every process of the run. Return (how many got a signal, how many refused it).

        It ends only when no process is left: a loop that gives up leaves a
        runaway with nothing to stop it.
        """
        ended = set()
        while True:
            self.reap()
            if LINUX and self.no_child:
                return len(ended), 0  # Every process of the run descends from the guard.
            table = self.read(read_table, self.marker)
            if table is None:  # That is not an empty table.
                time.sleep(0.01)
                continue
            self.known = members(table, os.getpid(), self.known)
            refused = set()
            for pid, start in self.known:
                try:
                    os.kill(pid, signal.SIGKILL)
                    ended.add((pid, start))
                except ProcessLookupError:
                    pass
                except PermissionError:
                    refused.add((pid, start))
            if self.known == refused and (refused or not LINUX):
                return len(ended), len(refused)
            time.sleep(0.01)

    def run(self):
        """Return the exit code and the lines to print."""
        why = "the guard failed"
        try:
            why = self.watch()
        finally:
            ended, refused = self.end_all()
        text = "bounded-run: %d processes refused the signal\n" % refused if refused else ""
        if why:
            return STOPPED, "bounded-run: stopped: %s; ended %d processes\n%s" % (why, ended, text)
        if ended:
            text += "bounded-run: ended %d processes that the command left\n" % ended
        code = os.waitstatus_to_exitcode(self.status)
        return 128 - code if code < 0 else code, text


# --- the front --------------------------------------------------------------------

def start_guard(command, timeout, memory_rule):
    """Start the guard outside the process tree of the front. Return (the life pipe, the result pipe)."""
    life_read, life_write = os.pipe()
    result_read, result_write = os.pipe()
    child = os.fork()
    if child:
        os.waitpid(child, 0)
        os.close(life_read)
        os.close(result_write)
        return life_write, result_read
    try:
        os.setsid()
        if os.fork() == 0:
            os.close(life_write)
            os.close(result_read)
            code, text = Guard(command, timeout, memory_rule, life_read).run()
            os.write(result_write, ("%d\n%s" % (code, text)).encode())
    except BrokenPipeError:
        pass  # The front is gone, and nobody reads the result.
    except BaseException:
        sys.excepthook(*sys.exc_info())
    finally:
        os._exit(0)


def main(argv):
    timeout, memory_rule = DEFAULT_TIMEOUT, True
    args = list(argv)
    while len(args) > 1:
        if args[0] == "--no-memory-rule":
            memory_rule = False
            del args[0]
        elif args[0] == "--timeout" and args[1].isdigit():
            timeout = int(args[1])
            del args[:2]
        else:
            break
    if len(args) != 1 or args[0].startswith("--"):
        sys.stderr.write(__doc__)
        return 2
    parent = os.getppid()
    _life, result = start_guard(args[0], timeout, memory_rule)
    while not select.select([result], [], [], SAMPLE)[0]:
        if os.getppid() != parent:
            return STOPPED  # The end of this process closes the life pipe.
    code, _, text = os.read(result, 65536).decode().partition("\n")
    if not code:
        code, text = STOPPED, "bounded-run: stopped: the guard ended with no result; processes of the run can be alive\n"
    sys.stderr.write(text)
    return int(code)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
