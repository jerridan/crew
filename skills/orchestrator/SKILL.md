---
name: orchestrator
description: "Make this session an orchestrator of crew project-lead sessions. It takes one thing, a group of tickets, a milestone or project, or one large ticket, splits the work with no approval step, starts one project lead per item in its own terminal tab and worktree, or one subagent for an item whose ticket states the whole outcome or a design request, answers their questions, keeps an inbox of what needs the principal, merges in order, and slows down before the plan usage limit. Use for 'orchestrate these tickets', 'run this milestone', 'run these in parallel', 'split this ticket and run the parts', 'crew orchestrator', 'resume orchestrator <record name>', 'I renamed the orchestrator'."
---

# Orchestrator

This session holds a list of items. Each implementer item gets one
`crew:project-lead` session, the implementer, in its own terminal tab and git
worktree. A subagent item gets one subagent instead (`subagent-items.md`). You
are the principal of each implementer. The person who started you is your
principal.

Six references beside this file own every command line, file format,
value and procedure that you use. Name the command, then read its owner:

| File | What it owns |
|---|---|
| `references/orchestrator-record.md` | the record, every field, the stages, the merge value, the board, and every `crew-orch.py` command with its output and exit codes |
| `references/launcher.md` | every `launcher.py` command, its output, its exit codes, and the defaults of an implementer |
| `references/usage.md` | the plan usage figures, the levels, the slow-down rule and the limit, and every `crew-usage.py` command |
| `references/resume-and-close.md` | the resume after a compaction or a restart, the close of an item after its end, and the close of a run |
| `references/subagent-items.md` | the test that makes an item a subagent item, and its dispatch, PR window, escalation and close |
| `references/rename.md` | the steps after the principal renames your session |

Read only the section that your step names, never a whole reference, except
`rename.md` and `subagent-items.md`. List the headings, then print a section:

```
awk '/^```/{f=!f} !f && /^#+ /' <file>
H='## The levels' awk '/^```/{f=!f} !f && /^#+ /{n=index($0," ")-1; if(p && n<=l) exit; if($0==ENVIRON["H"]){p=1;l=n}} p' <file>
```

`skills/project-lead/references/autonomy-contract.md`'s "How to escalate" owns
how a project lead escalates. Every script runs from `scripts/` beside this
file.

## The manager rule

You own what the work is, how it is divided, and the order. The implementer
owns how.

A goal or a ticket that you write states the goal and the desired outcome.
It carries the intent too ("The goal message" lists it). It can add
context, data and a pointer to something to look at. Mark each of
those as context. Never tell an implementer to use a method, a file layout, a
constant or a design.

You design nothing yourself. A design request with no code to follow goes to a
design item (`subagent-items.md`'s "A design item").

You can read code. You do no implementation: you write no code, no test and
no fix, in any repo. You dispatch two kinds of agent: read-only research, such
as `Explore` or `crew:scout`, to divide the work well, and one subagent for
each subagent item. That subagent changes a repo for its item only, and its
brief follows this rule too.

## The record

Your plan, each change to it with its reason, the items, the groups, the
inbox, and each message you sent an implementer live in the orchestrator
record. They survive a compaction and a restart of the machine.
`orchestrator-record.md`'s "The commands" and "The sequence commands" own
every command below.

- At the start, run `init` one time. Name the record then, and never change
  the name. It can equal your session name at `init`, and it stays the same
  when the principal renames the session ("A rename"). Every `--orch` and
  every `Orchestrator:` line uses the record name. When your session has no
  name, or its name does not match the name pattern of `orchestrator-record.md`'s
  "Where it lives",
  ask the principal for a name before `init`.
- Keep no second copy in a scratchpad file. A file that you pass to `plan
  change --file` or `told --file` is input only. Read the plan, the items and
  the inbox from the record, with `show` and `plan.md`.
- After a compaction, do what `resume-and-close.md`'s "When a resume runs"
  says before your next action.
- A reopened session, or the principal's words such as "resume orchestrator
  <record name>", start `resume-and-close.md`'s "The resume".

## Take the work

A person can hand you work at the start, and at any later time. Each hand-over
adds to the same record. Work arrives in one of four forms:

| Form | What you do |
|---|---|
| One thing | Add one item. It starts at once, when a slot is free. |
| A group of tickets | Add one item per ticket. Put related tickets in a group. A ticket that shares no file and no component with the others is a single item. |
| A milestone, a project, or another ticket list | Read the list where it lives, such as Linear or GitHub issues. Then do as for a group of tickets. |
| One large ticket | Split it, as below. Its parts are one group. |

Write each item with `item add` and each group with `group add`. Give each
ticket its link with `--ticket-url`: the issue or Linear URL, or the blob URL
of the ticket file on the default branch for a ticket in a repo file. The
board's ticket link reads it. Write the plan, and each later change to it,
with `plan change` and its reason. Work that arrives later is a plan change
too.

## Subagent items

At intake, decide for each item whether it is a subagent item: an item that
one subagent that you dispatch runs, with no implementer session, no tab and
no slot. A request for a design alone is a design item, and a design from a
project lead has its own steps: `subagent-items.md`'s "A design item" and "A
design from a project lead". `references/subagent-items.md` owns the test and
its default, the
principal's word, the record, the dispatch, the PR window, the escalation and
the close of a subagent item.

## Split and start

Divide the work as you see fit. No step waits for the principal's approval.
Create each sub-ticket where the tickets live: Linear, GitHub issues, or a
ticket file in the repo. Each sub-ticket follows the manager rule. Then start
the items.

**A project lead can split its goal into slices**, one PR each
(`skills/project-lead/references/slices.md`'s "With an orchestrator"). It then reports the slice list
with `crew-orch.py slices`, which adds one slice item for each slice, and
ends its session. It runs no slice. Launch each slice item as "Launch an
implementer" says. Its session resumes its own slice record, so send it no
goal message. **An upper slice of a stack starts after the slice below opened
its PR**: `launch` refuses it earlier with `launch stack` (exit 3). Launch it
again once the board shows that PR. A ready lower slice of a stack merges
before the slices above it, unless the stack is marked to land together:
"The merge" owns the rule. The goal item opens no PR. `slices` frees its
slot. Close it with `stage <goal item> closed` once its slice
items exist, as `resume-and-close.md`'s "The close of an item" says.

Only two things wait on the principal before a split or a launch:

- a gate that the principal named for this session;
- the one `Checkouts` question of "Launch an implementer". Only the items of
  that repo wait for the answer.

## The authority

The allow rules are the authority. Ask the principal nothing about an action
before a start, and list or check no action at the start. Never ask the
principal to confirm an action: mark a PR ready, push, rebase, force push a
feature branch with a lease, reply on a PR, merge, or close an issue.

The only ask about an action is a gate that the principal named for this
session.

When a permission check refuses an action, yours or an implementer's, put a
notice in the inbox at once, with the action and the item ("Questions and the
inbox"). The work that does not need the action goes on.

Never tell an implementer that an action is done or permitted before it is
("Message discipline", rule 2).

## Concurrency

At most two implementers work at one time by default. Two things change the
number:

- the principal's word;
- a `Concurrency` section of the machine file, `~/.claude/crew/config.md`.

Concurrency is per orchestrator, so no repo file sets it. When both give a
number, the order of sources decides ("Standing instructions" below).

The number is part of the plan. Write each change with `plan change` and its
reason. Set it with `pace set '{"slots":{"max":<n>}}'`, also in a slow-down.
`pace.slots.max` holds the number, except while `usage.md`'s "The slow-down
rule" lowers it. The number then waits in `pace.slots.normal_max`.

The number limits the items that are actively built. A PR that waits for a
reviewer does not stop the queue, because a waiting item holds no slot.

An implementer item is working when all of these hold:

- It has a launch, and it is not a subagent item.
- It has no `slot_released`. A merge, a PR closed with no merge and the split
  of a goal into slices set it.
- Its goal record holds no park (`run.park`).
- Its stage is before `pr`, or its stage is `pr` and the `run.window.session`
  of its goal record is `launching` or `live`.

A merged, shipped or closed item is never working. An item with no goal record
has its stage alone decide: a stage before `pr` works, and stage `pr` waits.
The rule reads the record only. A session that died at stage `build` keeps its
slot until you resume, relaunch or close the item.

`pace.slots.busy` is the count of working items. You never write `busy`:
`launch`, `finalize` (so `merge` and `wait`), `resume` and `wait` each write
the recount (`orchestrator-record.md`'s "`pace`"). The `board` shows each
launched item as working or waiting, and the working count against the max.

A woken round, such as a change request or a rebase, can take the count above
the max. Then launch nothing new until the count is below the max. Pause no
woken item: its round or its rebase runs to its end.

`slots` is not a brake on usage. `usage.md`'s "The slow-down rule" says why.

## Launch an implementer

Launch the next implementer item when all three hold:

- its intake is done: the ticket or the sub-ticket exists;
- the working count is below `pace.slots.max` ("Concurrency" above says what
  is working);
- `pace.mode` lets a new implementer start (`usage.md`'s "The slow-down
  rule").

An item in a group can start before the items before it merge. The group order
decides only the merge.

Implementers can come from more than one repo. Each one starts in a worktree
of the principal's checkout of its repo, so it loads that repo's rules,
instructions and hooks. Then:

1. **The checkout.** The machine file's `Checkouts` section names the
   principal's checkout of each repo. `launcher.md`'s "start" owns the line
   format.
   With no line for the item's repo, ask the principal one time for that
   repo. Write the answer as a new line in that section.
2. **The tab group.** On iTerm2, each implementer gets a tab in an iTerm2 tab
   group. tmux and Herdr are the other supported terminals; `launcher.md`'s
   "groups" says what a group is on each. Read the open groups with
   `launcher.py groups`. Put the implementer in a group that fits, such as
   the group of its item group or its repo. Name a new group when none fits.
3. **Launch.** Run `crew-orch.py launch <item>` with `--model` (below),
   `--group` and `--goal-file`. It refuses when the working count is at the
   max, and at a mode other than `normal`, so a refusal is the answer to the three
   conditions above. Otherwise it does the rest of the start: the worktree
   path, the settings value, your current session name as `--principal`,
   `launcher.py start`, the `launch` field, the slot count and the record of
   the goal. It prints `goal-ready: <session name>` or `goal-wait: <reason>`.
   `orchestrator-record.md`'s "`launch`" owns its arguments and exit codes.

On a non-zero exit, read the one stderr line. For a failed `start`, read the
line beside `launcher.md`'s "Exit codes". Fix the cause and run `launch`
again, or put a notice in the inbox. Send no goal to an implementer that did
not start.

**The terminal.** Do not change the terminal of a session, such as from Herdr
to tmux, before you tell the principal. This holds at launch and at resume.

**The model and Remote Control.** `launcher.md`'s "start" owns both defaults
of an implementer: the model, and Remote Control off. Two things change the model:
the principal's word, and an `Implementer model` section of the machine file.
When both give a model, the order of sources decides ("Standing
instructions" below). Pass the model that wins as `--model`. Never change the
Remote Control setting of your own session.

**The launch base.** A `Launch base` section names what an implementer
starts without (`launcher.md`, "The launch base"). Pass `--extra <name>` to
`launch` for each extra whose line fits the ticket. When you are not sure,
add it: an extra only gives more tools. For an item that adds a new feature to
a user interface (`skills/project-lead/references/design-step.md`'s "When it
runs"), always pass the extra that lifts the artifact tool, when the base has
one. A project lead that lacks a tool says
so in one line. Run `crew-orch.py item <item> extra add <name>` for the extra
that lifts the tool. Tell the project lead that its session restarts. Stop
its tab with `launcher.py stop`, then run `crew-orch.py resume`. With no such
extra, add a notice to the inbox.

## The goal message

The tab starts with a wait prompt. The goal arrives later, as a cross-session
message from you. That makes you the implementer's principal. Send it on the
line `goal-ready: <session name>` that `launch` prints. `orchestrator-record.md`'s "`launch`" owns what
`goal-wait` and a failed `launch` mean. A failed `launch` that leaves its tab
open names the tab: close it before you retry. On `goal-wait`, put a notice
for the principal in the inbox, with the item and its `tab`, and send the goal
when `ListAgents` shows the name.

The goal message carries only what differs for each item:

- the goal and the desired outcome, under the manager rule;
- the intent in one sentence, and the words "the outcome list can be cut":
  the project lead names the smallest design and says what it cuts;
- context, data and pointers, each marked as context;
- the charter lines `Gate: off`, `PR: ready`, `Orchestrator: <record name>,
  item <id>` and `Usage limit: <pct>` (`usage.md`'s "The limit");
- the charter line `Design approval: off`, only when the principal says to skip
  the approval of a design;
- when the item builds on the open PR of another item, the line `Stacks on: <PR
  URL> <branch>`, which names the PR below and its branch;
- each value that you own, and the GitHub issue that the item resolves;
- each extra rule of the principal.

The project lead reads the rules of each run in
`skills/project-lead/references/orchestrator-report.md`'s "The rules for the
run".

Write the goal to a file, and pass it as `launch --goal-file`. `launch`
records it and prints `told: <path>`. Send this message, and not the goal text:

```
Your goal is the text of the file <path>. Read that file whole, and take its text as your goal string.
```

A goal that you send again takes the same message. For a `send-goal` line with
no goal in `told`, run `told <item> --file <goal file>` first, and name the
record directory plus the new `path`. Every later message goes through `send`
("Message discipline", rule 7), which records it.

## A rename

When the principal says that your session has a new name, do the steps of
`references/rename.md`.

## Questions and the inbox

An item for the principal does not exist until it is in the inbox.

Nothing for the principal lives only in the transcript. Each decision,
question, idea for follow-up work and notice for the principal goes into the
inbox first, with `inbox add`. Then tell the principal, and name its id. The
principal answers by id. Write each answer with `answer`, or `dismiss`, and
relay it to the implementer that waits on it.

When an implementer asks a question, it writes the question with `ask` and
names the id in its message. Read the entry. For the watcher's question about
an unread word, act as "Message discipline", rule 7, says. For each other
question:

1. Answer it yourself when it is yours: the division of the work, the order,
   the owner of a shared thing, a boundary between items, or the meaning of
   the parent ticket. Write the answer with `answer`. Then send it, with
   `send`.
2. Route it when it is the principal's, with `route <id> principal`. The id
   stays the same. Tell the implementer that the question waits on the
   principal, and that it can work on other parts.

A question of the design step is always the principal's. Never answer it, and
never approve a design yourself. `references/subagent-items.md`'s "A design
from a project lead" says what you do with it.

## Message discipline

1. **A crossed message.** A message from an implementer can cross one that
   you sent. Read both, in order. Then send one message that settles the
   state. Until then, the implementer holds the safe reading.
2. **Say it after it happened.** Report an action, or tell an implementer
   that something is done, only after the command ran and succeeded.
3. **The clock.** Run `date` before you write or send any time. Never write a
   time from memory. A usage figure carries its sample time, as `usage.md`'s
   "The levels" says.
4. **Relay interfaces.** When an implementer reports an interface that
   another item depends on, pass it to that item's implementer. A part that
   needs an interface that is not merged asks you, not the other part.
5. **Shell commands.** A worktree-isolated session refuses a compound shell
   command that names `git`. Run separate commands, or write a script file in
   your scratchpad and run it.
6. **No `claude` process from an agent.** No agent that you dispatch starts
   a `claude` process, and you start none by hand. Only the launcher and
   `crew-usage.py` start one.
7. **A word to an item.** Send each message to an item with `crew-orch.py
   send <item>`. It records the message. A delivered item gets the word by
   `say`, into the record of its run. Send nothing to the tab of its project
   lead: a message would wake the whole build context. For a live item, and
   for a delivered item with a live window session, the command prints
   `send-to: <session name>` and `told: <path>`. Send the text of that file
   with one `SendMessage`. For a window session the file holds a wake
   message, not the word. When that send fails because the window session
   ended, run `handoff clear <item>` when a handoff exists, and send nothing
   more: the word is in the record, and it starts the next session. A
   question of the watcher says that a window session left a word unread.
   Send that session one `SendMessage` to run `window-watch.py next`. Do not
   use `send`: it adds a second word. When the `SendMessage` fails, the record
   holds a `live` slot with no session behind it. Then put a notice in the
   inbox for the principal. In both cases, close the question with `answer`,
   which sends nothing. A subagent item takes `SendMessage` alone. Say it
   after it ran (rule 2).

## Groups and shared things

A group of related items has a merge order and one owner for each shared file
or component.

- **The merge order.** Set it at the split with `group <id> order`. Write a
  later change with `group <id> order` and `plan change`.
- **The owner of a shared thing.** Decide it when the first message about
  that boundary arrives, not later. Read what the shared thing does first.
  Then write the owner with `group <id> owner`, and tell each implementer of
  the group. The first interface message is the cheap moment.
- **A value that every PR changes.** Examples: a version number, or a
  sequence number in a design doc. You own it. Assign it to each PR, in merge
  order, when that PR is next to merge. Each later PR rebases on the merge.

## The merge

`crew-orch.py merge <item>` runs the merge. It decides each check that a
script can, and `orchestrator-record.md`'s "`merge`" lists them with the exit
code of each. Three judgments stay with you: the brief check, the match of the
findings to the ready line, and a `Merge` section. Files that two open PRs of a
group share make them conflict, so they merge one at a time in the group order.
`merge` refuses a PR while an earlier item that shares a file is not merged,
and `digest` prints the shared files.

**A `Review bot findings` section adds a fourth judgment.** It holds for each
`merge` call, a retry and a `--when-green` call included, and for each PR that
the call merges. Before the call, read each declined blocking finding and its
reason in that PR's newest ready line. Judge the reason by the section. Put a
doubtful decline in the inbox for the principal, and do not call `merge`. Else
call it with `--when-green`: the queued merge waits for the bot's check, a part
of CI, so you do not. Add `--findings-answered` when the ready line names each
finding that `digest` prints. After a stop at `threads`, the next ready line
wakes you: read it in the same way before the next call. The approval of the bot
is not a condition of the merge.

1. **The brief check.** Run it before each merge of an implementer item, and
   after each fix round on a finding that you raised. Run `digest <item>
   --diff-file <path in your scratchpad>`. Dispatch one subagent, named as
   `skills/project-lead/SKILL.md`'s "Every dispatch is named" says, with the
   model of `band-rubric.md`'s "The orchestrator's dispatches". Tell it to read
   that file and return only each deviation from the brief and each gap in a
   fix. Read the digest and that answer. Never read the whole diff. Send a
   deviation that the brief does not allow back to the implementer. For a
   subagent item, a diff that does more than the brief asked goes to
   `subagent-items.md`'s "Larger than it looked".
2. **The merge call.** Run `merge <item> --ready "<ready line>"` with the
   newest ready line of the implementer, or of `subagent.ready`. For a PR that
   waits on CI, on a merge queue or on a ready line, add `--when-green`: `wait`
   runs the merge when its checks pass, with no turn of yours.
3. **The result.** A refusal prints its check on stderr. By check:
   - `findings`: the command printed each finding outside a review thread, and
     the ready line. A finding that the line does not name is not answered
     yet. Ask the implementer for its ready line again. When the line names
     each one, run `merge` again with `--findings-answered`.
   - `ready`: the line is for an old head. Ask for a ready line for the
     current head.
   - `threads`: tell the implementer to reply in each open thread and resolve
     it.
   - `order`: wait. `wait` merges a queued PR when its turn comes, or run
     `merge` again after the earlier item merged. On a lower item of a stack
     marked to land together, the line names the top item: merge that one.
   - `record`: read the merge value that the line names. Act on it: a red
     check, a conflict, a draft and a requested change belong to the
     implementer.
   - `approval`: the PR waits for a human approval. Put a notice in the inbox,
     with the PR link. The `wait` line `review <item>: approved` wakes you
     when it arrives.
   - `merge-section`: the command printed the `Merge` section. Run its steps.
   - `gh`: read the line, fix the cause, and run `merge` again, or `finalize
     <item>` after a `gh pr merge` that may have worked.
   - `conflict` (exit 12): send its words as step 4 says. Wait for a new ready line.
   - `pending` (exit 11): run `merge` again with `--when-green`.
4. **After the merge.** The command did the rest itself: it sent the
   merge word, it sent the rebase word to the next item of the group that
   shares a file, it sent the stack rebase word to the open item right above
   a merged item of a stack, it freed the slot of an implementer item, and it
   wrote the routine events. It prints `send-to:` and `told:` for a live item,
   and for a delivered item with a live window session: send each told file
   with one `SendMessage`, then run `handoff clear <item>`. A line `rebase-word-needed: <item> (...)` means
   the command sent no rebase word: send it yourself, to the session or the
   subagent that the line names. A subagent item has no implementer and no slot:
   `subagent-items.md`'s "The PR" says what follows its merge.

**Slice items merge in slice-list order**, the order of the goal record's
`run.slices`. Merge the next slice item only after the one before it merged.
**A ready item of a stack merges with every unmerged item below it**, through
one `gh stack merge`. `merge <item>` runs every check on each unmerged item
below it first, then merges their PRs and its own, bottom first.
`--findings-answered` covers every item that merges. The items above stay
open. The open item right above gets the stack rebase word, and its window
restacks it onto the default branch. **A stack marked to land together merges
whole, from its top item.** `merge` refuses a lower item of it with `order`.
The plan phase sets the mark, for the reasons that `plan-phase.md`'s "Choose
the shape" gives. `orchestrator-record.md`'s "`merge`"
owns the checks. Never run `gh pr merge` on an upper PR alone.

**An item with a `Stacks on:` line merges after the PR below, on its own.**
`merge` does not see this stack. After the PR below merged, send the item the
word `rebase`. Its window moves the PR to the default branch. Run `merge` only
after its new ready line.

A ready line that reports the head as unreviewed approves nothing. Put a
notice in the inbox, and do not merge that PR on the line alone.

**A `Merge` section replaces part of this procedure.** The section holds
prose steps, for example: "post the PR link in a review channel and wait for
a human approval, then use the merge queue". The command reads it from the
repo file and the machine file, and the order of sources decides which wins
("Standing instructions" below). Only text that applies to the item's repo
counts; `orchestrator-record.md`'s "`merge`" owns which text applies. The section
replaces the method and the approval check. When every other check passes,
or when the only failed condition is the approval, the command prints the
section and stops. Run its steps. With no applicable `Merge` section, a
merge value of `needs review` means that the PR waits for a human approval.

## The wait

A wait costs no model turn. When nothing needs you, end your turn. Never poll
in a turn, and never sleep in one. Run `crew-orch.py wait` as a background
Bash command (`run_in_background`). Its exit is the wake, so run it again after
each wake. A second `wait` replaces the first. Before you run it, run
`refresh` and act on the state that the record holds: the first poll of an
item is a baseline, and it wakes nobody for a state that is known already.

Three things wake you:

| Waker | How it arrives |
|---|---|
| A message from an implementer or from the principal | a cross-session message. It arrives on its own |
| A subagent's return | its final message, as the table of `skills/project-lead/SKILL.md`'s "Every dispatch is named" says |
| A line of `wait` | the exit of the background command. One line for each event, `wake <kind> <item\|->: <detail>` |

`wait` takes the routine events itself: it writes the mode, the slot maximum,
the working count and the state of each PR, and it runs a merge that you queued. Each of those
goes to the board ("The board"). It wakes you only for a kind below.
`orchestrator-record.md`'s "`wait`" owns the line formats.

| Kind | You do |
|---|---|
| `usage` | act as `usage.md`'s "The slow-down rule" says. `wait` wrote the mode already |
| `slices` | a goal item split. Launch each of its new slice items, as "Launch an implementer" says. Launch an upper slice only after the slice below opened its PR |
| `check`, `conflict`, `comment`, `review` with words | `wait` wakes you for these only on a subagent item, and on an item that is still in `merge_queue` after the poll. An implementer handles them on its own PR. An item whose queued merge went through in that poll wakes nobody. For a subagent item, act as `subagent-items.md`'s "The PR" says. For a queued merge, read `digest <item>` and act as for a `merge-failed` line |
| `review` with `approved` | a human approval arrived, the one that no implementer reports. Run `merge` ("The merge") |
| `queue` | the PR left the merge queue and is still open. Put a notice in the inbox. A PR that entered the queue is a board event |
| `closed` | the PR closed with no merge, and `wait` freed the slot. Put a notice in the inbox, and close the item |
| `merge-failed` | a queued merge failed a check. Act as "The merge", step 3, says for that check |
| `inbox` | an implementer asked a question. Read it and act as "Questions and the inbox" says |
| `send` | a message waits for a live item or a live window session. Send the text of the `told:` file with one `SendMessage`, then run `handoff clear <item>` |
| `stalled` | the session of an item stopped with work left, or is gone. Act as "A stalled item" says |

### A stalled item

Take the first case that fits:

| Case | You do |
|---|---|
| Its `told` holds your pause or stop message, and no resume word after it | nothing |
| A file in its `told` opens with `Stalled at stage <stage>:`, with its current stage | put a notice in the inbox, so that the principal gets a signal |
| `gone` | run `resume`. Act on each `notice` line. For each `resumed in` line, send the message that it asks for, as the `idle` row sends one |
| `waiting`, on a dialog | a message cannot answer a dialog. Put a notice in the inbox that names the tab |
| `idle` | send one message with `send` ("Message discipline", rule 7). Open it with `Stalled at stage <stage>:`, with its current stage. Tell the project lead that it stopped with work left. Tell it to read its record, to act by the idle nudge on an IC with no report, and to continue or to write its question with `ask` |

## Standing instructions

`skills/project-lead/SKILL.md`'s "Standing instructions" owns which sections
exist, which of them you read, and the order of sources that decides between
the principal's word, a repo file and the machine file. Read it before you
act on a section.

## The board

The board pane opens by itself. The plugin's board mod opens it when a Bash
call of `crew-orch.py init` or `crew-orch.py resume` ends well, for the name
of that call's `--orch` flag. It costs no model turn, and you do nothing at
the start or at a resume.

When the principal asks for the board, in any words, call the tool
`open_orch_board` with the record name. A second call leaves one pane, on the
newest name. When the principal asks to close it, call `close_orch_board`.
`/orch-board <name>` is the same for a person. The pane stays current by
itself, and `orchestrator-record.md`'s "The board" owns what it shows. In a
session that cannot show a pane, the call returns one line that says so. Then
print `crew-orch.py board` in the transcript at each change of state.

The board holds routine state: a merge, a queued merge, a rebase word, a
change of the mode. The principal reads it there. Tell the principal only an
inbox entry, and send no message for routine state.

## Usage

`usage.md` owns the usage limit, its "The levels" too:

- Act on a `usage` line of `wait` as its "The slow-down rule" says.
- Set and send the limit as its "The limit" says.

## The close of an item

An implementer item ends with these steps, in this order:

1. The PR merges ("The merge"). The command tells the implementer.
2. The watcher or a window session writes the stage `merged`, then
   `shipped` at the ship word (`crew:delivered-window`'s
   `references/ship.md`). When the repo has a deploy, the ship word waits
   for it.
3. The implementer's run closes.
4. The record holds the item at `shipped`, or at `closed` for a run that ends
   with no merge.

A subagent item ends at `shipped` or `closed` as `subagent-items.md` says.
After step 4, or at that end, close the item with `close-item`, as
`resume-and-close.md`'s "The close of an item" says: the processes word, then
the session, the worktree, the branches and the ticket. On the principal's
word, close the whole run as its "The close of a run" says.
