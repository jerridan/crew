#!/bin/bash
# Seeded test of the `conflict` and `dismissed` lines of pr-watch.sh, in
# `once` mode and in loop mode.
#
# usage: bash skills/delivered-window/scripts/test-pr-watch.sh
#
# It builds a record under a temp directory, puts a stub `gh` and a stub
# `sleep` first in PATH, and runs the real `pr-watch.sh`. The stub reads raw
# JSON from files under $STUB_DIR and applies the `--jq` or `-q` filter of the
# call with `jq`, as `gh` does. Each `mergeable` read takes the next value of
# `$STUB_DIR/mergeable-seq`, each `headRefOid` read the next value of
# `head-seq` and each `isDraft` read the next value of `draft-seq`, when
# that file exists. The last value repeats. Every call goes into `calls.log`. The stub `sleep` ends
# loop mode after `$STUB_DIR/polls` polls. It exits 0 only when every check
# passes.

set -u
here=$(cd "$(dirname "$0")" && pwd)
PW="$here/pr-watch.sh"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
fails=0
total=0
HEAD=1111111111111111111111111111111111111111
OLD=2222222222222222222222222222222222222222
PUSHED=3333333333333333333333333333333333333333

mkdir -p "$T/bin" "$T/rec"
cat > "$T/bin/gh" <<'STUB'
#!/bin/bash
D=$STUB_DIR
args="$*"
expr=''
prev=''
for a in "$@"; do
  case "$prev" in --jq|-q) expr=$a ;; esac
  prev=$a
done
emit() {
  [ -f "$1" ] || exit 1
  if [ -n "$expr" ]; then jq -r "$expr" "$1" || exit 1; else cat "$1"; fi
  exit 0
}
echo "$args" >> "$D/calls.log"
# next <name>: the next value of $D/<name>-seq. The last value repeats.
next() {
  n=$(cat "$D/$1-n" 2>/dev/null || echo 0)
  echo $((n + 1)) > "$D/$1-n"
  v=$(sed -n "$((n + 1))p" "$D/$1-seq")
  [ -n "$v" ] || v=$(tail -n 1 "$D/$1-seq")
  printf '%s' "$v"
}
case "$args" in
  "pr view"*)
    case "$args" in *mergeable*) [ -e "$D/fail-mergeable" ] && exit 1 ;; esac
    cp "$D/pr.json" "$D/pr-now.json"
    for f in mergeable:mergeable headRefOid:head isDraft:draft; do
      case "$args" in *"${f%%:*}"*) ;; *) continue ;; esac
      [ -f "$D/${f#*:}-seq" ] || continue
      v=$(next "${f#*:}")
      jq --arg k "${f%%:*}" --arg v "$v" '.[$k] = (if $v == "true" then true elif $v == "false" then false else $v end)' \
        "$D/pr-now.json" > "$D/pr-tmp.json" && mv "$D/pr-tmp.json" "$D/pr-now.json"
    done
    emit "$D/pr-now.json" ;;
  "pr checks"*) echo '[]' > "$D/checks.json"; emit "$D/checks.json" ;;
  "api user"*) [ -e "$D/fail-user" ] && exit 1; emit "$D/user.json" ;;
  "api graphql"*) emit "$D/queue.json" ;;
  *"/issues/7/timeline"*) [ -e "$D/fail-timeline" ] && exit 1; emit "$D/timeline.json" ;;
  *"/pulls/7/reviews"*) emit "$D/reviews.json" ;;
  *"/pulls/7/comments"*) echo '[]' > "$D/c.json"; emit "$D/c.json" ;;
  *"/issues/7/comments"*) echo '[]' > "$D/c.json"; emit "$D/c.json" ;;
  *"/commits/"*) echo '{"author":{"login":"alice"}}' > "$D/commit.json"; emit "$D/commit.json" ;;
esac
exit 1
STUB
chmod +x "$T/bin/gh"

# The stub `sleep`: loop mode sleeps after each poll. After the poll count in
# $STUB_DIR/polls, it ends the watch.
cat > "$T/bin/sleep" <<'STUB'
#!/bin/bash
n=$(cat "$STUB_DIR/sleeps" 2>/dev/null || echo 0)
echo $((n + 1)) > "$STUB_DIR/sleeps"
[ "$((n + 1))" -lt "$(cat "$STUB_DIR/polls")" ] || kill -TERM "$PPID"
exit 0
STUB
chmod +x "$T/bin/sleep"

export STUB_DIR="$T/stub"
export PATH="$T/bin:$PATH"

# setup <state> <mergeable values, space separated> [<cursor extra json>]
# HEADS and DRAFTS set the head and draft values of the PR reads, space
# separated. REVIEWS and TIMELINE set the review and timeline JSON. FAIL_MERGEABLE=1,
# FAIL_USER=1 and FAIL_TIMELINE=1 make that read fail.
setup() {
  rm -rf "$STUB_DIR"; mkdir -p "$STUB_DIR"
  printf '{"isDraft":false,"headRefOid":"%s","state":"%s","mergedAt":"2026-01-01T00:00:00Z","baseRefName":"main"}\n' \
    "$HEAD" "$1" > "$STUB_DIR/pr.json"
  printf '%s\n' $2 > "$STUB_DIR/mergeable-seq"
  [ -z "${HEADS:-}" ] || printf '%s\n' $HEADS > "$STUB_DIR/head-seq"
  [ -z "${DRAFTS:-}" ] || printf '%s\n' $DRAFTS > "$STUB_DIR/draft-seq"
  printf '{"login":"me"}\n' > "$STUB_DIR/user.json"
  printf '{"data":{"repository":{"pullRequest":{"isInMergeQueue":false,"mergeQueueEntry":null}}}}\n' > "$STUB_DIR/queue.json"
  printf '%s\n' "${REVIEWS:-[]}" > "$STUB_DIR/reviews.json"
  printf '%s\n' "${TIMELINE:-[]}" > "$STUB_DIR/timeline.json"
  [ -z "${FAIL_MERGEABLE:-}" ] || : > "$STUB_DIR/fail-mergeable"
  [ -z "${FAIL_USER:-}" ] || : > "$STUB_DIR/fail-user"
  [ -z "${FAIL_TIMELINE:-}" ] || : > "$STUB_DIR/fail-timeline"
  extra=${3:-'{}'}
  jq -n --arg h "$HEAD" --argjson x "$extra" '{
    deliverables: [{pr_url: "https://github.com/o/r/pull/7"}],
    run: {watch: ({last_polled_at: "2026-01-01T00:00:00Z", seen_ids: [], head: $h, draft: false} + $x)}}' \
    > "$T/rec/state.json"
}

ok() { total=$((total + 1)); echo "ok   $1"; }
bad() { total=$((total + 1)); fails=$((fails + 1)); echo "FAIL $1"; printf '     got: %s\n' "$2"; }

# expect <label> <mode: once or loop:<polls>> <kind> <count> [<pattern>]
# Counts the lines of <kind>, and checks each against <pattern> when given.
expect() {
  case "$2" in
    once) out=$(bash "$PW" "$T/rec" once 2>&1) ;;
    loop:*) echo "${2#loop:}" > "$STUB_DIR/polls"; out=$(bash "$PW" "$T/rec" 2>&1) ;;
  esac
  n=$(printf '%s\n' "$out" | grep -c "^$3 ")
  good=1
  [ "$n" = "$4" ] || good=''
  if [ -n "${5:-}" ] && [ "$n" != 0 ]; then
    printf '%s\n' "$out" | grep "^$3 " | grep -qv -- "$5" && good=''
  fi
  if [ -n "$good" ]; then ok "$1"; else bad "$1 (want $4 $3 lines)" "$out"; fi
}

# --- the conflict line --------------------------------------------------

setup OPEN CONFLICTING
expect 'once: CONFLICTING prints one conflict line' once conflict 1 '^conflict 7 - [0-9TZ:-]* the PR conflicts with its base main$'
out=$(bash "$PW" "$T/rec" once 2>&1)
if printf '%s\n' "$out" | grep -qx 'mergeable=CONFLICTING' && [ "$(printf '%s\n' "$out" | tail -n 1)" = 'isDraft=false' ]; then
  ok 'once: mergeable=<value> prints before isDraft, which stays last'
else bad 'once: mergeable=<value> prints before isDraft, which stays last' "$out"; fi

setup OPEN CONFLICTING '{"conflict":true}'
expect 'once: a cursor that holds the conflict prints no second line' once conflict 0

setup OPEN UNKNOWN
before=$(cat "$T/rec/state.json")
expect 'once: UNKNOWN prints no conflict line' once conflict 0
if [ "$(cat "$T/rec/state.json")" = "$before" ]; then ok 'once: UNKNOWN leaves the record as it was'
else bad 'once: UNKNOWN leaves the record as it was' "$(cat "$T/rec/state.json")"; fi

setup OPEN UNKNOWN '{"conflict":true}'
out=$(bash "$PW" "$T/rec" once 2>&1)
if printf '%s\n' "$out" | grep -qx 'mergeable=UNKNOWN' && ! printf '%s\n' "$out" | grep -q '^conflict '; then
  ok 'once: UNKNOWN on a held conflict prints only the status line'
else bad 'once: UNKNOWN on a held conflict prints only the status line' "$out"; fi

FAIL_MERGEABLE=1 setup OPEN CONFLICTING
out=$(bash "$PW" "$T/rec" once 2>&1)
if ! printf '%s\n' "$out" | grep -q '^conflict ' && printf '%s\n' "$out" | grep -qx 'mergeable='; then
  ok 'once: a failed mergeable read prints no conflict line and an empty status'
else bad 'once: a failed mergeable read prints no conflict line and an empty status' "$out"; fi

setup MERGED CONFLICTING
expect 'once: a merged PR prints no conflict line' once conflict 0
setup CLOSED CONFLICTING
expect 'once: a closed PR prints no conflict line' once conflict 0

setup OPEN 'CONFLICTING CONFLICTING'
expect 'loop: two CONFLICTING polls print one conflict line' loop:2 conflict 1
setup OPEN 'CONFLICTING MERGEABLE CONFLICTING'
expect 'loop: CONFLICTING, MERGEABLE, CONFLICTING prints two lines' loop:3 conflict 2
setup OPEN 'CONFLICTING UNKNOWN CONFLICTING'
expect 'loop: UNKNOWN between two CONFLICTING reads clears nothing' loop:3 conflict 1
setup OPEN 'MERGEABLE CONFLICTING' '{"conflict":true}'
expect 'loop: a held conflict cleared by MERGEABLE prints again' loop:2 conflict 1

# A conflict on a new head is a new conflict, even with no MERGEABLE read between.
HEADS="$HEAD $PUSHED" setup OPEN 'CONFLICTING CONFLICTING'
expect 'loop: a conflict, a new head and a conflict again print two lines' loop:2 conflict 2
HEADS="$PUSHED" setup OPEN CONFLICTING '{"conflict":true}'
expect 'once: a held conflict on a new head prints again' once conflict 1
HEADS="$PUSHED" setup OPEN UNKNOWN '{"conflict":true}'
expect 'once: a new head with UNKNOWN prints no conflict line' once conflict 0

# The flip out of draft checks the conflict again, before the review request.
DRAFTS=false setup OPEN CONFLICTING '{"draft":true,"conflict":true}'
expect 'once: a held conflict at the ready flip prints a conflict line' once conflict 1
expect 'once: the flip poll also prints the ready line' once ready 1
DRAFTS='true false' setup OPEN 'CONFLICTING CONFLICTING' '{"draft":true}'
expect 'loop: a draft that conflicts, then leaves draft, prints two lines' loop:2 conflict 2
DRAFTS=false setup OPEN MERGEABLE '{"draft":true,"conflict":true}'
expect 'once: MERGEABLE at the ready flip prints no conflict line' once conflict 0

# One PR read gives the state and mergeable.
setup OPEN CONFLICTING
bash "$PW" "$T/rec" once >/dev/null 2>&1
mv_calls=$(grep -c '^pr view.*mergeable' "$STUB_DIR/calls.log")
st_calls=$(grep -c '^pr view.*state' "$STUB_DIR/calls.log")
both=$(grep '^pr view.*mergeable' "$STUB_DIR/calls.log" | grep -c 'state')
if [ "$mv_calls $st_calls $both" = '1 1 1' ]; then ok 'once: mergeable comes from the one gh pr view call that reads state'
else bad 'once: mergeable comes from the one gh pr view call that reads state' "$(cat "$STUB_DIR/calls.log")"; fi

# --- the dismissed line ---------------------------------------------------

# review <id> <login> <state> <commit> [<body>]
review() {
  jq -nc --argjson id "$1" --arg u "$2" --arg s "$3" --arg c "$4" --arg b "${5:-}" \
    '{id: $id, user: {login: $u}, state: $s, commit_id: $c, body: $b, submitted_at: "2025-12-01T00:00:00Z"}'
}
# dismissal <review id> <prior state> <dismissal commit or empty> [<created_at>]
dismissal() {
  jq -nc --argjson id "$1" --arg s "$2" --arg c "$3" --arg at "${4:-2026-01-02T00:00:00Z}" \
    '{event: "review_dismissed", created_at: $at, actor: {login: "pusher"},
      dismissed_review: ({state: $s, review_id: $id, dismissal_message: null}
        + (if $c == "" then {} else {dismissal_commit_id: $c} end))}'
}
OTHER_EVENT='{"event":"labeled","created_at":"2026-01-02T00:00:00Z"}'

REVIEWS="[$(review 501 alice DISMISSED $OLD)]" TIMELINE="[$OTHER_EVENT,$(dismissal 501 approved $PUSHED)]" setup OPEN MERGEABLE
expect 'once: an approval that a push dismissed prints one dismissed line' once dismissed 1 \
  "^dismissed 501@dismissed alice 2026-01-02T00:00:00Z approval on ${OLD:0:12} dismissed by the push ${PUSHED:0:12}$"
expect 'loop: the dismissed line prints once over two polls' loop:2 dismissed 1

REVIEWS="[$(review 501 alice DISMISSED $OLD)]" TIMELINE="[$(dismissal 501 approved $PUSHED)]" \
  setup OPEN MERGEABLE '{"seen_ids":["501@dismissed"]}'
expect 'once: a dismissed id in seen_ids prints no line' once dismissed 0

REVIEWS="[$(review 502 alice APPROVED $OLD)]" setup OPEN MERGEABLE
expect 'once: an APPROVED review prints no dismissed line' once dismissed 0

REVIEWS="[$(review 501 alice DISMISSED $OLD)]" TIMELINE="[$(dismissal 501 APPROVED $PUSHED)]" setup OPEN MERGEABLE
expect 'once: the prior state matches in any case' once dismissed 1

REVIEWS="[$(review 501 alice DISMISSED $OLD)]" TIMELINE="[$(dismissal 501 changes_requested $PUSHED)]" setup OPEN MERGEABLE
expect 'once: a dismissed change request prints no line' once dismissed 0

REVIEWS="[$(review 501 alice DISMISSED $OLD)]" TIMELINE="[$(dismissal 501 approved '')]" setup OPEN MERGEABLE
expect 'once: a dismissal with no dismissal commit prints no line' once dismissed 0

REVIEWS="[$(review 501 me DISMISSED $OLD)]" TIMELINE="[$(dismissal 501 approved $PUSHED)]" setup OPEN MERGEABLE
expect 'once: a dismissed approval of the own login prints no line' once dismissed 0

REVIEWS="[$(review 501 'ci[bot]' DISMISSED $OLD)]" TIMELINE="[$(dismissal 501 approved $PUSHED)]" setup OPEN MERGEABLE
expect 'once: a dismissed approval of a [bot] login prints no line' once dismissed 0

REVIEWS="[$(review 501 alice DISMISSED $OLD $'Looks good.\n<!-- pr-review: r1 -->')]" TIMELINE="[$(dismissal 501 approved $PUSHED)]" setup OPEN MERGEABLE
expect 'once: a dismissed approval with the pr-review marker prints no line' once dismissed 0

REVIEWS="[$(review 501 alice DISMISSED $HEAD)]" TIMELINE="[$(dismissal 501 approved $PUSHED)]" setup OPEN MERGEABLE
expect 'once: a dismissed approval on the current head prints no line' once dismissed 0

REVIEWS="[$(review 501 alice DISMISSED $OLD)]" TIMELINE="[$(dismissal 501 approved $PUSHED)]" FAIL_TIMELINE=1 setup OPEN MERGEABLE
expect 'once: a failed timeline read prints no dismissed line' once dismissed 0

REVIEWS="[$(review 501 alice DISMISSED $OLD)]" TIMELINE="[$(dismissal 501 approved $PUSHED)]" FAIL_USER=1 setup OPEN MERGEABLE
expect 'once: a failed login read prints no dismissed line' once dismissed 0

REVIEWS="[$(review 501 alice DISMISSED $OLD)]" TIMELINE="[$(dismissal 501 approved $PUSHED 2025-12-15T00:00:00Z)]" setup OPEN MERGEABLE
expect 'once: a dismissal older than last_polled_at prints no line' once dismissed 0

# no_dismiss_reads <label>: the last run made no login read and no timeline read.
no_dismiss_reads() {
  if grep -qE '^api user|/timeline' "$STUB_DIR/calls.log"; then bad "$1" "$(cat "$STUB_DIR/calls.log")"; else ok "$1"; fi
}
REVIEWS="[$(review 502 alice APPROVED $OLD)]" TIMELINE="[$(dismissal 501 approved $PUSHED)]" setup OPEN MERGEABLE
bash "$PW" "$T/rec" once >/dev/null 2>&1
no_dismiss_reads 'once: no dismissed review, so no login read and no timeline read'
REVIEWS="[$(review 501 alice DISMISSED $OLD)]" TIMELINE="[$(dismissal 501 approved $PUSHED)]" \
  setup OPEN MERGEABLE '{"seen_ids":["501@dismissed"]}'
bash "$PW" "$T/rec" once >/dev/null 2>&1
no_dismiss_reads 'once: a seen dismissed review, so no login read and no timeline read'

echo "$((total - fails))/$total passed"
[ "$fails" = 0 ]
