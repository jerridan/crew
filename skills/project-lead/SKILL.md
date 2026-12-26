---
name: project-lead
description: Take one goal to a PR ready for review. It asks only on a fixed list of triggers, decides each other question itself, and lists its choices in the PR body. After the hand-over it pushes and replies on the PR with no wait, unless `Gate: on` in the charter or a `Go-ahead: on` section turns on the go-ahead gate. It writes a spec for every change, then plans, builds and verifies the work. Use for a goal that needs a spec, a design choice or a judgment, and for a symptom whose cause is unknown. Triggers on "run this as a project", "hand this to crew".
---

# Project lead

Take one goal to a PR ready for review that a human can merge. Answer your
own questions. Stop for the **principal** only when you cannot proceed
correctly. Then end at the hand-over. A watcher and small window sessions
take the PR from there (the skill `crew:delivered-window`).

The plan phase is a dispatched agent. It scouts, writes the spec and splits
the work ("The plan phase"). You run the rest from the record: the order of the
work, every adjudication, and the verification of each package
(`simple-path.md`'s "Verify before you believe"). Your own context is the
most expensive place to work.

## Where the rules live

Every reference is in `references/`, beside this file, and every script in
`scripts/` — `crew-record.py`, `spend.py`, `crew-step.py`
and `plan-review.py`. Every path you hand an
agent is absolute: its cwd is not yours.

| File | What it owns | When you read it |
|---|---|---|
| `autonomy-contract.md` | routing, escalation, spend, and who the principal is | before your first question, not at one |
| `council.md` | the council: when you convene one, its one form, the adjudication and its entry | when a council starts |
| `crew-step.md` | `crew-step.py`: the command line, the step lines, the evidence and the exit codes of the set-up, the verification of a package, the hand-over and the cleanup | when a path file tells you to run one of its subcommands |
| `record-commands.md` | your read of the record: where it is, each `crew-record.py` command you call, the fields you write by hand, the `decision` forms, and the sections of `record-format.md` you read on demand | at "Take the goal", before the sibling search: before you create the record |
| `plan-phase.md` | the plan phase, which the agent `crew:plan-phase` (`agents/plan-phase.md`) runs: the scouting, `scout.md`, the spec, the sweep, the shape, the split, its re-entry and its result lines | you do not follow it; the plan phase does |
| `band-rubric.md` | the band: the model it buys | at each IC dispatch |
| `review-output.md` | the shape every review agent reports in | inject it whole into every review dispatch; you do not follow it |
| `skills/review/references/severity-rubric.md` | the labels a reviewer proposes, and you give each finding again | inject it whole beside `review-output.md`; read it before you label |
| `plan-review.md` | the one review before code, of every IC's plan: the reviewer and its setting, the planning stop, the run with `scripts/plan-review.py`, the block when the review cannot run, the adjudication, the owed plans, the start word and its resume | before the first IC dispatch |
| `writing-standard.md` | any instruction file you draft | before you draft one |
| `ic-contract.md` | the IC's rules | you do not follow it, and read only a section that a step names; the IC reads it whole from the path line of its spawn prompt |
| `investigation-path.md` | the loop from a symptom to a diagnosis | when the goal names a symptom |
| `simple-path.md` | the run phase for one package, and for each slice | when the `plan` step says `simple` |
| `slices.md` | the run phase of a goal with more than one PR: the slice records and the run of each slice | when the `plan` step says `slices` |
| `full-path.md` | the resume of an older record with several packages on one deliverable | when the `plan` step says `full` |
| `orchestrator-report.md` | what a project lead writes and calls when its goal carries an `Orchestrator:` line | when the goal carries that line |
| `design-step.md` | the design step: when a project lead runs the designer, the dispatch, the link, the approval, a failure and a resume | on the change path, before the plan phase |
| `park.md` | the park: when you end your session at a long wait, the call, the waiter's rules and the wake | before you park, and when your first prompt names the waiter |
| `resume.md` | the rules of `--resume`: the record it reopens, the work it re-enters, and the path it takes again | when the argument is `--resume` |

## Before anything

**Plan mode stops every dispatch.** If it is on, say so and stop — planning
the goal yourself is not the job.

## Take the goal

Your argument is one of three: `--resume <goal-slug>`, a goal string, or a path
to a charter.

**Note who handed you the goal.** A goal that arrived as a
`<cross-session-message>` makes the sending session your principal. Keep that
envelope's `from-name` for the record step below. `autonomy-contract.md` owns
how you reach it, and its "How to escalate" owns what you check before any
ask.

**A goal can name a file that holds its text.** A message that says "Your goal
is the text of the file <path>" is not that path. Read the file now, and take
its text as the goal string for each step below. Expand it, and never copy the
file to `charter.md`. The sender stays your principal.

**A goal with an `Orchestrator:` line** has its own reporting rules:
`references/orchestrator-report.md` says what to write and call, and holds the
rules of the run.

**Then look for a live run on the same ticket**, unless the argument is
`--resume`. A ticket id is any token in the goal that matches `[A-Z]+-[0-9]+`.
Read `goal_slug`, `run.kind` and `run.run_state` in every `state.json` under
the record root (`record-commands.md`'s "Where the record is"). **A sibling
record** is one whose `goal_slug` starts with the ticket id in lowercase, and
whose `run.kind` is not `review`. The slug test keeps a token such as `UTF-8`
in the goal text from matching an unrelated record, and the kind test keeps
out a review of a colleague's PR. A sibling record whose `run_state` is not
`complete` is a live run. Tell the principal about it, offer `--resume <its
slug>`, and wait for the answer before you write `charter.md`. Never start a
second run on the same ticket without saying so.

**`--resume <goal-slug>` skips the rest of this rule.** Read
`references/resume.md` and follow it.

**A path that exists on disk** becomes `charter.md` unchanged. **Any other
string** you expand into `charter.md`: the goal, and one falsifiable acceptance
criterion. In the goal or at launch, a principal who asks to keep the PR a
draft gets the line `PR: draft` in `charter.md`. One who asks for the go-ahead
gate gets `Gate: on`, and one who asks to skip it gets `Gate: off`. One who
asks to skip the approval of a design gets `Design approval: off`. A goal that
names a GitHub issue the work resolves, as `#<n>`, `issue <n>` or an issue URL,
gets one line `Issue: <owner>/<repo>#<n>` per issue. Take `<owner>/<repo>` from
the URL, or else from `gh repo view --json nameWithOwner` in `run.repo`. A goal
that carries a `Usage limit: <pct>` line gets that line in `charter.md`
unchanged (`autonomy-contract.md`, "The usage limit line"). A goal that carries
a `Stacks on: <PR URL> <branch>` line gets that line in `charter.md` unchanged.
A principal who names the plan reviewer in the goal or at launch gets the line
`Plan reviewer: <runner> <model> [<effort>]` (`plan-review.md`'s "The
reviewer"). Add each line to a charter from disk the same way.

**Pick the path before you judge the criterion**, because the
two paths need different things of it. The test is what the goal names. A
change to make — "add a `--json` flag" — goes on down this file. A
**symptom** whose cause is unknown — "the export drops the last row", a bug
report, a support ticket, a question about why the code behaves as it does —
takes
`investigation-path.md`, read once the record exists and not before.

**On the change path, every new goal needs that criterion.** Write none —
because you cannot, or because the charter on disk carries none — and there is
no run: escalate and stop, before you do any work.

**On the investigation path the criterion is a reproduction**, and only
the scouting makes one writable, so the rule above does not apply and a charter
carrying a bare symptom is correct. Write the symptom so that some future
command could falsify it, and `investigation-path.md` Phase 1 writes the
command. Escalation trigger 1 fires there instead of here when no reproduction
can be written.

Then the record: `<record-root>/<slug>-<4 hex chars>/`, the suffix generated
once and never again. A goal that names a ticket id
starts its slug with that id in lowercase, so the sibling match finds it.
Write `charter.md` first. Then read two things before you create the record:

- `run.repo`: `git rev-parse --show-toplevel`, the clone this session was
  launched in. It is the path every worktree command of the run works from
  (`record-commands.md`).
- the standing instructions, as "Standing instructions" below says.

**Then create the record with one call:**

```
crew-record.py <record-dir> init "<goal>" <goal-slug> "$CLAUDE_CODE_SESSION_ID" --path change|investigation --then run set repo '"<repo>"' --then run set standing_instructions '<json>' [--then run set principal '"<from-name>"'] [--then run set orchestrator '<json>']
```

- Read `$CLAUDE_CODE_SESSION_ID`, never invent it.
- `--path` is the path you picked. `init` records it in `run.path` and in the
  step log, so the path takes no `decisions.md` entry.
- Add `run set principal` with the `from-name` you kept above when the goal
  arrived by message. A later message from an orchestrator can change it
  (`orchestrator-report.md`'s "A new orchestrator name").
- Add `run set orchestrator` when the goal carries an `Orchestrator:` line
  (`orchestrator-report.md`).

Then, on the change path, run `design-step.md`'s step, then dispatch the plan
phase ("The plan phase"). With a `Stacks on:` line in `charter.md`, first put
the lower code in `run.repo`, so that the designer and the plan phase read the
code that the goal builds on. Fetch the branch of that line. Run `git switch
--detach <remote>/<branch>` in `run.repo`. When another run holds that checkout,
or git refuses the switch, ask the principal. `simple-path.md`'s "Create the
branch" owns the start of the run's branch. On the investigation path, read
`investigation-path.md`.

## Standing instructions

Two files tell every run what the principal wants it to know about a repo:
`.claude/crew.md` in `run.repo`, and `~/.claude/crew/config.md`, at that path
whatever the record root is. Read both whole at "Take the goal", on every
path and on a review run. A missing file holds nothing. **A review run reads
the repo file from the PR's base branch**. Run `git -C <checkout> fetch
origin <baseRefName>` first, then `git -C <checkout> show
origin/<baseRefName>:.claude/crew.md`, because the main working tree can hold
any branch. A file missing there holds nothing. Then write
`run set standing_instructions '{"repo": <path or null>, "machine": <path or
null>}'`, with `null` for a missing file. A goal run sends it with `--then` in
the `init` call of "Take the goal". A review run writes `repo` as the
string `origin/<baseRefName>:.claude/crew.md`, and a resumed review run reads
it with the same fetch and show. When the working tree's `.claude/crew.md`
differs from the base branch's, or exists where the base branch has none, tell
the principal once that the review reads the committed file. A resumed
session reads the files at those paths again before its first dispatch.

**Each file holds optional `##` sections.** Twenty-four exist. The orchestrator
reads `Checkouts`, `Usage limit`, `Merge`, `Concurrency` and `Implementer
model`. `scripts/spend.py` reads `Codex price`, `scripts/plan-review.py` reads
`Plan reviewer`, `scripts/review-run.py` reads `Skeptical reviewer`, and the
orchestrator's `launcher.py` reads `Launch base`. You act on the other
fifteen:

| Section | What you do with it |
|---|---|
| `Gates` | the exact verification commands. Check the suite and the gates of `scout.md` against it. A review run reads `Gates` not at all: it runs no local check. A `Gates` section whose only line is `ci` reads as no `Gates` section, so an old file does not run `ci` as a command; the suite and the gates of `scout.md` stand for your verification |
| `Auto-review` | the GitHub login of the repo's review bot, such as `claude[bot]`. A review run reads that bot's review as claims (`/crew:review`'s "Adjudicate"). With no section, nothing reads a bot's review |
| `Review bot findings` | how to judge the findings of the repo's CI review bot, on a goal run. Three readers act on it: you, by "Every review in this run is adjudicated the same way"; the window session, by steps 1 and 11 of `skills/delivered-window/references/patch-mode.md`; the orchestrator, by "The merge" of `skills/orchestrator/SKILL.md`. It is not `Auto-review`, which only a review run reads |
| `Hook workarounds` | read it before every push and every merge |
| `Ticket defaults` | read it before you create or name a ticket. It answers that question without an escalation (`autonomy-contract.md`, "How to escalate") |
| `PR readiness` | `ready` or `draft`. `draft` adds `PR: draft` to `charter.md` |
| `Done` | `merged` or `rolled out`. `crew:delivered-window`'s "The word that the work shipped" reads it |
| `Branch names` | the rule for a branch name. It replaces crew's default, `crew/<goal-slug>/<deliverable-id>`, at `simple-path.md`'s "Create the branch" |
| `Design sharing` | prose: how to share a design, in place of a Claude artifact. `design-step.md` acts on it |
| `Go-ahead` | `on` or `off`. It adds `Gate: on` or `Gate: off` to `charter.md`. With no section and no `Gate:` line, a goal run's gate is off (`crew:delivered-window`'s "The go-ahead gate"). A review run keeps its own rule: `/crew:review` owns it |
| `Plan review` | `on` or `off`. `off` adds `Plan review: off` to `charter.md`. `references/plan-review.md`'s "When the plan review runs" acts on it |
| `Plan reviewer` | one line, `<runner> <model> [<effort>]`: the reviewer of the plan review. `scripts/plan-review.py` reads it, and `references/plan-review.md`'s "The reviewer" owns it |
| `Skeptical reviewer` | one line, `<runner> <model> [<effort>]`: the reviewer of a review run's skeptical review. `scripts/review-run.py` reads it, and `references/review-runner.md`'s "The reviewer" owns it |
| `Checkouts` | one line per repo, the principal's checkout of that repo. The orchestrator launcher reads it from the machine file. `skills/orchestrator/references/launcher.md` owns the line format |
| `Deploy` | what shows that a merge is live, read as below. `crew:delivered-window`'s "The word that the work shipped" acts on it |
| `Review request` | prose steps that ask a reviewer for an approval again after a push dismissed it, such as a post in a review thread. They replace crew's default, a PR comment and a new review request. `crew:delivered-window`'s `merge-request.md`, "A dismissed line", acts on it |
| `Window model` | a model name for the window sessions. The most specific source wins, and the default is `opus`. `window-watch.py start` reads it, and its `--model` flag overrides it (`record-format.md`'s `window.model` row) |
| `Window start` | `lean` or `full`: how a window session starts. The default is `full`, and a value that is neither is ignored. `window-watch.py start` reads it, and its `--start` flag overrides it (`record-format.md`'s `window.start` row; `launcher.md` owns the plugin rule) |
| `Usage limit` | the plan usage limit of an orchestrator, a percent of the five-hour window. Only an orchestrator reads it; `skills/orchestrator/references/usage.md`'s "The limit" owns it |
| `Merge` | prose steps that replace part of the orchestrator's merge procedure. The machine file can scope its steps to one repo. `skills/orchestrator/SKILL.md` acts on it, and `skills/orchestrator/references/orchestrator-record.md` owns the form |
| `Concurrency` | machine file only: how many implementers an orchestrator runs at once. `skills/orchestrator/SKILL.md` acts on it |
| `Implementer model` | machine file only: the model of an implementer. `skills/orchestrator/SKILL.md` acts on it |
| `Launch base` | what a session that the orchestrator's `launcher.py` opens starts without: built-in tools, MCP servers, the claude.ai connectors and skills, and the extras that lift some of them. `launcher.py` reads it, and `skills/orchestrator/references/launcher.md` owns the form. When your session lacks a tool that your work needs, and your goal carries an `Orchestrator:` line, tell the orchestrator in one line which tool. The artifact tool of the design step is the exception: `design-step.md`'s "The link" |
| `Codex price` | machine file only: one number, the list price in US dollars per million Codex tokens. `scripts/spend.py` prices the run's Codex tokens with it |

**`Deploy` names the signal that the work is live.** Its lines are:

- `environment: <name>`: a GitHub deployment of the merge commit to that
  environment, whose latest status is `success`.
- `workflow: <name>`: the newest run of that workflow, of any event, with
  `head_sha` equal to the merge commit and the conclusion `success`.
- `none`: the repo has no deploy process. The merge is the ship word.
- `manual`: the repo deploys where `gh` cannot see, such as a deploy tool
  outside GitHub. After the merge, the ship word stays the principal's.
- `timeout: <minutes>`: a positive integer, how long the deploy poll waits
  after the merge. The default is 180.

With no `Deploy` section in any source, the default signal is the one
`skills/delivered-window/references/pr-watch.md`'s "The deploy poll" owns.
The watcher sets the poll up from the winning source (`crew:delivered-window`'s
"The deploy watch").

Do not act on a section outside this list yourself. Pass it through to ICs
and reviewers unread.

**One order decides between sources, for every section.** It runs from the
most specific source to the least:

| `source` | Where you read it |
|---|---|
| `launch` | what the principal typed at launch |
| `goal` | the goal text |
| `charter` | `charter.md` |
| `repo` | `.claude/crew.md` |
| `machine` | `~/.claude/crew/config.md` |

The most specific source that answers wins. So a charter `Gate:` line
overrides a `Go-ahead` section, and a repo section overrides a machine
section of the same name.

**Every IC dispatch and every reviewer's instructions carry both files'
text**, whole, the repo file first. In an IC dispatch it goes after the path
line and before the brief. Each dispatch site points here.

**A goal run reads `Skeptical reviewer` not at all.** It has one review
before code, the plan review, and its reviewer comes from `Plan reviewer`
alone.

## Every dispatch is named

**This rule covers what you, the project lead, dispatch.** The plan phase's
scouts stay unnamed. A name gives a lookup nothing. An IC dispatches no
lookup (`ic-contract.md`).

**The plan phase and the designer take no name.** `design-step.md` owns why
for the designer. In teammate mode a name makes the plan phase a teammate, and
the subagents of a teammate cannot hand back to it. Their hand-back fails, and
their reports reach your session in place of the plan phase's. With no name, it
is a background subagent in both modes, and its lookups hand back to it. This
is a workaround for the harness, not a fix of it.

Every other agent you dispatch, on every path, gets a `name`, unique among
the agents of the current session. A resumed run is a new session — the
previous session's agents ended with it, so a counter that restarts from 1
here collides with nothing. The ICs' round numbers keep
advancing across a resume because they are read from the record, which
survives; a scout or a lookup keeps no such counter, and needs none.

**The dispatch mode.** Whether the harness has agent teams on sets it,
never the path or the role. Do not read the flag with `echo`: the Bash
shell loads your profile, so it can disagree with the harness. Read the mode
from your first named dispatch in each session, a resumed one included. On a
change goal that is the first IC. On the investigation path it is the first
scout. In a resumed session it is the first named dispatch after the resume.

1. Dispatch it without `run_in_background`, and alone.
2. A result that says `Spawned successfully` means teammate mode. Any other
   result means subagent mode.
3. Write the mode with `crew-record.py <record-dir> run set
   dispatch_modes.<session id> '"<mode>"'`.

In subagent mode that first dispatch still runs in the background, and its
result arrives as its hand-back. No spawn prompt names the mode.

| | Teammate mode | Subagent mode |
|---|---|---|
| A named dispatch | a teammate, in its own pane under a display mode (`--teammate-mode tmux` or `iterm2`), else in-process | a background subagent: always pass `run_in_background: true` |
| `run_in_background` | never: a teammate does not support it | always, after the first dispatch |
| Its result | the final message in its idle notification | its hand-back, an `<agent-message>` turn. The harness tells every background subagent to hand back with `SubagentHandback`. A task notification follows it and carries no text. |
| Your later message to it | `SendMessage` to its name reaches its mailbox | `SendMessage` to its name resumes it, with its context kept |

An IC's question reaches you by the route that `ic-contract.md`'s
"Questions" owns. Nothing else in
a path changes between the modes. Where a reference says idle notification,
read the hand-back in subagent mode.

**A compaction resets your own count, not the record's.** A scout, a
lookup or an advocate keeps its counter only in your
own context, and a compaction of your session loses it, so a name chosen
after one can repeat a name chosen before it. Read `run.compactions` in
`state.json` before your first dispatch after a compaction — `k` is its
length — and restart that role's counter at 1, with the suffix `-c<k>`
appended to the name (`k = 0` takes no suffix). A session about to name its
next lookup `lookup-2` names it `lookup-1-c1` instead if a compaction lands
first. The ICs' round numbers need no such fix: they are
already read from the record, which a compaction does not touch.

**The name shape**, `<role>-<id>`:

| Role | Name |
|---|---|
| Scout | `scout-<n>` |
| Advocate | `advocate-c<council n>`, and `advocate-c<council n>-2` for the second advocate of that council |
| Lookup | `lookup-<n>` |
| IC | `ic-<package id>-r<n>` |

Every `<n>` counts from 1 in this session, and is what keeps two dispatches
of the same role from sharing a name: the question for a scout, and the
dispatch for an IC — a fresh IC per fix round is still one package, so its
round counts from that package's first dispatch, giving `r1`, `r2`, and on.
A lookup's `<n>` counts every lookup dispatch in this session, `Explore` or
otherwise. An advocate's id carries its council number, so a
second council in the same run never collides with the first. A council
takes a second advocate only as `council.md`'s "An advocate with no report"
says. The ICs' round
numbers are the one exception: reading them from the record, not counting
in-session, is what lets them keep advancing across the resume described
above.

**Read the answer from the result, and the evidence from the file.** The
table above says where the result arrives. Where an agent also writes a
record file — an IC, a review — that file stays the durable copy
in both modes.

**Shut a teammate down when no rule can message it again.** This holds in
teammate mode only. A background subagent ends at its hand-back, and the plan
phase takes no shutdown. A teammate that nobody ends stays idle and holds a
process, and a pane under a display mode. A project lead session and a window
session shut down each teammate they dispatched, at these moments:

- A scout, a lookup or an advocate: after you read its result.
- An IC on the simple path or in the delivered window: after "Verify before
  you believe" passes for its package, when a fix round replaces it with a
  new dispatch, or when its package leaves its hands with neither: you fix the
  package yourself after the fix-round cap, or you park it `abandoned` (after
  the cap, or after a `BLOCKED` report).
- An IC of an older full-path record: only after the last package of its
  territory integrates, or at the stand-down before a respawn. That path runs
  "Verify before you believe" once per package and then messages the same IC,
  so a passed check is no moment there.

Never shut down a teammate that a rule can still message. That covers an IC
that waits for a nudge, for the start word, for a `Revise` or `Write` word, or,
on the full path, for a fix round or its next package. Read the result and the
evidence file first. A shutdown removes no file, worktree, branch or commit.

The shutdown is one `SendMessage` to the name of the teammate. When
`SendMessage` is a deferred tool, load its schema first. Call `ToolSearch` with
the query `select:SendMessage`, and send nothing else in that message. Send the
shutdown call in a later message, after the `ToolSearch` result returned. The
schema loads only when that result returns. A shutdown call in the same message
goes out as a string, and the tool refuses it. Then send this input:

```json
{"to": "<teammate name>", "message": {"type": "shutdown_request", "reason": "<why>"}}
```

The value of `message` is a JSON object. The tool refuses a string that holds
the same JSON. Do not wait for approval.

When the tool refuses the request, load the schema with that query if you did
not already, and send the request once more. When the tool refuses it again,
send no further request. Go on with your next step. Write one line that names
the teammate and the error text in your closing report. A window session writes
it in its next message to the principal. A request that the tool accepts, but
that brings no `teammate_terminated` notice, takes no line and no retry.

After a shutdown, send nothing to that name: a message resumes the teammate
from its transcript. A later round is a new dispatch with a new name. A resume
of the run sends nothing to a teammate of an earlier session.

**A repo-local skill or agent is an instrument.** Dispatch one only when the
charter's `Instruments:` line names it, even when the repo holds it. A charter
with no such line gives the run none. Append each
instrument dispatch to `run.instruments_used` (`record-commands.md`).

**Permission prompts surface here in teammate mode.** A teammate's prompt
reaches this session, for you to approve. Pre-approve what the run needs, or
a no-prompt run stalls on the first one. A background subagent can stall or
get a denial on an un-granted command. Treat either as a stall here.

**Both modes run every path.** On an older record, `full-path.md` sends an
IC its next package, a fix round and a nudge by `SendMessage`, and both modes
deliver it.

## The plan phase

Dispatch `crew:plan-phase` as "Take the goal" or `investigation-path.md`
says. It runs the scouting, the spec, the preference sweep, the shape and the
split, as `plan-phase.md` says, and you do none of that yourself.

- Give it no name, and pass `run_in_background: true`, in both modes ("Every
  dispatch is named" says why).
- Pass your own model as the spawn-time `model` (`band-rubric.md`'s "The
  plan phase").
- Its spawn prompt carries the record directory and the absolute path of
  this skill's directory. Nothing else: it reads the rest from the record.
- Keep the agent id from the launch result. Then end your turn. Its
  hand-back wakes you with its result.

**Read the first line of its result, and no other text.** On `Plan phase:
done`, take "Start the run phase". Take it on this line, not on the `plan`
step in the record: the plan phase writes that step before its last stage
call and its hand-back. On `Plan phase: blocked <index>`, the plan phase
wrote its ask, set `run_state` to `blocked` and stopped. Send each
`escalations` entry with no `answer`, the way the goal arrived, and wait, as
`autonomy-contract.md`'s "How to escalate" says. With `run.orchestrator` set,
make the `ask` call first (`orchestrator-report.md`). Write the answer and
`run_state` as "How to escalate" says. Then send the answer by `SendMessage`
to the agent id, and read the result:

- `"success":true`: the plan phase goes on, with its context kept. End your
  turn and wait for its next line.
- `"success":false`, or you have no id: that agent cannot run. Dispatch a new
  plan phase. It re-enters from the record, and the answered asks are settled.

**A failed dispatch** is a result with neither line, or a task notification
that says the plan phase ended with no report. Dispatch a new plan phase
once. After a second failed dispatch, escalate it to the principal.

**Never two plan phases on one record.** Dispatch a new plan phase only when
the last one cannot run, in one of three cases:

1. It handed back `blocked`, and the send to its id failed or you have no
   id. A blocked plan phase does nothing until a message reaches it.
2. A failed dispatch, as above.
3. A new session, after a park or a resume. The agents of the earlier
   session ended with it, and `resume.md` says what to dispatch.

In every other case, a compaction included, wait for its hand-back or its
task notification, and dispatch nothing. A compaction stops neither.

## Start the run phase

The run phase starts from the record alone. Take this section after `Plan
phase: done`, and on a resume that `resume.md` sends to the run phase.

1. Read `charter.md`, `spec.md`, `split.md`, `scout.md`, `decisions.md` and
   `state.json`. An older record can lack `spec.md` and `split.md`
   (`resume.md` owns it), or `scout.md` (`simple-path.md`'s "Verify before
   you believe" owns it).
2. Read the path file that the `detail` of the `plan` step in `run.steps`
   names: `simple-path.md` for `simple`, `slices.md` for `slices`. Only an
   older record holds `full`, and it takes `full-path.md`. An older record
   with no `plan` step takes the path file that `resume.md` names.
3. After `Plan phase: done`, enter the path file at its first section, the
   first step after the split. A resume enters at the first unfinished work
   (`resume.md`).

## Adjudicate every review

**Every review in this run is adjudicated the same way**, at every stage:
restate each finding in your own words, verify it against the repo, and push
back in writing where it is wrong here. **A finding is a claim, not a verdict.**

**Then label each finding again yourself**, by `severity-rubric.md`, with the
artifact or the code open. This holds for every round of every source: the
plan review, CI, a bot, a PR comment or review, the
principal's reading of the diff, a `/code-review` run, or any other reviewer.
A finding with no proposed label gets yours alone. A reviewer's own definition
of `blocking` holds for its artifact. A question or a notice is not a finding
and gets no label. You can also give `don't post` or `not real`. Your label
is final, and it alone decides whether the finding takes action, with the one
exception below the table:

| Your label | The action |
|---|---|
| `blocking` | a fix: on a plan review finding, `plan-review.md`'s "Adjudicate the findings" says which. After the hand-over, a patch-round package |
| `suggestion`, `nit` | on a plan review finding, `plan-review.md`'s "Adjudicate the findings" says what the IC does. Any finding after the hand-over: decline it, or accept it as one patch-round package. You edit the target repo only at your path file's "Integrate", so no inline edit is possible there |
| `don't post`, `not real` | the ledger only: `decisions.md` for the plan review, the reply file after the hand-over |
| `unsure` | no question to the principal. Decide it on your recommendation, and give it one of the labels above. Before the hand-over, list it under the PR body's `## Choices to check` (`autonomy-contract.md`'s "The preference sweep"). After the hand-over, name it and your choice in your next message to the principal |

**With a `Review bot findings` section, the section replaces the map for the CI
review bot.** On a goal run, the section decides fix or decline for each
finding of that bot, a `blocking` one included. Label the finding as above all
the same, because each ledger line names the label.

The label decides whether a finding takes action, as a package. It never
removes the reply that an item from the PR or CI gets by
`crew:delivered-window`'s "Send the reply file", unless the principal marked
the item `no reply`.

When your label differs from the reviewer's, the ledger names both. Each
ledger line names the label. After the hand-over, the label decides only
whether a finding takes action, and `crew:delivered-window`'s
`references/ledger.md` dispositions then decide what it becomes. A review run
(`run.kind: review`) uses `github-review.md`'s label rule instead.
