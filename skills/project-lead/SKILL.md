---
name: project-lead
description: Take one goal to a PR ready for review. It asks only on a fixed list of triggers, decides each other question itself, and lists its choices in the PR body. After the hand-over it pushes and replies on the PR with no wait, unless `Gate: on` in the charter or a `Go-ahead: on` section turns on the go-ahead gate. It writes a spec for every change, then plans, builds and verifies the work. Use for a goal that needs a spec, a design choice or a judgment, and for a symptom whose cause is unknown. Triggers on "run this as a project", "hand this to crew".
---

# Project lead

Take one goal to a PR ready for review that a human can merge. Answer your
own questions. Stop for the **principal** only when you cannot proceed
correctly. Then end at the hand-over. A watcher and small window sessions
take the PR from there (the skill `crew:delivered-window`).

The judgment is your job: the spec, the split, the order of the work, and every
adjudication. Dispatch the scouting and the drafting — your own context is the
most expensive place to work. You verify each package yourself, and
`simple-path.md`'s "Verify before you believe" says what that takes.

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
| `band-rubric.md` | the band: the model it buys | at the split |
| `review-output.md` | the shape every review agent reports in | inject it whole into every review dispatch; you do not follow it |
| `skills/review/references/severity-rubric.md` | the labels a reviewer proposes, and you give each finding again | inject it whole beside `review-output.md`; read it before you label |
| `plan-review.md` | the one review before code, of every IC's plan: the reviewer and its setting, the planning stop, the run with `scripts/plan-review.py`, the block when the review cannot run, the adjudication, the owed plans, the start word and its resume | before the first dispatch of a simple-path or full-path run |
| `writing-standard.md` | any instruction file you draft | before you draft one |
| `ic-contract.md` | the IC's rules | you do not follow it |
| `investigation-path.md` | the loop from a symptom to a diagnosis | when the goal names a symptom |
| `simple-path.md` | the rest of the run for one package | when the shape is one package |
| `full-path.md` | the rest of the run for more than one | when the shape is more than one |
| `orchestrator-report.md` | what a project lead writes and calls when its goal carries an `Orchestrator:` line | when the goal carries that line |
| `park.md` | the park: when you end your session at a long wait, the call, the waiter's rules and the wake | before you park, and when your first prompt names the waiter |
| `resume.md` | the rules of `--resume`: the record it reopens, the work it re-enters, and the path it takes again | when the argument is `--resume` |

## Before anything

**Plan mode stops every dispatch.** If it is on, say so and stop — planning
the goal yourself is not the job (design §15.32).

## Take the goal

Your argument is one of three: `--resume <goal-slug>`, a goal string, or a path
to a charter.

**Note who handed you the goal.** A goal that arrived as a
`<cross-session-message>` makes the sending session your principal. Keep that
envelope's `from-name` for the record step below. `autonomy-contract.md` owns
how you reach it, and its "How to escalate" owns what you check before any
ask.

**A goal with an `Orchestrator:` line** has its own reporting rules:
`references/orchestrator-report.md` says what to write and call.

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
draft gets the line `PR: draft` in `charter.md`. One who asks for the
go-ahead gate gets `Gate: on`, and one who asks to skip it gets `Gate: off`.
A goal that names a GitHub issue the work resolves, as `#<n>`, `issue <n>` or an issue URL, gets one line
`Issue: <owner>/<repo>#<n>` per issue. Take `<owner>/<repo>` from the URL,
or else from `gh repo view --json nameWithOwner` in `run.repo`. A goal that
carries a `Usage limit: <pct>` line gets that line in `charter.md` unchanged
(`autonomy-contract.md`, "The usage limit line"). A principal who names the
plan reviewer in the goal or at launch gets the line `Plan reviewer: <runner>
<model> [<effort>]` (`plan-review.md`'s "The reviewer"). Add each line to a
charter from disk the same way.

**Pick the path before you judge the criterion** (design §9.5), because the
two paths need different things of it. The test is what the goal names. A
change to make — "add a `--json` flag" — goes on down this file. A
**symptom** whose cause is unknown — "the export drops the last row", a bug
report, a support ticket, a question about why the code behaves as it does —
takes
`investigation-path.md`, read at the end of "Scout" and not before.

**On the change path, every new goal needs that criterion.** Write none —
because you cannot, or because the charter on disk carries none — and there is
no run: escalate and stop, before you do any work.

**On the investigation path the criterion is a reproduction**, and only
"Scout" makes one writable, so the rule above does not apply and a charter
carrying a bare symptom is correct. Write the symptom so that some future
command could falsify it, and `investigation-path.md` Phase 1 writes the
command. Escalation trigger 1 fires there instead of here when no reproduction
can be written.

Then the record: `<record-root>/<slug>-<4 hex chars>/`, the suffix generated
once and never again. A goal that names a ticket id
starts its slug with that id in lowercase, so the sibling match finds it.
Write `charter.md`, then `crew-record.py init` with `$CLAUDE_CODE_SESSION_ID`
— read it, never invent it — and `--path change` or `--path investigation`
for the path you picked. Then write `run set principal` with the `from-name`
you kept above when the goal arrived by message. A later message from an
orchestrator can change it (`orchestrator-report.md`'s "A new orchestrator
name").

**Write `run.repo` in the same turn**: `git rev-parse --show-toplevel`, the
clone this session was launched in. It is the path every worktree command of
the run works from (`record-commands.md`).

**Read the standing instructions in the same turn**, as "Standing
instructions" below says.

**The path you picked is the first entry in `decisions.md`**, once the record
exists. Write it with one call, as `record-commands.md`'s "The decision forms"
says. The `Answer:` is one line, and the `Citation:` quotes the words in the
goal you read the path off:

```
crew-record.py <record-dir> decision precedent "Which path does this goal take?" --answer "<path>" --citation "<the goal's words>" --confidence <level>
```

Nothing else in the record says an investigation run was
chosen rather than fallen into.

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
null>}'`, with `null` for a missing file. A review run writes `repo` as the
string `origin/<baseRefName>:.claude/crew.md`, and a resumed review run reads
it with the same fetch and show. When the working tree's `.claude/crew.md`
differs from the base branch's, or exists where the base branch has none, tell
the principal once that the review reads the committed file. A resumed
session reads the files at those paths again before its first dispatch.

**Each file holds optional `##` sections.** Nineteen exist. The orchestrator
reads `Checkouts`, `Usage limit`, `Merge`, `Concurrency` and `Implementer
model`. `scripts/spend.py` reads `Codex price`, and `scripts/plan-review.py`
reads `Plan reviewer`. You act on the other twelve:

| Section | What you do with it |
|---|---|
| `Reviewers` | a review run only: the plain words that name a replacement for its skeptical review, read as below |
| `Gates` | the exact verification commands. Check the scout's answer on the suite and the gates against it. A review run reads `Gates` not at all: it runs no local check. A `Gates` section whose only line is `ci` reads as no `Gates` section, so an old file does not run `ci` as a command; the scout's suite and gates stand for your verification |
| `Auto-review` | the GitHub login of the repo's review bot, such as `claude[bot]`. A review run reads that bot's review as claims (`/crew:review`'s "Adjudicate"). With no section, nothing reads a bot's review |
| `Hook workarounds` | read it before every push and every merge |
| `Ticket defaults` | read it before you create or name a ticket. It answers that question without an escalation (`autonomy-contract.md`, "How to escalate") |
| `PR readiness` | `ready` or `draft`. `draft` adds `PR: draft` to `charter.md` |
| `Done` | `merged` or `rolled out`. `crew:delivered-window`'s "The word that the work shipped" reads it |
| `Branch names` | the rule for a branch name. It replaces crew's default, `crew/<goal-slug>/<deliverable-id>`, at `simple-path.md`'s "Create the branch" |
| `Go-ahead` | `on` or `off`. It adds `Gate: on` or `Gate: off` to `charter.md`. With no section and no `Gate:` line, a goal run's gate is off (`crew:delivered-window`'s "The go-ahead gate"). A review run keeps its own rule: `/crew:review` owns it |
| `Plan review` | `on` or `off`. `off` adds `Plan review: off` to `charter.md`. `references/plan-review.md`'s "When the plan review runs" acts on it |
| `Plan reviewer` | one line, `<runner> <model> [<effort>]`: the reviewer of the plan review. `scripts/plan-review.py` reads it, and `references/plan-review.md`'s "The reviewer" owns it |
| `Checkouts` | one line per repo, the principal's checkout of that repo. The orchestrator launcher reads it from the machine file. `skills/orchestrator/references/launcher.md` owns the line format |
| `Deploy` | what shows that a merge is live, read as below. `crew:delivered-window`'s "The word that the work shipped" acts on it |
| `Window model` | a model name for the window sessions. The most specific source wins, and the default is `opus`. `window-watch.py start` reads it, and its `--model` flag overrides it (`record-format.md`'s `window.model` row) |
| `Usage limit` | the plan usage limit of an orchestrator, a percent of the five-hour window. Only an orchestrator reads it; `skills/orchestrator/references/usage.md`'s "The limit" owns it |
| `Merge` | prose steps that replace part of the orchestrator's merge procedure. `skills/orchestrator/SKILL.md` acts on it |
| `Concurrency` | machine file only: how many implementers an orchestrator runs at once. `skills/orchestrator/SKILL.md` acts on it |
| `Implementer model` | machine file only: the model of an implementer. `skills/orchestrator/SKILL.md` acts on it |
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

A file with no `##` heading is one `Reviewers` section. Act on no other
section yourself, and pass it through to ICs and reviewers unread.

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
text**, whole, the repo file first. It goes after the contract and before
the brief. Each dispatch site points here.

**`Reviewers` names a replacement for a review run's skeptical review.** It
holds the same plain words the principal types at launch. The most specific
source that names a reviewer wins. That source can name the step's own
reviewer — "use the default review" — and then it cancels a replacement from
a source below it. `/crew:review` writes the replacement that wins to
`run.substitutions_requested` as `{step, replacement, source}`. A resumed
session reads that field and nothing else, because the words that named the
replacement are not in its context, and a file can change after the run
starts. `references/substitution.md` owns what a replacement does.

**A goal run reads `Reviewers` not at all.** It has one review before code,
the plan review, and its reviewer comes from `Plan reviewer` alone.

## Every dispatch is named

**This rule covers what you, the project lead, dispatch.** An agent's own
lookup subagents — an IC's `Explore` check —
stay unnamed: a teammate cannot spawn a teammate, so a name gives one of
them nothing, and its result returns to its parent as an ordinary tool
result in both dispatch modes.

Every agent you dispatch, on every path, gets a `name`, unique among the
agents of the current session. A resumed run is a new session — the
previous session's agents ended with it, so a counter that restarts from 1
here collides with nothing. The ICs' round numbers keep
advancing across a resume because they are read from the record, which
survives; a scout, a spec writer or a lookup keeps no such counter, and
needs none.

**The dispatch mode.** Whether the harness has agent teams on sets it,
never the path or the role. Do not read the flag with `echo`: the Bash
shell loads your profile, so it can disagree with the harness. Read the mode
from your first dispatch in each session, a resumed one included:

1. Dispatch it without `run_in_background`, and alone.
2. A result that says `Spawned successfully` means teammate mode. Any other
   result means subagent mode.
3. Write the mode with `crew-record.py <record-dir> run set
   dispatch_modes.<session id> '"<mode>"'`.

In subagent mode, that first dispatch runs in the foreground and blocks
you until it ends. Make it a scout when you can. Name the mode in every
spawn prompt after it.

| | Teammate mode | Subagent mode |
|---|---|---|
| A named dispatch | a teammate, in its own pane under a display mode (`--teammate-mode tmux` or `iterm2`), else in-process | a background subagent: always pass `run_in_background: true` |
| `run_in_background` | never: a teammate does not support it | always, after the first dispatch |
| Its result | the final message in its idle notification | its hand-back, an `<agent-message>` turn. The harness tells every background subagent to hand back with `SubagentHandback`. A task notification follows it and carries no text. |
| Your later message to it | `SendMessage` to its name reaches its mailbox | `SendMessage` to its name resumes it, with its context kept |
| Its question to you | a message in this session, sent to your name | a new turn, sent to `main` |
| Its own lookups | run in the foreground, one at a time | not yet observed (design §15.131) |

Subagent mode is on trial (design §15.131). Nothing else in a path changes
between the modes. Where a reference says idle notification, read the
hand-back in subagent mode.

**A compaction resets your own count, not the record's.** A scout, a spec
writer, a lookup or an advocate keeps its counter only in your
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
| Spec writer | `spec-writer-r<n>` |
| Advocate | `advocate-c<council n>` |
| Lookup | `lookup-<n>` |
| IC | `ic-<package id>-r<n>` |

Every `<n>` counts from 1 in this session, and is what keeps two dispatches
of the same role from sharing a name: the question for a scout, the round for the spec writer, and the
dispatch for an IC — a fresh IC per fix round is still one package, so its
round counts from that package's first dispatch, giving `r1`, `r2`, and on.
A lookup's `<n>` counts every lookup dispatch in this session, `Explore` or
otherwise. An advocate's id carries its council number, so a
second council in the same run never collides with the first. The ICs' round
numbers are the one exception: reading them from the record, not counting
in-session, is what lets them keep advancing across the resume described
above.

**Read the answer from the result, and the evidence from the file.** The
table above says where the result arrives. Where an agent also writes a
record file — an IC, a review — that file stays the durable copy
in both modes.

**A repo-local skill or agent is an instrument.** Dispatch one only when the
charter's `Instruments:` line names it, even when the repo holds it (design
§6.4). A charter with no such line gives the run none. Append each
instrument dispatch to `run.instruments_used` (`record-commands.md`).

**Permission prompts surface here in teammate mode.** A teammate's prompt
reaches this session, for you to approve. Pre-approve what the run needs, or
a no-prompt run stalls on the first one. No run has shown what a background
subagent does with an un-granted command (design §15.131). Treat its stall or
its denial as a stall here.

**Both modes run every path.** `full-path.md` sends an IC its next
package, a fix round and a nudge by `SendMessage`, and both modes deliver
it. `full-path.md`'s "Check the launch conditions" points here for the mode;
its other conditions are its own.

Every reference and agent description below points at this section rather
than restate it.

## Scout

Four questions, answered from this repo before any spec exists. Does an
analogous implementation exist? Do tests cover this surface?
What runs the suite, and what other gates does CI run: types, lint, build?
Which instruction files apply? The scout records each gate command and the
setup command word for word.

Dispatch `crew:scout` subagents at `haiku`, named `scout-<n>` for the
question number, and read each answer as "Every dispatch is named" above
says. The reading stays out of your own context. `band-rubric.md` says why
Haiku runs only this agent.

On the investigation path, read `investigation-path.md` now and run its phases.
It sends you back to "Write the spec", or it ends the run itself.

## Write the spec

**Every change goal gets a spec**, however small the change is. No size and
no band skips this section.

`spec.md` is done when it carries the requirements, an acceptance criterion per
requirement that a command or a checklist can fail, the global constraints in
full (version floors, dependency limits, naming rules, platform requirements),
and the non-goals.

State requirements, never implementations. A constraint points at a file; it
never enumerates the file's contents, because a closed list is one missed item
from a wrong plan (design §15.50).

**No review reads the spec alone.** The plan review checks the charter
coverage and the acceptance criteria against the plans (`plan-review.md`).

**Your output is the run's most expensive.** So outline the spec yourself, have
a `general-purpose` subagent at `sonnet`, named `spec-writer-r<n>` for the
draft's round, write the prose, and revise what it returns. The spec is
yours.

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
is final, and it alone decides whether the finding takes action:

| Your label | The action |
|---|---|
| `blocking` | a fix: on a plan review finding, `plan-review.md`'s "Adjudicate the findings" says which. After the hand-over, a patch-round package |
| `suggestion`, `nit` | on a plan review finding, `plan-review.md`'s "Adjudicate the findings" says what the IC does. Any finding after the hand-over: decline it, or accept it as one patch-round package. You edit the target repo only at "Integrate" ("Choose the shape"), so no inline edit is possible there |
| `don't post`, `not real` | the ledger only: `decisions.md` for the plan review, the reply file after the hand-over |
| `unsure` | no question to the principal. Decide it on your recommendation, and give it one of the labels above. Before the hand-over, list it under the PR body's `## Choices to check` (`autonomy-contract.md`'s "The preference sweep"). After the hand-over, name it and your choice in your next message to the principal |

The label decides whether a finding takes action, as a package. It never
removes the reply that an item from the PR or CI gets by
`crew:delivered-window`'s "Send the reply file", unless the principal marked
the item `no reply`.

When your label differs from the reviewer's, the ledger names both. Each
ledger line names the label. After the hand-over, the label decides only
whether a finding takes action, and `crew:delivered-window`'s
`references/ledger.md` dispositions then decide what it becomes. A review run
(`run.kind: review`) uses `github-review.md`'s label rule instead.

## Sweep for preference questions

Before you split, take every question in `charter.md` and `spec.md` that
the repo cannot answer. Decide each one on your recommendation, with one
entry each, and ask none of them. `autonomy-contract.md`'s "The preference
sweep" owns the rule and the launch checks that run here. Then write the
sweep's own entry with one complete call:

```
crew-record.py <record-dir> decision preference "Preference sweep: what does the principal want that the repo cannot say?" --answer "<the title of each question you decided, or none>" --citation "<the files the sweep read>" --confidence high
```

`autonomy-contract.md`'s "The preference sweep" owns what the entry holds.

## Choose the shape

| The work is | You |
|---|---|
| One package, short enough to run unattended | Read `references/simple-path.md`. It owns the rest of the run. |
| More than one package, or work long enough to need steering | Read `references/full-path.md`. It owns the rest of the run. |

A one-line change is one package on the simple path, dispatched like any
other. You edit a file in the target repo at "Integrate", where the shared
files live, and at the fix-round breaker your path file names (design §9.3, §10). Nowhere else.
