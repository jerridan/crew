#!/bin/bash
# Seeded test of window-watch.py.
#
# usage: bash skills/delivered-window/scripts/test-window-watch.sh
#
# It builds records under a temp directory, puts a stub `gh` first in PATH,
# names a stub poll script in WINDOW_WATCH_POLL and a stub launcher in
# CREW_WINDOW_LAUNCHER, and runs the real window-watch.py, watch-step.py and
# crew-record.py. The poll interval, the quiet wait and the cap are 1, 2 and 5
# seconds. It starts no claude and makes no network call. It prints one line
# per check and exits 0 only when every check passes.

set -u
here=$(cd "$(dirname "$0")" && pwd)
WW="$here/window-watch.py"
export REC_PY="$here/../../project-lead/scripts/crew-record.py"
HOOK="$here/../../../hooks/session-end.py"
T=$(mktemp -d)
fails=0
total=0

kill_watchers() {
  for s in "$T"/records/*/state.json; do
    [ -e "$s" ] || continue
    pid=$(python3 -c 'import json,sys; w=(json.load(open(sys.argv[1])).get("run") or {}).get("window") or {}; print((w.get("watcher") or {}).get("pid") or "")' "$s" 2>/dev/null)
    [ -n "$pid" ] && kill -9 "$pid" 2>/dev/null
  done
}
cleanup() { kill_watchers; rm -rf "$T"; }
trap cleanup EXIT

export STUB_DIR="$T/stub"
export CREW_RECORD_ROOT="$T/records"
export HOME="$T/home"
export CREW_WINDOW_STALE=3600
mkdir -p "$T/bin" "$STUB_DIR" "$CREW_RECORD_ROOT" "$HOME" "$T/repo"
REPO="$T/repo"
RECS="$CREW_RECORD_ROOT"

cat > "$T/bin/gh" <<'STUB'
#!/bin/bash
D=$STUB_DIR
echo "$*" >> "$D/gh.log"
case "$*" in
  "api user"*) echo me; exit 0 ;;
  "pr view"*) cat "$D/pr.json"; exit 0 ;;
  "issue view"*|"issue close"*)
    # The state of issue <n> is the file issue-<n>, OPEN when absent; issue-fail-<n> fails each call.
    n=$3; [ -e "$D/issue-fail-$n" ] && { echo "gh: issue stub error" >&2; exit 1; }
    if [ "$2" = close ]; then echo CLOSED > "$D/issue-$n"; echo "Closed issue $n"; else cat "$D/issue-$n" 2>/dev/null || echo OPEN; fi
    exit 0 ;;
esac
exit 1
STUB
# The poll stub. `once` prints each line of <stub>/<record>/pr-lines. A line of
# a kind that the cursor remembers stays until the record's seen_ids holds its
# id; a `merged` or `closed` line stays for good, as the real poll prints it on
# every fire; every other line goes at once. `deploy-once` prints and drops
# each line of deploy-lines.
cat > "$T/poll.sh" <<'STUB'
#!/bin/bash
rec=$1; mode=$2; n=$(basename "$rec"); D=$STUB_DIR/$n
mkdir -p "$D"
echo "$mode" >> "$D/poll.log"
case "$mode" in
  once)
    f=$D/pr-lines
    mv "$f" "$f.snap" 2>/dev/null
    seen=$(python3 -c 'import json,sys; print(" ".join(str(i) for i in ((json.load(open(sys.argv[1])).get("run") or {}).get("watch") or {}).get("seen_ids", [])))' "$rec/state.json")
    if [ -e "$f.snap" ]; then
      while IFS= read -r line; do
        [ -n "$line" ] || continue
        # The real poll drops crew's own replies, which end in the pr-review marker.
        case "$line" in *'<!-- pr-review: '*) continue ;; esac
        kind=${line%% *}; id=${line#* }; id=${id%% *}
        case "$kind" in
          review|review-comment|comment|check|push)
            case " $seen " in *" $id "*) continue ;; esac
            echo "$line"; echo "$line" >> "$f" ;;
          merged|closed) echo "$line"; echo "$line" >> "$f" ;;
          *) echo "$line" ;;
        esac
      done < "$f.snap"
      rm -f "$f.snap"
    fi
    echo "isDraft=true" ;;
  deploy-once)
    f=$D/deploy-lines
    mv "$f" "$f.snap" 2>/dev/null && { cat "$f.snap"; rm -f "$f.snap"; } ;;
esac
exit 0
STUB
# The launcher stub: window, stop and find, each logged.
cat > "$T/launcher.sh" <<'STUB'
#!/bin/bash
D=$STUB_DIR
echo "$*" >> "$D/launcher.log"
case "$1" in
  window)
    name=''; pf=''; model=''; cwd=''
    while [ $# -gt 1 ]; do
      case "$2" in
        --name) name=$3 ;; --prompt-file) pf=$3 ;; --model) model=$3 ;; --cwd) cwd=$3 ;;
      esac
      shift
    done
    [ -e "$D/launch-fail-${name%-w*}" ] && { echo "launcher: tmux opened no window" >&2; exit 6; }
    [ -e "$D/launch-fail10-${name%-w*}" ] && { echo "launcher: no claude process started on the tab iterm2:X (tty ttys001) within 60 seconds" >&2; exit 10; }
    cp "$pf" "$D/prompt-$name.md"
    n=$(( $(cat "$D/pane-n" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$D/pane-n"
    printf '{"session_name": "%s", "model": "%s", "terminal": "tmux", "tab": "tmux:%%%s", "tab_group": "crew", "session_id": "uuid-%s", "cwd": "%s"}\n' "$name" "$model" "$n" "$n" "$cwd" ;;
  stop) echo "stopped $2" ;;
  find) cat "$D/find-$2" 2>/dev/null ;;
esac
exit 0
STUB
# A fake plugin tree for the close: copies of the real crew-step.py and
# crew-record.py, a stub spend.py and a stub crew-orch.py. CREW_WINDOW_STEP names
# its crew-step.py, and the close cases name its crew-orch.py in CREW_WINDOW_ORCH.
# The stub crew-orch.py logs to <stub>/orch-<orchestrator name>.log.
FP="$T/plugin/skills"
mkdir -p "$FP/project-lead/scripts" "$FP/orchestrator/scripts" "$FP/delivered-window/scripts"
cp "$here/../../project-lead/scripts/crew-step.py" "$here/../../project-lead/scripts/crew-record.py" "$FP/project-lead/scripts/"
cat > "$FP/project-lead/scripts/spend.py" <<'STUB'
import json, os, sys
open(os.path.join(os.environ["STUB_DIR"], "spend.log"), "a").write(json.dumps(sys.argv[1:]) + "\n")
print("written to state.json")
STUB
cat > "$FP/orchestrator/scripts/crew-orch.py" <<'STUB'
import os, sys
name = sys.argv[sys.argv.index("--orch") + 1] if "--orch" in sys.argv else "none"
# While <stub>/orch-fail-<name> exists, each call fails and logs to orch-<name>.fails.
if os.path.exists(os.path.join(os.environ["STUB_DIR"], "orch-fail-%s" % name)):
    open(os.path.join(os.environ["STUB_DIR"], "orch-%s.fails" % name), "a").write(" ".join(sys.argv[1:]) + "\n")
    sys.stderr.write("crew-orch: stub failure\n")
    sys.exit(1)
open(os.path.join(os.environ["STUB_DIR"], "orch-%s.log" % name), "a").write(" ".join(sys.argv[1:]) + "\n")
STUB
# A stub crew-step.py for a close that fails and writes no `failed`: it logs each
# call to step-nofail-<record>.log. With the file step-starts-<record>, it writes
# run.window.close on its first call, as a close whose `started` write passed;
# without it, it writes nothing. It prints an ok line, then the FAIL line of a
# failed record write.
cat > "$T/step-nofail.sh" <<'STUB'
#!/bin/bash
n=$(basename "$2")
echo "$*" >> "$STUB_DIR/step-nofail-$n.log"
echo "ok close: the stub writes no failed"
if [ -e "$STUB_DIR/step-starts-$n" ]; then
  [ "$(grep -c . "$STUB_DIR/step-nofail-$n.log")" = 1 ] && python3 "$REC_PY" "$2" run set window.close '{"word":"merged","started_at":"2026-01-01T00:00:01Z","done":[],"failed":null,"ended_at":null}' > /dev/null
  echo "FAIL close: stage-merged done: stub record failure"
else
  echo "FAIL close: started, word merged: stub record failure"
fi
exit 1
STUB
chmod +x "$T/step-nofail.sh"
export CREW_WINDOW_STEP="$FP/project-lead/scripts/crew-step.py"
ORCH_STUB="$FP/orchestrator/scripts/crew-orch.py"
chmod +x "$T/bin/gh" "$T/poll.sh" "$T/launcher.sh"
export PATH="$T/bin:$PATH"
export WINDOW_WATCH_POLL="$T/poll.sh"
export CREW_WINDOW_LAUNCHER="$T/launcher.sh"
printf '{"isDraft":true,"createdAt":"2026-01-01T00:00:00Z","headRefOid":"h1"}\n' > "$STUB_DIR/pr.json"
: > "$STUB_DIR/launcher.log"

chk() { # label got want
  total=$((total + 1))
  if [ "$2" = "$3" ]; then echo "ok   $1"; else
    fails=$((fails + 1)); echo "FAIL $1"; printf '     got:  %s\n     want: %s\n' "$2" "$3"
  fi
}
yes_if() { # label command...: ok when the command succeeds
  label=$1; shift
  if "$@" > /dev/null 2>&1; then chk "$label" yes yes; else chk "$label" no yes; fi
}
waitfor() { # seconds command: poll until it succeeds
  local end=$((SECONDS + $1)); shift
  while [ $SECONDS -lt $end ]; do eval "$@" > /dev/null 2>&1 && return 0; sleep 0.3; done
  return 1
}
# sj <record> <dotted path under run>: the JSON value, null when absent.
sj() {
  python3 - "$RECS/$1/state.json" "$2" <<'PY'
import json, sys
s = json.load(open(sys.argv[1])).get("run") or {}
for k in sys.argv[2].split("."):
    s = s.get(k) if isinstance(s, dict) else None
print(json.dumps(s, sort_keys=True))
PY
}
# polls <record>: how many polls the watcher has started.
polls() { awk 'END { print NR + 0 }' "$STUB_DIR/$1/poll.log" 2>/dev/null; }
# after_ticks <record>: wait until a whole tick starts after now. A tick reads the
# record before its poll, so a record write is safe from a stale read only when
# the second poll after it has started.
after_ticks() { local n; n=$(polls "$1"); waitfor 30 "[ \"\$(polls $1)\" -ge $((n + 2)) ]"; }
nwin() { awk -v p="window --name $1-w" 'index($0, p) == 1 { c++ } END { print c + 0 }' "$STUB_DIR/launcher.log" 2>/dev/null; }
nlines() { if [ -e "$1" ]; then grep -c . "$1"; else echo 0; fi; }
pid_of() { sj "$1" window.watcher.pid; }
alive() { [ -n "$1" ] && [ "$1" != null ] && kill -0 "$1" 2>/dev/null; }
rec() { python3 "$REC_PY" "$@"; }
emit() { printf '%s\n' "$2" >> "$STUB_DIR/$1/pr-lines"; }
emit_deploy() { printf '%s\n' "$2" >> "$STUB_DIR/$1/deploy-lines"; }
ww() { out=$(python3 "$WW" "$@" 2>"$T/err"); rc=$?; err=$(cat "$T/err"); }
TS=2026-01-01T00:00:01Z

# mkrec <name>: a delivered goal run with a PR, a charter and a hand-over brief.
mkrec() {
  mkdir -p "$STUB_DIR/$1"
  R="$RECS/$1"
  rec "$R" init "goal $1" "$1" "sid-$1" > /dev/null
  rec "$R" deliverable add '{"id":"deliverable-1","state":"pr-opened","pr_url":"https://github.com/o/r/pull/7"}' > /dev/null
  rec "$R" run set repo "\"$REPO\"" > /dev/null
  rec "$R" run state delivered > /dev/null
  echo "charter text" > "$R/charter.md"
  printf '# Handover\n\n## Findings not on GitHub\n\nnone\n' > "$R/handover.md"
}

# ---- start, the record fields, and a second start
mkrec main
R="$RECS/main"
ww start "$R" --poll 1 --quiet 2 --cap 5
chk 'start exits 0' "$rc" 0
P1=$(pid_of main)
yes_if 'start: run.window.watcher.pid is a live process' alive "$P1"
chk 'start: model defaults to opus' "$(sj main window.model)" '"opus"'
chk 'start: poll, quiet and cap are the flag values' "$(sj main window.poll) $(sj main window.quiet) $(sj main window.cap)" '1 2 5'
chk 'start: window.hold is absent and intake is true' "$(sj main window.hold) $(sj main window.intake)" 'null true'
chk 'start: session null, sessions empty, own empty, awaiting null' \
  "$(sj main window.session) $(sj main window.sessions) $(sj main window.own) $(sj main window.awaiting)" \
  'null [] {"pushes": [], "ready": []} null'
yes_if 'start: watcher.started_at is a stamp' python3 -c 'import json,sys,re; w=json.loads(sys.argv[1]); sys.exit(0 if re.fullmatch(r"20\d\d-.*Z", w["started_at"]) else 1)' "$(sj main window.watcher)"
yes_if 'start: the window directory has watcher.log, pending.jsonl and inbox.jsonl' \
  bash -c "[ -e '$R/window/watcher.log' ] && [ -e '$R/window/pending.jsonl' ] && [ -e '$R/window/inbox.jsonl' ]"
ww start "$R" --poll 1 --quiet 2 --cap 5
chk 'start on a live watcher prints already running, exits 0' "$out/$rc" 'already running/0'
chk 'start on a live watcher starts no second process' "$(pid_of main)" "$P1"

# ---- R3: every new field is written through crew-record.py and read back
rec "$R" run set window.awaiting '{"round":"r1","asked_at":"2026-01-01T00:00:00Z"}' > /dev/null
chk 'round trip: awaiting' "$(sj main window.awaiting)" '{"asked_at": "2026-01-01T00:00:00Z", "round": "r1"}'
rec "$R" run set window.awaiting null > /dev/null
rec "$R" run set window.own.pushes '["aaa1111"]' > /dev/null
chk 'round trip: own.pushes' "$(sj main window.own.pushes)" '["aaa1111"]'
rec "$R" run set window.own.ready '["2026-01-01T00:00:00Z"]' > /dev/null
chk 'round trip: own.ready' "$(sj main window.own.ready)" '["2026-01-01T00:00:00Z"]'
rec "$R" run set window.own.pushes '[]' > /dev/null
rec "$R" run set window.own.ready '[]' > /dev/null
rec "$R" run set window.model '"sonnet"' > /dev/null
chk 'round trip: model' "$(sj main window.model)" '"sonnet"'
rec "$R" run set window.model '"opus"' > /dev/null
rec "$R" run set window.session '{"name":"x","handle":"tmux:%1","started_at":"2026-01-01T00:00:00Z","stale_at":null}' > /dev/null
chk 'round trip: session name, handle and stale_at' "$(sj main window.session.name) $(sj main window.session.handle) $(sj main window.session.stale_at)" '"x" "tmux:%1" null'
rec "$R" run set window.session null > /dev/null
chk 'round trip: the watcher and its other fields survive these writes' "$(pid_of main) $(sj main window.poll)" "$P1 1"

# ---- 1 to 3: no session
sleep 4
chk 'check 1: an idle period starts no session' "$(nwin main)" 0
yes_if 'the watcher beats: watcher.json holds a heartbeat that moves' python3 -c '
import json, sys, time
p = sys.argv[1]
a = json.load(open(p))["heartbeat_at"]; time.sleep(1.5); b = json.load(open(p))["heartbeat_at"]
sys.exit(0 if a != b else 1)' "$R/window/watcher.json"
chk 'the heartbeat is not in state.json' "$(sj main window.watcher.heartbeat_at)" null
emit main "queued 7 - $TS the PR entered the merge queue"
emit main "isDraft=true"
sleep 3
chk 'check 2: a queued line and a passing check (no line) start no session' "$(nwin main)" 0
rec "$R" run set window.own.pushes '["abc1234"]' > /dev/null
rounds_before=$(sj main rounds)
after_ticks main
emit main "push abc1234def me $TS new head"
waitfor 30 "[ \"\$(sj main watch.head)\" = '\"abc1234def\"' ]"
sleep 3
chk 'check 3: a self push starts no session' "$(nwin main)" 0
chk 'the cursor followed the self push' "$(sj main watch.head)" '"abc1234def"'
chk 'R4: the echo of an own push (a conflict rebase) leaves run.rounds unchanged' "$(sj main rounds)" "$rounds_before"

# ---- 4: one burst, one session
for i in $(seq 1 12); do emit main "review-comment $((100 + i)) alice $TS src/f.py:$i comment $i"; done
sleep 1
for i in 1 2 3; do emit main "comment $((200 + i)) bob $TS text $i"; done
waitfor 15 "[ \"\$(nwin main)\" -ge 1 ]"
sleep 4
chk 'check 4: 12 threads and 3 comments inside the quiet wait start exactly one session' "$(nwin main)" 1
chk 'check 4: its event file holds the 15 events, each once' "$(nlines "$R/window/events-1.jsonl") $(sort -u "$R/window/events-1.jsonl" | grep -c .)" '15 15'
chk 'the pending file is empty after the start' "$(nlines "$R/window/pending.jsonl")" 0
chk 'the session is live with a name, a handle and an id' \
  "$(sj main window.session.name) $(sj main window.session.status) $(sj main window.session.handle) $(sj main window.session.session_id)" \
  '"main-w1" "live" "tmux:%1" "uuid-1"'
chk 'the launcher got the run repo, the model and the prompt file' \
  "$(grep '^window --name main-w1 ' "$STUB_DIR/launcher.log" | sed "s#$R#REC#g; s#$REPO#REPO#")" \
  'window --name main-w1 --cwd REPO --prompt-file REC/window/prompt-1.md --model opus'
yes_if 'every event line is the JSON shape of the spec' python3 -c '
import json, sys
for l in open(sys.argv[1]):
    e = json.loads(l)
    assert set(e) == {"at", "source", "line", "from"}, e
    assert e["source"] in ("pr", "deploy", "inbox")
' "$R/window/events-1.jsonl"

# ---- 9: the prompt and the files it names
python3 - "$R" "$R/window/prompt-1.md" "$WW" > "$T/size.out" <<'PY'
import os, re, sys
rec, prompt = sys.argv[1], sys.argv[2]
text = open(prompt).read()
paths = re.findall(r"(?:^|[\s`\"'(])(/[^\s`\"')]*)", text)
# The one path outside the record dir is the watcher script, which the prompt gives so the session need not find it.
script = sys.argv[3]
outside = [p for p in paths if not (p == rec or p.startswith(rec + "/") or p.rstrip(".,;:") == script)]
total = os.path.getsize(prompt)
for p in set(paths):
    p = p.rstrip(".,;:")
    # The session runs the watcher script and does not read it into its context.
    if os.path.isfile(p) and p != script:
        total += os.path.getsize(p)
print(total)
print(len(paths))
print(" ".join(outside))
PY
BYTES=$(sed -n 1p "$T/size.out")
echo "prompt bytes (prompt plus every file it names): $BYTES"
chk 'check 9: the prompt names paths, and each is under the record dir (the watcher script is the one exception)' "$([ "$(sed -n 2p "$T/size.out")" -gt 0 ] && [ -z "$(sed -n 3p "$T/size.out")" ] && echo yes)" yes
chk 'check 9: the prompt and every file it names total at most 120,000 bytes' "$([ "$BYTES" -gt 0 ] && [ "$BYTES" -le 120000 ] && echo yes)" yes
yes_if 'the prompt invokes crew:delivered-window and names the session' bash -c "grep -q 'crew:delivered-window' '$R/window/prompt-1.md' && grep -q 'main-w1' '$R/window/prompt-1.md'"
yes_if 'the prompt names the event file' grep -q "$R/window/events-1.jsonl" "$R/window/prompt-1.md"
chk 'A13: the prompt asks the session to read no instruction file whole' "$(grep -ci 'every instruction file\|read every' "$R/window/prompt-1.md")" 0

# ---- 5: an event during a live session
emit main "review 301 carol $TS COMMENTED please look"
sleep 3
chk 'check 5: the live session holds the session count at one' "$(nwin main)" 1
ww next "$R" --session other
chk 'next with a name that holds no slot is refused (exit 3)' "$rc" 3
ww next "$R" --session main-w1
chk 'check 5: next returns the event that arrived during the live session' "$(printf '%s\n' "$out" | grep -c '"review 301')" 1
chk 'check 5: next moves it into the live session event file' "$(nlines "$R/window/events-1.jsonl")" 16
ww next "$R" --session main-w1
chk 'a second next prints nothing' "$out" ''
ww done "$R" --session other
chk 'done with a name that holds no slot is refused (exit 3)' "$rc" 3

# ---- done closes the tab and frees the slot
ww done "$R" --session main-w1
chk 'done exits 0' "$rc" 0
waitfor 8 "[ \"\$(sj main window.session)\" = null ]"
chk 'the watcher closes the tab with the stop of the launcher, by handle' "$(grep -c '^stop tmux:%1$' "$STUB_DIR/launcher.log")" 1
chk 'the ended session moves to sessions, and the slot is free' "$(sj main window.session) $(sj main window.sessions | python3 -c 'import json,sys; s=json.load(sys.stdin); print(len(s), s[0]["name"], bool(s[0]["ended_at"]))')" 'null 1 main-w1 True'

# ---- 6: say starts a session
ww say "$R" --from person "merge it"
chk 'say exits 0' "$rc" 0
waitfor 12 "[ \"\$(nwin main)\" -ge 2 ]"
sleep 3
chk 'check 6: say starts one session' "$(nwin main)" 2
chk 'the inbox line is an event with source inbox and the sender' \
  "$(python3 -c 'import json,sys; e=json.loads(open(sys.argv[1]).readline()); print(e["source"], e["from"], e["line"])' "$R/window/events-2.jsonl")" 'inbox person merge it'
ww done "$R" --session main-w2
waitfor 8 "[ \"\$(sj main window.session)\" = null ]"

# ---- 7: ensure restarts a dead watcher
ww ensure "$R"
chk 'ensure on a live watcher prints alive' "$out" alive
OLD=$(pid_of main)
kill -9 "$OLD"
sleep 0.5
ww ensure "$R"
chk 'check 7: ensure after a kill exits 0 and prints restarted' "$out/$rc" 'restarted/0'
NEW=$(pid_of main)
yes_if 'check 7: the new watcher is alive, with a new pid' bash -c "[ '$NEW' != '$OLD' ] && kill -0 '$NEW'"
emit main "review 401 dave $TS COMMENTED after the restart"
waitfor 12 "[ \"\$(nwin main)\" -ge 3 ]"
chk 'check 7: the restarted watcher starts a session for a new event' "$(nwin main)" 3
ww done "$R" --session main-w3
waitfor 8 "[ \"\$(sj main window.session)\" = null ]"

# ---- 8: stop turns intake off, done --final ends the watcher
ww claim "$R" --session claimer
chk 'claim takes the free slot' "$rc" 0
ww claim "$R" --session second
chk 'a second claim exits 3' "$rc" 3
ww stop "$R" --session second
chk 'stop with a name that holds no slot is refused (exit 3)' "$rc" 3
ww stop "$R" --session claimer
chk 'stop by the holder exits 0' "$rc" 0
ww status "$R"
chk 'status prints intake: off after stop' "$(printf '%s\n' "$out" | grep -c '^intake: off$')" 1
chk 'status prints no hold line' "$(printf '%s\n' "$out" | grep -c '^hold:')" 0
emit main "review 501 erin $TS COMMENTED while intake is off"
sleep 3
chk 'with intake off the watcher queues nothing and starts nothing' "$(nwin main) $(nlines "$R/window/pending.jsonl")" '3 0'
ww ensure "$R"
ww status "$R"
chk 'ensure never turns intake on' "$(printf '%s\n' "$out" | grep -c '^intake: off$')" 1
ww start "$R" --poll 1 --quiet 2 --cap 5
chk 'start on a live watcher with intake off prints intake on, exits 0' "$out/$rc" 'intake on/0'
ww stop "$R" --session claimer
ww done "$R" --session claimer --final
waitfor 10 "! kill -0 $(pid_of main) 2>/dev/null"
chk 'check 8: the watcher exits after stop and done --final' "$(kill -0 "$(pid_of main)" 2>/dev/null && echo alive || echo gone)" gone
chk 'the final done leaves the record with no watcher pid' "$(pid_of main)" null

# ---- 10: the first cursor, the project lead's own acts
printf '{"isDraft":false,"createdAt":"2026-01-01T00:00:00Z","headRefOid":"hh1"}\n' > "$STUB_DIR/pr.json"
mkrec cur
ww start "$RECS/cur" --poll 1 --quiet 2 --cap 5
chk 'check 10: the first cursor is the PR at the time of start (head, draft, seen_ids)' "$(sj cur watch.head) $(sj cur watch.draft) $(sj cur watch.seen_ids)" '"hh1" false []'
rec "$RECS/cur" run set window.own.ready "[\"$TS\"]" > /dev/null
after_ticks cur
emit cur "ready 7 - $TS the PR left draft"
sleep 3
chk 'check 10: the project lead own ready flip starts no session' "$(nwin cur)" 0
emit cur "push 9990000 frank $TS new head"
waitfor 12 "[ \"\$(nwin cur)\" -ge 1 ]"
chk 'a push by someone else starts a session' "$(nwin cur)" 1
printf '{"isDraft":true,"createdAt":"2026-01-01T00:00:00Z","headRefOid":"h1"}\n' > "$STUB_DIR/pr.json"

# ---- 11: the merge, the deploy setup and a deploy timeout
mkrec dep
ww start "$RECS/dep" --poll 1 --quiet 2 --cap 5
emit dep "merged 7 - $TS the PR merged"
waitfor 12 "[ \"\$(sj dep window.merged_seen)\" != null ]"
sleep 4
chk 'a merged line with a deploy poll to follow starts no session and queues nothing' "$(nwin dep) $(nlines "$RECS/dep/window/pending.jsonl")" '0 0'
chk 'the merge wrote run.deploy (setup only) and merged_seen' "$(sj dep deploy.source) $([ "$(sj dep window.merged_seen)" != null ] && echo seen)" '"default" seen'
emit_deploy dep "deploy-timeout 7 - $TS no deploy seen 180 minutes after the watch started"
waitfor 12 "[ \"\$(nwin dep)\" -ge 1 ]"
sleep 4
chk 'check 11: a deploy timeout starts one session' "$(nwin dep)" 1
chk 'the deploy line is recorded as the end of the deploy watch' "$(sj dep deploy.ended)" '"deploy-timeout"'
ww done "$RECS/dep" --session dep-w1

# ---- no hold: the watcher starts released
mkrec hold
ww start "$RECS/hold" --hold --poll 1 --quiet 2 --cap 5
chk 'start --hold is refused: exit 2' "$rc" 2
ww release "$RECS/hold"
chk 'release is refused: exit 2' "$rc" 2
# An old record may hold window.hold true. The watcher ignores it.
mkrec hold
ww start "$RECS/hold" --poll 1 --quiet 2 --cap 5
rec "$RECS/hold" run set window.hold true > /dev/null
rec "$RECS/hold" run set window.own.pushes '["77aa777"]' > /dev/null
after_ticks hold
emit hold "push 77aa777bb me $TS new head"
emit hold "review 601 gina $TS CHANGES_REQUESTED fix this"
waitfor 12 "[ \"\$(nwin hold)\" -ge 1 ]"
sleep 3
chk 'an old window.hold of true holds nothing: the queued events start exactly one session' "$(nwin hold) $(nlines "$RECS/hold/window/events-1.jsonl")" '1 1'

# ---- a launch that fails keeps its burst and retries
mkrec lf
: > "$STUB_DIR/launch-fail-lf"
ww start "$RECS/lf" --poll 1 --quiet 2 --cap 5
emit lf "review 701 hank $TS COMMENTED launch me"
waitfor 12 "[ \"\$(nwin lf)\" -ge 2 ]"
chk 'a failed launch is retried' "$([ "$(nwin lf)" -ge 2 ] && echo yes)" yes
chk 'a failed launch keeps the session as launching, with its events file' "$(sj lf window.session.status) $(nlines "$RECS/lf/window/events-1.jsonl")" '"launching" 1'
rm -f "$STUB_DIR/launch-fail-lf"
waitfor 12 "[ \"\$(sj lf window.session.status)\" = '\"live\"' ]"
chk 'the retry makes the session live, with the same events file and no second burst' "$(sj lf window.session.status) $(sj lf window.session.name) $(nlines "$RECS/lf/window/events-1.jsonl") $(ls "$RECS"/lf/window/events-*.jsonl | wc -l | tr -d ' ')" '"live" "lf-w1" 1 1'
# Exit 10 of the launcher (no claude process started) is a failed launch as any other.
mkrec lf10
: > "$STUB_DIR/launch-fail10-lf10"
ww start "$RECS/lf10" --poll 1 --quiet 2 --cap 5
emit lf10 "review 702 ida $TS COMMENTED launch me"
waitfor 12 "[ \"\$(nwin lf10)\" -ge 2 ]"
chk 'a launch that exits 10 is retried like any failed launch' "$([ "$(nwin lf10)" -ge 2 ] && echo yes)" yes
chk 'a launch that exits 10 keeps the session as launching, with its events file' "$(sj lf10 window.session.status) $(nlines "$RECS/lf10/window/events-1.jsonl")" '"launching" 1'
rm -f "$STUB_DIR/launch-fail10-lf10"
waitfor 12 "[ \"\$(sj lf10 window.session.status)\" = '\"live\"' ]"
chk 'the retry after exit 10 makes the session live' "$(sj lf10 window.session.status)" '"live"'
chk 'the launch call of the watcher has a timeout of 300 seconds' "$(grep -c '^LAUNCH_TIMEOUT = 300$' "$here/window-watch.py")" 1
# A restart over a launching record finds the tab first.
mkrec lf2
ww start "$RECS/lf2" --poll 1 --quiet 2 --cap 5
rec "$RECS/lf2" run set window.session '{"name":"lf2-w1","status":"launching","events":"events-1.jsonl","started_at":"2026-01-01T00:00:00Z"}' > /dev/null
printf '{"at":"%s","source":"pr","line":"review 801 ivy %s COMMENTED x","from":null}\n' "$TS" "$TS" > "$RECS/lf2/window/events-1.jsonl"
echo 'tmux:%55 name' > "$STUB_DIR/find-lf2-w1"
kill -9 "$(pid_of lf2)"
ww ensure "$RECS/lf2"
waitfor 8 "[ \"\$(sj lf2 window.session.status)\" = '\"live\"' ]"
chk 'ensure over a launching record runs find and takes the live tab, with no second launch' "$(sj lf2 window.session.handle) $(nwin lf2)" '"tmux:%55" 0'

# ---- the Window model section and the flag
printf '# Machine\n\n## Window model\n\nsonnet\n\n## Other\n\nx\n' > "$T/machine.md"
printf '## Window model\n\nhaiku\n' > "$T/repo-crew.md"
mkrec m1
rec "$RECS/m1" run set standing_instructions "{\"repo\":null,\"machine\":\"$T/machine.md\"}" > /dev/null
ww start "$RECS/m1" --poll 1 --quiet 2 --cap 5
chk 'the machine Window model section sets the model' "$(sj m1 window.model)" '"sonnet"'
mkrec m2
rec "$RECS/m2" run set standing_instructions "{\"repo\":\"$T/repo-crew.md\",\"machine\":\"$T/machine.md\"}" > /dev/null
ww start "$RECS/m2" --poll 1 --quiet 2 --cap 5
chk 'the repo section wins over the machine section' "$(sj m2 window.model)" '"haiku"'
mkrec m3
rec "$RECS/m3" run set standing_instructions "{\"repo\":\"$T/repo-crew.md\",\"machine\":\"$T/machine.md\"}" > /dev/null
ww start "$RECS/m3" --poll 1 --quiet 2 --cap 5 --model opus-x
chk 'the --model flag wins over both sections' "$(sj m3 window.model)" '"opus-x"'

# ---- the Window start section and the flag
printf '# Machine\n\n## Window start\n\nlean\n\n## Other\n\nx\n' > "$T/machine-lean.md"
printf '## Window start\n\nfull\n' > "$T/repo-full.md"
printf '## Window start\n\nmedium\n' > "$T/repo-bad.md"
mkrec ws1
rec "$RECS/ws1" run set standing_instructions "{\"repo\":null,\"machine\":\"$T/machine-lean.md\"}" > /dev/null
ww start "$RECS/ws1" --poll 1 --quiet 2 --cap 5
chk 'the machine Window start section sets window.start lean' "$(sj ws1 window.start)" '"lean"'
mkrec ws2
rec "$RECS/ws2" run set standing_instructions "{\"repo\":\"$T/repo-full.md\",\"machine\":\"$T/machine-lean.md\"}" > /dev/null
ww start "$RECS/ws2" --poll 1 --quiet 2 --cap 5
chk 'the repo Window start section wins over the machine section' "$(sj ws2 window.start)" '"full"'
mkrec ws3
rec "$RECS/ws3" run set standing_instructions "{\"repo\":\"$T/repo-full.md\",\"machine\":\"$T/machine-lean.md\"}" > /dev/null
ww start "$RECS/ws3" --poll 1 --quiet 2 --cap 5 --start lean
chk 'the --start flag wins over both sections' "$(sj ws3 window.start)" '"lean"'
mkrec ws4
ww start "$RECS/ws4" --poll 1 --quiet 2 --cap 5
chk 'with no flag and no section window.start is full' "$(sj ws4 window.start)" '"full"'
mkrec ws5
rec "$RECS/ws5" run set standing_instructions "{\"repo\":\"$T/repo-bad.md\",\"machine\":null}" > /dev/null
ww start "$RECS/ws5" --poll 1 --quiet 2 --cap 5
chk 'a Window start value that is not lean or full is ignored' "$(sj ws5 window.start)" '"full"'
for r in ws1 ws4; do
  emit $r "review 951 jo $TS COMMENTED start check"
  waitfor 12 "[ \"\$(sj $r window.session.status)\" = '\"live\"' ]"
done
chk 'the launcher call of a lean record ends with --lean' \
  "$(grep '^window --name ws1-w1 ' "$STUB_DIR/launcher.log" | sed "s#$R#REC#g; s#$REPO#REPO#; s#$RECS#RECS#")" \
  'window --name ws1-w1 --cwd REPO --prompt-file RECS/ws1/window/prompt-1.md --model opus --lean'
chk 'the launcher call of a full record has no --lean' "$(grep '^window --name ws4-w1 ' "$STUB_DIR/launcher.log" | grep -c -- --lean)" 0

# ---- a stale session is reported, not killed
printf '#!/bin/bash\necho "$*" >> "$STUB_DIR/orch.log"\n' > "$T/orch.sh"
chmod +x "$T/orch.sh"
export CREW_WINDOW_ORCH="$T/orch.sh"
mkrec stale
rec "$RECS/stale" run set orchestrator '{"name":"orchS","item":"itS"}' > /dev/null
CREW_WINDOW_STALE=2 ww start "$RECS/stale" --poll 1 --quiet 2 --cap 5
emit stale "review 901 jo $TS COMMENTED live and silent"
waitfor 12 "[ \"\$(sj stale window.session.status)\" = '\"live\"' ]"
waitfor 15 "[ \"\$(sj stale window.session.stale_at)\" != null ]"
chk 'stale: a live session with no record write past the cap gets session.stale_at' "$([ "$(sj stale window.session.stale_at)" != null ] && echo yes)" yes
chk 'stale: watcher.log holds a line that names the session' "$(grep -c 'stale-w1\|stale.*is stale' "$RECS/stale/window/watcher.log" | awk '{print ($1 > 0) ? "yes" : "no"}')" yes
emit stale "review 902 jo $TS COMMENTED a second burst"
sleep 5
chk 'stale: no new session starts while that tab lives, and the event waits in pending' "$(nwin stale) $(nlines "$RECS/stale/window/pending.jsonl")" '1 1'
ww status "$RECS/stale"
chk 'stale: status prints stale_at' "$(printf '%s\n' "$out" | grep -c '^stale_at: ')" 1
chk 'stale: the orchestrator gets one ask line that names the item and the tab' \
  "$(grep -c '^--orch orchS ask itS .*tmux:%' "$STUB_DIR/orch.log") $(wc -l < "$STUB_DIR/orch.log" | tr -d ' ')" '1 1'
unset CREW_WINDOW_ORCH

# ---- a window session that does not start is signalled to the orchestrator
cat > "$T/orch-sig.sh" <<'STUB'
#!/bin/bash
echo "$*" >> "$STUB_DIR/orch-sig-$2.log"
[ -e "$STUB_DIR/orch-fail-$2" ] && exit 1
exit 0
STUB
chmod +x "$T/orch-sig.sh"
export CREW_WINDOW_ORCH="$T/orch-sig.sh"
asks() { nlines "$STUB_DIR/orch-sig-$1.log"; }
fails_of() { grep -c " launch of $1-w[0-9]* failed (" "$RECS/$1/window/watcher.log"; }
mksig() { # record orchestrator-name|'' : a record whose launches fail
  mkrec "$1"
  [ -n "$2" ] && rec "$RECS/$1" run set orchestrator "{\"name\":\"$2\",\"item\":\"it-$1\"}" > /dev/null
  : > "$STUB_DIR/launch-fail-$1"
  ww start "$RECS/$1" --poll 1 --quiet 2 --cap 5
  emit "$1" "review 911 jo $TS COMMENTED launch me"
}
mksig sg orchA
mksig sgf orchF
: > "$STUB_DIR/orch-fail-orchF"
mksig sgn ''
waitfor 20 "[ \"\$(asks orchA)\" -ge 1 ]"
chk 'the first signal comes at the third failed launch' \
  "$(grep -c '^--orch orchA ask it-sg .*sg-w1.* 3 times.*tmux opened no window.*/sg/window/watcher.log.*goes on' "$STUB_DIR/orch-sig-orchA.log")" 1
waitfor 20 "[ \"\$(asks orchF)\" -ge 2 ]"
chk 'a failed send is sent again at the next failed launch' "$([ "$(asks orchF)" -ge 2 ] && echo yes)" yes
rm -f "$STUB_DIR/orch-fail-orchF"
waitfor 20 "[ \"\$(fails_of sg)\" -ge 5 ] && [ \"\$(fails_of sgf)\" -ge 6 ]"
chk 'five failed launches send exactly one signal' "$(asks orchA)" 1
sent=$(asks orchF)
waitfor 12 "[ \"\$(fails_of sgf)\" -ge 7 ]"
chk 'after the send succeeds, no more signal is sent' "$(asks orchF)" "$sent"
chk 'with no orchestrator the watcher sends nothing and retries go on' \
  "$([ "$(fails_of sgn)" -ge 4 ] && echo yes) $(ls "$STUB_DIR"/orch-sig-*.log | wc -l | tr -d ' ')" 'yes 2'
# A success resets the count and the signal: the next session signals on its own third failure.
rm -f "$STUB_DIR/launch-fail-sg"
waitfor 20 "[ \"\$(sj sg window.session.status)\" = '\"live\"' ]"
ww done "$RECS/sg" --session sg-w1
: > "$STUB_DIR/launch-fail-sg"
emit sg "review 912 jo $TS COMMENTED launch me again"
waitfor 20 "[ \"\$(asks orchA)\" -ge 2 ]"
chk 'a later window session signals on its own third failure' \
  "$(tail -1 "$STUB_DIR/orch-sig-orchA.log" | grep -c 'sg-w2.* 3 times')" 1
rm -f "$STUB_DIR"/launch-fail-sg "$STUB_DIR"/launch-fail-sgf "$STUB_DIR"/launch-fail-sgn
# A send that cannot run stops no retry and loses no count.
export CREW_WINDOW_ORCH="$T/no-such-orch"
mksig sgx orchX
waitfor 20 "[ \"\$(fails_of sgx)\" -ge 4 ]"
chk 'a send that cannot run stops no retry' "$([ "$(fails_of sgx)" -ge 4 ] && echo yes)" yes
chk 'a send that cannot run is tried again' \
  "$([ "$(grep -c 'the question to the orchestrator failed: ' "$RECS/sgx/window/watcher.log")" -ge 2 ] && echo yes)" yes
rm -f "$STUB_DIR/launch-fail-sgx"
export CREW_WINDOW_ORCH="$T/orch-sig.sh"
# A find that cannot run, a missing run.repo and a missing prompt file are failed launches.
mkbad() { # record orchestrator: a delivered record with a launching session and no live watcher
  mkrec "$1"
  rec "$RECS/$1" run set orchestrator "{\"name\":\"$2\",\"item\":\"it-$1\"}" > /dev/null
  ww start "$RECS/$1" --poll 1 --quiet 2 --cap 5
  kill -9 "$(pid_of "$1")"
  rec "$RECS/$1" run set window.session "{\"name\":\"$1-w1\",\"status\":\"launching\",\"events\":\"events-1.jsonl\",\"started_at\":\"2026-01-01T00:00:00Z\"}" > /dev/null
  printf '{"at":"%s","source":"pr","line":"review 921 jo %s COMMENTED x","from":null}\n' "$TS" "$TS" > "$RECS/$1/window/events-1.jsonl"
}
# Seconds from the first failed launch to the fourth: the waits are 1, 2 and 3 polls.
waited() {
  python3 - "$RECS/$1/window/watcher.log" <<'PY'
import datetime, re, sys
t = [datetime.datetime.strptime(l.split()[0], "%Y-%m-%dT%H:%M:%SZ") for l in open(sys.argv[1]) if re.search(r" launch of \S+ failed \(", l)]
print("yes" if len(t) >= 4 and (t[3] - t[0]).total_seconds() >= 5 else "no")
PY
}
mkbad nofind orchN; echo x > "$RECS/nofind/window/prompt-1.md"
CREW_WINDOW_LAUNCHER="$T/no-such-launcher" ww ensure "$RECS/nofind"
mkbad norepo orchR; echo x > "$RECS/norepo/window/prompt-1.md"
rec "$RECS/norepo" run set repo null > /dev/null
ww ensure "$RECS/norepo"
mkbad noprompt orchP
ww ensure "$RECS/noprompt"
waitfor 30 '[ "$(fails_of nofind)" -ge 4 ] && [ "$(fails_of norepo)" -ge 4 ] && [ "$(fails_of noprompt)" -ge 4 ]'
for c in 'nofind orchN launcher.find.failed' 'norepo orchR run.repo.is.missing' 'noprompt orchP prompt-1.md.is.missing'; do
  read -r r o why <<< "$c"
  chk "$r: each try is a failed launch that names the cause" \
    "$([ "$(fails_of $r)" -ge 4 ] && [ "$(grep -c " launch of $r-w1 failed (.*$why" "$RECS/$r/window/watcher.log")" = "$(fails_of $r)" ] && echo yes)" yes
  chk "$r: the waits grow between the tries" "$(waited $r)" yes
  chk "$r: one signal, at the third failure" \
    "$(asks $o) $(grep -c "ask it-$r .*$r-w1 .* 3 times.*$why" "$STUB_DIR/orch-sig-$o.log")" '1 1'
  chk "$r: no window launch" "$(nwin $r)" 0
done
unset CREW_WINDOW_ORCH

# ---- item 1: the merge sets up the deploy poll from the winning Deploy section
printf '# Repo\n\n## Deploy\n\nnone\n' > "$T/d-none.md"
printf '# Machine\n\n## Deploy\n\nmanual\n' > "$T/d-manual.md"
printf '## Deploy\n\n- environment: staging\n- timeout: 45\n' > "$T/d-env.md"
printf '## Deploy\n\n- workflow: Ship it\n' > "$T/d-wf.md"
printf '## Deploy\n\n- environment: other\n' > "$T/d-other.md"
dep_case() { # name repo-file machine-file [charter-line]
  local repo=null machine=null
  [ -n "$2" ] && repo="\"$2\""
  [ -n "$3" ] && machine="\"$3\""
  mkrec "$1"
  rec "$RECS/$1" run set standing_instructions "{\"repo\":$repo,\"machine\":$machine}" > /dev/null
  [ -n "${4:-}" ] && echo "$4" >> "$RECS/$1/charter.md"
  ww start "$RECS/$1" --poll 1 --quiet 2 --cap 5
  emit "$1" "merged 7 - $TS the PR merged"
}
dep_case dnone "$T/d-none.md" ""
dep_case dmanual "" "$T/d-manual.md"
dep_case denv "$T/d-env.md" ""
dep_case dwf "" "$T/d-wf.md"
dep_case ddef "" ""
dep_case drepo "$T/d-env.md" "$T/d-other.md"
dep_case dchart "$T/d-env.md" "$T/d-wf.md" "Deploy: none"
for n in dnone dmanual denv dwf ddef drepo dchart; do waitfor 15 "[ \"\$(sj $n window.merged_seen)\" != null ]"; done
waitfor 15 "[ \"\$(nwin dmanual)\" -ge 1 ]"
for n in dnone dchart; do waitfor 15 "[ \"\$(sj $n run_state)\" = '\"complete\"' ]"; done
sleep 1
chk 'deploy none: the merged line closes the run with no session, sets up no run.deploy and records the merge' "$(nwin dnone) $(sj dnone deploy) $([ "$(sj dnone window.merged_seen)" != null ] && echo seen) $(sj dnone run_state)" '0 null seen "complete"'
chk 'deploy manual (machine): the merged line starts a session and sets up no run.deploy' "$(nwin dmanual) $(sj dmanual deploy)" '1 null'
chk 'deploy environment and timeout (repo): run.deploy has them, source repo' "$(sj denv deploy.environment) $(sj denv deploy.timeout_minutes) $(sj denv deploy.source) $(sj denv deploy.workflow)" '"staging" 45 "repo" null'
chk 'deploy workflow (machine): run.deploy has the workflow, source machine' "$(sj dwf deploy.workflow) $(sj dwf deploy.source) $(sj dwf deploy.environment)" '"Ship it" "machine" null'
chk 'no Deploy section: the default signal, source default' "$(sj ddef deploy.source) $(sj ddef deploy.environment) $(sj ddef deploy.workflow) $(sj ddef deploy.timeout_minutes)" '"default" null null 180'
chk 'the repo section wins over the machine section, whole' "$(sj drepo deploy.source) $(sj drepo deploy.environment)" '"repo" "staging"'
chk 'a charter Deploy line wins over the repo and machine sections' "$(nwin dchart) $(sj dchart deploy) $(sj dchart run_state)" '0 null "complete"'
chk 'a merged line with a deploy poll starts no session (environment, workflow, default, repo)' "$(nwin denv) $(nwin dwf) $(nwin ddef) $(nwin drepo)" '0 0 0 0'

# ---- item 2: no own-login filter on comments
mkrec cmt
ww start "$RECS/cmt" --poll 1 --quiet 2 --cap 5
emit cmt "comment 951 crew $TS a crew reply <!-- pr-review: reply -->"
sleep 4
chk 'a crew reply with the pr-review marker starts no session (the poll drops it)' "$(nwin cmt)" 0
emit cmt "comment 952 me $TS the principal wrote this"
waitfor 12 "[ \"\$(nwin cmt)\" -ge 1 ]"
chk 'a comment by the principal login starts a session' "$(nwin cmt) $(nlines "$RECS/cmt/window/events-1.jsonl")" '1 1'

# ---- the conflict line and the dismissed line start a session on every run kind
mkrec cfl
ww start "$RECS/cfl" --poll 1 --quiet 2 --cap 5
emit cfl "mergeable=MERGEABLE"
sleep 3
chk 'a mergeable= status line starts no session' "$(nwin cfl)" 0
emit cfl "conflict 7 - $TS the PR conflicts with its base main"
emit cfl "mergeable=CONFLICTING"
waitfor 12 "[ \"\$(nwin cfl)\" -ge 1 ]"
sleep 3
chk 'a conflict line starts one session' "$(nwin cfl) $(nlines "$RECS/cfl/window/events-1.jsonl")" '1 1'
chk 'the watcher acks the conflict line into the cursor' "$(sj cfl watch.conflict)" true
ww stop "$RECS/cfl" --force

mkrec dsm
ww start "$RECS/dsm" --poll 1 --quiet 2 --cap 5
emit dsm "dismissed 501@dismissed alice $TS approval on 222222222222 dismissed by the push 333333333333"
waitfor 12 "[ \"\$(nwin dsm)\" -ge 1 ]"
sleep 3
chk 'a dismissed line starts one session' "$(nwin dsm) $(nlines "$RECS/dsm/window/events-1.jsonl")" '1 1'
chk 'the watcher acks the dismissed id into seen_ids' "$(sj dsm watch.seen_ids)" '["501@dismissed"]'
ww stop "$RECS/dsm" --force

mkrec rcfl
rec "$RECS/rcfl" run set kind '"review"' > /dev/null
ww start "$RECS/rcfl" --poll 1 --quiet 2 --cap 5
emit rcfl "conflict 7 - $TS the PR conflicts with its base main"
waitfor 12 "[ \"\$(nwin rcfl)\" -ge 1 ]"
sleep 3
chk 'a conflict line starts one session on a review run' "$(nwin rcfl)" 1
ww stop "$RECS/rcfl" --force

# ---- an old record with held items: the watcher log names each one, once
mkrec oldheld
rec "$RECS/oldheld" run set watch '{"last_polled_at":"2026-01-01T00:00:00Z","seen_ids":[],"draft":false,"head":"h0","held":[{"kind":"review","id":701,"author":"alice","at":"2026-01-01T00:00:00Z","summary":"COMMENTED old"},{"kind":"comment","id":702,"author":"bob","at":"2026-01-01T00:00:00Z","summary":"older"}]}' > /dev/null
ww start "$RECS/oldheld" --poll 1 --quiet 2 --cap 5
emit oldheld "comment 703 carol $TS first"
waitfor 12 "[ \"\$(nwin oldheld)\" -ge 1 ]"
emit oldheld "comment 704 carol $TS second"
sleep 3
chk 'old held items: the log names each one one time' "$(grep -c 'held: dropped from the cursor: review 701 alice' "$RECS/oldheld/window/watcher.log") $(grep -c 'held: dropped from the cursor: comment 702 bob' "$RECS/oldheld/window/watcher.log")" '1 1'
chk 'old held items: the held key is gone from the cursor' "$(sj oldheld watch.held)" null

# ---- item 3: the watcher own writes do not reset the stale clock
mkrec stale2
CREW_WINDOW_STALE=4 ww start "$RECS/stale2" --poll 1 --quiet 2 --cap 5
emit stale2 "review 961 jo $TS COMMENTED start"
waitfor 12 "[ \"\$(sj stale2 window.session.status)\" = '\"live\"' ]"
for i in 1 2 3 4 5 6 7 8; do emit stale2 "push cafe000$i other $TS new head"; sleep 1; done
# The stale cap is 4 s and the watcher wrote every second: the stale mark is due before the pushes end.
chk 'watcher writes during a live session do not reset the stale clock' "$([ "$(sj stale2 window.session.stale_at)" != null ] && echo yes)" yes
waitfor 30 "[ \"\$(sj stale2 watch.head)\" = '\"cafe0008\"' ]"
chk 'those writes did land: the cursor head followed the pushes' "$(sj stale2 watch.head)" '"cafe0008"'

# ---- item 4: a claim that lands while the watcher archives a done session survives
mkrec race
export CREW_WINDOW_TEST_HOLD="$T/hold-tick"
ww start "$RECS/race" --poll 1 --quiet 2 --cap 5
emit race "review 971 kay $TS COMMENTED race"
waitfor 12 "[ \"\$(sj race window.session.status)\" = '\"live\"' ]"
: > "$CREW_WINDOW_TEST_HOLD"
ww done "$RECS/race" --session race-w1
waitfor 6 "[ -e '$CREW_WINDOW_TEST_HOLD.waiting' ]"
chk 'item 4: the watcher stops at the hold point after it read the done session' "$([ -e "$CREW_WINDOW_TEST_HOLD.waiting" ] && echo yes)" yes
ww claim "$RECS/race" --session racer
chk 'item 4: a claim of the slot of a done session succeeds' "$rc" 0
rm -f "$CREW_WINDOW_TEST_HOLD"
sleep 3
chk 'item 4: the watcher archive does not erase the claim' "$(sj race window.session.name) $(sj race window.session.status)" '"racer" "live"'
chk 'item 4: the done session is archived once' "$(sj race window.sessions | python3 -c 'import json,sys; print([s["name"] for s in json.load(sys.stdin)])')" "['race-w1']"
unset CREW_WINDOW_TEST_HOLD

# ---- item 6: events that keep coming still start one session at the cap
mkrec capr
ww start "$RECS/capr" --poll 1 --quiet 3 --cap 5
t0=$SECONDS
( for i in $(seq 1 10); do emit capr "review-comment $((980 + i)) lee $TS f.py:$i keep coming"; sleep 1; done ) &
waitfor 9 "[ \"\$(nwin capr)\" -ge 1 ]"
el=$((SECONDS - t0))
wait
chk 'cap: one session starts at the cap although the quiet wait never ends' "$(nwin capr) $([ "$el" -ge 4 ] && [ "$el" -le 8 ] && echo in-range)" '1 in-range'
chk 'cap: the events after the start wait in pending, and no second session starts' "$(nwin capr) $([ "$(nlines "$RECS/capr/window/pending.jsonl")" -ge 1 ] && echo pending)" '1 pending'

# ---- say --item finds the record by run.orchestrator
mkrec orchitem
rec "$RECS/orchitem" run set orchestrator '{"name":"orch1","item":"it1"}' > /dev/null
ww say --item orch1/it1 --from orch "go ahead"
chk 'say --item finds the record by run.orchestrator and writes one inbox line' "$rc $(python3 -c 'import json,sys; e=json.loads(open(sys.argv[1]).readline()); print(e["from"], e["line"])' "$RECS/orchitem/window/inbox.jsonl")" '0 orch go ahead'
ww say --item orch1/none --from orch "x"
chk 'say --item with no matching record exits 1' "$rc" 1

# ---- a slice record: the restack line of cleanup on the slice below starts a session (jerridan/crew#205)
mkrec upslice
rec "$RECS/upslice" run set goal '"goal-x"' > /dev/null
rec "$RECS/upslice" run set slice '"s2"' > /dev/null
ww start "$RECS/upslice" --poll 1 --quiet 2 --cap 5
LINE='restack deliverable-1 crew/goal-x-s1/d1 0123456789abcdef0123456789abcdef01234567'
ww say "$RECS/upslice" --from goal-x-s1 "$LINE"
chk 'slice: say takes the restack line of the slice below' "$rc" 0
waitfor 12 "[ \"\$(nwin upslice)\" -ge 1 ]"
chk 'slice: the restack line starts one window session of the upper record' "$(nwin upslice)" 1
chk 'slice: the session event holds the line and the lower record as its sender' \
  "$(python3 -c 'import json,sys; e=json.loads(open(sys.argv[1]).readline()); print(e["source"], e["from"], e["line"])' "$RECS/upslice/window/events-1.jsonl")" "inbox goal-x-s1 $LINE"
ww stop "$RECS/upslice" --force

# ---- the close with no model (jerridan/crew#214)
export CREW_WINDOW_ORCH="$ORCH_STUB"
olog() { cat "$STUB_DIR/orch-$1.log" 2>/dev/null; }
gone() { local p=$1; [ "$(sj "$2" window.watcher)" = null ] && ! kill -0 "$p" 2>/dev/null; }
closes() { grep -c "^issue close $1 " "$STUB_DIR/gh.log" 2>/dev/null || true; }
views() { grep -c "^issue view $1 " "$STUB_DIR/gh.log" 2>/dev/null || true; }
entry() { python3 -c 'import json,sys; print(" ".join("%s=%s" % (e["step"], e["detail"]) for e in json.load(open(sys.argv[1]))["run"].get("steps") or [] if e["step"] == "close"))' "$RECS/$1/state.json"; }
mkclose() { # name issue-number [charter line]
  mkrec "$1"
  rec "$RECS/$1" run set orchestrator "{\"name\":\"$1\",\"item\":\"it\"}" > /dev/null
  echo "Issue: o/r#$2" >> "$RECS/$1/charter.md"
  [ -n "${3:-}" ] && echo "$3" >> "$RECS/$1/charter.md"
  ww start "$RECS/$1" --poll 1 --quiet 2 --cap 5
}

# A5, then A1, A4 and A18: a merge, a deploy poll, then deployed.
mkclose c1 21
P=$(pid_of c1)
emit c1 "merged 7 - $TS the PR merged"
waitfor 15 "[ \"\$(sj c1 window.merged_stage_at)\" != null ]"
sleep 3
chk 'A5: a merged line with a deploy poll starts no session before the deploy line' "$(nwin c1) $(sj c1 deploy.source)" '0 "default"'
chk 'A5: the watcher writes the stage merged itself, once' "$(olog c1)" '--orch c1 stage it merged'
emit_deploy c1 "deployed 7 - $TS production deploy succeeded"
waitfor 20 "[ \"\$(sj c1 window.close.ended_at)\" != null ]"
waitfor 10 "gone $P c1"
chk 'A1: run_state is complete and completed_at is set' "$(sj c1 run_state) $([ "$(sj c1 completed_at)" != null ] && echo stamped)" '"complete" stamped'
chk 'A1: the launcher got no window call' "$(nwin c1)" 0
chk 'A1: the orchestrator log holds merged, then shipped' "$(olog c1 | tr '\n' ';')" '--orch c1 stage it merged;--orch c1 stage it shipped;'
chk 'A1: the gh log holds one close of the open issue' "$(closes 21)" 1
chk 'A1: the watcher process is gone' "$(gone "$P" c1 && echo gone)" gone
chk 'A4: the step log holds the close entry with the word deployed' "$(entry c1)" 'close=deployed deliverable-1'
chk 'A18: spend.py ran with --write --results on the record' "$(grep -c "\"$RECS/c1\", \"$REPO\", \"--write\", \"--results\"" "$STUB_DIR/spend.log")" 1
chk 'the deploy line is the end of the deploy watch' "$(sj c1 deploy.ended)" '"deployed"'

# A2: Deploy none and a merged line.
mkclose c2 22 "Deploy: none"
P=$(pid_of c2)
emit c2 "merged 7 - $TS the PR merged"
waitfor 20 "[ \"\$(sj c2 window.close.ended_at)\" != null ]"
waitfor 10 "gone $P c2"
chk 'A2: Deploy none: complete, no session, merged and shipped, one issue close, watcher gone' \
  "$(sj c2 run_state) $(nwin c2) $(olog c2 | tr '\n' ';') $(closes 22) $(gone "$P" c2 && echo gone)" \
  '"complete" 0 --orch c2 stage it merged;--orch c2 stage it shipped; 1 gone'
chk 'A4: Deploy none: the close entry names the word merged' "$(entry c2)" 'close=merged deliverable-1'

# A3: a no-deploy line.
mkclose c3 23
P=$(pid_of c3)
emit c3 "merged 7 - $TS the PR merged"
waitfor 15 "[ \"\$(sj c3 window.merged_stage_at)\" != null ]"
emit_deploy c3 "no-deploy 7 - $TS the repo has no deploy"
waitfor 20 "[ \"\$(sj c3 window.close.ended_at)\" != null ]"
waitfor 10 "gone $P c3"
chk 'A3: no-deploy: complete, no session, merged and shipped, one issue close, watcher gone' \
  "$(sj c3 run_state) $(nwin c3) $(olog c3 | tr '\n' ';') $(closes 23) $(gone "$P" c3 && echo gone)" \
  '"complete" 0 --orch c3 stage it merged;--orch c3 stage it shipped; 1 gone'
chk 'A4: no-deploy: the close entry names the word no-deploy' "$(entry c3)" 'close=no-deploy deliverable-1'

# A6: deploy-failed starts one session, and the run stays delivered.
mkclose c6 26
emit c6 "merged 7 - $TS the PR merged"
waitfor 15 "[ \"\$(sj c6 window.merged_stage_at)\" != null ]"
emit_deploy c6 "deploy-failed 7 - $TS production deploy failed"
waitfor 15 "[ \"\$(nwin c6)\" -ge 1 ]"
sleep 3
chk 'A6: deploy-failed starts one session, and run_state stays delivered' "$(nwin c6) $(sj c6 run_state) $(closes 26)" '1 "delivered" 0'

# A7: Deploy manual and a merged line start one session.
mkclose c7 27 "Deploy: manual"
emit c7 "merged 7 - $TS the PR merged"
waitfor 15 "[ \"\$(nwin c7)\" -ge 1 ]"
sleep 3
chk 'A7: Deploy manual: the merged line starts one session, and no close runs' "$(nwin c7) $(sj c7 run_state) $(sj c7 window.close)" '1 "delivered" null'

# A8: a merged line, a deployed line and an inbox word in one burst start one session.
mkclose c8 28
emit c8 "merged 7 - $TS the PR merged"
emit_deploy c8 "deployed 7 - $TS production deploy succeeded"
ww say "$RECS/c8" --from person "also tag the release"
waitfor 15 "[ \"\$(nwin c8)\" -ge 1 ]"
sleep 3
chk 'A8: the burst starts one session, with the deploy line and the word, and no close runs' \
  "$(nwin c8) $(nlines "$RECS/c8/window/events-1.jsonl") $(sj c8 run_state) $(sj c8 window.close)" '1 2 "delivered" null'

# A goal run's closed line (a PR that closed with no merge) starts one session, and no close runs.
mkclose c7c 36
emit c7c "closed 7 - $TS the PR closed with no merge"
waitfor 15 "[ \"\$(nwin c7c)\" -ge 1 ]"
sleep 3
chk 'a closed line on a goal run starts one session with the closed line, and no close runs' \
  "$(nwin c7c) $(grep -c '"line": "closed 7 ' "$RECS/c7c/window/events-1.jsonl" 2>/dev/null) $(sj c7c run_state) $(sj c7c window.close) $(closes 36)" \
  '1 1 "delivered" null 0'

# A9: a review run keeps its session at the merge.
mkclose c9 29
rec "$RECS/c9" run set kind '"review"' > /dev/null
emit c9 "merged 7 - $TS the PR merged"
waitfor 15 "[ \"\$(nwin c9)\" -ge 1 ]"
sleep 3
chk 'A9: a review run: the merged line starts one session, and no close step runs' \
  "$(nwin c9) $(sj c9 window.close) $(sj c9 run_state) $(views 29) $(olog c9 | grep -c .)" '1 null "delivered" 0 0'

# A10: a failed issue close step starts one session that names the step.
mkclose c10 30 "Deploy: none"
: > "$STUB_DIR/issue-fail-30"
emit c10 "merged 7 - $TS the PR merged"
waitfor 20 "[ \"\$(nwin c10)\" -ge 1 ]"
sleep 3
chk 'A10: a failed close step starts one session' "$(nwin c10)" 1
chk 'A10: its event file names the failed step' "$(grep -c '"line": "close-failed issues' "$RECS/c10/window/events-1.jsonl")" 1
chk 'A10: issues comes after ship, so run_state is complete, and no later step ran' \
  "$(sj c10 run_state) $(sj c10 window.close.failed.step) $(sj c10 window.close.failed.session) $(sj c10 window.close.ended_at)" \
  '"complete" "issues" "c10-w1" null'
rm -f "$STUB_DIR/issue-fail-30"
# The session of the failure ends with a plain done: a new event still starts a session, and the close does not run again.
V=$(views 30)
ww done "$RECS/c10" --session c10-w1
waitfor 8 "[ \"\$(sj c10 window.session)\" = null ]"
ww say "$RECS/c10" --from person "is the issue closed?"
waitfor 15 "[ \"\$(nwin c10)\" -ge 2 ]"
sleep 2
chk 'a failure session that ends with a plain done leaves intake on: a word starts a second session, and the close does not run again' \
  "$(nwin c10) $(grep -c 'is the issue closed' "$RECS/c10/window/events-2.jsonl" 2>/dev/null) $(views 30) $(closes 30) $(sj c10 window.close.ended_at)" \
  "2 1 $V 0 null"
# A10: a ship refusal: the run cannot go complete, so the session starts before ship.
mkclose c10s 31 "Deploy: none"
rec "$RECS/c10s" run set delivered_at null > /dev/null
rec "$RECS/c10s" run state blocked > /dev/null
rec "$RECS/c10s" run set delivered_at null > /dev/null
emit c10s "merged 7 - $TS the PR merged"
waitfor 20 "[ \"\$(nwin c10s)\" -ge 1 ]"
sleep 2
chk 'A10: a refused ship starts one session that names ship, and run_state is not complete' \
  "$(nwin c10s) $(grep -c '"line": "close-failed ship' "$RECS/c10s/window/events-1.jsonl") $(sj c10s run_state) $(closes 31)" '1 1 "blocked" 0'

# A11: a second watcher after a completed close, and after a half-done close.
ww ensure "$RECS/c2"
chk 'A11: ensure after a completed close prints complete and starts no watcher' "$out $(sj c2 window.watcher)" 'complete null'
python3 "$CREW_WINDOW_STEP" close "$RECS/c2" > /dev/null 2>&1
chk 'A11: a rerun of the close makes no second issue close' "$(closes 22)" 1
mkclose c11 32 "Deploy: none"
kill -9 "$(pid_of c11)"
rec "$RECS/c11" run set window.merged_seen "\"$TS\"" > /dev/null
rec "$RECS/c11" run set window.merged_stage_at "\"$TS\"" > /dev/null
rec "$RECS/c11" ship > /dev/null
rec "$RECS/c11" run set window.close "{\"word\":\"merged\",\"started_at\":\"$TS\",\"done\":[\"stage-merged\",\"ship\",\"stage-shipped\",\"issues\"],\"failed\":null,\"ended_at\":null}" > /dev/null
ww ensure "$RECS/c11"
chk 'A11: ensure restarts the watcher of a complete run with a half-done close' "$out" restarted
waitfor 20 "[ \"\$(sj c11 window.close.ended_at)\" != null ]"
chk 'A11: the restarted watcher ends the close, with no issue read or close and no session' \
  "$([ "$(sj c11 window.close.ended_at)" != null ] && echo ended) $(views 32) $(closes 32) $(nwin c11) $(entry c11)" 'ended 0 0 0 close=merged deliverable-1'

# R5: a failure the watcher recorded but did not hand to a session is handed over after a restart.
mkclose c12 33 "Deploy: none"
kill -9 "$(pid_of c12)"
rec "$RECS/c12" run set window.merged_seen "\"$TS\"" > /dev/null
rec "$RECS/c12" ship > /dev/null
rec "$RECS/c12" run set window.close "{\"word\":\"merged\",\"started_at\":\"$TS\",\"done\":[\"stage-merged\",\"ship\"],\"failed\":{\"step\":\"stage-shipped\",\"at\":\"$TS\",\"error\":\"x\",\"session\":null},\"ended_at\":null}" > /dev/null
ww ensure "$RECS/c12"
waitfor 15 "[ \"\$(nwin c12)\" -ge 1 ]"
sleep 2
chk 'R5: after a restart, a recorded failure starts one session that names the step' \
  "$(nwin c12) $(grep -c '"line": "close-failed stage-shipped' "$RECS/c12/window/events-1.jsonl") $(sj c12 window.close.failed.session)" '1 1 "c12-w1"'
kill -9 "$(pid_of c12)"
ww ensure "$RECS/c12"
sleep 4
chk 'R5: a second restart starts no second session for the same failure' "$(nwin c12)" 1

# The merged stage is recovered from the record after a crash between merged_seen and the stage.
mkclose c13 34
rec "$RECS/c13" run set window.merged_seen "\"$TS\"" > /dev/null
waitfor 15 "[ \"\$(sj c13 window.merged_stage_at)\" != null ]"
sleep 2
chk 'a merge seen with no merged stage gets the stage once' "$(olog c13)" '--orch c13 stage it merged'

# A failed merged stage call leaves merged_stage_at unset, and a later tick writes it after a success.
mkclose c14 37
: > "$STUB_DIR/orch-fail-c14"
emit c14 "merged 7 - $TS the PR merged"
waitfor 15 "[ \"\$(grep -c . $STUB_DIR/orch-c14.fails 2>/dev/null)\" -ge 2 ]"
chk 'a failed merged stage call writes no merged_stage_at, and the next tick calls again' \
  "$(sj c14 window.merged_stage_at) $([ "$(grep -c . "$STUB_DIR/orch-c14.fails")" -ge 2 ] && echo retried) $(olog c14 | grep -c .)" 'null retried 0'
rm -f "$STUB_DIR/orch-fail-c14"
waitfor 15 "[ \"\$(sj c14 window.merged_stage_at)\" != null ]"
sleep 2
chk 'after the call passes, a later tick writes merged_stage_at, and the stage is written once' \
  "$([ "$(sj c14 window.merged_stage_at)" != null ] && echo set) $(olog c14)" 'set --orch c14 stage it merged'
ww stop "$RECS/c14" --force

# A close that fails and writes no failed: the watcher records failed itself and starts one session, once.
CREW_WINDOW_STEP="$T/step-nofail.sh" mkclose c15 38 "Deploy: none"
emit c15 "merged 7 - $TS the PR merged"
waitfor 20 "[ \"\$(nwin c15)\" -ge 1 ]"
sleep 2
chk 'a close that writes no failed: the watcher writes failed with the step and the error of the last FAIL line, and the word' \
  "$(sj c15 window.close.failed.step) $(sj c15 window.close.failed.error) $(sj c15 window.close.failed.session) $(sj c15 window.close.word)" \
  '"close" "close: started, word merged: stub record failure" "c15-w1" "merged"'
chk 'a close that writes no failed: one session, whose event is the FAIL line' \
  "$(nwin c15) $(grep -c '"line": "close-failed close: close: started, word merged: stub record failure"' "$RECS/c15/window/events-1.jsonl")" '1 1'
ww done "$RECS/c15" --session c15-w1
waitfor 8 "[ \"\$(sj c15 window.session)\" = null ]"
after_ticks c15
after_ticks c15
chk 'a close that writes no failed: after its session ends, the watcher runs no close again and starts no session' \
  "$(grep -c . "$STUB_DIR/step-nofail-c15.log") $(nwin c15)" '1 1'
ww stop "$RECS/c15" --force
# The same with a close whose started write passed: the watcher writes failed into it, once.
: > "$STUB_DIR/step-starts-c16"
CREW_WINDOW_STEP="$T/step-nofail.sh" mkclose c16 39 "Deploy: none"
emit c16 "merged 7 - $TS the PR merged"
waitfor 20 "[ \"\$(nwin c16)\" -ge 1 ]"
sleep 2
chk 'a held close that writes no failed: the watcher writes failed into it, and one session starts with the FAIL line' \
  "$(sj c16 window.close.failed.step) $(sj c16 window.close.failed.session) $(sj c16 window.close.word) $(nwin c16) $(grep -c '"line": "close-failed close: close: stage-merged done: stub record failure"' "$RECS/c16/window/events-1.jsonl")" \
  '"close" "c16-w1" "merged" 1 1'
ww done "$RECS/c16" --session c16-w1
waitfor 8 "[ \"\$(sj c16 window.session)\" = null ]"
after_ticks c16
after_ticks c16
chk 'a held close that writes no failed: after its session ends, no close runs again and no session starts' \
  "$(grep -c . "$STUB_DIR/step-nofail-c16.log") $(nwin c16)" '1 1'
ww stop "$RECS/c16" --force

# A12: a slice record (the last slice of its goal) closes as A1 does.
rec "$RECS/slg" init "goal slg" slg sid-slg > /dev/null
rec "$RECS/slg" slice add '{"id":"s1","record":"slg-s1","reason":"one","stacks_on":null,"package":{"id":"p1","deliverable":"d1","band":"standard","file_set":["a"],"acceptance_criterion":"true"}}' > /dev/null
mkrec slg-s1
rec "$RECS/slg-s1" run set goal '"slg"' > /dev/null
rec "$RECS/slg-s1" run set slice '"s1"' > /dev/null
rec "$RECS/slg-s1" run set orchestrator '{"name":"slg-s1","item":"it"}' > /dev/null
printf 'Issue: o/r#35\nDeploy: none\n' >> "$RECS/slg-s1/charter.md"
ww start "$RECS/slg-s1" --poll 1 --quiet 2 --cap 5
P=$(pid_of slg-s1)
emit slg-s1 "merged 7 - $TS the PR merged"
waitfor 20 "[ \"\$(sj slg-s1 window.close.ended_at)\" != null ]"
waitfor 10 "gone $P slg-s1"
chk 'A12: a slice record: complete, no session, merged and shipped, one issue close, the entry, watcher gone' \
  "$(sj slg-s1 run_state) $(nwin slg-s1) $(olog slg-s1 | tr '\n' ';') $(closes 35) $(entry slg-s1) $(gone "$P" slg-s1 && echo gone)" \
  '"complete" 0 --orch slg-s1 stage it merged;--orch slg-s1 stage it shipped; 1 close=merged deliverable-1 gone'
unset CREW_WINDOW_ORCH

# ---- usage errors
ww bogus
chk 'an unknown subcommand exits 2' "$rc" 2
ww say "$RECS/orchitem" --from person
chk 'say with no text exits 2' "$rc" 2
ww start "$T/no-such-record"
chk 'start on a missing record exits 1' "$rc" 1

# ---- F1: parallel writers lose no write
mkrec lock
# review_results is a run field that a goal run never writes, so the 20 keys are the only ones.
for i in $(seq 1 20); do rec "$RECS/lock" run set "review_results.k$i" "$i" > /dev/null & done
wait
chk 'F1: 20 parallel crew-record.py writes all land' "$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))["run"]["review_results"]))' "$RECS/lock/state.json")" 20

# ---- a closed session leaves a delivered run delivered
HR="$T/hookroot"; mkdir -p "$HR"
python3 "$REC_PY" "$HR/dl" init g dl "sid-hook" > /dev/null
python3 "$REC_PY" "$HR/dl" run state delivered > /dev/null
python3 "$REC_PY" "$HR/ac" init g ac "sid-hook" > /dev/null
echo '{"session_id": "sid-hook"}' | CREW_RECORD_ROOT="$HR" python3 "$HOOK"
chk 'a closed project-lead session leaves a delivered run delivered' "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["run"]["run_state"])' "$HR/dl/state.json")" delivered
python3 "$REC_PY" "$HR/held" init g held "sid-held" > /dev/null
python3 "$REC_PY" "$HR/held" run state delivered > /dev/null
python3 "$REC_PY" "$HR/held" run set window.hold true > /dev/null
echo '{"session_id": "sid-held"}' | CREW_RECORD_ROOT="$HR" python3 "$HOOK"
chk 'a delivered run with an old window.hold of true stays delivered when its project lead session ends' "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["run"]["run_state"])' "$HR/held/state.json")" delivered
chk 'the hook still marks an active run interrupted' "$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["run"]["run_state"])' "$HR/ac/state.json")" interrupted

# ---- jerridan/crew#335: a word to a live window session
# R4 and R5 with no watcher process, so no tick runs between `say` and `next`.
mkrec word
R="$RECS/word"
ww claim "$R" --session word-s1
ww say "$R" --from orch "merge it"
chk 'R5: say to a live claimed session names the session alone' "$out" 'said
window session word-s1 is live: tell it to run next'
rec "$R" run set window.session.handle '"tmux:%88"' > /dev/null
ww say "$R" --from orch "go ahead"
chk 'R5: say to a live session names the session and its tab' "$out" 'said
window session word-s1 is live in tab tmux:%88: tell it to run next'
ww next "$R" --session word-s1
chk 'R4: next right after say prints each word once, with its sender' \
  "$(printf '%s\n' "$out" | python3 -c 'import json,sys; print(" | ".join(e["from"] + " " + e["line"] for e in map(json.loads, filter(str.strip, sys.stdin))))')" \
  'orch merge it | orch go ahead'
ww start "$R" --poll 1 --quiet 2 --cap 3600
after_ticks word
ww next "$R" --session word-s1
chk 'R4: after later ticks the session gets no word a second time' "$out $(nlines "$R/window/pending.jsonl")" ' 0'
chk 'R4: inbox.jsonl holds each word one time' "$(nlines "$R/window/inbox.jsonl")" 2
ww stop "$R" --session word-s1
after_ticks word
ww say "$R" --from orch "with intake off"
ww next "$R" --session word-s1
chk 'R4: with intake off, next gets the word at once' "$(printf '%s\n' "$out" | grep -c '"with intake off"')" 1
after_ticks word
ww next "$R" --session word-s1
chk 'R4: with intake off, the word comes one time' "$out" ''
ww start "$R"
ww say "$R" --from orch "not read"
ww done "$R" --session word-s1
waitfor 20 "[ \"\$(nwin word)\" -ge 1 ]"
chk 'R4: a word that the session did not read starts the next session' "$(nwin word) $(grep -c '"not read"' "$R/window/events-2.jsonl")" '1 1'

# A kill after the append to pending.jsonl leaves inbox_offset unmoved. A claimed
# session with no watcher process, so no tick reads the inbox first.
mkrec moved
R="$RECS/moved"
ww claim "$R" --session moved-s1
held='{"at":"2026-01-01T00:00:01Z","source":"inbox","line":"held word","from":"orch"}'
printf '%s\n' "$held" 'corrupt line' '{"at":"2026-01-01T00:00:02Z","source":"inbox","line":"later word","from":"orch"}' > "$R/window/inbox.jsonl"
printf '%s\n' "$held" > "$R/window/pending.jsonl"
ww next "$R" --session moved-s1
got=$(printf '%s\n' "$out" | grep -o 'held word\|corrupt line\|later word' | paste -sd '|')
ww next "$R" --session moved-s1
chk 'R4: next skips a word that pending.jsonl holds and an unreadable inbox line' "$got / $out" 'held word|later word / '

# R6: the watcher notices an unread word.
cat > "$T/unread-orch.sh" <<'STUB'
#!/bin/bash
[ -e "$STUB_DIR/unread-fail" ] && { echo x >> "$STUB_DIR/unread.fails"; exit 1; }
echo "$*" >> "$STUB_DIR/unread.log"
STUB
chmod +x "$T/unread-orch.sh"
export CREW_WINDOW_ORCH="$T/unread-orch.sh"
: > "$STUB_DIR/unread.log"
for n in unread alone; do
  mkrec $n
  [ $n = unread ] && rec "$RECS/$n" run set orchestrator '{"name":"orchU","item":"itU"}' > /dev/null
  ww start "$RECS/$n" --poll 1 --quiet 2 --cap 5
  ww claim "$RECS/$n" --session $n-s1
done
R="$RECS/unread"
rec "$R" run set window.session.handle '"tmux:%77"' > /dev/null
emit unread "review 970 jo $TS COMMENTED a PR event"
sleep 8
chk 'R6: a pending PR event alone raises no ask' "$(nlines "$STUB_DIR/unread.log") $(nlines "$R/window/pending.jsonl")" '0 1'
touch "$STUB_DIR/unread-fail"
ww say "$R" --from orch "first word"
ww say "$RECS/alone" --from person "a word"
sleep 2
chk 'R6: a new word raises no ask before the cap' "$(nlines "$STUB_DIR/unread.fails")" 0
waitfor 20 "[ \"\$(nlines $STUB_DIR/unread.fails)\" -ge 2 ]"
chk 'R6: an ask that failed is tried again' "$([ "$(nlines "$STUB_DIR/unread.fails")" -ge 2 ] && echo yes)" yes
rm -f "$STUB_DIR/unread-fail"
waitfor 20 "[ \"\$(nlines $STUB_DIR/unread.log)\" -ge 1 ]"
sleep 3
chk 'R6: one word raises one ask that names the session, its tab and next' \
  "$(nlines "$STUB_DIR/unread.log") $(grep -c '^--orch orchU ask itU .*unread-s1.*tmux:%77.*next' "$STUB_DIR/unread.log")" '1 1'
ww say "$R" --from orch "second word"
waitfor 20 "[ \"\$(nlines $STUB_DIR/unread.log)\" -ge 2 ]"
sleep 3
chk 'R6: a later word raises its own ask' "$(nlines "$STUB_DIR/unread.log")" 2
chk 'R6: one log line for each ask, and no stale_at' \
  "$(grep -c 'left a word unread' "$R/window/watcher.log") $(sj unread window.session.stale_at)" '2 null'
chk 'R6: with no orchestrator the watcher writes only the log line' \
  "$(grep -c 'left a word unread' "$RECS/alone/window/watcher.log") $(grep -c alone "$STUB_DIR/unread.log")" '1 0'
unset CREW_WINDOW_ORCH

echo "$((total - fails)) of $total checks passed"
[ "$fails" = 0 ]
