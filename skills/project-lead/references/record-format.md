# Record format

This file is the spec of the goal record, for the scripts and for a person:
every file, field, value and transition. **The project lead reads
`record-commands.md`, not this file.** It reads one section here only when
`record-commands.md` or a step names that section.
`skills/orchestrator/references/orchestrator-record.md` owns the orchestrator's
own record, which is a different thing.

One directory per goal, outside the target repo:

```
~/.claude/crew/<goal-slug>/
├── charter.md        goal + falsifiable acceptance criterion
├── scout.md          the scout answers, and the suite, gate and setup commands, word for word
├── spec.md           the spec the plan phase wrote after scouting
├── design/           design.html and design.md of the design step (design-step.md)
├── diagnosis.md      investigation path only: repro, evidence, root cause, ruled out
├── split.md          slices → packages, with reasons, order and bands
├── state.json        deliverables, per-package state, band history, spend, escalations
├── decisions.md      every judgment call, with its citation, confidence, and timestamp
├── worktrees.json    IC name → worktree path → branch → session ids → orphaned
├── handover.md       the nine headings a window session reads, written at the hand-over and at a park
├── park/             prompt-<n>.md, the waiter's first prompt; park.log, one line per helper step
├── window/           the watcher's files: watcher.log, watcher.json, pending.jsonl, inbox.jsonl, events-<n>.jsonl, prompt-<n>.md
├── state.json.lock   the lock that crew-record.py and the SessionEnd hook take around each write
├── reports/          one report per package, written by its IC
├── plans/            one plan per package, written by its IC
├── closing-report.md the closing report of a run with an orchestrator
├── diffs/            one diff per deliverable, written by the project lead
├── evidence/         investigation path only: one file per evidence dispatch
├── review-worktrees/ one checkout per deliverable for a review run's skeptical reviews, removed at ship (here when `run.worktree_base` is this directory)
└── reviews/          raw reviewer output
```

Every relative path named in `state.json` resolves against this directory
root. `worktrees.json`'s `worktree` field is the one path that is already
absolute.

`record-commands.md`'s "Where the record is" owns the root rule. Both hooks
check both places. Set `$CREW_RECORD_ROOT` to keep two runs of one charter
apart, as an experiment does.

**`scripts/crew-record.py` writes `state.json` and `decisions.md`**, one
change per command, under the lock, in one atomic replace. It checks the field
names, the values and the state transitions that this file gives, and it
refuses a bad write with exit 2 and a message that names the valid values.
Its docstring states each check and owns the command line and the exact
rules. `record-commands.md` owns how the project lead calls it. A rewrite of
the whole file by hand costs a turn of output per transition, and is where
the invented session id came from.

**One call can run several commands**: `crew-record.py <record-dir> <command>
[--then <command>]...`. Every command that the docstring's usage block lists
can take part, and `init` only as the first. The call takes one lock and loads `state.json`
once, then runs each command in order. It is atomic. A refusal (exit 2) or an
`--if` that does not hold (exit 3), at any command, writes nothing to
`state.json` or to `decisions.md`. A `decision` in the call writes
`decisions.md` only after every command passed. `--reconcile` covers the whole
call. A call with no `--then` runs one command, as before.

## `charter.md`

The goal and its falsifiable acceptance criteria, as the principal wrote
them or as the project lead expanded a goal string. Ten optional lines,
each on its own, anywhere in the file:

- `Favour: time` or `Favour: spend` — what an older full-path split
  optimised: `time` split into parallel territories, and `spend` kept one
  territory and one IC. No run of today reads it.
- `Instruments: <name>, <name>, ...` — the repo-local skills or agents this
  run may dispatch. Comma-separated, each the exact name the
  principal would type to invoke that skill or agent in the target repo — a
  slash command without its leading `/`, or an agent's frontmatter `name`.
  `SKILL.md`'s "Every dispatch is named" owns what the line permits.
- `PR: draft` — the PR opens as a draft, and only the principal marks it
  ready. Without the line, `crew-step.py hand-over` opens the PR ready for
  review.
- `Issue: <owner>/<repo>#<n>` — a goal run's charter only, one line per
  GitHub issue the goal resolves. The PR body closes it
  (`simple-path.md`'s "End the run"), and the close at the ship word closes
  it when the merge did not (`crew-step.md`'s "close").
- `Gate: on` — a goal run's charter. The go-ahead gate is on: a round of
  the delivered window can wait for the principal's go-ahead before its push
  and its replies (`crew:delivered-window`'s "The go-ahead gate"). With no
  `Gate:` line, a goal run's gate is off.
- `Gate: off` — no round of the delivered window waits for the principal's
  go-ahead before its push and its replies. On a goal run it states the
  default. On a review run it turns off the gate, which is on there with no
  line.
- `Design approval: off` — a goal run's charter. The project lead sends the
  design and does not wait for its approval (`design-step.md`'s "The
  approval").
- `Assist: on` — a review run's charter only. Crew fixes the blocking
  findings itself and pushes to the PR branch (`crew:delivered-window`'s
  "Findings from a review").
- `Rounds: <n>` — a review run's charter only. The cap on the assist path's
  fix rounds. With no line, the cap is 3. `/crew:review`'s "The assist path"
  says what happens at the cap.
- `Re-review: skip when prose-only or under 20 lines` — a review run's
  charter only. After crew's own push, skip the re-review when the pushed
  diff meets either test. Prose-only means it touches only `.md`, `.txt` and
  `.mdx` files. Under 20 lines means the insertions plus the deletions that
  `git diff --shortstat` prints total fewer than 20. Either half can stand
  alone: `Re-review: skip when prose-only` or `Re-review: skip when under 20
  lines`. With no line, the re-review always runs.
- `Usage limit: <pct>` — the plan usage limit, a number. The orchestrator
  writes it into a goal it sends. `autonomy-contract.md`'s "The usage limit
  line" says what the project lead does with it.

`SKILL.md`'s "Take the goal" writes each `Issue:` line, and it writes
`PR: draft`, `Gate: on`, `Gate: off` and `Design approval: off` when the
principal asks for them in the goal or at launch, and "Standing
instructions" writes them for a `PR readiness: draft`, `Go-ahead: on` or
`Go-ahead: off` section.

## `diagnosis.md`

The investigation path's artifact. Written by the project lead,
absent from every other run. Five headings, in this order: `## Reproduction`,
`## Evidence`, `## Root cause`, `## Ruled out` and `## Outcome`. `Outcome` is
`fix` or `no change`, and `no change` ends the run at `work-complete`.
`investigation-path.md`'s "The diagnosis" owns what each heading holds, and
its "Ending two" owns the adversary review that a `no change` needs, saved to
`reviews/diagnosis-adversary.md`.

## `reports/`, `plans/`, `diffs/`, `evidence/`, and `reviews/`

Five directories hold per-run output. Each has one writer and a fixed
naming convention. Do not mix their contents.

- **`reports/`** — one file per package, `reports/<id>.md`. It holds that
  package's own IC's report and nothing else. A patch round's reply is not
  here — it sits under `reviews/`, beside the findings it answers. `state.json`'s `report_path`
  for a package always equals `reports/<id>.md`. It is also where the "fails
  before" evidence is kept: the IC's report names the red commit's
  sha and carries the criterion's failing output at it. No `state.json` field
  holds either — the commit is in `git log`, and the project lead re-runs the
  criterion at it rather than trusting a field. On the investigation path the
  evidence is `diagnosis.md`'s `## Reproduction` instead, and the fix package
  needs no red commit.
- **`plans/`** — one file per package, `plans/<id>.md`. It holds the IC's
  implementation plan (`ic-contract.md`'s "Write your plan first").
  `state.json`'s `plan_path` always equals `plans/<id>.md`. A plan can also
  carry `## Changed at start` and `## Revised after the plan review`, which
  `ic-contract.md`'s "Write your plan first" defines. This stays separate
  from `reports/` because the project lead's idle check must find a *report* on
  disk before it accepts a package, not a plan. The project
  lead's own decomposition is `split.md` at the record root, named apart from
  `plans/` so that an IC told to "write its plan into the record" cannot
  overwrite it.
- **`diffs/`** — the record's copy of the deliverable's whole change,
  written by the project lead so it never enters its own context:
  `diffs/<deliverable-id>-final.patch`, written after integration so it
  carries the shared-file edits. It is evidence of what the hand-over
  shipped.
- **`evidence/`** — what one evidence dispatch found on the investigation
  path, `evidence/<n>-<slug>.md`, absent from every other run. The project
  lead writes each file, because an `Explore` subagent carries no `Write`
  tool. `investigation-path.md` Phase 1 owns the name and the counter. These
  files are the evidence set the advocate of an investigation council is
  given (`council.md`), and `diagnosis.md`'s `## Evidence` points at them.
- **`reviews/`** — raw output from every reviewer, one file per
  review, never overwritten by a later one. **The critic files are history**:
  an older record can hold `reviews/spec-critic-r<n>.md`,
  `reviews/<deliverable-id>-split-critic-r<n>.md` and their reservation files
  `reviews/spec-critic-r<n>-instructions.md` and
  `reviews/split-critic-<deliverable-id>-r<n>-instructions.md`. No run writes
  them now, and `crew-stats.py` still reads the reports.
  Every report gives each finding a `Severity:` label, and ends with the
  three closing lines `Findings:`, `Verdict:` and `Blocking count:`
  (`review-output.md`).
  Five files per review round under a Claude reviewer, always, and five
  under a Codex reviewer, always. A review round is a skeptical round of a review run. An
  older goal record may hold the files of a goal check, which use the same
  names.
  Either runner adds the conditional reply file, and a review run's later
  round that resumes its reviewer adds `reviews/skeptical-r<n>-resume.md`,
  the resume prompt, which retires to `skeptical-r<n>-resume-attempt<k>.md`.
  All are named by the round `<n>` and none by a deliverable id, because the
  review is per branch head.

  **A Claude reviewer writes five:** `reviews/skeptical-r<n>.md`, the
  report, whose **first line is `Reviewed: <sha>`** — the head that review
  read, which a resumed run matches against `run.review_pending.head` rather
  than trusting the file name, and whose second line is `Source: result
  field` when the fallback supplied it. A report of an older goal
  run's goal check carries `Check: goal` after its `Reviewed:` line and after
  any `Source:` line, and `crew-stats.py` still reads it;
  `reviews/skeptical-r<n>-instructions.md`, the text the review was launched
  with; `reviews/skeptical-r<n>-result.json`,
  the child process's own JSON output, which the checks read;
  `reviews/skeptical-r<n>-result.stderr`, the runner's own stderr, redirected
  there by the same command; and `reviews/skeptical-r<n>-result.exit`, the
  same command's own exit status, the shell's `$?` redirected the same way.
  `scripts/review-run.py` writes the instructions file and
  `reviews/skeptical-r<n>-run.sh`, the script that runs the command, and on a
  goal run with a setup command `reviews/skeptical-r<n>-setup-done`, the
  marker that the setup ran in this round. A
  retry of a round does not overwrite these: it renames the attempt it
  replaces to `skeptical-r<n>-attempt<k>.md`,
  `skeptical-r<n>-instructions-attempt<k>.md`,
  `skeptical-r<n>-result-attempt<k>.json`,
  `skeptical-r<n>-result-attempt<k>.stderr` and
  `skeptical-r<n>-result-attempt<k>.exit`, `<k>` counting up from the highest
  already there, so the evidence of a failed attempt survives.

  **A Codex reviewer writes five:** `reviews/skeptical-r<n>.md`, the same
  report, which `scripts/review-run.py` transcribes from the runner's output
  with the second line `Source: codex output`, because a read-only sandbox
  cannot write it; `reviews/skeptical-r<n>-instructions.md`, the text it read
  on stdin; `reviews/skeptical-r<n>-result.txt` in place of the `.json`,
  holding the runner's own output; `reviews/skeptical-r<n>-result.stderr`,
  the runner's progress, its session id and its token count; and
  `reviews/skeptical-r<n>-result.exit`, its exit status. The script writes
  `reviews/skeptical-r<n>-run.sh` too. All but the script retire under the
  same rule, the `.txt` to `skeptical-r<n>-result-attempt<k>.txt`. A `.txt`
  with no `.exit` beside it is an attempt whose shell never finished.

  **Either runner's round carries the same conditional reply file**, when the
  report holds at least one finding to dispose of: `reviews/skeptical-r<n>-reply.md`,
  the project lead's adjudication of that report, one line per item it
  adjudicated — a finding, here, since the review reports only
  findings — with the project lead's label and its disposition — accepted
  with the package id it became, declined with its reason, or out of scope
  with the goal proposed for it. When the project lead's label differs from
  the reviewer's, the line names both. An older goal run's file ends with
  one closing line, `Verdict after labels: <accepted | patch round needed>`,
  which no run writes now. A report whose verdict is `accepted` and which states no
  findings needs no disposing of, so a review run's ledger writes none. On a review run, a claim in the auto-review
  bot's review on the current head is also an item to dispose of, so a round
  with one writes the file.

  **The plan review writes six files per round** (`plan-review.md`):
  `reviews/plan-review-r<n>.md`, the report that `plan-review.py` transcribes
  from the runner's output, whose first line is `Plans reviewed: <n>` and
  whose second is `Source: <runner> output` (an older record holds `Source:
  codex output`); `reviews/plan-review-r<n>-instructions.md`, the text the
  runner read on stdin; `reviews/plan-review-r<n>-run.sh`, the script that
  runs it; `reviews/plan-review-r<n>-result.txt`, the runner's output;
  `reviews/plan-review-r<n>-result.stderr`, its progress and, from Codex, its
  token count; and `reviews/plan-review-r<n>-result.exit`, its exit status.
  Round 1 reads every plan, and round 2, when one runs, the owed plans once.
  A retry and a resume rerun retire all but the script, to
  `plan-review-r<n>-attempt<a>.md`, `plan-review-r<n>-instructions-attempt<a>.md`,
  `plan-review-r<n>-result-attempt<a>.txt`,
  `plan-review-r<n>-result-attempt<a>.stderr` and
  `plan-review-r<n>-result-attempt<a>.exit`, `<a>` the attempt that made
  them, and write the script again.

  **`reviews/baseline.md` belongs to an older goal run.** The goal check
  wrote it, and no run writes or reads it now. A record may still hold one.

  **A review run writes one more file per skeptical round**, before the
  gate ask: `reviews/github-r<n>.md`, the draft GitHub review for round
  `<n>`. It opens with a `--- summary` section, the PR summary for the
  principal, which never posts. Then it holds the review body, then one block
  per inline comment with `path`, `line`, `side` and the text. It is a draft and no review, so
  `crew-stats.py` counts it as none.

  `crew-stats.py` counts none of the renamed files as a review. **A patch
  round from any other source writes the same reply file under its own
  `<round-id>`**: `reviews/<round-id>-reply.md`, where `<round-id>` is
  `<kind>-r<n>` — `ci-r1`, `pr-comments-r2`, `principal-r1` — with `<n>` one
  more than the highest already on disk under that name. Only a skeptical
  round carries the other four or five files, because only it runs a review
  (`crew:delivered-window`'s "Findings from a review"). **A line for an item
  the PR watch found also names the item's kind, id and author**, such as
  `review-comment 2468013579 octocat` or `check <link>@<startedAt> -`. A
  check has no author, so its author is `-`. They say where the item's reply
  goes on the PR, and they let a later wake skip an item a ledger already
  holds. A line the principal marked at the go-ahead ends with
  `no reply`, and its item gets no reply on the PR.

  **Every `<round-id>-reply.md`, of either kind, opens with the same header**,
  five lines and then a blank line, before the items:

  ```
  Round: <round-id>
  Source: <kind> <ref>
  Reply to: <where the reply goes>
  Opened at: <YYYY-MM-DDTHH:MM:SSZ>
  Head: <the sha this round covers>
  ```

  A review run's skeptical ledger adds a sixth line when a standing-instructions
  file holds an `Auto-review` section (`/crew:review`'s "Adjudicate"):

  ```
  Auto-review: <review id> <commit_id> current | stale
  ```

  It reads `Auto-review: none` when the bot posted no review. `stale` means
  the review's `commit_id` is an older head, and no claim came from it.

  Write `Opened at:` from `date -u +%Y-%m-%dT%H:%M:%SZ`, never from memory.
  It is the script's own shape, so `round open --opened-at` reads it back.
  The script refuses every other ISO-8601 form.

  `crew:delivered-window`'s "Write the round's reply file first" writes it,
  the same turn it writes the file. It is what lets a resumed session rebuild
  `run.rounds[<round-id>]` — `source`, `reply_to` and `opened_at`, with
  `replied_at: null`, and `go_ahead_at: null` on a round the go-ahead gate
  covers — from the file alone, when the kill landed between that
  write and the one meant to follow it (`crew:delivered-window`'s
  `references/ledger.md`, resume entry 1). Then
  `reviews/diagnosis-adversary.md` for the one advocate that argues against a
  report ending's root cause (the diagnosis is per goal, so this
  name carries no deliverable id). A shared filename per kind would let a
  later review silently destroy an earlier one, which is this run's only
  audit trail. The skeptical reviewer writes its own file, at the absolute
  path its instructions name (`review-output.md`); `scripts/review-run.py`
  transcribes it when the write was denied, and always for a Codex reviewer,
  which returns its report instead of writing one (`review-runner.md`).
  `plan-review.py` transcribes the plan review's report.

The project lead never has to parse a review to find a report or a plan. It reads
`report_path` or `plan_path` from `state.json` and opens that file directly.

**The IC writes both files, on either path.** When a sandbox denies the
write, the project lead transcribes them, as `simple-path.md`'s "Expect the
contents instead of the file" says.

## Goal-slug uniqueness

The project lead appends a short random suffix to every goal slug at creation
time, always — not only on a collision:

```
<kebab-case-slug>-<4 lowercase hex chars>
```

Example: `add-request-logging-a1b2`. `SKILL.md`'s "Take the goal" generates
the suffix once, when it creates the record directory. Crew runs several
goals in parallel sessions with no shared lock, so a
fixed-format slug with no randomness lets two similar goals collide. A random
suffix avoids the collision without needing a lock or an existence check.

## A goal with slices

A goal split into more than one PR has one **goal record** and one **slice
record** for each slice, beside it under the record root (`slices.md`). The
goal record holds `charter.md`, `scout.md`, `spec.md`, `split.md`,
`decisions.md`, and the slice list in `run.slices`. It holds no deliverable
and no package. `crew-step.py slices` creates each slice record at
`<record-root>/<goal-slug>-<slice-id>/`, with copies of those five files, the
slice's one package, a `plan` step `simple`, and `run.goal` and `run.slice`.
The copied charter ends with the line `Slice: <slice-id> of the goal record
<goal-record-name>.`, where `<goal-record-name>` is the directory name of the
goal record. That name can differ from the goal slug. A slice record is a
simple-path record in every other way: one deliverable, one branch, one PR,
its own watcher and its own window. A goal with one PR has one record and no
slice record.

**The one write into another record.** A session of a slice record writes
only its own record, with one exception: the goal-state reconcile,
`crew-record.py <goal-record-dir> slice reconcile`, which `crew-step.py
hand-over` runs after its own `deliver` write. It sets the goal record's
`run_state` to `delivered` when every slice record holds at least one
deliverable and each is `pr-opened` or `work-complete`. No session writes any
other field of another record.

## `split.md`

The project lead's decomposition, in markdown, one file per goal: one section
per slice, or one section for the one deliverable of a `simple` shape, and
one subsection per package. The plan reviewer reads it
beside the plans (`plan-review.md`). `plan-phase.md`'s "Write the split" owns
its format and its rules. Each package's `id`, `territory`, `band`,
`file_set`, `interface_contract` and `acceptance_criterion` hold the same
values in `packages[]`. An older record also holds the split critic's reviews
of earlier splits, as history.

## `scout.md`

The answers to the four scout questions, with their citations, and the suite
command, each gate command and the setup command, word for word. The plan
phase writes it after its scouting, and on the investigation path the project
lead session writes it. `plan-phase.md` owns its shape in "Scout", and the
source of each answer in "Your own dispatches". The run phase reads the
suite command from its `Suite:` line, and the CI check that runs the suite from
its `CI suite:` line. An older record has no `scout.md`, or one with no `CI
suite:` line, which reads as `none`.

## `state.json`

Top-level keys: `goal`, `goal_slug`, `deliverables`, `run`, `packages`.

### Deliverables

One entry per deliverable:

| Field | Meaning |
|---|---|
| `id` | referenced by each package's `deliverable` field |
| `branch` | the deliverable branch every package's IC branches from. Always `crew/<goal-slug>/<deliverable-id>`, except on an `under-review` deliverable. The slug carries the run's random suffix, which is what keeps two runs in one repo from generating the same branch name — deliverable ids restart at 1 every run. `null` on an investigation run that ends in a report: nothing is edited, so no branch is created. |
| `base` | the commit sha at the deliverable branch's head when it was created — the `<base>` in `git -C <wt> log <base>..HEAD`. A goal that stacks on the PR of another goal writes the new start here after a rebase onto a new base. `null` when `branch` is `null`. |
| `state` | one of `pending`, `in-flight`, `pr-opened`, `work-complete`, `under-review`, `abandoned`. `pr-opened`, `work-complete` and `under-review` are a deliverable's own terminal states, not `integrated` — a run stops at opening a PR, so no crew state ever means a deliverable reached `main`. The state stays `pr-opened` whether the PR opened ready or as a draft, and after it leaves draft. An older record holds `draft-pr-opened` for the same state, and every script reads it as `pr-opened`. `crew-record.py` refuses a new write of `draft-pr-opened`. `work-complete` means the work is complete and trusted but no PR was opened; `abandoned` means the work is not trusted. `under-review` is written only by a review run, for the one deliverable that is the colleague's PR. Its `branch` is the PR's head ref, its `pr_url` is the PR, and its `base` is the merge base. |
| `state_changed_at` | ISO-8601 UTC timestamp of this deliverable's last `state` transition |
| `pr_url` | the PR opened in `pr-opened`; `null` until then. Stays `null` in `work-complete`. There, the `branch` name is what the principal gets instead — or, for an investigation run that ends in a report and not a change, `diagnosis.md`. |
| `checkout_branch` | the branch the checkout was on before the run switched it, so the run can put it back. Both paths switch it and both write this field: `simple-path.md`'s "Create the branch" on the simple path, `full-path.md`'s "Create the branch and the worktrees" on the full path. `base` holds the sha at the deliverable branch's head, which is not the same thing. `null` for a detached head, and `null` on an investigation run that ends in a report, which never switches the checkout. Also `null` on a review run, which never switches the main working tree (`review-runner.md`, "Never review in the run's own checkout"). |
| `results` | the two result counts of this deliverable's PR, read from GitHub by `scripts/spend.py --write --results` at the close of the run (`crew:delivered-window`'s close). `{read_at, pr_url, pr_state, ready_at, review_comments, commits_after_ready, commits_after_ready_method, pushes_after_ready, force_pushes_after_ready}`. `pr_state` is `merged`, `closed` or `open`. `ready_at` is the time of the first `ready_for_review` event, or the PR's creation time when it was never a draft, or `null` when it never left draft. `review_comments` is `{total, inline, reviews, conversation}`: the inline review comments, the reviews with a body and the conversation comments that a person wrote. A bot's comment and a comment that carries crew's `<!-- pr-review:` marker do not count. `commits_after_ready` is the count of the PR's commits pushed after `ready_at`, or `null` with no `ready_at`. `commits_after_ready_method` says where the count came from: `push`, the repo activity API's pushes to the head ref, or `committer_date`, the commits' committer dates when that API gives no push, which is an estimate. `pushes_after_ready` and `force_pushes_after_ready` are the pushes and the force pushes after `ready_at` on the `push` method, and `null` on the other. Absent on a deliverable with no PR, on a review run, and on an older record. |
| `pr_base` | the base of the PR. `null` for the default branch, else the branch of the PR below. On a slice record, `crew-step.py branch` writes it, and `crew-step.py restack` writes `null` after the PR below merged. On a record that is no slice, the project lead writes it (`simple-path.md`'s "Create the branch"), and the project lead or a window session writes `null` after the PR below merged. `hand-over` opens the PR on it. Absent on a record that is no slice and stacks on nothing. |
| `checkout_restored` | `null` until the run ends. `true` when the run switched the checkout back to `checkout_branch`, as `simple-path.md`'s "End the run" says. Otherwise one sentence naming why it did not — a dirty tree, or a principal who keeps the deliverable branch. Stays `null` when `checkout_branch` is `null`: there was nothing to restore. |

Deliverables run sequentially, so at most one is ever
`in-flight`.

### Per-package fields

| Field | Meaning |
|---|---|
| `id` | the package's identity. Used to name its files: `reports/<id>.md` and `plans/<id>.md`. |
| `deliverable` | the `id` of the deliverable this package belongs to, from the `deliverables` list above |
| `territory` | the file-tree region this package's IC owns |
| `state` | one of `pending`, `in-flight`, `integrated`, `abandoned`. See State transitions below. |
| `state_changed_at` | ISO-8601 UTC timestamp of this package's last `state` transition |
| `band` | one of `standard`, `deep`. `band-rubric.md` is the authority for what a band means; this field only stores the value, which never changes after the split. An older record can carry the value `light`, and a `band_history` list; both are valid history, and `crew-stats.py` still reads them. |
| `file_set` | the package's declared, disjoint file list. The plan review's file-set question checks it (`plan-reviewer.md`). |
| `interface_contract` | `{consumes, produces}` with exact signatures. The only channel between isolated ICs. |
| `acceptance_criterion` | the executable test, or the checklist the project lead applies itself, that proves the package is done. Also what makes a respawn idempotent after a crash. |
| `base` | the sha in this package's worktree when the project lead dispatched it. For a territory's first package that equals the deliverable's `base`; for each package after it, the worktree head when the previous package was accepted. `<base>..HEAD` is what makes a review diff cover this package and not its predecessors in the same worktree. |
| `fix_rounds_used` | integer, capped at two. After a crash, `--resume` respawns an IC from its worktree. Without this persisted, the round count resets and the breaker never fires. |
| `nudges_used` | integer, capped at one per dispatch (`simple-path.md`'s "The idle nudge"). Counts the current dispatch only, so every re-dispatch of the package resets it to 0. Persisted because a resumed session holds no memory of a nudge it already sent. |
| `ic_name` | the name of the agent assigned to this package. On the full path it cross-references `worktrees.json`, which maps this name to a worktree path; without it, nothing maps a package back to the worktree that must verify it. `simple-path.md`'s "Dispatch the IC" and `full-path.md`'s "Create the branch and the worktrees" write it; `SKILL.md`'s "Every dispatch is named" owns the naming rule itself. |
| `round` | the `<round-id>` of the round that wrote this package, a key into `run.rounds`. The round holds the source and the reply, so the package holds neither. A change-request package carries this field too, when the message that raised it also raised an accepted finding — `crew:delivered-window`'s "A message that holds a finding" — and not otherwise. Absent on every other package, and that absence is what says the package belongs to no round. |
| `pushed_at` | ISO-8601 UTC timestamp of this package's **publication**, `null` until it happens. A branch with a remote is published by a push that succeeded, and the project lead stamps this right after it — never before, and never after one that failed. A branch with no remote is published when the work commits, so `crew-record.py integrate --published` stamps it in the integration write and no push is ever owed. One push can carry several packages of one round, and it stamps each. |
| `red_checks` | list of `failed` or `passed`, oldest first. `crew-step.py verify --red` appends one string each time it runs the criterion at the red commit, through `crew-record.py package <id> set red_checks`. `failed` is the correct result: the criterion failed at the red commit. `passed` means the criterion passed there, so the test proves nothing. A check that ran no criterion (a dirty tree, a failed switch to the red commit), or whose criterion a limit stopped, appends nothing, and a later run never erases an earlier result. A package of an older record lacks the field. `crew-stats.py` counts the results, and an absent field adds nothing. |
| `plan_path` | always `plans/<id>.md`. The IC's plan, written before its report. |
| `report_path` | always `reports/<id>.md`. Points into `reports/`. |

### State transitions

```
pending ──▶ in-flight ──▶ integrated   (terminal)
   │             │
   └────┬────────┘
        ▼
    abandoned                          (terminal)
```

- `pending → in-flight`: the project lead dispatches an IC for the package. Every package gets one, however small the change is.
- `in-flight → integrated`: the project lead's verification passed (`simple-path.md`'s "Verify before you believe"), and the package's work is on the deliverable branch with the suite green there, or left to CI, or with the no-suite outcome `simple-path.md`'s "Verify before you believe" defines. On the full path that is its own merge and suite run; on the simple path the work is already on the branch, so it is the suite run alone. In the delivered window one write does it: `crew-record.py integrate <package-id>` marks the package (a review run adds `--review-head <sha>`, which writes `run.review_pending` in the same write), and the publication that follows is a timestamp on the package, not a state (`crew:delivered-window`).
- `pending → abandoned` or `in-flight → abandoned`: a re-plan drops the
  package, or the fix-round breaker parks it.
- `integrated` and `abandoned` are both terminal. Neither has an outgoing
  transition. Correcting integrated work never revises the same
  record — it creates a new package in `pending`.

`crew-record.py` checks every package, deliverable and `run_state` write
against these arrows, on `run state`, `run set run_state`, `deliver`, `ship`,
`deliverable <id> state`, `package <id> state` and `integrate`. A write that
keeps the same state always passes, so a rerun is safe. A refusal names the
current state and the states it can go to.

A deliverable follows the same shape, with `pr-opened`,
`work-complete` and, on a review run, `under-review` in place of
`integrated`:

```
                        ┌──▶ pr-opened         (terminal)
                        │
pending ──▶ in-flight ──┼──▶ work-complete     (terminal)
   │ │          │       │
   │ └──────────┼───────┴──▶ under-review      (terminal)
   └─────┬──────┘
         ▼
     abandoned                                 (terminal)
```

- `pending → in-flight`: the project lead dispatches the deliverable's first
  package. On the investigation path a diagnosis deliverable has no package,
  so the first evidence dispatch moves it.
- `in-flight → pr-opened`: every package integrates and the project lead
  opens the PR.
- `in-flight → work-complete`: every package passed the project lead's own
  verification, and the push or the PR was impossible or refused
  (`simple-path.md`'s "End the run"). This state is terminal: a patch round
  leaves the deliverable `work-complete`. Or the run took the
  investigation path and its `diagnosis.md` `Outcome` is `no change`, so there
  was never a PR to open.
- `pending → under-review` or `in-flight → under-review`: written only by a
  review run, in the `deliver` write, for the one deliverable that is the
  colleague's PR. `/crew:review` adds that deliverable and delivers it in the
  same turn, so it goes from `pending`. A review run
  has no package of its own at the hand-over. The packages it creates later
  are the delivered window's patch-round packages, and only when its charter
  carries `Assist: on`.
- `pending → abandoned` or `in-flight → abandoned`: a re-plan drops the
  deliverable.

`pr-opened`, `work-complete`, `under-review`, and `abandoned` are all
terminal. None
has an outgoing transition.

These arrows are **transitions**: one-way project lead decisions. A
**reconciliation** is different — after a crash, `--resume` rewrites
`state.json` to match git, and that correction may move a wrongly recorded
value in either direction. `--reconcile` lets that write skip the transition
check, and never the value check, on `run state`, `run set run_state`,
`deliverable <id> state` and `package <id> state`. On any other command it
exits 2. `resume.md` owns when a reconciliation runs, and the rule that keeps
a deliverable in `work-complete`, which git cannot prove.

Write the deliverable's `work-complete` and the run's `delivered` in **one**
write, with `deliver`. The one write keeps
the record true. Split across two, a crash between them leaves `work-complete`
under an `active` `run_state` — a record that says the run is still working on
a deliverable it closed. The resume rule reads the deliverable's state, not
the run's (`resume.md`), so it enters the delivered window
either way. The one write protects the record, not the resume.

### At creation

A new package starts `pending`, with `fix_rounds_used: 0`, `nudges_used: 0`,
`ic_name: null`, and `base: null` until it is dispatched. `package add` writes
each of these defaults, and `plan_path` and `report_path`, when the JSON leaves
it out, and exits 2 with no `id`. `deliverable add` writes `state: pending`
when the JSON leaves it out. A package written in the delivered window starts
with `pushed_at: null` as well, and carries a `round` only when a patch round
wrote it. A record written before T58 can also carry `plan_approved_at`, from
the plan gate that step retired. Read it as history, and write
it on no new package. `plan_path` and `report_path` name files that do not
exist yet. On the simple path there is one package and no
territory, so `worktrees.json` gets no per-IC entry; `ic_name` is still written
there, at "Dispatch the IC" (`simple-path.md`), before every dispatch. The
project lead writes `worktrees.json` there only when it cut the deliverable a
checkout of its own (`worktrees.json` below).

### What a delivered-window round still owes

A resume in `delivered` reads these obligations here, and infers no other
from a `null` field:

- **A package owes a dispatch** when its `base` is `null`. It was written
  and never sent, so dispatch it (`simple-path.md`'s "Dispatch the IC").
- **A package owes a publication** when it is `integrated`, its `pushed_at`
  is `null`, its branch has a remote and its round carries no
  `push_refused`. It owes nothing yet while any round the go-ahead gate
  covers holds `go_ahead_at: null`. The resume list of `ledger.md`
  sends you here for the same push, from the head's side. Push, then stamp
  `pushed_at`. A branch with no remote owes nothing, because the
  integration stamped it, and a round that records
  `push_refused` owes nothing either — the principal was told the head is
  unpublished. A package with no `round` came from a change request whose
  message raised no finding, so nothing records a refusal for it and a resume
  simply tries the push again.
- **A run owes a reply** when an entry in `run.rounds` holds a `null`
  `replied_at` and every accepted entry in its reply file is complete, and,
  on a round the go-ahead gate covers, only once its `go_ahead_at` is set.
  An all-declined round that waits for the go-ahead owes nothing yet. The
  file is already on disk, so `reviews/<round-id>-reply.md` is sent as it
  stands and `replied_at` follows. A resumed session reaches this through
  entry 7 of `ledger.md`'s resume list, which owns the order, and
  entry 6 there fills a ledger line the kill left empty.

- **A run owes an answer** when `run.window.awaiting` is set. The ask went
  out, and the round waits for an inbox line. The resume asks nothing again.
  The session that the answer starts reads `awaiting`
  (`crew:delivered-window`'s "The go-ahead gate").

Two obligations sit outside this rule. `run.review_pending` is a review
run's alone. A package still `pending` or `in-flight` belongs to `ledger.md`'s
"A round killed mid-flight".

### Per-run fields (inside `run`)

| Field | Meaning |
|---|---|
| `run_state` | one of `active`, `blocked`, `delivered`, `interrupted`, `complete`. See `run_state` transitions below. `delivered` means every deliverable holds a terminal state and the project lead has ended its turn. A window session answers questions, changes to the PR, a review's findings and the word that the work shipped, from the principal or from the deploy poll (`crew:delivered-window`). The watcher starts each window session. `complete` means that word came. |
| `kind` | a string. `"review"` on a review run, written by `/crew:review` with `run set kind` at the record's creation. Absent on a goal run, which means `goal`. A review run has no round limit: `crew-record.py`'s `arm_review` arms every head. A goal run runs no review and arms none. |
| `path` | `"change"` or `"investigation"`: the path the project lead picked at `SKILL.md`'s "Take the goal". `crew-record.py init --path` writes it in the write that creates the record. A run that starts on the investigation path keeps `"investigation"` when it ends in a fix. A review run writes none. Absent on an older record. `crew-stats.py` counts the runs per path, and `resume.md` reads it. The same write adds the `path` entry of `steps`. |
| `slices` | the goal record of a goal with more than one PR: the slice list, in slice-list order, each `{id, record, reason, stacks_on, package}`. `id` is the slice id. `record` is the goal slug of its slice record, `<goal-slug>-<id>`. `reason` is one line. `stacks_on` is the id of the slice below, or `null` for the default branch. `package` is the JSON object that `package add` takes. An entry can also hold `land_together`, a boolean: `true` on each slice of a stack that merges whole, from its top PR (`plan-phase.md`'s "Choose the shape" sets it). An absent field means `false`, and `slice add` refuses a value that is not a boolean. Only `crew-record.py slice add` writes it, in the plan phase's mirror call and at a refactor-first slice (`plan-review.md`). `run set`, `run append`, `run delete` and `run remove` on it exit 2. Absent on every other record. |
| `goal`, `slice` | a slice record only: the directory name of its goal record, and its slice id. An older slice record can hold the goal slug in `goal`. `crew-step.py slices` writes both. Absent on every other record. |
| `gh_stack` | `{ok, detail, at}`, the result of the `gh-stack` launch check. `ok` is `true` when `gh stack --version` ran, `detail` is the version or the error, and `at` an ISO-8601 UTC time. `crew-step.py launch-check` writes it. `plan-phase.md`'s "Write the split" reads it. Absent on an older record. |
| `steps` | the step log: a list, one entry per step that ran, in order, each `{step, at, detail}`. `step` is one of `path`, `launch-check`, `sweep`, `plan`, `branch`, `verify`, `hand-over`, `cleanup`, `park`, `unpark`, `slices`, `restack` and `close`. `at` is an ISO-8601 UTC time that the script stamps. `detail` is one line, or `null`. `crew-record.py init --path` writes the `path` entry, with the path as `detail`, in the write that creates `state.json`. The plan phase writes `sweep` with `crew-record.py step`, chained to the sweep's last write (`autonomy-contract.md`'s "The preference sweep"). It writes `plan`, with the shape `simple` or `slices` as `detail`, in the split's mirror call, the call that adds the package or the slices (`plan-phase.md`'s "Write the split"). `crew-record.py` refuses a new `full`. An older record can hold `full`, and it reads as before (`resume.md`). So a record with packages from a run of today holds a `plan` step, and a record with packages and no `plan` step is older. Each `crew-step.py` subcommand writes its own entry: `crew-step.md`'s "The step entry" owns when it writes and the `detail` of each. `crew-record.py step` refuses an unknown name and a `detail` with a newline, and `run set`, `run append`, `run delete` and `run remove` on `steps` exit 2 and name `step`. `resume.md`, `plan-phase.md`'s "Where you enter" and `SKILL.md`'s "Start the run phase" read it, and no script does. Absent on an older record. |
| `dispatch_modes` | an object keyed by session id, each value `"teammate"` or `"subagent"`: the mode `SKILL.md`'s "Every dispatch is named" read from that session's first named dispatch, written with `run set dispatch_modes.<session id>`. A resumed session adds its own key, so a run that changed mode keeps both. Absent on an older run. |
| `pr` | an object, written once by `/crew:review` at the record's creation, and absent on a goal run. It holds at least `owner`, `repo`, `url`, `author`, `base_ref`, `head_ref` and `merge_base` (strings), `number` (an integer) and `cross_repository` (a boolean). |
| `session_ids` | a list, not a single id. The project lead's own session id, read from `$CLAUDE_CODE_SESSION_ID` (see below), appended to on every `--resume`, for the same reason as `worktrees.json`'s `session_ids` below. It is also what prices the run: `spend.py` reads each id's transcript subtree (Spend below). |
| `review_rounds` | an integer: how many review rounds this run has entered, the skeptical review's on a review run. Starts at 0, and absent means 0. It names the round whose files are `reviews/skeptical-r<n>.*`. A goal run's record from before the goal check was cut may hold a 1. |
| `interruptions` | a list, one entry for each time the `SessionEnd` hook marked the run `interrupted`, in order: `{at, stage, reason}`. The hook writes it in the same locked write that sets `run_state: interrupted`. `crew-record.py` does not write it, and `run set interruptions` is only a repair. A run that is interrupted, resumed and interrupted again keeps every entry, and `--resume` does not change the list. `at` is an ISO-8601 UTC time. `reason` is the `reason` of the `SessionEnd` input as a string, or `null` when the input has none. `stage` is one of six values, read from `state.json` alone, and the hook takes the first rule that matches, in this order: `after-hand-over` when `run.delivered_at` is set, which includes a delivered run that went `blocked` in the window; `slices` when `run.slices` is not empty; `review-round` when `run.kind` is `review`; `package-in-flight` when one package or more has the state `in-flight`; `before-hand-over` when one package or more is `integrated` and none is `in-flight`; `before-dispatch` in every other case. `stage` is `null` when the hook cannot read the record. A skipped run gets no entry. `crew-stats.py` groups interrupted runs by the last stage: `after-hand-over` is the group after the hand-over, and every other stage is the group before it. A record with no list is older: `delivered_at`, or every deliverable terminal, puts it after the hand-over. Absent on an older record. |
| `review_pending` | a review run's field: `{head, round}` — the branch head sha a review round is owed on, and the round reserved for it — or `null` when none is owed. One object, not two fields, so the sha and the round it names cannot disagree. Every arming goes through `crew-record.py`'s `arm_review`, reached by `deliver --review-head` at the hand-over, by `integrate --review-head` when a delivered-window package integrates, and by `arm-review --head` on its own. `crew-record.py` exits 2 on those on a goal run. `arm_review` arms nothing when the head is the `skipped_head` of round `review_rounds` in `review_reviewers`: the principal skipped that review, and the skip settles the head. `run set review_pending null` is for clearing it and nothing else, and the `skip` of `scripts/review-run.py` clears it too. A goal run's record from before the goal check was cut may hold the field: no script reads it. |
| `unreviewed_heads` | a list of `{head, reason, at}`, written by an older `crew-record.py` for each branch head that was handed over or pushed with no review armed for it. No script writes or reads it now. Absent on a record that never had one. |
| `review_results` | an object keyed by round number, each value `{exit, denials_ok, report_ok, denied, at}`: the outcome of the four checks `scripts/review-run.py` runs over a finished review. `denials_ok` is the outcome of check 2. `denied` is a list of the `tool_input` strings of every denial the review hit, `[]` when it hit none, and `"not applicable: codex"` for a Codex reviewer, which reports no denials. An older record can hold `"not applicable: <runner>"` for another runner. Adjudication reads `denied`. An entry written before T79 has none. A round with no entry has not been checked, whatever sits in `reviews/`. A round that the principal skipped has no entry. Absent until the first check. A review run's checks decide what a passing entry permits. |
| `review_session_ids` | a list of session ids, one per Claude review process this run started, a skeptical round (or, in an older goal record, a goal check), or a plan review that a Claude reviewer ran (`scripts/plan-review.py` appends its id before the launch). `scripts/review-run.py` generates each id of a Claude round and appends it **before** it launches that review, then passes it to the review as `--session-id`, so a review that dies halfway is still priced. A Codex id never goes here. `spend.py` prices these transcripts into the run and `crew-stats.py` reports them. **Both hooks ignore this field.** An id here is a foreign session, so it never goes in `run.session_ids`, whose ending marks the whole run `interrupted` (`hooks/session-end.py`). Absent until the first review. |
| `review_sessions` | an object keyed by round id (`skeptical-r<n>`). Each value is `{runner: "claude" \| "codex", session_id, resumed_from: <round id> \| null, fresh_reason: null \| <string>}`: the reviewer session that round ran in, the round whose session it resumed, and, for a later round that launched fresh, why. A review run's round finds its predecessor's session here. A Claude round writes the entry before the launch. A Codex round writes it after the run, from the `session id:` line of `-result.stderr`, with `session_id: null` when no such line exists. Codex ids go only here, never in `review_session_ids`, which `spend.py` prices as Claude sessions. `scripts/review-run.py` makes every write. Absent on a record from before T76, so its next round launches fresh. |
| `review_reviewers` | a review run's field: an object keyed by round number, each value `{runner, model, effort, source, at, codex_tokens}`, the skeptical reviewer of that round. `runner` is `codex` or `claude`. `source` is `principal`, `charter`, `repo`, `machine` or `default`, the source of the `Skeptical reviewer` setting that won (`review-runner.md`'s "The reviewer"). A `principal` entry holds `principal_word` too, the principal's words. `codex_tokens` is the sum of the Codex tokens of every attempt of the round, whatever runner the round ends on, and `spend.py` counts it. A round the principal skipped holds `skipped_by: "principal"`, `skipped_word`, `skipped_at` and `skipped_head`, the head the skip settles: no reviewer read that round. `scripts/review-run.py` writes it at each launch, and a retry overwrites the reviewer keys. `crew-stats.py` reports it. Absent on an older record. |
| `review_block` | a review run's field: `null`, or `{round, reviewer, cause, evidence, blocked_at}`, the open block of a skeptical round whose reviewer cannot run. `reviewer` is `{runner, model, effort, source}`, or `null` when no setting line parsed. `cause` is `setting`, `absent`, `not logged in`, `quota`, `timeout` or `failed` (`review-runner.md`'s "When the reviewer cannot run"). `evidence` is one line from the runner's own output. While it is set, the run waits for the principal. `scripts/review-run.py` writes it and clears it on the principal's answer. Absent until the first block. |
| `review_block_history` | a review run's field: a list of events, each `{at, event, round, ...}`. `event` is `blocked`, with `cause`, `evidence` and `reviewer`; `try again`, with `words`; `another reviewer`, with `words` and `reviewer`; or `skip`, with `words`. `words` are the principal's own words. The last `another reviewer` event names the reviewer of every later round of the run. `scripts/review-run.py` appends every event. Absent until the first block. |
| `repo` | the absolute path to the target-repo clone the project lead was launched in, written at `SKILL.md`'s "Take the goal" from `git rev-parse --show-toplevel`, before any step can need it. On a free checkout the two are equal; on a held one, `checkout` is the worktree this run cut and `repo` is the clone it was cut from. **It is the path that outlives the run's own worktrees**, so every `worktree add`, `remove` and `prune` runs against it — the removal at "End the run", and every skeptical review. Every run has one: "Take the goal" writes it before the path is chosen. |
| `rounds` | an object keyed by `<round-id>`, one entry per patch round, written with `round open` when the project lead opens the round and before it writes any package (`crew:delivered-window`'s "Findings from a review"). The clock writes the three stamps: `round open` writes `opened_at`, `round go-ahead` writes `go_ahead_at`, and `round replied` writes `replied_at`. `crew-record.py` refuses a `run` write to a stamp, and names those three commands. Each value holds: `source`, the `{kind, ref}` pair below; `reply_to`, where the reply goes; `opened_at`, an ISO-8601 UTC timestamp; `replied_at`, the timestamp of the send that delivered `reviews/<round-id>-reply.md`, `null` until it happens; `go_ahead_at`, the timestamp the principal's go-ahead to push and reply landed, `null` until it does, and absent on a round the go-ahead gate does not cover, a later skeptical round that posted with no wait included (`crew:delivered-window`'s "The go-ahead gate"); and `push_refused`, a `{at, reason}` written only when the remote refused this round's push twice. A round entry with a `null` `replied_at` is the one thing that says a reply is still owed, and a round with no package at all still has one, so an all-declined round knows its own reader. Absent until the first patch round. |
| `rounds[].source` | `{kind, ref}`. `kind` is one of `ci`, `pr-comments`, `principal` and `skeptical`. `ref` names the one source of that kind. For `pr-comments` it is the PR URL. For `ci` it is the failing run's URL, or the PR's checks page URL, `<pr_url>/checks`, when one wake found failures in more than one run. For `principal` it is the principal's session name or `"typed"`, and for `skeptical` it is `skeptical-r<n>`. |
| `rounds[].posted_review_id` | an integer, the id of the GitHub review that a review-run round posted. Absent on a goal run. |
| `rounds[].reply_to` | where this round's reply is sent, decided by `kind` and written when the round opens. **`pr-comments` and `ci` are the PR.** Each item gets its own reply there, placed by the kind and id on its ledger line: a `review-comment` in its own thread, a `review` or a `comment` as a PR comment that quotes its first line, and a `check` as a PR comment that links the failing run. **Every comment the project lead posts on the PR ends with the marker line `<!-- pr-review: <round-id> <item id> -->`**, the id of the item it answers, whatever the round's kind (`crew:delivered-window`'s "Send the reply file"). `principal` is the channel the message arrived on. `skeptical` is the record alone — the reply file is the reply, and the next status message to the principal names its path. On a `run.kind: review` run, a `skeptical` round's `reply_to` is the PR URL, and the reply is the review posted there. |
| `watch` | `{last_polled_at, seen_ids, head, draft, queued, conflict}`, the cursor of the PR watch. `last_polled_at` is the ISO-8601 UTC time the next poll reads from: a `review` or `comment` older than it is not reported. `seen_ids` lists every item id the watcher has queued, a check's `<link>@<startedAt>` id and a `dismissed` line's `<review id>@dismissed` id included, and the id of a `ready`, `merged`, `queued`, `dequeued`, `closed` or `conflict` line excluded. `head` is a sha, the last PR head the watcher knows. `draft` is the last draft state the watcher knows. `queued` is a boolean, `true` while the PR is in the merge queue as far as the watcher knows, and `pr-watch.sh` reads it at start. `conflict` is a boolean, `true` from a `conflict` line until a poll reads `mergeable` as `MERGEABLE`, prints a `push` line or prints a `ready` line, and `pr-watch.sh` reads it at start. An absent `queued` or `conflict` reads as `false`. The watcher writes the cursor with `watch-step.py ack` after it queues each batch (`pr-watch.md`'s "The cursor write"), and `window-watch.py start` writes the first one (`pr-watch.md`'s "The first cursor"). A window session never writes it. A record from an older build can hold a `held` key: the next `watch-step.py ack` prints each item once, `window-watch.py` writes each line into `window/watcher.log`, and the `ack` removes the key. Nothing else reads it. The project lead writes no `run.watch` after `window-watch.py start`: its own pushes and ready flips go in `run.window.own`. Absent on a run that never had a PR. |
| `deploy` | `{environment, workflow, timeout_minutes, source, since, ended}`, what the deploy poll reads. `environment` is the GitHub deployment environment to watch, and `workflow` is the GitHub Actions workflow name. Each is `null` when unused. Both `null` is the default: the poll reads the repo's GitHub deployments, matches the newest deployment of the merge commit with `production_environment` true or an environment named `production` or `prod`, and falls back to a `deploy` or `release` Actions run when the repo has no deployment (`pr-watch.md`'s "The deploy poll"). `timeout_minutes` is a positive integer, how long the poll waits for a result. `source` is the name of the source whose `Deploy` section won (`SKILL.md`'s "Standing instructions"), or `default`. `since` is the ISO-8601 UTC time the watcher decided the poll, and the timeout counts from it. `ended` is `null`, or the kind of the deploy line that ended the poll: `deployed`, `no-deploy`, `deploy-failed`, `deploy-timeout` or `closed`. While `ended` is set, the script prints nothing. Written by the watcher on a `merged` line, as `pr-watch.md`'s "The deploy poll" says, which owns the winning `Deploy` and the flags, and `ended` by its own write for each of the five deploy lines. Absent until then, and absent for good when the winning `Deploy` is `none` or `manual`. |
| `window` | `{watcher, session, sessions, awaiting, own, model, merged_seen, merged_stage_at, close, restack, rebase, hold, intake, poll, quiet, cap}`, the state of the window after the hand-over. Written by `window-watch.py` through `crew-record.py run set`, except where a row below names another writer. Absent before `window-watch.py start`. |
| `window.watcher` | `{pid, started_at}`, the watcher process, or `null` after the final `done` or a forced stop. `ensure` starts a new one when the pid is dead. The heartbeat and the poll times are in `window/watcher.json`, never here. |
| `window.session` | `null`, or `{name, status, events, started_at, handle, session_id, stale_at}`, the one session that holds the slot. `name` is `<record slug>-w<n>`. `status` is `launching` before the launcher call, `live` after it, and `done` after `window-watch.py done`. `events` is the event file name. `handle` and `session_id` come from the launcher, and are `null` for a slot taken with `claim`, which also sets `claimed` to `true`. `stale_at` is `null`, or the time the tab had no record write after the cap. After `done`, the entry also holds `ended_at`, and `final` (`true`) when the session ended with `--final`. An event file stays until the session ends with `done`. |
| `window.sessions` | a list, appended when a session ends: `{name, events, handle, session_id, started_at, ended_at}`. |
| `window.awaiting` | `null`, or the list of round ids that wait for a go-ahead answer. A window session writes it before it asks and ends, and clears it when the answer lands. The watcher never reads it. |
| `window.own` | `{pushes, ready}`. `pushes` lists the head shas that a window session or the project lead pushed. `ready` lists the ISO-8601 UTC times of the ready flips that either made. The writer writes the whole list before the push or the flip, so the watcher starts no session for its own act. The watcher only reads it, and one `ready` entry covers one `ready` line. This holds for every push and flip after `window-watch.py start`, the project lead's included. |
| `window.model` | the model of a window session. `window-watch.py start` writes it from `--model`, else from the standing-instruction section `Window model`, else `opus`. |
| `window.start` | `lean` or `full`: how a window session starts. `window-watch.py start` writes it from `--start`, else from the standing-instruction section `Window start`, else `full`. The watcher gives `--lean` to `launcher.py window` only for `lean`. An older record with no `window.start` starts full. |
| `window.merged_seen` | the `at` time of the `merged` line that the watcher already handled, so the watcher handles the merge once. |
| `window.merged_stage_at` | the ISO-8601 UTC time the stage `merged` reached the orchestrator record. The watcher writes it after its own stage call at a merge with a deploy poll to follow, `crew-step.py close` after its `stage-merged` step, and a window session after it writes the stage at a merge under `Deploy: manual`. While it is absent on a goal run with `run.orchestrator`, a `merged_seen` and a deploy poll, the watcher retries the stage call on each poll. Absent before the stage. |
| `window.close` | `{word, started_at, done, failed, ended_at, listeners_told}`, the progress of `crew-step.py close` (`crew-step.md`'s "close"). `word` is `deployed`, `no-deploy`, `merged` or `principal`. `done` lists the close steps that passed, in order. `failed` is `null`, or `{step, at, error, session}` for the step that stopped the last call. `session` is `null` until the watcher starts the one window session for that failure, and the watcher writes it in the same call as `window.session`. `listeners_told` is `true` after a rerun cleared a `failed` with step `listeners`: a session was told of the run's listeners, and the `listeners` step passes. It is absent before that. `ended_at` is the time of the close's last write, which also writes the `close` step entry. Written by `crew-step.py close`, and `failed.session` by the watcher. The watcher writes `failed` too, when its close stopped and wrote none: `step` is the step of the last `FAIL` line, or `close`, and `error` is that line with no `FAIL ` prefix. With no `window.close` in the record, it writes the whole object with the close's word. While it is set with no `ended_at`, `window-watch.py ensure` restarts a dead watcher of a `complete` run, and the watcher runs the rest of the close, or starts the session that `failed` owes. Absent before the close. |
| `window.rebase` | `null`, or the state of a window session's rebase of a PR that is no upper slice (`crew:delivered-window`'s `merge-request.md`, "Rebase onto the base"): `{from, remote, base, at}`. `from` is the local head before the rebase, `remote` the remote head before the rebase, or `null` when the remote has no such branch, `base` the branch it rebases onto, and `at` the ISO-8601 UTC time of the write. Written by a window session before the rebase, and set to `null` after the push or the ask. A set value at the start of a session is a rebase that a kill stopped, and `remote` stays the push lease. Absent before the first rebase. |
| `window.restack` | `null`, or the state of a `crew-step.py restack` on a slice record: `{from, lower, remote, target, resolved, verified, comment, report}`. `from` is this branch's head before the rebase, `lower` an object of the heads of the branches below, `remote` the remote head before the rebase, or `null` when the remote has no such branch, and `target` the branch it rebased onto. `restack` writes these four before every rebase, unless a restack that a kill stopped is in the record. `resolved` is an object of each resolved file and its hunk count. `verified` is the head that passed the checks, written with the `own.pushes` entry before the push. `comment` is the URL of the resolution's PR comment. `report` is `null`, or `{key, escalation, comment, ask}` after a conflict that the resolution did not finish: the conflict's key, the index of its `restack conflict` escalation, the URL of its PR comment and the orchestrator question id. The report write sets `from` to `null`. A pass of `restack` sets the whole object to `null`, and answers each open `restack conflict` escalation. `crew-step.md`'s "restack" owns when each field is written and how a rerun reads it. Written by `crew-step.py restack` alone. Absent before the first restack. |
| `window.intake` | a boolean. It is `true` after `start`, and `false` after `stop --session`: the watcher starts no new session. `window-watch.py status` prints it. An older record may hold `window.hold`: the watcher ignores it. |
| `window.poll`, `window.quiet`, `window.cap` | the seconds of the poll interval, of the quiet wait before a burst and of the burst cap, from the flags of `start`. |
| `checkout` | the absolute path this run does its git work in, written at `simple-path.md`'s "Create the branch". It is the target repo the charter named, unless another run already held that checkout — then it is the worktree this run cut, registered in `worktrees.json`. On a `run.kind: review` run it is the review worktree, and `/crew:review` owns its path. Every git command, the test suite and the push run against it. It is not where the run's transcripts live: those follow the session's own working directory, which the launch fixed. Absent on an investigation run that ends in a report, which creates no branch. |
| `worktree_base` | the absolute path every worktree of this run lives under: territory worktrees and a held checkout under `worktrees/`, the review worktree under `review-worktrees/`. Written at the preference sweep by `crew-step.py launch-check`, which runs the `base` check of `autonomy-contract.md`'s "The launch checks", in the call that writes its step entry. It is `<record-dir>`, or `<repo>/.claude/worktrees/crew/<goal-slug>` in a worktree-isolated session whose guard refuses `<record-dir>`. Absent on a record written before T80 and on a review run: read `<record-dir>` then. |
| `principal` | who to send an escalation to, when the goal did not arrive in this session. The `from-name` of the `<cross-session-message>` that carried the goal; `autonomy-contract.md` owns which name to write. When `run.orchestrator` is set, a later message can replace it (`orchestrator-report.md`'s "A new orchestrator name"). Absent when a human typed the goal in this session, and a `--resume` session that finds it absent escalates in its own pane. |
| `orchestrator` | `{name, item}`, the orchestrator that started this run and the item id it uses for the run. `name` is the orchestrator's record name, fixed at its `init`. It can differ from the name of the orchestrator's session now, which `principal` holds. Written with `run set orchestrator <json>` when the goal carries an `Orchestrator: <name>, item <id>` line (`orchestrator-report.md`). Absent when no orchestrator started the run, and then the run reports to none. |
| `park` | `null`, or `{reason, by, at, until, next, from_session, prompt, waiter}`, the park that holds the run now. `reason` is `usage`, `pause` or `question`. `by` is `usage`, `project-lead` for a question, or the principal's name for a pause. `until` is epoch seconds, or `null`. `next` is the step the resumed run takes first. `from_session` is the id of the session that parked, `prompt` the path of the waiter's prompt file. `waiter` is `null`, or `{name, session_id, tab, terminal, tab_group, model, started_at}`, and `crew-step.py park` writes it only while the park is still its own. While this park holds, the end of `waiter.session_id` marks the run `interrupted` in the `SessionEnd` hook, though that id is not in `run.session_ids`. The hook ignores the end of a retired session: the `from_session` of this park, or of a `parks` entry that a different session woke. The end of any other session of the run marks it `interrupted` as usual. `spend.py` prices the waiter's session of this park and of each `parks` entry. `park.md` owns when a park starts, and `crew-step.md` the commands. Absent on a run that never parked. |
| `parks` | a list, one entry per ended park: the `park` object plus `woke: {at, by, session_id}`. A park that failed after the waiter started holds `failed: {step, at, error}` in place of `woke`. Absent until the first park ends. |
| `created_at` | ISO-8601 UTC timestamp written by `crew-record.py init`. `spend.py` counts transcripts from it when it has to price from a checkout. |
| `delivered_at` | ISO-8601 UTC timestamp `crew-record.py` stamps once, on the first write that sets `run_state` to `delivered` — the `deliver` command, `run state delivered`, or `run set run_state delivered`. It is when the work was handed over: the PR opened, or the report ended. A later `blocked → delivered` or `interrupted → delivered` never moves it, and a run that goes `delivered → complete` keeps it, so the two stamps bound the whole delivered window. |
| `completed_at` | ISO-8601 UTC timestamp `crew-record.py` stamps on every write that sets `run_state` to `complete` — the `ship` command, `run state complete`, and `run set run_state complete`. `crew-stats.py` prices a run through this bound, or the latest `state_changed_at` when it is absent, so a `complete` run without it prices short of its own tail. An `interrupted` or `delivered` run never gets one, and `--resume` never sets one — only the ship word does. |
| `spend` | `{transcript, codex}`. See Spend below. |
| `escalations` | a list of questions the project lead asked the human. See Escalations below. |
| `compactions` | a list of `{session_id, agent_id, agent, trigger, at}`, appended by the `PreCompact` hook whenever a session in this run compacts. `agent` is the teammate's or subagent's name, resolved from its transcript's `.meta.json`, or for a split-pane teammate from the `agentName` in its transcript; `null` with `agent_id` also `null` means the project lead's own session compacted; `null` with an `agent_id` is an unnamed subagent. `full-path.md`'s "Verify before you believe" and "The territory's next package" consume it. Absent until the first compaction. |
| `steps_skipped` | history only: no new run writes it. A list of `{step, package, deliverable, reason, at}`, one entry per step an older run skipped by rule. An older record can hold a `spec-critic` or a `plan-review` entry. A record written before T58 or T59 can also hold a `plan-gate` or a `deliverable-review` entry. Read each entry as history. `scripts/crew-stats.py` counts them in "Steps skipped by rule". |
| `steps_substituted` | history only: no run writes it now, and `crew-record.py` refuses a write. A list of `{step, round, replacement, at, usage, display, report_source}`, one entry per run of a reviewer that an older run's principal named in plain words in place of a review step. `step` is `skeptical-review`, `spec-critic` or `goal-check`. `replacement` is those words. `usage` is an object with two optional keys, `tokens` (an integer) and `usd` (a number), or `null`. `crew-stats.py` reports the entries in "Steps the principal replaced", and prices `usd` and nothing else, so an entry carrying only `tokens` prints that count in its own `tokens` column. `spend.py` counts the `tokens` of an entry whose `replacement` names Codex and whose `usage` has no `usd`. The step ran, so `steps_skipped` holds no entry for it. |
| `plan_review` | the plan review's state and outcome, an object `{status, outcome, reason, at, started_at, attempts, try_launches, tokens_prior, blocked_at, evidence, decided_by, labels, accepted, recommendations, tokens, round, reviewer, history, owed, missing, plans, rounds, findings_by_tag, accepted_by_tag}`. `status` is `planning`, written at the first dispatch that carries `Plan stop: on`; `reviewing`, written just before the run script launches; `blocked`, written when the review cannot run, while the run waits for the principal; `decided`, written by `decide` and by a skip of owed plans; or `started`, written once the start word has gone to every IC, and final. An older record holds `reviewing` after its `decide`. `outcome` is `null` until decided, then `ran`, `skipped` or `off`. While `status` is `blocked` in round 1, `outcome` is `null`: the run waits, and no IC starts. `reason` is `null`, or the cause of a block or a skip: one of `setting`, `absent`, `not logged in`, `timeout`, `quota` or `failed`. `blocked_at` is the ISO-8601 UTC time of the block, and `evidence` the last lines of the error, in one line of at most 600 characters. An answer of the principal clears `reason`, `blocked_at` and `evidence`, and `history` keeps them. `decided_by` is `null`, or `principal` after the principal said to go on with no plan review: only the `skip` command writes it, with `outcome: skipped`, and a skip with no `decided_by` is an older record, where the project lead or the script decided the skip. `not logged in` means that the review call ran and its output said so; an older record also holds it when a login check failed or timed out. A missing plan is not a reason: the review runs over the plans that exist, and the missing plan is owed. `at` is the ISO-8601 UTC time the script launched, `null` until one does. `started_at` is the ISO-8601 UTC time `status` became `started`, `null` until then. `attempts` is an integer, the number of script runs over both rounds: 0 when none ran (`off`, or a block before the launch), and one more for each launch, an answer of the principal and a resume rerun included. `try_launches` is the launches since the last start, answer or round, and the resume rerun reads it: 2 means the run script died twice in this try. `tokens_prior` is the sum of the Codex token counts of the retired attempts, and in round 2 of round 1 too. `labels` is always an object of six integer counts by the project lead's label — `blocking`, `suggestion`, `nit`, `unsure`, `don't post` and `not real` — every one 0 until the adjudication, and the sum over the rounds after it. `accepted` is the integer count of findings sent to an IC, and `recommendations` the integer count of refactor recommendations, each summed over the rounds. `tokens` is the Codex tokens of every attempt: `tokens_prior` plus the integer on the line after the last line of the current `-result.stderr` that is exactly `tokens used`, or `null` when no Codex attempt printed one. A Claude reviewer adds none: its session id is in `review_session_ids`. `round` is 1, or 2 once round 2 starts; an older record has none, and reads as 1. `reviewer` is `null` until the first launch, then `{runner, model, effort, source}`, with `runner` `codex` or `claude` and `source` one of `charter`, `repo`, `machine`, `default` or `principal`; `principal` adds `principal_word`. An older record has none, and its review ran on Codex. `history` is a list, one entry per block and per answer of the principal, never cleared: a block is `{at, event: "blocked", round, attempt, reason, evidence, reviewer}`, and an answer is `{at, event, round, words}` with `event` `try again`, `another reviewer` (with `reviewer`) or `skip` (with `plans` after round 2). `owed` is the sorted list of package ids that no whole review read: written by `decide`, and cleared by round 2's `decide` or the principal's `skip`. `missing` is the list of plans that the last round found missing, and `plans` the list of package ids that the last round was given; `decide` checks each `Review stopped:` id against it. `rounds` holds the counts of each round, keyed `"1"` and `"2"`, each `{labels, accepted, recommendations, findings_by_tag, accepted_by_tag}`. `findings_by_tag` and `accepted_by_tag` are objects of counts by the tag of each finding, only the tags that occur, summed over the rounds; `none` is a finding with no `Tag:` line. An older record has neither, and `crew-stats.py` counts its findings as from before the tags. `scripts/plan-review.py` writes the whole object each time, with `run set plan_review <json>`. `plan-review.md`'s "The record" owns when each write happens. Absent on a record from before the plan review, and on an older record whose `steps_skipped` holds a `plan-review` entry. |
| `standing_instructions` | an object, `{repo, machine}`, written once, at `SKILL.md`'s "Take the goal" or at `/crew:review`'s "Take the PR". `repo` is the path of `.claude/crew.md` in `run.repo`, or on a review run the string `origin/<baseRefName>:.claude/crew.md`, and `machine` the path of `~/.claude/crew/config.md`, each `null` when that file was missing. It says what the run read. A resumed session reads the files at those paths again, a review run from the base branch, and `SKILL.md`'s "Standing instructions" owns what it does with them. Absent on a record written before T79. Write it with `run set standing_instructions <json>`. |
| `substitutions_requested` | history only: no run writes it now, and `crew-record.py` refuses a write. A list of `{step, replacement, source}`, the plain words that an older run's principal gave for a reviewer of a review step. A resumed review run reads no reviewer from it: the reviewer comes from the `Skeptical reviewer` setting (`review-runner.md`'s "The reviewer"). |
| `instruments_used` | a list of `{instrument, dispatched_by, purpose, at}`, appended each time the project lead dispatches a charter-listed instrument. `instrument` is the name from the charter's `Instruments:` line, `dispatched_by` is `project-lead`, and `purpose` is one line naming the question the dispatch answered. Absent until the first dispatch. |

**A session id in the record is `$CLAUDE_CODE_SESSION_ID`**, the same
string the `SessionEnd` hook matches against. An invented id matches nothing,
so the hook marks no run, and `--resume` cannot prove which worktree it owns.
`SKILL.md`'s "Take the goal" owns the rule. A simple-path
run that cut no worktree still writes `run.session_ids`, and that list is
what prices it.

### `run_state` transitions

| From | To | Trigger |
|---|---|---|
| `active` or `delivered` | `blocked` | the project lead hits an escalation trigger, or `crew-step.py restack` reports a conflict (`crew-step.md`'s "restack") |
| `blocked` | `active` or `delivered` | the principal answers. `autonomy-contract.md`'s "How to escalate" owns both escalation moves. A `restack` that passes after its report writes `delivered` itself (`crew-step.md`'s "restack") |
| `active` or `blocked` | `interrupted` | `SessionEnd` fires on a crash. A `delivered` run stays `delivered` when the project lead's tab or a window tab closes, because no session of a delivered run is long-lived. No exception holds: an older record's `run.window.hold` is ignored |
| `interrupted` | `active`, `blocked` or `delivered` | `--resume`, by the rule that `resume.md` owns |
| `active` | `delivered` | a goal record with slices: `slice reconcile` reads every slice record as handed over ("A goal with slices") |
| `active` | `delivered` | the project lead hands the work over: the PR opens, or the run ends in `work-complete` (`simple-path.md`'s "End the run"). `crew-record.py deliver` writes the deliverable's state and `run_state: delivered` in one write. A review run adds `--review-head <sha>`, which writes `run.review_pending` in that write, so its hand-over cannot land without the review it owes |
| `delivered`, or `blocked` or `interrupted` with `delivered_at` set | `complete` | the principal says the work shipped, the deploy poll queues `deployed` or `no-deploy`, or a merge lands under `Deploy: none`, and `crew-step.py close` writes `ship` (`crew-step.md`'s "close"). The watcher runs that call on a burst with only the deploy's words, and a window session runs it on any other goal-run burst with the word. On a review run, a window session writes `ship` itself (`crew:delivered-window`). An escalation or a crash in the window does not stop the word. A run with no `delivered_at` never goes to `complete` from `blocked` or `interrupted`. `ship`, `run state complete` and `run set run_state complete` use this one rule |

An absent `run_state` reads as `active`. `complete` is terminal. The
`SessionEnd` hook writes `interrupted` into `state.json` itself, not through
`crew-record.py`. It writes the `interruptions` entry in the same write.

An `interrupted` run whose deliverables all hold a terminal state, and that
nobody resumes — a principal who typed the goal and closed the pane after the
merge — stays `interrupted` with its `delivered_at`, and `crew-stats.py`
prices it through its latest stamp.

A round of the delivered window moves `run_state` nowhere.
`crew:delivered-window`'s `references/ledger.md` owns that rule.

**`delivered` is written before the hand-over's `spend.py --write`, and
`complete` before the last one.** `crew-step.py hand-over`, `crew-step.py
close` and a review run's ship steps in `crew:delivered-window` make the
writes in this order. The
`complete` write stamps `completed_at` before the pricing run starts, so
`spend.transcript.measured_at` lands after `completed_at`. `crew-stats.py`
prefers a stored `spend.transcript` over recomputing one, so a run priced in
this order keeps its own tail — the turns that answered the last question and
wrote the closing summary. A closing report that the project lead sends after
the hand-over call states the figure written at the hand-over.
`closing-report.md` is written before the call, so it states the figure before
the PR and points at `spend.transcript`. The figure written at `ship` adds the
delivered window, and it is the one that stands.

### Spend

Spend is measured from the transcripts, not from agent notifications, because
the transcripts are the only count that includes the project lead's own
session, the teammates and the subagents.

`spend` is a report the closing summary states and `crew-stats.py` totals.
`autonomy-contract.md`'s "Spend" owns when to price a run, and that no figure
gates it.

| Field | Meaning |
|---|---|
| `transcript` | written by `scripts/spend.py --write`: `{measured_at, total_tokens, usd_list_price, by_model, by_role, by_session}` over the transcripts of this run's own sessions — each id in `run.session_ids`, with the subagents and in-process teammates under it, each split-pane teammate whose transcript's `teamName` names one of those sessions or a window session, plus each id in `run.review_session_ids`, each waiter of `run.park` and `run.parks`, and each window session of `run.window.session` and `run.window.sessions`. `autonomy-contract.md` says when to run it. |
| `transcript.by_role` | an object keyed by role, each value the same row as a `by_model` value. The roles are `project_lead`, `ic`, `other_subagent`, `reviewer`, `window` and `waiter`. Only a role with a message has a key. The sum of its `usd` values is `usd_list_price`. `spend.py`'s docstring owns how a transcript gets its role. Absent when `spend.py` priced from the checkout, and on an older record. |
| `transcript.by_session` | an object keyed by each root session id the record names, each value `{role, usd, by_role}`: that session's role, its dollars with its subtree and its split-pane teammates, and those dollars by role. A message id that two roots hold counts once, in the root that comes first in one fixed order: the role in the order `project_lead`, `reviewer`, `waiter`, `window`, then the earliest first timestamp of the root's own transcript, then the session id. So the `usd` values sum to `usd_list_price`. `crew-stats.py` reads it to count a session that several records name one time when its transcript is gone. Absent when `by_role` is. |
| `codex` | written by `scripts/spend.py --write`: `{measured_at, tokens, sources, usd_per_million, usd, price_source}`, and `unmeasured` when no price applies. `tokens` is the sum of `sources`: `plan_review` is `run.plan_review.tokens`, `skeptical_review` sums the `codex_tokens` of each `review_reviewers` round, and `substituted` sums the `usage.tokens` of each `steps_substituted` entry of an older record whose `replacement` names Codex and whose `usage` has no `usd`. `usd_per_million` is the `Codex price` section of the machine file (`SKILL.md`'s "Standing instructions"), or `null`. `usd` is `tokens` at that price, or `null` with no price, and `unmeasured` then holds the reason in one line. `usd` never enters `usd_list_price`. Absent on an older record. |

**A run is priced by its sessions, not by its checkout.** Claude Code names a
transcript directory for the session's working directory, so two runs launched
into one checkout write into one directory and a directory-wide count bills
each for the other's work. A session subtree holds one run and nothing else, so it is the bound that holds however many runs share a tree. A worktree
does not separate transcripts: the session's directory was fixed at launch.

`spend.py` falls back to the checkout for a record whose sessions wrote no
transcript, and `crew-stats.py` then closes the window at `completed_at`.

### Escalations

| Field | Meaning |
|---|---|
| `trigger` | which trigger of `autonomy-contract.md` fired, as its trigger text. `crew-step.py restack` writes `restack conflict`. An older record can name a trigger by its old number; read the text, not the number |
| `question` | what the project lead asked |
| `asked_at` | ISO-8601 UTC timestamp |
| `answer` | `null` until the human responds; a non-`null` value flips `run_state` from `blocked` back to the state it left, `active` or `delivered`. Three strings mark a go-ahead no principal saw: `"Gate: off"`; `"auto: findings answered"` for a later skeptical round on a review run that posted with no wait, as `crew:delivered-window`'s "The go-ahead gate" says; and `"auto: no findings"` for a skeptical round on a review run that takes no gate (`crew:delivered-window`'s "The go-ahead gate"). `crew-stats.py` counts none of the three as an escalation, and counts the second and the third as auto posts. |
| `draft` | a record-relative path such as `reviews/github-r<n>.md`. Present on a review run's go-ahead escalation. |
| `draft_changed` | `true`, `false` or `null`. Set when the principal answers: `true` when the principal changed the draft's text or any disposition, and `false` when they approved it as it stood. `null` until then, and it stays `null` on an entry answered `"Gate: off"`, `"auto: findings answered"` or `"auto: no findings"`, because no principal saw that draft. |

The project lead writes `draft` and `draft_changed` with `crew-record.py
<record-dir> escalation <index> set <field> <json>`, for example `escalation
0 set draft_changed false`. `crew-record.py` refuses every `run` write to
`escalations`.

### Worked example

An older run on the full path, with two packages in different states. A run of today holds one package, or a slice list:

```json
{
  "goal": "Add structured request logging",
  "goal_slug": "add-request-logging-a1b2",
  "deliverables": [
    {
      "id": "deliverable-1",
      "branch": "crew/add-request-logging-a1b2/deliverable-1",
      "base": "a1b2c3d",
      "state": "in-flight",
      "state_changed_at": "2026-08-24T14:05:00Z",
      "pr_url": null,
      "checkout_branch": "main",
      "checkout_restored": null
    }
  ],
  "run": {
    "run_state": "active",
    "session_ids": ["8154734d-d163-4d22-8946-83c3b12cb6f2"],
    "created_at": "2026-08-30T14:02:11Z",
    "path": "change",
    "steps": [
      { "step": "path", "at": "2026-08-30T14:02:11Z", "detail": "change" },
      { "step": "launch-check", "at": "2026-08-30T14:20:40Z", "detail": "/Users/dev/.claude/crew/add-request-logging-a1b2" },
      { "step": "sweep", "at": "2026-08-30T14:24:05Z", "detail": "none" },
      { "step": "plan", "at": "2026-08-30T14:24:05Z", "detail": "full" },
      { "step": "branch", "at": "2026-08-30T14:25:12Z", "detail": "deliverable-1 crew/add-request-logging-a1b2/deliverable-1" },
      { "step": "verify", "at": "2026-08-30T15:40:31Z", "detail": "logging-middleware fail" },
      { "step": "verify", "at": "2026-08-30T16:12:09Z", "detail": "logging-middleware pass" }
    ],
    "checkout": "/Users/dev/src/app",
    "spend": {
      "transcript": {
        "measured_at": "2026-08-30T16:40:03Z",
        "total_tokens": 41200000,
        "usd_list_price": 23.10,
        "by_model": { "opus": { "messages": 140, "input": 300, "cache_write_5m": 0, "cache_write_1h": 420000, "cache_read": 38000000, "output": 90000, "usd": 20.35 }, "sonnet": { "messages": 60, "input": 120, "cache_write_5m": 310000, "cache_write_1h": 0, "cache_read": 2400000, "output": 12000, "usd": 2.75 } },
        "by_role": { "project_lead": { "messages": 140, "input": 300, "cache_write_5m": 0, "cache_write_1h": 420000, "cache_read": 38000000, "output": 90000, "usd": 20.35 }, "ic": { "messages": 60, "input": 120, "cache_write_5m": 310000, "cache_write_1h": 0, "cache_read": 2400000, "output": 12000, "usd": 2.75 } },
        "by_session": { "8154734d-d163-4d22-8946-83c3b12cb6f2": { "role": "project_lead", "usd": 23.10, "by_role": { "project_lead": 20.35, "ic": 2.75 } } }
      },
      "codex": { "measured_at": "2026-08-30T16:40:03Z", "tokens": 0, "sources": { "plan_review": 0, "substituted": 0, "skeptical_review": 0 }, "usd_per_million": null, "usd": null, "price_source": null, "unmeasured": "no Codex price section in /Users/dev/.claude/crew/config.md" }
    },
    "escalations": [
      {
        "trigger": "launch check 3: no remote",
        "question": "The checkout has no remote. Keep the work local, add a remote, or stop?",
        "asked_at": "2026-08-24T15:02:00Z",
        "answer": "Keep the work local"
      }
    ]
  },
  "packages": [
    {
      "id": "logging-middleware",
      "deliverable": "deliverable-1",
      "territory": "src/middleware",
      "state": "integrated",
      "state_changed_at": "2026-08-24T16:40:00Z",
      "band": "standard",
      "file_set": ["src/middleware/logging.ts", "src/middleware/logging.test.ts"],
      "interface_contract": {
        "consumes": [],
        "produces": ["export function requestLogger(req: Request): void"]
      },
      "acceptance_criterion": "npm test -- src/middleware/logging.test.ts exits 0",
      "base": "a1b2c3d",
      "fix_rounds_used": 1,
      "nudges_used": 0,
      "ic_name": "ic-logging-middleware-r1",
      "plan_path": "plans/logging-middleware.md",
      "report_path": "reports/logging-middleware.md"
    },
    {
      "id": "logging-config",
      "deliverable": "deliverable-1",
      "territory": "src/config",
      "state": "in-flight",
      "state_changed_at": "2026-08-24T16:05:00Z",
      "band": "deep",
      "file_set": ["src/config/logging-config.ts"],
      "interface_contract": {
        "consumes": ["export function requestLogger(req: Request): void"],
        "produces": ["export type LogLevel = \"debug\" | \"info\" | \"warn\" | \"error\""]
      },
      "acceptance_criterion": "npm test -- src/config/logging-config.test.ts exits 0",
      "base": "e4f5a6b",
      "fix_rounds_used": 2,
      "nudges_used": 1,
      "ic_name": "ic-logging-config-r2",
      "plan_path": "plans/logging-config.md",
      "report_path": "reports/logging-config.md"
    }
  ]
}
```

## `closing-report.md`

The closing report of a run with `run.orchestrator`, written before the
hand-over call. A run with no orchestrator sends the report and writes no
file. `simple-path.md`'s "End the run" owns its content.

## `handover.md` and `window/`

The project lead writes `handover.md` at the hand-over and at a park
(`park.md`), and each window session appends to it. It holds what only the
build session knew, under nine headings. `crew:delivered-window`'s "The
hand-over" owns the headings, and its "Start a window session" what a window
session reads.

`window/` holds the watcher's files:

| File | Holds |
|---|---|
| `watcher.log` | the watcher's stdout and stderr |
| `watcher.json` | the watcher's own state: `heartbeat_at`, `first_event_at`, `last_event_at` (epoch seconds), `inbox_offset`, `ready_consumed`, `merged_seen`, `closed_seen`, `deploy_done`, `launch_fails`, `next_launch_at`, `launch_signaled` (the watcher asked the orchestrator about three or more failed launches in a row of this window session) and `asked_words`, the `pending.jsonl` lines of the unread words that the watcher already reported |
| `prompt-<n>.md` | the first prompt of window session `<n>` |
| `stop-now` | a flag file that asks the watcher to exit |
| `.lock` | the lock of the watcher's own files, `watcher.json` included |
| `pending.jsonl` | the events that wait for a session |
| `inbox.jsonl` | the words that `window-watch.py say` appended. The watcher and `window-watch.py next` move each new one to `pending.jsonl`, and `inbox_offset` marks how far they read |
| `events-<n>.jsonl` | the events of window session `<n>` |

Each line of `pending.jsonl`, of an event file and of the inbox is one JSON
object: `{"at": <ISO-8601 UTC>, "source": "pr" | "deploy" | "inbox", "line":
"<the pr-watch.sh line or the inbox text>", "from": <name or null>}`. A line
from the inbox keeps the `at` of its `say`.
`crew-record.py run set` writes each `run.window` field.

## `worktrees.json`

IC name → worktree path → branch → `session_ids` → `orphaned`.

**One entry per worktree the run cut, on either path.** The full path cuts one
per territory, keyed by the IC's name. Either path cuts one for the
deliverable when another run already held the checkout, and that entry is
keyed by the deliverable id, because no IC owns it (`simple-path.md`, "Create
the branch"). A run that cut none writes no file. **A review worktree is not one of these.**
The project lead alone makes it and removes it, and nothing registers it
here. `/crew:review` owns its path and its removal.

**`crew-step.py` writes the entries**, and it makes the `crew-record.py`
writes that go with them (`crew-step.md`).

**An entry lives exactly as long as its worktree.** The step that removes a
worktree deletes the entry. Never add a field that says the worktree is gone:
the entry is what proves a worktree is this run's to remove, and a removed
worktree needs no proof. A run that removed every worktree it cut leaves the
file holding `{}`.

**The path convention** is `<run.worktree_base>/worktrees/<territory-slug>`,
or `<run.worktree_base>/worktrees/<deliverable-id>` for a deliverable
checkout. The IC that works the worktree is named as `SKILL.md`'s "Every
dispatch is named" says, not from the territory slug. The base is normally
`<record-dir>`, the goal directory this file opens with —
`<record-root>/<goal-slug>/` — and not the record root itself, whose goal
directories two runs of one charter share. The goal slug carries the run's
random suffix, so the path is unique per run. That
base sits outside the target repo: a test runner that globs collects every
worktree's tests as well as the repo's own, so a repo-local base makes the
suite measure the wrong tree. The one exception is
a worktree-isolated session whose guard refuses `<record-dir>`: its base is
`<repo>/.claude/worktrees/crew/<goal-slug>`. The `base` check of
`autonomy-contract.md`'s "The launch checks" owns that choice.

An IC writes its plan and its report into the record root, not into its
worktree, so a worktree holds only the package's own work. That keeps
`git status --porcelain` meaning exactly what the recovery check reads it to
mean: uncommitted work, and nothing else.

**`session_ids` is a list, not a single id.** The session
id is the only proof of worktree ownership, but `--resume` runs in a *new*
session with a *new* id. If resume overwrote the field, ownership matching
would fail on the very first resume — the exact case the field exists to
serve. Resume appends; it never overwrites. `state.json`'s `run.session_ids`
follows the same append-only rule, for the same reason.

**`orphaned`** is a boolean. Its only writer is crew's `SessionEnd` hook.
It marks a worktree only when that worktree's own run is being interrupted —
the run's `run_state` was `active`, `blocked` or `delivered` and its
`session_ids` hold the ending session's id — and then only the worktrees
carrying that same id. A run already `complete` is left alone whatever its
worktrees say, because a finished run's leftovers are work for
`full-path.md`'s "Clean up", not an orphan. `--resume` clears it once a worktree is reconciled. It is a
hint, not evidence: the hook fails open, so recovery still decides from git
and from a recorded `integrated`, never from this field alone.

### Worked example

```json
{
  "ic-logging-middleware-r1": {
    "worktree": "/Users/x/.claude/crew/add-request-logging-a1b2/worktrees/middleware",
    "branch": "crew/add-request-logging-a1b2/middleware",
    "session_ids": ["8154734d-d163-4d22-8946-83c3b12cb6f2"],
    "orphaned": false
  },
  "ic-logging-config-r2": {
    "worktree": "/Users/x/.claude/crew/add-request-logging-a1b2/worktrees/config",
    "branch": "crew/add-request-logging-a1b2/config",
    "session_ids": ["8154734d-d163-4d22-8946-83c3b12cb6f2", "43227fc9-c61f-488e-afbd-20737f7a3650"],
    "orphaned": false
  }
}
```

`ic-logging-config-r2` shows a respawned IC: two session ids because the
worktree survived a crash and was resumed once, with a fresh name for the
respawn (`full-path.md`'s "A respawned IC is a new IC"). The respawn read
the package's `ic_name` to find `-r1` already taken and named itself `-r2`.

## `decisions.md`

Every entry records the question, its route, the answer, either the exact
instruction that resolved it or the reasoning that produced it, a confidence
level, and a timestamp. `Route` is one of `precedent`, `council`,
`preference`, in lowercase. `Confidence`
is one of `high`, `medium`, `low`.

An entry opens with the heading `## <title>`. Its lines come in this order:
`Route`, then `Prior` and `Positions` when given, `Answer`, `Citation`,
`Losing` when given, `Confidence`, every other line, `Timestamp`, and
`Updated` on an updated entry. `pending` in `Answer` and `Confidence` marks
an entry not yet answered, and it is the only placeholder. An entry written
by hand ends with the line `Written by hand`, and a later `decision update`
drops it. `record-commands.md`'s "The decision forms" owns how the project
lead writes an entry, and the by-hand fallback.

A worked example, as one call writes it:

```
python3 <skill-dir>/scripts/crew-record.py <record-dir> decision precedent "Should the version bump be part of package 2?" --answer "No — the project lead bumps versions at integration." --citation "CLAUDE.md \"Development Workflow\" step 3 requires both plugin.json and marketplace.json to change, which no two packages can own disjointly." --confidence high
```

```markdown
## Should the version bump be part of package 2?
Route: precedent
Answer: No — the project lead bumps versions at integration.
Citation: CLAUDE.md "Development Workflow" step 3 requires both plugin.json and marketplace.json to change, which no two packages can own disjointly.
Confidence: high
Timestamp: 2026-08-24T14:32:00Z
```

`autonomy-contract.md`'s "Routing" owns the rule on confidence with no
citation.

### A plan review finding

The plan review's findings go in the one entry of `plan-review.py decide`,
one `Finding:` line each, with both labels and the tag (`plan-review.md`'s
"Adjudicate the findings"). An older record can hold one entry per spec
critic or split critic finding that the project lead declined or labelled
differently, as history.

### Entries no run writes now

An older record can hold three entries that only showed that a step ran:

| Title | The fact, in a record of today |
|---|---|
| `Which path does this goal take?` | `run.path`, and the `path` entry of `run.steps` |
| `Which worktree base does this run use?` | `run.worktree_base`, and the `launch-check` entry of `run.steps` |
| a title that starts with `Preference sweep:` | the `sweep` entry of `run.steps` |

Read each as history. `crew-stats.py` leaves all three out of its decision
count, in an older record and a new one alike. A sweep entry can still take a
`decision update` in a resumed older run, as below.

### An older sweep entry

`autonomy-contract.md`'s "The preference sweep" owns the entry of each
question the sweep decides. No run writes a sweep entry now.

**An older record can hold a sweep that escalated.** In an older run, a
sweep asked the principal, and wrote its entry three times: `--pending` with
a `Questions:` line before the ask, a `decision update` with one numbered
answer per question at the reply, and a second `decision update` at
integration that added where each answer was written back. Each escalated
question also got its own `escalations` entry. A resumed older run that holds
such an entry with no answer waits for it, and finishes those writes as
below:

```
python3 <skill-dir>/scripts/crew-record.py <record-dir> decision update "Preference sweep: what does the principal want that the repo cannot say?" --answer "1. Yes, one route per book. 2. No." --citation "charter.md and spec.md hold no other open question that an instruction, a prior decision or repo precedent settles." --confidence high
```

The entry after the third write:

```markdown
## Preference sweep: what does the principal want that the repo cannot say?
Route: preference
Answer: 1. Yes, one route per book — recorded in CLAUDE.md. 2. No — not recorded.
Citation: charter.md and spec.md hold no other open question that an instruction, a prior decision or repo precedent settles.
Confidence: high
Questions: 1. Does each book get its own route? 2. Is the old URL kept?
Timestamp: 2026-08-24T14:32:00Z
Updated: 2026-08-24T16:05:00Z
```

**Each answer ends with where it was written back**: the target repo file
that now carries it as a rule, or `not recorded` when the principal refused
(`autonomy-contract.md`). That lets an audit tell a refusal from a step the
run skipped.

### A council entry

`council.md` owns the council entry: its three lines, its two writes and its
example. The script's line order above holds for it. An old entry also holds
`Positions:`, `Models:` and `Spend:`, and `crew-stats.py` still reads it.

## Authority rule

`state.json` is authoritative for the plan: which packages exist, their bands,
file sets, and contracts. `plan-phase.md`'s "Write the split" says what that
means for `split.md`. The worktrees are authoritative for progress: what
actually landed, proven by `git log` and `git status`, not by the record.
`full-path.md`'s "Resume after a kill" reconciles the
record to them. `record-commands.md` owns which writes go in one call.

---

## Name inventory

Every name this file defines, with what consumes it.

**Layout entries (this file's directory tree)**
- `charter.md` — consumer: stage 4 (project lead writes it after scouting)
- `scout.md` — writer: the plan phase, or the project lead session on the investigation path (`plan-phase.md`'s "Scout"). Consumer: `plan-phase.md`'s "Where you enter"; `SKILL.md`'s "Start the run phase"; `simple-path.md`'s "Verify before you believe" (the suite command)
- `spec.md` — consumer: stage 4 (the plan phase writes it); Task 11 (copied into the PR body)
- `diagnosis.md` — writer: the project lead on the investigation path. Consumer: the fix package's spawn prompt and the PR body; a later run reading `## Ruled out` as precedent
- `diagnosis.md` headings `Reproduction`, `Evidence`, `Root cause`, `Ruled out`, `Outcome` — consumer: `investigation-path.md`
- `Outcome` values `fix` and `no change` — consumer: `investigation-path.md`; this file's `in-flight → work-complete` transition
- `split.md` — consumer: the plan reviewer, beside the plans (`plan-review.md`)
- `state.json` — consumer: stage 4 (project lead loop); stage 5 (recovery)
- `decisions.md` — consumer: stage 6 (routing and `council.md`); Task 11 (copied into the PR body)
- `worktrees.json` — consumer: stage 5 (full path: worktrees, merges, recovery); `simple-path.md`'s "End the run" (the deliverable checkout it removes)
- `reports/` — consumer: Task 6 (`ic-contract.md` report contract); `simple-path.md` and `full-path.md` "Verify before you believe" (the red commit's sha and its failing output)
- `plans/` — consumer: Task 6 (`ic-contract.md`, "Write your plan first"); Task 7 (`crew:ic`)
- `evidence/` — writer: the project lead, for each `Explore` subagent's finding. Consumer: `investigation-path.md` Phases 1 to 3; the advocate of an investigation council; `diagnosis.md`'s `## Evidence`
- `reviews/` — writer: the skeptical reviewer, at the path its instructions name (`review-output.md`), and `scripts/plan-review.py` for the plan review; `scripts/review-run.py` transcribes a report whose write was denied, and every Codex report (`review-runner.md`). Consumer: the adjudication; `scripts/crew-stats.py`
- `charter.md` `Favour:` line — consumer: none today; an older full-path split read it
- `charter.md` `Instruments:` line — consumer: the project lead (what it may dispatch)
- `charter.md` `Gate: on` and `Gate: off` lines — writer: the principal, or `SKILL.md`'s "Take the goal" when the principal asks, or its "Standing instructions" for a `Go-ahead` section. Consumer: `crew:delivered-window`'s "The go-ahead gate"
- `charter.md` `Design approval: off` line — writer: the principal, or `SKILL.md`'s "Take the goal". Consumer: `design-step.md`'s "The approval"
- `charter.md` `Issue:` line — writer: `SKILL.md`'s "Take the goal". Consumer: `simple-path.md`'s "End the run" (the `Closes` line in the PR body); `crew-step.md`'s "close" (the close after the merge); `crew:delivered-window`'s `references/ship.md` (the close of a review run)
- `charter.md` `Assist: on` line — writer: the principal, or `/crew:review` when the principal asks. Consumer: `crew:delivered-window`'s "Findings from a review"
- `run.checkout` — writer: the project lead, at `simple-path.md`'s "Create the branch". Consumer: every later git command of the run, and a human asking which tree the work happened in
- `run.worktree_base` — writer: `crew-step.py launch-check`, at the preference sweep. Consumer: `full-path.md`'s territory worktrees; `simple-path.md`'s held checkout
- `run.session_ids` — writer: the project lead, at `init` and on every `--resume`. Consumer: `hooks/session-end.py` and `hooks/pre-compact.py` (which run this session belongs to); `scripts/spend.py` (the transcripts that price the run)
- `run.repo` — writer: the project lead, at `SKILL.md`'s "Take the goal". Consumer: `simple-path.md`'s "End the run" (the worktree it removes); `scripts/review-run.py` (every review worktree)
- `run.orchestrator` — writer: the project lead, at `orchestrator-report.md`. Consumer: the same file (every `crew-orch.py` call of the run); `window-watch.py` and `crew-step.py close` (the `merged` and `shipped` stage calls); `crew:delivered-window` (the `merged` stage under `Deploy: manual`, and `closed`)
- `run.review_rounds` — writer: the project lead, on first entry into a round on a review run. Consumer: `scripts/review-run.py` (the round's file names)
- `run.unreviewed_heads` — an older `crew-record.py` wrote it. No script reads it
- `run.review_results` — writer: `scripts/review-run.py`, after the four checks over a finished review, or on the project lead's `record` call after a `Cannot verify` judgment. Consumer: a review run (whether a report may be adjudicated)
- `run.review_pending` — writer: `crew-record.py`'s `arm_review`, through `deliver --review-head`, `integrate --review-head` and `arm-review --head`, on a review run; the project lead of a review run clears it with `run set`. Consumer: a review run (whether a resumed run owes a review, and on which head)
- `run.rounds` — writer: the project lead, with `round open` when it opens a patch round, with `run set` at a refusal, with `round go-ahead` at the go-ahead, and with `round replied` at the reply's send (`crew:delivered-window`'s "Findings from a review"). Consumer: this file's "What a delivered-window round still owes"; `packages[].round` points into it
- `run.rounds[].go_ahead_at` — writer: the project lead, with `round go-ahead` when the principal's go-ahead lands (`crew:delivered-window`'s "The go-ahead gate"). Consumer: `ledger.md`'s resume entries 1a, 5 and 7; this file's "What a delivered-window round still owes"
- `run.watch` — writer: `window-watch.py start`, for the first cursor (`crew:delivered-window`'s `pr-watch.md`, "The first cursor"); the watcher, with `watch-step.py ack`, after each batch it queues. Consumer: the watcher's poll; `pr-watch.sh`, at start, for `queued` and `conflict`
- `run.deploy` — writer: the watcher, with `watch-step.py deploy --setup-only` on a `merged` line, and with its cursor write for `ended` (`pr-watch.md`'s "The deploy poll"). Consumer: `skills/delivered-window/scripts/pr-watch.sh`, in its `deploy` and `deploy-once` modes; `crew:delivered-window`'s "The deploy watch"
- `run.window` — writer: `window-watch.py`, through `crew-record.py run set`; a window session and the project lead, for `own`; a window session, for `awaiting` and `rebase`; `crew-step.py close`, for `close` and `merged_stage_at`; a window session, for `merged_stage_at` under `Deploy: manual`. Consumer: `window-watch.py`; `crew-step.py close`; `crew:delivered-window`; `resume.md`
- `handover.md` — writer: the project lead, at the hand-over (`crew:delivered-window`'s "The hand-over"); each window session appends. Consumer: every window session
- `run.review_session_ids` — writer: `scripts/review-run.py`, before it launches each skeptical round; `scripts/plan-review.py`, before it launches a Claude plan reviewer. Consumer: `scripts/spend.py` and `scripts/crew-stats.py` (the transcripts that price the review into the run). Neither hook reads it
- `run.review_sessions` — writer: `scripts/review-run.py`, once per skeptical round of a review run. Consumer: `scripts/review-run.py`, for the resume check on the next round. Neither hook reads it
- `run.review_reviewers` — writer: `scripts/review-run.py`, at each launch of a skeptical round, and at a `skip`. Consumer: `scripts/review-run.py`, for the resume check on the next round and the ledger of a skipped round; `crew-record.py`'s `arm_review`, for a skipped head; `scripts/spend.py` (`codex_tokens`); `scripts/crew-stats.py` ("Skeptical reviewers")
- `run.review_block`, `run.review_block_history` — writer: `scripts/review-run.py`, at a block and at each answer of the principal. Consumer: `scripts/review-run.py`, which stops at an open block and resolves the principal's reviewer; the project lead, which tells the principal and waits
- `run.kind` — writer: `/crew:review`, with `run set kind` at the record's creation. Consumer: `crew-record.py`'s `arm_review` (no cap); `crew:delivered-window` (the gate, the notice sort, the assist rule and the ship word); `scripts/crew-stats.py` (the `kind` column)
- `run.pr` — writer: `/crew:review`, once, at the record's creation. Consumer: `github-review.md`, which fills every `gh` command from it
- `run.rounds[].posted_review_id` — writer: the project lead, when `/crew:review`'s "Post the review" posts. Consumer: `github-review.md`'s search for a review already posted, before a post
- `run.escalations[].draft`, `run.escalations[].draft_changed` — writer: the project lead, with `escalation <index> set`, at `/crew:review`'s "Report and wait at the gate"; and `ledger.md`'s resume entry 1a on a review run. Consumer: `scripts/crew-stats.py` (the untouched-draft rate)
- `run.created_at` — writer: `crew-record.py init`. Consumer: `scripts/spend.py` (the checkout fallback only)
- `run.delivered_at` — writer: `crew-record.py`, on the first `deliver`, `run state delivered`, or `run set run_state delivered`. Consumer: `scripts/crew-stats.py` (the end of an `interrupted` run that has delivered); a human, or a later session, asking when the work was handed over and how long the delivered window ran
- `run.completed_at` — writer: `crew-record.py`, on `ship`, `run state complete`, and `run set run_state complete`. Consumer: `scripts/crew-stats.py` (`run_end`)
- `run.compactions` — writer: `hooks/pre-compact.py`. Consumer: `full-path.md`'s "Verify before you believe" (re-verify after an IC compacts) and "The territory's next package" (respawn)
- `run.instruments_used` — writer: the project lead, on every instrument dispatch. Consumer: a human (audit of instrument use)
- `run.standing_instructions` — writer: the project lead, at `SKILL.md`'s "Take the goal", or `/crew:review`'s "Take the PR". Consumer: a resumed session, which reads the two files again before its first dispatch
- `run.substitutions_requested` — history: no run writes it now. Consumer: none; a human reading an older record
- `run.steps_substituted` — history: no run writes it now. Consumer: `scripts/crew-stats.py` ("Steps the principal replaced"); `scripts/spend.py` (the Codex tokens of an older record)
- `run.plan_review` — writer: `scripts/plan-review.py`, at each point `plan-review.md`'s "The record" names. Consumer: `scripts/crew-stats.py` ("Plan reviews"); `plan-review.md`'s "Resume in the planning step", which `resume.md` and `full-path.md`'s "Resume after a kill" send a resumed session to
- `run.steps_skipped` — writer: none now; an older record holds it. Consumer: `scripts/crew-stats.py` ("Steps skipped by rule"); a human reading an older record
- `run.spend.transcript` — writer: `scripts/spend.py`. Consumer: `scripts/crew-stats.py`, the closing report
- `run.spend.codex` — writer: `scripts/spend.py`. Consumer: the closing report
- `run.slices` — writer: `crew-record.py slice add`, in the plan phase's mirror call (`plan-phase.md`'s "Write the split") and at a refactor-first slice (`plan-review.md`). Consumer: `crew-step.py slices`, `restack`, `branch`, `hand-over` and `cleanup`; `crew-record.py slice reconcile`; `crew-orch.py slices`; `scripts/plan-review.py` (the slice list); `scripts/crew-stats.py` and `scripts/spend.py` (one goal row)
- `run.goal`, `run.slice` — writer: `crew-step.py slices`. Consumer: the same scripts, to find the goal record and the slice
- `run.gh_stack` — writer: `crew-step.py launch-check`. Consumer: `plan-phase.md`'s "Write the split"; `simple-path.md`'s "Create the branch"
- `deliverables[].pr_base` — writer: `crew-step.py branch` and `restack`; the project lead and a window session, on a record that is no slice. Consumer: `crew-step.py hand-over` (the base of the PR) and `restack`
- `run.window.restack` — writer: `crew-step.py restack`. Consumer: `crew-step.py restack`, on a rerun; `ledger.md`'s resume list (entry 4a)
- `run.path` — writer: `crew-record.py init --path`. Consumer: `scripts/crew-stats.py` (the path column and the "Paths" table); `resume.md` (the path a resume takes)
- `run.steps` — writer: `crew-record.py init --path` (`path`); the plan phase, with `crew-record.py step`, at `autonomy-contract.md`'s "The preference sweep" (`sweep`) and in the split's mirror call (`plan`); each `crew-step.py` subcommand (`crew-step.md`'s "The step entry"). Consumer: `plan-phase.md`'s "Where you enter" (the re-entry before the split); `resume.md` and `SKILL.md`'s "Start the run phase" (the phase and the path file)
- `deliverables[].results` — writer: `scripts/spend.py --results`, at the close. Consumer: `scripts/crew-stats.py` (the "Results" table)
- `run.window.session.session_id`, `run.window.sessions[].session_id` — consumer: `scripts/spend.py` (the window sessions it prices)
- `run.kind`, `run.plan_review.outcome`, `run.window.session`, `run.window.sessions`, `run.park`, `run.parks` — consumer: `scripts/crew-stats.py` (the "Feature use" table). The table counts, over every record: the goal runs and the review runs by `run.kind`, the plan reviews with the outcome `ran`, the `decisions.md` entries with `Route: council`, the window sessions (each entry of `run.window.sessions`, plus a set `run.window.session` that the list does not hold), the parks (each entry of `run.parks`, plus a set `run.park`), and, from each `orchestrator.json` under `<record-root>/orchestrators/`, the orchestrator records and their subagent items

**`split.md` sections and fields**
- `Global Constraints` — consumer: stage 4/5 (project lead copies it into every IC spawn prompt)
- `Slice <id>` section, with its `Reason`, `Order`, `Stacks on` and `Lands together` lines — consumer: the plan reviewer of each slice record (`plan-reviewer.md`); mirrors `run.slices`
- `Deliverable <id>` section — consumer: the plan reviewer of a `simple` shape; cross-references `deliverables[].id`
- `Branch` and `Depends on` (deliverable) — an older full-path split only
- `Package <id>` subsection — consumer: stage 3 (the plan review's split questions); mirrors `packages[].id`
- `Territory` — consumer: the plan review, which labels each plan with it; one IC per territory on an older full-path record. Mirrors `packages[].territory`
- `Band` and its justification — consumer: Task 5 (`band-rubric.md`; a `deep` band needs the written justification)
- `File set` — consumer: stage 3 (disjointness check); mirrors `packages[].file_set`
- `Consumes` / `Produces` — an upper slice of a stack only. Consumer: the plan reviewer's interface questions; mirrors `packages[].interface_contract`
- `Acceptance criterion` — consumer: stage 3 (self-contained-acceptance check); mirrors `packages[].acceptance_criterion`

**`state.json` top-level keys**
- `goal` — consumer: stage 4 (project lead records the original goal text); Task 11 (PR body)
- `goal_slug` — consumer: stage 4 (record directory name); this file's Goal-slug uniqueness rule; `SKILL.md`'s sibling-record match in "Take the goal"
- `deliverables` — consumer: stage 5 (per-deliverable integration and recovery)
- `run` — consumer: stage 4/5 (project lead loop); stage 6 (spend, escalations)
- `packages` — consumer: stage 4 (project lead dispatch loop); stage 5 (recovery)

**`state.json` `deliverables` entry fields**
- `id` (deliverable) — consumer: `packages[].deliverable` cross-reference; `reviews/<deliverable-id>-*` filenames
- `branch` (deliverable) — consumer: stage 5 (merge target)
- `base` — consumer: stage 5 (recovery, `git log <base>..HEAD`)
- `state` (deliverable) — consumer: stage 5 (integration and re-plan); shares `pending`/`in-flight`/`abandoned` with a package's `state`. `integrated` is a package's alone; `pr-opened` and `work-complete` are a deliverable's alone
- `state_changed_at` (deliverable) — consumer: a human auditing the record's timeline; stage 6
- `pr_url` — consumer: stage 4 (PR opened in `pr-opened`); Task 11
- `checkout_branch` — consumer: stage 4 (`simple-path.md`'s "End the run" switches the checkout back to it)
- `checkout_restored` — consumer: a human, or a next session, asking why the checkout is on the deliverable branch

**`state.json` per-package fields**
- `id` — consumer: this file's `reports/<id>.md` and `plans/<id>.md` naming; the plan review (it labels each plan with its package id)
- `deliverable` — consumer: stage 5 (per-deliverable integration); cross-references `deliverables[].id`
- `territory` — consumer: stage 5 (one IC dispatched per territory)
- `state` — consumer: stage 4 (project lead loop); stage 5 (re-planning and recovery)
- `state_changed_at` — consumer: a human auditing the record's timeline; stage 6
- `band` — consumer: Task 5 (`band-rubric.md` defines what each value means)
- `file_set` — consumer: Task 7 (`crew:ic` self-review checks its diff against this); the plan review's file-set question
- `interface_contract` — consumer: the plan review's interface questions; Task 7/Task 8 (IC spawn prompt carries it)
- `acceptance_criterion` — consumer: Task 6 (`ic-contract.md`, tells the IC when to stop); `simple-path.md` and `full-path.md` "Verify before you believe" (the project lead runs it)
- `base` (package) — consumer: stage 5 (the review diff and the verification range, `<base>..HEAD`)
- `fix_rounds_used` — consumer: stage 5 (the fix-round breaker)
- `nudges_used` — consumer: the project lead's idle nudge (`simple-path.md`'s "The idle nudge")
- `ic_name` — consumer: `worktrees.json` (this file); stage 5 (project lead finds the worktree to verify)
- `red_checks` — consumer: `crew-stats.py` (the red checks that ran and the ones that passed)
- `plan_path` — consumer: Task 6 (`ic-contract.md`, "Write your plan first"); Task 7 (`crew:ic` writes it)
- `report_path` — consumer: Task 6 (`ic-contract.md` report contract); the project lead at "Verify before you believe"
- `round` — consumer: `crew:delivered-window`'s "Findings from a review" (which round's reply and source this package belongs to); this file's `run.rounds`
- `pushed_at` — consumer: this file's "What a delivered-window round still owes" (a package that still owes a publication)

**`state.json` state values** (shared by `packages[].state` and
`deliverables[].state`, except `integrated`, `pr-opened`, and
`work-complete`)
- `pending` — consumer: stage 4/5 (project lead loop dispatches from this state)
- `in-flight` — consumer: stage 5 (project lead loop, idle check)
- `integrated` (package only) — consumer: stage 5 (integration step and re-plan rule)
- `pr-opened` (deliverable only) — consumer: stage 4 (project lead opens the PR); Task 11 (PR body)
- `work-complete` (deliverable only) — consumer: stage 4 (`simple-path.md`'s "End the run"); stage 5 (`full-path.md`'s "Open the PR"); the investigation path's report ending
- `abandoned` — consumer: stage 5 (re-plan and breaker outcome)

**`state.json` band values** (canonical definitions live in Task 5's
`band-rubric.md`)
- `standard` — consumer: Task 5 (`band-rubric.md`); this file's worked example
- `deep` — consumer: Task 5 (`band-rubric.md`); this file's worked example

**`state.json` per-run fields**
- `run_state` — consumer: crew's `SessionEnd` hook (writer, `hooks/session-end.py`); stage 5
- `run_state` values `active`, `blocked`, `delivered`, `interrupted`, `complete` — consumer: this file's `run_state` transitions table; both crew hooks; stage 5, stage 6
- `run.session_ids` — consumer: stage 5 (resume, matches this run's project lead sessions)
- `run.repo` — consumer: stage 5 (every worktree command of the run)
- `run.review_rounds` — consumer: `crew-record.py`'s `arm_review` (it names the next round, `review_rounds` plus 1, on a review run)
- `run.review_pending` — consumer: stage 5 (resume in `delivered`, which owes a review on `head` when it is set)
- `run.review_session_ids` — consumer: `scripts/spend.py` (pricing); never the hooks
- `run.principal` — consumer: `autonomy-contract.md` (The principal); stage 5 (resume, which reads it instead of a message it no longer has)
- `spend` — consumer: the closing report, `scripts/crew-stats.py`
- `escalations` — consumer: stage 6; this file's `run_state` transitions table
- `escalations[].trigger` — consumer: stage 6
- `escalations[].question` — consumer: stage 6; the human answering it
- `escalations[].asked_at` — consumer: stage 6 (ordering, this file's timestamp rule)
- `escalations[].answer` — consumer: stage 6 (flips `run_state` back to the state it left, `active` or `delivered`)

**`worktrees.json` fields**
- `worktree` (path) — consumer: stage 5 (project lead verifies an IC against this path); `<run.worktree_base>/worktrees/<territory-slug>`
- `branch` — consumer: stage 5 (merge step)
- `session_ids` (per IC) — consumer: stage 5 (ownership matching); crew's `SessionEnd` hook (matches a worktree to the ending session)
- `orphaned` — consumer: crew's `SessionEnd` hook (writer); stage 5 `--resume` (prunes on it)

**`decisions.md` entry fields**
- `Route` — consumer: stage 6 (question routing)
- `Route` values `precedent`, `council`, `preference` — consumer: stage 6
- `Answer` — consumer: stage 6; Task 11 (copied into the PR body)
- `Citation` — consumer: stage 6 (the confidence rule)
- `Confidence` — consumer: stage 6 (the confidence rule)
- `Confidence` values `high`, `medium`, `low` — consumer: stage 6
- `Prior` — consumer: `council.md`; `crew-stats.py`, which measures whether the adversary moved the answer
- `Positions` — an old council entry only; `crew-stats.py` reads it
- `Losing` — consumer: `council.md`, where it holds the rebuttal
- `Models` — an old council entry only; `crew-stats.py` reads it
- `Spend` — an old council entry only; `crew-stats.py` reads it
- `Timestamp` — consumer: a human auditing the record's timeline; stage 6
- `Updated` — writer: `crew-record.py`'s `decision update`. Consumer: a human auditing the record's timeline

**Goal-slug format**
- `<kebab-case-slug>-<4 lowercase hex chars>` — consumer: stage 4 (project lead generates it when creating the record directory)

**Filename conventions**
- `reports/<id>.md` — consumer: Task 6 (`ic-contract.md` report contract); the project lead at "Verify before you believe"
- `plans/<id>.md` — consumer: Task 6 (`ic-contract.md`); Task 7 (`crew:ic`)
- `reviews/spec-critic-r<n>.md`, `reviews/<deliverable-id>-split-critic-r<n>.md` — history: no run writes them now. Consumer: `scripts/crew-stats.py` (their review kinds)
- `reviews/skeptical-r<n>.md` — writer: a Claude reviewer's own headless session, or `scripts/review-run.py` when the fallback supplies it and for every Codex report. Consumer: a review run's adjudication; `scripts/crew-stats.py` (the review kind, its catch rate and the goal-check counts of older records)
- `reviews/skeptical-r<n>-instructions.md` — writer: `scripts/review-run.py`, before it launches that review. Consumer: `--append-system-prompt-file` on a Claude reviewer's command, or stdin on a Codex reviewer's; a human asking what the reviewer was told
- `reviews/skeptical-r<n>-resume.md` — writer: `scripts/review-run.py`, before it resumes the reviewer of round `<n-1>`. Consumer: the resumed runner, on stdin
- `reviews/skeptical-r<n>-result.json` — writer: the shell redirect on a Claude reviewer's command. Consumer: the four checks of `scripts/review-run.py`, live and on a resume
- `reviews/skeptical-r<n>-run.sh` — writer: `scripts/review-run.py`, before it runs the reviewer. Consumer: the same script, which runs it with `bash`
- `reviews/skeptical-r<n>-result.stderr` — writer: the same shell line's `2>` redirect, for both runners. Consumer: a human or the project lead reading why a check failed; `scripts/review-run.py`, which reads the cause of a block, and a Codex reviewer's session id and token count, from it
- `reviews/skeptical-r<n>-result.txt` — writer: the shell redirect on a Codex reviewer's command, in place of the `.json`. Consumer: the four checks of `scripts/review-run.py`, which transcribe the report out of it, live and on a resume
- `reviews/skeptical-r<n>-result.exit` — writer: the same shell line's trailing `echo $? >`, for both runners. Consumer: the exit check of `scripts/review-run.py`, live and on a resume; its absence marks an attempt that never finished
- `reviews/skeptical-r<n>-reply.md` — writer: the project lead, before it creates any package from that report. Consumer: a resumed session, which reads it to see which findings already have packages
- `reviews/<round-id>-reply.md` — the same file for a patch round from any other source, with `<round-id>` from `run.rounds`. Writer and consumer as above; the send that closes it is `crew:delivered-window`'s "Send the reply file"
- `reviews/plan-review-r<n>.md` — writer: `scripts/plan-review.py run`, transcribing the runner's output (`plan-review.md`'s "Run the review"). Consumer: the project lead's adjudication; `scripts/crew-stats.py` (the review kind `plan review`)
- `reviews/plan-review-r<n>-instructions.md` — writer: `scripts/plan-review.py run` (`plan-review.md`'s "Run the review"). Consumer: the runner, on stdin
- `reviews/plan-review-r<n>-run.sh` — writer: `scripts/plan-review.py run`, and again on a resume rerun. Consumer: the headless shell that runs it
- `reviews/plan-review-r<n>-result.txt`, `reviews/plan-review-r<n>-result.stderr`, `reviews/plan-review-r<n>-result.exit` — writer: the run script. Consumer: `scripts/plan-review.py`'s exit check, verdict-pair check, cause match and token read; a missing `-result.exit` marks an attempt that never finished (`plan-review.md`'s "Resume in the planning step")
- `reviews/plan-review-r<n>-attempt<a>.md`, `reviews/plan-review-r<n>-instructions-attempt<a>.md`, `reviews/plan-review-r<n>-result-attempt<a>.txt`, `reviews/plan-review-r<n>-result-attempt<a>.stderr`, `reviews/plan-review-r<n>-result-attempt<a>.exit` — writer: `scripts/plan-review.py`, when it retires an attempt on an answer of the principal or a resume rerun (`plan-review.md`). Consumer: a human; `scripts/crew-stats.py` counts none of them as a review
- `evidence/<n>-<slug>.md` — consumer: `investigation-path.md` Phases 1 to 3 (the project lead reads the path, never the reading); an investigation council's spawn prompt
- `reviews/diagnosis-adversary.md` — writer: the project lead, copying the case one `crew:council-advocate` returned on the investigation path; an advocate writes no file (`agents/council-advocate.md`). Consumer: `investigation-path.md` (a report ending's only verification evidence)
