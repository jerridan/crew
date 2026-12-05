# Skeptical review

This file owns the review of a review run (`run.kind: review`,
`/crew:review`): when a round is armed, `review_pending`, the launch, the
resume entries that only a review run has, the ledger of a skeptical round and
the recovery of a killed round. A goal run runs no review of its own diff and
never reads this file. `review-runner.md` owns the mechanics: the detached
worktree, the instructions file, the runner, the checks and the session id.
`crew:delivered-window`'s `references/ledger.md` owns what every round
shares: the dispositions, the rubric, the resume list and the recovery of a
package that a kill left open.

The skeptical review runs on every new head of the PR.

## The stance

A review that drops one of these rules is not this step.

- **Read the diff against the goal and the repo.** The goal is the author's
  text in `charter.md`, read as a claim (`/crew:review`'s "Review").
- **Assume the diff is wrong, and look for how.** A pass is a finding you
  failed to make, not a result.
- **Run no suite.** `/crew:review`'s "Review" says why.
- **Label every finding.** `review-output.md` owns the `Severity:` line and
  the three closing lines, and `severity-rubric.md` defines the labels.
- **Say what you looked for and did not find.** A check that found nothing
  is evidence; a check you never ran is not, and the report must let the
  reader tell them apart.

## The inputs

The review is a separate process with no history, so you supply every one of
these.

| Input | Where you read it |
|---|---|
| the goal text | `charter.md`: the author's text (`/crew:review`'s "Review") |
| the branch and its pending head | the deliverable's `branch`, at `run.review_pending.head` |
| the base ref | the deliverable's `base` |
| the output path | `<record-dir>/reviews/skeptical-r<n>.md` |
| the instructions file | `<record-dir>/reviews/skeptical-r<n>-instructions.md`, which `review-run.py` assembles before it launches |

**`<n>` is the reserved round**, `run.review_pending.round`, and never a
number you pick. Every file of a round shares it, and a retry of a round
reuses the same names on purpose: the retry replaces an attempt that produced
nothing.

## When the review runs

Two moments start a review:

1. **The `deliver` write hands the work over**, whether or not a PR opened.
   A local-only ending gets the same review: the branch is what it reviews,
   and a PR is only how a human reaches it.
2. **The branch head moves in the delivered window** — a push, or a new
   commit on the branch when the run has no remote.

**A deliverable whose `branch` is `null` is the only exclusion.**

Both moments make a head that nothing has read, so each records it in
`run.review_pending`, and each records it **durably, before the thing that
could fail**:

- At the hand-over, `crew-record.py deliver <deliverable-id> <state>
  --review-head <sha>` writes the deliverable's state, `run_state: delivered`
  and `review_pending` in one write.
- After a delivered-window package integrates, the head is armed **before**
  the push, and `crew-record.py integrate <package-id> --review-head <sha>` is
  the one write that does it: the arming folds into the integration write,
  atomically. `arm-review --head <sha>` on its own is for recovery and
  supersession instead — resume entries 8 and 9 below — never a follow-up's
  ordinary path. A push that lands while the record still says nothing is
  owed is a head no review would ever read. A branch with no remote, and a
  push the remote refused, both record the head the same way and review the
  local head: the review reads a sha, and a sha does not need a remote.

**A review run arms every head, and has no round cap.** An accepted verdict
stops nothing. Crew's own assist push is a head like any other: its
integration takes `--review-head`, and the next round reviews it. A goal run
arms nothing: `crew-record.py` exits 2 on `--review-head` and `arm-review`
there.

**`review_pending` is an object, `{head, round}`**, not a bare sha. `head` is
the sha owed a review, and `round` is the round that review will run at: one
more than `run.review_rounds` when the head is recorded. `arm_review`
computes it, at the hand-over and at a push alike. One field carries both, so
the sha and the report name it expects cannot disagree (`record-format.md`'s
`review_pending` row).

**Launch in this order, every time:**

1. **Arm the head** — `deliver --review-head` at the hand-over,
   `integrate --review-head` as part of a follow-up package's own
   integration write. Standalone `arm-review --head` is for recovery and
   supersession: entries 8 and 9 below. It is never a follow-up's own launch.
2. **Set `review_rounds` to `review_pending.round`**, by the table below.
   `review-run.py` does this, and steps 3, 4 and 5, in one call
   (`review-runner.md` owns the call).
3. **Cut or move the deliverable's review worktree** (`review-runner.md`).
4. **Write the instructions file**, and, on a later round, the resume prompt
   (`review-runner.md`).
5. **Launch, or, on a later round, resume the reviewer of the round before**
   (`review-runner.md`'s "The run command" and "Resume the reviewer").

**Every `<n>` in this file is `review_pending.round`, never `review_rounds`.**
The two agree once step 2 has run, and they do not agree before it. A cleanup
or a worktree that reads the counter instead of the reservation works on the
previous round's directory.

**A round is reserved by the arming; `review_rounds` counts rounds entered.**
The two are not the same number, and one rule keeps them straight. At every
launch, compare:

| At launch | This is | You |
|---|---|---|
| `review_rounds < pending.round` | the first attempt at this round | set `review_rounds = pending.round`, then launch |
| `review_rounds == pending.round` | a retry of a round already entered | launch again, and leave `review_rounds` alone |

A retry reuses every `skeptical-r<round>` name, because it replaces an
attempt that produced nothing worth keeping. It appends its own session id to
`run.review_session_ids`, since it is a second process and costs its own
money. `review-runner.md`'s failure path owns whether a rerun counts toward
the rounds.

**A head superseded before its review started owes no review.** Findings
from outside crew — CI, a bot, the principal reading the diff — can arrive
while a review is owed. What happens next turns on whether that review has
started:

| At the moment the findings arrive | You |
|---|---|
| `review_rounds < pending.round`, so the review has not started | Adjudicate and patch the external findings first. The integrate write that lands them arms the new head, which replaces `pending.head` and **keeps the reserved `round`**. One review then covers both changes. |
| `review_rounds == pending.round`, so the review is running or done | Let it finish, and adjudicate its report first. The external findings wait their turn, and the patch that answers them arms a head of its own. |

`arm_review` needs no special case for this: with the round unentered it
computes the same round again, and with the round entered it computes the
next one. Leave that arithmetic alone.

## Resume in the delivered window

A review run reads the list in `crew:delivered-window`'s
`references/ledger.md` from the top, and adds the entries below. Entry 3 goes
right after entry 2, and entries 8 to 13 go after entry 7. The two lists make
one list, read from the top, and the first matching entry decides. `<round>`
is `review_pending.round`.

3. **Every package id an open ledger's items name exists in `packages[]`,
   and `review_pending.head` equals the `Reviewed:` sha the round's own
   report opens with.** The ledger step this run skipped was clearing
   `review_pending`, not creating a package — `crew-record.py run set
   review_pending null`. Re-enter. **This comes before entry 4**, which
   would otherwise dispatch a package the ledger already created before the
   clear its own order puts first ("Adjudication is a ledger"'s **Clear
   `review_pending`**).
8. **`review_pending` is set, `review_rounds < review_pending.round`, and the
   branch head is an integrated commit that is not `pending.head`.** The
   round is unentered, so its reserved head is superseded:
   `crew-record.py arm-review --head <branch head>` re-points the same round
   at the newer head. Re-enter. With the round **entered**, do nothing here:
   the running review owns its head, and the newer one gets its own round
   once this one is adjudicated.
9. **`review_pending` is `null`.** Compare the branch head with the last
   settled head:
   - **The same** — owe nothing. Stop.
   - **Different** — an integrated head was never armed.
     `crew-record.py arm-review --head <branch head>`. Re-enter. An older
     record may list the head in `run.unreviewed_heads`: that list is no
     longer read, so arm the head all the same.
10. **`review_pending` is set and `run.review_results[<round>]` is present and
   passing.** Adjudicate the report. Read the round's reply file first when
   one exists: it is the hand-off between rounds. It says which findings
   already have packages, and the adjudication continues from there rather
   than starting over.
11. **`review_pending` is set, `-result.json` or `-result.txt` is there, and
   no passing entry exists.** Run `review-run.py` (`review-runner.md`'s "A
   saved attempt"). It runs the four checks over that file before it launches
   anything. Passing, it
   writes the entry, after the result-field fallback when the report file never
   landed, and you take entry 10. Failing, it retires the attempt and retries at
   launch step 2.
12. **`review_pending` is set, the round's instructions file is there, and
   no result file is.** The attempt died before its process
   finished. Run `review-run.py`: it retires the attempt and retries at launch
   step 2.
13. **`review_pending` is set and nothing for the round is on disk.** Run
   `review-run.py` (launch step 2). It sets `review_rounds` to the reserved
   round first when the count is behind. **Never launch step 1.** The
   reservation already exists, and arming again would advance the round on a
   head that is already owed a review.

**The last settled head** is the `Reviewed:` line of the highest-numbered
report in `reviews/`, or the `skipped_head` of a higher round in
`run.review_reviewers` that the principal skipped (`review-runner.md`'s "When
the reviewer cannot run"). With neither, it is the hand-over head. It is what
tells an unarmed integrated head from a branch nothing has touched. A skip
settles its head as a report does, so the same head owes no review.

**A blocked round** holds `run.review_block`. Entries 11 to 13 run
`review-run.py`, which prints the block again and launches nothing.
`review-runner.md`'s "When the reviewer cannot run" says what you do.

**Match the sha, never the file name alone.** A report is named by its round,
and a round that died mid-write, or that read an older head, leaves a file
that looks finished. The `Reviewed:` line the reviewer writes first is what
ties a report to a tree.

**Retiring an attempt before you retry it.** A retry reuses the round's
names, so move the old attempt aside first rather than overwriting it — it is
the only evidence of what went wrong. Rename whichever of the seven exist,
with `<k>` one more than the highest `-attempt` already on disk for this
round:

```
skeptical-r<n>.md               →  skeptical-r<n>-attempt<k>.md
skeptical-r<n>-instructions.md  →  skeptical-r<n>-instructions-attempt<k>.md
skeptical-r<n>-resume.md        →  skeptical-r<n>-resume-attempt<k>.md
skeptical-r<n>-result.json      →  skeptical-r<n>-result-attempt<k>.json
skeptical-r<n>-result.txt       →  skeptical-r<n>-result-attempt<k>.txt
skeptical-r<n>-result.stderr    →  skeptical-r<n>-result-attempt<k>.stderr
skeptical-r<n>-result.exit      →  skeptical-r<n>-result-attempt<k>.exit
```

Then delete `run.review_results[<n>]`, so nothing points at a file that has
moved, and retry per the round-and-attempt table above.

**Adjudication is a ledger, and the ledger is written first.** These are
the skeptical round's five steps, in this order, and a kill between any two
of them is recoverable. A round from any other source follows
`crew:delivered-window`'s "Findings from a review", which owns the order for
those rounds.

1. **Write the reply file**, `reviews/skeptical-r<round>-reply.md`, opening
   with the reply-file header of `record-format.md`'s `reviews/` entry. It
   gives every finding in the report your label and one of the dispositions
   below. It is also the hand-off the next round reads: the resume prompt
   carries it to the reviewer (`review-runner.md`'s "Resume the reviewer").
2. **Open the round.** Run `round open` from the header you just wrote,
   right after it, as that skill's "Open the round" says.
3. **Create those packages** in `packages[]`, with the ids the reply named.
4. **Clear `review_pending`.** The adjudication is complete by the rule
   below the moment **Create those packages** lands, so the field goes before
   any work does.
5. **Dispatch**, as `crew:delivered-window`'s "Findings from a review" says.

**Every item takes one of four dispositions**, and the rubric decides between
them (`crew:delivered-window`'s `references/ledger.md`).

**Every line of a skeptical round's ledger names its source.** The source is
`review` for a finding from the skeptical report, and `bot` for a claim from
the auto-review bot that a review run reads (`/crew:review`'s "Adjudicate").

**The adjudication is complete** when either of these holds, and at no
earlier point:

- The report's verdict is `accepted` **and it states no findings**. There is
  nothing to dispose of, so reading it finishes it. On a review run whose
  standing instructions hold an `Auto-review` section, this case holds only
  when the bot's review on the current head holds no claim. Otherwise, write
  the ledger for those claims, and the second case decides.
- The round's reply file exists, **every** finding in the report carries one
  of the dispositions, and **every** package an accepted finding named exists
  in `packages[]`.

A round that declines every finding is complete by the second rule, and so is
one that sends every finding out of scope. Both reached the same end.

**That is the ledger's "Clear `review_pending`" step above, and never the
write of the report.**
`crew-record.py run set review_pending null` is the clear, and it is the only
`run set` this step takes: every arming goes through `deliver --review-head`
at the hand-over, `integrate --review-head` as a follow-up's ordinary path, or
standalone `arm-review --head` for recovery and supersession. A field left set names a head nothing will ever patch or push. **Clear
only the sha you adjudicated.** When an arming has moved `review_pending` on
to a newer head, that head is owed its own review, so leave it alone.

## A round killed mid-flight

`crew:delivered-window`'s `references/ledger.md` owns the recovery of a
package that a kill left `pending` or `in-flight`.

## Where a kill lands

One row per point the session can die in the launch and the ledger of a
skeptical round, and the entry that catches it. `crew:delivered-window`'s
`references/ledger.md` has the rows every round shares. A kill point with no
entry is a defect in the list, not a case to handle somewhere else.

| Killed after | Caught by | What happens |
|---|---|---|
| **Launch 1**, the arming | 13, nothing on disk | `review_rounds` is set to the reserved round, then the review runs at launch step 2 |
| **Launch 2**, `review_rounds` set | 13, nothing on disk | the review runs at launch step 2, in the same round |
| **Launch 3**, the worktree cut or moved | 13, nothing for the round on disk | the review runs at launch step 2, which checks the worktree again (`review-runner.md`) |
| **Launch 4**, the instructions written, before the redirected command starts | 12, instructions and no result file | the attempt is retired, then the review runs at launch step 2 |
| **Launch 5**, the process launched and dead | 11, `-result.json` or `-result.txt` present (empty or partial; the shell's `>` redirect creates it before the runner starts), no `-result.exit` | `review-runner.md`'s four checks run over that file; check 1 fails for the missing exit status, and the attempt is retired |
| **Launch 5**, the process exited | 11, `-result.json` or `-result.txt` present | the four checks run over the saved file; passing they lead to entry 10, failing the attempt is retired |
| the four checks, before adjudicating | 10, a passing entry | the report is adjudicated |
| **Follow-up 1**, the package `integrated` and the head armed (one write, `crew:delivered-window`'s "Take one group all the way through") | 5, the head is not on the remote | the push happens once no gated round waits; the round already runs on re-entry, since the integration write armed it |
| **Follow-up 2**, the push | 10 to 13 for that round | the review runs, or its report is adjudicated |
| **Ledger 3**, all the packages created, `review_pending` not yet cleared | 3, `review_pending.head` still matches the round's report | `review_pending` is cleared; re-entry 4 dispatches the packages |
| **Ledger 4**, `review_pending` cleared, before dispatch | 4, an open package | the packages are recovered |
| **Ledger 5**, the packages dispatched | 4, an open package | the packages are recovered, and integrating them arms a new head, so a review is owed again |

## The verdict pair

Your two verdict strings are `accepted` and `patch round needed`. The
verdict is `accepted` exactly when the report holds no `blocking` finding,
and `patch round needed` exactly when it holds one or more. The blocks in
`reviewer-blocks/` (`review-runner.md`'s "Reviewer instructions") are where the
reviewer is told both, and that rule. `review-output.md` owns the shape of the three closing
lines, and it leaves the strings to each producer.

An accepted verdict stops nothing on a review run.

`patch round needed` opens a round of the delivered window, never a fix round
on a package: the packages are integrated and the work is handed over.
`crew:delivered-window`'s "Findings from a review" owns what a finding
becomes.
