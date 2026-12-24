# Investigation path

This file owns the loop from a symptom to a diagnosis.
`SKILL.md`'s "Take the goal" picks this path from the charter, and you read
this file once the record exists. You leave in one of two ways: to the plan
phase with a fix to build, or out of the run at `work-complete` with a
diagnosis and no change.

Nothing here replaces the run phase. A diagnosed fix is normal work: the
plan phase splits it as it splits any change goal (`plan-phase.md`), and
`simple-path.md` or `slices.md` runs it.

## The scouting

Scout first, as `plan-phase.md`'s "Scout" says, and write `scout.md` as it
says. On this path you dispatch the scouts yourself, so name each one as
`SKILL.md`'s "Every dispatch is named" says. Your first scout is your first
named dispatch, and it reads the dispatch mode.

## The checklist

Copied word for word from `superpowers:systematic-debugging`.
You follow it, and so does every IC you dispatch on this path.

> ```
> NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
> ```

> | Phase | Key Activities | Success Criteria |
> |-------|---------------|------------------|
> | **1. Root Cause** | Read errors, reproduce, check changes, gather evidence | Understand WHAT and WHY |
> | **2. Pattern** | Find working examples, compare | Identify differences |
> | **3. Hypothesis** | Form theory, test minimally | Confirmed or new hypothesis |
> | **4. Implementation** | Create test, fix, verify | Bug resolved, tests pass |

> If you catch yourself thinking:
> - "Quick fix for now, investigate later"
> - "Just try changing X and see if it works"
> - "Add multiple changes, run tests"
> - "Skip the test, I'll manually verify"
> - "It's probably X, let me fix that"
> - "I don't fully understand but this might work"
> - "Pattern says X but I'll adapt it differently"
> - "Here are the main problems: [lists fixes without investigation]"
> - Proposing solutions before tracing data flow
> - **"One more fix attempt" (when already tried 2+)**
> - **Each fix reveals new problem in different place**
>
> **ALL of these mean: STOP. Return to Phase 1.**
>
> **If 3+ fixes failed:** Question the architecture (see Phase 4.5)

Phases 1 to 3 are this file. Phase 4 is the fix package, and the rest of the
run builds it.

## Open the deliverable

Write one `deliverables[]` entry before you dispatch anything: `id`,
`state: pending`, and `branch`, `base`, `pr_url`, `checkout_branch` and
`checkout_restored` all `null`. A diagnosis edits nothing, so it needs no
branch and switches no checkout.

Move that entry `in-flight` at your first evidence dispatch. A diagnosis
deliverable holds no package, so that dispatch is what starts its work.

Write no `split.md` yet. For a fix, the plan phase writes one at
`plan-phase.md`'s "Write the split", like any other package.

## Phase 1. Root cause

**Write the reproduction first.** It is one test or one command that fails
now and passes after the fix. The `Suite:` line of `scout.md` names the
suite command, so run the symptom against it yourself and keep the failing output.
Run the reproduction, and each test of a hypothesis, through
`scripts/bounded-run.py '<command>'`, so that no process of it stays alive.
That output is `diagnosis.md`'s `## Reproduction`, and it is this path's
evidence that the symptom fails now.

**No reproduction ends the run.** When this phase finds no way to make the
symptom happen on demand, the goal has no falsifiable criterion. Escalation
trigger 1 fires here, and `autonomy-contract.md` says what that costs and what
to leave behind. "Gather more data" is the escalation, not a hypothesis.

**Then ask where the value goes wrong.** The scouts asked what the repo
already does; this phase asks why it does the wrong thing. Dispatch an
`Explore` subagent for each lookup, named as `SKILL.md`'s "Every dispatch is
named" specifies. An `Explore` lookup is the only evidence dispatch on this
path.

**Evidence is a file, not a memory.** Every finding lands in
`evidence/<n>-<slug>.md`, and you cite the path from then on. `<slug>` names
the question the dispatch answered. `<n>` counts up from the highest number on
disk. **Allocate one `<n>` per dispatch before you send a batch.** Several
dispatches go out in one message, so a counter read off disk per file would
give every file in the batch the same number, and a later finding would
overwrite an earlier one. No `state.json` field holds the counter, so a resumed
run reads it off disk too. The *reading* must not inflate your context, for the
same reason a review diff never enters it (`simple-path.md`'s "Integrate"). You
write each file. `Explore` is read-only and carries no `Write` tool. It has
already done the reading, so what returns is an answer with citations, not a
dump: paste that into the file yourself.

## Phase 2. Pattern

Find where the same value comes out right — a sibling call site, an older
commit, a test that passes over the same code — and compare it with the
failing case. Dispatch that comparison the same way, to the same evidence
files.

Every hypothesis you carry out of this phase names the line it accuses and
the evidence path that accuses it. A hypothesis with no path is a guess, and
it does not reach Phase 3.

## Phase 3. Hypothesis

**Test one hypothesis minimally.** Do it yourself, or with one read-only
lookup dispatch, named the same way. When the test confirms the hypothesis, go
on to the diagnosis.

**Several hypotheses get one minimal test each, in order of likelihood.**
Start with the one the evidence supports best. A test that confirms a
hypothesis ends the order. A test that refutes one goes on to the next. No
council runs over competing hypotheses.

**Return to Phase 1 when every test refutes its hypothesis.** Take with you
what the failures taught. Return at most twice. On a third return, stop the
tests: an investigation that will not converge in three passes is spending
the run on one symptom. Ask the principal nothing. End the run at "Ending
two", as its "A diagnosis with no root cause" says.

## The diagnosis

Write `diagnosis.md` yourself, with five headings, in this order:

- `## Reproduction`: the test or command that fails now, with its failing
  output. It becomes the fix package's acceptance criterion.
- `## Evidence`: one line per finding. Each names the `evidence/` file that
  holds it and the repo path or command that produced it. A finding with no
  path is a memory, not evidence.
- `## Root cause`: one paragraph, with the citation that proves it. With no
  root cause you can defend, it starts with `Not known.` ("A diagnosis with
  no root cause").
- `## Ruled out`: one line per rejected hypothesis, with the evidence that
  rejected it.
- `## Outcome`: `fix`, with one line that names the change, or `no change`,
  with the reason. The reason `no root cause found` marks a diagnosis with no
  root cause. Name no deliverable: the fix's deliverable does not exist yet.

`## Outcome` picks the ending below.

`## Ruled out` is the part that pays. A later run on the same symptom reads it
as precedent and skips the tests this one paid for. An empty
list costs that run those tests.

## Ending one: `Outcome: fix`

Dispatch the plan phase, as `SKILL.md`'s "The plan phase" says. It enters at
`plan-phase.md`'s "Write the spec", because `scout.md` and `diagnosis.md`
exist, and it reads this section first. The spec is the fix's spec, and the
plan phase picks the shape — usually one package on the simple path. After
`Plan phase: done`, take `SKILL.md`'s "Start the run phase". Four things carry
across:

- **The reproduction is the package's acceptance criterion.** It already
  fails, so this package writes no red commit:
  `diagnosis.md` holds the failing output instead. Verify the
  criterion against the branch head as usual.
- **`diagnosis.md` goes into the IC's spawn prompt and into the PR body.** The
  IC gets the absolute path; an IC that gets the symptom without the cause
  fixes the symptom. The PR body gets `## Reproduction` and `## Root cause`
  **copied in, in words**: the record sits outside the repo, so a path there
  opens for nobody reading the PR. **Resolve every record path out of the
  body as you copy it** — an `evidence/` citation becomes the repo `path:line`
  that evidence file rests on, or it goes. That holds for the `Citation:`
  lines in the `decisions.md` you paste beside it (`simple-path.md`'s "End the
  run"), which cite `evidence/` the same way.
- **The deliverable you opened above is now a normal one.** `simple-path.md`'s
  "Create the branch" creates its branch, so fill `branch`, `base` and
  `checkout_branch` on that same entry. The plan phase names its id in
  `split.md` and in each package. Add no second deliverable, and **leave
  `state` alone**: yours is already `in-flight`, and that rule's
  `state: pending` is for an entry it creates. `crew-record.py` refuses
  `in-flight → pending`.
- **The checklist above travels with the IC.** Quote it in the spawn prompt.

**The plan phase picks the shape, and its `plan` step records it.** A
diagnosed fix reads as small work, because you have already read the code. Size
is not a shape: the fix is a package, and an IC makes the edit. Do not make it
yourself.

## Ending two: `Outcome: no change`

A run that finds no change to make still finishes. That covers the bug that is
not a bug, the bug whose fix belongs to another team, and the question the
principal asked to have answered rather than fixed.

**A run does not choose this ending to avoid the work.** It ends here only
when the diagnosis says there is no change to make in this repo, and
`diagnosis.md` says which, or when no root cause can be defended (below).

**Verify the diagnosis before you end on it.** A report ending produces no
diff, so no reviewer can run over it, and your own artifact would otherwise be
its own evidence. Only `no change` needs this: an `Outcome: fix`
has the fix package's own acceptance test. `council.md` owns the council. Write
its entry first, then dispatch one `crew:council-advocate`, named for this
council's number as `SKILL.md`'s "Every dispatch is named" says, at
`band-rubric.md`'s council model. Give it your root cause as the position to
argue against, and the same evidence paths. The entry is the one `council.md`
shows, and `Prior:` holds your root cause.

**You save its case yourself**, to `reviews/diagnosis-adversary.md`. An
advocate writes nothing outside its report (`agents/council-advocate.md`), so
read its case as `SKILL.md`'s "Every dispatch is named" says. Copy it into
that file whole. You have to read it to judge it, so nothing is saved by
asking it to write. Then shut the advocate down, and each scout and lookup
after you read its result, as the same section says.

Rebut the case in writing on the entry's `Losing:` line, or change the
diagnosis. A root cause you cannot defend in writing does not stand.

An advocate that ends with no report gives no case to save or rebut.
`council.md`'s "An advocate with no report" owns that case.

**A diagnosis with no root cause.** Two cases end here with no root cause: a
third return to Phase 1, and a root cause that you cannot defend against the
advocate's case. Ask the principal nothing, and change nothing in the repo.
Write `diagnosis.md` so that the principal can go on from it:

- `## Reproduction` keeps the failing test or command, when one exists.
- `## Evidence` keeps every finding.
- `## Root cause` starts with `Not known.` Then it says what the evidence
  shows, and what is still not known.
- `## Ruled out` lists each hypothesis you tested, with its test and its
  result. A root cause the advocate's case broke goes here too.
- `## Outcome` is `no change`, with the reason `no root cause found`.

After a third return, no advocate runs: no root cause exists to argue
against. After a root cause you could not defend, the advocate's case is
already in `reviews/diagnosis-adversary.md`.

**Then hand the work over in one write:** `crew-record.py deliver
<deliverable-id> work-complete`. It sets the deliverable's terminal state and
`run_state: delivered` in one write. `pr_url` stays `null`, the four branch and
checkout fields stay `null`, and there is no checkout to restore.

Then run `scripts/spend.py --write` (`autonomy-contract.md`), and stop every
process the run left listening — `lsof -iTCP -sTCP:LISTEN` names them. Name
`diagnosis.md`'s absolute path in your last message: the
record is what the principal is handed. Send that message the way the goal
arrived (`autonomy-contract.md`). Then stay: invoke the skill
`crew:delivered-window`, which owns the rest of the session. A report has
nothing to ship, so the word that closes it is the principal's, that the
diagnosis is read and done with.
