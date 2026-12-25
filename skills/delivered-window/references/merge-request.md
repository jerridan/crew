# A merge request

`SKILL.md`'s table "What to read for your events" sends you here for a merge
word, a rebase word, a `conflict` line, a `dismissed` line or a set
`run.window.rebase`. `SKILL.md`'s paths hold in this file.

Only the principal can tell you to merge the PR, by an inbox line or a
message.

**Read the suite check first.** Read the `CI suite:` line of this record's
`scout.md`, or of the goal record's when this one names no suite. When the
line names a check, run `gh pr checks <pr_url>` and find that check for the
current head. Merge only when it passed. When it is missing, skipped, failed or
not finished, tell the principal which one it is, and merge nothing. In a
stack, read the check of each PR that the merge takes.

On a PR in no stack, run `gh pr merge <pr_url> --squash --delete-branch`, or the
repo's own merge method, and write a `decision` entry. The watcher then
reports the `merged` line, and `ship.md`'s "The deploy watch" says what it
does. A `rebase` word runs "Rebase onto the base" below.

**A PR of a stack merges through `gh stack merge`**, never through `gh pr
merge` alone on an upper PR. A slice record is in a stack when its
deliverable has a `pr_base`, or when another slice stacks on its slice in the
goal record's `run.slices`. Read the stack number with `gh api
'repos/<owner>/<repo>/stacks?pull_request=<n>'`, then run `gh stack merge
<stack number> --yes --<method>` in `run.checkout`. Pass the stack number,
never the PR number: `gh stack merge` reads a bare number as a stack number
first. It merges the whole stack, bottom first, in one operation, so take
the word only for the top PR of the stack. For a lower PR, answer that the
stack merges from its top PR, and merge nothing.

**A record that is no slice is in a stack when its deliverable has a
`pr_base`.** The PR below is the one on that branch, and it is another goal's.
Merge nothing while that PR is not merged. After it merged, run "Rebase onto
the base" first. The record is then in no stack, so merge as for a PR in no
stack.

## Rebase onto the base

A `rebase` word and a `conflict` line on a goal run take this section. It
needs no word from the principal and takes no go-ahead gate. A slice record's
deliverable with a `pr_base` runs `change-request.md`'s "A restack line"
instead. A record that is no slice takes this section, with a `pr_base` too. The
bottom slice of a stack has no `pr_base`, so it takes this section, as a PR in
no stack does, with the default branch as its base. Its `cleanup` after the
push wakes the window of the PR above, which then restacks.

**The rebase opens no review round.** It writes no `run.rounds` entry and
runs no plan review, no `arm-review` and no skeptical review. Its push is in
`run.window.own.pushes`, so its echo starts no session.

**A set `run.window.rebase` takes this section before any other work of the
session.** It means that a kill stopped an earlier rebase. A rebase that is
still open blocks every branch switch.

1. **End an open rebase, then get the branch back.** When `run.window.rebase`
   is set and a rebase is in progress in `run.checkout`, run
   `git rebase --abort` there first. Then get the branch back, as
   `change-request.md`'s "A change request" says. On a record that is no
   slice, with a `pr_base`, read the state of the PR below with
   `gh pr view <pr_base> --json state`. When it is `MERGED`, run
   `gh pr edit <pr_url> --base <default-branch>`, then `crew-record.py
   <record-dir> deliverable <id> set pr_base null`. The base is the PR's
   `baseRefName` (`gh pr view <pr_url> --json baseRefName`). The remote is
   `origin`, or else the only remote.
2. **Recover a stopped rebase.** When `run.window.rebase` is set and the
   local head is not the remote head, run `git reset --keep
   <run.window.rebase.from>`. Keep its `remote` as the lease below.
3. **Read the remote head** with `git ls-remote <remote>
   refs/heads/<branch>`, then run `git fetch <remote> <base> <branch>`. The
   remote head is a push of a person when the three conditions of
   `crew-step.md`'s "A push of a person" hold, with `run.window.rebase.remote`
   in place of `run.window.restack.remote`. Never overwrite it. Run `git
   merge --ff-only <remote>/<branch>` first. When that fails, ask as step 6
   says.
4. **Record the start.** Unless step 1 found it set, write
   `run.window.rebase` with `crew-record.py <record-dir> run set
   window.rebase '{"from": "<local head>", "remote": "<remote head or
   null>", "base": "<base>", "at": "<now>"}'`.
5. **Rebase** with `git rebase <remote>/<base>`. When the branch is already
   on the base, rebase and push nothing: go to step 8. On a record that is no
   slice, with a `Stacks on:` line in `charter.md`, run `git rebase --onto
   <remote>/<base> <deliverable base>` instead, where `<deliverable base>` is
   the deliverable's `base` field. The PR below can be squashed or rebased, and
   a plain rebase would then replay its commits too.
6. **Resolve each conflict with both sides kept, then check every new
   head.** When the rebase stopped on a conflict, edit each conflicted file
   so that the change of the base and the change of this PR both stay, then
   `git add` it and run `git rebase --continue`. Then run the checks of
   `crew-step.md`'s "The checks" on the new head, with this record's
   `scout.md`. Run them also when the rebase applied with no conflict: a
   clean rebase can break the suite too. Without a `CI suite:` check, a head
   that no suite ran is never pushed. **Ask, and push nothing**, when a file
   needs a choice between the two sides, when a file is binary or deleted on one side, or when a check
   fails. Run `git rebase --abort`, or `git reset --keep
   <run.window.rebase.from>` after a finished rebase. Write
   `crew-record.py <record-dir> escalation add "rebase conflict"
   "<question>"` and `run state blocked`, and send it as
   `autonomy-contract.md`'s "How to escalate" says. The question names each
   conflicted file with the line ranges of this PR's hunks, or its cause,
   and the two answers: resolve it by hand and push, or say how to resolve
   it. For a failed check on a clean rebase, the question names the failed
   command and its output. Set `run.window.rebase` to `null`, and end.
7. **Push.** Write the new head to `run.window.own.pushes` first. Then run
   `git push --force-with-lease=<branch>:<run.window.rebase.remote>
   <remote> <branch>`. A `null` remote head is an empty lease value. A
   refused push means that a person pushed during the rebase. Run `git
   reset --keep <run.window.rebase.from>`, then this section again from
   step 3. After the push, run `<project-lead-dir>/scripts/crew-step.py
   cleanup` (`crew-step.md`).
8. **Close it.** On a record that is no slice, with a `Stacks on:` line, first
   write the sha of `<remote>/<base>` as the deliverable's `base`: the next
   rebase and the final diff read it. Set `run.window.rebase` to `null`. Write
   a `decision` entry that names the base, the new head and each resolved
   file. Tell the principal in one line that the run rebased the PR, with the
   resolved files. Under an orchestrator, send it a new ready line for the new
   head, in the form of `orchestrator-report.md`'s "The ready line".

**The answer.** A word from the principal while a `rebase conflict`
escalation has no answer is its answer. Write it with `crew-record.py
<record-dir> escalation answer <index> <answer>`, and set `run_state` back to
`delivered`. When the principal pushed a resolution, that push is a head
move: run this section again only when the PR still conflicts. When the
principal said how to resolve it, that is a change request: run
`change-request.md` with the rebase in its package.

## A conflict line

On a goal run, a `conflict` line runs "Rebase onto the base". On a review
run, it is a notice: tell the principal in one line that the PR conflicts
with its base. Never push to the colleague's branch. The check before an
APPROVE post stays as `skills/review/references/github-review.md` says.

## A dismissed line

A `dismissed` line says that a push dismissed the approval of a person. On a
review run it is a notice. On a goal run, ask that reviewer for the approval
again. It opens no round and takes no gate.

1. **Read `mergeable` first** with `gh pr view <pr_url> --json mergeable`.
   Read `UNKNOWN` again as `github-review.md`'s rule for `mergeable` says.
   On `CONFLICTING`, run "Rebase onto the base" first, or `change-request.md`'s
   "A restack line" for a slice record's deliverable with a `pr_base`. Ask after
   its push.
2. **Skip a reviewer who approved the current head already.** Their latest
   review in `gh api repos/<owner>/<repo>/pulls/<n>/reviews` is `APPROVED`,
   with `commit_id` equal to the head.
3. **Name the reason.** The line names the push that dismissed the approval.
   When that sha is in `run.window.own.pushes`, the `decision` entry of that
   push gives the reason, such as the conflict rebase. Otherwise the reason
   is a push by its author.
4. **Ask where the review was asked for.** With a `Review request` section
   in the standing instructions (`<project-lead-dir>/SKILL.md`'s "Standing
   instructions"), run its steps. With none, post one `gh pr comment
   <pr_url>` that names each reviewer with `@<login>`, the push, the reason,
   and asks for the approval again. Then run `gh pr edit <pr_url>
   --add-reviewer <login>` for each one.
5. **Tell the principal in one line** whom the run asked again, and why.
