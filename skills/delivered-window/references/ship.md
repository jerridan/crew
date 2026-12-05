# The merge, the deploy and the ship word

`SKILL.md`'s table "What to read for your events" sends you here for a
`merged`, `closed` or deploy line, a `close-failed` event, and the
principal's word that the work shipped. `SKILL.md`'s paths hold in this file.
`crew-step.md`'s "close" owns the close of a goal run: its steps, its record
writes and its rerun.

## The deploy watch

**The deploy watch is the watcher's.** A `merged` line starts a deploy poll in
a goal run, and in a review run whose `Done` is `rolled out`. The watcher
polls nothing when the winning `Deploy` is `none` or `manual`
(`<project-lead-dir>/SKILL.md`, "Standing instructions"). On the `merged`
line the watcher itself sets the poll up and records the merge in
`run.window.merged_seen`, so the merge reaches you once. `pr-watch.md`'s "The
deploy poll" owns the order that picks the winning `Deploy` and the flags.
You write nothing for the setup.

**On a goal run, the watcher handles the `merged` line with no session**,
except under `Deploy: manual`:

- When a deploy poll follows, the watcher writes the stage `merged` itself
  and starts no session. It records the write in
  `run.window.merged_stage_at`.
- Under `Deploy: none`, the `merged` line is the ship word. The watcher
  closes the run ("The word that the work shipped").

**A `merged` line reaches you** on a goal run under `Deploy: manual`, and on a
review run. In order:

1. Read `run.deploy`. Its `source` names the winning source. With no
   `run.deploy`, the winning `Deploy` was `none` or `manual`.
2. Report the merge to the principal in one sentence that says the deploy
   watch runs. Never say the work shipped.
3. On a goal run with `run.orchestrator`, write the stage `merged`, as
   `project-lead`'s `references/orchestrator-report.md` says. Then write its
   mark, so the close does not write it again: `crew-record.py <record-dir>
   run set window.merged_stage_at '"<now, ISO-8601 UTC>"'`.

With `manual`, `run.deploy` is absent. The line is a notice: report the
merge, and ask for the ship word.

A `merged` line under `Deploy: none` reaches you only in a burst with another
event. It is the ship word: close the run as "Close a goal run" says.

The deploy poll prints one line and ends: `deployed`, `no-deploy`,
`deploy-failed`, `deploy-timeout` or `closed`. "The word that the work
shipped" says what each one does.

## The word that the work shipped

It ends this window. It comes from the principal, on either channel, or from
the deploy. Decide it on no other evidence. These are the deploy's words:

- a `deployed` or `no-deploy` item of the deploy watch;
- a `merged` item when the winning `Deploy` is `none`.

In a goal run, `Deploy: manual` makes the word the principal's. `Done` changes
nothing there. In a `run.kind: review` run, the watch's `merged` or `closed`
item is the word by default. Where `Done` is `rolled out`, a `merged` item
follows the rule above instead: the deploy's words end the window, and under
`manual` the word is the principal's word that the change is live. A `closed`
item is always the word there.

**On a goal run, the watcher closes the run with no session** when a burst
holds only the deploy's words. It runs `crew-step.py close`, and then it
ends. A burst that holds a deploy's word and any other event starts one
session, which closes the run as "Close a goal run" says.

A close that fails starts one session with a `close-failed` event. When the
close stopped and wrote no `run.window.close.failed`, the watcher writes it
(`record-format.md`), and the event names the last `FAIL` line. The watcher
does not run the close again after that session ends. A new event in the
window starts a session as usual. The close stays open until a session runs
`crew-step.py close` again with no `--word`.

**A `deploy-failed` or `deploy-timeout` item is a notice.** Tell the
principal, with the item's id. Keep the window open. The word stays the
principal's. A failed deploy of a merged PR is a finding for patch mode only
when the principal says so. The watcher has already ended the deploy poll.

**In a goal run, a `closed` line is a notice** that asks the principal for the
ship word or for a new goal. Write the stage `closed` for it, as
`project-lead`'s `references/orchestrator-report.md` says.

## Close a goal run

Do these steps when your events hold the word, in a goal run:

1. Run `python3 <project-lead-dir>/scripts/crew-step.py close <record-dir>
   --word <word>`. `<word>` is `deployed`, `no-deploy`, `merged` (a merge
   under `Deploy: none`) or `principal`. The call writes the stages, sets
   `run_state: complete`, closes the issues, prices the run, checks the
   listening processes and removes the worktrees. On a slice record, only
   the last slice in slice-list order closes an issue.
2. On a `FAIL` line, fix its cause, then run the call again with no
   `--word`. It runs only the steps that did not pass. Escalate a cause you
   cannot fix, as `autonomy-contract.md`'s "How to escalate" says.
   A `FAIL listeners` line names each listening process whose working
   directory is in the run, by pid, command and working directory. Stop
   each one that the run started. Tell the principal of each one that you do
   not stop, with its pid and command. Then run the call again: its
   `listeners` step passes.
3. Read the list under `--- listeners`. Stop each process there that the run
   started, as `simple-path.md`'s "End the run" says. The call stops none.
4. Say the run is closed and this session can be. After a `deployed` item,
   first say that the deploy succeeded. Name the environment or the workflow
   and the item's id. After a `no-deploy` item or a merge under `none`, first
   say that the PR merged and the repo has no deploy. Name each issue the call
   closed, and each `FAIL results:` line under its `--- results`.
5. End with `window-watch.py done <record-dir> --session <name> --final`. It
   is the last call. The watcher then closes your tab and exits.

**A `close-failed <step>: <error>` event** says that the watcher's close
stopped at that step. `run.window.close` holds the steps that passed. Fix the
cause as step 2 says, then run step 1 again with no `--word`, and go on at
step 3.

## Close a review run

A review run closes in its session. On the word:

1. `crew-record.py ship`. It sets `run_state: complete` and stamps
   `completed_at`.
2. Close each issue that an `Issue:` line of `charter.md` names, when the
   deliverable's PR merged. A merge into a branch that is not the default
   leaves the issue open, so this step catches it. Read the state first, and
   close only an issue that is still open:

   ```bash
   gh issue view <n> --repo <owner>/<repo> --json state -q .state
   gh issue close <n> --repo <owner>/<repo> --reason completed --comment "Done in <pr_url>."
   ```

   A PR that closed with no merge closes no issue. Name each issue you closed
   in the closing message.
3. Stop the watch: `window-watch.py stop <record-dir> --session <name>`.
   It turns off event intake and starts no new session. Your tab stays open
   until step 8.
4. Remove each deliverable's review worktree, as `/crew:review` says.
5. `<project-lead-dir>/scripts/spend.py --write --results`, so the figure
   covers this window. `--results` reads the two result counts of each PR
   (`record-format.md`'s `deliverables[].results`). On exit 1, name the PR in
   its `FAIL results:` line in the closing message, and go on.
6. Stop every process the run left listening, as `simple-path.md`'s "End the
   run" says.
7. Say the run is closed and this session can be, as step 4 of "Close a goal
   run" says.
8. End with `window-watch.py done <record-dir> --session <name> --final`. It
   is the last call. The watcher then closes your tab and exits.

## A watcher or a session that died

`--resume` or the orchestrator's resume brings it back: `window-watch.py
ensure` restarts the watcher, and the next session takes up the owed work
(`project-lead`'s `references/resume.md`). A watcher that died during its
close goes on with the close when `ensure` restarts it. A close failure that
no session took yet starts one session.
