# Autonomy contract

This file decides how the project lead answers a question, when it stops to
ask, and how it counts what a run spends.

The **principal** is whoever handed the project lead its goal — the human in
the session, or another session. Every escalation goes to the principal. No
file names the human as the only principal.

**Reach the principal the way the goal arrived.** Three cases, and only three:

- **The goal was typed in this session.** Ask in this session, and only there.
  This pane is the principal's only answer channel: never open a
  `<cross-session-message>` to the same principal, even when a name for one of
  their other sessions is at hand. A question that lands inside a session the
  principal is working in is an interruption they did not ask for.
- **The goal arrived as a `<cross-session-message>`.** Write that envelope's
  `from-name` into `run.principal` at once. Send by `SendMessage`, addressed to
  `run.principal`. Never ask in your own pane. Nobody is watching that pane.
- **This is a `--resume` and `run.principal` is set.** Send by `SendMessage`,
  addressed to that value. A resumed session holds no envelope in its
  transcript, so the record is the only place it can learn who to answer, and
  the pane it would otherwise fall back to is the unwatched one.

When `run.orchestrator` is set, `orchestrator-report.md` says
what you write before you send the question, and when `run.principal`
changes.

`SendMessage`'s own contract says to copy an incoming `from` into `to`, and a
`from` does deliver. Use `from-name` anyway. `from` is a
socket path that dies with the process that opened it; a name still resolves
through `ListAgents` after the peer restarts, so one address works live and in
the record both.

**Write the principal into `run.principal` when the goal arrives**
(`record-commands.md`), from that same `from-name` — `from` only when the
envelope carries no name. When `run.orchestrator` is set, a later message
can change the value (`orchestrator-report.md`'s "A new orchestrator name").

**Everything you send the principal goes by that route**, not escalations
alone. The closing report is another: a principal that never learns the PR
opened has to poll the record for it. Under an orchestrator, the report is a
file of the record and the ready line names it (`simple-path.md`'s "End the
run"). So is every answer in the delivered
window (`crew:delivered-window`), where the question arrived by the same
route.

**Write the ask into `escalations` before you send it, every time.** The record
is what the run stands on, and a lost message costs latency, never
correctness. When the send itself fails — the session exited, the name no
longer resolves — write the question in your own pane as well, name the record
directory, and stay `blocked`. A failed send is the one case that puts the
question back in your pane.

**A resumed run re-sends what is still open.** `--resume` reopens `blocked` on
every `escalations` entry with no `answer` (`resume.md`). Those asks
were sent to a session that may be gone, so send each one again to
`run.principal` before you wait. Nothing else re-delivers them, and an ask
nobody holds stalls the run for good.

## Routing

Classify every question, and **write the routing into `decisions.md` before
you answer it**. A pivotal question that was routed wrongly is then visible
to an audit. Routing with no recorded reason is a defect. Write every entry
this file asks for with `crew-record.py`'s `decision`, in the form
`record-commands.md`'s "The decision forms" gives for it.

| Route | For | How |
|---|---|---|
| precedent | Anything an instruction or the repo already settles | An explicit instruction wins over repo precedent, however common that precedent is. Then a prior decision from this run. Then the repo. |
| council | Judgment on a data model, a public interface, a service boundary, or a cross-cutting pattern, **that the repo does not already settle** and that is hard to reverse | Convene a council: `council.md`. Its "An inline answer is a `precedent` entry" owns the one case with no council. |
| preference | What the principal wants, where evidence cannot decide | Resolve from `CLAUDE.md`, `.claude/rules/`, or a prior decision. Otherwise decide it on your recommendation, as "The preference sweep" says. Never escalate a preference, and never debate one. |

The preference route exists because precedent always names a winner, and
precedent is the wrong guide when the point is to change something
deliberately. Debating a preference question turns "I do not know what you
want" into "we established you want X", buried in a record. So you decide it
openly, and the PR body shows the choice to the principal.

**Split precedent.** When two patterns exist and no instruction covers the
choice, do not pick the more common one. If new files use one pattern and old
files use the other, the newer one is the direction of travel — record that
and proceed. If the split does not track age, it is a preference question.

Treat each of these with the weight of an instruction: a lint rule against
the pattern, a `deprecated` marker, a migration document, a codemod.

## The preference sweep

Between the spec and the split, read `charter.md` and `spec.md` again. List
every open question in them that turns on what the principal wants. Decide
each one on your recommendation. Ask the principal none of them.

**A preference question is one the repo cannot answer.** No instruction, no
prior decision from this run and no precedent decides it.

Two kinds of question stay preference questions even though the repo looks
like it answers them:

- **A split precedent that does not track age** (above). The repo holds two
  answers, so it holds none.
- **A deliberate change.** The charter asks to change what the repo does, so
  the existing pattern describes what is being replaced. Precedent cannot
  settle whether to keep it, and "the repo already does X" is not an answer
  to "should it still do X?".

Everything else the repo settles is a precedent question, however long the
answer takes to find.

**Decide each preference question on your recommendation.** Everything on
the deliverable branch can change until the merge, so the principal can
reverse a choice at PR review. A choice that acts outside the deliverable
branch is not a preference question: it is trigger 2. Log each choice with
one `decision preference` call and `--line "Reversible: yes, decided on
recommendation"`. `Answer:` holds your choice and the options, and
`Citation:` the reason. For a split precedent, write each pattern with its
usage count, an example `path:line`, and whether the split tracks age. The
rule holds for a preference question found later in the run too:

```markdown
## Which label does the new menu entry use?
Route: preference
Answer: "Export as CSV". Options: "Export as CSV" or "Download CSV".
Citation: charter.md is silent on the label. src/menu.ts:40-52 holds the neighbours, and both say "Export as".
Confidence: medium
Reversible: yes, decided on recommendation
Timestamp: 2026-08-24T14:30:00Z
```

**List every choice for the principal.** The PR body lists each one under
`## Choices to check`, and the closing report lists them too
(`simple-path.md`'s "End the run"). Each item holds:

```
<the question, in one line>
Options: <each option, and what the run commits to under it>
Chosen: <which, and why>
Rule to record: <the rule, in the words you would commit, or "none">
```

The `Rule to record` line proposes a rule for the target repo's instruction
files, so the next run finds the answer as precedent. Quote the rule word for
word. Write no rule for a choice that the principal did not approve
("Record the answer as precedent", below). **Check the wording against
`writing-standard.md`'s checklist before you write it.** An answer that
cannot pass it as one rule is a package, not one rule.

**Run `crew-step.py launch-check` here, every time** (`crew-step.md`). It
runs "The launch checks" below and prints each result. Answer the `ask
collect` line it prints, and escalate a collect hit. The call escalates
nothing itself.

A run whose launch checks pass escalates nothing at the sweep and goes
straight to the split. **The sweep writes a step entry on every run**, so an
audit can tell "none found" from "never looked". Chain it to the sweep's last
write, so it costs no turn of its own:

- You decided one question or more: chain `--then step sweep --detail "<the
  title of each question you decided>"` to the last `decision preference`
  call of the sweep.
- You decided none: the sweep makes no write. Chain `--then step sweep
  --detail none` to the split's first call (`plan-phase.md`'s "Write the
  split").

A `sweep` entry then means that every preference entry of the sweep exists,
and `resume.md` reads it so.

## The launch checks

This section owns the three launch checks. None can be fixed mid-run, and
none depends on an answer.

1. **`base`: a worktree base is reachable.** Every worktree this run cuts
   lives under one base: a held checkout and the review worktree. The default
   base is `<record-dir>`. A worktree-isolated session that refuses it falls
   back to `<repo>/.claude/worktrees/crew/<goal-slug>`. That fallback base
   must also pass one more check: the repo's test command does not collect
   files under `.claude/`. The command's config excludes it, or its runner
   skips dot directories. pytest skips them. vitest, for example, does not by
   default. The check fails only when both bases fail. A refused `git -C` into
   a checkout the run never writes, such as the shared checkout, is not a
   failure.
2. **`remote`: this run can push and open a PR.** The repo has a remote. A
   checkout with no remote cannot push or open a PR.
3. **`gh-stack`: `gh stack` runs.** The call records the result in
   `run.gh_stack`. Its `ask gh-stack` line asks nothing at the sweep. Only a
   slice list that holds a stack needs `gh stack`, so only that split fails
   on it: `plan-phase.md`'s "Write the split" asks then.

A failed check is trigger 3. Every run that reaches the sweep needs `base` and
`remote`: it can cut a worktree under the base, and it pushes.

**A failed launch check comes before the preference rule.** The sweep never
decides one, even when its answer looks like a preference. The failure of
`remote` offers the three ends `simple-path.md`'s "End the run" names. Write
it with `escalation add` using the trigger text `launch check 3: no remote` —
a fixed phrase, so "End the run" can find this entry among any others trigger
3 wrote. It reads the answer instead of asking again: one answer, recorded
once, settles both ends of the run. An older record can hold the text
`launch check 3 (trigger 6): no remote`, and `crew-step.py` finds it too.

Send the launch check asks as one batch, the way the goal arrived (Reach the
principal, above). A principal that sent the goal by message answers by
message; one that typed it answers in the session. Write each question with
`crew-record.py escalation add` (`record-commands.md`), and set `run_state:
blocked`. Then wait — and when the batch went by message, wait by **ending your
turn**. A message reaches an idle session as a new turn; a project lead that
sits inside its own turn may never see the answer. `park.md`
says when to park the session instead of waiting in place. Never start the
split under an assumption.

An unanswered batch never becomes an assumption. A session that dies holding
one is marked `interrupted`, and `--resume` reopens the run `blocked` on the
same entries (`resume.md`). Nothing else expires it. An older record
can also hold preference questions that its sweep asked. Wait for their
answers the same way.

## Council

`council.md` owns the council: when you convene one, its one form, the
adjudication and its entry. Read it when a council starts.

## Escalation triggers

Stop and ask the principal only on these. Decide every other question
yourself: record it in `decisions.md`, and list each preference choice and
each close council in the PR body (`simple-path.md`'s "End the run"). The
principal reads every choice there and can change it before the merge.

1. No falsifiable acceptance criterion can be written for the goal. Abort
   before you do any work. On the investigation path it fires later, from
   Phase 1, because only a scouting pass can tell you that the symptom has no
   reproduction. Abort there on that one pass: leave the
   diagnosis deliverable in the state it reached, and change nothing in the
   repo.
2. Any action outside the deliverable branch: the main branch, production,
   or credentials. A merge the principal asked for is the answer, not the
   trigger: `crew:delivered-window`'s "A merge request" runs it.
3. A launch check of "The launch checks" fails: no worktree base is
   reachable, the checkout has no remote to push to, or the slice list holds
   a stack and `gh stack` does not run.
4. A round of the delivered window takes the go-ahead gate. It fires only
   when the gate is on. The trigger text is `go-ahead (round <round-id>[,
   <round-id>])`, one entry per wake that names each gated round.
   `crew:delivered-window`'s "The go-ahead gate" owns when the gate is on,
   which rounds take it and what the ask holds.
5. A review that a setting names a reviewer for cannot run: the plan review
   (`Plan reviewer`, `plan-review.md`'s "When the review cannot run") or a
   review run's skeptical review (`Skeptical reviewer`, `review-runner.md`'s
   "When the reviewer cannot run"). The reviewer is absent, the account is
   logged out, the quota is used, the call times out, the call fails or the
   setting cannot run. The principal chose that reviewer, and no other
   reviewer takes its place. The ask says which review could not run, the
   reviewer, the cause and the evidence lines that the script printed, and it
   offers three answers: "try again", another reviewer for this run, or a word
   to go on with no review. Nothing that waits on the review starts until the
   answer lands: the ICs stay stopped after their plans, and a review run
   starts no round and posts no review. The same trigger holds for a plan that
   no review read after round 2 (`plan-review.md`'s "The owed plans"). Only
   the principal's word answers, and you never decide a skip.
6. A conflict of the PR with its base that the run cannot resolve with both
   sides kept, or a resolution that fails its checks. Nothing is pushed. Its
   trigger text is `restack conflict` for a slice of a stack:
   `crew-step.py restack` writes the ask, and `crew:delivered-window`'s
   `change-request.md`, "A restack line", owns the answer. It is `rebase
   conflict` for any other PR: `crew:delivered-window`'s
   `merge-request.md`, "Rebase onto the base", owns the ask and the answer.

7. The plan phase prices a design that is bigger than the smallest one that
   meets the intent of `spec.md`. It fires before the split, when the larger
   design is three times or more the changed lines of the small one, or adds
   a table, a route, a service or shared state that the small one does not
   need. The trigger text is `smallest design (<goal slug>)`. The ask names
   both designs, their sizes in changed lines, and what each cut thing would
   cost to add. It offers "small design" or "larger design". Nothing is
   built until the principal's word lands.

8. A design of the design step needs the approval of the principal, or two
   dispatches of the designer failed. The trigger text is `design approval
   (<goal slug>)`. `design-step.md`'s "The approval" and "A failed dispatch"
   own when it fires, what the ask holds and what each answer does.

**A cut is never silent.** When the plan leaves out a thing that the ticket or
goal asks for, the principal learns what is left out, why, and what it would
cost to add. A cut under the thresholds of trigger 7 goes in `## Choices to
check` of the PR body (`simple-path.md`'s "End the run" owns that section)
and in the closing report. A cut above them goes through trigger 7, not
through that list.

An older record can name a trigger by an old number. Read its trigger text,
not its number.

Do everything that does not depend on the answer first, then ask once. Batch
what you can into one interruption.

## How to escalate

**Check three sources first, before every escalation except triggers 4, 5, 6 and 8.**
Look for the answer in the charter text, in the standing instructions
(`SKILL.md`'s "Standing instructions"), and in the sibling records,
whatever their `run_state`. `SKILL.md`'s "Take the goal" says which records
are siblings. Read their `decisions.md` entries and their `escalations`
answers. A `Ticket defaults` section settles a ticket question, so that
question never escalates. A source that answers ends the question.
Otherwise, the `decisions.md` entry for the escalation carries a `Checked:`
line, written with `--line`, that names the three sources and what each
said:

```
Checked: charter: no answer. Standing instructions: no section on it. Sibling records: AGI-3068-a4b6 asked and got no answer.
```

**Retry an environment fault before you escalate it.** A fault you hit
yourself, such as a VPN drop, a DNS failure or a 5xx from GitHub, may clear
on its own. Retry it on a timer, three times at one minute intervals. Then
escalate, and name the three attempts in the question.

Write the ask with `crew-record.py escalation add`, which stamps `asked_at`
and leaves `answer` `null`, and set `run_state: blocked`. When the answer
lands, write it with `escalation answer <index>`, and set `run_state` back to
the state it left: `active`, or `delivered` when every deliverable holds a
terminal state.

**Then send it, the way the goal arrived** (The principal, above). This holds
for every trigger above, not only the sweep. The plan phase sends no ask:
`plan-phase.md`'s "A question" replaces the send. An escalation that reaches the
record and no reader stalls the run.

Make the ask productive. Name the options with evidence, and name your
recommendation.

**Propose instruction text. Never write it without explicit approval.**
An instruction is configuration, and changing it is the principal's
decision, not a side effect of a run.

## Record the answer as precedent

An answer that stays in the record settles the question for this run alone.
The next run on the same repo finds no precedent and asks it again. So every
rule the principal approves becomes **one rule in the target repo's own
instruction files**, on the deliverable branch. A choice you decided on your
recommendation is not approved: write no rule for it. Its `Rule to record`
line in the PR body is the offer.

**Before the hand-over, you write it yourself, at integration** —
`simple-path.md`'s "Integrate", or `full-path.md`'s for an older record —
beside the other shared-file edits
you make there. This happens only for an approved answer that the record
already holds, such as the answer to an older record's sweep. Dispatch
nothing for it, for two reasons. A repo's instruction files are shared files,
and you own every shared file; an IC that edits a root `CLAUDE.md` from its
worktree collides with every other package. You also hold the answer
already, so a dispatch would re-send the contract, the brief and the
checklist to deliver one line.

Write the wording the principal approved, and **commit it in that step**. An
uncommitted rule reaches no reviewer and no PR: the final diff reads committed
history.

`writing-standard.md`'s `## Before you open the PR` checklist picks the
container for a rule about the code: a rule every session in the repo needs
goes in the root `CLAUDE.md`, and a rule that covers one area of the repo
goes in a `.claude/rules/` file scoped to that path. A fact about running
crew in this repo goes in `.claude/crew.md`, under its section in
`SKILL.md`'s "Standing instructions". You ran that checklist on the wording
you proposed. Run its container check again now, since the repo may have
changed under you, and **name the file you wrote the rule into on the
`Answer:` line of the older record's sweep entry**, with a second `decision
update` (`record-format.md`'s "An older sweep entry").

`crew:ic-instructions` owns the answer that cannot pass the checklist as one
rule. That is a package, so it goes in the split.

Write nothing when the principal refuses, or answers the question and not the
rule. Record the refusal in that older sweep entry instead, with the same
`decision update` (`record-format.md`'s "An older sweep entry"). An audit
can then tell a refusal from a step you skipped.

**After the hand-over, an approval is a change request.** When the principal
approves a `Rule to record` line of the PR body, `crew:delivered-window`
sorts the message as a change request: one package that writes the rule.

**A corrected repo fact gets the same offer.** At the hand-over and in the
delivered window, the principal can correct you on a fact about this repo:
a test that is red on main, a hook and its workaround, the team a ticket
goes under. Then offer to write it to `.claude/crew.md` under the right
section, and quote the wording word for word. On approval, write it on the
deliverable branch and commit it. It goes out with the branch's next push.

## The usage limit line

A charter can carry `Usage limit: <pct>`. Only the
orchestrator writes it. With no line, nothing in this section applies.

With the line, run `python3 <plugin>/skills/orchestrator/scripts/crew-usage.py
check --limit <pct>` before each dispatch and before each push. While ICs
work, keep `crew-usage.py watch --limit <pct> --until stopped` running as a
background Bash command. It costs no turn until it exits 20, and a turn spent
waiting on an IC runs no `check`. At `slowed` (exit 10) go on: the
orchestrator decides how many implementers work. At `unknown` (exit 30) go on
as at `normal`: `usage.md`'s "The slow-down rule" says why.

At exit 20 (`stopped`), do this:

1. Commit.
2. Dispatch nothing more.
3. Tell each working IC to commit its work and stop at once. Start no new
   step.
4. Tell the principal in one line.
5. Arm `crew-usage.py wait` as a background Bash command. It costs no turn,
   and its exit wakes you. `park.md` says when to park the session after you
   arm it, and when to wait in place.

When `wait` exits while you wait in place, resume with no word from the
principal, and arm the `watch` again. A pause or stop message from the
principal is a plain pause, whatever its cause: do steps 1 to 4, arm no
`wait`, and resume only at the principal's resume word. A new value of the line, sent to you, replaces the old one.
`skills/orchestrator/references/usage.md` owns the levels, the limit and the
file.

## Spend

A run's cost is measured from its transcripts, in dollars at list price. After
each package integrates, again before the PR opens, again after each skeptical
round of a review run returns and its session id is recorded, and once more at
the ship word (`crew:delivered-window`'s "The word that the work shipped"), run
`python3 <skill-dir>/scripts/spend.py <record-dir> <checkout> --write`. It
prices this run's own sessions — yours, your subagents' and the teammates' —
into `spend.transcript`. Nothing else counts the project lead's own session or
a teammate.
`<checkout>` is `run.checkout`, and the script reads it only when the run's
sessions wrote no transcript. The script also splits the cost by role and
prints the Codex line apart from it. State your own share and the Codex line in
the closing report.

**Spend is a report, not a gate.** No figure stops a run, and no trigger
fires on cost. State the run's spend in the closing
report, and let the principal decide what to do with it. The loops that could
run away are bounded by the fix-round cap and the nudge cap.

**A dollar figure in the brief is a preference, not a limit.** Record it in
`decisions.md` on the preference route and report the run's spend against it.
Escalate on it only when the principal asked to be told.
