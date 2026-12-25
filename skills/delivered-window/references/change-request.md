# A change request and a restack line

`SKILL.md`'s table "What to read for your events" sends you here for a change
request, and for an inbox line `restack <deliverable-id> <branch> <sha>`.
`SKILL.md`'s paths hold in this file. A name in quotes with no file is a
section of this file.

## A change request

A test the principal wants added, a rebase onto a moved main, behaviour the
goal covers and the criterion never asked for. It is one more package on the
same deliverable, and every rule of `simple-path.md` holds for it, whichever
path the run took: an IC makes the edit, and you verify it yourself. The IC
runs only the tests that `ic-contract.md`'s "Run your package's
tests, never the suite" names. It gets no spec, no plan review and no
reviewer of its own. In order:

1. **Check it is inside the charter's goal.** Work outside the goal is a new
   goal, and the principal opens a new item for it. Say so, and take nothing. A
   deliverable whose `branch` is `null` — an investigation run that ended in a
   report — takes no change to code at all. A fix after a report is a new goal.
   Say so, and answer questions only.
2. **Write the package.** A `packages[]` entry in `state.json`, `pending`, with
   its own file set and acceptance criterion, and a `decisions.md` entry naming
   the request and who sent it. A run that wrote `split.md` adds the package
   there too.
3. **Get the branch back.** The tree was restored at `simple-path.md`'s "End
   the run", so run its "Create the branch" again with one difference: the
   branch exists. A free checkout switches to it — `git -C <repo> switch
   crew/<goal-slug>/<deliverable-id>` — and writes `checkout_branch` from what
   the tree was on, with `checkout_restored` back to `null`. When the tree is
   already on the deliverable branch, keep `checkout_branch`: write it only
   when the switch changes branches. A held one, or a run that cut its own
   worktree the first time, cuts the worktree again at the same path from the
   existing branch — no `-b` — and registers it. On a `run.kind: review` run,
   skip the above: `run.checkout` is the review worktree. Run these inside it.
   First, `git -C <run.checkout> rev-parse --show-toplevel` must print
   `<run.checkout>`. When it does not, change nothing and escalate, because git
   would move the repo around the path.
   `<head>` is the head this round reviews: the `Head:` line of the round's
   reply file, or `run.watch.head`. Stay on `crew/pr-<n>` only when `git -C
   <run.checkout> branch --show-current` prints it **and** `git -C
   <run.checkout> merge-base --is-ancestor <head> crew/pr-<n>` exits 0. That
   keeps the commits of a killed IC. Otherwise run `git switch -C crew/pr-<n>
   <head>`, which resets a stale branch to that head. Write no
   `checkout_branch`. `/crew:review` says why the worktree never holds
   `<headRefName>`.
4. **Run `simple-path.md`'s "Dispatch the IC" through "Integrate"** on that
   package. Every rule of those sections holds, including the package's own
   `base` and the deliverable's terminal state: one with a PR stays
   `pr-opened`, and a `work-complete` one stays `work-complete`. "Integrate"
   runs in full, with one change. **Its last act is `crew-record.py
   integrate <package-id>`**, run after every integration edit, after the
   preference write-back commit, after the status sweep, after the final
   verification and after the diff write. It marks the package `integrated`. On
   a `run.kind: review` run, add `--review-head <head sha>`, read at that
   point: the same write arms the review for that head, so the record never
   holds a head that is integrated and unarmed (`/crew:review`). A goal run
   arms nothing, and `crew-record.py` exits 2 on the flag there.
5. **Push, and never before that write.** A deliverable with a PR updates it;
   open no second one. A branch with no remote, or a push the remote refuses
   again, skips the push and keeps the local head. **Set `pushed_at` only after
   a push that succeeded.** A refusal here leaves the field `null`, and you say
   so to the principal, whose request this answers. On a `run.kind: review`
   run, the push is `git push origin crew/pr-<n>:<headRefName>`. After a push
   that succeeded, run `<project-lead-dir>/scripts/crew-step.py cleanup`
   (`crew-step.md`). On a slice record whose slice another slice stacks on,
   its `say` step wakes the window session of the PR above, when that PR is
   open. Report the way the message arrived.

## A restack line

The inbox line `restack <deliverable-id> <branch> <sha>` says that the
branch of the slice below moved to `<sha>`. Get the branch back, as "A
change request" says. Then run `<project-lead-dir>/scripts/crew-step.py
restack <record-dir> <deliverable-id>`, then `cleanup` (`crew-step.md` owns
both). `restack` rebases this PR onto the branch below, or onto the default
branch after the PR below merged, and pushes. It takes no round and no gate.
On a slice record, a `rebase` word on an upper PR of a stack runs this section
too.

A conflict has one of two ends. `restack` decides which, and writes the
record and the PR comment of each end itself. You never end a conflict with
only a step entry.

- **Resolved: `ok resolve` lines and exit 0.** The script resolved the
  conflict with no model, and pushed. Name each resolved file in your next
  message to the principal, and in the ready line. When a `restack
  conflict` escalation was open, the call answered it and set `run_state`
  back to `delivered`. Write no answer for it yourself. Tell the principal
  that the restack resolved it.
- **Reported: `FAIL restack: conflict` and exit 1.** Nothing is pushed. The
  record holds a `restack conflict` escalation with `answer: null`, and
  `run_state` is `blocked`. Send the escalation's question to
  `run.principal` with SendMessage. Name the `ok ask` id when the output
  has one, as `autonomy-contract.md`'s "How to escalate" says. On a `FAIL
  comment` or `FAIL ask` line, run `restack` once more first: the rerun
  posts or asks again, and writes no second escalation. Then end.

**The answer.** A word from the principal while a `restack conflict`
escalation has no answer is its answer. Write it with `crew-record.py
<record-dir> escalation answer <index> <answer>`, and set `run_state` back to
`delivered`. Then act on it:

- The principal pushed a resolution to this branch. That push is a head
  move. Run `restack` again only when the branch is not yet on its target.
  `restack` never pushes over that push: when the local branch does not
  hold it, the call reports it as a push of a person.
- The principal said how to resolve it. That is a change request on the same
  deliverable: run "A change request", with the rebase in its package.
