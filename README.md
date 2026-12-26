# crew

A Claude Code plugin that takes your goals to PRs ready for review. It makes
each choice that you can change later, and lists those choices in the PR for
you to check. It asks you only when it cannot go on, or to approve a design.
Then it watches the PR and CI, fixes what lands, and pushes and replies on the
PR.

You hand a goal to a project lead. It reads its repo, writes the spec, splits
the work into one PR or more, picks a model for each piece, dispatches implementers, checks each
piece itself, integrates the work and hands over each PR ready for review. Merge
it when you are ready, or tell crew to merge it. The project lead ends at the
hand-over. A watcher with no model then watches the PR, CI and the deploy
until the work ships. When something lands that needs a model, the watcher
opens a small window session in a new tab. That session reads the run's
record, handles what landed, and closes. You can ask about the change before
the merge, or ask for a change to the PR after. The work ships when its
deploy succeeds, or soon after the merge when the repo has no deploy. It assesses each comment and failed
check that lands, and fixes what it accepts on the branch at once. It tells
you what it fixed or declined and why. It pushes and replies on the PR with
no go-ahead from you, unless you turn on the go-ahead gate.

Three entry points:

| Command | Use it for |
|---|---|
| `/crew:project-lead` | One goal, run in the session you are in. It writes a spec for every change, makes each choice it can, and lists those choices in the PR body. |
| `/crew:review` | One colleague's PR. It reviews the PR as a skeptical staff reviewer, posts the review on GitHub, and stays with the PR to the merge. |
| `/crew:orchestrator` | Many goals at once. It splits the work, starts one project lead per item in its own terminal tab, answers their questions, and merges their PRs in order. |

Crew is experimental. It has taken real goals to PRs, and the plugin
changes often. `/crew:review` has run once, and `/crew:orchestrator` has run
only to build itself.

## Install

```
/plugin marketplace add jerridan/crew
/plugin install crew@crew
```

## Run one goal in your session

Start Claude Code in a clone of the target repo, or in a worktree of one:

```
CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 claude --model opus --effort high --permission-mode auto
```

Add `--teammate-mode tmux` from inside tmux to give every agent the project
lead dispatches its own pane:

```
CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 claude --model opus --effort high --permission-mode auto --teammate-mode tmux
```

To run every agent as a background subagent instead, start without the
variable. If your settings set the variable, turn it off for this session:

```
claude --model opus --effort high --permission-mode auto --settings '{"env":{"CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS":"0"}}'
```

Then hand over the goal:

```
/crew:project-lead add a --json flag to the export command
```

The argument is one of four:

| Argument | What happens |
|---|---|
| A goal | The project lead writes a charter with one acceptance criterion it can test, then runs. The goal becomes one PR. A goal with parts that each work alone, or with a risky part, becomes one PR per part: parallel PRs from the default branch, or a stack of PRs with `gh stack`. |
| A symptom, such as `the export drops the last row` | The investigation path: reproduce it, find the cause, then fix it or report the diagnosis. |
| A path to a charter file | That file is the charter, unchanged. |
| `--resume <goal-slug>` | Reopens a killed run from its record and continues. The slug is the record directory's name. |

For two goals in one clone, tell the second run that the clone is taken:

```
/crew:project-lead another crew run holds this checkout. add a --json flag to the export command
```

It then cuts a worktree of its own instead of switching the branch under the
first run.

One reviewer reads the implementers' plans before any code is written. It
runs through the Codex CLI with `gpt-6.2-sol` unless you name another. Name
it with the goal, as a runner, a model and an optional effort:

```
/crew:project-lead add a --json flag to the export command. Plan reviewer: claude opus
```

The runner is `codex` or `claude`. To name the plan reviewer for every run,
write it in a file:

| File | Applies to |
|---|---|
| `~/.claude/crew/config.md` | every run on this machine |
| `.claude/crew.md` in the repo | every run in that repo |

```
## Plan reviewer
codex gpt-6.2-sol medium
```

Words with the goal win over the repo file, and the repo file wins over the
machine file. When the reviewer you named cannot run, the run stops, tells
you why and waits. Say "try again", name another reviewer for this run, or
say to go on with no plan review. No other reviewer runs in its place.

On `/crew:review`, the skeptical review runs through the Codex CLI with
`gpt-6.1-terra` unless you name another. Name it with the PR, or under
`## Skeptical reviewer` in the same files, in the same form:

```
/crew:review 123 review with claude opus
```

```
## Skeptical reviewer
claude opus high
```

The same order of files holds, and the same stop when the reviewer you named
cannot run: say "try again", name another reviewer for this run, or say to go
on with no review of that round.

Give a project lead a goal that needs a spec, a design choice or a
judgment, or a symptom whose cause you do not know. It writes a spec for
every change, however small. For a small change whose ticket states the
whole outcome, use a one-off session or a background subagent, or let the
orchestrator give it to a subagent.

When your goal adds a new feature to a user interface, the project lead has a
designer make a design before the spec. It sends you the link and waits for
your approval before anything is built. Approve the design, or say what to
change; a new design asks again. When the designer fails two times, the project
lead asks you to try again or to go on with no design. Under an orchestrator,
answer by the id of the question. To skip the approval, put `no design
approval` in your goal. A design is a Claude artifact unless you set `Design
sharing` (below). A session without the Artifact tool gives you the path of the
file instead. To have only a design, ask the orchestrator:

```
design a settings page for notifications
```

The project lead picks the path:

| Path | When | What runs |
|---|---|---|
| Simple | One package | Spec, plan review, one implementer on one branch, checked by the project lead. |
| Slices | A goal that deserves more than one PR | Spec, then one slice for each PR: plan review, one implementer and one PR each. Slices that do not depend on each other are parallel PRs. A slice that depends on another is stacked on it with `gh stack`. |
| Investigation | A symptom | Reproduce, gather evidence, diagnose. Then a spec and a fix, or a report with no change. |

The result is a branch named `crew/<goal-slug>/<deliverable-id>` and a
PR from it that is ready for review, so your automated reviewers start at
once. To open it as a draft, say so in the goal. The run restores your checkout to the branch it started on, starts the
watcher, and ends its turn. The project lead prints a command for you to
send words to the run after that, such as a question or a change to the same
PR:

```
! python3 <plugin-dir>/skills/delivered-window/scripts/window-watch.py say <record-dir> --from person "<your words>"
```

The watcher opens a window session for your words. You do not paste review
findings: a window session finds each review, comment and failed CI check on
the PR itself. It verifies
each one, and fixes what it accepts on the branch. Then it tells you what it
fixed or declined, and why. It pushes, and replies to each one on the PR,
with no go-ahead from you. You can still send findings from anywhere
else, and they get the same treatment.
When the PR conflicts with its base, a window session rebases it and tells
you in one line. When a push dismisses a person's approval, a window session
asks that reviewer to approve again, in a PR comment and a new review
request. To ask somewhere else, such as a review thread, add a `Review
request` section to your standing instructions.
After a merge, crew watches GitHub for the deploy of the merge commit. When
that deploy succeeds, the run closes with no word from you. The watcher
closes it and opens no window session, unless something else landed at the
same time. With no deploy
configured and no GitHub deployment, a repo with no deploy or release workflow
closes 2 minutes after the merge, unless the merged PR added or renamed a
workflow file. One with such a workflow but no run closes 10 minutes after the
merge. `Deploy: none` closes at the merge. If the deploy fails or
does not finish in time,
crew tells you, and the run stays open until you say the work shipped. With
`Deploy: manual`, the run also waits for your word. You can close the project
lead's tab at any time after the hand-over: the watcher goes on. After a
restart of the machine, `/crew:project-lead --resume <goal-slug>` starts the
watcher again.

To make the run wait for your go-ahead before it pushes or replies on the
PR, say so in the goal, or put this line in your charter file:

```
Gate: on
```

Or add a `Go-ahead` section with the value `on` to your standing
instructions, for every run in a repo. With the gate on, a window session
waits for your go-ahead when another person commented or when you sent the
finding. A comment from a bot, a failed check and a comment from your own
GitHub account take no go-ahead. A charter line `Gate: off` keeps the gate
off, as with no line. Set `Go-ahead: on` in a repo where people outside your
team can comment on a PR.

A question comes to you in the same session only in these cases: no testable
acceptance criterion can be written, an action would go outside the
deliverable branch, a launch check fails, the go-ahead gate is on and a round needs your go-ahead, the plan review
cannot run, or the PR conflicts with its base and crew cannot keep both sides. Crew decides every other question itself. A question about what
you want gets crew's recommendation, and the PR body lists it under
`Choices to check`, with the reason. Change any of them before the merge.
Before the hand-over, answer in the session and the run continues. After it, a window
session asks in its tab, prints the `say` command, and closes. Answer with
that command, and the watcher opens the next window session.

### Review a colleague's PR

Start Claude Code in a checkout of the PR's repo, with `gh` signed in as you.
Then give the PR's URL:

```
/crew:review https://github.com/<owner>/<repo>/pull/<n>
```

Or give its number, with plain words to ask for more:

```
/crew:review 123 fix the blockers yourself
```

The PR must be open. "Fix the blockers yourself" lets crew push fixes to the
PR's branch, and it does not work on a PR from a fork.

With "fix the blockers yourself", two more phrases set how crew works. The
first sets how many fix rounds crew runs before it stops and lists what is
left. The default is 3. The second skips the review of crew's own push when
that push changes only prose files, or fewer than 20 lines:

```
/crew:review 123 fix the blockers yourself, 2 fix rounds
/crew:review 123 fix the blockers yourself, skip the re-review when prose-only or under 20 lines
```

In a review run, crew waits for your go-ahead before it posts a review with a
finding. It shows you the draft first. You can change any finding or the
text, or mark a finding "no reply". A review with no findings posts with no
wait. A later review that raises nothing new posts with no wait. A later
review with a new finding waits for you again.

Crew reviews in a worktree it cuts under `.claude/worktrees/` in your
checkout. Add that folder to the repo's `.gitignore`. Crew tells you once when
the repo does not ignore it.

A review run runs no setup command, no test and no gate, and it reads none of
the PR's checks. It raises no finding about lint, format, types or a failing
test, because CI reports those to the author. The same holds for a fork.

In a review run, the go-ahead gate is on by default, because crew posts on
another person's PR. For replies and pushes, crew waits when another person
commented. A comment from a bot and a comment
from your own GitHub account take no go-ahead. A failed check opens nothing in
a review run, and a PR that leaves the merge queue is a notice. To turn every
wait off, say `post without asking` with the command.

Crew gives each finding one label:

| Label | What it means | What crew posts |
|---|---|---|
| `blocking` | Merging as it is harms a user, a customer or the business. | A comment, and a review that requests changes. With "fix the blockers yourself", crew fixes it first. |
| `suggestion` | Real and worth a comment. The author decides. | A comment. |
| `nit` | Correct but minor. | A comment, only when a one-line suggestion fixes it. |
| `unsure` | The repo cannot settle it. | A question. The review stays a comment. |

A finding that is true but not worth the author's time, or not real, does not
post. A defect that the PR did not add stays out of the review. Crew lists it
for you as a possible new goal. On your own PR, the review posts as a
comment.

A new review that approves or comments clears an earlier "changes
requested" that crew posted.

Crew reviews each new push on the PR the same way. It leaves the merge to the
PR's author. With "fix the blockers yourself", it approves only after its
fixes are pushed, and it merges when you tell it to. The run ends when the PR
merges or closes. When the PR leaves the merge queue without a merge, crew
tells you, with the reason.
To use another reviewer, say so in plain words, as for a goal:
`use Codex for the review`.

### Run many goals with an orchestrator

Start Claude Code in iTerm2, in tmux or in Herdr, in a checkout of a repo it trusts.
Give the session a name of lowercase letters, digits and dashes:

```
claude --name my-orchestrator
```

Then hand over the work:

```
/crew:orchestrator run these tickets: #41, #42, #45
```

You can hand over one thing, a group of tickets, a milestone or project, or
one large ticket that it splits. Hand over more at any time in the same
session.

The orchestrator splits the work with no approval step, and creates the
sub-tickets where your tickets live. It starts one project lead per item, in
its own tab and worktree. At most three work at one time. Each project lead
sends its questions and reports to the orchestrator, not to you.

In iTerm2, the orchestrator waits up to 60 seconds for `claude` to start in
each new tab. To wait longer, set `CREW_LAUNCHER_START_WAIT` to a number of
seconds before you start the orchestrator session:

```
CREW_LAUNCHER_START_WAIT=90 claude --name my-orchestrator
```

An item whose ticket states the whole outcome, with no design choice, and
leaves no choice of preference open that the PR would have to list, goes to a
subagent of the orchestrator instead. Examples are
a move of tickets to a GitHub project, or a new flag that the ticket
specifies whole. The size of the change does not decide it. The item gets
no tab and no project lead, and the board marks its row `subagent`. An item
that adds a new feature to a user interface goes to a project lead, unless you
say to skip the design. To choose for an item yourself, say so. A word to use a
subagent does not skip the design:

```
use a subagent for #42
```

```
use a project lead for #45
```

What needs you goes into an inbox, and each entry has an id. Answer by id:

```
q5: yes, include the archived rows
```

The orchestrator merges each PR when its checks pass, each review finding has
a fix or a reply, and the approval the repo requires is present. It merges
related PRs one at a time, in order. Before a project lead starts in a new
repo, it asks you one time where your checkout of that repo is.

To change the number that work at one time, say so:

```
run five at a time
```

When an item ships, the orchestrator ends its project lead, closes its tab,
removes its worktree and deletes its branches. A worktree with changed or
untracked files, or with an app or an editor open in it, stays. A branch
whose changes are all on the default branch is deleted, also after a rebase
merge. A branch stays when it has a change that the remote does not hold, or
when another worktree has it checked out. The orchestrator tells you of each
one in the inbox, and names the commits that the remote does not hold. To end the whole run, say so:

```
close the run
```

To rename the orchestrator session, rename it, then tell the orchestrator the
new name:

```
/rename my-new-name
```

```
I renamed this session to my-new-name
```

The orchestrator tells each project lead that is running. The record keeps
the name that you gave at the start.

After a restart of the machine, or when the session closed, start a session
under any name and resume the record by its first name:

```
claude --name any-name
```

```
/crew:orchestrator resume orchestrator my-orchestrator
```

The orchestrator reads its record, joins the project leads that still run,
and starts the others again in their worktrees, where they stopped.

### See an orchestrator's board

The board opens in a pane when an orchestrator starts or resumes a run. You
do nothing. To open it again, or to close it, ask the orchestrator in your own
words. You can also type this in the orchestrator's session:

```
/orch-board <orchestrator name>
```

With no name, the pane uses `$CREW_ORCH`. The pane shows the plan usage, what
needs you, each group of items and the single items. It reads the board again
every 5 seconds, and a new item for you shows a toast. Type a row's number
and press Enter to bring that implementer's tab to the front.

Long text wraps in the pane, and you can read all of it. When the board is
longer than the pane, a dim line at the top or bottom of the pane tells you
how many lines are out of view. Type one of these words in the `Row` input and
press Enter:

| Word | What it does |
|---|---|
| `u` | Go up one page |
| `d` | Go down one page |
| `t` | Go to the top |
| `b` | Go to the bottom |

The mouse wheel also scrolls the pane in terminals that pass it on.

## What a run needs

| Requirement | How | Which runs |
|---|---|---|
| Permissions that never stop for a human | `--permission-mode auto`, or your own allow rules | every run |
| Agent teams | `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`, and an interactive session | required for a pane per dispatched agent; optional otherwise |
| Python 3.9 or newer | `python3 --version`. Every script of crew runs on the `python3` that macOS ships | every run |
| A remote to push to | The clone has an `origin` | every run |
| The GitHub CLI, signed in | `gh auth status` passes | every run that opens a PR |
| `gh stack`, the `github/gh-stack` extension of the GitHub CLI | `gh extension install github/gh-stack`, then `gh stack --version` passes | a goal whose split stacks one PR on another |
| A checkout of the PR's repo, with `gh` signed in as you | Start `/crew:review` inside the checkout | every `/crew:review` run |
| iTerm2, tmux or Herdr, for `/crew:orchestrator` | iTerm2 3.7.5 or newer with its Python API turned on, and `uv` installed, for tab groups. Or start the session inside tmux. Or start it in Herdr, or in a herdr-core terminal, with `hc` installed. Add `herdr-app` to name a tab group and to focus a tab | every `/crew:orchestrator` run |
| `CREW_LAUNCHER_START_WAIT`, to change the wait for a new tab | The seconds that `/crew:orchestrator` waits for `claude` to start in a new iTerm2 tab, such as `90` or `2.5`. The default is 60. tmux and Herdr ignore it | optional, every `/crew:orchestrator` run in iTerm2 |
| A record root of its own for one item, to keep a test run out of your real records | `--record-root <path>` on the `launch` command that the orchestrator runs for the item. The session that starts writes its record under that path, and each restart of the item gives it the same path | optional, every `/crew:orchestrator` item |
| tmux, for a pane per dispatched agent | `--teammate-mode tmux` from inside tmux; without a split-pane display mode (tmux or iTerm2) every dispatched agent runs in the sidebar | optional, every path |
| The plan reviewer's CLI, signed in | the Codex CLI by default, or `claude` when you name it. Without it, the plan review cannot run: the run stops, tells you why and waits for your word | optional, every goal run |
| The skeptical reviewer's CLI, signed in | the Codex CLI by default, or `claude` when you name it. Without it, the review cannot run: the run stops, tells you why and waits for your word | optional, every `/crew:review` run |
| Standing instructions | `.claude/crew.md` in the repo, or `~/.claude/crew/config.md` for every repo on this machine | optional, every run |

Crew never widens your permissions itself. Without the teams variable, every
path still works: every agent runs as a background subagent. You keep the
per-package model, the isolated context and the messages between agents. You
lose the panes and the shared task list.

Crew reads both standing-instruction files whole at launch, and gives their
text to every agent it dispatches. Each file holds optional sections, each
under a `##` heading with one of these names:

| Section | What to write |
|---|---|
| `Gates` | the exact commands CI runs: tests, types, lint and build. Only a goal run reads this section |
| `Auto-review` | the GitHub login of the repo's review bot, such as `claude[bot]`. A review run checks that bot's blocking findings too |
| `Review bot findings` | how to judge the findings of your CI review bot, such as `fix a real bug with the smallest fix, and decline the rest with a reason`. A goal run follows it. An orchestrator reads each declined blocking finding before it merges |
| `Hook workarounds` | what to do when a git hook stops a push or a merge |
| `Ticket defaults` | where a new ticket goes, such as its team |
| `PR readiness` | `ready` or `draft` |
| `Done` | `merged` or `rolled out`. In a review run, `rolled out` makes crew wait for the deploy of the merge, or for your word under `Deploy: manual`, not for the merge alone |
| `Branch names` | your rule for a branch name |
| `Design sharing` | how to share a design, in plain words, in place of a Claude artifact. See the example below |
| `Go-ahead` | `on` or `off`: whether crew waits for you before it pushes and replies on the PR. A goal run's default is `off`, and a review run's is `on` |
| `Plan review` | `on` or `off`: whether a reviewer reads the implementers' plans before any code is written. The default is `on` |
| `Plan reviewer` | the plan reviewer: `codex` or `claude`, a model and an optional effort, such as `codex gpt-6.2-sol medium`, the default |
| `Skeptical reviewer` | the reviewer of `/crew:review`'s skeptical review, in the same form as `Plan reviewer`. The default is `codex gpt-6.1-terra medium` |
| `Review request` | your own steps to ask a reviewer to approve again after a push dismissed the approval, in plain words, such as "post in the PR's review thread and mention the reviewer". The default is a PR comment and a new review request |
| `Merge` | your own merge steps for an orchestrator, in plain words, such as "post the PR link in the review channel and wait for an approval, then use the merge queue". In the machine file, put the steps of one repo under a `### owner/name` heading |
| `Concurrency` | how many project leads work at one time under an orchestrator. A project lead that waits for a reviewer does not count. Only the machine file sets it |
| `Implementer model` | the model of each project lead that an orchestrator starts, such as `sonnet`. Only the machine file sets it |
| `Launch base` | what a session that an orchestrator starts runs without, and the extras that give some of it back. Add a `## Launch base` section and one line per entry. `skills/orchestrator/references/launcher.md` holds a recommended section to copy and the form of a line, and `skills/orchestrator/SKILL.md` says when an orchestrator adds an extra. The repo file's section wins over the machine file's |
| `Codex price` | the list price of Codex in US dollars per million tokens, such as `2.50`. Crew reports the Codex cost of a run apart from the Claude cost. With no price, it reports the tokens only. Only the machine file sets it |
| `Deploy` | how crew sees that a merge is live: `environment: <name>`, `workflow: <name>`, `none` (the repo has no deploy, so the run closes at the merge) or `manual` (the repo deploys where GitHub cannot see, so crew waits for your word), and an optional `timeout: <minutes>` (default 180). With no section, crew looks for a successful production deployment, or a deploy or release workflow run, on GitHub. A repo with neither and no deploy or release workflow closes 2 minutes after the merge, unless the merged PR added or renamed a workflow file. A repo with such a workflow or such a file and no run closes 10 minutes after the merge |

```
## Gates
yarn test
yarn check-types-strict
```

To share designs another way, add a section like this. When the way cannot
run, crew says so and gives you the path of the HTML file:

```
## Design sharing
Copy the HTML file with `scp` to `me@files.internal:/srv/designs/`, and give
the link `https://files.internal/designs/<file name>`. Name the file for the goal.
```

Auto mode can deny the upload of a design. Crew then gives you the path of the
HTML file. To permit the upload, add these allow rules to your own Claude Code
settings, such as `~/.claude/settings.json`:

```json
{
  "permissions": {
    "allow": ["Artifact", "mcp__claude-artifacts__publish_files"]
  }
}
```

These rules apply to every Claude Code session that reads those settings. Each
such session can then upload any page with no check, not only a design of crew.

## How it works

```
   one goal
      │
      ▼
   ┌───────────────────────────────────────────────┐
   │ PLAN PHASE     scout, spec, split into PRs    │
   └───────────────────────────────────────────────┘
      │
      │   one PR by default; else one PR per slice,
      │   parallel, or stacked with gh stack
      │
      ├─────────────────────────┐
      ▼                         ▼
   ┌─────────────────────┐   ┌─────────────────────┐
   │ SLICE               │   │ SLICE               │
   │ IC writes its plan  │   │ IC writes its plan  │
   │ PLAN REVIEW         │   │ PLAN REVIEW         │
   │ IC builds           │   │ IC builds           │
   │ PROJECT LEAD tests, │   │ PROJECT LEAD tests, │
   │ reads the diff      │   │ reads the diff      │
   └─────────────────────┘   └─────────────────────┘
      │                         │
      │   a failure goes back to the IC,
      │   up to two fix rounds
      ▼                         ▼
   one PR, ready for review   one PR, ready for review
      │                         │
      ▼                         ▼
   you merge, or tell the run to, and say when it shipped
```

One PR is the default. The project lead splits a goal only when a part
delivers behaviour that works and that a test can check alone, or when a part
is risky, such as a migration or a change to a shared interface. The size of
the change never decides it. Each part, a slice, is one package, one
implementer, one branch and one PR. A slice that depends on no other starts
from the default branch. A slice that depends on another is stacked on it
with `gh stack`, and its PR has the PR below as its base. With no
orchestrator, the project lead runs the slices one after another in its
session. With an orchestrator, each slice gets a session of its own.

Each package states its own acceptance criterion, its file set and a model
band. The slice above a stack also states the exact interface it takes from
the slice below.

Before any code is written, the IC writes the plan of its package and stops.
One reviewer reads the plan as a skeptical staff engineer, with the list of
slices beside it. It is the only review before code. It checks first that the
plan takes the right approach, lands on a sound architecture and, for a bug,
fixes the cause. Then it checks the design, the charter's requirements and
the slices. The project lead labels each finding, and sends the IC the ones
it accepts. A blocking finding makes the IC revise its plan before it starts.
A refactor that must come first becomes a slice of its own, below. A plan
that the reviewer stopped on, or that was missing, gets one more review
before its code starts. When the reviewer cannot run, the run waits for your
word. To turn the plan review off for one run, say:

```
Plan review: off
```

The project lead checks every package itself. It runs the acceptance test and
the suite, and a failure sends the package back, up to two times. When your CI
runs the suite on a pull request, the project lead runs only the tests of the
changed code, and CI runs the suite. For a full run on your machine, ask for a
local run of the suite. Then the project lead
hands over the PR, and crew runs no review of its own on it. Your repo's own
review reads the PR. What your reviewers and CI post on the PR, and anything
you send yourself, goes on the same PR as a patch round. A window session
patches the branch at once, and each finding gets a reply that says what
changed or why the run disagreed. It pushes and replies with no go-ahead from
you, unless the go-ahead gate is on. When a push changes a PR with a stacked
PR above it, the window session of the PR above rebases that PR with `gh
stack` and pushes it. A stack merges through `gh stack merge`. An
orchestrator merges a ready lower PR of a stack with every PR below it, and
the PRs above stay open. A stack that the split marks to land together merges
whole, from its top PR. With no orchestrator, a stack merges whole, from its
top PR.

A question with no precedent that is hard to reverse goes to a council. The project lead states its own answer, one advocate argues against it, and the project lead rebuts the case or changes its answer. It decides, and lists the choice in the PR body. A question about what you want is never debated: the project lead decides it on its recommendation, and lists it in the PR body too.

The PR is the end of the work. Crew merges only when you tell it to. The
watcher and its window sessions stay until the work shipped.

A review run takes these steps:

| Step | What happens |
|---|---|
| Take the PR | Reads the PR, refuses one that is not open, and opens the record. |
| Review | A separate session reads the diff against the PR's description and the repo. |
| Adjudicate | Crew checks each finding and gives it a label, and drops findings that do not post and defects that were already there. |
| Report and wait | Crew sends you the draft and waits for your go-ahead. |
| Post | Crew posts the review on the PR, with one inline comment per finding. |
| Watch | Crew watches the PR for a new push and for the merge. |
| Later rounds | Each new push is reviewed again. A finding whose code is gone is marked resolved. A review that raises nothing new posts with no wait. |
| The assist path | With "fix the blockers yourself", crew fixes the `blocking` findings and pushes them to the PR's branch, after your go-ahead. It approves only after the fix. |
| The end | The run closes when the PR merges. A PR that is closed without a merge also ends the run. A PR that leaves the merge queue is reported, with the reason. |

## Models

A package is `standard` or `deep`. `standard` runs on `sonnet` and is the
default; `deep` runs on `opus`. A package keeps its band. The band picks the
model and nothing else: every package takes the same steps.

| Agent | Model | Reasoning effort |
|---|---|---|
| Project lead | your session's: use `opus` | your session's: use `high` |
| Plan phase | the project lead's, which the plan phase takes at its start | your session's |
| Orchestrator | your session's | your session's |
| Project lead that an orchestrator starts | opus, unless you name another model or set `Implementer model` | your default |
| Subagent that an orchestrator dispatches for an item | sonnet, unless you name another model | your default |
| IC, Instruction IC | the package's band: sonnet or opus | your session's |
| Scout | haiku | your session's |
| Council advocate | sonnet, or opus for a deep decision | high |
| Designer | opus | medium |
| Plan review | `gpt-6.2-sol`, through the Codex CLI, unless `Plan reviewer` names another | medium |
| Skeptical review, in `/crew:review` | `gpt-6.1-terra`, through the Codex CLI, unless `Skeptical reviewer` names another | medium |

The project lead, the plan phase, the ICs and the scouts take your session's effort, so set
it before the run starts.

## The record

Every run writes one directory outside your repo. Read it to audit a run, and
to see every judgment call with its citation.

```
~/.claude/crew/<goal-slug>/
├── charter.md      the goal and its acceptance criterion
├── scout.md        the scouts' answers, and the commands that run the tests
├── spec.md         the spec
├── design/         the design of a UI feature: the HTML page and its notes
├── split.md        the slices, their packages and bands
├── state.json      package states, the log of steps that ran, spend, escalations
├── decisions.md    every judgment call, with its citation
├── handover.md     what a window session must know that no other file holds
├── closing-report.md  the closing report, when an orchestrator started the run
├── window/         the watcher's log, its queue of events and its inbox
├── reports/        one report per package
├── plans/          one plan per package
├── reviews/        every reviewer output, and the reply to each
└── diffs/          one diff per deliverable
```

A review run's directory is `pr-<owner>-<repo>-<n>-<hex>/`. Its drafts are
`reviews/github-r<n>.md`, one per round.

A goal split into several PRs also writes one directory per PR beside it,
`<goal-slug>-<slice>/`, with the same files for that PR alone.

An orchestrator keeps its own record under the same root, in
`orchestrators/<name>/`: its items, its groups and their merge order, the
questions and notices for you, its plan and what it told each project lead.
Under `design/<item>/` it holds the design of each design request.

Set `CREW_RECORD_ROOT` to move the root.

To see what runs cost, from a checkout of this repo:

```
python3 skills/project-lead/scripts/crew-stats.py
```

It prints cost per band, fix rounds, councils, reviews, the interrupted runs in two groups (before the hand-over and after it) with the count, the count of runs with no measured cost, and the cost of each and a count of the stage each one reached, the red commit checks that ran and the ones that passed where they should have failed (the test proved nothing), the
plan reviews run, blocked and skipped by you, their findings by tag, the review catch rate and the finding labels the reviewers proposed for each
review kind, over every record. It also prints the cost of each role, the project lead first, the Codex cost,
the path each run took, and two counts per PR after the hand-over: the review comments by a person and the
commits pushed after the PR went ready. A session that several runs share counts one time in each total. A last table, "Feature use", counts how much each feature was used: goal runs, review runs, plan reviews that ran, councils, window sessions, parks, subagent items and orchestrator records.

## Roles

| Role | What it does |
|---|---|
| Project lead | Runs one goal in your session: starts the plan phase, then dispatches workers from the record, integrates, opens the PR and hands over to the watcher. |
| Plan phase | Scouts the repo, writes the spec, decides the questions about what you want and splits the work, then exits. The project lead goes on from the record. |
| Window session | Starts from the run's record when the watcher sees an event that needs a model: a review, a comment, a failed check, the merge, the deploy or your words. It fixes what lands, pushes and replies on the PR, answers your questions, writes the record and closes. With the go-ahead gate on, it waits for your go-ahead before it answers another person's comment or a finding you sent. |
| Orchestrator | Runs many goals from one session: splits the work, starts a project lead per item in its own tab, or a subagent for an item whose ticket states the whole outcome or a design request, answers their questions, keeps an inbox of what needs you, and merges in order. |
| IC | Implements one package of code, on the branch of its slice, test-first. |
| Instruction IC | Implements one package of prose, such as a `CLAUDE.md`, a rule file, a `SKILL.md` or an agent definition, where a checklist decides done. |
| Plan review | Reads the implementer's plan before any code is written, with the list of slices: the approach first, then the design, the charter's requirements and the slices. |
| Skeptical review | In `/crew:review`, reviews a colleague's PR on every new push. |
| Designer | Makes the design of a new UI feature as an HTML page, shares it, and writes down the components and states an implementer must follow. It writes no code in your repo. |
| Scout | Answers one lookup for the project lead, then exits. |
| Advocate | Argues against the project lead's answer in a council. |

## Help and contributing

Open an issue on this repo for a bug or a question. To learn how crew works
and why, read [`docs/design.md`](docs/design.md). It is the spec, and it
records what every run so far found.

Claude Code can keep a crew install record for a directory that you deleted.
To remove those records, run this from a checkout of this repo. Before you run
it, mount each drive that holds a checkout, or the command removes the records
of that drive.

```
python3 skills/orchestrator/scripts/prune-installs.py
```

It keeps your user-scope install, the records of directories that exist, and
the records of other plugins.

## Credit

Crew's process is adapted from the `superpowers` plugin: spec, plan, critique,
test-driven implementation, review, integrate. Several of its checklists are
copied word for word so they stay easy to re-sync. Crew never invokes a
superpowers skill: each one stops for a human, and removing that stop is the
point of crew.

The designer is adapted from Anthropic's `frontend-design` skill, version
1.1.1, under the Apache License 2.0
([LICENSE-frontend-design.txt](LICENSE-frontend-design.txt)). Crew changed the
text.

## License

MIT. See [LICENSE](LICENSE).
