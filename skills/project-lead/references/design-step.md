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
- **A permission check denied the share:** say so, and send the denied action,
  the reason and the absolute path of `design.html`. This holds with and
  without an orchestrator. Do not share the file yourself.
- **No link for another cause, with no orchestrator:** send the reason and the
  absolute path of `design.html`.
- **No link for another cause, with `run.orchestrator`:** send the absolute
  path of `design.html` and the text of the winning `Design sharing` section,
  or `none`. Ask for no restart to get a tool.

## The approval

No package starts before the principal approves the design. The plan phase
waits too, because the spec and the split follow the design. With no design,
nothing waits.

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
- **A change:** write it in the same way. Send the change to the agent id of the
  designer with `SendMessage`, and end your turn. When that agent cannot
  resume, dispatch again, with the output directory and the change in the spawn
  prompt. The new design asks again, with a new entry.
- **A question:** answer it. The ask stays open.

After the approval, a word of the principal about the design counts as any
other word.

## A failed dispatch

A result or a task notification with no `design.md` is a failed dispatch.
Dispatch the designer again. After two failed dispatches, tell the principal
and go on with no design.

For a change, a failed dispatch is a result that names no `design.md`, or a
notification that the designer failed. After two failures, say so to the
principal, and ask again about the design as it is.

## A resume

While the run has no `plan` step and no package, take the first row that fits.
The last `design approval` entry of `escalations` is the one that counts.

| The record | You do |
|---|---|
| The goal needs no design by "When it runs" | Dispatch the plan phase. |
| No `design.md` | Run the step. |
| `Design approval: off` | Send the result again by "The link", from `design.md`. Dispatch the plan phase. |
| No `design approval` entry | Do the steps of "The approval", from `design.md`. |
| The last entry has no `answer` | Send the ask again with the result, by "The link". Wait. |
| The last answer asks for a change | Take "A change" of "The approval". |
| The last answer approves | Dispatch the plan phase. |

The session can end before a send, so a row sends again what `design.md` holds.
