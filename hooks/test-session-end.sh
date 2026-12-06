#!/usr/bin/env bash
# Seeded test of hooks/session-end.py.
#
# It uses a temporary record root and a temporary HOME, so the hook reads no
# real record. It never starts `claude`. It stops at the first failed check
# and exits non-zero.
set -u

HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/.." && pwd)
RECORD_PY="$REPO/skills/project-lead/scripts/crew-record.py"
HOOK="$HERE/session-end.py"

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
export CREW_RECORD_ROOT="$TMP/root"
export HOME="$TMP/home"
mkdir -p "$CREW_RECORD_ROOT" "$HOME"
unset CLAUDE_CONFIG_DIR CLAUDE_CODE_SESSION_ID

STEP=""
fail() {
  echo "FAIL [$STEP]: $*" >&2
  exit 1
}
pass() { echo "ok   $STEP"; }

# seed <slug> <session-id> <run_state> [<run set field> <json>]...: one record
# with one worktree entry that the session holds.
seed() {
  local slug=$1 sid=$2 rstate=$3
  shift 3
  local d="$CREW_RECORD_ROOT/$slug"
  python3 "$RECORD_PY" "$d" init "the goal" "$slug" "$sid" >/dev/null || fail "init $slug"
  python3 "$RECORD_PY" "$d" run set run_state "\"$rstate\"" >/dev/null || fail "run_state $slug"
  while [ $# -ge 2 ]; do
    python3 "$RECORD_PY" "$d" run set "$1" "$2" >/dev/null || fail "run set $1 in $slug"
    shift 2
  done
  printf '{"p1": {"worktree": "/x/p1", "session_ids": ["%s"]}}\n' "$sid" > "$d/worktrees.json"
}

# end <session-id>: run the hook as the end of that session.
end() { printf '{"session_id": "%s", "reason": "prompt_input_exit"}' "$1" | python3 "$HOOK"; }

field() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["run"]["run_state"])' "$CREW_RECORD_ROOT/$1/state.json"; }
orphaned() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["p1"].get("orphaned") is True)' "$CREW_RECORD_ROOT/$1/worktrees.json"; }

# endr <session-id> <reason json>: the end with a reason, "" for no reason.
endr() {
  if [ "$2" = "" ]; then printf '{"session_id": "%s"}' "$1" | python3 "$HOOK"
  else printf '{"session_id": "%s", "reason": %s}' "$1" "$2" | python3 "$HOOK"; fi
}
# istate <slug> <jq filter>: edit the seeded state.json.
istate() { local f="$CREW_RECORD_ROOT/$1/state.json"; jq "$2" "$f" > "$f.new" && mv "$f.new" "$f" || fail "edit $1"; }
# ientry <slug> <jq filter on the last entry>; "absent" when no list.
ientry() { jq -r "(.run.interruptions // null) as \$l | if \$l == null then \"absent\" else (\$l | last | $2) end" "$CREW_RECORD_ROOT/$1/state.json"; }
icount() { jq -r '(.run.interruptions // []) | length' "$CREW_RECORD_ROOT/$1/state.json"; }

PARK='{"reason": "usage", "by": "usage", "at": "2026-11-25T10:00:00Z", "until": null, "next": "go on", "from_session": "sess-park", "prompt": "/x/prompt-1.md", "waiter": null}'

seed parked sess-park active park "$PARK"
seed live sess-live active park null
# wpark <from_session> <waiter id>: a park whose waiter started.
wpark() { printf '{"reason": "usage", "by": "usage", "at": "2026-11-25T10:00:00Z", "until": null, "next": "go on", "from_session": "%s", "prompt": "/x/prompt-1.md", "waiter": {"name": "pl", "session_id": "%s", "tab": "tmux:%%9", "terminal": "tmux", "tab_group": "g", "model": "opus", "started_at": "2026-11-25T10:00:01Z"}}' "$1" "$2"; }
seed waitdead sess-from1 active park "$(wpark sess-from1 sess-pw1)"
seed waitfrom sess-from2 active park "$(wpark sess-from2 sess-pw2)"
seed waitother sess-from3 active park "$(wpark sess-from3 sess-pw3)"
seed delivered sess-del delivered
seed oldhold sess-oldhold delivered window '{"hold": true}'
seed woke sess-woke active park null parks \
  '[{"reason": "pause", "by": "ann", "at": "2026-11-25T09:00:00Z", "until": null, "next": "go on", "from_session": "sess-woke", "prompt": "/x/prompt-1.md", "waiter": {"name": "pl", "session_id": "sess-waiter", "tab": "tmux:%9", "terminal": "tmux", "tab_group": "g", "model": "opus", "started_at": "2026-11-25T09:00:01Z"}, "woke": {"at": "2026-11-25T09:30:00Z", "by": "resume word", "session_id": "sess-waiter"}}]'
python3 "$RECORD_PY" "$CREW_RECORD_ROOT/woke" session-id sess-waiter >/dev/null || fail "session-id woke"
seed failed sess-failed active park null parks \
  '[{"reason": "usage", "by": "usage", "at": "2026-11-25T09:00:00Z", "until": null, "next": "go on", "from_session": "sess-failed", "prompt": "/x/prompt-1.md", "waiter": null, "failed": {"step": "window", "at": "2026-11-25T09:00:02Z", "error": "no tab"}}]'

STEP="a parked run stays active when the session that parked ends"
end sess-park || fail "exit non-zero"
[ "$(field parked)" = active ] || fail "run_state is $(field parked)"
[ "$(orphaned parked)" = False ] || fail "the worktree was orphaned"
[ "$(ientry parked .stage)" = absent ] || fail "a skipped run got an interruptions entry"
pass

STEP="the waiter ends while its park holds: the run goes interrupted"
end sess-pw1 || fail "exit non-zero"
[ "$(field waitdead)" = interrupted ] || fail "run_state is $(field waitdead)"
pass

STEP="the from_session of a park with a waiter ends: the run stays active"
end sess-from2 || fail "exit non-zero"
[ "$(field waitfrom)" = active ] || fail "run_state is $(field waitfrom)"
[ "$(orphaned waitfrom)" = False ] || fail "the worktree was orphaned"
[ "$(ientry waitfrom .stage)" = absent ] || fail "a skipped run got an interruptions entry"
pass

STEP="an unrelated session ends while a park holds: the run stays active"
end sess-unrelated || fail "exit non-zero"
[ "$(field waitother)" = active ] || fail "run_state is $(field waitother)"
[ "$(field waitfrom)" = active ] || fail "run_state is $(field waitfrom)"
pass

STEP="a live run with run.park null goes interrupted"
end sess-live || fail "exit non-zero"
[ "$(field live)" = interrupted ] || fail "run_state is $(field live)"
[ "$(orphaned live)" = True ] || fail "the worktree was not orphaned"
pass

STEP="a delivered run stays delivered"
end sess-del || fail "exit non-zero"
[ "$(field delivered)" = delivered ] || fail "run_state is $(field delivered)"
[ "$(ientry delivered .stage)" = absent ] || fail "a skipped run got an interruptions entry"
pass

STEP="a delivered run with an old window.hold of true stays delivered"
end sess-oldhold || fail "exit non-zero"
[ "$(field oldhold)" = delivered ] || fail "run_state is $(field oldhold)"
[ "$(ientry oldhold .stage)" = absent ] || fail "a skipped run got an interruptions entry"
pass

STEP="the old session ends after the waiter's unpark: the run stays active"
end sess-woke || fail "exit non-zero"
[ "$(field woke)" = active ] || fail "run_state is $(field woke)"
[ "$(orphaned woke)" = False ] || fail "the worktree was orphaned"
[ "$(ientry woke .stage)" = absent ] || fail "a skipped run got an interruptions entry"
pass

STEP="the waiter that took the run over still ends the run when it ends"
end sess-waiter || fail "exit non-zero"
[ "$(field woke)" = interrupted ] || fail "run_state is $(field woke)"
pass

STEP="a failed park leaves its session live: its end interrupts the run"
end sess-failed || fail "exit non-zero"
[ "$(field failed)" = interrupted ] || fail "run_state is $(field failed)"
pass

# A goal split into slices (jerridan/crew#205): the goal record and its slice
# records keep the rules of any record. One session ran the goal and both
# slices: the slice that handed over stays delivered, the live ones go
# interrupted. A delivered goal record stays delivered. A slice record that
# names no session (the orchestrator case) stays as it was.
# slices <goal slug>: the slice list a, then b on a, written with slice add.
slices() {
  python3 "$RECORD_PY" "$CREW_RECORD_ROOT/$1" slice add "{\"id\": \"a\", \"record\": \"$1-a\", \"reason\": \"r\", \"stacks_on\": null, \"package\": {\"id\": \"p-a\"}}" \
    --then slice add "{\"id\": \"b\", \"record\": \"$1-b\", \"reason\": \"r\", \"stacks_on\": \"a\", \"package\": {\"id\": \"p-b\"}}" \
    >/dev/null || fail "slice add in $1"
}
seed goal-s sess-slices active
slices goal-s
seed goal-s-a sess-slices delivered goal '"goal-s"' slice '"a"'
seed goal-s-b sess-slices active goal '"goal-s"' slice '"b"'
seed goal-d sess-goal-del delivered
slices goal-d
seed goal-o-a sess-orch-goal active goal '"goal-o"' slice '"a"' session_ids '[]'

STEP="slices: the session of a goal and its slices ends: live records go interrupted, a delivered slice stays"
end sess-slices || fail "exit non-zero"
[ "$(field goal-s)" = interrupted ] || fail "goal record run_state is $(field goal-s)"
[ "$(field goal-s-b)" = interrupted ] || fail "live slice run_state is $(field goal-s-b)"
[ "$(field goal-s-a)" = delivered ] || fail "delivered slice run_state is $(field goal-s-a)"
[ "$(ientry goal-s-a .stage)" = absent ] || fail "a delivered slice got an interruptions entry"
pass

STEP="slices: a delivered goal record stays delivered"
end sess-goal-del || fail "exit non-zero"
[ "$(field goal-d)" = delivered ] || fail "run_state is $(field goal-d)"
[ "$(ientry goal-d .stage)" = absent ] || fail "a skipped run got an interruptions entry"
pass

STEP="slices: a slice record that names no session stays active when the goal session ends"
end sess-orch-goal || fail "exit non-zero"
[ "$(field goal-o-a)" = active ] || fail "run_state is $(field goal-o-a)"
[ "$(ientry goal-o-a .stage)" = absent ] || fail "a skipped run got an interruptions entry"
pass

# The stage of the interruption (`record-format.md`, run.interruptions): one
# case for each of the six stages, each with its own reason.
# stagecase <slug> <stage> <reason>: end the session and check the entry.
stagecase() {
  STEP="stage $2: the entry holds the stage, the reason and a time"
  end_reason=$3
  endr "sess-$1" "\"$end_reason\"" || fail "exit non-zero"
  [ "$(field "$1")" = interrupted ] || fail "run_state is $(field "$1")"
  [ "$(ientry "$1" .stage)" = "$2" ] || fail "stage is $(ientry "$1" .stage)"
  [ "$(ientry "$1" .reason)" = "$end_reason" ] || fail "reason is $(ientry "$1" .reason)"
  [ "$(ientry "$1" '.at | type')" = string ] || fail "at is not set"
  [ "$(ientry "$1" '.at | test("^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:]+Z$")')" = true ] || fail "at is not ISO-8601 UTC: $(ientry "$1" .at)"
  pass
}
seed st-after sess-st-after blocked delivered_at '"2026-11-25T10:00:00Z"'
seed st-slices sess-st-slices active
slices st-slices
seed st-review sess-st-review active kind '"review"'
seed st-flight sess-st-flight active
istate st-flight '.packages = [{"id":"a","state":"integrated"},{"id":"b","state":"in-flight"}]'
seed st-built sess-st-built active
istate st-built '.packages = [{"id":"a","state":"integrated"},{"id":"b","state":"abandoned"}]'
seed st-none sess-st-none active
seed st-pending sess-st-pending active
istate st-pending '.packages = [{"id":"a","state":"pending"},{"id":"b","state":"abandoned"}]'
seed st-first sess-st-first active kind '"review"' delivered_at '"2026-11-25T10:00:00Z"'
stagecase st-after after-hand-over blocked_reason
stagecase st-slices slices clear
stagecase st-review review-round logout
stagecase st-flight package-in-flight prompt_input_exit
stagecase st-built before-hand-over other
stagecase st-none before-dispatch resume
stagecase st-pending before-dispatch other

STEP="stage order: a delivered review run is after-hand-over, the first rule"
endr sess-st-first '"logout"' || fail "exit non-zero"
[ "$(ientry st-first .stage)" = after-hand-over ] || fail "stage is $(ientry st-first .stage)"
pass

STEP="a missing reason is stored as null"
seed st-noreason sess-st-noreason active
endr sess-st-noreason "" || fail "exit non-zero"
[ "$(field st-noreason)" = interrupted ] || fail "run_state is $(field st-noreason)"
[ "$(ientry st-noreason '.reason | type')" = null ] || fail "reason is $(ientry st-noreason .reason)"
pass

STEP="a reason that is not a string is stored as null"
seed st-badreason sess-st-badreason active
endr sess-st-badreason '{"a": 1}' || fail "exit non-zero"
[ "$(field st-badreason)" = interrupted ] || fail "run_state is $(field st-badreason)"
[ "$(ientry st-badreason '.reason | type')" = null ] || fail "reason is $(ientry st-badreason .reason)"
pass

STEP="an unreadable stage still marks the run interrupted, with a null stage"
seed st-badstate sess-st-badstate active
istate st-badstate '.packages = "none"'
endr sess-st-badstate '"logout"' || fail "exit non-zero"
[ "$(field st-badstate)" = interrupted ] || fail "run_state is $(field st-badstate)"
[ "$(ientry st-badstate '.stage | type')" = null ] || fail "stage is $(ientry st-badstate .stage)"
[ "$(ientry st-badstate .reason)" = logout ] || fail "reason is $(ientry st-badstate .reason)"
pass

STEP="a run that is interrupted, resumed and interrupted again keeps both entries"
seed st-twice sess-st-twice active
endr sess-st-twice '"logout"' || fail "exit non-zero"
python3 "$RECORD_PY" "$CREW_RECORD_ROOT/st-twice" run set run_state '"active"' --reconcile >/dev/null || fail "resume st-twice"
istate st-twice '.packages = [{"id":"a","state":"in-flight"}]'
endr sess-st-twice '"clear"' || fail "exit non-zero"
[ "$(icount st-twice)" = 2 ] || fail "entries: $(icount st-twice)"
[ "$(ientry st-twice .stage)" = package-in-flight ] || fail "last stage is $(ientry st-twice .stage)"
[ "$(jq -r '.run.interruptions[0].stage' "$CREW_RECORD_ROOT/st-twice/state.json")" = before-dispatch ] || fail "first stage changed"
pass

STEP="bad stdin exits 0"
printf 'not json' | python3 "$HOOK" || fail "exit non-zero"
pass

echo "all checks passed"
