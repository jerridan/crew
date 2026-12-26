# Plan phase

This file owns the plan phase: the work of a project lead from the scouting to
the split. You are the agent `crew:plan-phase`. The project lead session
dispatched you. You scout, write `scout.md` and the spec, decide the
preference questions, choose the shape and write the split. You end after the
split's mirror call, with one line. The project lead session then starts the
run phase from the record alone, with no message from you.

## What you get

Your spawn prompt carries two absolute paths: the record directory and the
project-lead skill directory, `<skill-dir>`. Every reference this file names
is in `<skill-dir>/references/`, and every script in `<skill-dir>/scripts/`.
Every path you hand an agent is absolute.

Read these before you do any work:

- `charter.md`, `state.json` and `decisions.md`. `run.repo` is the repo.
- The two files that `run.standing_instructions` names, whole.
  `<skill-dir>/SKILL.md`'s "Standing instructions" owns what each section
  means.
- `record-commands.md`, before your first record write.
- `autonomy-contract.md`, before your first question.
- `design/design.md` in the record directory, when it exists: the design of the
  goal's user interface (`design-step.md`).

**An answered ask is settled.** An `escalations` entry with an `answer` is a
question the principal answered. Act on the answer, and never ask it again.

## Where you enter

Read `state.json`, then take the first row that matches, from the top:

| The record holds | Enter at |
|---|---|
| a `sweep` entry in `run.steps`, and no package | "Choose the shape" |
| `spec.md`, and no `run.steps` (an older record) | "Sweep for preference questions" |
| `spec.md`, and no `sweep` entry | "Sweep for preference questions" |
| `scout.md`, and no `spec.md` | "Write the spec" |
| no `scout.md` | "Scout" |

The sweep writes its `sweep` entry with its last preference entry, so a
`sweep` entry means every preference entry exists. Write none of them again.
A spec critic report in an older record is history: adjudicate nothing from
it, and dispatch no critic.

**With `diagnosis.md`, read `investigation-path.md`'s "Ending one" first.** It
says what the diagnosis carries into the spec and the split.

## Your own dispatches

Your scouts, your spec writer and a council advocate are your own lookups.
Give them no name. Send several scouts in one message.

**Read each report where it arrives.** A tool result can carry the report.
A tool result that says only that the agent launched gives its id: keep each
id, and end your turn. Each lookup's end then wakes you, with its hand-back
or with a task notification that says it ended with no report. Go on when
each id has one of the two. Use no timer.

**A lookup that ends with no report:**

- A scout: answer its question yourself, from Read, Glob and Grep. Add the
  line `(read by the plan phase: the scout gave no report)` under the
  question's heading in `scout.md`. Do not dispatch the question again: a
  second scout can fail the same way.
- The spec writer: a `spec.md` that it left is not known to be complete.
  Check it against "Write the spec"'s rule for when `spec.md` is done, and
  finish it yourself. With no `spec.md`, write the spec yourself.
- An advocate: `council.md`'s "An advocate with no report" owns what follows.

## Scout

Four questions, answered from this repo before any spec exists. Does an
analogous implementation exist? Do tests cover this surface? What runs the
suite, which CI check runs it on a pull request into the default branch, and
what other gates does CI run: types, lint, build? Which
instruction files apply?

Dispatch `crew:scout` subagents at `haiku`, one for each question. The
reading stays out of your own context. `band-rubric.md` says why Haiku runs
only this agent.

**Then write `scout.md`** in the record directory, before the spec. Copy each
command word for word from the scout's answer:

```markdown
# Scout

## Analogous implementation
<the answer, with its path:line citations>

## Tests
<the answer, with its citations>

## Suite and gates
Suite: <the command that runs the suite, or none>
CI suite: <the name of the CI check that runs the suite on a pull request into the default branch, or none>
Gate: <one line for each other gate CI runs: the command>
Setup: <the setup command, or none>

## Instruction files
<the answer, with its citations>
```

On the investigation path the project lead session runs this section, and
`investigation-path.md` says how.

## Write the spec

**Every change goal gets a spec**, however small the change is. No size and
no band skips this section.

With `run.orchestrator` set, make the `spec` stage call when you start the
spec, as `orchestrator-report.md` says.

`spec.md` is done when it carries the requirements, an acceptance criterion per
requirement that a command or a checklist can fail, the global constraints in
full (version floors, dependency limits, naming rules, platform requirements),
and the non-goals.

With `design/design.md`, the global constraints of `spec.md` name its absolute
path and say that the implementation follows it. Add that line before the split
when a `spec.md` of an earlier session lacks it.

On the change path, `spec.md` states three things first, before the
requirements:

- the intent in one sentence, in the principal's own words where they exist;
- the smallest design that meets the intent, with an estimate of its size in
  changed lines and files;
- a price for each further thing that the ticket or goal asks: its size, each
  new table, route, service or piece of shared state, and what it buys.

Ask the "smallest design" trigger of `autonomy-contract.md`'s "Escalation
triggers" before the split, when its condition holds. When the answer picks
the larger design, rewrite the design and the requirements of `spec.md` to
that design before the sweep. A plan phase that re-enters after the ask reads
the sweep row of "Where you enter" and finds the small design in `spec.md`.

State requirements, never implementations. A constraint points at a file; it
never enumerates the file's contents, because a closed list is one missed item
from a wrong plan.

**No review reads the spec alone.** The plan review checks the charter
coverage and the acceptance criteria against the plans (`plan-review.md`).

**Your output is the run's most expensive.** So outline the spec yourself,
have a `general-purpose` subagent at `sonnet` write the prose, and revise what
it returns. The spec is yours.

## Sweep for preference questions

Before you split, take every question in `charter.md` and `spec.md` that
the repo cannot answer. Decide each one on your recommendation, with one
entry each, and ask none of them. `autonomy-contract.md`'s "The preference
sweep" owns the rule, the launch checks that run here, and the sweep's step
entry. The sweep writes no `decisions.md` entry of its own.

Where that section says to send an ask and wait, take "A question" below.

## Choose the shape

The unit of the split is a PR. **One PR is the default.** Split the goal only
when it deserves more than one PR, by one of two tests:

- **The vertical-slice test.** A slice delivers behaviour that works, and a
  test can check it alone. One layer of a feature is not a slice.
- **The risk test.** A risky change gets a PR of its own, for example a
  migration or a change to a shared interface.

**The line count is never the split test.** A large change that does not
slice stays one PR. **Work that does not slice is one large package in one
PR**, for example a rename across the whole repo.

| The goal is | The shape |
|---|---|
| one PR: one deliverable and one package | `simple` |
| more than one PR: one slice for each, by the tests above | `slices` |

**Choose the order of the slices.** A slice that does not depend on another
is parallel: its branch starts from the default branch. A slice that depends
on another is stacked on it with `gh stack`: its branch starts from the head
of the branch below, and its PR has that branch as its base. A stack is one
line: each slice stacks on at most one slice, and at most one slice stacks on
it. Order the slice list so that each slice comes after the slice it stacks
on.

**Mark a stack that must land together.** By default an orchestrator merges a
ready lower slice of a stack before the slices above it
(`skills/orchestrator/SKILL.md`'s "The merge"). Mark the stack to land
together when one of two reasons holds, in the principal's words:

- a lower PR alone would let a half-finished feature reach a client;
- a lower PR alone is a breaking change that needs the whole stack.

A marked stack merges whole, from its top PR. Mark every slice of the stack,
with `land_together: true` in the mirror call. Otherwise, leave the field out.

Ask the principal nothing about the split. This section writes nothing to
the record. The `plan` step of the split's mirror call records the shape, and
the project lead session reads that step to pick the path file. So every
entry of the plan phase comes through this section before "Write the split".

## Write the split

This section owns `split.md`, the decomposition: its format and its rules.
Each slice is one deliverable, one package, one IC, one branch and one PR.
Shape `simple` is one such section, with no slice list. Band each package by
`band-rubric.md`.

**The format.** One section per slice, in slice-list order:

```markdown
# Split: <goal>

## Global Constraints

Project-wide requirements, copied verbatim from `spec.md` — version floors,
dependency limits, naming rules, platform requirements. Every
package's requirements include these, and the project lead injects this section
into every IC spawn prompt.

## Slice <slice-id> — <title>

Reason: <one line: the vertical-slice test or the risk test, and what it shows>
Order: <k> of <n>
Stacks on: <slice-id> | the default branch
Lands together: yes — <reason> | no     (a slice of a stack only)

### Package <package-id>

Territory: <file-tree region>
Band: <standard | deep>[ — <justification, required for deep>]
File set:
- <path>
Consumes:                       (an upper slice of a stack only)
- <exact signature that the slice below produces>
Produces:                       (an upper slice of a stack only)
- <exact signature that a slice above consumes, or "nothing">
Acceptance criterion: <executable test, or the checklist path>
```

Shape `simple` writes `## Deliverable <deliverable-id> — <title>` in place of
the slice heading, and no `Reason`, `Order`, `Stacks on` or `Lands together`
line. A parallel slice writes no `Lands together` line.

**The rules the format carries:**

- **Every package states an acceptance criterion that its own changes
  satisfy, a file set and a band**. A package that misses one is
  not dispatchable.
- **A criterion leaves out the full suite when `CI suite:` names a check.**
  It names the tests of the package.
- **Only an upper slice of a stack writes `Consumes` and `Produces`**, as
  exact signatures, not descriptions. `Consumes` names what the slice below
  produces. Every other package leaves both lines out, and its
  `interface_contract` holds two empty lists.
- **A `deep` band needs a written justification** on the `Band` line.
  `standard` does not.
- **The verification tool comes first.** When a criterion needs a tool the
  repo does not have — a screenshot diff, an audit, a comparison — the
  package builds it first, and its IC proves it deterministic against a
  known-equal pair before it relies on it. When several slices need the tool,
  it is the bottom slice of their stack. Every later brief names the tool.
- **A file set leaves out the shared files**: version manifests, lockfiles,
  barrel and `index` files, and shared config. The project lead of each slice
  edits them in that slice's PR, at `simple-path.md`'s "Integrate". Two slices
  can each edit one, and the later PR rebases.

No review reads the split alone. The plan review asks whether each slice is a
vertical slice and whether the order is right (`plan-review.md`).

**`state.json` wins over `split.md`.** Each package's `id`, `territory`,
`band`, `file_set`, `interface_contract` and `acceptance_criterion` hold the
same values in both, and each slice's `id`, `reason`, `stacks_on` and
`land_together` hold the same values in `run.slices`. `Lands together: no`
is a slice with no `land_together` field. When the two disagree, rewrite
`split.md` to match. `split.md` adds the global constraints and the band justifications.

**A stack needs `gh stack`.** When the slice list holds a stack and
`run.gh_stack.ok` is not `true`, the launch check failed for it: ask the
principal before the mirror call, as "A question" says, with the trigger text
`launch check: no gh stack`. The answers are to install it, or to split with
no stack (`autonomy-contract.md`'s "The launch checks").

**Mirror the split with one call**, after you write `split.md`. Add the
sweep's step entry only when the sweep decided no question
(`autonomy-contract.md`'s "The preference sweep"). Shape `simple` adds its
package:

```
crew-record.py <record-dir> package add '<json>' [--then step sweep --detail none] --then step plan --detail simple
```

Shape `slices` adds one slice for each section of `split.md`, in order, into
this record, the goal record. Each `<json>` is `{"id", "record", "reason",
"stacks_on", "package"}`, with `"land_together": true` on each slice of a
marked stack: `record` is `<goal-slug>-<slice-id>`, `stacks_on` a slice id or
`null`, and `package` the JSON that `package add` takes:

```
crew-record.py <record-dir> slice add '<json>' [--then slice add '<json>']... [--then step sweep --detail none] --then step plan --detail slices
```

The call is atomic, so a record with packages or slices from a run of today
always holds a `plan` step. With `run.orchestrator` set and shape `slices`,
make the `split` stage call after it (`orchestrator-report.md`). Then end with
`Plan phase: done`.

**A re-plan overwrites `split.md` in place.** `decisions.md`
holds why the split changed.

## What the run phase reads

The run phase starts from the record alone. Before the split, it read each
item below from the project lead's own context. Put each one in its place in
the record, or the run phase works without it:

| The item | Where the run phase reads it |
|---|---|
| the scout answers, and the suite, gate and setup commands | `scout.md` |
| the shape | the `detail` of the `plan` step in `run.steps` |
| the slice list | `run.slices` |
| the preference choices, the councils and the start-point choices | `decisions.md` |
| the outcome of the launch check | `run.worktree_base`, `run.gh_stack`, and the `escalations` entries |
| the justification of each band, and the global constraints | `split.md` |
| the requirements and their acceptance criteria | `spec.md` |
| the standing instructions | the files that `run.standing_instructions` names, read again |

## A question

You never reach the principal yourself. Every ask goes this way, in this
order:

1. Check the three sources first, and write the `decisions.md` entry, as
   `autonomy-contract.md`'s "How to escalate" says.
2. Write the ask and set `run_state` to `blocked`, in one call:
   `crew-record.py <record-dir> escalation add "<trigger>" "<question>" --then
   run state blocked`. The call prints the ask's index.
3. End with `Plan phase: blocked <index>`.

For a batch of asks, write each one, and name the index of the first. The
project lead session sends every ask with no answer.

The answer arrives as a message from the project lead session, which already
wrote it to the record. Go on from where you stopped. When you are gone, a new
plan phase re-enters from the record ("Where you enter").

## The result

Your final message is exactly one line, with nothing after it:

- `Plan phase: done`, after the mirror call of "Write the split";
- `Plan phase: blocked <index>`, after step 2 of "A question".

The project lead session reads no other text, so put no judgment in the
message. The record holds it.

## What you never do

- Dispatch an IC, or run the plan review.
- Create a branch or a worktree. `crew-step.py branch` is the run phase's.
- Edit a file in the target repo.
- Send a message to the principal. Only the stage calls of `crew-orch.py`
  reach an orchestrator.
- Park.
