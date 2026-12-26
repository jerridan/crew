# Resume

This file owns what a project lead does when its argument is `--resume
<goal-slug>`: which record it reopens, which work it re-enters, and which path
it takes again. `SKILL.md`'s "Take the goal" sends you here.

A resume reopens the existing record, never a new directory. A `--resume`
argument carries no `Orchestrator:` line, so when `run.orchestrator` is set,
read `orchestrator-report.md` before you re-enter. Append this session's id to
`run.session_ids`, reconcile, re-enter at the first unfinished work, and
re-run nothing already finished. With `worktrees.json`, `full-path.md`'s
"Resume after a kill" owns the reconciliation; without it, `git log` on the
deliverable branch is the whole job. A resumed run writes no second charter,
spec or branch, and creates no record directory. It sends nothing to a
teammate of an earlier session: `SKILL.md`'s "Every dispatch is named" owns
the shutdown rule.

**Move `run_state` out of `interrupted` first**: to `blocked` when an
`escalations` entry has no `answer`, to `delivered` when every deliverable
holds a terminal state, and to `active` otherwise. `autonomy-contract.md`
says how to send each open ask again.

**A reconciliation is not a transition.** It rewrites `state.json` to match
git, so it can move a wrongly recorded state either way, out of a mistaken
`integrated` or `pr-opened` too. Pass `--reconcile` on that write
(`record-commands.md`). **Never move a deliverable out of `work-complete` on
git evidence alone.** Git cannot prove that state: a `work-complete`
deliverable looks like an `in-flight` one that died just before "End the
run", with commits on a branch, a clean tree and no PR. A resume that
reconciled from git alone would open the PR that the principal refused. The
evidence is in the record: the `escalations` answer that holds what the
principal said, or `diagnosis.md`'s `Outcome: no change`. Move it only when
the principal says to.

**A record that holds a package and no `spec.md` is an older run that wrote
no spec**, whether the package was dispatched or not. Finish
it as it started: write no spec and no `split.md`, and run no plan review. An undispatched package enters `simple-path.md` at "Dispatch
the IC". The PR body puts `charter.md` where `simple-path.md`'s "End the run"
puts `spec.md`.

**A record whose `run.park` is set was parked** (`park.md`). The session
runs `crew-step.py unpark` first (`crew-step.md` says what it writes), then
reads `handover.md` and the last `run.parks` entry with the rest of the
record, then re-enters as the rules below say. A usage level still at `stopped`
(`crew-usage.py check` exits 20) parks again, as `park.md` says.

**A record whose `run_state` is already `complete` is closed.** Resume
nothing, and say so in the closing message.

**A record whose `run.plan_review` exists with `status` `planning`,
`reviewing` or `blocked` died in the planning step, or waits in it.** `plan-review.md`'s "Resume in the
planning step" decides what you re-enter, before you recover any package. A
record with no `run.plan_review` takes the rules below.

**A record whose every deliverable holds a terminal state has no deliverable
left to make**: move `run_state` as above, and run `window-watch.py ensure
<record-dir>`, which restarts a dead watcher. A machine restart kills it, and
so does a crash. Then take the one session slot with `window-watch.py claim
<record-dir> --session <name>`, with a name of your own. Exit 3 means a window
session holds the slot: that session does the owed work, so say so and end.
With the slot, invoke the skill `crew:delivered-window` and work as a window
session. Which step you enter at is decided by one list, and only by it:
`crew:delivered-window`'s `references/ledger.md`, "Resume in the delivered
window". It covers every state this window can die in, and each entry names the
file that owns the work it sends you to. Handle each obligation that
`record-format.md`'s "What a delivered-window round still owes" lists, then run
`window-watch.py done <record-dir> --session <name>` and end. No resumed
session stays up for PR events. `window-watch.py status <record-dir>` prints
`intake: on|off`.

**A goal run owes no review.** An older record may hold `run.review_pending`,
`run.unreviewed_heads` or `run.window.hold` from a goal check that no longer
runs. Read none of them, and write none. A reply file may already name
packages that `packages[]` does not hold yet — recover blind and you create
one twice. The list in `ledger.md` says which comes first, so take it from the
top and do what the first matching entry says. A review run takes
`/crew:review`'s resume.

**A resume enters one of two phases.** Send each open ask again and wait
for its answer first, as above.

- **A change-path record with no package and no `plan` step is in the plan
  phase.** Take `design-step.md`'s "A resume" first. Dispatch the plan phase,
  as `SKILL.md`'s "The plan phase" says, only when that section lets you: a
  design can wait for its approval.
  `plan-phase.md`'s "Where you enter" owns where it re-enters.
- **A record with a `plan` step, or with a package, is in the run phase.**
  Take `SKILL.md`'s "Start the run phase", and re-enter at the first
  unfinished work. A record with packages and no `plan` step is older.
  The plan phase wrote the `plan` step before its last work, so the earlier
  session can have ended before that work. With `run.orchestrator` set and
  shape `slices`, that work is the `split` stage call (`plan-phase.md`'s
  "Write the split"). Before the slice-list call below, read the item with
  `crew-orch.py --orch <name> show <id>`. Make the `split` stage call only
  when the item's stage is still `spec`. `stage` sets the stage with no check
  of order, so a call on an item past `split` moves it back.
- **The path file of "Start the run phase" comes from the `detail` of the
  `plan` step**: `simple-path.md` for `simple`, `slices.md` for `slices`,
  and `full-path.md` for `full`. With no `plan` step, a record with more
  than one package, or with a `worktrees.json` entry keyed by an IC name,
  takes `full-path.md`. Any other record takes `simple-path.md`.

**A goal record with shape `slices` resumes in `slices.md`.** Run
`crew-step.py slices` again first: it creates only the slice records that do
not exist yet. With no orchestrator, run each slice whose deliverable is not
`pr-opened` or `work-complete`, in slice-list order, from its slice record by
the rules of this file. With an orchestrator, make the slice-list call again
(`orchestrator-report.md`'s "The slice list") and end your turn.

**A slice record** (`run.goal` set) resumes as any simple-path record. A
slice session that an orchestrator started works in a checkout of its own.
Before your first other step, write that checkout with `crew-record.py
<record-dir> run set repo '"<git rev-parse --show-toplevel>"'` when it differs
from `run.repo`.

**A resume picks the path too.** Read it from `run.path`. A record with no
`run.path` takes the path test in `SKILL.md`'s "Take the goal", on the
reopened `charter.md`. A record holding `diagnosis.md` took the
investigation path and got as far as the artifact. With no package and no
`plan` step, re-enter by that file's `## Outcome`. An investigation record
with no `diagnosis.md` re-enters at `investigation-path.md`'s first unfinished
phase.
