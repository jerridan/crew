# crew

`crew` is a Claude Code plugin: an autonomous project lead that takes one goal
to a PR ready for review and picks the cheapest model for each piece of work.
The repo root is the plugin root.

Almost every file here is markdown. Verifying a change is reading, not
running — there is no build, no test suite and no CI. The exceptions are the
three hook scripts, `hooks/session-end.py`, `hooks/pre-compact.py` and
`hooks/session-start.py` with its test `hooks/test-session-start.sh`,
the four scripts under `skills/project-lead/scripts/`,
`skills/orchestrator/scripts/crew-orch.py` with its test `test-crew-orch.sh`,
`skills/delivered-window/scripts/pr-watch.sh` and `dequeue-diagnosis.sh`,
and `skills/review/scripts/review-json.py`: they are code, run against a
seeded record (design §15.38, §15.50, §15.123, §15.124).
`skills/delivered-window/scripts/test-pr-watch-deploy.sh` tests the default
deploy signal of `pr-watch.sh`, and `test-pr-watch.sh` its `conflict` and
`dismissed` lines. `skills/delivered-window/scripts/watch-step.py`
and `pr-reply.py` are code too, and `test-watch-step.sh` and
`test-pr-reply.sh` test them with a stub `gh` (design §15.158).
`skills/delivered-window/scripts/window-watch.py` is code too, and
`test-window-watch.sh` tests it with a stub `gh`, a stub launcher, a stub
poll and the real `crew-record.py`.
`skills/orchestrator/scripts/launcher.py` and `iterm2-tabs.py` are code too,
and `test-launcher.sh` tests them with stub commands.
`skills/orchestrator/scripts/crew-usage.py` is code too, and
`test-crew-usage.py` beside it tests it with a stub `claude`.
`skills/project-lead/scripts/test-crew-stats.py` tests `crew-stats.py`
against seeded records, and `test-spend.py` tests `spend.py` against seeded
transcripts and a stub `gh`. `skills/project-lead/scripts/test-crew-record.py`
tests the `run append`, `run delete` and `run remove` commands of
`crew-record.py`, the `--if` condition of `run set` and `run append`, the
`--path` of `init`, the refusal of a bad field name, value or state
transition, `--reconcile`, an unknown id, the defaults of `package add`, the
`step` command and the `--then` form, against a seeded record.
`skills/project-lead/scripts/crew-step.py` is code too, and `test-crew-step.py` beside it tests it with a seeded repo, a bare
remote and stub `gh`, `spend.py`, `crew-orch.py`, `launcher.py` and
`crew-usage.py` commands. `hooks/test-session-end.sh` tests
`hooks/session-end.py` against seeded records.
`review-run.py` and `plan-review.py` in the same directory are code
too: `test-review-run.py` and `test-plan-review.py` test
them with stub `claude`, `codex`, `timeout` and `uuidgen` commands.
`claude plugin test`, run with `CLAUDE_CONFIG_DIR` set to a new empty
directory, runs `tests/orch-board.test.tsx` against the TypeScript mod
`hooks/orch-board.tsx`.

## Layout

| Path | What it is | What loads it |
|---|---|---|
| `.claude-plugin/plugin.json` | plugin manifest | the plugin loader |
| `.claude-plugin/marketplace.json` | marketplace entry | `/plugin marketplace add` |
| `agents/*.md` | definitions for dispatched agents | the dispatcher, at spawn time |
| `skills/project-lead/SKILL.md` | the `/crew:project-lead` entry point — the goal, the dispatch of the plan phase, then the start of the run phase from the record and a route to one path file | its skill trigger |
| `skills/delivered-window/SKILL.md`, `skills/delivered-window/references/pr-watch.md`, `skills/delivered-window/references/patch-mode.md`, `skills/delivered-window/references/ledger.md`, `skills/delivered-window/references/ship.md`, `change-request.md`, `merge-request.md`, `go-ahead-gate.md` | `crew:delivered-window`, the window session that the watcher starts for each burst of events after the hand-over, and the project lead's hand-over; the poll and the cursor of the watcher; the patch rounds of a review's findings; the dispositions, the resume list and the recovery of a round, for every run kind; the merge, the deploy and the ship word; the rules of rare events, read only when an event needs them | a window session, from its first prompt and its table "What to read for your events"; the project lead, at the hand-over; a resume of a delivered run |
| `skills/delivered-window/scripts/window-watch.py`, `skills/delivered-window/scripts/test-window-watch.sh` | the watcher with no model: one detached process per delivered run that polls the PR and the deploy, queues events, starts one window session per burst through `launcher.py window`, and closes a merged goal run with `crew-step.py close` when its burst holds only the ship word; its inbox (`say`), the session slot (`claim`, `next`, `done`) and `ensure`; the seeded test | `crew-step.py hand-over`, a window session, a review run, a resume and the orchestrator, from Bash; a person runs the test |
| `skills/delivered-window/scripts/pr-watch.sh`, `skills/delivered-window/scripts/dequeue-diagnosis.sh` | the PR watch poll: reads the PR and the cursor from `state.json`, and prints one line per new item; the diagnosis of a PR that left the merge queue | `window-watch.py`, on each poll; a window session, on a `dequeued` line |
| `skills/delivered-window/scripts/test-pr-watch-deploy.sh`, `skills/delivered-window/scripts/test-pr-watch.sh` | the seeded tests of the default deploy signal of `pr-watch.sh`, and of its `conflict` and `dismissed` lines, with a stub `gh` | a person |
| `skills/delivered-window/scripts/watch-step.py`, `skills/delivered-window/scripts/pr-reply.py` | the mechanical steps of the PR watch (the first cursor, the deploy set-up, the cursor write after a poll) and of a round's PR replies (send, find the posted ones, resolve a thread), each in one call | `window-watch.py`; a window session's Bash calls, from the plugin directory |
| `skills/delivered-window/scripts/test-watch-step.sh`, `skills/delivered-window/scripts/test-pr-reply.sh` | the seeded tests of those two scripts, with a stub `gh` and the real `crew-record.py` | a person |
| `skills/orchestrator/scripts/launcher.py`, `skills/orchestrator/scripts/iterm2-tabs.py` | the orchestrator launcher: starts, resumes, finds, lists, focuses and stops implementer sessions and window sessions in iTerm2 tabs, tmux windows or Herdr tabs, and removes their worktrees; its iTerm2 Python API helper. `skills/orchestrator/references/launcher.md` owns its interface | the orchestrator session and `window-watch.py`, from Bash |
| `skills/orchestrator/scripts/test-launcher.sh` | the seeded test of `launcher.py`, with stub `tmux`, `osascript`, `uv`, `herdr-app`, `hc`, `claude`, `ps` and `lsof` | a person |
| `skills/review/SKILL.md` | the `/crew:review` entry point: take a colleague's PR, review it, post, then the delivered window | its skill trigger |
| `skills/review/references/github-review.md`, `severity-rubric.md`, `later-round.md`, `auto-review.md` | what a review run puts on GitHub: the sanitizing, the label rule, the shapes and the post command; the severity rubric; a later round's head and base; the read of the repo's review bot | the project lead, in a review run |
| `skills/review/scripts/review-json.py` | builds a review's post JSON from the draft file's bytes | the project lead, before every review post |
| `skills/project-lead/references/park.md` | the park: when a project lead ends its session at a long wait, the waiter session that takes its place and the wake; `crew-step.md` owns the `park` and `unpark` command lines | a project lead with an orchestrator, at a long wait; a waiter, from its first prompt |
| `skills/project-lead/references/*.md` | shared references, read with `Read` | whoever is pointed at one |
| `skills/project-lead/references/slices.md`, `skills/project-lead/references/full-path.md` | the run phase of a goal split into more than one PR: the slice records, the slice-list report and the run of each slice; the resume of an older record with several packages on one deliverable, which no new run enters | the project lead, when the `plan` step says `slices` or `full` |
| `skills/project-lead/references/reviewer-blocks/*.md` | the reviewer blocks of a headless review, one file each: the review block, the later-round block with its parts, the resume prompt and the Codex sentence. A block lives in this one file | `review-run.py`, at run time |
| `skills/project-lead/scripts/review-run.py`, `plan-review.py`, `test-review-run.py`, `test-plan-review.py` | one round of a review run's headless review in one call, with its record writes (it refuses a goal run); the plan review in a `run` call and a `decide` call; their seeded tests | the project lead, from Bash, as `review-runner.md` (a review run) and `plan-review.md` say; a person runs the tests |
| `skills/orchestrator/scripts/crew-usage.py`, `skills/orchestrator/references/usage.md` | the plan usage figures of the account in `<record-root>/usage.json`: the status line wrapper, the fresh reading, `show`, `check`, `watch` and `wait`; the reference that owns the figures, the levels and the slow-down | `crew-orch.py wait` and `launch`, and the orchestrator, from Bash; a project lead with a `Usage limit:` charter line; the launcher's `--settings` value |
| `skills/orchestrator/scripts/test-crew-usage.py` | the seeded test of `crew-usage.py`, with a stub `claude` | a person |
| `skills/project-lead/scripts/crew-record.py`, `spend.py`, `crew-stats.py`, `test-crew-stats.py` | `crew-record.py` writes one `state.json` field, appends to or deletes from one list or object of `run`, writes a `decisions.md` entry or a round stamp, appends one entry to the step log with `step`, runs several of these writes in one atomic call with `--then`, adds a slice entry to `run.slices` with `slice add` (`--below` puts it under a slice), sets the goal `delivered` when every slice record handed over with `slice reconcile`, and, with an `--if` condition, writes a `run set` or `run append` only when a field matches; `test-crew-record.py` is the seeded test of `run append`, `run delete` and `run remove`, of `step` and its refusals, of the plan step and its detail `simple` or `slices`, of the `--then` form and its atomic refusal, of the `--if` condition of `run set` and `run append`, of the two-band check of `package add`, of the `--path` of `init`, of the refusal of a bad field name, value or state transition, of `--reconcile`, of an unknown package or deliverable id, of the defaults of `deliverable add` and `package add`, of the field `red_checks` and its refusals, of the go-ahead gate of `round replied` (an ungated round, a gated round with and without its go-ahead, and the gated round of an older record), of `slice add`, its refusals and `--below`, of `slice reconcile` with a goal that two calls close at one time, of the fields and step names a slice run adds, of an older record with a plan step `full`, and of the arming that only a review run takes; `spend.py` prices a run from its transcripts, by model and by role, prices its Codex tokens apart, and with `--results` reads the two result counts of each PR; `crew-stats.py` reports cost, the cost by role, the shared sessions counted once, the Codex cost, the paths, the result counts, bands, fix rounds, councils, reviews, the review catch rate, the interrupted runs in two groups (before and after the hand-over, with their count, their unmeasured count and their cost, and a count per stage), the finding labels the reviewers proposed per review kind, the skipped steps, the steps the principal of an older record replaced, the reviewer of each skeptical round, the red commit checks that ran and the ones that passed where they should have failed, the plan reviews run, blocked and skipped by the principal with their finding labels, a `kind` column and the untouched-draft rate over every record; `test-crew-stats.py` is the seeded test of `crew-stats.py`, with the two interrupted groups, their unmeasured count and the stage `unknown`, and with the two red check counts, and `test-spend.py` the seeded test of the sessions and roles that `spend.py` prices, its Codex line and its results | the project lead, from Bash; a person runs `crew-stats.py` and `test-crew-record.py` |
| `skills/project-lead/scripts/crew-step.py`, `skills/project-lead/scripts/test-crew-step.py`, `skills/project-lead/references/crew-step.md` | the fixed command sequences of a project lead, one call each (`verify --red` keeps each result on the package, and `test-crew-step.py` tests that): `launch-check`, `branch`, `verify`, `hand-over`, `cleanup`, `close`, `slices`, `restack`, `park` and `unpark`; the seeded test; the reference that owns the command line, the step lines and the exit codes | the project lead, from Bash; a person runs the test |
| `skills/orchestrator/SKILL.md` | the `/crew:orchestrator` entry point: the intake, the split, the launch, the goal message, the inbox, the merge, the wait and the close of each item of many project-lead sessions | its skill trigger |
| `skills/orchestrator/references/resume-and-close.md` | the resume of an orchestrator after a compaction or a restart, the close of an item and the close of a run | the orchestrator session |
| `skills/orchestrator/references/subagent-items.md` | the subagent item: the test that makes an item one, its record, its dispatch, its PR window, its escalation to an implementer and its close | the orchestrator session |
| `skills/orchestrator/references/orchestrator-record.md` | the orchestrator record: its files, every field, the ids, the stages, the merge value, the board and every command | whoever writes or reads an orchestrator record |
| `skills/orchestrator/scripts/crew-orch.py`, `skills/orchestrator/scripts/test-crew-orch.sh` | the only writer of the orchestrator record, and its board; its fixed sequences in one call each: `slices`, `merge`, `finalize`, `send`, `launch`, `close-item`, `digest`, `resume` and the poller `wait`; the seeded test, with a stub `gh` | an orchestrator and a project lead it started, from Bash; a person runs the test |
| `hooks/hooks.json`, `hooks/session-end.py`, `hooks/pre-compact.py`, `hooks/session-start.py` | `SessionEnd` marks a dead run interrupted, except a delivered run, which the watcher keeps, and the session that parked, which a waiter replaces; `PreCompact` logs a compaction into the run; `SessionStart`, on `compact` and `resume`, adds the `crew-orch.py resume --read-only` lines to an orchestrator session whose id the record holds | the plugin loader, in every session |
| `hooks/test-session-start.sh`, `hooks/test-session-end.sh` | the seeded tests of `session-start.py` and `session-end.py` | a person |
| `hooks/orch-board.tsx`, `types/index.d.ts` | the board pane mod: `/orch-board` draws `crew-orch.py board --json` in a pane, with its last routine events, and a row number brings that implementer's tab to the front; the mod's `$.state` contract, named in `plugin.json` `types` | the plugin loader, from `modules` in `hooks/hooks.json` |
| `tests/orch-board.test.tsx`, `tests/fixtures/` | the mod's tests, with a stub board command and a stub launcher; the board fixtures, which `test-crew-orch.sh` writes and checks | `claude plugin test`, run by a person |
| `docs/design.md` | the living spec | a person |
| `docs/design-archive.md` | the §15 entries of removed or replaced features, word for word, with their numbers; `docs/design.md` §15 keeps one line for each | a person |
| `docs/tickets.md` | the build backlog, one ticket per hand-off | a session taking a ticket |
| `docs/implementation-plan.md`, `docs/stage-2-run/`, `docs/pr-body.md` | frozen build record | a person |
| `.github/pull_request_template.md` | the PR body skeleton | GitHub, when you open a PR |

A run's own output — charter, spec, plan, state, reports, reviews — never
lands in this repo. It goes to `<record-root>/<goal-slug>/`, where the root
is `$CREW_RECORD_ROOT` or, by default, `~/.claude/crew/`.

## Build state

Stages 0 through 7 are built: four agents — the three workers and the
read-only `crew:scout` — the references, both hooks and all three of
`/crew:project-lead`'s paths. The **simple path** runs one package on
one branch under one named agent. The **full path** ran several packages in
worktrees under named IC teammates, with a merge per package and `--resume`
recovery. Both paths ran end to end before T66. Since jerridan/crew#205 the
full path only finishes an older record: a goal that deserves more than one
PR splits into **slices**, one simple-path record and one PR each, parallel
or stacked with `gh stack`. Two live runs on the fixture repo made two
parallel PRs and one stack of two PRs (§15.190). Only the seeded tests have
run a restack, a stack merge and slices under an orchestrator. A restack
conflict resolves the safe class with no model, or `restack` reports it with
an escalation and a PR comment (§15.201). One live run on the fixture repo
resolved a conflict and pushed the upper PR, with `restack` run by hand. Only
the seeded tests have run the report.
The **investigation path** takes a symptom to a diagnosis, then to a fix or to
a report ending; both endings have run, and its evidence comes from `Explore`
lookups alone (§15.172). A project lead writes a spec for every change goal
(§15.174). A project lead stays in its
session after the hand-over: the run goes `delivered`, and `complete` only on
the ship word. One item has run the whole window (§15.92). That window
separates a **change request**, one more package, from **findings**, which go
to **patch mode**: a package per group, one push, a reply per finding
(§15.94d). The **skeptical review** that opens the window, patch mode, and a
plain-language substitution of a review step have each run once, against
the fixture repo `crew-fixture-string-kit` (§15.98). The substitution is
removed: the `Skeptical reviewer` setting names the reviewer, Codex by
default, and a reviewer that cannot run stops the run (§15.197). One review run
used the default and resumed it on round 2 (§15.199). Only the seeded tests
have run the other sources of the setting and its block.

**Every other run named above predates T58 through T62 and T66**, which cut
two review steps, moved the last to after the hand-over, gave the window a
patch mode, added the substitution rule, and named every dispatch. §15.98 ran
T58 through T62's changes once each, with `ic_name: null`, so T66 stays
unexercised. T69 marks a
run's PR ready for review when its review stops, and no run has
done that yet (§15.99).
T70 keeps a delivered run's cache warm with a recurring job, and no crew run
has used it yet (§15.103). T72 is built: the delivered window is the skill
`crew:delivered-window`, with a `Monitor` watch on the PR and CI, which
replaces that job where the tool exists, and a go-ahead gate before a push or
a reply on the PR. One probe on the fixture repo ran its four checks
(§15.104). The watch's later changes, a red check and the cron fallback with a
PR are unexercised.

`/crew:review` is built and ran twice (§15.108, §15.199). The second run
resumed its reviewer on round 2 and closed at the merge. It has no reviewer
pane, and no run has seen its merge-queue line (§15.199). T78 cut its pre-review steps to
one scout and a charter template (§15.109). T82 reads the suite from the
standing instructions (a review run reads none since §15.133), labels
findings by the severity rubric, approves last, and keeps the watch past the
merge queue (§15.124). No run has exercised T78
or T82. The severity rubric on goal runs is built: the project lead labels
every review finding by it, whatever its source, and a round with no
blocking finding is the last (§15.125). No run has exercised it.

The review queue, the review-board mod and `/crew:review`'s child mode were
removed (§15.138). The principal uses a team-built skill in their place.

T87 is built: a review run cuts its one worktree under the principal's
checkout, in `.claude/worktrees/`. `Gates: ci` is gone: a review run runs no
local check (§15.133, which replaced part of §15.130). No review run has used
it.

T79 closed eleven audit issues (§15.111 onwards): the runner's checks and
allow list, standing instructions from `.claude/crew.md`, a red-test baseline
per deliverable, a gate decided by each item's author, a review that stops on
an accepted verdict, a delta re-review, whole-class fix rounds, and
`crew-record.py`'s `decision` and `round` subcommands. No run has read any of
it yet. §15.185 cut the spec critic and the split critic. T90
made a goal run's end-of-run review one **goal check** (§15.151), and
§15.176 cut it with its baseline: a goal run hands over a ready PR and ends
with no review step. No run has exercised the cut. A review run keeps the
skeptical review. T80 lets a worktree-isolated session cut its worktrees:
the `base` launch check probes one worktree base for every worktree of a run
(§15.126). No run has exercised it.

T83 is built: after a merge, the project lead arms a deploy watch, and a
successful deploy of the merge commit is the ship word. A repo with
`Deploy: none` ships at the merge, and a repo with no deploy by the default
rule ships 2 minutes after it (§15.137). The watch ran only against a seeded record, and no crew
run has used it (§15.127).

The park is built: a project lead with an orchestrator ends its session at a
long wait and a small waiter session takes its place, with the same name
(§15.168). Only the seeded tests have run it, and no crew run has used it.

The window sessions are built: the project lead ends at the hand-over, a
watcher with no model (`window-watch.py`) watches the PR, CI and the deploy,
and a small window session starts from the record for each burst of events
(§15.163). They replace the `Monitor` watch, its re-arm and the cron
fallback of T72 and T70. One review run used the watcher and one window
session, from a push to the merge (§15.199).

The watcher closes a merged goal run with no model: when a burst holds only
the ship word, it runs `crew-step.py close` and starts no session. A window
session reads only the files that its events need (§15.198). Only the seeded
tests have run the close, and no crew run has used it.

The watch and reply scripts are built: `watch-step.py` writes the first
cursor, sets up the deploy and writes the cursor for the watcher, and `pr-reply.py` posts a round's
replies and resolves their threads, each in one call (§15.158). Only their
seeded tests have run them, and no crew run has used them.

The orchestrator launcher is built (§15.140). One probe started a review
session with it in tmux, and its iTerm2 start opened no tab (§15.199). Its Herdr support ran only against
its seeded test and one probe (§15.153).

`crew-step.py` is built: it runs the set-up, the verification of a package,
the hand-over and the cleanup in one call each (`crew-step.md`). The run
that built it used `verify` once, on its own script package, and
`hand-over` once. Nothing else has run it outside its seeded test, and no
run has used `launch-check`, `branch` or `cleanup` (§15.159).

Two items in one repo take a checkout each: the project lead cuts its own when
another run holds the shared one, and `spend.py` prices every run from its own
sessions rather than from the checkout (§15.90).

The plan usage figures are built: a status line wrapper in each launched
implementer feeds one shared file, a fresh reading covers idle time, and
`check`, `watch` and `wait` give the levels, the wake line and the restart
(§15.141). The wrapper and the fresh reading ran live once each. No
orchestrator run has used them yet.
A fresh reading lowers the stored figure of a window that got a partial reset
(§15.162). Only the seeded test ran that rule.

The cost by role is built: `spend.py` prices each transcript as the project
lead, an IC, another subagent, a reviewer, a window session or a waiter, and
prices the window sessions too. `crew-stats.py` counts a session that several
records name one time in each total. A run records its path, its Codex cost
and two result counts per PR (§15.171). Only the seeded tests have run them,
and no crew run has used them.

The plan review is built: every goal run stops its ICs after their plans,
and one reviewer reads the plans before any code. It is the one review before code (§15.185). It ran once, on two
packages of the run that built it (§15.149). Its resume and subagent mode are
unexercised. Its approach questions, its reviewer setting, the Claude runner,
the owed plans and round 2 ran only in the seeded tests and three probes
(§15.185), and no crew run has used them.

The headless review and the plan review run as scripts: `review-run.py`
runs one round of the headless review in one call, and `plan-review.py` the
plan review in a `run` call and a `decide` call (§15.160). One review run ran
two rounds of `review-run.py` (§15.199).

Subagent mode is built and on trial: with the teams flag unset, every
dispatch is a background subagent. One probe passed its four checks, and no
crew run has used the mode yet (§15.131).

The orchestrator record is built: `crew-orch.py` writes it and prints its
board, and a project lead that an orchestrator started reports its stage and
its questions there (§15.139). Only the seeded test has run it.

The `crew:orchestrator` skill is built (§15.142). No crew run has used it,
except the build of the skill itself.

The orchestrator commands are built: `crew-orch.py` runs the merge, the word
to an item, the launch, the close of an item, the digest of a PR and the
resume in one call each, its poller `wait` takes the routine events with no
model turn, and the `SessionStart` hook gives a restarted orchestrator its
record (§15.166). Only the seeded tests have run them, and no orchestrator
run has used them.

A ready lower PR of a stack merges alone: `crew-orch.py merge` merges it with
every unmerged PR below it, and the item right above gets the stack rebase
word. A stack that the plan phase marks `land_together` still merges whole,
from its top item (§15.202). Only the seeded tests have run it, and no
orchestrator run has used it.

Subagent items are built: the orchestrator runs an item that passes its test
under a subagent, with no implementer session, and the record marks it with
the item field `subagent` (§15.157). Only the seeded tests have run it, and
no orchestrator run has exercised it. §15.174 widened its test: the size of
the diff is not the test. No orchestrator run has used the wider test.

The board pane is built: `crew-orch.py board --json` is the one source of the
board, and the mod `hooks/orch-board.tsx` draws it in a pane that
`/orch-board` opens (§15.143). Only its tests and `test-crew-orch.sh` have run
it, and no session has opened the pane.

The rename procedure of the orchestrator session is built: the record name
is fixed at `init`, and the orchestrator tells each live implementer a new
session name (§15.152). No run has exercised it.

The resume of an orchestrator and the close-out are built (§15.145):
`resume-and-close.md`, with `launcher.py resume`, `find` and `remove`, the
`/exit` of `stop`, and `crew-orch.py close`. Only the seeded tests have run
the scripts, and no orchestrator has resumed or closed an item with them.
The close-out changed to one pass (§15.147), and only the seeded test ran it.

T57 removed the tier above the project lead: the principal hands each goal
over itself (§15.95). Its own kill and forced-compaction probes have run
(§15.98f).

`docs/design.md` §13 holds the build order and `docs/tickets.md` the backlog.
Never write about an unbuilt stage as if it runs, or about a built one as if
a run has exercised it.

## Authority

`docs/design.md` is the spec. Read the section you are changing before you
change behavior. §15 holds the open questions and the findings from the
stage-2 run; add a new finding there.

Each reference owns one subject and is canonical for it:

- `autonomy-contract.md` — how a question is routed, when a project lead
  escalates and to whom, and how a run's spend is counted.
- `plan-phase.md` — the plan phase, which the agent `crew:plan-phase` runs:
  the scouting and `scout.md`, the spec, the preference sweep's place, the
  shape, the split and its mirror call, the re-entry, the question route and
  the result lines.
- `council.md` — the council: when a project lead convenes one, its one form
  with one advocate against the project lead's prior, the adjudication and the
  entry.
- `simple-path.md` — the loop for one package: one named IC subagent, one
  branch in this checkout, no merge. Each slice runs it.
- `slices.md` — the run phase of a goal split into more than one PR: the
  slice records, the slice-list report, the run of each slice, the branch
  and PR of a stack, and the closing report.
- `skills/delivered-window/SKILL.md` — the **delivered window** on every
  path: the PR watch, every message after the hand-over, the patch rounds,
  the go-ahead gate and the ship word.
- `full-path.md` — the resume of an older record with several packages on
  one deliverable: worktrees, IC teammates, merges and recovery. No new run
  enters it.
- `investigation-path.md` — the loop from a symptom to a diagnosis: the
  debugging checklist, the evidence files, and the two endings.
- `record-commands.md` — the project lead's read of the record: where it is,
  each `crew-record.py` command it calls, the fields it writes by hand, the
  `decision` forms, and the sections of `record-format.md` it reads on
  demand.
- `record-format.md` — the goal record: its `state.json`, `worktrees.json`
  and `decisions.md`. Every file, field, value and state transition, as the
  spec for the scripts and for a person.
- `band-rubric.md` — the model a package gets.
- `ic-contract.md` — what an IC may and may not do, and its report statuses.
- `review-output.md` — the shape every review reports its findings in.
- `plan-review.md` — the plan review, the one review before code: the
  reviewer and its default, the planning stop, the run with `plan-review.py`,
  the block, the adjudication, the owed plans, the start word and its resume.
- `plan-reviewer.md` — the plan reviewer's own instructions, which
  `plan-review.py` pipes into the runner that the `Plan reviewer` setting
  names, and the project lead does not follow.
- `skills/delivered-window/references/ledger.md` — what every round of the
  window shares: the dispositions, the rubric, the resume list and the
  recovery of a round a kill stopped.
- `skeptical-review.md` — a review run's skeptical review: its arming, its
  resume entries and its ledger. A goal run never reads it.
- `review-runner.md` — how a review run runs `review-run.py`, and the rules it
  enforces for a headless review: the `Skeptical reviewer` setting, the
  detached worktree, the instructions file, the runner, the checks, the
  session id, and the block when the reviewer cannot run.
- `resume.md` — what `--resume` reopens, re-enters and re-runs.
- `park.md` — when a project lead parks, the call, the waiter's rules and the
  wake.
- `orchestrator-report.md` — what a project lead that an orchestrator
  started writes into the orchestrator record, and when.
- `skills/review/references/github-review.md` — what a review run posts.
- `skills/review/references/severity-rubric.md` — the six labels of a review
  finding.
- `writing-standard.md` — how an instruction file and a README are written.
- `skills/orchestrator/references/orchestrator-record.md` — the orchestrator
  record and its command line.
- `skills/orchestrator/references/usage.md` — the plan usage figures, the
  levels and the orchestrator's slow-down.
- `skills/orchestrator/references/resume-and-close.md` — the resume of an
  orchestrator, the close of an item and the close of a run.
- `skills/orchestrator/references/subagent-items.md` — the subagent item: the
  test, the dispatch, the PR window, the escalation and the close.
- `skills/orchestrator/SKILL.md` — the orchestrator's own rules: the manager
  rule, the authority, the goal message, the inbox rule, the
  merge procedure and its `Merge` section, and the concurrency number.

A rule lives in exactly one file. Point at that file from anywhere else. A
second copy is worse than no copy, because nothing decides which copy wins.

## Writing rules

Read `skills/project-lead/references/writing-standard.md` before you draft or
edit any Claude instruction — a `CLAUDE.md`, a `.claude/rules/` file, a
`SKILL.md`, an agent definition, or a file under `references/`, this one
included. Check the draft against its `## Before you open the PR` checklist
before you commit. That checklist defines done.

Read its `## Writing for a person` section before you touch `README.md`, a PR
body or an issue. State the action; leave the reasoning in `docs/design.md`.
Design voice in the README is the drift that keeps coming back.
`.claude/rules/readme.md` owns the README's shape and says which change
updates which section, in the same PR.

Those prose rules are ASD-STE100 — Simplified Technical English. Apply them to
every file here, and to each commit message and PR body. Only the
container-choice check is limited to the standard's four container types.

## Constraints that are easy to get wrong

- A change to what the plugin loads — `agents/`, `skills/`, `hooks/`, or the
  manifests — bumps `version` in both `.claude-plugin/plugin.json` and
  `.claude-plugin/marketplace.json`. Keep the two values equal. Nothing else
  bumps it: `docs/`, `README.md`, `CLAUDE.md` and `LICENSE` never reach a
  plugin user, so a bump for them says a release happened when none did.
- The hierarchy is project lead → ICs. Write **project lead** in full every
  time; the bare word `lead` names no tier here (design §15.19, §15.95).
- Every dispatch of a project lead is named, except the plan phase.
  `skills/project-lead/SKILL.md`'s "Every dispatch is named" owns the rule
  whole (design §3, §15.20a, §15.20b, §15.21, §15.12, §15.20, §15.189).
- A teammate built from an agent definition **appends** the body to its default
  system prompt, in both display modes, and neither applies `skills:`. The
  split-pane mode replaced the prompt when §15.20d was written and appends it on
  2.1.268, so write an agent body that survives both (design §15.20d, §15.89e).
- Frontmatter `hooks` is ignored for teammates and banned for plugin agents.
  Crew's hooks ship in `hooks/hooks.json` (design §12, §13.1).
- A spawn-time `model` overrides an agent's frontmatter, and
  `reasoning_effort` cannot travel that way. `band-rubric.md` owns what
  follows from that (design §8, §12).
- No crew agent invokes a superpowers skill. Every superpowers process skill
  stops for a human, and removing that stop is the point of this plugin. Copy
  a checklist word for word instead, so it stays easy to re-sync (design §2,
  §14).
- Draw a diagram as text inside a fenced block, never as mermaid. Mermaid
  renders inconsistently across the places these files get read, and it
  degrades to nothing when it fails.
- `docs/implementation-plan.md` and `docs/stage-2-run/` are evidence from the
  first hand-driven run. Do not edit them, and do not repair their paths —
  they are relative to the larger plugin repo crew was built inside. Record
  what you learned from them in `docs/design.md` §15 instead.

## Communication

Report progress as you work. Name each decision as you make it. Say plainly
when something failed, or when you got it wrong. Never finish work silently —
a completed task with no reply reads as a stall.

Ask when a choice is genuinely the user's. Name the option you recommend.

## Workflow

- Branch, commit with a one-line message, open a draft PR. Crew merges only
  when the principal says to.
- Fill in `.github/pull_request_template.md` for every PR: a plain-language
  summary, the ticket link and the change type, then the agent context.
- Never hard wrap text you send to GitHub — `writing-standard.md` says why.
- Exercise a change against this checkout, never the installed copy:
  `claude --plugin-dir <path to this repo>`.
- Spawning a teammate needs no display mode: in-process is the default. Split
  panes are the opt-in: `--teammate-mode tmux` or `iterm2` (design §15.20c,
  §15.89d). Pass tmux to give each IC a pane (design §15.93).
- Set `CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION=false` for an experiment you drive
  in tmux. A suggestion lands in the input box unsent, and a session reading
  the pane cannot tell it from a person's typing (design §15.47).
- The `Skill` tool is auto-rejected in headless `claude -p`, so a probe that
  relies on invoking one passes vacuously (design §12).
