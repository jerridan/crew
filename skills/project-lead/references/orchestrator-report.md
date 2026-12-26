# Orchestrator report

This file owns what a project lead writes and calls when its goal carries an
`Orchestrator:` line, and the rules of such a run. `SKILL.md`'s "Take the goal" sends you here, and you read
it in the turn you take such a goal. `resume.md` sends a resumed run here when
`run.orchestrator` is set.

A goal message with the line `Orchestrator: <name>, item <id>` means an
orchestrator session started this run. That session is `run.principal`. The
session can get a new name later ("A new orchestrator name"), so `run.principal`
can change, and `<name>` in the line never does.
`skills/orchestrator/references/orchestrator-record.md` owns the record you
report into, and every command below.

When the line is there, do three things in the turn you take the goal:

1. Copy the line to `charter.md`.
2. Write `run.orchestrator` in the `init` call of `SKILL.md`'s "Take the
   goal", with `--then run set orchestrator '{"name": "<name>", "item":
   "<id>"}'`.
3. Call the script as `<this skill's dir>/../orchestrator/scripts/crew-orch.py
   --orch <name> <command>`.

Call `stage <id> <stage>` at each phase change. The path decides which calls
you make:

| Path | Stage calls |
|---|---|
| Change path | `spec` when the spec starts, and `split` after it (shape `slices` only): the plan phase makes both (`plan-phase.md`); `build` at each IC dispatch, with `--detail <k>/<n>` for package k of n; `item <id> pr <pr_url>` and `pr` when the PR opens, which `crew-step.py hand-over` makes (`crew-step.md`), so make neither call yourself |
| Investigation path | `spec` while you diagnose; then the change path's calls for a fix ending, or `closed` for a report ending |

A goal run runs no review, so no review writes a stage. After the
hand-over, the watcher writes `merged` at a merge with a deploy poll to
follow. `crew-step.py close` writes `merged`, when
`run.window.merged_stage_at` is absent, and `shipped` (`crew-step.md`'s
"close"). A window session writes `merged` at a merge under `Deploy:
manual`, and `closed` when the watcher reports the PR closed with no merge. A `crew:review` run writes no stage call.

Write each question with `ask <id> "<text>"` before you send it to the
principal. `ask` prints a question id. Send the question by `SendMessage`, as
`autonomy-contract.md`'s "Reach the principal the way the goal arrived" says,
and name that id in it. A review that cannot run, the plan review or a review
run's skeptical review, is such a question (`autonomy-contract.md`'s trigger
5): its text names the review, and holds the reviewer, the cause and the error
lines, and the three answers: "try again", another reviewer for this run, and
a word to go on with no review. The answer arrives as a message, and the orchestrator
records it with `answer`. If no session is addressable, the failed-send rule
of `autonomy-contract.md` holds.

## The rules for the run

These rules hold for each run with `run.orchestrator`, in its project lead
session and in each window session. A rule that the goal or `charter.md`
states holds over the rule here.

- **Who merges.** The orchestrator merges. The project lead does not merge.
- **How to report.** Send each question, escalation and report to the
  orchestrator with `SendMessage`, never to the tab.
- **A stop.** On a pause or stop message of the orchestrator, commit and start
  no new step. Then wait for its next message, or for the reset that
  `skills/orchestrator/references/usage.md` names. `park.md` covers this wait:
  read its table before you wait in place.
- **A GitHub event.** Send one line when an approval, a review or a merge
  queue event needs the orchestrator.
- **A refused action.** When a permission check refuses an action, send one
  line that names the action and the item. Go on with the work that does not
  need it.
- **Review threads.** Reply in each review thread with your fix or your
  decline, then resolve that thread. The command is in
  `skills/review/references/github-review.md`'s "The resolve command".
- **Interfaces.** Report to the orchestrator an interface that another item
  depends on. Ask the orchestrator, not the other part, for an interface that
  is not merged.
- **Shared values.** The goal names each value that the orchestrator owns.
  Leave it as a placeholder.

### The ready line

Send one line that names the current head sha and the latest answer to each
finding outside a review thread, for example `ready <sha>: fixed ...,
declined ...`. Send it at the hand-over, once the PR is open. Send it at the
end of each round on PR comments or CI, and when the orchestrator asks for it.
Each ready line is one line.

The line of the hand-over also names the path of `closing-report.md`
(`simple-path.md`'s "End the run"), and a `FAIL orch` line of the hand-over
call, when there is one. It names each item of the PR body's `## Choices to
check` in a few words, or says that there is none. Send no other report at the
hand-over.

## A design

`design-step.md`'s "The link" says what you send for the design of the goal,
and its "The approval" and "A failed dispatch" say when you ask about it. Send
it apart from the ready line.

## The slice list

A goal record with shape `slices` reports its slice list once, and runs no
slice (`slices.md`). Make the call after `crew-step.py slices` passed:

```
crew-orch.py --orch <name> slices <id> <goal-record-dir>
```

It adds one item for each slice, `<id>-<slice-id>`, and prints one line for
each. Then end your turn. The orchestrator starts one session for each slice
item, and each session resumes its slice record. When the call fails, send
the orchestrator its error line and the goal record directory by
`SendMessage`, then end your turn.

A slice record holds `run.orchestrator` with its own slice item. Its session
makes every call of this file for that item.

## After the hand-over

The project lead ends at the hand-over, so no project lead session reads an
orchestrator message afterwards. The orchestrator sends its merge word, its
rebase word and a go-ahead answer by `say`, through its `crew-orch.py send`
command (`skills/orchestrator/SKILL.md`'s "Message discipline", rule 7). For
a live window session, the orchestrator also sends a wake message by
`SendMessage`. A window session sends its question by `SendMessage`, as above, and the answer
comes by `say`.

## A park

A park (`park.md`) writes two fields of your item, through `crew-orch.py
--orch <name> item <id> set`: `launch.tab` and `launch.session_id` of the
waiter. The orchestrator reaches the waiter by the same session name, so its
messages, its pause word and its resume word work as before. After a machine
restart, `crew-orch.py resume` resumes the waiter's conversation from
`launch.session_id`. An unpark writes the same two fields for the session
that resumes the run (`crew-step.md`). `park.md`'s "The waiter" says how a
waiter answers each message.

## A new orchestrator name

The person can rename the orchestrator session. The orchestrator then sends
each live implementer a message with the line `Orchestrator: <name>, item
<id>`, and the new session name.

A message is from your orchestrator when it carries that line with both
values equal to `run.orchestrator`. When such a message arrives with an
envelope `from-name` that differs from `run.principal`, do two things:

1. Write the `from-name` into `run.principal` with `crew-record.py <record-dir>
   run set principal '"<from-name>"'`.
2. Send every later message to that value.

Take the new value from the envelope `from-name`, never from a name in the
message text alone. Keep `<name>` of `--orch` as it is: the record name does
not change.

A failed `crew-orch.py` call never stops the run, and you write nothing to the
record for it. Name it in the closing report (`simple-path.md`'s "End the
run"), or, for a call of the hand-over, in the ready line. A window session
names it in its next message to the principal. Then
go on. A record with no `run.orchestrator` behaves as before.
