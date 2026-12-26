# The design step

This file owns the design step of a project lead: when it runs, the dispatch,
the link, the approval, a failure and a resume. The agent is `crew:designer`
(`agents/designer.md`).

## When it runs

Run it on the change path when a user gets something new to use in a user
interface. That is the test, and the size of the change is not. A new setting
on an existing page starts the designer. A text change, a refactor and a bug
fix do not.

It runs after the record exists and before the plan phase, so that the spec and
the split follow the design.

It does not run for:

- a backend change;
- a bug fix in a UI;
- a text change;
- a refactor;
- a goal whose principal said to skip the design itself (`Design approval: off`
  drops only the wait);
- the investigation path;
- a review run;
- a slice session, because its goal record did the step.

## The dispatch

Dispatch `crew:designer` with no name, no model and no effort, and with
`run_in_background: true`, in both dispatch modes. A dispatch with no name is a
background subagent, so the effort of its definition holds. The docs promise it
for a subagent and for an in-process teammate, and say nothing of a split-pane
teammate.

The spawn prompt gives:

- the brief: the absolute path of `charter.md`;
- the repo: `run.repo`;
- the output directory: `<record-dir>/design/`;
- the text of the winning `Design sharing` section, or `none`. `SKILL.md`'s
  "Standing instructions" owns the order of sources.

Keep the agent id from the launch result. Then end your turn. The hand-back of
the designer wakes you.

## The link

`<record-dir>/design/design.md` shows that the step is done. Send the result to
the principal by the route of `autonomy-contract.md`'s "Reach the principal the
way the goal arrived" as soon as you have it. It goes in one message with the
question of "The approval", unless `charter.md` skips the approval.

- **A link:** send the link.
- **No link:** send the reason and the absolute path of `design.html`. For a
  denied share, send the denied action too. This holds with and without an
  orchestrator, and for the orchestrator itself. Do not share the file
  yourself, send no agent to share it, and ask for no restart to get a tool.

## The approval

No package starts before the principal approves the design. The plan phase
waits too, because the spec and the split follow the design. A goal with no
design step waits for nothing. After a failed design, "A failed dispatch"
applies.

`Gate: off` does not skip the approval. Only the `charter.md` line
`Design approval: off` does (`SKILL.md`'s "Take the goal"). With that line,
send the result and go on to the plan phase.

Otherwise, do these steps:

1. Write the ask: `crew-record.py <record-dir> escalation add "design approval
   (<goal slug>)" "<question>" --then run state blocked`. The question holds
   the link, or the path of `design.html` and the reason that there is no link.
   It asks the principal to approve the design or to say what to change.
2. With `run.orchestrator`, call `ask` (`orchestrator-report.md`). Then call
   `stage <id> spec --detail "waits for design approval"`, which the board
   shows.
3. Send the result by "The link", with the question in the same message.
4. End your turn and wait, as `autonomy-contract.md`'s "How to escalate" says.
   `park.md` says when to park.

Act on the message that arrives:

- **An approval:** write it with `escalation answer`, set `run_state` to
  `active`, and go on to the plan phase.
- **A change:** write it in the same way. Send the change to the agent id of
  the designer with `SendMessage`, in the words of the answer, and end your
  turn. When that agent cannot resume, dispatch again, with the output
  directory and the change in the spawn prompt. The new design asks again, with
  a new entry.
- **A question:** answer it. The ask stays open.

After the approval, a word of the principal about the design counts as any
other word.

## A failed dispatch

A result or a task notification with no `design.md` is a failed dispatch.
Dispatch the designer again. After two failed dispatches, ask the principal to
choose: try again, or go on with no design. Ask by steps 1 to 4 of "The
approval", with that question and the cause in place of the design. Wait, also
under `Design approval: off`. Only the answer of the principal goes on with no
design:

- **Try again:** write the answer, set `run_state` to `active`, and dispatch
  again. Two more failures ask again, with a new entry.
- **No design:** write it in the same way, and go on to the plan phase.

For a change, a failed dispatch is a result that names no `design.md`, or a
notification that the designer failed. After two failures, say so to the
principal, and ask again about the design as it is.

## A resume

While the run has no `plan` step and no package, take the first row that fits.
The last `design approval` entry of `escalations` is the one that counts.

| The record | You do |
|---|---|
| The goal needs no design by "When it runs" | Dispatch the plan phase. |
| The last answer says to go on with no design | Dispatch the plan phase. |
| The last entry has no `answer` | Send the ask again, with the result when there is a `design.md`. Wait. |
| No `design.md` | Run the step. |
| `Design approval: off` | Send the result again by "The link", from `design.md`. Dispatch the plan phase. |
| No `design approval` entry, or the last answer says to try again | Do the steps of "The approval", from `design.md`. |
| The last answer asks for a change that `design.md` does not list | Take "A change" of "The approval". |
| The last answer asks for a change that `design.md` lists | Do the steps of "The approval", from `design.md`. |
| The last answer approves | Dispatch the plan phase. |

The session can end before a send, so a row sends again what `design.md` holds.
