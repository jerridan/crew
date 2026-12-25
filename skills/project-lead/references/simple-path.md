# Simple path

This file owns the run phase for one deliverable with one package, from the
first step after the split. `SKILL.md`'s "Start the run
phase" sends you here.

Each slice of a goal with more than one PR runs this file from its own slice
record (`slices.md`). The full path, `full-path.md`, finishes only an older
record. Nothing here applies to it, except the five rules it borrows: "Create
the branch", "The idle nudge", "Verify before you believe", "Integrate" and
"End the run".

One named agent does the work, on one branch, in the checkout
`run.checkout` names. Nothing merges. That checkout
is the target repo itself, unless another run already held it — "Create the
branch" owns that case, and it is the only one on this path that makes a
worktree.

**Every rule below runs, however small the change is.** A one-line edit is one
package, dispatched to an IC and verified like any other. You edit a file in
the target repo at "Integrate" and nowhere else, with one exception: the
fix-round breaker in "Fix rounds" below.

## Create the branch

This section owns where a run's git work happens. `full-path.md` borrows it.

**A `Branch names` section in the standing instructions replaces crew's
branch name**, `crew/<goal-slug>/<deliverable-id>`, everywhere this section
uses it (`SKILL.md`, "Standing instructions"). Pass the result with
`--branch`.

**Ask first whether another run holds this checkout.** It is held when the
launch message says so. The principal says so when they start you in a clone
another run is already working in. Read the sentence; never infer it. A
launch that says nothing is not proof, so run the call below either way: it
also reads the current branch, and a `crew/` branch with a goal slug that is
not yours is another run's.

Run `crew-step.py branch`, and pass `--held` when the launch message says the
checkout is held (`crew-step.md` owns the command line). A free checkout gets
a branch and stays shared: the project lead is idle while the IC works, so one
tree costs the run nothing. A held checkout gets a worktree of
its own under `run.worktree_base`. Two runs on one branch mix their commits,
and the run that finishes second cannot say which are its own.

**A slice that stacks on another starts from the branch below.** The call
cuts it from there and registers the stack (`crew-step.md`), so pass no
`--start-point` for it.

**A goal that stacks on the open PR of another goal starts from that PR's
branch.** This is for a record that is no slice. The `Stacks on: <PR URL>
<branch>` line of `charter.md` names that PR and `<branch>`. Cut no branch
unless `run.gh_stack.ok` is `true`: ask the principal as `plan-phase.md`'s "A
stack needs `gh stack`" says. Fetch `<branch>`. Run `crew-step.py branch` with
`--held --start-point <remote>/<branch>`. When `SKILL.md`'s "Take the goal"
detached `run.repo`, then run `git switch -` there, which puts it back. Write
`pr_base`:

```
crew-record.py <record-dir> deliverable <id> set pr_base '"<branch>"'
```

**When `hand-over` prints `FAIL push: git fetch ...` or `FAIL link: no open PR
on ...`, read the state of the PR below** with `gh pr view <PR URL> --json
state`:

- `MERGED`: move the branch to the default branch, as below.
- `CLOSED`: the code below does not land. Ask the principal whether to move to
  the default branch, wait, or stop. Do not decide it.
- `OPEN`: git or gh failed. Run `hand-over` again.

**When the PR below merged before the hand-over, move the branch to the default
branch first.** Set `pr_base` to `null` with `deliverable <id> set pr_base
null`. Fetch the default branch. Run `git rebase --onto
<remote>/<default-branch> <base>` in `run.checkout`, where `<base>` is the
deliverable's `base`. Write the new start, the sha of
`<remote>/<default-branch>`, as `base` with `deliverable <id> set base`: the
final diff reads it. Run the suite again. When a failed link left this PR open,
run `gh pr edit <url> --base <default-branch>` and `git push --force-with-lease
<remote> <branch>`. Then run `hand-over` again.

**Name the start point when the call fails for want of one.** With none, the
held branch would start at the clone's `HEAD`, which is the other run's
branch, so your draft PR would carry its unfinished commits.
`FAIL start-point` means `origin/HEAD` does not exist. Use the branch the
charter names, record the choice in `decisions.md`, and run the call again
with `--start-point`.

**In a held case, every later step reads `run.checkout` where it says
`<repo>`**: the dispatch prompt, the verification, the diff, the suite and
the push. The shared checkout is read from and never written to. `run.repo`
stays the clone you cut the worktree from, and it is the only path that
outlives the worktree.

## Dispatch the IC

Name the IC as `SKILL.md`'s "Every dispatch is named" says for this
package's first dispatch. **Before** you dispatch, write the dispatch with
one call:

```
crew-record.py <record-dir> package <id> set ic_name '"<name>"' --then package <id> set base '"<sha>"' --then package <id> state in-flight [--then deliverable <deliverable-id> state in-flight]
```

An unrecorded name lets a crash respawn reuse it; "Fix rounds" below reads
this field back. Dispatch one IC at the package's band model: `crew:ic` for
code, `crew:ic-instructions` for an instruction file. It inherits no
history, so the spawn prompt carries all of: the path line, the brief, the
file set, `run.checkout`, the interface contract, the acceptance criterion,
the global constraints section, the record root and the package id.

**The path line is one line.** It reads `IC contract: <absolute path>`. The
path is `references/ic-contract.md` under the base directory of the
project-lead skill. In a project lead session, the invocation of the skill
names that base directory. In a window session, the path is
`<project-lead-dir>/references/ic-contract.md`
(`skills/delivered-window/SKILL.md`'s "Paths" defines `<project-lead-dir>`).
Do not read the file to build the prompt, and never copy it into the prompt.
A step that names one section of it, such as "When you are done", is the one
case where you read: read that section only. The IC reads the file whole
before any other step, and says in its plan that it did. Every other IC
dispatch site points here for this line.

The standing instructions go in after the path line and before the brief, as
`SKILL.md`'s "Standing instructions" says.

**Read `plan-review.md`'s "When the plan review runs" before you write the
brief.** It decides whether this dispatch carries `Plan stop: on`. The run's
first dispatch carries it, unless that section names the case otherwise:
`Plan review: off`, a fix round and a package the delivered window adds.
With `Plan stop: on`, the IC writes `plans/<id>.md` and stops with the final
message `Plans written: <absolute paths>` (`ic-contract.md`'s "Write your plan
first"). Then run `plan-review.md` from "The planning stop" to "The start
word". When the review cannot run, the run waits for the principal
(`plan-review.md`'s "When the review cannot run"). With no `Plan stop: on`
line, the IC writes its plan and goes on, and you wait for no stop.

**Expect the contents instead of the file.** A dispatch shape that denies the
IC every record write puts the plan or report in its
final message instead, read as `SKILL.md`'s "Every dispatch is named" says.
Transcribe it, and say that you did.

The package's `base` is the head of the deliverable branch in
`run.checkout` at that moment. For the run's own
package that is the deliverable's `base`. For a package the delivered window
adds it is the head that group starts from, which is later.

**The two bases answer two questions.** The package's `base` is what
verification and recovery read, so each package is judged on its own commits.
The deliverable's `base` is what the cumulative diff reads, because it wants
the whole change.

**`base` stays `null` until the dispatch.** A `null` there is what says the
package was never dispatched, and a resume dispatches it (`SKILL.md`).

**Add the deliverable's write only when it is not terminal.** A package the
delivered window adds leaves the deliverable where it is: `crew-record.py`
refuses a move out of a terminal state, and that refusal writes nothing of
the call.

## The idle nudge

An IC's result — its idle notification, or its hand-back in subagent mode —
tells you it stopped. This section calls both an idle. Read the record before
you act on one. No hook does this: a message does. `full-path.md` borrows
this section.

**While `run.plan_review.status` is `planning`, an idle is a planning stop.**
`plan-review.md`'s "The planning stop" owns it, its one nudge included, in
place of the table below. While the status is `blocked`, an idle means
nothing: wait for the principal.

| What the record holds | The idle means | What you do |
|---|---|---|
| A report **for this dispatch** | the IC finished, or stopped and said why | Go to "Verify before you believe". |
| No such report, `nudges_used` is 0 | the IC stopped with nothing on disk | Nudge it, once. |
| No such report, `nudges_used` is 1 | the nudge did not land | Fail the package (below). |

**"For this dispatch" is the whole trick.** `reports/<id>.md` carries no round
suffix, so it survives every fix round. On the first dispatch of a package its
existence is enough. After that it is not: a round-1 report on disk would make
a round-2 IC that wrote nothing look finished, and you would verify a range
whose HEAD never moved. So from the first fix round on, the report counts only
when it carries a `## Fix round <n>` heading for the round now running ("Fix
rounds" tells the IC to append one).

An idle carries the IC's final message. When that message is the report itself
— `ic-contract.md` makes it the report when the record write was denied —
transcribe it to `reports/<id>.md`, say in the file that you transcribed it,
and go to "Verify before you believe". That is a report, not an empty idle.

**One nudge per dispatch.** `SendMessage` the IC three things: what is
missing, the absolute path to write it to, and this instruction: finish any
wait in the foreground, because a background command does not wake an idle IC.
Then increment `nudges_used` and write `state.json` before you wait again.
Read that field on every empty idle: it is the only thing that tells a resumed
session a nudge already went out.

**A second empty idle is a failure that you saw.** Verify the tree as "Verify
before you believe" says, and commit any uncommitted work yourself. Treat the
package as `BLOCKED` with cause `capability`, which `ic-contract.md`'s
`BLOCKED` row counts as a failure that earns a fix round. "Fix rounds" takes
it: on this path a fresh named IC, on the full path a message to the same IC,
and both count against the cap of two.

`nudges_used` counts one dispatch, not the life of the package. Reset it to 0
whenever you dispatch the package again: a fix round, a respawn after a
crash, or, on the full path, the next package of the territory.

## Verify before you believe

**You are the only reader of this package.** No review agent runs over it, so
this section is the whole check. `full-path.md` borrows
it, so read `<repo>` below as the checkout the calling path names:
`run.checkout` on the simple path, the IC's worktree on the full
path.

**Verify the committed tree, and nothing else.** A clean tree, here and
everywhere a crew file says "clean tree", means two things and only two: no
uncommitted change to any tracked file, and no untracked file inside the
package's file set. An untracked file outside the file set is somebody else's,
so leave it alone and never fail the check on it. Uncommitted work reaches no
diff, no branch and no PR, so a dirty tree is a fix round: the IC commits, and
you start this section again. An uncommitted change to a tracked file the file
set never named is the same fix round, with one more question in it — the IC
reverts that change, or names the file as one the package needs, and you
decide whether the file set gains it.

**Run `crew-step.py verify` once, before you read anything else**
(`crew-step.md` owns the command line and the output). It checks the tree, the
log and the file list against the file set, and it writes the diff to a patch
file (the section "verify" of `crew-step.md`, paragraph "The diff stays in a
file"). Choose its flags:

- Pass `--criterion` with the acceptance criterion on a goal run, and
  `--suite` with the suite command of `scout.md`, or `--no-suite` when the
  repo has none (below).
- Pass `--tests` with the tests of the changed code when the `CI suite:` line
  of `scout.md` names a check. `ic-contract.md`'s "Run your package's tests,
  never the suite" says which tests those are.
- Pass `--local-suite` only when the principal asked for a local run of the
  full suite, in the charter or in a message.
- Pass `--red <sha>` with the sha the IC's report gives, on a goal run, when
  the package adds the test its criterion names. Put the build in
  `--criterion` in a repo that builds before it tests. Never pass `--red` for
  a fix package from the investigation path (below).
- Pass `--pattern <regex>` with the finding's pattern on a fix or patch
  package.
- Pass `--ic-branch` on the full path (`full-path.md`).

**The IC's report is a claim, and git is the evidence.** Read the call's
output, whole. The call gives no verdict on the diff: you read it against the
declared file set, the brief and the interface contract. `band-rubric.md` says
what a `BLOCKED` cause earns.

**A code package takes two runs and one reading.** The call runs the
acceptance criterion, then the repo's test suite, or the tests of the changed
code when CI runs the suite. A review run runs neither:
see "A review run runs no test" below. Then read the diff itself, against the
brief and against the interface contract. A green suite says the tests that
exist pass, and nothing more: a defect you can name, or a `produces` signature
the diff does not honour, is a fix round with every test green.

**A prose package takes two checklists.** A `crew:ic-instructions` package has
no acceptance test, and `agents/ic-instructions.md` holds the IC to both of
these, so you apply both yourself:

- **the package's own acceptance checklist**, the one its brief names as the
  acceptance criterion;
- **`writing-standard.md`'s "Before you open the PR"**, which is that file's
  own quality checklist.

Read the diff against each checklist, item by item, and answer every item yes
or no. Pass the flags of the suite for it too, because a prose package can still
break a test.

**When `CI suite:` in `scout.md` names a check, CI runs the suite.** Run no
full suite here or at "Integrate". Pass `--suite` all the same: `verify` reads
the line and leaves the suite to CI. An absent line reads as `none`.

**When it names none, run the suite the scout found, or take the no-suite
outcome.** The suite command is the `Suite:` line of `scout.md`. A record with
no `scout.md` is older: dispatch one `crew:scout` for the suite question first,
named as
`SKILL.md`'s "Every dispatch is named" says, and write its answer to
`scout.md` as `plan-phase.md`'s "Scout" says. A repo whose `Suite:` line is
`none` has no suite to run, and **the no-suite outcome** is what
that repo gets, here and at "Integrate". Here, pass `--no-suite`: `verify`
writes `no suite` in its step entry (`crew-step.md`). The check passes on
the criterion, the checklists and the reading alone. This rule names that
outcome for every file that needs it. Never invent a command, and never read a missing
suite as a pass.

**A review run runs no test.** On a review run (`run.kind: review`) the
worktree has no installed dependencies. Pass `--no-suite` and no `--criterion`,
`--tests` or `--red`, so the call runs no test, the acceptance criterion included. The
check passes on the diff reading, the pattern grep of "A fix or patch package
is checked against the pattern", and the criterion read as text. The PR's CI
runs the test on the push. Every rule here that runs a criterion or a suite
holds for a goal run only.

**What sends a package back.** This list is the whole trigger, at every band
and on every path. Every other file points here rather than keep a second copy:

- a dirty tree at the check above;
- a failed acceptance criterion, a failed `--tests` run, or a failed suite run
  (a goal run only), but not a stop by a limit (below);
- an item answered no in either checklist of a prose package;
- a file in the diff the file set never named;
- a missing verification-tool output, when the brief named a tool
  (`ic-contract.md`'s "When you are done");
- a defect you can name in the diff, or an interface contract the diff breaks,
  whatever the tests say;
- a criterion that passes at the red commit, when the package adds the test
  its criterion names (a goal run only);
- an accepted `blocking` plan review finding that neither the diff nor the
  plan's `## Changed at start` answers (`plan-review.md`'s "Adjudicate the
  findings");
- a commit outside the IC's own branch or worktree, which only the full path
  can produce (`full-path.md`'s "Verify before you believe" runs that check).

**A stop by a limit is not a failed test.** A line that says `stopped:` says
nothing about the test, and takes no fix round by itself. Read the reason and
the diff. When the diff causes the stop, such as a test that starts itself
again, that is a defect you can name. Otherwise remove the cause, for example
with a longer `--timeout` or more free memory, and run `verify` again. When it
stops again with no cause in the diff, report a problem of the machine or of
the limit, and spend no fix round.

**When every check passes, shut down the IC**, as `SKILL.md`'s "Every dispatch
is named" says. This holds for the simple path and the delivered window only.
The full path runs this section for each package and keeps its IC for the next
message (`full-path.md`).

**A fix or patch package is checked against the pattern, not the line.** The
`--pattern` hits are every line of the deliverable's diff that matches the
pattern the finding named. Read every hit. A hit the package left unfixed is a
defect you can name. `verify` writes the pattern and the count of hits in its
step entry.

**The red commit.** `ic-contract.md`'s "Write the failing test first" owns the
meaning of the check, and `crew-step.md` owns the procedure. The call switches
the branch back before anything else: an IC may not switch branches, the
simple path's checkout may be the principal's own, and `checkout_restored` at
"End the run" records what it was left on.

**A fix package from the investigation path is exempt.** Its reproduction
failed before the dispatch and `diagnosis.md` holds that output, so run the
criterion at the branch head only (`investigation-path.md`'s `Outcome: fix`
ending).

## Fix rounds

Run a round only on a failure you saw yourself at "Verify before you believe".
Each round is a fresh dispatch, named for this package's next round as
`SKILL.md`'s "Every dispatch is named" says — read the package's `ic_name`
for the round already used, so a crash respawn never reuses it — so its
prompt carries the path line of "Dispatch the IC", and never the text of the
contract. It describes what is already committed — `git log --oneline` plus
`git diff --stat` — and carries the failing output word for word. Write the
new name with `package <id> set ic_name` alone, before you dispatch: the
package's `base` and states stay as they are. A round never changes the
package's band.

**A fix-round brief, and a patch-round brief, ask for the whole defect
class.** Tell the IC: before you report, search the whole diff of this
deliverable, `git diff <deliverable base>..HEAD`, for
every other site of the same defect class, and fix each one in this package.
The IC lists the sites it checked in its report (`ic-contract.md`'s "Report
contract").

**A fix-round brief tells the IC where its report goes.** Tell the IC: append a
`## Fix round <n>` section to `reports/<id>.md`, with `<n>` the number of this
round, and never overwrite the file. "The idle nudge" reads that heading to
tell this round's report from the last one's. The full path sends the same
brief in its message.

**Every round goes back through "Verify before you believe"** — a fix you did
not re-run is a claim. Leave only when every check there passes. Shut down the
IC of the round that failed, as `SKILL.md`'s "Every dispatch is named" says,
when you dispatch the next round. Increment
`fix_rounds_used` **before** the round runs, so a crash mid-round leaves the
count true. Two is the cap: after the second round, fix the package yourself,
or park it as `abandoned` and hand over with the failure named. Shut down the
IC at that moment too (`SKILL.md`'s "Every dispatch is named").

## Integrate

Nothing merges — the work is already on the deliverable branch. When `CI
suite:` names a check, run no suite here. Otherwise run the suite on the branch
head with `scripts/bounded-run.py --timeout 0 '<suite command>'` and read the
output, or take the no-suite outcome "Verify before you believe" defines. Add
`--no-memory-rule` when the principal asked for a local run of the full suite.
A review run takes the no-suite outcome. Then read the target repo's own
instructions for which shared files must change together, edit them, and keep
the values they require equal. Commit them, and mark the package `integrated`.

**Write back every preference answer the principal approved for recording.**
Each becomes one rule in this repo's own instruction files. Commit them here,
or the next two rules never see them. `autonomy-contract.md`'s "Record the
answer as precedent" owns the rule.

**Write the diff now**, to `diffs/<deliverable-id>-final.patch`:
`git -C <repo> diff <base>..HEAD > <path>`, `base` being the deliverable's.
Write it to the file so it never enters your context. It holds the fix rounds
and the shared-file edits you just made, and it is the record's evidence of
what the hand-over shipped.

## End the run

Write the PR body to a file first. Fill the repo's pull request template if it
has one, and put `spec.md` and `decisions.md` in the body, one long line per
paragraph and list item. Never hard wrap what you send to GitHub
(`writing-standard.md`).

**List every choice you made for the principal under `## Choices to
check`.** Put the section near the top of the body, before `spec.md`. It
holds one item for each preference you decided on your recommendation, in
the shape `autonomy-contract.md`'s "The preference sweep" gives, one for each
`unsure` finding you decided, one for each council you decided when the case
was close (`council.md`), and one for each cut under the thresholds of
trigger 7 (`autonomy-contract.md`'s "A cut is never silent"). Each item
states the choice and its reason in plain words. With no such choice, the
section holds the one line `None.` The principal reads this section to find
each choice before the merge.

**State the size.** Put the size that the plan estimated and the size built
in the PR body and in the closing report. Read the built size from `git -C
<repo> diff --shortstat <base>..HEAD`, `base` being the deliverable's:
changed lines (added plus deleted) and the file count.

**Close the issue with the PR.** For each `Issue:` line in `charter.md`, put
`Closes <owner>/<repo>#<n>` on a line of its own in the body. GitHub then
closes the issue when the PR merges into the default branch. A slice record
takes `slices.md`'s "The PR body of a slice" instead.

Read only the section "The hand-over" of `crew:delivered-window`. Do not
invoke the skill: the rest of it is for a window session. The section is the
last one in `delivered-window/SKILL.md`, in the `skills/` directory that holds
this skill. Print it with `sed -n '/^## The hand-over$/,$p' <absolute path>`.
Its `<window-watch>` is `window-watch.py` in `scripts/` beside that file.
Write `handover.md` first, and make
every other record write of the hand-over before the call. With
`run.orchestrator` set, also write the closing report below to
`<record-dir>/closing-report.md` before the call. Then run `crew-step.py
hand-over` with `--body` and `--title`, or with `--local`
for a branch that no PR carries (`crew-step.md` owns the command line and the
steps). The PR opens ready for review. With the line `PR: draft` in
`charter.md`, it opens as a draft, and the principal marks it ready. The call
records `pr_url` and sets the deliverable `pr-opened` and `run_state:
delivered`, in one write. It also starts the watcher, which queues every PR
event and starts a window session for each burst. A human merges the PR. The call also prices the run (`autonomy-contract.md`),
and it prints the processes the run left listening. Stop each one that is
yours.

When the push or `gh pr create` fails, the call prints the escalation entry
for `launch check 3: no remote`. The preference sweep writes that entry only
when the `remote` check of `autonomy-contract.md`'s "The launch checks"
failed, before the split. Found: act on the answer,
and do not ask again. "Keep the work local" means run the call again with
`--local`. "Add a remote" means one should already exist, so run the call
again. If it still fails, the promised remote never arrived: that is new
information, so escalate it now, plainly, the same way as below.

`escalation: none` means the `remote` check passed at the sweep, because
this checkout had a remote then. A push or `gh pr create` failure here is a different
problem: expired auth, a rejected push, a repo setting. Ask the principal,
plainly, and **wait for the answer**: `blocked` until it lands, then `active`.
One who already refused the PR has answered; do not ask twice. Then run the
call with `--local`: it records `work-complete` and
`run_state: delivered` in one write, with `pr_url` left `null`. Hand over the
branch.

**A worktree you cut goes after the push.** The call removes it and deletes
its `worktrees.json` entry, never with `--force` (`crew-step.md`). A refusal
means files exist nowhere else, so commit them to the branch first. A worktree
left registered is work for a human.

**The call restores the checkout at every end.** Name both branches in your
closing report, and list in it every item of the PR body's `## Choices to
check`. The report also carries the
plan review line, and the reviewer's refactor recommendations under the
heading `Refactor recommendations`: `plan-review.md`'s "The hand-over" gives
both.

**Where the report goes.**

- With no `run.orchestrator`, send it after the call, to the principal the way
  the goal arrived (`autonomy-contract.md`). A pane is not a report when nobody
  is watching it. When the call wrote a `FAIL orch` line, name it in the
  report: write nothing to the record after the call.
- With `run.orchestrator` set, the report is `closing-report.md`, written
  before the call. Its spend figure is that of the `spend.py` run before the
  PR opens. It says that `spend.transcript` of `state.json` holds the final
  figure. Send no report: "The hand-over" sends the ready line, which names
  the file.

**The report ends the work. No review follows it.** End your turn as
`crew:delivered-window`'s "The hand-over" says.

## The delivered window

The skill `crew:delivered-window` owns the window after the hand-over, on
every path. A watcher polls the PR, and a window session handles each burst of
events: the messages, the patch rounds, the go-ahead gate and the ship word.
You run none of them. `crew:delivered-window`'s "The hand-over" owns your last
steps, which come after the report. Then you end your turn. You start no
watch of your own, and you run no more turns for PR events. `resume.md` owns
a resume of a delivered run.
