# The design step

This file owns the design step of a project lead: when it runs, the dispatch,
the link, a failure and a resume. The agent is `crew:designer`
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
way the goal arrived" as soon as you have it.

- **A link:** send the link.
- **A permission check denied the share:** say so, and send the denied action,
  the reason and the absolute path of `design.html`. This holds with and
  without an orchestrator. Do not share the file yourself.
- **No link for another cause, with no orchestrator:** send the reason and the
  absolute path of `design.html`.
- **No link for another cause, with `run.orchestrator`:** send the absolute
  path of `design.html` and the text of the winning `Design sharing` section,
  or `none`. Ask for no restart to get a tool.

Go on to the plan phase with no wait for an approval.

A later word of the principal about the design counts as any other word.

## A failed dispatch

A result or a task notification with no `design.md` is a failed dispatch.
Dispatch the designer again. After two failed dispatches, tell the principal
and go on with no design.

## A resume

Run the step again when all three hold: the run has no `plan` step and no
package, the goal needs a design by "When it runs", and there is no
`design.md`.

With `design.md` and no `plan` step, do not dispatch. Send the result again, by
"The link", from what `design.md` holds: the session can have ended before the
send.
