# crew-step.py

`scripts/crew-step.py` runs the fixed command sequences of a project lead in
one call each. This file owns its command line, its step lines, its evidence,
its exit codes and the step entry each subcommand writes to the record. The path files say when to run each subcommand and what
you judge afterwards. They point here for everything else.

The script judges nothing. It prints what it ran and what it found. You read
the lines, then you decide.

Run it as `<project-lead-dir>/scripts/crew-step.py <subcommand> <record-dir>
...`. It finds `crew-record.py` and `spend.py` beside itself, and
`crew-orch.py`, `launcher.py` and `crew-usage.py` in
`../../orchestrator/scripts/`. Python 3 standard library only.

## Output and exit codes

Each step prints one line:

```
ok <step>: <detail>
FAIL <step>: <detail>
ask <step> <name>: <text>
```

A `FAIL` detail carries the failed command's own error text. An `ask` line
names a question the script cannot answer. You answer it.

Evidence follows the step lines. Each block opens with a line `--- <name>`.
The markers are `--- log`, `--- stat`, `--- untracked`, `--- criterion`,
`--- tests`, `--- suite`, `--- red`, `--- pattern`, `--- compactions`,
`--- deliverable branch`, `--- listeners`, `--- rebase`, `--- verify`, `--- results` and,
with `verify --diff`, `--- diff`.

| Exit code | Meaning |
|---|---|
| 0 | every step passed |
| 1 | a step failed |
| 2 | a usage error: a missing argument, or a flag combination this file forbids |

**Every criterion, test, suite and gate command runs through
`bounded-run.py`**, in the same directory. It ends each process of the
command, and its first lines say when and how. When it stopped the command,
the `FAIL` line says `exit 124, stopped: <reason>`.

**The `work-tree` step** prints only on a failure, in `branch`, `verify` and
`restack`. A path passes when `git -C <path> rev-parse --show-toplevel` prints
that path. The line is `FAIL work-tree: <path> is not the top level of its own
work tree, so git there can act on the repo around it. Nothing was changed in
it`.

A step that writes the record prints a `record` line. It carries one line per
`crew-record.py` call, with the call's subcommand as the detail.

Every `state.json` write is a `crew-record.py` call. The script writes
`worktrees.json` itself. `park` writes its prompt file and its log too.

## The step entry

Each subcommand adds one entry to the step log, `run.steps`
(`record-format.md`'s `steps` row), named for the subcommand. It writes the
entry in the `crew-record.py` call that makes its last record write, once
the work of its step passed.

- `verify` writes its entry on a pass and on every fail after it parsed its
  arguments. A missing worktree entry under `--ic-branch` is such a fail.
- `hand-over` writes its entry before the watcher starts. `park` writes it in
  its `run set park` call, and `unpark` in its `run set park null` call. So a
  later failure can exit 1 with the entry written: the watcher start, the
  start of the park helper, or the waiter stop or the orchestrator write of
  `unpark`.
- `restack` writes its entry on a pass and on a conflict. On a conflict it
  writes the entry in the one call that writes the escalation.
- `close` writes its entry in its last write, when every close step passed.
- No entry is written on a usage error (exit 2), a failed launch check, a
  failed `branch`, a refused push or PR in `hand-over`, a failed `cleanup`,
  a `slices` call with a `FAIL` line, or an `unpark` with no park.

| Subcommand | `detail` |
|---|---|
| `launch-check` | the path of the base that passed |
| `branch` | `<deliverable-id> <branch>` |
| `verify` | `<package-id> pass` or `<package-id> fail`. Then `, suite in CI (<check>)` when the suite was left to CI, or `, no suite` when no suite ran, or nothing when the suite ran. Then `, pattern <regex>: <n> hits` with `--pattern`, with `not run` in place of the count when no diff ran |
| `hand-over` | `<deliverable-id> <pr-url>`, or `<deliverable-id> local`. It writes no separate `cleanup` entry |
| `cleanup` | `<deliverable-id>` |
| `slices` | `<n> slice records`, in the goal record |
| `restack` | `<deliverable-id> <head12> onto <target>`, then `, resolved <file>[, <file>]` when the resolution resolved a conflict, or `<deliverable-id> conflict` |
| `close` | `<word> <deliverable-id>` |
| `park` | the `--reason` value |
| `unpark` | the `--by` text, or `null` |

## launch-check

```
crew-step.py launch-check <record-dir>
```

Run it once, at the preference sweep. It runs the three checks of
`autonomy-contract.md`'s "The launch checks" and prints each result. Exit 1
means `base` or `remote` failed. The `gh-stack` check never fails the call.

| Step | What it does |
|---|---|
| `base` | Probes `<record-dir>` with `worktree add --detach`, `status` and `worktree remove --force` of the probe path. It removes the probe after every `add` that passed. On a refusal it probes `<run.repo>/.claude/worktrees/crew/<goal-slug>` the same way, then runs `git check-ignore -v` on it. No output from `check-ignore` fails that base. The step fails only when both bases fail. |
| `remote` | Passes when `git -C <run.repo> remote` prints a line. |
| `gh-stack` | Runs `gh stack --version` in `run.repo`. It prints `ok gh-stack: <version>`, or one line `ask gh-stack: gh stack is not installed (<error>). ...` that names the install command. |
| `record` | Writes `run.worktree_base` for the base that passed, `run.gh_stack`, and the step entry when `base` and `remote` passed, in one call: `ok record: run set worktree_base, run set gh_stack, step launch-check`. With no base, it writes `run.gh_stack` alone. It writes no `decisions.md` entry. |

The `--force` of this probe is the only `--force` the script uses.

When the fallback base passed, it prints one line `ask collect: <text>`. The
repo's test command must not collect files under `.claude/`. You answer it.

The script writes no `escalations` entry.

## branch

```
crew-step.py branch <record-dir> <deliverable-id> [--branch <name>] [--held]
    [--start-point <ref>] [--territory <slug>=<ic-name> ...]
```

Run it after the split. It creates the deliverable's branch and, with
`--territory`, the territory worktrees.

| Flag | What it does |
|---|---|
| `--branch <name>` | The deliverable branch name. The default is `crew/<goal-slug>/<deliverable-id>`. Territory branches keep crew's names whatever this says. |
| `--held` | Marks the checkout as held by another run. The script also treats it as held when the current branch starts with `crew/` and carries another goal slug. |
| `--start-point <ref>` | The start of the held case's branch. The default is `origin/HEAD`. |
| `--territory <slug>=<ic-name>` | Cuts `<run.worktree_base>/worktrees/<slug>` on branch `crew/<goal-slug>/<slug>` from the head of `run.checkout`. Repeat the flag for each territory. Only the resume of an older full-path record passes it (`full-path.md`). |

| Step | What it does |
|---|---|
| `work-tree` | Checks `run.repo` before `held`. After `exists`, and before the first record write, checks each held or territory path that `git worktree list` names. When git still lists a deleted worktree, run `git worktree prune` in `run.repo`, then `branch` again. |
| `held` | Decides free or held. |
| `start-point` | Names the start point, held case only. With no flag and no `origin/HEAD`, it prints `FAIL start-point` and cuts nothing. |
| `exists` | Fails when git holds the branch or a worktree path and the record does not name it. Nothing is written. |
| `switch` | Free case: `switch -c <name>` in `run.repo`. Held case: `worktree add <run.worktree_base>/worktrees/<deliverable-id> -b <name> <start-point>`, which never switches the shared checkout. |
| `worktree` | One line per territory. The detail is the slug, or the deliverable id for the held checkout. |
| `record` | Writes the deliverable entry, `run.checkout`, the `worktrees.json` entries and the step entry. |

The record fields:

- The deliverable entry holds `id`, the branch, the head sha as `base`,
  `state: pending`, `pr_url: null` and `checkout_branch`. In the free case
  `checkout_branch` is the branch read before the switch, or `null` when
  detached. In the held case it is `null` and `checkout_restored` stays
  `null`.
- `run.checkout` is `run.repo` in the free case. In the held case it is the
  new worktree.
- A held checkout gets a `worktrees.json` entry keyed by the deliverable id.
  Each territory gets one keyed by its IC name. An entry holds `worktree`,
  `branch`, `session_ids` and `orphaned`. `session_ids` starts as
  `[$CLAUDE_CODE_SESSION_ID]`, and `orphaned` is `false`.
- Each package whose `territory` is a given slug gets `ic_name` set.

**A slice that stacks on another.** On a slice record whose slice has a
`stacks_on`, the call cuts the branch from the branch of the slice below.
`--territory` or `--start-point` with such a slice is a usage error, exit 2.
Three steps change or join:

| Step | What it does |
|---|---|
| `below` | `ok below: <lower-branch>, the branch of slice <id>`, or `FAIL below: the slice <id> has no branch yet: run it first`. |
| `switch` | Free case: `switch -c <name> <lower-branch>`. Held case: `worktree add <path> -b <name> <lower-branch>`. |
| `stack` | Registers both branches in one local `gh stack` stack, bottom to top: `ok stack: gh stack init --base <trunk> <lower> <name>`, or `ok stack: gh stack add <name>, on <lower>` when the slice below is itself stacked. `ok stack: already done` on a rerun. `FAIL stack: <error>`, or `FAIL stack: no <remote>/HEAD names the trunk`. |

The deliverable entry gets `base`, the head of the branch below, and
`pr_base`, the branch below. A parallel slice record gets `pr_base: null`.

**A slice whose slice below changed** (`plan-review.md`'s refactor-first
slice). When the recorded `pr_base` is not the branch below now, the call
cuts the branch again on the branch below, with `switch -C`, and prints `ok
stacks: <name> cut again on <lower>` and the record line of the new `base`
and `pr_base`. It refuses a branch that has a PR or commits past its `base`:
`FAIL stacks: <id> has a PR, and cannot move onto <x>`, or `FAIL stacks:
<id> has commits past its base, and cannot move onto <x>`.

**A rerun finishes the job.** The script writes each record entry before the
git step it records. A rerun treats a resource as done when the record names
it and git holds it, on the recorded branch and path. That step prints
`ok <step>: already done`. A resource the record names and git lacks is
created. A resource git holds and the record does not name is `FAIL exists`.

So a rerun with `--territory` flags, after the deliverable entry and branch
exist, cuts only the territories.

## verify

```
crew-step.py verify <record-dir> <package-id> [--repo <path>]
    [--criterion <cmd>] [--tests <cmd>]
    [--suite <cmd> [--local-suite] | --no-suite] [--timeout <s>]
    [--red <sha>] [--pattern <regex>] [--ic-branch] [--diff]
```

Run it once per package, before you read the diff. It reads the package's
`base` and `file_set` from `state.json`. It runs every check and exits 1 when
any failed, so one call gives the whole picture for one fix round. A `FAIL
work-tree` is the exception: no check runs after it.

| Flag | What it does |
|---|---|
| `--repo <path>` | The checkout of every check. The default is `run.checkout`. |
| `--criterion <cmd>` | Runs the command at HEAD in the checkout. Prints its exit code and the last 40 lines of output. A non-zero exit fails. |
| `--tests <cmd>` | The same, for the tests of the changed code, as `ic-contract.md`'s "Run your package's tests, never the suite" defines them. |
| `--suite <cmd>` | The same, for the repo's suite, with no time limit. It does not run when the `CI suite:` line of `scout.md` names a check. `restack`'s "The checks" says which `scout.md` the call reads. |
| `--local-suite` | Runs the `--suite` command with the memory rule off, also when `CI suite:` names a check. Without `--suite` the exit code is 2. |
| `--timeout <s>` | The time limit in whole seconds of the criterion, of the red check and of `--tests`, each. The default is 600, and 0 means no limit. |
| `--no-suite` | Prints `ok suite: no suite`. With no `--criterion` and no `--tests`, the call runs no command. |
| `--red <sha>` | Runs the red-commit check. It needs `--criterion`, and without it the exit code is 2. |
| `--pattern <regex>` | Greps every line of the diff from the deliverable's `base` to HEAD. |
| `--ic-branch` | Puts every check in the IC's worktree and checks its branch. |
| `--diff` | Prints the whole diff after the step lines. Without it the call prints no diff body. |

| Step | What it does |
|---|---|
| `work-tree` | Checks the checkout of every check, before `clean-tree`. On a failure no other step runs, and the step entry says `fail`. |
| `clean-tree` | Reads `status --porcelain` by the definition in `simple-path.md`'s "Verify before you believe". A tracked change fails. An untracked file in the file set fails. An untracked file outside it prints under `--- untracked` and never fails. |
| `log` | Prints `log --oneline <base>..HEAD` under `--- log`, and `diff <base>..HEAD --stat` under `--- stat`. |
| `diff` | Writes `diff <base>..HEAD` to `<record-dir>/diffs/<package-id>-verify.patch` and prints `ok diff: <path> (<n> lines)`. A write that fails is `FAIL diff`. |
| `file-set` | Lists the files of the diff against the file set. A file outside the set fails and the line names it. |
| `ic-branch` | Runs with `--ic-branch` only. Fails when the worktree's current branch differs from the branch of the `worktrees.json` entry of the package's `ic_name`. It also prints every commit on `run.checkout`'s branch since the deliverable `base` under `--- deliverable branch`, and never fails on them. |
| `criterion` | Runs with `--criterion`. Evidence under `--- criterion`. |
| `tests` | Runs with `--tests`. Evidence under `--- tests`. |
| `suite` | Runs with `--suite` or `--no-suite`. Evidence under `--- suite`. `ok suite: CI runs it (<check>)` when CI runs the suite. |
| `red` | Runs with `--red`. Evidence under `--- red`. |
| `pattern` | Runs with `--pattern`. Prints the hit count and every hit under `--- pattern`. It never fails on a hit. |
| `compactions` | Prints every `run.compactions` entry whose `agent` equals the package's `ic_name`. It prints each entry with `agent: null` as the project lead's own. It prints `ok compactions: none` when there are none. It never fails. |

**`--ic-branch` and `--repo`.** With `--ic-branch`, the IC's worktree is the
checkout of every check above, the diff and the criterion included. A
`--repo` that differs from that worktree is a usage error, exit 2.

**The red check.** It needs a clean tree first. It runs `switch --detach <sha>
-q`, runs the criterion, and requires a non-zero exit. A criterion that exits
0 at the red commit is `FAIL red`. So is a criterion that a limit stopped
there, because it proves nothing. It then runs `switch -q <branch>`, always,
even when the criterion or an earlier step failed. It checks the tree again
just before the detach, after the criterion and the suite ran at HEAD. A dirty
tree at that point is `FAIL red: dirty tree before the switch`, and no switch
happens. A change the criterion makes at the red commit is named in the `red`
detail and evidence, and the switch back discards it, so it never reaches the
branch. In a repo that builds before it tests, put the build in
`--criterion`, so the build runs at the red commit too.

**The red check result.** When the criterion ran at the red commit, the call
appends its result to the package's `red_checks`: `failed` for a non-zero
exit, `passed` for exit 0. It prints no extra line when the write passes. When
the write fails, it prints `FAIL record: red result: ...` and exits 1. A check
that ran no criterion, or whose criterion a limit stopped, appends nothing.
`record-format.md` owns the field.

**The diff stays in a file.** The call prints no diff body. Read the patch
file named on the `ok diff:` line when you need the diff, with `Read` and a
line range. With `--diff`, the script also prints `--- diff` and the full
`diff <base>..HEAD` after every step line and every other evidence block, as
the last block. It prints no word on the diff's content. It writes no
`decisions.md` entry, and no state field except its step entry.

## hand-over

```
crew-step.py hand-over <record-dir> <deliverable-id> --body <file> --title <t>
crew-step.py hand-over <record-dir> <deliverable-id> --local
```

Run it once, after you wrote the body file and `handover.md`
(`crew:delivered-window`'s "The hand-over" owns the file). Make every other
record write of the hand-over before this call, and write nothing to the record
after it: its last step starts the watcher. The PR URL is not in `handover.md`:
a window session reads it from `state.json`. Without `handover.md`, the call
prints `FAIL handover: ...`, pushes nothing, opens no PR and starts no watcher.
`--local` needs no file. `--body` and `--title` open a PR that is ready for
review. The charter line `PR: draft` opens it as a draft instead. `--local`
ends the run with no push and no PR. The script never writes, edits or reads
the body for its content.

It runs these steps in order and stops at the first `FAIL`, except `orch`,
`watch`, `spend` and `worktree-remove`:

| Step | What it does |
|---|---|
| `conflict` | Before the push, and skipped with `--local`. The base is the deliverable's `pr_base`, else the remote's default branch (`refs/remotes/<remote>/HEAD`, else `git ls-remote --symref <remote> HEAD`). It fetches the base, then runs `git merge-tree --write-tree --name-only <remote>/<base> <branch>`. `ok conflict: none with <remote>/<base>`. A conflict stops the call before the push and the PR: `FAIL conflict: <branch> conflicts with <remote>/<base> in <files>; rebase the branch onto <remote>/<base>, then run hand-over again`. Rebase the branch, run the checks of "The checks" (under `restack`) on the new head, then run `hand-over` again. A fetch or an `ls-remote` that fails is the push's failure: `FAIL push: git fetch ...`, with its escalation line ("A failed push or PR"). |
| `push` | `git push -u <remote> <branch>` in `run.checkout`. The remote is `origin`, or else the only remote. Two remotes and no `origin` is `FAIL push: no origin`. Skipped with `--local`. |
| `pr` | `gh pr create [--draft] --title <t> --body-file <file> --head <branch> [--base <pr_base>]`. `--base` is there only when the deliverable holds a `pr_base`. `--draft` is there only when `charter.md` holds the line `PR: draft`. It reads the URL from the output. An open PR on the branch is reused, with the detail `already open <url>`, so a rerun after a failed `deliver` write opens no second PR. Skipped with `--local`. |
| `link` | Runs when the deliverable holds a `pr_base`. It first records `pr_url` (`ok record: deliverable <id> set pr_url`), then runs `gh stack link <lower-url> <url>`: `ok link: <url> on <lower-url>`. On a slice record, `<lower-url>` is the PR of the slice below. On any other record, it is the open PR on the `pr_base` branch. A PR of a fork does not count. `FAIL link: the slice below has no PR`, `FAIL link: no open PR on <pr_base>, or gh cannot tell` or `FAIL link: gh stack link <a> <b>: <error>` stops the call with the PR open and the deliverable not `pr-opened`. A rerun reuses the PR and tries the link again. |
| `deliver` | `crew-record.py deliver <id> pr-opened --pr-url <url>`, or `work-complete` with `--local`. The state is `pr-opened` whether the PR opened ready or as a draft. The call arms no review. |
| `goal` | A slice record only: `crew-record.py <goal-record-dir> slice reconcile`, the one write into the goal record (`record-format.md`'s "A goal with slices"). `ok goal: delivered, every slice handed over`, `ok goal: <k> of <n> slices handed over`, or `FAIL goal: <error>`. |
| `orch` | Runs when `run.orchestrator` is set and a PR opened: `crew-orch.py --orch <name> item <item> pr <url>`, then `stage <item> pr`. A failed call prints `FAIL orch: <its error>` and the sequence goes on. |
| `watch` | The last step, after the `cleanup` steps. It runs when a PR opened: `window-watch.py start <record-dir>`. The watcher polls and queues every event, and starts a window session for each burst. A live watcher makes the line `ok watch: already running`. A failure prints `FAIL watch: <its error>` and the sequence goes on. Skipped with `--local`, and with no PR. |
| `spend`, `listeners`, `worktree-remove`, `say`, `restore` | The `cleanup` steps below. They run before `watch`. |

**A failed push or PR.** The script reads `escalations` for the entry with
trigger text `launch check 3: no remote`, or the text of an older record,
`launch check 3 (trigger 6): no remote`. It prints `FAIL push:
<git's error>` or `FAIL pr: <gh's error>`, then one line `escalation:
<its answer>`, `escalation: unanswered` or `escalation: none`. It runs nothing after that. You act on
the answer. A second call after a push that passed and a `gh` failure pushes
again, which changes nothing, and goes on.

**A rerun after `deliver`.** On a deliverable already `pr-opened` or
`work-complete`, or on one that an old record holds in its old name
(`record-format.md`'s deliverable `state` row), the script skips `push`, `pr`
and `deliver` with `ok <step>: already done`, and runs no `conflict` step. It
does not rearm the review. It runs `orch` again, because both `crew-orch.py`
calls are idempotent. It runs `watch` again too, which starts no second
watcher, and then the cleanup steps.

The exit code is 1 when any step failed, including `orch`, `watch`, `spend`
and `worktree-remove`.

## cleanup

```
crew-step.py cleanup <record-dir> <deliverable-id>
```

Run it to finish a round that pushed to an open PR, and `hand-over` runs the
same steps. It changes no deliverable state. It runs every step, and exits 1
when any failed.

| Step | What it does |
|---|---|
| `spend` | `spend.py <record-dir> <run.checkout> --write`. A failure prints `FAIL spend: <error>` and the sequence goes on. |
| `listeners` | Prints `lsof -iTCP -sTCP:LISTEN` under `--- listeners`. The script kills nothing. |
| `worktree-remove` | Removes each worktree that `worktrees.json` names, then deletes that entry. IC worktrees go first and the deliverable checkout goes last. Each removal runs against `run.repo` and never passes `--force`. The line is `ok worktree-remove: <path>`. A refusal prints `FAIL worktree-remove: <path>: <git's message>`, keeps that entry, and goes on to the next. A path not in `worktrees.json` is never touched. A run with no file removes nothing. |
| `say` | A slice record only. When a slice stacks on this one and its PR is open, it wakes that PR's window session with `window-watch.py say <upper-record-dir> --from <this goal slug> "restack <upper-deliverable-id> <this-branch> <head sha>"`. The lines: `ok say: <upper id> <line>`, `ok say: <upper id>: already said` when the upper inbox holds the line, `ok say: skipped, no slice stacks on this one`, `ok say: skipped, <upper id> has no open PR`, or `FAIL say: <error>`. |
| `restore` | With a `checkout_branch` and a clean tree, runs `switch <checkout_branch>` in `run.repo` and writes `checkout_restored: true`. With a dirty tree, writes one sentence that names why as `checkout_restored`. A failed switch writes the sentence `switch to <checkout_branch> failed: <error>` and fails the step. When that write fails too, the `FAIL restore` line says that `checkout_restored` was not recorded. With `checkout_branch: null`, it does nothing. When `run.repo` fails the check of the `work-tree` step, the line is `FAIL restore: <the work-tree text>`, and it writes no `checkout_restored`. |

## close

```
crew-step.py close <record-dir> [--word deployed|no-deploy|merged|principal]
```

It closes a goal run whose work shipped: the watcher runs it on a burst that
holds only the deploy's ship words, and a window session runs it on the word
in any other burst (`crew:delivered-window`'s `references/ship.md`). `--word`
names the word: a `deployed` or `no-deploy` line, a `merged` line under
`Deploy: none`, or the principal's word.

It is a usage error, exit 2 with no write, on a `run.kind: review` record,
on a record with no single deliverable, on a word other than those four, and
on a first call with no `--word`. A first call with a word other than
`principal` needs `run.window.merged_seen`. A rerun with a `--word` that
differs from the recorded word is a usage error too.

Its progress is `run.window.close` (`record-format.md`). The first call
writes it with the word. Each step that passes appends its name to `done`.
The first step that fails prints its `FAIL` line, writes `failed`, and stops
the call with exit 1: no later step runs, and no later write lands. When the
write of `failed` fails, the call prints `FAIL close: the failure of <step>
was not recorded: <error>`. A close that the watcher ran and that stopped with
no `failed` gets its `failed` from the watcher (`crew:delivered-window`'s
`references/ship.md`). A rerun
clears `failed`, prints `ok <step>: already done` for each step in `done`,
and runs the rest. After the close, a rerun prints `ok close: already done`
and makes no call.

| Step | What it does |
|---|---|
| `stage-merged` | With `run.orchestrator`, a `merged_seen` and no `run.window.merged_stage_at`: `crew-orch.py stage <item> merged`, then writes `run.window.merged_stage_at`. Otherwise `ok stage-merged: skipped, <reason>`. |
| `ship` | `crew-record.py ship`. It sets `run_state: complete` and stamps `completed_at`. |
| `stage-shipped` | With `run.orchestrator`: `crew-orch.py stage <item> shipped`. |
| `issues` | With a `merged_seen`, for each `Issue: <owner>/<repo>#<n>` line of `charter.md`: `gh issue view <n> --repo <owner>/<repo> --json state -q .state`, then `gh issue close <n> --repo <owner>/<repo> --reason completed --comment "Done in <pr_url>."` only when the state is `OPEN`. One line names each issue, closed or already closed. Every line that starts with `Issue:` counts: a value that is not exactly `<owner>/<repo>#<n>`, text after the reference included, fails the step with `FAIL issues: the Issue line <value> is not <owner>/<repo>#<n>`. On a slice record, only the last slice in the goal record's `run.slices` closes an issue: every other slice prints `ok issues: skipped, not the last slice`. |
| `spend` | `spend.py <record-dir> <run.checkout> --write --results`. An exit 1 after `written to state.json` is a failed result read only: the step passes, and each `FAIL results:` line prints under `--- results`. |
| `listeners` | Prints `lsof -iTCP -sTCP:LISTEN` under `--- listeners`, then reads the working directory of each listening process. A process whose real working directory is in `run.checkout`, `run.repo`, a `worktree` of `worktrees.json` or the record dir is the run's, except the process that runs `close` and its parents, which include the session that called it. A Claude Code session is not the run's either: the step reads each listener's args with `ps -o pid=,args=` and skips a process whose program, the base name of its first argument, is `claude`. Every Claude Code session listens on TCP, and an orchestrator or another session often works in the repo, but a session is not a server to stop. With none of the run's, the step passes. With any, it prints `FAIL listeners: <n> processes the run started still listen: pid <pid> <command> (cwd <dir>); ...` and fails. A rerun after a `listeners` failure writes `run.window.close.listeners_told` with the clear of `failed`, and its `listeners` step passes: the session of that failure was told. The step kills nothing. `cleanup`'s `listeners` step stays a print. |
| `worktrees` | The `worktree-remove` step of `cleanup`, then `ok worktrees: done`. A refusal prints `FAIL worktrees: <the worktree-remove failure>`. |
| `say` | The `say` step of `cleanup`, on a slice record. Otherwise `ok say: skipped, not a slice record`. |
| `restore` | The `restore` step of `cleanup`. |

The last write sets `run.window.close.ended_at` and writes the step entry, in
one call. `ship` comes before `spend`, so `spend.transcript.measured_at`
lands after `completed_at`.

## slices

```
crew-step.py slices <goal-record-dir>
```

Run it once on a goal record whose `plan` step says `slices` (`slices.md`).
A record with no `run.slices` is a usage error, exit 2. For each slice, in
order, it creates the slice record `<record-root>/<goal-slug>-<slice-id>/`:
copies of `charter.md`, `scout.md`, `spec.md`, `split.md` and
`decisions.md`, with the line `Slice: <slice-id> of the goal record
<goal-record-name>.` at the end of the charter, then one `crew-record.py` call.
`<goal-record-name>` is the directory name of `<goal-record-dir>`. The call
runs `init` with the goal record's `run.path`, writes that name to `run.goal`,
writes `run.slice`, and each of `run.repo`, `run.standing_instructions` and
`run.principal` that the goal record holds, adds the slice's package, and
writes the `plan` step `simple`. With `run.orchestrator`, the slice record
gets `run.orchestrator` with the item `<goal item>-<slice-id>`, and an empty
`run.session_ids`. Otherwise `run.session_ids` holds this session.

| Line | Meaning |
|---|---|
| `ok copy: <name> absent in the goal record` | a plan file the goal record lacks |
| `ok record: slice <id>` | the record call passed |
| `ok slice: <id> <slice-record-dir>` | the slice record exists |
| `ok slice: <id>: already done` | a rerun found it |
| `FAIL exists: <dir> holds another record` | the directory holds no record of this slice |
| `ok stacks: <id> waits for <new id>` | a rerun after `slice add --below`: the slice now stacks on the new slice |
| `FAIL stacks: <id> has a PR or commits, and cannot move onto <new id>` | the same rerun, on a slice that cannot move |
| `ok record: step slices` | the last line, only when no line failed. `ok record: step slices: already done` on a rerun |

A rerun creates nothing twice, and finishes a partial run. Exit 1 means a
line failed.

## restack

```
crew-step.py restack <record-dir> <deliverable-id>
```

Run it in the window session of an upper slice of a stack, after the PR
below changed (`crew:delivered-window`'s "A restack line"). A record that
is no slice stacked on another slice is a usage error, exit 2. It runs these
steps in order and stops at the first `FAIL`:

| Step | What it does |
|---|---|
| `work-tree` | Checks `run.checkout`. |
| `branch` | `ok branch: <branch> in <checkout>`. `FAIL branch: <branch> is not checked out in <checkout>: get the branch back first`, or `FAIL branch: dirty tree in <checkout>`. |
| `below` | `ok below: <lower-branch>, slice <id>`, or `ok below: <lower-branch> merged, onto <trunk>` when the PR below merged. |
| `stack` | The `stack` step of `branch`, which registers the stack again when the local catalog lacks it. |
| `remote` | `git ls-remote` reads this branch's head on the remote, not the remote-tracking ref, which can be stale. A branch that the remote does not have has no remote head, which the record holds as `null`. `FAIL remote: git ls-remote ...` stops the call before any rebase. No `ok` line. |
| `restack` | "A push of a person" below: when the remote head is not on this branch, the call takes the report before any rebase. |
| `record` | Before the rebase, unless a restack that a kill stopped is in the record: `run.window.restack` gets `from`, `lower`, `remote` and `target`, and `null` in `resolved`, `verified` and `comment`. `ok record: run set window.restack from, lower, remote and target`. |
| `rebase` | `gh stack rebase --downstack --no-trunk`, or `gh stack rebase --downstack` when the PR below merged. It moves this branch and the branches below it, never a branch above. `ok rebase: <branch> onto <target>, <head12>`, or `ok rebase: already on <target>`. |
| `resolve` | Only on a conflict. "The resolution" below. One `ok resolve: <file> (<n> hunks)` line for each file it resolved, after the rebase completed. `<n>` counts the changed regions of both sides that it kept. |
| `verify` | Only after a resolution. "The checks" below. `ok verify: <suite or gate> <command>` for each command that ran. `ok verify: CI runs the suite (<check>)` when CI runs it. `FAIL verify: ...` takes the report, with the output under `--- verify`. No `ok verify` line prints when the check failed because no `Suite:` command exists. |
| `restack` | When the rebase did not complete: `gh stack rebase --abort`, then `FAIL restack: conflict, <branch> onto <target>; the rebase is aborted and every branch is as it was`, with the rebase output under `--- rebase`. A failed check prints `FAIL restack: conflict, <branch> onto <target>; the resolution failed its check, and every branch is as it was`. Then "The report" below. |
| `record` | Writes the new head to `run.window.own.pushes`, before the push. After a resolution, the same call writes `run.window.restack.verified`. |
| `push` | `git push --force-with-lease=<branch>:<the remote head before the rebase> <remote> <branch>`: only this branch. With no remote head, the lease is `<branch>:` with an empty value, which refuses the push when the remote branch exists. `ok push: <branch> to <remote>`, or `ok push: already done`. |
| `base` | After the PR below merged: `gh pr edit <url> --base <trunk>` when the PR's base is not the trunk, `ok base: <url> on <trunk>`, then `deliverable <id> set pr_base null`. |
| `comment` | Only after a resolution: one `gh pr comment` on this slice's PR. It names the resolved files, and says that the change of the PR below and the change of this PR are both kept. `ok comment: <comment url>`. |
| `say` | The `say` step of `cleanup`, for the slice above this one. |
| `record` | `ok record: step restack`. The same call sets `run.window.restack` to `null`. It also answers each `restack conflict` escalation that has no answer, with `resolved by a restack rerun at <head12>`, and sets `run_state` from `blocked` to `delivered` when no other escalation has no answer. The line then adds `, answered escalation <index>[, <index>]` and `, run_state delivered`. |

The rebase, the continue and the abort go through `gh stack`. The push does
not, because `gh stack push` pushes every branch of the stack.

### The resolution

At each stop of the rebase, the script reads the conflicted files. It
resolves them only when the stop is a commit of this slice's own branch, and
only when every file is in the safe class. A file is in the safe class when
all of these hold:

- Each of its three stages exists, at one path, with one regular file mode.
  So a file added on both sides, a delete/modify, a rename and a mode change
  are outside it.
- No stage is binary, and no stage holds a marker-shaped line: a line that
  starts with seven `<`, `>` or `|` and then a space or the line end, or a
  line of exactly seven `=`.
- Each hunk of the side below and each hunk of this slice touch different
  base lines, by `git diff -U0` from the base blob.
- The two sides do not insert at one base position, also with equal text.
- An insertion next to a hunk of the other side is safe only when that hunk
  keeps its line count. A hunk that changes its line count inserts at its
  edges.

The script then writes both sides' changes on the base lines, with no model.
It stages the result with `git update-index` and runs `gh stack rebase
--continue` with `GIT_EDITOR=true`. Before the first stage write it records
the resolved files in `run.window.restack.resolved` (`record-format.md`'s
`window.restack` row). Any file outside the class, at any stop, takes the
report. So does a stop on a branch below this slice, a second stop on one
commit, and a stage write that git refuses.

The script reads a conflicted file as bytes, so a file in any encoding
resolves, and a line end such as CRLF stays as it is.

### The checks

After a rebase that the resolution completed, and before the push:

1. Each resolved file holds no marker-shaped line at the new head.
2. The `Suite:` and `Gate:` commands run in `run.checkout`, in order, each
   through `bounded-run.py --timeout 0`. They come from the first `scout.md`
   that has a `Suite:` command or a `CI suite:` check: the slice record's,
   then the goal record's. The `Gate:` commands come from the same file. A
   value that starts with `none` is no command and no check. No `Setup:` line
   runs.
3. When `CI suite:` names a check, the `Suite:` command does not run. CI runs
   the suite on the push.
4. With no `CI suite:` check and no `Suite:` command in either file, the check
   fails: `FAIL verify: no Suite command in the scout.md of the slice record
   or the goal record`. Without a CI check, a resolution that no suite ran is
   never pushed.

A failed check puts this branch back with `git reset --keep`, and each
branch below that moved with `git branch -f`. Then it takes the report.

### The report

The report is the end of every conflict that the resolution does not
finish. In the same `restack` call:

1. One `crew-record.py` call writes `escalation add "restack conflict"
   <question>`, `run_state` `blocked`, `run.window.restack` with its
   `report`, and the step entry `<deliverable-id> conflict`. `ok record:
   escalation <index> restack conflict, run_state blocked, step restack`.
2. One `gh pr comment` on this slice's PR names the same files and line
   ranges. `ok comment: <comment url>`, or `FAIL comment: ...`.
3. When `run.orchestrator` is set, `crew-orch.py ask <item> <question>`.
   `ok ask: <question id>`, `FAIL ask: ...`, or `ok ask: skipped, no
   orchestrator`.

The question names the branch, the target and the cause. It names each
conflicted file with the line ranges, in this slice's commit, of each hunk
outside the safe class, or with its cause, such as `binary`. It names the
two answers: resolve it by hand and push the branch, or tell the window
session how to resolve it. After a failed check it holds the last 10 lines
of the output. When the abort did not put every branch back, the question
says that the branches need a person.

A failed comment or ask does not undo the escalation, and the call exits 1.

### A rerun

A rerun rebases nothing twice. It reads the branch as already on its target,
and pushes a head that the remote lacks.

- **The same conflict, while its escalation has no answer.** The report's
  `key` is a hash of the deliverable, the branch, its head before the
  rebase, the target, the target's head and the causes. With an equal `key`,
  the rerun writes no escalation, no `run_state` and no ask: `ok record:
  escalation <index>: already open`. It posts the comment only when
  `report.comment` is `null`, and asks only when `report.ask` is `null`.
  Another conflict writes a new escalation, comment and ask. The open one
  stays.
- **A restack that stopped before its push**, with or without a resolution.
  `run.window.restack.from` is set and is not the local head. The rerun
  writes no new `from`. After a resolution, it runs the checks, unless
  `verified` is the head. It pushes with the lease of
  `run.window.restack.remote`, the remote head before the first rebase.
- **A resolution pushed with no comment.** `run.window.restack.comment` is
  `null`: the rerun posts it.
- **A pass after a report.** The step entry's call answers the open
  `restack conflict` escalations and sets `run_state` back, as the last
  `record` row says.

### A push of a person

A push of a person to this branch is never overwritten. Before any rebase,
the call reads the remote head. That head is a push of a person when all of
these hold:

- It is not an ancestor of the local head.
- It is not in `run.window.own.pushes`.
- It is not `run.window.restack.remote` of a restack that a kill stopped.

Then the call pushes nothing and rebases nothing. It puts a stopped restack
back to `run.window.restack.from`, and takes the report. The cause names the
remote head, so a rerun on the same heads finds the same `key`, and writes
no second escalation, comment or ask.

Exit 0 means the branch is on its target and pushed, with or without a
resolution. Exit 1 means a `FAIL` line, the report among them. Exit 2 is a
usage error.

## park

```
crew-step.py park <record-dir> --reason usage|pause|question --next "<text>"
    [--until <epoch seconds>] [--by <name>] [--delay <seconds>]
```

Run it to end your session at a long wait. `park.md` says when. The call
writes `run.park`, starts a detached helper, and exits 0 at once. The helper
starts the waiter, then stops your session. End your turn after the call.

| Flag | What it does |
|---|---|
| `--reason` | `usage`, `pause` or `question`. It sets `run.park.by`: `usage` for `usage`, `project-lead` for `question`, and the `--by` value for `pause`. |
| `--next` | the step the resumed run takes first. It goes to `run.park.next`. |
| `--until` | the end of the wait, in epoch seconds, such as the usage reset. Without it, `run.park.until` is `null`. |
| `--by` | the principal's name. `pause` needs it, and the other two reasons refuse it. |
| `--delay` | the seconds the helper waits before it stops your session, so that your turn can end. The default is 20. A test sets 0. |

The launch values of your session come from the orchestrator item's
`launch`, in `<record-root>/orchestrators/<name>/orchestrator.json`: the
session name, the tab, the terminal, the tab group and the model. The script
reads that file and never writes it.

**The call.** These steps print a line each on stdout:

| Step | What it does |
|---|---|
| `park` | Refuses the park with `FAIL park: <why>` and exit 1, and writes nothing. The refusals: no `state.json`; a `run.park` already set; no `run.orchestrator`; an orchestrator record or item that cannot be read, or an item with no `launch.tab` or no `launch.session_name`; a `run.repo` that is not the item's `launch.worktree`; a `git status --porcelain` in `run.checkout` (else `run.repo`) that prints a line. An untracked file counts. |
| `record` | `crew-record.py run set park <json>`, with the fields of `record-format.md`'s `park` row, and the step entry in the same call. `from_session` is `$CLAUDE_CODE_SESSION_ID`. `prompt` is `<record-dir>/park/prompt-<n>.md`, where `<n>` counts parks from 1. |
| `helper` | Starts the helper in a new process session, with its output in `<record-dir>/park/park.log`. The line is `ok helper: started pid <pid>, log <path>`. When the `park/` directory, the log or the start fails, the line is `FAIL helper: <error>`, and the park moves to `run.parks` with `failed.step` `helper`. |

**The helper.** It writes one line per step to `park/park.log`, as `<UTC
time> ok|FAIL <step>: <detail>`, and the line `<UTC time> end` last.

| Step | What it does |
|---|---|
| `prompt` | Writes the waiter's first prompt to `run.park.prompt`. It names the record directory, the goal slug, and the section `## The waiter` of `park.md`, by its absolute path beside this file. |
| `settings` | `crew-usage.py settings --cwd <run.repo>`. |
| `window` | `launcher.py window --name <name> --cwd <run.repo> --prompt-file <prompt> --model <model> --group <group> --terminal <terminal> --settings <value>`. |
| `record` | `crew-record.py run set park.waiter <json> --if park.at=<json> --if park.from_session=<json>`. `waiter` is `{name, session_id, tab, terminal, tab_group, model, started_at}`, from the launcher's output. |
| `orch` | `crew-orch.py --orch <name> item <item> set launch.tab <json>`, then `set launch.session_id <json>`, with the waiter's values. One line per call. |
| `wait` | Waits `--delay` seconds. |
| `stop` | Reads the record again first. It stops the old session only while `run.park` is still this park, or when the park's `run.parks` entry has a `woke.session_id` that is not `from_session`. The stop is `launcher.py stop <launch.tab> --name <name> --session-id <from_session>`. The launcher matches either flag only on that tab, so the waiter, with the same name in another tab, is never the target. When the old session woke the run, or the park is gone with no `woke`, the line is `ok stop: skipped, <why>` and nothing stops. |

**A failure rolls the park back.** A failed `prompt`, `settings`, `window`,
`record` or `orch` step stops the sequence. The helper appends the park to
`run.parks` with `failed: {step, at, error}`, and sets `run.park` to `null`,
both only while `run.park` is still this park. When the waiter started, the
helper then stops it with `launcher.py stop <waiter tab> --session-id <waiter
id>`. Your session is not stopped. One exception: when the waiter woke the
run before the rollback, the helper writes no `failed` entry, keeps the
waiter, logs `ok rollback: skipped, the waiter <id> woke the run`, and runs
the `stop` step.
`park.md` says what to arm before the call, for this case.

**A wake before the waiter write.** The `record` step writes only while
`run.park` is still this park. When `crew-record.py` exits 3, the `--if` did
not hold: a wake came first, and `unpark` moved the park. The helper reads
the park's entry in `run.parks`:

- The waiter woke it: the helper writes no waiter and skips `orch`, with the
  line `ok orch: skipped, the waiter's unpark writes the item`. The waiter's
  `unpark` is then the one writer of the item. The helper runs `wait` and
  `stop` as usual.
- Another session woke it: the helper stops the waiter and stops nothing
  else.

The exit code of the call is 0 when the helper started, 1 for a refusal, a
failed `record` or a failed `helper`, and 2 for a usage error. The helper's own result is in
`park.log` only.

## unpark

```
crew-step.py unpark <record-dir> [--by "<what woke the run>"]
```

Run it first in a resume of a parked run (`resume.md`). With no `run.park`, it
prints `ok unpark: no park`, changes nothing and exits 0. No `state.json`
prints `FAIL unpark` and exits 1.

| Step | What it does |
|---|---|
| `record` | `crew-record.py run append parks <json>`, then `run set park null`, which carries the step entry. The entry is `run.park` plus `woke: {at, by, session_id}`, where `by` is the `--by` value or `null`, and `session_id` is `$CLAUDE_CODE_SESSION_ID`. Both calls carry the `--if` pair of the helper's `record` step. A rerun after a failed second call finds the entry in `run.parks` and skips the append. |
| `stop` | Stops the waiter with `launcher.py stop <waiter.tab> --session-id <waiter.session_id>`. It is skipped when `run.park.waiter` is `null`, has no `tab`, or is this session. |
| `orch` | With `run.orchestrator`: `crew-orch.py --orch <name> item <item> set launch.session_id "<this session>"`, then `set launch.tab <tab>`. For the waiter of `run.park.waiter`, `<tab>` is `waiter.tab`. For any other session, the call runs `launcher.py find <launch.session_name> --session-id <this session> [--terminal <launch.terminal>]`, with the values of the orchestrator item, which it reads and never writes. `<tab>` is the first handle that find prints, less two handles of other sessions: `waiter.tab` when the waiter is another session, and the item's `launch.tab` when the item's `launch.session_id` is another session. When find fails or prints no such handle, `<tab>` is `null`, and the line is `ok orch: set launch.tab null: no tab found, <why>`. |
| `unpark` | `ok unpark: run.park moved to run.parks`. |

The exit code is 1 when a step failed, and 2 for a usage error.
