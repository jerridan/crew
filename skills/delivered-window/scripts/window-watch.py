#!/usr/bin/env python3
"""The watcher of a delivered run: no model, one process per run.

usage:
  window-watch.py start <record-dir> [--model <m>] [--start lean|full] [--poll <s>] [--quiet <s>] [--cap <s>]
  window-watch.py ensure <record-dir>
  window-watch.py claim <record-dir> --session <name>
  window-watch.py next <record-dir> --session <name>
  window-watch.py done <record-dir> --session <name> [--final]
  window-watch.py stop <record-dir> (--session <name> | --force)
  window-watch.py say (<record-dir> | --item <orchestrator>/<item>) --from <name> <text>
  window-watch.py status <record-dir>

`start` writes `run.window`, takes the first PR cursor, and starts the watcher
detached. The watcher polls the PR (and, after the merge, the deploy) every
`--poll` seconds, drops the events that need no model, queues the rest in
`<record>/window/pending.jsonl`, and moves the PR cursor on. A word that `say`
appends to the inbox moves there at the next `next` call, or at the next poll
while intake is on or a session is live.
`say` to a live session also prints its name and tab. When a live session
leaves a word unread and writes no record for `--cap` seconds, the watcher asks
the orchestrator to wake it. After the first
queued event it waits `--quiet` seconds with no new event (at most `--cap`
seconds), then starts one window session through the launcher, with every
queued event. One session holds the slot at a time.

On a goal run, a `merged` line with a deploy poll to follow queues nothing:
the watcher writes the orchestrator stage `merged` itself. A burst that holds
only close events (`deployed`, `no-deploy`, or `merged` under `Deploy: none`)
starts no session: the watcher runs `crew-step.py close`, then ends. A close
that fails starts one session with a `close-failed` event, and the watcher
writes `failed` itself when the close did not. It does not run the close again
after that session ends, and new events start sessions as before. A close that
a kill stopped goes on when the watcher starts again. `next`, `done` and `stop`
name the session that holds it. `ensure` restarts a watcher whose pid is dead.

Every `state.json` write goes through `crew-record.py`. The heartbeat and the
poll times live in `<record>/window/watcher.json`, never in `state.json`.
`record-format.md` owns the `run.window` fields.

Exit codes: 0 done, 1 any other failure, 2 usage, 3 a session name that does
not hold the slot, or a slot that is taken.

Tests name another poll script in WINDOW_WATCH_POLL, another launcher in
CREW_WINDOW_LAUNCHER, another crew-step.py in CREW_WINDOW_STEP, a stale cap in seconds in CREW_WINDOW_STALE, and a file in
CREW_WINDOW_TEST_HOLD that holds a tick at the archive of a done session.
"""

import argparse
import datetime
import fcntl
import json
import os
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parent.parent
RECORD_PY = SKILLS / "project-lead" / "scripts" / "crew-record.py"
WATCH_STEP = HERE / "watch-step.py"
ORCH_PY = os.environ.get("CREW_WINDOW_ORCH") or str(SKILLS / "orchestrator" / "scripts" / "crew-orch.py")
STEP_PY = os.environ.get("CREW_WINDOW_STEP") or str(SKILLS / "project-lead" / "scripts" / "crew-step.py")
POLL = os.environ.get("WINDOW_WATCH_POLL") or str(HERE / "pr-watch.sh")
LAUNCHER = os.environ.get("CREW_WINDOW_LAUNCHER") or str(SKILLS / "orchestrator" / "scripts" / "launcher.py")
# The launcher's window call: the helper timeout (120 s), the default wait for
# a claude process (60 s) and the bounded terminal steps fit in it.
LAUNCH_TIMEOUT = 300
ASK_TIMEOUT = 60
SIGNAL_AT = 3  # failed launches in a row
STALE_DEFAULT = 4 * 3600
SCRIPT = Path(os.path.abspath(__file__))

# The kinds `watch-step.py ack` knows. Every other line stays out of the ack.
ACK_KINDS = ("review", "review-comment", "comment", "check", "push", "ready", "merged", "queued",
             "dequeued", "closed", "conflict", "dismissed", "deployed", "no-deploy", "deploy-failed",
             "deploy-timeout")
# The status lines of the poll: the ack reads them, and no session starts for one.
STATUS_PREFIXES = ("isDraft=", "mergeable=")
DEPLOY_KINDS = ("deployed", "no-deploy", "deploy-failed", "deploy-timeout", "closed")
NO_SESSION_KINDS = ("queued",)
# The deploy lines that are the ship word. A `merged` line is one too, under `Deploy: none`.
CLOSE_DEPLOY_KINDS = ("deployed", "no-deploy")


class Usage(Exception):
    pass


class Fail(Exception):
    pass


class Refused(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Usage(message)


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(message):
    print(f"{now()} {message}", flush=True)


# -- the record -------------------------------------------------------------


def record_dir(text):
    record = Path(text)
    if not (record / "state.json").is_file():
        raise Fail(f"no state.json in {text}; pass the record directory")
    return Path(os.path.abspath(text))


def load(record):
    try:
        return json.loads((record / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Fail(f"cannot read {record}/state.json: {exc}")


def win_of(state):
    return (state.get("run") or {}).get("window") or {}


def rec_set(record, dotted, value):
    done = subprocess.run([sys.executable, str(RECORD_PY), str(record), "run", "set", f"window.{dotted}",
                           json.dumps(value)], capture_output=True, text=True)
    if done.returncode != 0:
        raise Fail(f"crew-record.py run set window.{dotted} failed: {(done.stderr or done.stdout).strip()}")


def rec_run_set(record, dotted, value):
    done = subprocess.run([sys.executable, str(RECORD_PY), str(record), "run", "set", dotted, json.dumps(value)],
                          capture_output=True, text=True)
    if done.returncode != 0:
        raise Fail(f"crew-record.py run set {dotted} failed: {(done.stderr or done.stdout).strip()}")


def rec_sets(record, writes):
    """Several `run set` writes in one atomic crew-record.py call."""
    cmd = [sys.executable, str(RECORD_PY), str(record)]
    for i, (dotted, value) in enumerate(writes):
        cmd += (["--then"] if i else []) + ["run", "set", dotted, json.dumps(value)]
    done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode != 0:
        raise Fail(f"crew-record.py run set {', '.join(w[0] for w in writes)} failed: "
                   f"{(done.stderr or done.stdout).strip()}")


def is_review(state):
    return (state.get("run") or {}).get("kind") == "review"


def wdir(record):
    path = record / "window"
    path.mkdir(exist_ok=True)
    return path


class Lock:
    """One lock for the pending file, the slot, the event files and `watcher.json`."""

    def __init__(self, record):
        self.path = wdir(record) / ".lock"

    def __enter__(self):
        self.fh = self.path.open("a")
        fcntl.flock(self.fh, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        self.fh.close()


def wj_read(record):
    try:
        return json.loads((wdir(record) / "watcher.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def wj_write(record, data):
    """Write the watcher's marks. `inbox_offset` on disk wins: `take_inbox` owns it."""
    with Lock(record):
        disk = wj_read(record)
        if "inbox_offset" in disk:
            data["inbox_offset"] = disk["inbox_offset"]
        wj_dump(record, data)


def wj_dump(record, data):
    path = wdir(record) / "watcher.json"
    tmp = path.with_name(f"watcher.json.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def read_lines(path):
    try:
        return [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    except OSError:
        return []


def write_lines(path, lines):
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        fh.write("".join(l + "\n" for l in lines))
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def append_lines(path, lines):
    with path.open("a", encoding="utf-8") as fh:
        fh.write("".join(l + "\n" for l in lines))
        fh.flush()
        os.fsync(fh.fileno())


def take_inbox(record):
    """Move the new inbox words to the pending file. Return their count. The caller holds the Lock.

    A kill between the two writes leaves the words in the pending file, so the next call skips them.
    """
    wj = wj_read(record)
    offset = int(wj.get("inbox_offset") or 0)
    try:
        with (wdir(record) / "inbox.jsonl").open("rb") as fh:
            fh.seek(offset)
            chunk = fh.read()
    except OSError:
        return 0
    cut = chunk.rfind(b"\n") + 1
    if not cut:
        return 0
    pending = wdir(record) / "pending.jsonl"
    held = set(read_lines(pending))
    fresh = []
    for raw in chunk[:cut].decode("utf-8", "replace").split("\n"):
        if not raw.strip() or raw in held:
            continue
        try:
            json.loads(raw)
        except ValueError:
            print(f"{now()} skipped an unreadable inbox line: {raw[:80]}", file=sys.stderr, flush=True)
            continue
        fresh.append(raw)
    if fresh:
        append_lines(pending, fresh)
    wj["inbox_offset"] = offset + cut
    wj_dump(record, wj)
    return len(fresh)


def pid_alive(pid):
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    ps = subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True)
    if ps.returncode != 0:
        return False
    return "window-watch" in ps.stdout or not ps.stdout.strip()


def event(source, line, sender=None):
    return json.dumps({"at": now(), "source": source, "line": line, "from": sender})


# -- the model, from the flag or the standing instructions ------------------


def section_text(path, title):
    if not path or not Path(path).is_file():
        return None
    inside = False
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        if re.match(r"^#{1,6}\s*", raw):
            if inside:
                return None
            inside = bool(re.fullmatch(r"#{1,6}\s*" + re.escape(title) + r"\s*", raw.strip(), re.I))
            continue
        if inside and raw.strip():
            return raw.strip().strip("`").strip() or None
    return None


def resolve_model(state, flag):
    if flag:
        return flag
    si = (state.get("run") or {}).get("standing_instructions") or {}
    for key in ("repo", "machine"):
        found = section_text(si.get(key), "window model")
        if found:
            return found
    return "opus"


def resolve_start(state, flag):
    """lean or full: the flag, else the section `Window start` (repo file,
    then machine file; a value that is neither is ignored), else full."""
    if flag:
        return flag
    si = (state.get("run") or {}).get("standing_instructions") or {}
    for key in ("repo", "machine"):
        found = (section_text(si.get(key), "window start") or "").lower()
        if found in ("lean", "full"):
            return found
    return "full"


# -- commands ---------------------------------------------------------------


def spawn(record):
    (wdir(record) / "stop-now").unlink(missing_ok=True)
    log_file = (wdir(record) / "watcher.log").open("a")
    proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "_loop", str(record)],
                            stdin=subprocess.DEVNULL, stdout=log_file, stderr=log_file,
                            start_new_session=True, close_fds=True)
    log_file.close()
    rec_set(record, "watcher", {"pid": proc.pid, "started_at": now()})
    return proc.pid


def cmd_start(a):
    record = record_dir(a.record)
    state = load(record)
    w = win_of(state)
    pid = (w.get("watcher") or {}).get("pid")
    if pid_alive(pid):
        if w.get("intake") is False:
            rec_set(record, "intake", True)
            print("intake on")
        else:
            print("already running")
        return 0
    wdir(record)
    for name in ("pending.jsonl", "inbox.jsonl", "watcher.log"):
        (record / "window" / name).touch()
    rec_set(record, "model", resolve_model(state, a.model))
    rec_set(record, "start", resolve_start(state, a.start))
    rec_set(record, "poll", a.poll)
    rec_set(record, "quiet", a.quiet)
    rec_set(record, "cap", a.cap)
    rec_set(record, "intake", True)
    for key, default in (("session", None), ("sessions", []), ("awaiting", None)):
        if key not in w:
            rec_set(record, key, default)
    own = w.get("own") or {}
    rec_set(record, "own", {"pushes": own.get("pushes") or [], "ready": own.get("ready") or []})
    cursor = subprocess.run([sys.executable, str(WATCH_STEP), "cursor", str(record)], capture_output=True, text=True)
    if cursor.returncode != 0:
        raise Fail(f"the first cursor failed: {cursor.stderr.strip()}")
    print(f"started pid {spawn(record)}")
    return 0


def cmd_ensure(a):
    record = record_dir(a.record)
    state = load(record)
    w = win_of(state)
    if not w:
        raise Fail("run.window is absent; run window-watch.py start first")
    closing = (w.get("close") or {}) and not (w.get("close") or {}).get("ended_at")
    if (state.get("run") or {}).get("run_state") == "complete" and not closing:
        print("complete")
        return 0
    if pid_alive((w.get("watcher") or {}).get("pid")):
        print("alive")
        return 0
    wdir(record)
    spawn(record)
    print("restarted")
    return 0


def holder(record, name, allow_done=False):
    sess = win_of(load(record)).get("session")
    ok = ("live", "launching", "done") if allow_done else ("live", "launching")
    if not sess or sess.get("name") != name or sess.get("status") not in ok:
        raise Refused(f"session {name} does not hold the slot of {record.name}")
    return sess


def cmd_claim(a):
    record = record_dir(a.record)
    with Lock(record):
        w = win_of(load(record))
        sess = w.get("session")
        if sess and sess.get("status") in ("live", "launching"):
            raise Refused(f"the slot is held by {sess.get('name')}")
        if sess:
            archive(record, sess)
        n = len((win_of(load(record)).get("sessions") or [])) + 1
        events = f"events-{n}.jsonl"
        (wdir(record) / events).touch()
        rec_set(record, "session", {"name": a.session, "status": "live", "events": events, "handle": None,
                                    "session_id": None, "claimed": True, "started_at": now(), "stale_at": None})
    print(f"claimed {a.session}")
    return 0


def cmd_next(a):
    record = record_dir(a.record)
    with Lock(record):
        sess = holder(record, a.session)
        take_inbox(record)
        pending = wdir(record) / "pending.jsonl"
        lines = read_lines(pending)
        if lines:
            append_lines(wdir(record) / sess["events"], lines)
            write_lines(pending, [])
    for line in lines:
        print(line)
    return 0


def cmd_done(a):
    record = record_dir(a.record)
    sess = holder(record, a.session, allow_done=True)
    if sess.get("status") == "done":
        print("done")
        return 0
    if a.final:
        rec_set(record, "session.final", True)
    rec_set(record, "session.ended_at", now())
    rec_set(record, "session.status", "done")
    print("done")
    return 0


def cmd_stop(a):
    record = record_dir(a.record)
    if a.force:
        rec_set(record, "intake", False)
        (wdir(record) / "stop-now").touch()
        print("stopping")
        return 0
    if not a.session:
        raise Usage("stop needs --session <name> or --force")
    holder(record, a.session)
    rec_set(record, "intake", False)
    print("intake off")
    return 0


def record_root():
    return Path(os.environ.get("CREW_RECORD_ROOT") or os.path.expanduser("~/.claude/crew"))


def find_item(item):
    orch, _, item_id = item.partition("/")
    if not orch or not item_id:
        raise Usage("--item takes <orchestrator>/<item>")
    for path in sorted(record_root().glob("*/state.json")):
        try:
            o = (json.loads(path.read_text(encoding="utf-8")).get("run") or {}).get("orchestrator") or {}
        except (OSError, ValueError):
            continue
        if str(o.get("name")) == orch and str(o.get("item")) == item_id:
            return path.parent
    raise Fail(f"no record has run.orchestrator {item}")


def cmd_say(a):
    rest = list(a.rest)
    if a.item:
        record = find_item(a.item)
        text = " ".join(rest)
    else:
        if not rest:
            raise Usage("say needs a record dir or --item")
        record = record_dir(rest[0])
        text = " ".join(rest[1:])
    if not a.sender:
        raise Usage("say needs --from <name>")
    if not text.strip():
        raise Usage("say needs the text of the word")
    append_lines(wdir(record) / "inbox.jsonl", [event("inbox", text, a.sender)])
    print("said")
    sess = win_of(load(record)).get("session") or {}
    if sess.get("status") == "live":
        tab = f" in tab {sess['handle']}" if sess.get("handle") else ""
        print(f"window session {sess.get('name')} is live{tab}: tell it to run next")
    return 0


def cmd_status(a):
    record = record_dir(a.record)
    w = win_of(load(record))
    wj = wj_read(record)
    pid = (w.get("watcher") or {}).get("pid")
    print("watcher: " + (f"pid {pid} {'alive' if pid_alive(pid) else 'dead'}" if pid else "none"))
    print(f"heartbeat: {wj.get('heartbeat_at') or 'none'}")
    print(f"intake: {'off' if w.get('intake') is False else 'on'}")
    print(f"model: {w.get('model')}")
    print(f"start: {w.get('start') or 'full'}")
    sess = w.get("session")
    print("session: " + (f"{sess.get('name')} {sess.get('status')} {sess.get('handle')}" if sess else "none"))
    if sess and sess.get("stale_at"):
        print(f"stale_at: {sess['stale_at']}")
    print(f"pending: {len(read_lines(wdir(record) / 'pending.jsonl'))}")
    print(f"sessions: {len(w.get('sessions') or [])}")
    return 0


# -- the watcher process ----------------------------------------------------


def run_poll(record, mode):
    done = subprocess.run(["bash", POLL, str(record), mode], capture_output=True, text=True, timeout=300)
    if done.returncode != 0:
        log(f"poll {mode} failed ({done.returncode}): {done.stderr.strip()[:300]}")
        return []
    return [l.strip() for l in done.stdout.splitlines() if l.strip()]


def needs_session(line, win, wj):
    """The filter of D2. Returns (keep, consumed one own ready flip)."""
    parts = line.split()
    kind = parts[0] if parts else ""
    if kind in NO_SESSION_KINDS or kind.startswith(STATUS_PREFIXES):
        return False, False
    own = win.get("own") or {}
    if kind == "push" and len(parts) > 1:
        sha = parts[1]
        if any(p and (sha.startswith(p) or p.startswith(sha)) for p in own.get("pushes") or []):
            return False, False
    if kind == "ready":
        if len(own.get("ready") or []) > int(wj.get("ready_consumed") or 0):
            return False, True
        return True, False
    return True, False


def archive(record, sess):
    w = win_of(load(record))
    sessions = list(w.get("sessions") or [])
    if not any(s.get("name") == sess.get("name") for s in sessions):
        sessions.append({k: sess.get(k) for k in ("name", "events", "handle", "session_id", "started_at", "ended_at")})
        rec_set(record, "sessions", sessions)
    rec_set(record, "session", None)


def launcher_cmd():
    return [sys.executable, LAUNCHER] if LAUNCHER.endswith(".py") else [LAUNCHER]


def close_tab(handle):
    if not handle:
        return
    done = subprocess.run(launcher_cmd() + ["stop", handle], capture_output=True, text=True, timeout=120)
    if done.returncode != 0:
        log(f"launcher stop {handle} failed ({done.returncode}): {done.stderr.strip()[:300]}")


def prompt_text(record, name, events):
    w = record
    return (
        f"You are the window session {name} of one delivered run.\n"
        f"Run the crew:delivered-window skill now. Its inputs are:\n"
        f"- the record dir: {w}\n"
        f"- the event file: {events}\n"
        f"Your session name for window-watch.py is {name}.\n"
        f"The facts of the run come only from {w}/charter.md, {w}/state.json, {w}/handover.md, "
        f"the last entries of {w}/decisions.md that you need, and the event file. "
        f"Read only the instruction files that the skill's table \"What to read for your events\" names "
        f"for the events you have, and read the repo and the PR as the skill says.\n"
        f"The watcher script is {SCRIPT}. Run it as: python3 {SCRIPT} <subcommand> {w} --session {name}.\n"
        f"Write every decision and fact to the record before you end. "
        f"Run its done subcommand as the last step.\n"
    )


def launch(record, name, find_first, wj, poll):
    """Start or recover the tab of a launching session. Never raises."""
    state = load(record)
    w = win_of(state)
    sess = w.get("session") or {}
    handle = session_id = None

    def failed(err):
        fails = int(wj.get("launch_fails") or 0) + 1
        wj["launch_fails"] = fails
        wj["next_launch_at"] = time.time() + min(fails, 10) * poll
        log(f"launch of {name} failed ({fails}): {err}")
        orch = run_orchestrator(state)
        if orch and fails >= SIGNAL_AT and not wj.get("launch_signaled"):
            last = (err.splitlines() or ["no error line"])[-1]
            text = (f"The window session {name} of this item did not start {fails} times in a row. "
                    f"Last error: {last}. Log: {wdir(record) / 'watcher.log'}. The watcher goes on trying.")
            wj["launch_signaled"] = ask_orch(orch, text)

    if find_first:
        try:
            done = subprocess.run(launcher_cmd() + ["find", name], capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError) as e:
            # A session of this name can be open, so no window call follows.
            return failed(f"launcher find failed: {e}")
        found = [l.split()[0] for l in done.stdout.splitlines() if l.strip()] if done.returncode == 0 else []
        if found:
            handle = found[0]
            log(f"found the tab {handle} of {name}")
    if not handle:
        run = state.get("run") or {}
        cwd = run.get("repo")
        n = re.search(r"-w(\d+)$", name)
        prompt = wdir(record) / f"prompt-{n.group(1) if n else '0'}.md"
        if not cwd:
            return failed("run.repo is missing")
        if not prompt.is_file():
            return failed(f"{prompt} is missing")
        cmd = launcher_cmd() + ["window", "--name", name, "--cwd", cwd, "--prompt-file", str(prompt),
                                "--model", str(w.get("model") or "opus")]
        if w.get("start") == "lean":
            cmd.append("--lean")
        try:
            done = subprocess.run(cmd, capture_output=True, text=True, timeout=LAUNCH_TIMEOUT)
            out = json.loads(done.stdout.strip().splitlines()[-1]) if done.returncode == 0 and done.stdout.strip() else None
        except (OSError, subprocess.SubprocessError, ValueError, IndexError):
            done, out = None, None
        if not out or not out.get("tab"):
            return failed(done.stderr.strip()[:300] if done is not None else "no answer")
        handle, session_id = out["tab"], out.get("session_id")
    rec_set(record, "session.handle", handle)
    rec_set(record, "session.session_id", session_id)
    rec_set(record, "session.status", "live")
    wj["activity_at"] = time.time()
    wj["launch_fails"] = 0
    wj["launch_signaled"] = False
    wj["next_launch_at"] = None
    log(f"session {name} is live at {handle}")


def start_session(record, wj, poll, extra=None, failed=False):
    """Start one session with the pending lines and `extra`.

    With `failed`, the slot and `run.window.close.failed.session` are one write,
    so a restart hands one close failure to one session only.
    """
    with Lock(record):
        w = win_of(load(record))
        if w.get("session"):
            return
        pending_path = wdir(record) / "pending.jsonl"
        lines = read_lines(pending_path) + list(extra or [])
        if not lines:
            return
        n = len(w.get("sessions") or []) + 1
        name = f"{load(record).get('goal_slug') or record.name}-w{n}"
        events = f"events-{n}.jsonl"
        write_lines(wdir(record) / events, lines)
        (wdir(record) / f"prompt-{n}.md").write_text(prompt_text(record, name, wdir(record) / events),
                                                    encoding="utf-8")
        slot = {"name": name, "status": "launching", "events": events, "handle": None,
                "session_id": None, "started_at": now(), "stale_at": None}
        if failed:
            rec_sets(record, [("window.session", slot), ("window.close.failed.session", name)])
        else:
            rec_set(record, "session", slot)
        write_lines(pending_path, [])
        wj["first_event_at"] = wj["last_event_at"] = None
    # The count and the signal belong to one window session.
    wj["launch_fails"] = 0
    wj["launch_signaled"] = False
    log(f"starting {name} with {len(lines)} event(s)")
    launch(record, name, False, wj, poll)


def test_hold():
    """Test only: CREW_WINDOW_TEST_HOLD names a file. While it exists, the tick waits here."""
    path = os.environ.get("CREW_WINDOW_TEST_HOLD")
    if path and os.path.exists(path):
        Path(path + ".waiting").touch()
        end = time.time() + 15
        while os.path.exists(path) and time.time() < end:
            time.sleep(0.1)


def stale_cap():
    try:
        return int(os.environ.get("CREW_WINDOW_STALE") or STALE_DEFAULT)
    except ValueError:
        return STALE_DEFAULT


def state_mtime(record):
    try:
        return (record / "state.json").stat().st_mtime
    except OSError:
        return 0.0


def run_orchestrator(state):
    return (state.get("run") or {}).get("orchestrator")


def ask_orch(orch, text):
    """Ask the orchestrator of the run. True when the send succeeded. Never
    raises: a send that fails or hangs must not stop the watcher."""
    cmd = [ORCH_PY, "--orch", str(orch.get("name")), "ask", str(orch.get("item")), text]
    try:
        done = subprocess.run(([sys.executable] if ORCH_PY.endswith(".py") else []) + cmd,
                              capture_output=True, text=True, timeout=ASK_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as e:
        log(f"the question to the orchestrator failed: {e}")
        return False
    if done.returncode != 0:
        log(f"the question to the orchestrator failed ({done.returncode}): {done.stderr.strip()[:300]}")
    return done.returncode == 0


def check_stale(record, state, sess, wj):
    """The clock is the last write that the watcher did not make, or the launch."""
    if sess.get("stale_at"):
        return
    if wj.get("activity_at") is None:
        wj["activity_at"] = time.time()
        return
    idle = time.time() - wj["activity_at"]
    if idle < stale_cap():
        return
    rec_set(record, "session.stale_at", now())
    log(f"the session {sess.get('name')} wrote no record for {int(idle)} s and its tab did not end: it is stale")
    orch = run_orchestrator(state)
    if orch:
        text = f"The window session {sess.get('name')} of this item is stale: its tab {sess.get('handle')} wrote no record for {int(idle)} seconds."
        ask_orch(orch, text)


def said_before(raw, limit):
    """True for an inbox word whose `at` time is `limit` or earlier."""
    try:
        e = json.loads(raw)
        at = datetime.datetime.strptime(e["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    except (ValueError, KeyError, TypeError):
        return False
    return e.get("source") == "inbox" and at.timestamp() <= limit


def check_unread(record, state, sess, wj):
    """One ask for each word that a silent live session left unread for `cap` seconds."""
    cap = int(win_of(state).get("cap") or 600)
    pending = read_lines(wdir(record) / "pending.jsonl")
    asked = [l for l in wj.get("asked_words") or [] if l in pending]
    wj["asked_words"] = asked
    limit = time.time() - cap
    due = [l for l in pending if l not in asked and said_before(l, limit)]
    if not due or (wj.get("activity_at") or time.time()) > limit:
        return
    name, handle = sess.get("name"), sess.get("handle")
    orch = run_orchestrator(state)
    if orch:
        tab = f" (tab {handle})" if handle else ""
        text = (f"The window session {name} of this item{tab} left a word unread for {cap} seconds. "
                f"Send it one message with SendMessage: run window-watch.py next now.")
        if not ask_orch(orch, text):
            log("the ask for an unread word failed, retried on the next tick")
            return
    log(f"the session {name} left a word unread for {cap} s")
    wj["asked_words"] = asked + due


def collect(record, state, wj):
    """Poll the PR and the deploy. Returns the events to queue and the lines to ack."""
    w = win_of(state)
    events, ack = [], []
    run = state.get("run") or {}
    if not wj.get("merged_seen") and not wj.get("closed_seen"):
        for line in run_poll(record, "once"):
            ack.append(line)
            keep, ready = needs_session(line, w, wj)
            if ready:
                wj["ready_consumed"] = int(wj.get("ready_consumed") or 0) + 1
            if keep:
                events.append(("pr", line))
    deploy = run.get("deploy")
    if wj.get("merged_seen") and isinstance(deploy, dict) and not deploy.get("ended") and not wj.get("deploy_done"):
        for line in run_poll(record, "deploy-once"):
            events.append(("deploy", line))
    return events, ack


def section_lines(path, title):
    """The lines under the `## <title>` heading of a file, or None."""
    if not path or not Path(path).is_file():
        return None
    inside, found = False, None
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        if re.match(r"^#{1,6}\s", raw):
            if inside:
                break
            inside = bool(re.fullmatch(r"#{1,6}\s*" + re.escape(title) + r"\s*", raw.strip(), re.I))
            if inside:
                found = []
            continue
        if inside:
            found.append(raw)
    return found


def parse_deploy(lines):
    """The `Deploy` lines as {mode, environment, workflow, timeout}, or None when empty."""
    d = {}
    for raw in lines:
        text = raw.strip().lstrip("-*").strip().strip("`").strip()
        if text.lower() in ("none", "manual"):
            d["mode"] = text.lower()
            continue
        m = re.fullmatch(r"(environment|workflow|timeout)\s*:\s*(.+)", text, re.I)
        if m:
            d[m.group(1).lower()] = m.group(2).strip().strip("`")
    return d or None


def resolve_deploy(state, record):
    """The winning `Deploy` and its source, by the one order of the standing instructions.

    The charter holds a `Deploy: <value>` line only when the principal gave one at
    launch. Then come the repo file and the machine file. No section is `("default", None)`.
    """
    try:
        text = (record / "charter.md").read_text(encoding="utf-8")
    except OSError:
        text = ""
    values = [m.group(1) for m in re.finditer(r"^Deploy:\s*(.+)$", text, re.M)]
    if values:
        d = parse_deploy(re.split(r"[;,]", values[-1]))
        if d:
            return "charter", d
    si = (state.get("run") or {}).get("standing_instructions") or {}
    for key in ("repo", "machine"):
        lines = section_lines(si.get(key), "Deploy")
        d = parse_deploy(lines) if lines is not None else None
        if d:
            return key, d
    return "default", None


def setup_deploy(record):
    source, d = resolve_deploy(load(record), record)
    if d and d.get("mode") in ("none", "manual"):
        log(f"Deploy {d['mode']} from {source}: no deploy poll")
        return
    cmd = [sys.executable, str(WATCH_STEP), "deploy", str(record), "--source", source, "--setup-only"]
    for flag, key in (("--environment", "environment"), ("--workflow", "workflow"), ("--timeout", "timeout")):
        value = (d or {}).get(key)
        if value is None:
            continue
        if key == "timeout" and not (value.isdigit() and int(value) > 0):
            log(f"Deploy timeout {value!r} is not a positive integer: left out")
            continue
        cmd += [flag, value]
    done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode != 0:
        log(f"deploy setup failed: {done.stderr.strip()[:300]}")


def deploy_mode(record, state):
    """`none`, `manual`, or `poll` when a deploy poll follows the merge."""
    _, d = resolve_deploy(state, record)
    return (d or {}).get("mode") or "poll"


def drop_merge(record, state, e):
    """A goal run's `merged` line with a deploy poll to follow starts no session."""
    parts = e[1].split()
    return (e[0] == "pr" and parts[:1] == ["merged"] and not is_review(state)
            and deploy_mode(record, state) == "poll")


def merged_stage(record, state):
    """Write the stage `merged` of a goal run with a deploy poll, once, and mark it in the record."""
    run = state.get("run") or {}
    w = win_of(state)
    orch = run.get("orchestrator")
    if (not orch or not w.get("merged_seen") or w.get("merged_stage_at") or w.get("close") or is_review(state)
            or deploy_mode(record, state) != "poll"):
        return
    done = subprocess.run(([sys.executable] if ORCH_PY.endswith(".py") else []) + [ORCH_PY, "--orch", str(orch.get("name")), "stage", str(orch.get("item")), "merged"],
                          capture_output=True, text=True)
    if done.returncode != 0:
        log(f"the stage merged failed, retried on the next tick: {(done.stderr or done.stdout).strip()[:300]}")
        return
    rec_set(record, "merged_stage_at", now())
    log("wrote the stage merged")


def close_word(record, state, raw):
    """The word of a close event line in the pending file, or None."""
    try:
        e = json.loads(raw)
    except ValueError:
        return None
    kind = (e.get("line") or "").split()[:1]
    kind = kind[0] if kind else ""
    if e.get("source") == "deploy" and kind in CLOSE_DEPLOY_KINDS:
        return kind
    if e.get("source") == "pr" and kind == "merged" and deploy_mode(record, state) == "none":
        return "merged"
    return None


def run_close(record, word, wj, poll):
    """Run `crew-step.py close`. Return True when the close ended and the watcher exits."""
    cmd = ([sys.executable] if STEP_PY.endswith(".py") else []) + [STEP_PY, "close", str(record)]
    if word:
        cmd += ["--word", word]
    log(f"close: {' '.join(cmd[-3:]) if word else 'the rest of the close'}")
    done = subprocess.run(cmd, capture_output=True, text=True)
    for line in done.stdout.splitlines():
        if line.startswith(("ok ", "FAIL ")):
            log(line)
    if done.returncode == 0:
        with Lock(record):
            write_lines(wdir(record) / "pending.jsonl", [])
        rec_set(record, "watcher", None)
        log("the close ended: the watcher exits")
        return True
    held = win_of(load(record)).get("close") or {}
    if not held.get("failed"):
        # The close stopped and wrote no `failed`: record it here, so that one
        # session takes the failure and the next tick does not run the close again.
        fails = [line[len("FAIL "):] for line in done.stdout.splitlines() if line.startswith("FAIL ")]
        if fails:
            step, error = fails[-1].split(":", 1)[0].strip() or "close", fails[-1]
        else:
            text = (done.stderr or done.stdout).strip().splitlines()
            step, error = "close", text[0] if text else f"exit {done.returncode}"
        failed = {"step": step, "at": now(), "error": error, "session": None}
        if held:
            rec_set(record, "close.failed", failed)
        else:
            rec_set(record, "close", {"word": word, "started_at": now(), "done": [], "failed": failed,
                                      "ended_at": None})
        log(f"the close wrote no failed: the watcher wrote it, step {step}")
    start_failed(record, wj, poll)
    return False


def start_failed(record, wj, poll):
    failed = (win_of(load(record)).get("close") or {}).get("failed") or {}
    line = f"close-failed {failed.get('step')}: {failed.get('error')}"
    start_session(record, wj, poll, [event("watcher", line)], failed=True)


def after_queue(record, events, wj):
    """The writes that a queued line asks for: the merge, the close, the deploy end."""
    for e in events:
        parts = e[1].split()
        kind = parts[0] if parts else ""
        if e[0] == "pr" and kind == "merged" and not wj.get("merged_seen"):
            run = load(record).get("run") or {}
            if not isinstance(run.get("deploy"), dict):
                setup_deploy(record)
            rec_set(record, "merged_seen", parts[3] if len(parts) > 3 else now())
            wj["merged_seen"] = True
        elif e[0] == "pr" and kind == "closed":
            wj["closed_seen"] = True
        elif e[0] == "deploy" and kind in DEPLOY_KINDS:
            rec_run_set(record, "deploy.ended", kind)
            wj["deploy_done"] = True


def tick(record, ctx):
    state = load(record)
    w = win_of(state)
    poll = max(1, int(w.get("poll") or 60))
    ctx["poll"] = poll
    if (w.get("watcher") or {}).get("pid") != os.getpid():
        log("the record names another watcher: this one exits")
        return False
    wj = wj_read(record)
    # A write that the watcher did not make since its last tick is the session's.
    if wj.get("own_mtime") is not None and state_mtime(record) > wj["own_mtime"]:
        wj["activity_at"] = time.time()
    if (wdir(record) / "stop-now").exists():
        sess = w.get("session") or {}
        close_tab(sess.get("handle"))
        rec_set(record, "watcher", None)
        log("stopped by force")
        return False
    intake = w.get("intake") is not False
    if intake:
        seen, ack = collect(record, state, wj)
        events = [e for e in seen if not drop_merge(record, state, e)]
        if events:
            with Lock(record):
                append_lines(wdir(record) / "pending.jsonl", [event(*e) for e in events])
            wj["last_event_at"] = time.time()
            if not wj.get("first_event_at"):
                wj["first_event_at"] = wj["last_event_at"]
        known = [l for l in ack if l.split()[0] in ACK_KINDS or l.startswith(STATUS_PREFIXES)]
        if known:
            done = subprocess.run([sys.executable, str(WATCH_STEP), "ack", str(record)], input="\n".join(known) + "\n",
                                  capture_output=True, text=True)
            if done.returncode != 0:
                log(f"ack failed: {done.stderr.strip()[:300]}")
            for line in done.stdout.splitlines():
                if line.startswith("held: "):
                    log(line)
        after_queue(record, seen, wj)
    if intake or (w.get("session") or {}).get("status") == "live":
        with Lock(record):
            words = take_inbox(record)
        if words:
            wj["last_event_at"] = time.time()
            wj["first_event_at"] = wj.get("first_event_at") or wj["last_event_at"]
    merged_stage(record, load(record))
    wj["heartbeat_at"] = now()
    wj_write(record, wj)

    state = load(record)
    w = win_of(state)
    sess = w.get("session")
    closing = bool(w.get("close")) and not w["close"].get("ended_at")
    failed = w["close"].get("failed") if closing else None
    if sess and sess.get("status") == "done":
        close_tab(sess.get("handle"))
        test_hold()
        with Lock(record):
            # Read the slot again: a claim can land between the read above and the lock.
            now_sess = win_of(load(record)).get("session") or {}
            mine = now_sess.get("name") == sess.get("name") and now_sess.get("status") == "done"
            if mine:
                archive(record, sess)
        if not mine:
            log(f"session {sess.get('name')} left the slot already: nothing to archive")
        else:
            log(f"session {sess.get('name')} ended")
            if sess.get("final"):
                rec_set(record, "watcher", None)
                log("the final done: the watcher exits")
                return False
    elif sess and sess.get("status") == "launching":
        # Dedupe the pending file against the event file, which a crash can leave doubled.
        with Lock(record):
            seen = set(read_lines(wdir(record) / sess["events"]))
            pending = read_lines(wdir(record) / "pending.jsonl")
            left = [l for l in pending if l not in seen]
            if len(left) != len(pending):
                write_lines(wdir(record) / "pending.jsonl", left)
        if not wj.get("next_launch_at") or time.time() >= wj["next_launch_at"]:
            launch(record, sess["name"], True, wj, poll)
            wj_write(record, wj)
    elif sess and sess.get("status") == "live":
        check_stale(record, state, sess, wj)
        check_unread(record, state, sess, wj)
    elif not sess and closing and not failed:
        if run_close(record, None, wj, poll):
            return False
    elif not sess and closing and not failed.get("session"):
        start_failed(record, wj, poll)
    # A close whose failure session ended without the close: new events still start a session.
    elif not sess and intake:
        if not read_lines(wdir(record) / "pending.jsonl"):
            wj["first_event_at"] = wj["last_event_at"] = None
        elif not wj.get("first_event_at"):
            wj["first_event_at"] = wj["last_event_at"] = time.time()
        first, last = wj.get("first_event_at"), wj.get("last_event_at")
        quiet, cap = int(w.get("quiet") or 120), int(w.get("cap") or 600)
        if first and (time.time() - last >= quiet or time.time() - first >= cap):
            pending = read_lines(wdir(record) / "pending.jsonl")
            words = [close_word(record, state, l) for l in pending]
            if pending and not is_review(state) and not closing and all(words):
                wj["first_event_at"] = wj["last_event_at"] = None
                if run_close(record, words[-1], wj, poll):
                    return False
            else:
                start_session(record, wj, poll)
    wj["own_mtime"] = state_mtime(record)
    wj_write(record, wj)
    return True


def cmd_loop(a):
    record = Path(a.record)
    deadline = time.time() + 10
    while time.time() < deadline:
        pid = (win_of(load(record)).get("watcher") or {}).get("pid")
        if pid == os.getpid():
            break
        time.sleep(0.2)
    else:
        log("the record never named this process: exit")
        return 1
    ctx = {"poll": 60}
    log(f"the watcher runs, pid {os.getpid()}")
    while True:
        try:
            if not tick(record, ctx):
                return 0
        except Exception:
            log("tick failed: " + traceback.format_exc().strip().splitlines()[-1])
        time.sleep(ctx["poll"])


# -- the command line --------------------------------------------------------


def build():
    p = Parser(prog="window-watch.py")
    sub = p.add_subparsers(dest="cmd", required=True, parser_class=Parser)

    s = sub.add_parser("start")
    s.add_argument("record")
    s.add_argument("--model")
    s.add_argument("--start", choices=["lean", "full"])
    s.add_argument("--poll", type=int, default=60)
    s.add_argument("--quiet", type=int, default=120)
    s.add_argument("--cap", type=int, default=600)
    s.set_defaults(fn=cmd_start)
    for name, fn in (("ensure", cmd_ensure), ("status", cmd_status)):
        s = sub.add_parser(name)
        s.add_argument("record")
        s.set_defaults(fn=fn)
    for name, fn in (("claim", cmd_claim), ("next", cmd_next)):
        s = sub.add_parser(name)
        s.add_argument("record")
        s.add_argument("--session", required=True)
        s.set_defaults(fn=fn)
    s = sub.add_parser("done")
    s.add_argument("record")
    s.add_argument("--session", required=True)
    s.add_argument("--final", action="store_true")
    s.set_defaults(fn=cmd_done)
    s = sub.add_parser("stop")
    s.add_argument("record")
    s.add_argument("--session")
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_stop)
    s = sub.add_parser("say")
    s.set_defaults(fn=cmd_say)
    s = sub.add_parser("_loop")
    s.add_argument("record")
    s.set_defaults(fn=cmd_loop)
    return p


def say_args(argv):
    """`say` takes its flags and its text in any order, which argparse cannot do."""
    a = argparse.Namespace(fn=cmd_say, item=None, sender=None, rest=[])
    i = 0
    while i < len(argv):
        if argv[i] in ("--item", "--from"):
            if i + 1 >= len(argv):
                raise Usage(f"{argv[i]} needs a value")
            setattr(a, "item" if argv[i] == "--item" else "sender", argv[i + 1])
            i += 2
        else:
            a.rest.append(argv[i])
            i += 1
    return a


def main(argv):
    try:
        a = say_args(argv[1:]) if argv[:1] == ["say"] else build().parse_args(argv)
        return a.fn(a)
    except Usage as exc:
        print(f"window-watch.py: {exc}", file=sys.stderr)
        return 2
    except Refused as exc:
        print(f"window-watch.py: {exc}", file=sys.stderr)
        return 3
    except (Fail, OSError, subprocess.SubprocessError, ValueError, KeyError) as exc:
        print(f"window-watch.py: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
