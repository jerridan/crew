# Simple path

This file owns the run for one deliverable with one package (design §9.1), from
the point where `SKILL.md` has the charter, the record, the spec and the shape.

The full path is `full-path.md`. Nothing here applies to it, except the four
rules it borrows: "Create the branch", "Verify before you believe",
"Integrate" and "End the run".

One named agent does the work, on one branch, in the checkout
`run.checkout` names. Nothing merges. That checkout
is the target repo itself, unless another run already held it — "Create the
branch" owns that case, and it is the only one on this path that makes a
worktree.

**Every rule below runs, however small the change is.** A one-line edit is one
package, dispatched to an IC and verified like any other. You edit a file in
the target repo at "Integrate" and nowhere else, with one exception: the
fix-round breaker in "Fix rounds" below (design §9.1, §9.3, §10).

## Write the split

This section owns `split.md`, your decomposition: its format and its rules.
`full-path.md`'s "Write the split" borrows it. On this path, write one
deliverable and one package, banded by `band-rubric.md`, mirrored into
`state.json`'s `packages[]`.

The one package consumes and produces nothing, and its acceptance criterion is
the charter's. Its file set is the files the change touches, less any shared
file. "Integrate" is where you edit those.

**The format.** One section per deliverable, in run order. One subsection per
package, with the packages of one territory together, in the order that
territory's IC works them:

```markdown
# Split: <goal>

## Global Constraints

Project-wide requirements, copied verbatim from `spec.md` — version floors,
dependency limits, naming rules, platform requirements (design §5). Every
package's requirements include these, and the project lead injects this section
into every IC spawn prompt.

## Deliverable <deliverable-id> — <title>

Branch: crew/<goal-slug>/<deliverable-id>
Depends on: <deliverable-id> | nothing

### Package <package-id>

Territory: <file-tree region>
Band: <standard | deep>[ — <justification, required for deep>]
File set:
- <path>
Consumes:
- <exact signature, or "nothing">
Produces:
- <exact signature>
Acceptance criterion: <executable test, or the checklist path>
```

**The rules the format carries:**

- **Every package states all four invariants** (design §5): an acceptance
  criterion that its own changes satisfy, a file set disjoint from every
  concurrent sibling, a written interface contract, and a band. A package
  that misses one is not dispatchable.
- **`Consumes` and `Produces` carry exact signatures**, not descriptions. An
  IC cannot see its siblings' worktrees, so this block is the only channel
  between packages.
- **A `deep` band needs a written justification** on the `Band` line (design
  §8). `standard` does not.
- **Territories set what runs in parallel**, not the deliverable. The
  packages inside one territory run in order, top to bottom, in one IC's
  worktree (design §5). `Depends on` orders the deliverables, which run in
  sequence.
- **`Consumes` names an earlier package, never a concurrent one**: an earlier
  package in its own territory, a package from an earlier deliverable, or
  code the repo already holds. An entry that names a package in a concurrent
  territory is a serialization bug.
- **The verification tool is the first package.** When a criterion needs a
  tool the repo does not have — a screenshot diff, an audit, a comparison —
  build it first. Its IC proves it deterministic against a known-equal pair
  before any package that uses it starts. Every later brief names the tool
  (design §15.50).
- **Shared files never appear in a package's file set.** Version manifests,
  lockfiles, barrel and `index` files, and shared config are yours, at
  integration (design §5).

**`state.json` wins over `split.md`.** Each package's `id`, `territory`,
`band`, `file_set`, `interface_contract` and `acceptance_criterion` hold the
same values in both. When the two disagree, rewrite `split.md` to match.
`split.md` adds the global constraints, the band justifications and the
deliverable order.

**Mirror the split with one call**, after you write `split.md`. Chain one
`package add` for each package. Add the sweep's step entry only when the
sweep decided no question (`autonomy-contract.md`'s "The preference sweep"):

```
crew-record.py <record-dir> package add '<json>' [--then package add '<json>']... [--then step sweep --detail none]
```

**A re-plan (design §10) overwrites `split.md` in place.** `decisions.md`
holds why the split changed.

## Create the branch

This section owns where a run's git work happens. `full-path.md` borrows it
(design §15.90).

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
tree costs the run nothing (design §9.1). A held checkout gets a worktree of
its own under `run.worktree_base`. Two runs on one branch mix their commits,
and the run that finishes second cannot say which are its own.

**Name the start point when the call fails for want of one.** With none, the
held branch would start at the clone's `HEAD`, which is the other run's
branch, so your draft PR would carry its unfinished commits (design §15.79c).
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
history, so the spawn prompt carries all of: `ic-contract.md`'s full text,
the brief, the file set, `run.checkout`, the interface contract, the
acceptance criterion, the global constraints section, the record root, the
package id, and the dispatch mode (`SKILL.md`'s "Every dispatch is named").
The standing instructions go in after the contract and
before the brief, as `SKILL.md`'s "Standing instructions" says.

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
IC every record write (§15.26b, §15.31b) puts the plan or report in its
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

## Verify before you believe

**You are the only reader of this package.** No review agent runs over it
(design §15.94d), so this section is the whole check. `full-path.md` borrows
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
log and the file list against the file set, and it prints the full diff last.
Choose its flags:

- Pass `--criterion` with the acceptance criterion on a goal run, and
  `--suite` with the scout's command, or `--no-suite` when the repo has none
  (below).
- Pass `--red <sha>` with the sha the IC's report gives, on a goal run, when
  the package adds the test its criterion names (design §7). Put the build in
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
acceptance criterion, then the repo's test suite. A review run runs neither:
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
or no. Then run the suite, because a prose package can still break a test.

**Run the suite the scout found, or take the no-suite outcome.** `SKILL.md`'s
"Scout" asks what runs the suite, and that answer is the command. A repo whose
scout reported none has no suite to run, and **the no-suite outcome** is what
that repo gets, here and at "Integrate". Here, pass `--no-suite`: `verify`
writes `no suite` in its step entry (`crew-step.md`). The check passes on
the criterion, the checklists and the reading alone. This rule names that
outcome for every file that needs it. Never invent a command, and never read a missing
suite as a pass.

**A review run runs no test.** On a review run (`run.kind: review`) the
worktree has no installed dependencies. Pass `--no-suite` and no `--criterion`
or `--red`, so the call runs no test, the acceptance criterion included. The
check passes on the diff reading, the pattern grep of "A fix or patch package
is checked against the pattern", and the criterion read as text. The PR's CI
runs the test on the push. Every rule here that runs a criterion or a suite
holds for a goal run only.

**What sends a package back.** This list is the whole trigger, at every band
and on every path. Every other file points here rather than keep a second copy:

- a dirty tree at the check above;
- a failed acceptance criterion, or a failed suite run (a goal run only);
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
criterion at the branch head only (design §7, `investigation-path.md`'s
`Outcome: fix` ending).

## Fix rounds

Run a round only on a failure you saw yourself at "Verify before you believe".
Each round is a fresh dispatch, named for this package's next round as
`SKILL.md`'s "Every dispatch is named" says — read the package's `ic_name`
for the round already used, so a crash respawn never reuses it — so its
prompt describes what is already committed — `git log --oneline` plus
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

**Every round goes back through "Verify before you believe"** — a fix you did
not re-run is a claim. Leave only when every check there passes. Increment
`fix_rounds_used` **before** the round runs, so a crash mid-round leaves the
count true. Two is the cap: after the second round, fix the package yourself,
or park it as `abandoned` and hand over with the failure named.

## Integrate

Nothing merges — the work is already on the deliverable branch. Run the suite
on the branch head and read the output, or take the no-suite outcome "Verify
before you believe" defines. A review run takes that outcome and runs no suite
("A review run runs no test"). Then read the target repo's own
instructions for which shared files must change together, edit them, and keep
the values they require equal. Commit them, and mark the package `integrated`.

**Write back every preference answer the principal approved for recording.**
Each becomes one rule in this repo's own instruction files. Commit them here,
or the next two rules never see them. `autonomy-contract.md`'s "Record the
answer as precedent" owns the rule.

**Sweep for stale status claims.** You own this check alone. Run the block in
`writing-standard.md`'s "Keep the status true" over the deliverable branch.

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
`unsure` finding you decided, and one for each council you decided when the
case was close (`council.md`). Each item states the choice and its reason in
plain words. With no such choice, the section holds the one line `None.` The
principal reads this section to find each choice before the merge.

**Close the issue with the PR.** For each `Issue:` line in `charter.md`, put
`Closes <owner>/<repo>#<n>` on a line of its own in the body. GitHub then
closes the issue when the PR merges into the default branch.

Invoke the skill `crew:delivered-window` with the `Skill` tool, so its files
resolve, and read its "The hand-over". Write `handover.md` first, and make
every other record write of the hand-over before the call. Then run `crew-step.py
hand-over` with `--body` and `--title`, or with `--local`
for a branch that no PR carries (`crew-step.md` owns the command line and the
steps). The PR opens ready for review. With the line `PR: draft` in
`charter.md`, it opens as a draft, and the principal marks it ready. The call
records `pr_url` and sets the deliverable `pr-opened` and `run_state:
delivered`, in one write. It also starts the watcher, which queues every PR
event and starts a window session for each burst. A human merges the PR. The call also prices the run (`autonomy-contract.md`),
and it prints the processes the run left listening. Stop each one that is
yours (§15.50).

When the push or `gh pr create` fails, the call prints the escalation entry
for `launch check 3: no remote`. The preference sweep writes that
entry only when check 3 of `full-path.md`'s "Check the launch conditions"
failed, before the split (`autonomy-contract.md`). Found: act on the answer,
and do not ask again. "Keep the work local" means run the call again with
`--local`. "Add a remote" means one should already exist, so run the call
again. If it still fails, the promised remote never arrived: that is new
information, so escalate it now, plainly, the same way as below.

`escalation: none` means check 3 passed at the sweep, because this checkout
had a remote then. A push or `gh pr create` failure here is a different
problem: expired auth, a rejected push, a repo setting. Ask the principal,
plainly, and **wait for the answer**: `blocked` until it lands, then `active`.
One who already refused the PR has answered; do not ask twice. Then run the
call with `--local`: it records `work-complete` and
`run_state: delivered` in one write, with `pr_url` left `null`. Hand over the
branch.

**A worktree you cut goes after the push.** The call removes it and deletes
its `worktrees.json` entry, never with `--force` (`crew-step.md`). A refusal
means files exist nowhere else, so commit them to the branch first. A worktree
left registered is work for a human (design §15.88g, §15.90).

**The call restores the checkout at every end.** Name both branches in your
closing report, and list in it every item of the PR body's `## Choices to
check`. The report also carries the
plan review line, and the reviewer's refactor recommendations under the
heading `Refactor recommendations`: `plan-review.md`'s "The hand-over" gives
both. When the call wrote a `FAIL orch` line, name it in the report: write nothing
to the record after the call. Send the report to the principal the way the goal arrived
(`autonomy-contract.md`). A pane is not a report when nobody is watching it.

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
