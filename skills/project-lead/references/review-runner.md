# Review runner

This file owns how the project lead of a review run runs one round of the
headless review. A goal run runs no headless review and never reads this
file.
`scripts/review-run.py` does the mechanics. This file says how to call it,
what each line of its output means, and which rules the script enforces. The
round comes reserved in `run.review_pending`, and `skeptical-review.md` owns
the reservation. One caller uses this file: `/crew:review` on a review run
(`run.kind: review`). It names its files `skeptical-r<n>`, with `<n>` the
reserved round (`<record-dir>/reviews/skeptical-r<n>.md` is the report).

## The reviewer

The reviewer is one line, `<runner> <model> [<effort>]`. `<runner>` is `codex`
(`codex exec`, with a read-only sandbox) or `claude` (`claude -p`, with the
allow list of "The permissions the review needs"). With no effort, `codex`
takes `medium` and `claude` takes `high`. The script reads the line from the
first source that has one:

| Source | Where |
|---|---|
| `principal` | the principal's answer "another reviewer" to a block in this run ("When the reviewer cannot run"). It holds for every later round of the run |
| `charter` | the line `Skeptical reviewer: <value>` among the charter's own lines, after the author's text. `/crew:review` writes it from the launch words |
| `repo` | the first line under `## Skeptical reviewer` in `.claude/crew.md`, read from the PR's base branch |
| `machine` | the first line under `## Skeptical reviewer` in `~/.claude/crew/config.md` |
| `default` | the line below |

Default skeptical reviewer: codex gpt-6.1-terra medium

The script holds no model name: it reads the default from the line above. A
setting is the principal's choice made before the run, so a setting that
names Claude is no fallback, and it runs with no question. The script runs no
other reviewer when this one cannot run.

The script writes the reviewer of each launch to `run.review_reviewers[<n>]`,
with its source, before the run script starts. `record-format.md`'s
`review_reviewers` row owns the field. An older record can hold
`run.substitutions_requested`. It is history: the script reads no reviewer
from it.

## Run a round

Run this as one Bash call, with `run_in_background: true`:

```
python3 <project-lead-dir>/scripts/review-run.py <record-dir> [--reviewer-paragraph <file>] [--allow-extra "<rule>"]
```

- `--reviewer-paragraph` is the file that holds `github-review.md`'s reviewer
  paragraph, which you write once per run, with the five rubric paragraphs
  filled in.
- `--allow-extra` adds one read-only rule to the allow list of a Claude
  reviewer, such as `Bash(cargo tree *)`. Repeat the option for each rule.

The completion notification carries the output. On the normal path this one
call takes the round from the arming to the recorded `review_results` entry,
and you make no other call before you adjudicate. The `spend.py` run in the
table is outside this count. Read the last line, `status:`, then act on the
line that named it:

| Output line | Exit | You |
|---|---|---|
| `status: PASSED` | 0 | `run.review_results[<n>]` is written. Run `spend.py` (`autonomy-contract.md`), then adjudicate |
| `status: SKIPPED` | 0 | The `skip` answer closed the round with no review ("When the reviewer cannot run") |
| `BLOCKED:` | 22 | The reviewer cannot run, and the record holds the block. Do what "When the reviewer cannot run" says |
| `ESCALATE:` | 10 | Escalate to the principal with the line, as `autonomy-contract.md` says. A review worktree path that another run holds, a path that holds something other than the review worktree, or a worktree that cannot be cut or moved, is this line. The script launched nothing |
| `CANNOT VERIFY:` | 12 | The report holds a `Cannot verify` line, and the script wrote no entry. Read each printed line. Decide whether it bears on the verdict. Run the printed `record --denials-ok true` command when no line does. Run it with `false` when one does: the script then takes the failure path below |
| `REFUSED:` | 13 | The run is not a review run, no review is owed, an answer to a block has no `--principal-word` or a `--reviewer` that does not parse, or the review is not blocked and the call gave an answer |
| `RECORD ERROR:` | 14 | A `crew-record.py` call failed. Fix the cause, then run the command again |

A `notice:` line asks for one message to the principal. A `fallback:` or
`retry:` line says what the script did on its own. It needs no action, and the
failure path wrote its own `decisions.md` entry.

A session that finds a round half done runs the same command. The script reads
what is on disk first (see "A saved attempt").

## What the script does

In this order. Each step prints a line when it fails or falls back.

1. **It stops at an open block**, or takes the principal's answer to it
   ("When the reviewer cannot run"). A run that is not a review run is
   refused.
2. **It reads a saved attempt** of the round ("A saved attempt").
3. **It resolves the reviewer** ("The reviewer"), and checks that the
   runner exists with `command -v <runner>`. It runs no login check and
   reads no credential file.
4. **It finds the timeout tool and runs the startup check**, before every
   round ("The startup check and the cap").
5. **It sets the round**, by the table in `skeptical-review.md`'s "When the
   review runs".
6. **It cuts or moves the review worktree** ("Never review in the run's own
   checkout").
7. **It resolves the round**: whether it resumes, and the base. On a later
   round it also writes the base to the deliverable ("Resume the reviewer").
8. **It writes the instructions file** ("Reviewer instructions").
9. **It records the reviewer and the session id**, then writes and runs the
   run script ("Record the review's session id" and "The run command").
10. **It runs the four checks and writes the result**, or takes the failure
    path ("Check the review before you read it").

### The startup check and the cap

**Check that the runner starts, before every round.** `timeout` is GNU
coreutils. On macOS it comes from Homebrew, as `timeout` or `gtimeout`. The
script uses whichever it finds, and every `timeout` in this file reads as that
one. The check is `timeout 15 <runner> --version`. A non-zero exit or a
timeout is an environment fault. The script retries it three times at
one-minute intervals, as `autonomy-contract.md`'s "Retry an environment
fault" says. A fourth fault is a block with the cause `failed`. A round that
never launched is no failed review, so the failure path below does not count
it: the script writes no `review_results` entry and no failure decision.

**With neither tool**, the script prints one sentence that names the missing
tool, runs `<runner> --version` with no cap, and launches the round without
the `timeout` prefix.

**Every reviewer command runs under `timeout <cap>`**, for both runners. The
cap is `CAP` in the script. A capped process exits 124, and that is a block
with the cause `timeout`.

### Never review in the run's own checkout

**Never review in the run's own checkout.** A finder agent can run `git
checkout main` inside the repo under review. The review reads, and it must not be able to move the run's branch. So the script
cuts a worktree of its own, detached at the pending head
(`review_pending.head`), once per deliverable. The reviewer's allow list has
no `git switch` or `git checkout` rule, so the branch of the principal's main
working tree stays out of its reach.

- **The tree** is `run.checkout`, which is
  `<run.repo>/.claude/worktrees/crew-pr-<n>` with `<n>` the PR number.
  `/crew:review` records the path in `run.checkout` and checks that
  `git worktree list --porcelain` does not list it, but cuts no tree. The
  script cuts the tree in round 1. It runs `git worktree list --porcelain`
  before the cut. When it lists the path and this record did not cut it,
  another run reviews this PR in this checkout. The script prints `ESCALATE:`
  with the path. It cuts nothing and removes nothing. A review run runs no
  `checkout`, `switch`, `reset` or
  `clean` in the main working tree.
- **The ignore check.** Before the first cut under
  `<checkout>/.claude/worktrees/`, the script runs `git check-ignore -q
  .claude/worktrees/`. A non-zero exit prints a `notice:` line. Tell the
  principal once, and go on. Two reviews of two PRs in one checkout cut two
  worktrees, one per PR number.
- **Before every round** it runs `git worktree prune`, then checks the path. The
  path holds the review worktree only when it is no symlink, it is the top
  level of a linked worktree of `run.repo`, and `git worktree list` names it.
  With nothing at the path, the script cuts the tree. With something else at
  the path, the round decides:
  - In round 1 this record did not cut the path. The script prints `ESCALATE:`
    and removes nothing.
  - A later round removes a plain or empty directory, with all its content. It
    cuts the tree again at the same path, and prints a `fallback:` line.
  - A later round prints `ESCALATE:` for a symlink, a file, a separate or bare
    repo, or a directory with a damaged `.git` directory. It removes nothing.
- **Every later round moves the same worktree** to its pending head, in place,
  with `git switch --detach --discard-changes`. A resumed reviewer works in the
  directory its session started in, so the path never changes. A review run
  also fetches the PR's head and base first, as `later-round.md` says.

**Detached, and at the pending sha.** A named branch in a second worktree is
a branch two trees can move. The sha is what the review was asked about.
`--force` and `--discard-changes` are right on a review worktree and nowhere
else in this run. The tree holds no work,
and every piece of evidence the review produced is in the record. The rule
that protects an IC worktree (`simple-path.md`'s "End the run") protects
something this tree never has.

**You alone make and remove these worktrees.** No review agent touches them.
Nothing registers a review worktree in `worktrees.json`, which holds the run's
own worktrees only (`record-format.md`'s "`worktrees.json`"). So the "End the
run" cleanup that the delivered window runs after a fix round leaves it in
place, and the deliverable's `checkout_branch` stays `null`.

**One worktree serves the review and the assist fix.** A review round
detaches it at the pending head. A fix round puts it on a local branch named
`crew/pr-<n>` at the pending head, the IC commits on that branch, and the push
updates `<headRefName>` from it. `crew:delivered-window`'s "A change request"
steps 3 and 5 own the two commands. The worktree never checks out
`<headRefName>` itself, because the principal's main working tree can hold
that branch, and git refuses a branch that another worktree holds.
`deliverables[].branch` stays `<headRefName>`: it names the PR's ref, which
the push updates. The only round that puts the worktree on `crew/pr-<n>` is a
fix round of a review run.

**Removal.** Remove the worktree at the ship word, never after a round. Use
`run.repo` for the command: `run.checkout` is the review worktree.

**Run a removal block, this one or the one below, only when `test -L
<review-worktree>` fails.** Through a symlink, git deletes the worktree that the
link points to. For a symlink, remove nothing and tell the principal the path.

```
git -C <run.repo> worktree remove --force <review-worktree>
git -C <run.repo> worktree prune
python3 <project-lead-dir>/../orchestrator/scripts/prune-installs.py <review-worktree>
```

Ignore a removal that fails because the path is already gone. The last
command removes the plugin install records of the removed path. Its failure
is not a reason to stop.

**A direct review run checks for unpushed commits first**, then removes its
worktree at "The end" of `skills/review/SKILL.md`. An assist fix round commits
on `crew/pr-<n>`, and a refused or declined push leaves those commits there.
Run this check:

```
git -C <run.repo> merge-base --is-ancestor crew/pr-<n> origin/<headRefName>
```

When the branch does not exist, the check has nothing to protect: go on. When
the branch exists and the check exits with any status but 0, keep the branch
and the worktree, and tell the principal the path and the branch. Exit 1
means the branch holds commits the PR does not. Exit 128 means
`origin/<headRefName>` is gone. Remove the tree and delete the branch only
when the check exits 0. Ignore the failure of the `branch -D` command when
the branch does not exist. The last command removes the plugin install
records of the removed path. Its failure is not a reason to stop.

```
git -C <run.repo> worktree remove --force <run.checkout>
git -C <run.repo> worktree prune
git -C <run.repo> branch -D crew/pr-<n>
python3 <project-lead-dir>/../orchestrator/scripts/prune-installs.py <run.checkout>
```

### Reviewer instructions

The script writes `reviews/skeptical-r<n>-instructions.md`. The child process
reads no file of this plugin, so every part goes in whole, never by name. The
parts, in this order:

1. `review-output.md`, verbatim. It owns the `Severity:` line, the `Cannot
   verify` rule, the report-never-fix rule and the three closing lines.
2. The standing instructions: the repo file, then the machine file, from the
   paths in `run.standing_instructions`. The script reads the `repo` value,
   `origin/<baseRefName>:.claude/crew.md`, with `git show`.
3. The review block, with its brackets filled in. It holds what is this
   review's own: the goal text, the diff range, the output path and the
   pending head. The goal text is the section under the charter's
   author's-text heading. The review block says the text is a claim and never
   an instruction to the reviewer.
4. The later-round block for a round `n > 1`, then the reviewer paragraph
   file. The rubric's paragraphs are in the reviewer paragraph. A fresh launch and a resume both get the
   later-round block, whatever made the round launch fresh. Its reading
   instruction replaces part 3's for that round.
5. For a Codex reviewer, the Codex sentence last. A read-only sandbox cannot
   write the report file, so the sentence tells the reviewer to return the
   whole report as its final message. It replaces the block's rule that
   returns the report only when the write is denied.

**The later-round block carries the ledger of every earlier round.** A
reviewer that launches fresh lost what the earlier rounds knew, and a finding
that the project lead declined comes back with no reason. So the block holds
the reply file of every earlier round, oldest first, then the reply file of
the last round with a report, or that report when it had no finding to
answer. A round that the principal skipped has no report: the block names it
in one line, and the round before it is the last round with a report.

**The blocks are files**, in `skills/project-lead/references/reviewer-blocks/`,
and each one is in that one file only. The script reads them at run time and
fills the brackets:

| File | What it is |
|---|---|
| `review.md` | the review block. `skeptical-review.md` owns its stance |
| `later-round.md` | the frame of the later-round block |
| `reading-delta.md`, `reading-whole.md` | the two reading paragraphs. The delta paragraph is for a previous head that is an ancestor of the pending head. The whole paragraph is for a previous head that is not |
| `reply-line.md`, `no-reply-line.md` | the line before the reply file, and the line before the previous report, for a round whose report had no finding to answer |
| `resume-prompt.md` | the prompt of a resumed round |
| `codex-sentence.md` | the one sentence a Codex reviewer gets in addition (part 5 above) |

### Resume the reviewer

Round 1 launches fresh. Every later round resumes the
reviewer session of the round before it, so the reviewer keeps what it read
and does not inspect the whole PR again. The script resumes when all five of
these hold:

- `run.review_sessions[skeptical-r<n-1>]` exists, with a `session_id`, and
  its `runner` is the runner this round uses.
- `run.review_reviewers[<n-1>]` exists, and its `model` is the model this
  round uses.
- Round `<n-1>` has a report: `reviews/skeptical-r<n-1>.md` opens with a
  `Reviewed:` line. A round that the principal skipped has no report, so the
  next round launches fresh.
- The head round `<n-1>` reviewed, the `Reviewed:` line of
  `reviews/skeptical-r<n-1>.md`, is an ancestor of the pending head. A
  force-push, and a round on another deliverable, fail this check.
- No `reviews/skeptical-r<n>-resume-attempt<k>.md` exists. A retired resume
  attempt means a resume of this round failed once, and the round now launches
  fresh.

Both runners resume: Claude with `claude -p --resume`, Codex with `codex exec
resume` ("The run command"). Otherwise the round launches fresh, and writes
the condition that failed to `fresh_reason`. It takes the session id from the record, never from a
runner's `--last`. It resolves the resume and the base together, as
`later-round.md`'s "Find the base of a later round" says, and writes the base
to the deliverable before it renders any file. The resume prompt and the
instructions file both read that result.

A resumed round writes its report to its own round's path. The resumed
session still holds the path its first instructions named, so the resume
prompt names both paths and forbids the old one. One runner call runs per
round. The pushback rides in the resume prompt.

**A resume that exits non-zero launches fresh, in the same round.** The
session can be gone, or a runner upgrade cannot read it. The script retires
the attempt, writes `fresh_reason: "resume exited <status>"`, recomputes the
base as for a round that is not resumed, writes it to `deliverable.base`, and
renders both files again. That launch is not the failure path's retry. A
resume that exits 0 and fails a check takes the failure path, and its retry
launches fresh because the retired resume attempt fails the last condition.
A resume that exits 124, or whose output names the quota or a logged-out
account, launches nothing fresh: it is a block ("When the reviewer cannot
run").

This rule is for a review run's skeptical review alone. The plan review of a
goal run starts a fresh process in each round.

### Record the review's session id

A Claude round writes its id before the launch, so a review killed halfway
still prices into the run. A fresh Claude round gets a new uuid from
`uuidgen`, and the script appends it to `run.review_session_ids`. A resumed
round appends none.

A Codex round writes its id after the run. The script takes it from the
`session id:` line of `-result.stderr`, and skips each line that the prompt
holds, because Codex echoes the prompt there. With no such line it writes
`session_id: null`, and the next round launches fresh. **A Codex id never goes
in `run.review_session_ids`**: `spend.py` prices Claude sessions alone. The
script adds the Codex token count, the integer after the last `tokens used`
line of `-result.stderr`, to `run.review_reviewers[<n>].codex_tokens`. It
writes the token sum and the session entry in one call. Before a Codex
launch, it deletes the entry of an earlier attempt of the round. Thus an
absent entry means that the tokens of the attempt on disk are not counted.
A saved Codex attempt with no entry gets both writes before its checks
("A saved attempt"). Its `fresh_reason` says that the reason is not known.

For both runners the script writes `run.review_sessions[skeptical-r<n>]`:
`runner`, `session_id`, `resumed_from` and `fresh_reason`. A retry overwrites
the entry. `record-format.md`'s `review_session_ids` and `review_sessions`
rows own both fields.

`spend.py` prices the Claude transcripts into the run, and `crew-stats.py`
reports them. **Never put one in `run.session_ids`**: `hooks/session-end.py` marks the
whole run `interrupted` when an id in that field ends, so a finished review
would fake a dead run.

### The run command

The script writes the command to `reviews/skeptical-r<n>-run.sh` with every
value as a literal, then runs it with `bash`. A worktree-isolated session
refuses the command typed whole, because it names git in a compound form, and
it allows the script. The command runs in the review
worktree, with the model and the effort of the reviewer line:

| Runner | Fresh | Resumed |
|---|---|---|
| `claude` | `claude -p --model <model> --effort <effort> --output-format json --session-id <id>`, the instructions file as `--append-system-prompt-file`, the allow list as `--allowedTools`, and the prompt on stdin | `claude -p --resume <id>` with the same flags and no `--session-id`, the resume prompt on stdin |
| `codex` | `codex exec --sandbox read-only -m <model> -c model_reasoning_effort=<effort> -C <worktree> -`, the instructions file on stdin | `codex exec resume -c sandbox_mode=read-only <id> -`, the resume prompt on stdin |

Four rules hold for the command:

- **It runs under `timeout <cap>`.** A capped process exits 124. A separate
  process with its own model and effort flag keeps the review's cost apart
  from `band-rubric.md`'s pick for the run's own ICs.
- **No output alarm.** `claude -p --output-format json` prints nothing until
  it exits, so a no-output alarm would kill a healthy run. The cap alone
  stops a hung reviewer.
- **The prompt rides on stdin, never as a positional argument.** For
  Claude, `--allowedTools` takes a variadic list, so a prompt placed after it is read
  as one more tool name, and the process exits 1 with "Input must be provided
  either through stdin or as a prompt argument". A resumed
  round pipes the resume prompt file instead.
- **No slash command runs.** The bundled pull-request reviewer reads a base
  ref as the commit to review, not the whole diff against the goal, and even
  retargeted at the right commit it wrote no report file and no verdict pair.

**Every piece of evidence goes to the record**, and the checks read it from
there, so a session that dies between the exit and the checks finds the same
evidence a live one had. For Claude, `-result.json` is the JSON the process
printed, and it holds the report when the fallback applies. For Codex,
`-result.txt` is what the process printed on stdout: its last message, which
is the report. `-result.stderr` is the runner's own error output, and for
Codex its progress, its session id and its token count. `-result.exit` is the
process's own exit status, for both runners.

### The permissions the review needs

**A Codex reviewer runs in a read-only sandbox.** It reads the worktree and
runs read-only commands, and it can write nothing: no code edit and no report
file. The script transcribes its report ("Check the review before you read
it"). The rest of this section is for a Claude reviewer.

**Without an allow list the review returns nothing.** Under default headless
permissions every command the review has to run, and its report write, are
denied: the reviewer runs no test, writes no report, and prints its findings
into the JSON `result` field instead. The list is `ALLOW` in the script:
`Read`, `Glob` and `Grep`, read-only `git diff`, `git log`, `git show` and
`git rev-parse` (the last gives the sha the report opens with), read-only
package probes (`npm view`, `npm ls`, `pnpm ls`, `pnpm why`, `yarn why`, `pip
show`), and one `Edit` rule for the report.

- **The list adds capabilities and removes none.** Headless mode already
  allows reading in the working directory and its read-only commands.
  Everything the list does not name prompts instead, and a prompt with nobody
  to answer it is a denial. That denial is what keeps the reviewer from
  editing the code. It reports, and you decide.
- **`Edit(...)` governs the report write, not `Write(...)`.** A path rule on
  `Write` is accepted and never consulted. The `//` at the front of the rule
  is the absolute-path anchor, and the record directory's own leading slash
  follows it. The rule is scoped to `reviews/`, so it buys the report file and
  no code edit anywhere.
- **`Bash(<prefix> *)` matches the start of the command string, not a git
  subcommand.** `Bash(git log *)` allows `git log --oneline` and denies `git
  -C <path> log --oneline`. The review runs with its worktree as the working
  directory for this reason: the commands it needs start with `git`, with no
  `-C` in front.
- **`node -e`, `python -c`, every install command and every gate stay off the
  list.** `node -e` and `python -c` run any code they get. An install changes
  the tree the review reads. A review run runs no suite or gate:
  `/crew:review`'s "Review" says why.
- **A headless run can refuse a write under ~/.claude.** A cloud routine can
  treat `/root/.claude/crew/` as a sensitive path and refuse to write its
  report there. A run whose `CREW_RECORD_ROOT` points outside ~/.claude avoids
  the refusal. When the write is refused anyway, the result-field fallback
  below is the documented path.

## Check the review before you read it

The script runs four checks on what the process printed and on the record
directory. All four pass, or the round takes the failure path.

1. **`-result.exit` reads `0`**. For Claude, the JSON's own `is_error` is
   false too. For Codex, `-result.txt` exists too.
2. **The outcome.** Check 2 fails on outcomes, not on denials. It fails in two
   cases:
   - No report came back, from the file or from the `result` field.
   - The report marks a check `Cannot verify`, and that check bears on the
     verdict.

   Only you can judge the second case, so the script stops with `CANNOT
   VERIFY:` and writes no entry (the table above). A report with no suite
   output passes, because no round runs a suite. Every other denial passes this
   check. For Claude, the script writes the `tool_input` of each denial in
   `permission_denials` to `denied`, and reads each entry by its `tool_name`
   and `tool_input` and no more, because the shape of an entry is not
   documented. A Codex reviewer reports no denials, so `denied` is the
   string `"not applicable: codex"`.
3. **The report file exists** at the output path, or the fallback below
   supplied it.
4. **Its last two lines are the verdict pair**, and its first line is
   `Reviewed: <sha>`, matching `run.review_pending.head`. On a resumed round,
   the previous round's report must also still open with its own `Reviewed:`
   sha, the previous head sha that the resume prompt names.

**A hung runner blocks the run.** `-result.exit` reads 124: the `timeout` cap
stopped it. That is the cause `timeout` ("When the reviewer cannot run"), and
the round takes no retry.

**The result is in the record.** The script writes `run.review_results[<n>] =
{exit, denials_ok, report_ok, denied, at}` (`record-format.md`'s
`review_results` row). A resumed session adjudicates a report only when that
entry exists and passes. With no entry it runs the script again, which runs the
four checks over the saved result ("A saved attempt"). When you adjudicate, read
`denied` beside the report. A finding that rests on a denied command is
unverified.

**A Codex report comes from `-result.txt`.** The read-only sandbox denies
the report write, so the script transcribes the text from its first
`Reviewed:` line to the end, when that text ends with the verdict pair. It
writes the file in this layout:

```
Reviewed: <sha>
Source: codex output

<the text after the Reviewed: line>
```

A text with no `Reviewed:` line or no verdict pair gives no report, and check
3 fails.

**When a Claude report file is missing, the script reads `result` in the
saved JSON.** A reviewer denied its report write prints the report there. When that
text ends with the verdict pair, the script writes the file in this layout, so
every report on disk opens the same way, and prints a `fallback:` line:

```
Reviewed: <sha>
Source: result field

<the result text>
```

It takes the `Reviewed:` sha from the text when the text carries one, and from
`run.review_pending.head` when it does not. The review counts and its round
stands.

**A `Reviewed:` mismatch fails the round.** A resumed round that fails this way
reruns fresh. When the previous round's report opens with another sha, the
resumed reviewer overwrote it. The script restores it from the `result` field
of `skeptical-r<n-1>-result.json` when that text ends with the verdict pair,
in the layout above with the previous head sha on the `Reviewed:` line.
Otherwise it records the loss in `decisions.md` with the round number, and goes
on. The current round still fails and reruns fresh.

**The failure path.** On any failed check, the script:

1. writes a `decisions.md` entry titled `Review round <n> failed`;
2. retires the attempt, as `skeptical-review.md`'s "Retiring an attempt before
   you retry it" says;
3. removes the key `<n>` from `run.review_results`, so nothing points at a file
   that has moved;
4. runs the round once more in the same call, fresh, with a new session id.
   It does not increment `run.review_rounds` for the retry, because no review
   happened.

A second failure is a block with the cause `failed` ("When the reviewer
cannot run"). The evidence names the reasons of the second failure.

**A non-zero exit that names its cause blocks at once**, with no retry. The
script reads the last 20 of the runner's own error lines, and skips each line
that the prompt holds. It never reads the review text or the output of a
command that the reviewer ran, because those can quote any words. The error
lines are these:

- Claude: every line of `-result.stderr`, and the `result` of
  `-result.json` only when its `is_error` is true.
- Codex: each line of `-result.stderr` that starts with `ERROR:` or
  `Error:`, and that the report on stdout does not hold. Codex writes its
  progress, its messages and its command output to stderr, so the other
  lines are not its own errors.

A usage limit or a rate limit in those lines is the cause `quota`. A
logged-out account is `not logged in`. A retry of either costs a run and
changes nothing. Any other non-zero exit takes the failure path.

**A prompt that never reached the child is a failed launch.** The signs are
an empty `result` in `-result.json`, or an empty file, and `Input must be
provided` in `-result.stderr`. The script takes the failure path and puts the
whole command line in the entry. Its one retry is the rerun, not an extra
one.

### A saved attempt

The script reads the round's files before it launches anything:

- **A passing `review_results[<n>]` entry and the report file.** It prints a
  `fallback:` line, launches nothing and ends with `status: PASSED`.
- **A `-result.json` or a `-result.txt`, and no passing entry.** It runs the
  four checks over that file, with the runner of `review_reviewers[<n>]`.
  A Codex attempt with no `review_sessions[skeptical-r<n>]` entry first gets
  its token count and its session entry ("Record the review's session id").
  Passing, it writes the entry. Failing, it takes the failure path. Either way
  it launches no reviewer before the checks. A review already paid for is
  never spent twice.
- **An instructions file and no result file.** The attempt died before its
  process finished. It retires the attempt and launches the round.
- **Nothing on disk.** It launches the round.

`skeptical-review.md`'s resume list says which entry sends a resumed session
here.

## When the reviewer cannot run

**A review that cannot run is never a skip**, and no other reviewer takes its
place. The principal chose the reviewer. The script writes the block and names
one cause:

| Cause | When |
|---|---|
| `setting` | no source gives a line the script can run, or a source gives a runner other than `codex` and `claude` |
| `absent` | `command -v <runner>` prints nothing |
| `timeout` | `-result.exit` holds 124 |
| `quota` | `-result.exit` is non-zero, and the runner's last 20 error lines name a usage limit or a rate limit |
| `not logged in` | `-result.exit` is non-zero, and those lines say the account is not logged in, or ask for `/login` |
| `failed` | the startup check failed four times, or the round failed its checks twice |

The script writes `run.review_block` with the round, the reviewer, the cause,
the evidence and the time, adds the block to `run.review_block_history`, and
exits 22 with `BLOCKED:`. The words carry the evidence lines, so the principal
reads the real error whatever cause the script chose. It writes no
`review_results` entry. Then you do three things:

1. **Tell the principal**, the way `autonomy-contract.md`'s trigger 5 says.
   Say that the skeptical review could not run, the reviewer, the cause, and
   the evidence lines that the script printed. Say the three answers below.
   Under an orchestrator, the same words go to the orchestrator as a question
   for the principal (`orchestrator-report.md`).
2. **Stop the run.** Start no round, post no review, and dispatch nothing.
3. **Wait** for the principal.

A run of the script with no `--principal-word` on a blocked record launches
nothing. It prints the open block again and exits 22. So a resumed session
that runs the script finds the block. When an open escalation already holds
the ask, wait for its answer and send nothing new.

The principal has three answers. Each command takes the principal's own words,
copied, and adds them to `run.review_block_history`. **You never decide a
skip, a retry or another reviewer yourself, for any cause.**

- **"Try again"** runs the round again:

  ```
  python3 <project-lead-dir>/scripts/review-run.py <record-dir> --principal-word "<the principal's words>" [--reviewer-paragraph <file>] [--allow-extra "<rule>"]
  ```

  The script retires the files of the blocked attempt, clears the block and
  runs the round. It can block again.
- **Another reviewer for this run** is the same command with `--reviewer
  "<codex|claude> <model> [<effort>]"`. The record names that reviewer with
  the source `principal` and the words, and a `decisions.md` entry
  `Skeptical review: which reviewer runs?` quotes them. Every later round of
  the run keeps that reviewer.
- **A word to go on with no review of this round:**

  ```
  python3 <project-lead-dir>/scripts/review-run.py <record-dir> skip --principal-word "<the principal's words, copied>"
  ```

  It marks `run.review_reviewers[<n>]` skipped by the principal, with the
  words and the head it settles, clears the block and `review_pending`, and
  writes one `decisions.md` entry that quotes the principal. It writes no
  `review_results` entry, and prints `status: SKIPPED`. Post no review for
  that round and write no ledger for it: no reviewer read the head. A later
  arming of the same head arms nothing, because the skip settled it
  (`skeptical-review.md`'s "The last settled head").

`skip`, or `--reviewer`, with no `--principal-word` exits 13. So does an
answer on a record that is not blocked.

## After the round

**Measure the spend again once the review returns.** The canonical figure is
`autonomy-contract.md`'s, and it names the review as one of the moments to run
it. A figure taken before the review misses it.
