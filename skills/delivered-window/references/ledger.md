# The ledger of a round

This file owns what every round of the delivered window shares, on every run
kind: the label that decides first, the four dispositions, the rubric between
them, when a round is complete, the resume list, the recovery of a round that
a kill stopped, and where a kill lands. A round comes from CI, a bot, a PR
comment, the principal or, on a review run, the skeptical review.
`crew:delivered-window`'s "Findings from a review" owns the order of the
writes that open a round. A review run adds entries and rows of its
own, and `/crew:review` names the file that holds them.

## The label decides first

Label each finding of every round, whatever its source, as `SKILL.md`'s
"Every review in this run is adjudicated the same way" says. Its map decides
whether the finding takes action, and each ledger line names the label. For
one that does, the rubric below decides the disposition. So a `blocking`
finding on pre-existing code can still go out of scope. A question gets no
label.

On a goal run with a `Review bot findings` section, the map and the rubric
below do not decide a finding of the CI review bot. `patch-mode.md`'s step 1
does.

## The dispositions

**Every item takes one of four dispositions**, for every round of every
source:

- **accepted**, with the package id it will get;
- **declined**, with the reason you would give the principal;
- **out of scope**, written as the new goal you propose for it. A finding
  outside the charter's goal is not yours to take, and naming the goal is how
  it reaches the principal instead of being dropped;
- **answered**, for a question the PR watch found, with the answer and no
  package.

**The rubric decides between the dispositions**, for every round of every
source:

- A bug the PR introduced is accepted, always.
- A pre-existing issue is accepted when it is a small cleanup related to the
  change. Otherwise it is out of scope. The reply says it is left alone, and
  names the goal it would be.
- A request for a test that adds little value is declined, with the reason.
- Anything else that is not necessary is declined, and the reply pushes back
  gently, with the reason. Everything else is accepted.

**The ids in the reply are what stop a finding being answered twice.** A
resumed session reads the reply, sees which of its ids `packages[]` already
holds, and creates only the rest. Without the ledger it would have to guess
whether a package it finds came from this report or the last one, and the
safe guess creates duplicates.

**A round is complete** when its reply file exists, **every** finding in it
carries one of the dispositions above, and **every** package an accepted
finding named exists in `packages[]`. A round that declines every finding is
complete, and so is one that sends every finding out of scope. Both reached
the same end.

## Resume in the delivered window

**Read this list from the top and do what the first matching entry says.**
Most entries end "re-enter": they changed what a later entry would read, so
the list is read again from the top rather than fallen through. **Entries 2
to 7 read every unfinished ledger** — every `run.rounds` entry whose
`replied_at` is `null` — whatever round produced it, so a patch round from
CI, a bot or the principal is carried by the same entries. Only entries 5
and 7 skip a round the gate covers whose `go_ahead_at` is `null`: entry 5
pushes nothing while one stands, and entry 7 sends it no reply. **Every entry that runs git or dispatches an IC
assumes the branch is back** — do "Get the branch back" from
`crew:delivered-window`'s "A change request" once, before you read the list.
On a slice record, first run `gh stack rebase --abort` in `run.checkout`
when a rebase is open there: a `restack` that a kill stopped leaves one, and
no switch works until it ends. The abort puts every branch back as it was.
On any other record with a set `run.window.rebase`, first end an open rebase
as step 1 of `merge-request.md`'s "Rebase onto the base" says: a window
rebase that a kill stopped leaves one.
Run `window-watch.py ensure` once too, and claim the slot, as `resume.md`
says.

1. **A `run.rounds` entry and its ledger file disagree on whether the
   round's open finished.** `crew:delivered-window`'s "Findings from a
   review" writes the reply file first, then the round entry, so a kill of this
   run's own open leaves at most the ledger, never the round entry alone:
   - **`run.rounds[<round-id>]` exists and `reviews/<round-id>-reply.md`
     does not.** Not a kill this run's own write order can produce — that
     order writes the ledger first — so this is a pre-existing orphan: a
     record from before this order, or a hand edit. Nothing on disk says
     what the round would have answered. Tell the principal the message
     needs sending again, then remove the orphan entry with `crew-record.py
     <record-dir> round drop <round-id>`.
   - **`reviews/<round-id>-reply.md` exists and `run.rounds[<round-id>]` does
     not.** The reply file survived past the write that was meant to follow it
     — the ordinary kill point under this run's own order. Rebuild the entry
     from the reply file's header (`record-format.md`'s `reviews/` entry), with
     `crew-record.py <record-dir> round open <round-id> --kind <kind> --ref
     "<ref>" --reply-to "<where>" --opened-at <the Opened at: line>`. `--kind`
     and `--ref` come from its `Source:` line, and `--reply-to` from its `Reply
     to:` line. Add `--gated` when the round takes the gate
     (`crew:delivered-window`'s "The go-ahead gate").
   Either way, re-enter: removing an orphan or rebuilding an entry proves
   nothing about whatever else the record still owes. **This is first**,
   before entry 2, because a kill here must not look like an ordinary
   unfinished ledger: entry 2 assumes the round is open and the ledger names
   real work, and an orphaned round entry with no ledger names none.
1a. **A round has `go_ahead_at: null`, every package its ledger names
   exists and is terminal, and every accepted line in its ledger is
   complete.** An accepted line that names no package is complete when it
   carries the finding's label and its comment text, as in a review run's
   ledger. Only a round opened with `--gated` carries the field. The stored
   field decides here, never the gate rule of today: a round that an older
   run opened gated still waits for its go-ahead when the gate is now off
   (`crew:delivered-window`'s "The go-ahead gate").
   Find the escalation whose trigger names the round, such as `go-ahead
   (round pr-comments-r1)`:
   - **None.** The kill came before the ask. Send the gate report now, with
     the commits each item has on the local branch, as that skill says. On a
     `run.kind: review` run, run `/crew:review`'s "Report and wait at the
     gate" instead: the draft file and the two `escalation <index> set`
     writes. One ask covers every round this entry finds with no
     escalation. Re-enter.
   - **It has no answer.** `autonomy-contract.md`'s re-send rule sent the
     ask again before you read this list, so send nothing. Mark the round
     waiting, in your own context. Re-enter. On re-entry this entry skips a
     round it already marked.
   - **It has an answer.** The kill came before the `go_ahead_at` write.
     Finish what the answer asks, as that skill says, and run `round
     go-ahead <round-id>`. On a review run, also set `draft_changed`, as that
     section says. Re-enter.
   **This comes right after entry 1**, so the report goes out as soon as a
   gated round's work is in. Entries 2, 4 and 6 finish a round whose work is
   still open.
2. **An unfinished ledger names a package id that `packages[]` does not
   hold.** Create that package from the ledger. Re-enter. **This comes right
   after entry 1** because a kill during package creation must not look like
   anything else. Entry 4 would recover the packages that do exist, and
   their integration would land a newer head, stranding the findings the
   ledger had not yet turned into packages.
4. **A follow-up or patch package is `pending` or `in-flight`.** Recover it,
   as "A round killed mid-flight" below says. Re-enter.
4a. **A `restack` did not finish**, on a slice record that stacks on another
   slice. One of these holds:
   - The preamble aborted its open rebase.
   - The local head is in `run.window.own.pushes`, and the remote branch head
     is not an ancestor of it: the rebase finished and the push did not.
   - `run.window.restack.from` is set and is not the local head: a rebase,
     with or without a resolution, finished and the push did not.
   - A `restack conflict` escalation has no answer, and
     `run.window.restack.report.comment` is `null`: a report stopped before
     its comment.

   Run `crew-step.py restack` and `cleanup` again, as
   `crew:delivered-window`'s "A restack line" says. The rerun rebases nothing
   twice and pushes the head the remote lacks. It never pushes over a push of
   a person: it reports that push instead. After a resolution it runs the
   checks before the push. After a report it posts the missing comment and
   writes no second escalation. `crew-step.md`'s "restack" owns each rerun.
   Re-enter. **This comes before entry 5**, whose plain push the remote
   refuses for a rebased branch.
4b. **A window rebase did not finish**, on a goal run: `run.window.rebase`
   is set. When a `rebase conflict` escalation has no answer, the kill came
   after the ask: set `run.window.rebase` to `null` only. Otherwise run
   `merge-request.md`'s "Rebase onto the base" again from its step 1. The
   preamble ended the open rebase already. Its step 2 recovers the stopped
   rebase, and the section ends with `run.window.rebase` at `null`.
   Re-enter. **This comes before entry 5**,
   for the same reason as entry 4a.
5. **The branch head is not on the remote branch**, the branch has a remote,
   no push was refused for it, and no round the gate covers has
   `go_ahead_at: null`. Add the head sha to `run.window.own.pushes` first, then push. Re-enter. **This is judged on the
   branch, not on the review**, so a head that no round reviews still
   reaches the remote.
6. **An unfinished ledger has an accepted entry whose package is terminal —
   `integrated` or `abandoned` — and whose ledger entry lacks its outcome.**
   Complete that entry from the record: `git log <package.base>..` on the
   branch gives the commits it landed, and your own verification note gives
   the result. An `abandoned` package is recorded as abandoned, with the
   breaker's reason. Re-enter. **A ledger line is never written from
   memory**, so a session that died between an integration and its line
   finds the line missing and fills it from what landed.
7. **An unfinished ledger has every accepted entry complete** (entry 1a says
   when a line with no package is), and its round is not one the gate covers
   with `go_ahead_at: null`. Send the file to the round's `reply_to`, as
   `crew:delivered-window`'s "Send the reply file" says, then run `round
   replied <round-id>`. Re-enter. An entry still missing its outcome is entry
   6's work, and a package still open is entry 4's; both come first
   (`record-format.md`'s "What a delivered-window round still owes",
   `crew:delivered-window`'s "Findings from a review"). On a `run.kind: review`
   run, the reply of a `skeptical` round is the posted GitHub review, so this
   entry runs `/crew:review`'s "Post the review", whose owner file searches for
   a review already posted before it posts.
The numbers 3 and 8 to 13 belong to a review run. Its entries there read
`run.review_pending`, and a goal run has none, so a goal run skips those
numbers.

## A round killed mid-flight

On `--resume`, a `pending` or `in-flight` package under a terminal
deliverable is a round that did not finish. The resume list above sends you
here.

**Get the branch back first**, as `crew:delivered-window`'s "A change
request" says: switch `run.checkout` to the deliverable branch, or cut the
worktree again. Every command below reads that tree, and a `git log` against
the tree the principal left behind describes another branch.

Then read the package's `base`:

- **`base` is `null`.** The package was written and never dispatched. Run
  `simple-path.md`'s "Dispatch the IC" now, which writes `base` from the
  branch head as it goes.
- **`base` is set.** The package was dispatched, so reconcile it from git the
  way `full-path.md`'s "Resume after a kill" reconciles a worktree: `git -C
  <run.checkout> status --porcelain` and `git -C <run.checkout> log
  <base>..HEAD` are the evidence, and `state.json` is rewritten to match
  them. Commit dirty work to the deliverable branch first. Then go to
  `simple-path.md`'s "Verify before you believe" when the log holds commits,
  or dispatch a fresh IC when it holds none.

What a finished package still owes is `record-format.md`'s "What a
delivered-window round still owes", not this list.

`run_state` stays `delivered` throughout: a round moves it nowhere. Only an
escalation raised in this window moves it, `delivered → blocked →
delivered`.

## Where a kill lands

One row per point the session can die, and the entry above that catches it.
A kill point with no entry is a defect in the list, not a case to handle
somewhere else.

| Killed after | Caught by | What happens |
|---|---|---|
| **Round pre-existing**, `run.rounds[<round-id>]` on disk with no reply file — never this run's own write order, only an older record or a hand edit | 1, first bullet | the orphan round entry is removed, and the list re-enters |
| **Round 0**, the reply file written before `run.rounds[<round-id>]` — the ordinary kill point under this run's own order | 1, second bullet | the round entry is rebuilt from the reply's header, and the list re-enters |
| **Follow-up 1**, the package `integrated` (one write, `crew:delivered-window`'s "Take one group all the way through") | 5, the head is not on the remote | the push happens once no gated round waits |
| **Ledger 1**, the reply written, before the round is opened | 1, second bullet | the round entry is rebuilt from the reply's header, then re-entry takes entry 2 |
| **Ledger 2**, the round open, before any package exists | 2, ids the reply names and `packages[]` lacks | the packages are created from the ledger |
| **Ledger 2**, some of the packages created | 2, the ids still missing | creation is finished from the ledger, then 4 recovers them |
| **Ledger 3**, all the packages created, before dispatch | 4, an open package | the packages are recovered |
| **Patch 1**, a group integrated, its ledger entry not completed | 6, a terminal package with no outcome on its line | the line is filled from the package's commits and your verification note |
| **Gate**, a gated round's groups all in, before the ask was written | 1a, no escalation whose trigger names the round | the gate report is sent with the commits, and the round waits |
| **Gate**, the ask sent, no answer yet | 1a, an escalation with no answer | the round waits; the re-send rule already sent the ask again, and entries 5 and 7 skip it |
| **Gate**, the answer recorded, `go_ahead_at` not yet written | 1a, an answered escalation, or 2 to 6 for a package the answer added | the answer is finished and `go_ahead_at` written, then re-entry takes entry 5 |
| **Gate**, `go_ahead_at` written, before the push | 5, the head is not on the remote | the push happens, then re-entry takes entry 7 |
| **Restack**, the rebase open | the preamble's abort, then 4a | every branch is put back, and `restack` runs again |
| **Restack**, the rebase done, before the push | 4a, a set `run.window.restack.from` that is not the local head, or a local head in `run.window.own.pushes` that the remote head is not an ancestor of | `restack` reads the branch as already rebased, and pushes with the lease of `run.window.restack.remote` |
| **Restack**, a resolution done, before the push | 4a, a set `run.window.restack.from` that is not the local head | `restack` runs the checks, then pushes with the lease of `run.window.restack.remote` |
| **Restack**, the report's escalation written, before its comment | 4a, a `restack conflict` escalation with no answer and a `null` `run.window.restack.report.comment` | `restack` posts the comment once, and writes no second escalation |
| **Rebase**, `run.window.rebase` written, the rebase open or done, before the push | 4b, a set `run.window.rebase` | "Rebase onto the base" aborts the rebase or resets to `run.window.rebase.from`, then rebases again and pushes with the lease of `run.window.rebase.remote` |
| **Rebase**, the push done, before `run.window.rebase` is set to `null` | 4b, a set `run.window.rebase` | "Rebase onto the base" finds the branch on the base, pushes nothing and closes the rebase |
| **Rebase**, the `rebase conflict` escalation written, before `run.window.rebase` is set to `null` | 4b, a set `run.window.rebase` and a `rebase conflict` escalation with no answer | `run.window.rebase` is set to `null`, with no second ask |
| **Patch 2**, every accepted entry complete and the round past its gate or not gated, the reply not sent, or posted on the PR in part | 7, a `null` `replied_at` | the reply file is sent as it stands; on the PR, the marker search skips each item already answered |
