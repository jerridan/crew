# Subagent items

This file owns the subagent item: an item that one subagent of the
orchestrator runs, with no implementer session, no tab and no slot. It owns
the test that makes an item one, its record, its dispatch, its PR window, its
escalation to an implementer and its close. Every other item is an implementer
item. `orchestrator-record.md` owns the field `subagent` and every
`crew-orch.py` command below.

## A design item

A request to design something with no code to follow is a design item, before
"The test" applies. It is a subagent item and a whole task: one `crew:designer`
subagent runs it, with no project lead and no slot. A design item takes no
approval, because nothing is built from it. A request to design and build is an
implementer item, and its project lead does the design
(`skills/project-lead/references/design-step.md`).

- **The record.** The item takes the repo of your session as its `repo`. Write
  `subagent` as "The record" says, with `model` `opus` and `name` `null`. After
  the dispatch, write the agent id in `subagent.name`.
- **The dispatch.** Write `stage <item id> build`. Dispatch `crew:designer`
  with the name, model, effort and background of
  `skills/project-lead/references/design-step.md`'s "The dispatch". "The
  dispatch" below does not apply. The output directory is `<orchestrator record
  dir>/design/<item id>/`. Write the brief with `told`. Resolve the winning
  `Design sharing` section by the order of sources of
  `skills/project-lead/SKILL.md`'s "Standing instructions", so a section of the
  machine file holds with no project lead. The spawn prompt gives the absolute
  path of the `told/` file as the brief, the checkout path of the request or
  `none` as the repo, the output directory, and the text of the section or
  `none`.
- **The result.** The final message of the designer takes the place of a `done`
  line. Write `subagent.outcome` with the link, or with the path of
  `design.html` and the reason. Put a notice with the same text in the inbox,
  then write `shipped`. With no link, the text is what
  `design-step.md`'s "The link" says for no link.
- **A change.** Write it with `told`, then `stage <item id> build`, then send
  it to the agent id with `SendMessage`. The stage stays `build` until the
  result, which writes `shipped` again. When that agent cannot resume,
  dispatch again, with the output directory and the change in the brief.
- **A failure.** `design-step.md`'s "A failed dispatch" says what a failed
  dispatch is, and to dispatch again. After two failures, ask nothing, because
  nothing is built from a design item. Put a notice in the inbox, and close the
  item.

## A design from a project lead

A project lead sends the design of its goal (`design-step.md`'s "The link").
With a question id, the message also asks for the approval of that design (its
"The approval"), or, after a failed design, whether to go on with none (its "A
failed dispatch"). `SKILL.md`'s "Questions and the inbox" says whose question
it is.

- **With a question id:** `route <id> principal`, and tell the principal the
  link, or the reason and the path, with that id. For a failed design, tell the
  cause and the two answers. The principal can approve from the file. Send the
  answer to the project lead as for each other question, a request for changes
  too.
- **With no question id:** put a notice with the same text in the inbox.

## The test

At intake, an item is a subagent item when all four hold:

1. It is one package, in the repo of the orchestrator's session or in none,
   with at most one PR. An item in another repo is an implementer item. No
   item waits on its interface, and it has no deploy to watch.
2. The ticket states the whole outcome, and a reader can check the result
   against the ticket.
3. The work needs no design choice. The ticket, the repo's instruction files
   and the code that exists give one way to do it. Work that needs a judgment
   on how to reach the outcome has a design choice, even when the ticket
   states the whole outcome.
4. The ticket leaves no choice of preference open that the PR would have to
   list.

**The size of the diff is not the test.** A change of many lines can pass all
four, and a change of one line can fail one.

| Item | Result |
|---|---|
| Move the tickets of a markdown file to a GitHub project | subagent item: all four hold |
| A fix to one line of a script, with a test beside it | subagent item: the ticket names the line and the fix |
| A typo or a wrong path in one line of an instruction file | subagent item: the fix has one reading |
| A new flag on a script, when the ticket gives its name, its values and its output, and the script has flags of the same kind, with its tests | subagent item: more than one line, and the ticket and the existing flags decide each choice |
| A rename of one function and each of its callers in one repo, to a name the ticket gives | subagent item: many lines and no choice |
| An email-notifications toggle beside the other toggles of a settings page, when the ticket gives its name and label | implementer item: a user gets something new to use, although all four hold |
| A one-line change with two possible fixes | implementer item: 3 fails |
| A ticket that states the whole outcome, such as "the export keeps the last row", when the cause is not known or the code gives two ways to get there | implementer item: 3 fails, because the route needs a judgment |
| A new option whose name or default the ticket leaves open | implementer item: 4 fails |
| A change of one rule that other files point at or copy | implementer item: 3 fails, because each file that copies the rule needs a decision |
| A change to the orchestrator's design across several files | implementer item: 2 and 3 fail |

**A new feature in a user interface is an implementer item**, whatever the
four points give, so that its project lead runs the design step.
`skills/project-lead/references/design-step.md`'s "When it runs" defines it.
The exception: the principal clearly said to skip the design itself. Then the
four points decide. A word to skip only the approval keeps it an implementer
item.

**The default is an implementer.** When one of the four is in doubt, the item
gets an implementer. So does work that needs a spec, a design choice, a
choice of preference that the ticket leaves open, or more than one package.

**The principal's word wins** in both directions. It makes an item a subagent
item or an implementer item, whatever the test gives. A word to use a subagent
is not by itself a word to skip the design: for a new feature in a user
interface, ask the principal whether to skip it.

## The record

Before the dispatch, write `item <id> set subagent` with `name` and `model`,
and with `worktree` and `branch` as `null`. "The dispatch" says when to write
them. A design item differs ("A design item"). Write a `plan change` whose reason names the test or
the principal's word. Write the brief, and each later message to the subagent,
with `told`.

## The dispatch

- The model: `skills/project-lead/references/band-rubric.md`'s "The
  orchestrator's dispatches" chooses it. The principal's word wins.
- The name: `sub-<item id>`. The agent type is `general-purpose`. The dispatch
  mode follows the table of `skills/project-lead/SKILL.md`'s "Every dispatch
  is named".
- The worktree: for work that changes a repo, dispatch the subagent with the
  Agent tool's `isolation: "worktree"`. The dispatch makes the worktree. The
  subagent runs no `git worktree add`: the guard of a worktree-isolated
  session refuses it. The spawn result gives the agent id at once. Right after the
  dispatch, write `item <id> set subagent.worktree <checkout top
  level>/.claude/worktrees/agent-<agent id>` and `item <id> set
  subagent.branch worktree-agent-<agent id>`. When the task notification
  arrives, compare them with its `<worktree>` element, and write the values
  of the notification when they differ. Work that changes no repo gets no isolation and no
  worktree.
- A new dispatch of a subagent that cannot resume: give no `isolation`. The
  brief names `subagent.worktree` and `subagent.branch`, and says to work in
  that worktree on that branch, with no `git worktree add` and no switch of
  branch. The record keeps its values.
- The brief: the goal, the outcome, and context marked as context, under the
  manager rule (`SKILL.md`'s "The manager rule"). It names the ticket for the
  `Closes #<n>` line, and gives these rules: open the PR ready, not as a
  draft; never merge; reply in each review thread and resolve it (copy the
  "Review threads" rule of `skills/project-lead/references/orchestrator-report.md`'s
  "The rules for the run" into the brief); leave each value that you own as a
  placeholder; start no `claude` process. For work that changes a repo, it
  also gives the rules of "Before the ready line", below. When the work needs
  a judgment, a design choice or more work than the item said, commit what is
  done and return `larger`. Unless the principal said to skip the design, it
  also returns `larger` when the work adds what `design-step.md`'s "When it
  runs" covers. Name the absolute path of that file.
- The return: one final line. `ready <sha>: <PR URL>, ...` is a ready line, as
  the first paragraph of `orchestrator-report.md`'s "The ready line" defines it. The
  rest of that section is for a project lead only. `done: <outcome>` is for work
  with no PR. `larger: <what it found>` stops the subagent.

## Before the ready line

Before its ready line, a subagent that changes a repo does this:

- For code or config that the repo tests, it adds or changes a test that fails
  before the change and passes after it, and it runs the repo's own check. The
  ready line says what ran.
- For an instruction file, it reads the standing instructions of the repo and
  the file's rules, and it greps the key terms of the change against sibling
  files, so no rule gets a second copy. The ready line says what it checked.
- It leaves the plugin version and any other value that the orchestrator owns
  as a placeholder.

A judgment, a design choice or a choice of preference that the ticket leaves
open goes to "Larger than it looked".

## Slots and pace

A subagent item takes no slot, so write no `pace.slots.busy` for it. A new
dispatch waits as a new implementer does under `usage.md`'s "The slow-down
rule".

## The stages

You write them: `build` at the dispatch, then `item <id> pr` and `pr` when the
PR opens, then `merged` at the merge. At a `done` line, write
`subagent.outcome` and `shipped`, and put a notice with the outcome in the
inbox.

## The PR

It goes through every check of `SKILL.md`'s "The merge".

- Write each ready line with `item <id> set subagent.ready`. It is the ready
  line of `SKILL.md`'s "The merge".
- Before the merge, run the brief check of `SKILL.md`'s "The merge". A diff
  that does more than the brief asked goes to "Larger than it looked", below.
  A diff that makes a choice the ticket leaves open goes there too, whatever
  its size. So does a diff that adds a new feature to a user interface, unless
  the principal said to skip the design.
- No implementer reports GitHub events. `crew-orch.py wait` polls the PR of
  the item like any other and wakes you on a red check, a conflict, a review
  or a comment (`SKILL.md`'s "The wait"). At each wake, run `digest` and read
  each review, comment, open thread and failed check that `subagent.ready`
  does not answer.
- Send those to the subagent: `SendMessage` to its name, which resumes it in
  its own worktree. When it cannot resume, make a new dispatch under its name
  and brief, as "The dispatch" says. It fixes, replies, resolves
  and pushes, then returns a new ready line. A finding that needs a judgment
  goes to "Larger than it looked".
- After the merge, the item stays `merged` until `crew:delivered-window`'s
  "The word that the work shipped" holds. Decide the winning `Deploy` by the
  order of sources. With `none`, the merge is the word. With `manual`, put a
  notice in the inbox and wait for the principal's word. Otherwise write
  `<scratchpad>/deploy-<item>/state.json`, with `deliverables[0].pr_url` and
  the `run.deploy` object of that skill's "The deploy watch" step 2. Arm
  `<orchestrator skill dir>/../delivered-window/scripts/pr-watch.sh <that
  directory> deploy`, as that skill's `references/pr-watch.md`'s "Arm the
  deploy watch" says. Write `shipped` at the word.

## Larger than it looked

On a `larger` line, and on a diff or a finding that needs a judgment or a
choice of preference that the ticket leaves open:

1. End the subagent with `TaskStop` when it still runs. Its work stays
   committed on its branch.
2. When it has a PR, close it with `gh pr close <n> --comment`, and say that
   an implementer takes the item.
3. Remove its worktree with `launcher.py remove <worktree>`, with no
   `--delete-branch`, so the branch stays. Put a refusal in the inbox.
4. Write a `plan change` that names the old PR and the branch. Then write
   `item <id> pr none`, `item <id> set subagent null` and `stage <id> queued`.
5. Launch an implementer as `SKILL.md`'s "Launch an implementer" says. Name
   the branch in the goal message, as context.

## The close

The close of a subagent item runs where `resume-and-close.md`'s "The close of
an item" runs. Stop its subagent with `TaskStop` when it still runs. Then
run `close-item <item> --continue` only. The command sends no processes word
to a subagent item and runs no `launcher.py stop` for it. It removes
`subagent.worktree` when it is set, with the flags of that procedure's step
2, so the branch of a merged PR is deleted. When `subagent.worktree` is
`null` and `subagent.branch` is set, it puts a notice with the item and the
branch in the inbox, and deletes nothing. Then it checks the ticket.
