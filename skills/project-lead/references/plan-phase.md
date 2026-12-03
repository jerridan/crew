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
it, and dispatch no critic (design §15.185).

**With `diagnosis.md`, read `investigation-path.md`'s "Ending one" first.** It
says what the diagnosis carries into the spec and the split.

## Your own dispatches

Your scouts, your spec writer and a council advocate are your own lookups.
Give them no name, and no `run_in_background`: each runs in the foreground,
and its answer returns as its tool result. Send several scouts in one message.

## Scout

Four questions, answered from this repo before any spec exists. Does an
analogous implementation exist? Do tests cover this surface? What runs the
suite, and what other gates does CI run: types, lint, build? Which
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

State requirements, never implementations. A constraint points at a file; it
never enumerates the file's contents, because a closed list is one missed item
from a wrong plan (design §15.50).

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

| The work is | The shape |
|---|---|
| One package, short enough to run unattended | `simple` |
| More than one package, or work long enough to need steering | `full` |

A one-line change is one package, shape `simple`. This section writes nothing
to the record. The `plan` step of the split's mirror call records the shape,
and the project lead session reads that step to pick the path file. So every
entry of the plan phase comes through this section before "Write the split".

**A `full` shape with one package takes a `decision precedent` entry**, with
the reason in `Citation:`.

## Write the split

This section owns `split.md`, the decomposition: its format and its rules.

- **Shape `simple`**: one deliverable and one package, banded by
  `band-rubric.md`. The package consumes and produces nothing, and its
  acceptance criterion is the charter's. Its file set is the files the change
  touches, less any shared file.
- **Shape `full`**: one deliverable, its packages grouped into territories.
  One IC owns one territory and works its packages in the listed order.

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
  lockfiles, barrel and `index` files, and shared config are the project
  lead's, at integration (design §5).

Two more rules shape a `full` split (design §15.50):

- **Read the charter's `Favour:` line first.** `spend`, the
  default, is one territory and one IC that carries its context from package to
  package. `time` is one territory per disjoint region of the tree, worked in
  parallel. The same goal ran both ways: parallel finished sooner and cost 15
  fix rounds and half again the tokens; sequential cost no fix rounds.
- **Fewer, larger packages in a territory.** Packages in one territory run in
  sequence, so a finer split there buys no parallelism. Each package costs an
  IC dispatch, a plan, the project lead's verification, a merge and a suite
  run. Split a territory only where the next package needs something this one
  cannot give it: a different band, or an interface another package consumes.

No review reads the split alone. The plan review asks whether each package is
a vertical slice, whether the order is right, and whether two file sets that
run at the same time overlap (`plan-review.md`).

**`state.json` wins over `split.md`.** Each package's `id`, `territory`,
`band`, `file_set`, `interface_contract` and `acceptance_criterion` hold the
same values in both. When the two disagree, rewrite `split.md` to match.
`split.md` adds the global constraints, the band justifications and the
deliverable order.

**Mirror the split with one call**, after you write `split.md`. Chain one
`package add` for each package, then the `plan` step with the shape. Add the
sweep's step entry only when the sweep decided no question
(`autonomy-contract.md`'s "The preference sweep"):

```
crew-record.py <record-dir> package add '<json>' [--then package add '<json>']... [--then step sweep --detail none] --then step plan --detail simple|full
```

The call is atomic, so a record with packages from a run of today always
holds a `plan` step. With `run.orchestrator` set and shape `full`, make the
`split` stage call after it (`orchestrator-report.md`). Then end with
`Plan phase: done`.

**A re-plan (design §10) overwrites `split.md` in place.** `decisions.md`
holds why the split changed.

## What the run phase reads

The run phase starts from the record alone. Before the split, it read each
item below from the project lead's own context. Put each one in its place in
the record, or the run phase works without it:

| The item | Where the run phase reads it |
|---|---|
| the scout answers, and the suite, gate and setup commands | `scout.md` |
| the shape | the `detail` of the `plan` step in `run.steps` |
| the preference choices, the councils and the start-point choices | `decisions.md` |
| the outcome of the launch check | `run.worktree_base`, and the `escalations` entries |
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
