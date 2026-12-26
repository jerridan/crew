# crew

`crew` is a Claude Code plugin: an autonomous project lead that takes one goal
to a PR ready for review and picks the cheapest model for each piece of work.
The repo root is the plugin root.

Most files here are markdown, and verifying a change to one is reading it.
Each script has a seeded test beside it, named `test-<script>`.

## What this file holds

This file holds what an agent needs to work in this repo: the layout by
directory, the owner of each rule, the writing rules, the constraints and the
workflow.

It never holds history, the status of a feature, a count of runs, or a line
per script or per feature. A change adds a line here only when it adds a
directory, or a reference that owns a rule. Each other fact goes elsewhere:

| Fact | Where it goes |
|---|---|
| What changed, and why | a finding in `docs/design.md` §15 |
| What has run | `skills/project-lead/scripts/crew-stats.py` |
| What a file does | the first lines of that file |

Keep this file under 200 lines. A PR that takes it over 200 lines removes
lines in the same PR.

## Layout

| Directory | What it holds | What loads it |
|---|---|---|
| `.claude-plugin/` | the plugin manifest and the marketplace entry | the plugin loader; `/plugin marketplace add` |
| `.claude/rules/` | the path-scoped rules of this repo | Claude Code, for a session that edits a matching path |
| `.github/` | the PR template and the PR review bot workflow | GitHub |
| `.pr-review/` | the config of the PR review bot | the PR review bot |
| `agents/` | the definitions of the dispatched agents | the dispatcher, at spawn time |
| `skills/project-lead/` | `/crew:project-lead`: the goal, the plan phase and the start of the run phase | its skill trigger |
| `skills/project-lead/references/` | the references of a run, one subject each (see Authority) | the file or the step that names one |
| `skills/project-lead/references/reviewer-blocks/` | the blocks of a headless review, one file each | the headless review script, at run time |
| `skills/project-lead/scripts/` | the record writer, the step sequences, the reviews, the spend and the stats, with their tests | the project lead, from Bash; a person runs the tests and the stats |
| `skills/delivered-window/` | `crew:delivered-window`, its references, the watcher and the PR scripts, with their tests | a window session; the project lead at the hand-over; the watcher |
| `skills/review/` | `/crew:review`, its references and the script that builds a review's post | its skill trigger; the project lead in a review run |
| `skills/orchestrator/` | `/crew:orchestrator`, its references, the record writer, the launcher and the usage figures, with their tests | its skill trigger; the orchestrator and the watcher, from Bash |
| `hooks/` | `hooks.json`, the `SessionEnd`, `PreCompact` and `SessionStart` hooks, the board pane mod, and the tests of the hooks | the plugin loader, in every session |
| `tests/` | the tests of the board pane mod, and its fixtures. Run them with `claude plugin test`, with `CLAUDE_CONFIG_DIR` set to a new empty directory | a person |
| `types/` | the `$.state` contract of the board pane mod | the plugin loader, from `plugin.json` `types` |
| `docs/` | the design, its archive and the frozen build records, `tickets.md` among them | a person |

A run's own output — charter, spec, plan, state, reports, reviews — never
lands in this repo. It goes to `<record-root>/<goal-slug>/`, where the root
is `$CREW_RECORD_ROOT` or, by default, `~/.claude/crew/`.

## Authority

`docs/design.md` is the spec. Read the section you are changing before you
change behavior. §15 holds the open questions and the findings; add a new
finding there.

The backlog is the GitHub project "crew":
https://github.com/users/jerridan/projects/2.

Each reference owns one subject and is canonical for it. A path with no
directory is in `skills/project-lead/references/`.

| Reference | What it owns |
|---|---|
| `skills/project-lead/SKILL.md` | the entry point, the named dispatches and their shutdown, the standing instructions and the label of a finding |
| `autonomy-contract.md` | how a question is routed, the preference sweep, the launch checks, when a project lead escalates and to whom, and the spend |
| `design-step.md` | the design step of a project lead: when it runs, the dispatch of the designer, the link, the approval, a failure and a resume |
| `plan-phase.md` | the plan phase: the scouting, the spec, the shape, the split and its mirror call, the re-entry and the result lines |
| `council.md` | the council: when a project lead convenes one, its one form, the adjudication and the entry |
| `simple-path.md` | the loop for one package: one named IC, one branch, no merge. Each slice runs it |
| `slices.md` | the run phase of a goal split into more than one PR |
| `full-path.md` | the resume of an older record with several packages on one deliverable. No new run enters it |
| `investigation-path.md` | the loop from a symptom to a diagnosis, and its two endings |
| `crew-step.md` | the command line, the step lines and the exit codes of `crew-step.py` |
| `record-commands.md` | the project lead's read of the record and each `crew-record.py` call it makes |
| `record-format.md` | the goal record: every file, field, value and state transition |
| `band-rubric.md` | the model a package or a dispatch gets |
| `ic-contract.md` | what an IC may and may not do, and its report statuses |
| `review-output.md` | the shape every review reports its findings in |
| `plan-review.md` | the plan review, the one review before code |
| `plan-reviewer.md` | the plan reviewer's own instructions |
| `skeptical-review.md` | a review run's skeptical review: its arming, its resume entries and its ledger |
| `review-runner.md` | how a review run runs `review-run.py`, and the rules of a headless review |
| `reviewer-blocks/` | each block of a headless review, in its own file |
| `resume.md` | what `--resume` reopens, re-enters and re-runs |
| `park.md` | the park: when a project lead parks, the waiter and the wake |
| `orchestrator-report.md` | what a project lead that an orchestrator started writes into the orchestrator record, and the rules of such a run |
| `writing-standard.md` | how an instruction file and a README are written |
| `skills/delivered-window/SKILL.md` | the delivered window on every path: every event after the hand-over |
| `skills/delivered-window/references/pr-watch.md` | the poll and the cursor of the watcher |
| `skills/delivered-window/references/patch-mode.md` | the patch rounds of a review's findings |
| `skills/delivered-window/references/ledger.md` | what every round shares: the dispositions, the resume list and the recovery |
| `skills/delivered-window/references/go-ahead-gate.md` | the go-ahead gate of a round |
| `skills/delivered-window/references/change-request.md` | a change request and a restack line |
| `skills/delivered-window/references/merge-request.md` | a merge word, a rebase word, a `conflict` line and a `dismissed` line |
| `skills/delivered-window/references/ship.md` | the merge, the deploy and the ship word |
| `skills/review/SKILL.md` | `/crew:review`: a review of a colleague's PR, from the take to the merge |
| `skills/review/references/github-review.md` | what a review run posts, and its label rule |
| `skills/review/references/severity-rubric.md` | the six labels of a review finding |
| `skills/review/references/later-round.md` | the head and the base of a later round |
| `skills/review/references/auto-review.md` | the read of the repo's review bot |
| `skills/orchestrator/SKILL.md` | the orchestrator's own rules: the manager rule, the authority, the goal message, the inbox, the merge and the concurrency |
| `skills/orchestrator/references/orchestrator-record.md` | the orchestrator record and its command line |
| `skills/orchestrator/references/launcher.md` | the command line of `launcher.py`, and the defaults of an implementer |
| `skills/orchestrator/references/usage.md` | the plan usage figures, the levels and the slow-down |
| `skills/orchestrator/references/resume-and-close.md` | the resume of an orchestrator, the close of an item and the close of a run |
| `skills/orchestrator/references/subagent-items.md` | the subagent item: the test, the dispatch, the PR window, the escalation and the close |
| `skills/orchestrator/references/rename.md` | the steps after a rename of the orchestrator session |
| `.claude/rules/readme.md` | the shape of the README, and which change updates which section |

A rule lives in exactly one file. Point at that file from anywhere else. A
second copy is worse than no copy, because nothing decides which copy wins.

## Writing rules

Read `skills/project-lead/references/writing-standard.md` before you draft or
edit any Claude instruction — a `CLAUDE.md`, a `.claude/rules/` file, a
`SKILL.md`, an agent definition, or a file under `references/`, this one
included. Check the draft against its `## Before you open the PR` checklist
before you commit. That checklist defines done.

Read its `## Writing for a person` section before you touch `README.md`, a PR
body or an issue. State the action; leave the reasoning in `docs/design.md`.
Design voice in the README is the drift that keeps coming back.
`.claude/rules/readme.md` owns the README's shape and says which change
updates which section, in the same PR.

Those prose rules are ASD-STE100 — Simplified Technical English. Apply them to
every file here, and to each commit message and PR body. Only the
container-choice check is limited to the standard's four container types.

## Constraints that are easy to get wrong

- A change to what the plugin loads — `agents/`, `skills/`, `hooks/`, or the
  manifests — bumps `version` in both `.claude-plugin/plugin.json` and
  `.claude-plugin/marketplace.json`. Keep the two values equal. Nothing else
  bumps it: `docs/`, `README.md`, `CLAUDE.md` and `LICENSE` never reach a
  plugin user, so a bump for them says a release happened when none did.
- The hierarchy is project lead → ICs. Write **project lead** in full every
  time; the bare word `lead` names no tier here (design §15.19, §15.95).
- Every dispatch of a project lead is named, except the plan phase and the
  designer. `skills/project-lead/SKILL.md`'s "Every dispatch is named" owns the
  rule whole (design §3, §15.20a, §15.20b, §15.21, §15.12, §15.20, §15.189).
- A teammate built from an agent definition **appends** the body to its default
  system prompt, in both display modes, and neither applies `skills:`. The
  split-pane mode replaced the prompt when §15.20d was written and appends it on
  2.1.268, so write an agent body that survives both (design §15.20d, §15.89e).
- Frontmatter `hooks` is ignored for teammates and banned for plugin agents.
  Crew's hooks ship in `hooks/hooks.json` (design §12, §13.1).
- A spawn-time `model` overrides an agent's frontmatter, and
  `reasoning_effort` cannot travel that way. `band-rubric.md` owns what
  follows from that (design §8, §12).
- No crew agent invokes a superpowers skill. Every superpowers process skill
  stops for a human, and removing that stop is the point of this plugin. Copy
  a checklist word for word instead, so it stays easy to re-sync (design §2,
  §14).
- Draw a diagram as text inside a fenced block, never as mermaid. Mermaid
  renders inconsistently across the places these files get read, and it
  degrades to nothing when it fails.
- `docs/implementation-plan.md` and `docs/stage-2-run/` are evidence from the
  first hand-driven run. Do not edit them, and do not repair their paths —
  they are relative to the larger plugin repo crew was built inside. Record
  what you learned from them in `docs/design.md` §15 instead.
- `docs/tickets.md` is frozen too. Do not edit it, and do not add a ticket to
  it. File the ticket as an issue (see Workflow).

## Communication

Report progress as you work. Name each decision as you make it. Say plainly
when something failed, or when you got it wrong. Never finish work silently —
a completed task with no reply reads as a stall.

Ask when a choice is genuinely the user's. Name the option you recommend.

## Workflow

- Branch, commit with a one-line message, open a draft PR. Crew merges only
  when the principal says to.
- Fill in `.github/pull_request_template.md` for every PR: a plain-language
  summary, the ticket link and the change type, then the agent context.
- File a new ticket as an issue in jerridan/crew, and add the issue to the
  project "crew": https://github.com/users/jerridan/projects/2.
- Never hard wrap text you send to GitHub — `writing-standard.md` says why.
- Exercise a change against this checkout, never the installed copy:
  `claude --plugin-dir <path to this repo>`.
- Spawning a teammate needs no display mode: in-process is the default. Split
  panes are the opt-in: `--teammate-mode tmux` or `iterm2` (design §15.20c,
  §15.89d). Pass tmux to give each IC a pane (design §15.93).
- Set `CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION=false` for an experiment you drive
  in tmux. A suggestion lands in the input box unsent, and a session reading
  the pane cannot tell it from a person's typing (design §15.47).
- The `Skill` tool is auto-rejected in headless `claude -p`, so a probe that
  relies on invoking one passes vacuously (design §12).
