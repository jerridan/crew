# Slices

This file owns the run phase of a goal record whose `plan` step says
`slices`: the slice records, the report to an orchestrator, the run of each
slice, the branch and the PR of a stack, and the closing report.
`SKILL.md`'s "Start the run phase" and `resume.md` send you here.
`plan-phase.md`'s "Choose the shape" owns when a goal splits.

The goal record holds the plan and the slice list, `run.slices`. Each slice
gets a record of its own beside it, with one deliverable, one package, one
branch, one PR, its own watcher and its own window:

```
<record-root>/
├── <goal-slug>/             goal record: charter, scout, spec, split, decisions, run.slices
├── <goal-slug>-<slice-a>/   slice record: stacks on the default branch
└── <goal-slug>-<slice-b>/   slice record: stacks on slice a
```

A slice record is a simple-path record. `record-format.md`'s "A goal with
slices" owns what it holds, and the one write its session makes into the goal
record.

## Create the slice records

Run `crew-step.py slices <goal-record-dir>` (`crew-step.md` owns its lines).
It creates one record for each slice, copies the plan files into it, and adds
the slice's package and a `plan` step `simple`. A rerun creates nothing twice,
so after a `FAIL` line, fix the cause and run it again.

## With an orchestrator

With `run.orchestrator` set, run no slice yourself. Report the slice list
with one `crew-orch.py slices` call, as `orchestrator-report.md`'s "The slice
list" says, then end your turn. The orchestrator starts one session for each slice, and each
session resumes its slice record.

## With no orchestrator

Run the slices one at a time, in slice-list order, in this session:

1. Take `SKILL.md`'s "Start the run phase" on the slice record. Its `plan`
   step says `simple`, so `simple-path.md` runs the slice, from "Create the
   branch" to "End the run".
2. After the hand-over of a slice that is not the last, send no closing
   report and do not end your turn: take the next slice. This replaces the
   end of the turn in `crew:delivered-window`'s "The hand-over".
3. After the hand-over of the last slice, send the closing report below, and
   end your turn.

The PRs stay parallel or stacked as the slice list says, although the slices
run in sequence.

## The branch and the PR of a stack

`crew-step.py branch` cuts the branch of an upper slice from the head of the
branch below, and registers both in one local `gh stack` stack.
`crew-step.py hand-over` opens its PR with the branch below as its base, and
links the two PRs into a stack on GitHub. `crew-step.md` owns both calls.

An upper slice starts after the slice below opened its PR. Slice-list order
keeps that rule with no orchestrator. With an orchestrator,
`crew-orch.py launch` refuses an upper slice earlier.

A ready lower PR of a stack merges with every unmerged PR below it, and the
PRs above stay open and get the rebase word. A stack marked to land together
merges whole, from its top PR: a stack merges whole only to prevent a
half-finished feature from reaching a client, or when a lower PR alone is a
breaking change that needs the whole stack. `skills/orchestrator/SKILL.md`'s
"The merge" owns the rule, and `plan-phase.md`'s "Choose the shape" sets the
mark.

`plan-review.md`'s "Adjudicate the findings" owns the slice that an accepted
refactor-first finding adds below a slice.

## The PR body of a slice

Each slice has its own PR body and its own `## Choices to check`, as
`simple-path.md`'s "End the run" says. For each `Issue:` line in
`charter.md`, the PR of the last slice in slice-list order carries `Closes
<owner>/<repo>#<n>`. The PR of every other slice carries `Part of
<owner>/<repo>#<n>`, so the issue stays open until the last slice merges.

## The closing report

Send it once, after the last hand-over, the way the goal arrived
(`autonomy-contract.md`). It names every PR, with its slice and its reason,
and the merge order: the slice-list order, a stack bottom first through `gh
stack merge`, and a stack marked to land together whole, from its top PR. It carries each slice's own closing items of `simple-path.md`'s
"End the run" too.
