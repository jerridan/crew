# Plan review

This file owns the plan review, the step with id `plan-review`. It is the one
review before code. One reviewer outside the run reads every implementation
plan of the run together, with the charter, the spec and the split, before any
code exists. It checks the approach of each plan first, then its design. You
label and route each finding, then give the start word.

The reviewer's instructions are `plan-reviewer.md`. `scripts/plan-review.py`
injects that file whole into the runner's stdin. You do not follow it.

**A plan review that cannot run blocks the run.** The principal chose the
reviewer, and no other reviewer takes its place. The run stops, tells the
principal and waits ("When the review cannot run"). Only the principal's own
word ends the wait.

## The reviewer

The reviewer is one line, `<runner> <model> [<effort>]`. `<runner>` is `codex`
(`codex exec`, with a read-only sandbox) or `claude` (`claude -p`, with the
tools `Read`, `Grep` and `Glob` only, no MCP server, no settings file and no
slash command, so no allow rule of the machine reaches it). With no effort, `codex` takes `medium`
and `claude` takes `high`. The script reads the line from the first source that
has one:

| Source | Where |
|---|---|
| `charter` | the line `Plan reviewer: <value>` in `charter.md`. `SKILL.md`'s "Take the goal" writes it when the goal or the launch words name a plan reviewer |
| `repo` | the first line under `## Plan reviewer` in `.claude/crew.md` |
| `machine` | the first line under `## Plan reviewer` in `~/.claude/crew/config.md` |
| `default` | the line below |

Default plan reviewer: codex gpt-6.1-terra medium

The script holds no model name: it reads the default from the line above. A
setting is the principal's choice made before the run, so it is never a
fallback. The script runs no other reviewer when this one cannot run.

The record names the reviewer of each launch, with its source. A Claude
reviewer is a session of its own: the script writes its id to
`run.review_session_ids`, and `spend.py` prices it as a reviewer.
`run.plan_review.tokens` holds the Codex tokens of every attempt.

## When the plan review runs

Every run that writes a spec and dispatches its first package gets the plan
review: the simple path, each slice record, and an older record on the full
path, at any band and any size. The
investigation path's fix package is a simple-path package, so it gets the
review too.

**The step is on by default.** The first dispatch of each IC carries `Plan
stop: on`, with no word from the principal. Only a `Plan review` standing
instruction with the value `off` turns the step off, as the charter line `Plan
review: off`. `SKILL.md`'s "Standing instructions" resolves that section. With
`off`, no dispatch carries a plan stop, no review runs, and "The record" below
says what you write.

Two dispatches skip the step:

- A package that the delivered window adds, a change request or a patch
  round, gets no plan review.
- A fix-round dispatch gets no plan stop.

These packages are small patches to code that exists, with no new design.

**Every plan gets one whole review before its code starts.** Round 1 reads
every plan that exists. A plan that round 1 did not read whole is owed a
review: a plan that the reviewer stopped on ("Stop on a blocking approach
finding" in `plan-reviewer.md`), and a plan that was missing. Round 2 reads
the owed plans once ("The owed plans"). No round 3 runs, and nothing reviews a
plan again after its whole review.

## The planning stop

`ic-contract.md`'s "Write your plan first" owns what the IC does with `Plan
stop: on`. On the simple path, the IC writes the plan of its one package. On
an older record on the full path, each IC writes one plan for each package of
its territory, and every territory plans in parallel. Write `run.plan_review` with `status:
planning` at the first of these dispatches ("The record").

**Wait for every IC.** Go on to "Run the review" only when every IC stopped, or
when the nudge below gave up on it.

**A stop is the final message `Plans written: <absolute paths>`.** Check that
each path exists. When the message opens with `Plans written: denied`, the
record write was denied, and the message carries each plan whole. Transcribe
each plan to `plans/<id>.md`, before the review. Put this line at the top of
each file you transcribe: `Transcribed by the project lead from the IC's final
message.`

**An idle with a missing plan gets one nudge.** `SendMessage` the IC the id of
each missing plan and its absolute path. Then increment that package's
`nudges_used`, and write `state.json`. A second idle with a plan still missing
ends the wait for that IC. Round 1 runs over the plans that exist, and the
instructions file names the missing ones. A missing plan is owed a review, and
its package does not start code until round 2 read it ("The owed plans").

`nudges_used` resets to 0 at the start word.

## Run the review

Run this as one Bash call, with `run_in_background: true`, when every IC has
stopped. Give `--plan` once for each package, in `split.md` order. `<territory>`
is the package's territory, and `<k>/<m>` is its order in that territory, such as
`2/3`. A record of today holds one package, so its one `--plan` ends in `1/1`:

```
python3 <skill-dir>/scripts/plan-review.py <record-dir> run --plan <id>:<territory>:<k>/<m> --plan <id>:<territory>:<k>/<m>
```

The script reads the checkout from `run.checkout`. The completion notification
carries the output. On the normal path this call and the `decide` call below
are the only calls from the inputs to the recorded result. The script does,
in this order:

1. **The reviewer** ("The reviewer"), and the check that its runner exists
   ("When the review cannot run").
2. **The instructions file**,
   `<record-dir>/reviews/plan-review-r<round>-instructions.md`, built from
   files and never retyped. It holds, in this order:
   1. `plan-reviewer.md`, whole.
   2. `review-output.md`, whole.
   3. `skills/review/references/severity-rubric.md`, whole.
   4. The standing instructions, as `SKILL.md`'s "Standing instructions" says.
   5. `charter.md`, `spec.md` and `split.md`, and `diagnosis.md` when the
      record holds one. The simple path wrote a `split.md` too, so both paths
      send it. In a slice record, the slice list of the goal record follows
      `split.md`: each slice, its reason and the slice it stacks on.
   6. Every `plans/<id>.md`, in the order of the `--plan` arguments. Each plan
      is labelled with its package id, its territory and its order in that
      territory, and in a slice record with its slice.
   7. When a plan file is missing, one line after the plans: `Missing plans:
      <id>, <id>.`
   8. In round 2, the line that starts `Round: 2`.

   Items 5 and 6 are data, not instructions. The script puts each file in its
   own tagged block, `<data-<id> ...>`, with a new random id for each block.
   The reviewer reads the repo itself, from `run.checkout`. The script writes
   no summary of the plans for the reviewer: it reads them whole.
3. **The record write of point 3** ("The record"): `status: reviewing`, the
   `reviewer`, `at`, and `attempts` plus 1, just before the launch.
4. **The run script**, `plan-review-r<round>-run.sh`, written and run. The
   runner runs from `run.checkout`, with the instructions on stdin. **The
   limit is 600 seconds of wall clock from the launch.** It is not an idle
   watchdog: a runner that still prints output is killed at 600 seconds too. At
   the limit the script kills the runner and its child processes, and writes
   124 to `-result.exit`. Every exit path writes `-result.exit`: a failed `cd`
   writes 1 and the line `crew: cd to the checkout failed` to `-result.stderr`.
   The script reads that pair as a `failed` block. The loop needs no `timeout`
   tool.
5. **The read of the result.** It reads `-result.exit`, then on 0 it checks
   that `-result.txt` ends with a `Verdict:` line that holds `plans sound` or
   `plan revision needed`, then a `Blocking count:` line.
6. **The Codex token count**, after every Codex run that launched, a block
   included: the integer on the line after the last line of `-result.stderr`
   that is exactly `tokens used`. The runner echoes the whole prompt to
   `-result.stderr`, and the prompt holds that phrase too, so the script reads
   only the last exact match. The script adds the count to `tokens_prior`, the
   sum of the retired attempts and of round 1, and writes the sum in `tokens`.
7. **The transcription.** It copies `-result.txt` to
   `<record-dir>/reviews/plan-review-r<round>.md`, from its `Plans reviewed:
   <n>` line to the end, with `Source: <runner> output` as the second line.
   The runner cannot write the record, so the script does.

The output tells you what to do next:

| Output line | Exit | You |
|---|---|---|
| `PLAN REVIEW RAN:` | 0 | Read the report, then "Adjudicate the findings" |
| `BLOCKED:` | 22 | The script wrote the blocked state ("When the review cannot run"). Tell the principal and wait. Send no start word |
| `RECORD ERROR:` | 14 | A `crew-record.py` call failed. Fix the cause, then run the command again |

A command with a missing or wrong argument exits 2 and says why.

## When the review cannot run

The script runs one check before it writes anything: `command -v <runner>`.
**The script runs no login check and never reads a credential file.**
`codex login status` can hang with no output on a machine where `codex exec`
works, and a hang is not a logged-out account. The review call reports a
logged-out account itself, through a non-zero exit and a line of its output.

**A review that cannot run is never a skip.** The script writes the blocked
state and names one cause:

| Cause | When |
|---|---|
| `setting` | no source gives a line the script can run, or a source gives a runner other than `codex` and `claude` |
| `absent` | `command -v <runner>` prints nothing |
| `timeout` | `-result.exit` holds 124, or a live run script left no exit file |
| `quota` | `-result.exit` is non-zero, and the last 20 lines of the runner's output name a usage limit or a rate limit |
| `not logged in` | `-result.exit` is non-zero, and those lines say the account is not logged in, or ask for `/login` |
| `failed` | any other non-zero exit, a `-result.txt` with no verdict pair, a failed `cd`, or a second death of the run script in one try ("Resume in the planning step") |

The script picks the cause. The Codex runner echoes the prompt to
`-result.stderr`, so the match skips each line that the instructions file
holds, and the cause is `failed` when no other line matches. The words below
carry the output lines, so the principal reads the real error whatever label
the script chose. A block with cause `timeout` from a live run script stops
that script and its child.

**The script writes the blocked state, adds it to `history`, and exits 22.**
It never writes a `decisions.md` entry for the block and never gives a start
word. Then you do three things:

1. **Tell the principal**, the way `autonomy-contract.md`'s trigger 5 says. Say
   that the plan review could not run, the reviewer, the cause, and the
   evidence lines that the script printed. Say the three answers below. Under
   an orchestrator, the same words go to the orchestrator as a question for
   the principal (`orchestrator-report.md`).
2. **Stop the run.** The ICs stay stopped after their plans, and none gets a
   start word. Dispatch nothing. `started` refuses a block that waits.
3. **Wait** for the principal.

The principal has three answers. Each command takes the principal's own words,
copied, and adds them to `history`. You never answer for the principal.

- **"Try again"** runs the review again:

  ```
  python3 <skill-dir>/scripts/plan-review.py <record-dir> run --plan ... --principal-word "<the principal's words>"
  ```

  The script stops a run script of the blocked attempt that still runs,
  retires the files of that attempt, clears the blocked fields and launches
  the review. It can block again. Each retired file gets the suffix
  `-attempt<n>` for the attempt that made it, so no retry overwrites an
  earlier one.
- **Another reviewer for this run** is the same command with `--reviewer
  "<runner> <model> [<effort>]"`. The record names that reviewer with the
  source `principal` and the words, and a `decisions.md` entry `Plan review:
  which reviewer runs?` quotes them. A later "try again" in the same run keeps
  that reviewer.
- **A word to go on with no plan review:**

  ```
  python3 <skill-dir>/scripts/plan-review.py <record-dir> skip --principal-word "<the principal's words, copied>"
  ```

  It writes `outcome: skipped` and `decided_by: principal`, keeps the cause in
  `reason`, and writes one `decisions.md` entry that quotes the principal.
  Then you add the hand-over line ("The hand-over"), and give the start word
  with no findings ("The start word").

A command with no `--principal-word` exits 2 on a blocked record. **You never
decide a skip or a retry yourself, for any cause.**

A `Plan review: off` charter line is the principal's choice made before the
run. It is not a block: "When the plan review runs" owns it, and no wait
follows.

## Adjudicate the findings

Read the report. Adjudicate each finding and label it again yourself, as
`SKILL.md`'s "Adjudicate every review" says. The labels come from
`severity-rubric.md`, and `plan-reviewer.md` gives what `blocking` means for a
plan. The actions:

- **An accepted `blocking` finding.** The IC revises that plan before it
  writes code. It appends `## Revised after the plan review` to
  `plans/<id>.md`, and names each finding and what changed.
- **An accepted `approach` or `root-cause` finding** replaces the plan's
  path. When the new path needs a file outside the package's file set, or
  changes an interface contract, edit `split.md` and `packages[]` first: the
  split is yours. Send the changed brief with the finding.
- **An accepted `refactor` finding on a slice record.** The refactor becomes
  a slice of its own, at the bottom of a stack under the slice whose plan
  held the finding:
  1. Write the new slice into the goal record, with `crew-record.py
     <goal-record-dir> slice add '<json>' --below <slice-id>`, and add its
     section to the goal record's `split.md`. The call sets the `stacks_on`
     of `<slice-id>` to the new slice. It refuses a slice that already
     stacks on another: that slice takes the refactor as any other record
     does, below.
  2. Run `crew-step.py slices <goal-record-dir>` again. It creates the new
     slice record and prints `ok stacks: <slice-id> waits for <new id>`.
  3. Run the new slice next. The slice that held the finding waits for the
     new slice's PR, as any upper slice does. Its `crew-step.py branch` then
     cuts its branch again on the new slice's branch. With `run.orchestrator`
     set, run `crew-orch.py slices <goal item> <goal-record-dir>` again: the
     new slice gets its item, and the item of the slice that held the
     finding stacks on it. The goal item is `run.orchestrator.item`
     less its `-<slice-id>` end. Then tell the orchestrator with `ask`, and
     wait as `park.md` says.
- **An accepted `refactor` finding on any other record.** The refactor comes
  first in the same package, in its own commits, and the change follows on
  it. Widen the file set in `split.md` when the refactor needs more files.
- **An accepted `suggestion` or `nit`.** The IC applies it as it writes the
  package. It does not revise the plan.
- **A declined finding, with any label, and every `don't post` and `not
  real`.** `decisions.md` only.
- **An `unsure` finding.** No question to the principal. Decide it on your
  recommendation and give it another label, as `SKILL.md`'s "Adjudicate every
  review" says, then act on that label as this list says. The PR body lists
  it under `## Choices to check`.

**Then run `decide`**, once every finding has your label. Give one `--finding`
for each finding and one `--refactor` for each refactor recommendation, in
report order:

```
python3 <skill-dir>/scripts/plan-review.py <record-dir> decide --finding "Finding: F1 blocking (reviewer: blocking, tag: approach) — sent to <ic name>" --finding "Finding: F2 don't post (reviewer: suggestion, tag: scope) — declined: <reason>" --refactor "Refactor: <ticket title>"
```

Each finding line has the form `Finding: F<k> <project lead label> (reviewer:
<label>, tag: <tag>) — sent to <ic name> | declined: <reason>`. `F<k>` numbers
the findings in report order. `<tag>` is the finding's `Tag:` line, or `none`
when it has none. `crew-record.py`'s `--line` key takes letters only, so the
number goes in the text, not in the key. The script counts the labels, the
tags and the `sent to` lines from these arguments.

`decide` writes the record first: `status: decided`, `outcome: ran`, the
counts of the round and the totals, and `owed`. Then it writes one
`decisions.md` entry. In round 1 the title is `Plan review: which findings
does the run act on?`, and in round 2 `Plan review r2: which findings does the
run act on?`. The answer is `<k> of <n> findings sent to the ICs`, the
citation the report path and the confidence `high`.

**`owed` is what the script found.** In round 1 it holds each plan with a
`Review stopped:` line in the report, each missing plan, and each `--owe <id>`
that you add. Add one with `--owe` when the reviewer cut a plan short with no
such line. The script cleans each id of a `Review stopped:` line, such as
`` `p1`. ``. When an id still names no plan of the round, `decide` writes
nothing and says so: run it again with one `--owe` for each plan that the
reviewer stopped on. An `--owe` id that names no plan exits 2. In round 2 it holds each owed plan that was still missing.

After a skip by the principal, the entry has the title of round 1 and the
answer `skipped by the principal: <cause>`. The citation is the principal's
words.

## The owed plans

When `decide` names owed plans, its output says so. Then:

1. **Send the start word to each IC whose territory holds no owed plan**
   ("The start word").
2. **Send each other IC its owed plans**: `Revise <package id>` with each
   accepted finding on that plan, or `Write <package id>` for a missing plan.
   The IC stops again with `Plans written: <absolute paths>`
   (`ic-contract.md`). An owed plan with no accepted finding goes to round 2
   as it is, and its IC gets no message: it waits for the start word.
3. **Run round 2** when every such IC stopped, with one `--plan` for each owed
   plan. It reads only those plans, with the charter, the spec and the split
   beside them, and the reviewer answers every question.
4. **Adjudicate round 2** as above, and run `decide` again.

After round 2, a plan still owed has no review. Its package does not start
code. Tell the principal, as `autonomy-contract.md`'s trigger 5 says, and
wait. On the principal's word to start it with no review, run `skip
--principal-word "<the principal's words>"`. It clears `owed`, adds the words
to `history`, and writes the entry `Plan review: which plans start with no
review?`. `run` refuses a third round. `started` refuses while a plan is owed.

## The start word

After the `decisions.md` entry, send one `SendMessage` to each IC with no owed
plan:

```
Start <package id>

<each accepted finding on this IC's plans, verbatim from the report, with the line "Project lead label: <label>" under its title>
```

`<package id>` is the first package of the IC's territory. An IC with no
accepted finding gets `Start <package id>` alone. After a skip, every IC gets
`Start <package id>` alone.

**An IC whose record write is denied sends its revision by message.** It
sends the text of `## Revised after the plan review` to you. Append that text
to `plans/<id>.md`, under the transcription line of "The planning stop".

Set `nudges_used` to 0 on each package that a start word names. When the start
word has gone to every IC, run `started` ("The record").

**A respawn after the review carries the plan review in its brief.** Two
causes respawn an IC after the start word: a compaction that
`run.compactions` names, and four finished packages. The
new IC's brief carries the absolute paths of its territory's plans, every
accepted finding on them, and `Plan stop: off`.

## The record

`record-format.md`'s `plan_review` row owns every key and every value. The
script writes the whole object each time, through `crew-record.py run set
plan_review`. It writes at these points:

1. **At the first planning dispatch**, you run `plan-review.py <record-dir>
   planning`: `status: planning`, `round: 1`, and every other key at its
   initial value. The command refuses a record that is past `planning`, so it
   never erases a block.
2. **At a block before the launch** (`setting` or `absent`), `run` writes
   `status: blocked`, the `reason`, the `evidence`, `blocked_at` and a
   `history` entry.
3. **Just before the launch**, `run` writes `status: reviewing`, the
   `reviewer`, `at` the launch time, and `attempts` plus 1 and `try_launches`
   plus 1. A "try again" and the start of round 2 set `try_launches` to 0
   first.
4. **After the run exits**, `run` writes the `tokens` count. On a block it
   writes `status: blocked`, the cause in `reason`, the `evidence`,
   `blocked_at` and a `history` entry. An answer of the principal clears the
   blocked fields, adds its own `history` entry and launches again. On a skip
   by the principal, `skip` writes `outcome: skipped`, `decided_by:
   principal` and a `history` entry. On a review, `decide` writes, once you
   labelled every finding and before the `decisions.md` entry: `status:
   decided`, `outcome: ran`, the counts and `owed`. A crash between this write
   and the entry leaves `status: decided` with no entry, so the resume runs
   `decide` again.
5. **When the start word has gone to every IC**, you run `plan-review.py
   <record-dir> started`: `status: started` and `started_at`. It refuses a
   record with no decision, a block that waits, and owed plans.

**With `Plan review: off`**, run `plan-review.py <record-dir> off` once, at the
first IC dispatch. It writes `status: started`, `outcome: off`, `started_at` the
dispatch time, and the initial values of point 1 for the rest. It refuses a
record that is past `planning`.

The files of round `<n>` sit under `reviews/`: `plan-review-r<n>-instructions.md`,
`plan-review-r<n>-run.sh`, `plan-review-r<n>-result.txt`,
`plan-review-r<n>-result.stderr`, `plan-review-r<n>-result.exit`, and the
report `plan-review-r<n>.md`.

## The hand-over

The closing report of `simple-path.md`'s "End the run" carries two items for
this step.

**One plan-review line**, in one of three forms:

```
Plan review: ran — <n> findings (<n> blocking, <n> suggestion, <n> nit, <n> unsure, <n> don't post, <n> not real), <n> sent to the ICs.
Plan review: skipped by the principal — <cause>.
Plan review: off.
```

Add `Reviewer: <runner> <model>` when it was not the default, and `Owed plans
started with no review by the principal: <ids>` when that happened.

**The heading `Refactor recommendations`**, with each refactor recommendation
of the reports under it as the reviewer wrote it: a ticket title and two
lines. Leave the heading out when the reports have none.

## Resume in the planning step

A record with no `run.plan_review` takes the ordinary resume of its path.
Otherwise read `run.plan_review` and `decisions.md`, and take the first case
that matches:

0. **`status` is `blocked`, and the principal has not answered.** In round 1
   that is `outcome: null`. The run waits for the principal. Do not run the
   review and do not start an IC. Tell the principal again, with the reviewer,
   the cause and the evidence from the record, as `autonomy-contract.md`'s
   trigger 5 says, unless the wake message or the escalation answer already
   holds the principal's word. Then wait, or act on that word as "When the
   review cannot run" says. After a park or a restart, no IC that the session
   ran is alive: the start word respawns each one as case 2 says. With
   `outcome: skipped` in the record and no entry in `decisions.md`, run `skip`
   again with the principal's words from the escalation answer.

1. **`status` is `started`.** The ordinary resume of the path:
   `full-path.md`'s "Resume after a kill", or `resume.md` on the simple path.
2. **`status` is `decided`, or an older record holds `outcome: ran` with
   `status: reviewing`.** When `decisions.md` holds no entry for the round,
   run `decide` again with your labels. With nothing owed, send the start word.
   A split-pane IC that still runs gets it by message. Respawn every other IC
   with a fresh name, as `SKILL.md`'s "Every dispatch is named" says. Its brief
   carries the absolute paths of its territory's plans, the accepted findings
   on them, and `Plan stop: off`. Then run `started`. With plans owed, follow
   "The owed plans" from the step that the record and the plans on disk show.
3. **`status` is `reviewing`.** Run the `run` command again, with the
   `--plan` arguments of the round. The script follows this rule. When
   `-result.exit` is present, it reads it and goes on: you adjudicate, or the
   script blocks. When it is absent, the script checks first that no
   `plan-review-r<n>-run.sh` process still runs (`pgrep -f`). If one runs, it
   waits for the exit file. If none runs, the script died with the session.
   The script retires each file of the attempt that exists:

   | File | Retired name, for attempt `a` |
   |---|---|
   | `plan-review-r<n>.md` | `plan-review-r<n>-attempt<a>.md` |
   | `plan-review-r<n>-instructions.md` | `plan-review-r<n>-instructions-attempt<a>.md` |
   | `plan-review-r<n>-result.txt` | `plan-review-r<n>-result-attempt<a>.txt` |
   | `plan-review-r<n>-result.stderr` | `plan-review-r<n>-result-attempt<a>.stderr` |
   | `plan-review-r<n>-result.exit` | `plan-review-r<n>-result-attempt<a>.exit` |

   With `try_launches` at 1, it builds the instructions file again, writes
   the run script again, and runs it once more. The run script is not
   retired. With `try_launches` at 2, it blocks with cause `failed`. An answer
   of the principal starts `try_launches` again at 0, so a death during a
   retry gets its one rerun. This rerun is not a second review, because no
   review finished.
4. **`status` is `planning`.** A split-pane IC can still run, so check first,
   as `full-path.md`'s "Resume after a kill" says. A territory with every plan
   on disk is done. Respawn the IC of each other territory with a fresh name
   and `Plan stop: on`, to write only its missing plans. Wait as "The planning
   stop" says, then run the review.
