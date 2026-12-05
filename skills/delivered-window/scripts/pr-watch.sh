#!/bin/bash
# Poll one crew run's PR, and print one line per new item.
#
# usage: pr-watch.sh <record-dir> [once|deploy|deploy-once]
#
# With no second argument, the script polls every 60 seconds until the PR
# merges or closes. A PR in the merge queue
# does not stop it: the script prints `queued` once per entry into the queue,
# and `dequeued` once when the PR leaves the queue and stays open.
# With `once`, it polls one time and prints `mergeable=<m>`, then
# `isDraft=<d>` last. That is the poll of `window-watch.py`, on each tick.
#
# An open PR whose `mergeable` reads `CONFLICTING` prints one `conflict` line
# while the watch does not hold it as conflicting (`run.watch.conflict`). A
# read of `MERGEABLE`, a new head and the flip out of draft clear that state
# with no line. `UNKNOWN` and a failed read change nothing. An approval of a
# person that a push dismissed prints one `dismissed` line, from the
# `review_dismissed` events of the issue timeline since `last_polled_at`.
#
# With `deploy`, the script watches the deploy of the merge commit instead.
# It polls every 60 seconds, prints one terminal line (`deployed`,
# `no-deploy`, `deploy-failed`, `deploy-timeout` or `closed`) and exits. With
# `deploy-once`, it polls one time and prints a line only when one is due.
# With `workflow`, it reads every page of that workflow's own runs on the merge
# commit, of any event, and judges the newest. With no `environment` and no
# `workflow`, and no GitHub deployment, it judges the set of the `push` and
# `workflow_run` runs of the merge commit whose name holds `deploy` or
# `release`: `deploy-failed` at once for a failed run, and `deployed` when one
# succeeded and no run of the merge is unfinished. A failed read prints
# nothing. `pr-watch.md`, "The deploy poll", owns these rules.
# With no `environment` and no `workflow`, a repo with no GitHub deployment
# and no active workflow whose name or path holds `deploy` or `release` prints
# `no-deploy` once 2 minutes have passed since the merge, and prints nothing
# before. A deploy run or deployment that shows in those 2 minutes wins. The
# merged PR can add or rename a file under `.github/workflows/`. Then the
# 10-minute wait holds. An edit of an existing workflow file does not.
# The deploy modes read `run.deploy` from `state.json`, need no `run.watch`,
# and print nothing when `run.deploy.ended` is set.
#
# A review run (`run.kind` is `review`) makes no `gh pr checks` read, so it
# prints no `check` line.
#
# It reads its start state from `<record-dir>/state.json` at each start: the
# PR is the one deliverable `pr_url`, and the cursor is `run.watch`. So a
# re-armed monitor always runs this plugin version's poll, from the record's
# current cursor. Never copy this file into the record: a copy keeps the poll
# of the version that wrote it (design §15.123). `pr-watch.md` says what each
# line means and what the poll leaves out.

set -u

die() { printf 'pr-watch.sh: %s\n' "$1" >&2; exit 2; }

[ $# -ge 1 ] && [ $# -le 2 ] || die 'usage: pr-watch.sh <record-dir> [once|deploy|deploy-once]'
mode=${2:-loop}
case "$mode" in
  loop|once|deploy|deploy-once) ;;
  *) die "unknown mode '$mode'; use once, deploy, deploy-once or nothing" ;;
esac
state="$1/state.json"
[ -f "$state" ] || die "no state.json in $1"

PR=$(jq -r '[.deliverables[]? | .pr_url // empty] | if length == 1 then .[0] else empty end' "$state") ||
  die "cannot read $state"
[ -n "$PR" ] || die 'the record needs exactly one deliverable with a pr_url'
case "$PR" in
  https://github.com/*/*/pull/*) ;;
  *) die "pr_url '$PR' is not a GitHub PR URL" ;;
esac
R=${PR#https://github.com/}; R=${R%/pull/*}; N=${PR##*/pull/}; N=${N%%[/?#]*}

# The runs of the merge commit, one JSON object per line. Every page is read:
# `--jq` runs once per page, and each page adds its runs to the stream. Usage:
# `runs_read <api path with a query>`. A failed read returns the nonzero
# status of `gh` and prints nothing. The callers map any nonzero status to 2:
# no result for that poll.
runs_read() {
  gh api --paginate "$1" --jq '.workflow_runs[]
    | {id, name, event, status, conclusion, created_at, updated_at, workflow_id} | tojson' 2>/dev/null
}

# The named rung: `run.deploy.workflow` names one workflow. Read every page of
# that workflow's own runs, whatever their event, and judge the newest run. A
# success or a failure prints one line and sets `finished`. Any other
# conclusion is no result yet. Returns 2 when a read fails: no result.
wf_named() {
  if [ -z "$wf_ids" ]; then
    # Only a good read with a match is kept: a workflow can appear later.
    ids=$(gh api --paginate "repos/$R/actions/workflows" --jq '.workflows[]
      | select(.name == $ENV.DEP_WF) | .id' 2>/dev/null) || return 2
    wf_ids=$(printf '%s' "$ids" | tr '\n' ' ')
  fi
  all=''
  for id in $wf_ids; do
    one=$(runs_read "repos/$R/actions/workflows/$id/runs?head_sha=$oid&per_page=100") || return 2
    all="$all$one"$'\n'
  done
  r=$(printf '%s' "$all" | jq -sr '
    sort_by(.created_at) | last | select(. != null)
    | "\(.id) \(.conclusion // "null") \(.updated_at) \(.name)"' 2>/dev/null) || return 2
  [ -n "$r" ] || return 0
  seen_deploy=1
  read -r rid rconc rat rname <<< "$r"
  case "$rconc" in
    success)
      echo "deployed $rid - $rat $rname succeeded"
      finished=1 ;;
    failure|timed_out|startup_failure)
      echo "deploy-failed $rid - $rat $rname $rconc"
      finished=1 ;;
  esac
  return 0
}

# The default rung: judge the deploy runs of the merge commit. A deploy run is a
# `push` or `workflow_run` run whose name holds `deploy` or `release`. Two
# event-filtered reads give the set, so `schedule` runs are never read. A
# workflow can have more than one run on the merge commit, because a re-run
# starts a new run. Only the newest run of each workflow counts, by
# `created_at`: a superseded run does not count. A newest run that failed
# prints `deploy-failed` at once, for the one that finished last. `deployed`
# prints when a newest run succeeded and no run of the merge, deploy or not, is
# unfinished: a CI run can still start a deploy. A cancelled or skipped run
# neither blocks nor counts. Returns 2 when a read fails: no result.
wf_default() {
  push=$(runs_read "repos/$R/actions/runs?head_sha=$oid&event=push&per_page=100") || return 2
  chain=$(runs_read "repos/$R/actions/runs?head_sha=$oid&event=workflow_run&per_page=100") || return 2
  r=$(printf '%s\n%s\n' "$push" "$chain" | jq -sr '
    . as $all
    | [$all[] | select((.name // "") | test("deploy|release"; "i"))]
      | group_by(.workflow_id) | map(sort_by(.created_at) | last) as $m
    | if ($m | length) == 0 then "none"
      else ($m | map(select(.conclusion == "failure" or .conclusion == "timed_out"
                            or .conclusion == "startup_failure")) | sort_by(.updated_at) | last) as $f
        | if $f != null then "seen deploy-failed \($f.id) - \($f.updated_at) \($f.name) \($f.conclusion)"
          else ($m | map(select(.conclusion == "success")) | sort_by(.updated_at)) as $s
            | if ($s | length) > 0 and all($all[]; .status == "completed")
              then ($s | last) as $l
                | "seen deployed \($l.id) - \($l.updated_at) \($l.name) succeeded; \($s | length) deploy runs succeeded"
              else "seen wait" end end end' 2>/dev/null) || return 2
  [ "$r" != none ] || return 0
  seen_deploy=1
  case "$r" in
    "seen wait") ;;
    *) echo "${r#seen }"; finished=1 ;;
  esac
  return 0
}

# The deploy-timeout line, due when the watch has run past its limit. The
# timeout counts from the arming time, or from the merge when the record has
# none. The clock decides it, so a failed read does not stop it.
deploy_timeout() {
  late=$(jq -n --arg m "${DEP_SINCE:-$merged_at}" --argjson t "$TIMEOUT" \
    '((now - ($m | fromdateiso8601)) / 60) > $t' 2>/dev/null) || late=''
  if [ "$late" = true ]; then
    if [ -n "$seen_deploy" ]; then what='no deploy finished'; else what='no deploy seen'; fi
    echo "deploy-timeout $N - $(date -u +%Y-%m-%dT%H:%M:%SZ) $what $TIMEOUT minutes after the watch started"
    finished=1
  fi
}

# What the last good read of the PR showed, kept for a poll whose read fails.
oid=''; merged_at=''; dep_count=''; wf_has=''; wf_changed=''; wf_ids=''

deploy_poll() {
  v=$(gh pr view "$PR" --json state,mergeCommit,mergedAt \
    -q '"\(.state) \(.mergeCommit.oid // "-") \(.mergedAt // "-")"' 2>/dev/null) || v=''
  if [ -n "$v" ]; then
    set -- $v
    case "${1:-}" in
      CLOSED)
        echo "closed $N - $(date -u +%Y-%m-%dT%H:%M:%SZ) the PR closed"
        finished=1
        return 0 ;;
      MERGED)
        if [ "${2:--}" != - ] && [ "${3:--}" != - ]; then oid=$2; merged_at=$3; fi ;;
      *) return 0 ;;
    esac
  fi
  [ -n "$oid" ] && [ -n "$merged_at" ] || return 0
  seen_deploy=''
  if [ -n "$DEP_WF" ]; then
    wf_named; rc=$?
    [ -z "$finished" ] || return 0
    if [ "$rc" = 2 ]; then deploy_timeout; return 0; fi
  else
    if [ -z "$DEP_ENV" ]; then
      # The default signal. Only a nonzero count is kept: a deploy can create
      # the first deployment after the merge.
      if [ -z "$dep_count" ] || [ "$dep_count" = 0 ]; then
        dep_count=$(gh api "repos/$R/deployments?per_page=1" --jq length 2>/dev/null) || dep_count=''
      fi
      [ -n "$dep_count" ] || return 0
      if [ "$dep_count" = 0 ]; then
        # No deployment objects. The deploy and release runs on the merge
        # commit are the signal, matched by the run's name. With none, a repo with no
        # active deploy workflow, whose merged PR changed no workflow file, has
        # no deploy at all. Otherwise wait 10 minutes for a run to appear.
        wf_default; rc=$?
        [ -z "$finished" ] || return 0
        # A failed read is no result: no no-deploy line from it.
        if [ "$rc" = 2 ]; then deploy_timeout; return 0; fi
        if [ -z "$seen_deploy" ]; then
          # Only a good read is kept. A failed read keeps the 10-minute wait.
          if [ -z "$wf_has" ]; then
            wfs=$(gh api --paginate "repos/$R/actions/workflows" --jq '.workflows[]
              | select(.state == "active")
              | select(((.name // "") + " " + (.path // "")) | test("deploy|release"; "i"))
              | .id' 2>/dev/null) && wf_has=$(printf '%s\n' "$wfs" | grep -c .)
          fi
          wf_now=$wf_changed
          if [ "$wf_has" = 0 ] && [ -z "$wf_changed" ]; then
            # A merged PR that adds or renames a workflow file can add the
            # first deploy workflow. Only a good read is kept. A failed read
            # counts as changed for this poll only: the safe side.
            wf_now=1
            if files=$(gh api --paginate "repos/$R/pulls/$N/files" --jq '.[]
                | select(.status == "added" or .status == "renamed")
                | .filename' 2>/dev/null); then
              wf_changed=$(printf '%s\n' "$files" | grep -c '^\.github/workflows/' || true)
              wf_now=$wf_changed
            fi
          fi
          if [ "$wf_has" = 0 ] && [ "$wf_now" = 0 ]; then
            # The 2-minute grace: a deploy run can need seconds to appear.
            jq -n --arg m "$merged_at" '((now - ($m | fromdateiso8601)) / 60) >= 2' 2>/dev/null |
              grep -q true || return 0
            echo "no-deploy $N - $merged_at the repo has no GitHub deployments and no deploy workflow"
            finished=1
            return 0
          fi
          jq -n --arg m "$merged_at" '((now - ($m | fromdateiso8601)) / 60) >= 10' 2>/dev/null |
            grep -q true || return 0
          echo "no-deploy $N - $merged_at the repo has no GitHub deployments or deploy runs"
          finished=1
          return 0
        fi
      fi
    fi
    if [ "$dep_count" != 0 ] || [ -n "$DEP_ENV" ]; then
      # Only the newest matching deployment counts.
      dep=$(gh api "repos/$R/deployments?sha=$oid&per_page=100" --jq '
        [.[] | select(if $ENV.DEP_ENV == "" then (.production_environment == true
                 or (.environment | test("^prod(uction)?$"; "i")))
               else .environment == $ENV.DEP_ENV end)]
        | sort_by(.created_at) | last | select(. != null)
        | "\(.id) \(.environment)"' 2>/dev/null) || dep=''
      if [ -n "$dep" ]; then
        seen_deploy=1
        did=${dep%% *}; denv=${dep#* }
        st=$(gh api "repos/$R/deployments/$did/statuses" --jq '
          sort_by(.created_at) | reverse
          | (map(.state) | index("success")) as $s
          | if length == 0 then empty
            else (if .[0].state == "inactive" and $s then "success" else .[0].state end)
                 + " " + .[0].created_at end' 2>/dev/null) || st=''
        case "${st%% *}" in
          success)
            echo "deployed $did - ${st#* } $denv succeeded"
            finished=1; return 0 ;;
          failure|error)
            echo "deploy-failed $did - ${st#* } $denv ${st%% *}"
            finished=1; return 0 ;;
        esac
      fi
    fi
  fi
  deploy_timeout
  return 0
}

case "$mode" in
  deploy|deploy-once)
    jq -e '.run.deploy | type == "object"' "$state" >/dev/null 2>&1 ||
      die 'the record needs run.deploy; write it as SKILL.md "The deploy watch" says'
    # A line that was reported ends the watch. Only a re-arm clears `ended`.
    [ -z "$(jq -r '.run.deploy.ended // ""' "$state")" ] || exit 0
    export DEP_ENV DEP_WF
    DEP_ENV=$(jq -r '.run.deploy.environment // ""' "$state")
    DEP_WF=$(jq -r '.run.deploy.workflow // ""' "$state")
    DEP_SINCE=$(jq -r '.run.deploy.since // ""' "$state")
    TIMEOUT=$(jq -r '.run.deploy.timeout_minutes // 180' "$state")
    case "$TIMEOUT" in
      ''|*[!0-9]*) die "run.deploy.timeout_minutes '$TIMEOUT' is not a positive integer" ;;
    esac
    [ "$TIMEOUT" -gt 0 ] || die "run.deploy.timeout_minutes '$TIMEOUT' is not a positive integer"
    finished=''
    if [ "$mode" = deploy-once ]; then deploy_poll; exit 0; fi
    while [ -z "$finished" ]; do deploy_poll; [ -n "$finished" ] || sleep 60; done
    exit 0 ;;
esac

jq -e '.run.watch.last_polled_at and .run.watch.head' "$state" >/dev/null ||
  die 'run.watch needs last_polled_at and head; run window-watch.py start, which writes it'
export SINCE
SINCE=$(jq -r '.run.watch.last_polled_at' "$state")
seen=" $(jq -r '(.run.watch.seen_ids // []) | join(" ")' "$state") "
draft=$(jq -r 'if .run.watch.draft == true then "true" else "false" end' "$state")
head=$(jq -r '.run.watch.head' "$state")
# Whether the PR is in the merge queue, as far as this watch knows.
queued=$(jq -r 'if .run.watch.queued == true then "true" else "false" end' "$state")
# Whether the PR conflicts with its base, as far as this watch knows.
conflict=$(jq -r 'if .run.watch.conflict == true then "true" else "false" end' "$state")
# The own login. Only a good read is kept. With none, no `dismissed` line prints.
me=''
kind=$(jq -r '.run.kind // ""' "$state")
merged=''

poll() {
  # One read gives the draft state and the head. A failed read gives neither.
  pv=$(gh pr view "$PR" --json isDraft,headRefOid -q '"\(.isDraft) \(.headRefOid)"' 2>/dev/null) || pv=''
  d=''; h=''
  if [ -n "$pv" ]; then d=${pv%% *}; h=${pv#* }; fi
  if [ "$d" = true ]; then draft=true
  elif [ "$d" = false ] && [ "$draft" = true ]; then
    draft=false
    # A held conflict belongs to the draft. The flip, before the review
    # request, checks the conflict again.
    conflict=false
    echo "ready $N - $(date -u +%Y-%m-%dT%H:%M:%SZ) the PR left draft"
  fi
  # A short sha in run.watch.head is the same head, not a push.
  if [ -n "$h" ] && [ ${#head} -ge 7 ] && [ "${h#"$head"}" != "$h" ]; then head=$h; fi
  if [ -n "$h" ] && [ "$h" != "$head" ]; then
    head=$h
    # A held conflict belongs to the head it was seen on. A new head can
    # conflict again, after a rebase and a later merge to the base.
    conflict=false
    u=$(gh api "repos/$R/commits/$h" --jq '.author.login // empty' 2>/dev/null) || u=''
    echo "push $h ${u:--} $(date -u +%Y-%m-%dT%H:%M:%SZ) new head"
  fi
  revs=$(gh api --paginate "repos/$R/pulls/$N/reviews" --jq '.[]
    | ((.body // "" | gsub("\r"; "") | rtrimstr("\n") | split("\n") | last // "" | startswith("<!-- pr-review: "))) as $mark
    | (if .state == "PENDING" then "pending \(.id)"
      elif ((.body // "") != "" or .state == "APPROVED") and .submitted_at >= $ENV.SINCE and ($mark | not)
      then "review \(.id) \(.user.login) \(.submitted_at) \(.state) \(.body // "" | gsub("\r"; "") | split("\n") | first // "" | .[0:100])"
      else empty end),
      (if .state == "DISMISSED" then "was \(.id) \(.user.login) \(.commit_id // "-") \($mark)" else empty end)' 2>/dev/null) || revs=''
  # The dismissed approvals of a person, each tied to the push that dismissed it.
  # The timeline event names the prior state and the dismissal commit, and the
  # review read names the reviewer. A failed read prints no `dismissed` line.
  # The login read and the timeline read run only when the reviews read shows
  # a dismissed review that can still print a line. An event older than
  # $SINCE prints no line, as the reviews and issue comments reads.
  dis=''
  now_head=${h:-$head}
  want=''
  while read -r w rid who cid mark; do
    [ "$w" = was ] || continue
    case "$seen" in *" $rid@dismissed "*) continue ;; esac
    case "$who" in *'[bot]') continue ;; esac
    [ "$mark" = false ] && [ "$cid" != "$now_head" ] || continue
    want=1
  done <<< "$revs"
  [ -z "$want" ] || [ -n "$me" ] || me=$(gh api user --jq .login 2>/dev/null) || me=''
  if [ -n "$want" ] && [ -n "$me" ]; then
    tl=$(gh api --paginate "repos/$R/issues/$N/timeline" --jq '.[]
      | select(.event == "review_dismissed")
      | select(.created_at >= $ENV.SINCE)
      | select((.dismissed_review.state // "" | ascii_downcase) == "approved")
      | select((.dismissed_review.dismissal_commit_id // "") != "")
      | "\(.dismissed_review.review_id) \(.dismissed_review.dismissal_commit_id) \(.created_at)"' 2>/dev/null) || tl=''
    while read -r rid dc at; do
      [ -n "$rid" ] || continue
      w=$(printf '%s\n' "$revs" | awk -v id="$rid" '$1 == "was" && $2 == id { print $3, $4, $5; exit }')
      [ -n "$w" ] || continue
      read -r who cid mark <<< "$w"
      [ "$who" != "$me" ] && [ "$mark" = false ] && [ "$cid" != "$now_head" ] || continue
      case "$who" in *'[bot]') continue ;; esac
      dis="${dis}dismissed $rid@dismissed $who $at approval on ${cid:0:12} dismissed by the push ${dc:0:12}"$'\n'
    done <<< "$tl"
  fi
  export PEND=" $(printf '%s\n' "$revs" | sed -n 's/^pending //p' | tr '\n' ' ')"
  out=$( {
    printf '%s\n' "$revs" | grep '^review '
    printf '%s' "$dis"
    gh api --paginate "repos/$R/pulls/$N/comments" --jq '.[]
      | (.pull_request_review_id // 0) as $r | select($ENV.PEND | contains(" \($r) ") | not)
      | select((.body // "" | gsub("\r"; "") | rtrimstr("\n") | split("\n") | last // "" | startswith("<!-- pr-review: ")) | not)
      | "review-comment \(.id) \(.user.login) \(.created_at) \(.path):\(.line // .original_line // 0) \(.body // "" | gsub("\r"; "") | split("\n") | first // "" | .[0:100])"'
    gh api --paginate "repos/$R/issues/$N/comments" --jq '.[]
      | select(.created_at >= $ENV.SINCE)
      | select((.body // "" | gsub("\r"; "") | rtrimstr("\n") | split("\n") | last // "" | startswith("<!-- pr-review: ")) | not)
      | "comment \(.id) \(.user.login) \(.created_at) \(.body // "" | gsub("\r"; "") | split("\n") | first // "" | .[0:100])"'
    if [ "$kind" != review ]; then
      gh pr checks "$PR" --json name,bucket,link,startedAt --jq '.[]
        | select(.bucket == "fail")
        | "check \(if (.link // "") == "" then .name else .link end | gsub(" "; "_"))@\(.startedAt) - \(.startedAt) \(.name) failed"'
    fi
  } 2>/dev/null ) || true
  while IFS= read -r line; do
    [ -n "$line" ] || continue
    id=${line#* }; id=${id%% *}
    case "$seen" in *" $id "*) continue ;; esac
    seen="$seen$id "
    printf '%s\n' "$line"
  done <<< "$out"
  # Read the queue first: a merge between the two reads then shows as MERGED, which wins.
  q=$(gh api graphql -f owner="${R%/*}" -f repo="${R#*/}" -F n="$N" -f query='
    query($owner: String!, $repo: String!, $n: Int!) {
      repository(owner: $owner, name: $repo) {
        pullRequest(number: $n) { isInMergeQueue mergeQueueEntry { enqueuedAt } }
      }
    }' --jq '.data.repository.pullRequest | if .isInMergeQueue then .mergeQueueEntry.enqueuedAt // "-" else "out" end' 2>/dev/null) || q=''
  # One read gives the state, the merge time, `mergeable` and the base.
  m=$(gh pr view "$PR" --json state,mergedAt,mergeable,baseRefName \
    -q '"\(.state) \(.mergedAt) \(.mergeable) \(.baseRefName)"' 2>/dev/null) || m=''
  ms=''; mat=''; mv=''; mbase=''
  [ -z "$m" ] || read -r ms mat mv mbase <<< "$m"
  if [ "$ms" = MERGED ]; then
    merged=1
    echo "merged $N - $mat the PR merged"
  elif [ "$ms" = CLOSED ]; then
    merged=1
    echo "closed $N - $(date -u +%Y-%m-%dT%H:%M:%SZ) the PR closed"
  elif [ -n "$q" ] && [ "$q" != out ]; then
    # Loop mode prints once per entry; once mode prints on every fire.
    if [ "$queued" != true ] || [ "$mode" = once ]; then
      [ "$q" != - ] || q=$(date -u +%Y-%m-%dT%H:%M:%SZ)
      echo "queued $N - $q the PR entered the merge queue"
    fi
    queued=true
  elif [ "$q" = out ] && [ "$queued" = true ] && [ "$ms" = OPEN ]; then
    queued=false
    echo "dequeued $N - $(date -u +%Y-%m-%dT%H:%M:%SZ) left the merge queue"
  fi
  # The conflict with the base, for an open PR only. GitHub computes
  # `mergeable` lazily: `UNKNOWN` and a failed read change nothing.
  mg=''
  if [ "$ms" = OPEN ]; then
    mg=$mv
    case "$mg" in
      CONFLICTING)
        [ "$conflict" = true ] || echo "conflict $N - $(date -u +%Y-%m-%dT%H:%M:%SZ) the PR conflicts with its base $mbase"
        conflict=true ;;
      MERGEABLE) conflict=false ;;
    esac
  fi
}

if [ "$mode" = once ]; then
  poll
  echo "mergeable=$mg"
  echo "isDraft=$d"
  exit 0
fi
while [ -z "$merged" ]; do poll; sleep 60; done
