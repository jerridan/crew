# Autonomy contract

This file decides how the project lead answers a question, when it stops to
ask, and how it counts what a run spends (design §6, §8).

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
`from` does deliver (design §15.72f). Use `from-name` anyway. `from` is a
socket path that dies with the process that opened it; a name still resolves
through `ListAgents` after the peer restarts, so one address works live and in
the record both.

**Write the principal into `run.principal` when the goal arrives**
(`record-format.md`), from that same `from-name` — `from` only when the
envelope carries no name. When `run.orchestrator` is set, a later message
can change the value (`orchestrator-report.md`'s "A new orchestrator name").

**Everything you send the principal goes by that route**, not escalations
alone. The closing report is another: a principal that never learns the PR
opened has to poll the record for it. So is every answer in the delivered
window (`crew:delivered-window`), where the question arrived by the same
route.

**Write the ask into `escalations` before you send it, every time.** The record
is what the run stands on, and a lost message costs latency, never correctness
(design §15.21). When the send itself fails — the session exited, the name no
longer resolves — write the question in your own pane as well, name the record
directory, and stay `blocked`. A failed send is the one case that puts the
question back in your pane.

**A resumed run re-sends what is still open.** `--resume` reopens `blocked` on
every `escalations` entry with no `answer` (`record-format.md`). Those asks
were sent to a session that may be gone, so send each one again to
`run.principal` before you wait. Nothing else re-delivers them, and an ask
nobody holds stalls the run for good.

## Routing

Classify every question, and **write the routing into `decisions.md` before
you answer it**. A pivotal question that was routed wrongly is then visible
to an audit. Routing with no recorded reason is a defect. Write every entry
this file asks for with `crew-record.py`'s `decision`, in the form
`record-format.md`'s "`decisions.md`" gives for it.

| Route | For | How |
|---|---|---|
| precedent | Anything an instruction or the repo already settles | An explicit instruction wins over repo precedent, however common that precedent is. Then a prior decision from this run. Then the repo. |
| council | Judgment on a data model, a public interface, a service boundary, or a cross-cutting pattern, **that the repo does not already settle** and that is hard to reverse | Convene a council: `council.md`. Answer inline **only** if you can cite why every alternative is implausible, and write that answer as a `precedent` entry. |
| preference | What the principal wants, where evidence cannot decide | Resolve from `CLAUDE.md`, `.claude/rules/`, or a prior decision. Otherwise decide it by the reversible rule in "The preference sweep", or escalate. Never debate a preference. |

Answer a question inline only when you can cite why every alternative is
implausible. Confidence with no citation is not confidence.

The preference route exists because precedent always names a winner, and
precedent is the wrong guide when the point is to change something
deliberately. Debating a preference question turns "I do not know what you
want" into "we established you want X", buried in a record instead of raised
as a question.

**Split precedent.** When two patterns exist and no instruction covers the
choice, do not pick the more common one. If new files use one pattern and old
files use the other, the newer one is the direction of travel — record that
and proceed. If the split does not track age, it is a preference question.

Treat each of these with the weight of an instruction: a lint rule against
the pattern, a `deprecated` marker, a migration document, a codemod.

## The preference sweep

Between the spec and the split, read `charter.md` and `spec.md` again. List
every open question in them that turns on what the principal wants. Decide
each one the reversible rule below allows, and escalate the rest as one
batch.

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

**Decide a reversible question on your recommendation.** A preference
question qualifies when all three of these hold:

1. The charter does not settle it.
2. You hold a recommendation at medium confidence or higher.
3. The choice is reversible before the hand-over: no file is deleted, no
   public interface is renamed, and no data is migrated.

Decide it on your recommendation. Log it with one `decision preference` call
and `--line "Reversible: yes, decided on recommendation"`
(`record-format.md`). The hand-over message lists every decision taken this
way, so the principal can reverse one before the merge. A question that fails
any condition escalates, so the batch holds only those questions. The rule
holds for a preference question found later in the run too.

Ask one block per question:

```
<the question, in one line>
Options: <each option, and what the run commits to under it>
My recommendation: <which, and why>
Record it? <the rule, in the words you would commit>
```

The `Record it?` line asks for permission to write the answer into the target
repo, so the next run finds it as precedent. Quote the rule you would commit,
word for word — approval of a filename is not approval of wording. Record the
answer as precedent, below, owns what happens next.

**Check the wording against `writing-standard.md`'s checklist before you ask.**
An answer that cannot pass it as one rule is a package, and the split is still
ahead of you here. Nothing can add a package at integration.

Use the competing-patterns form under How to escalate instead for a question
about two patterns already in the repo. That form's `usages` and `Age:` lines
have nothing to say about any other kind of question.

**Run `crew-step.py launch-check` here, every time, and put a failure in the
same batch** (`crew-step.md`). It runs two of `full-path.md`'s "Check the
launch conditions": "A worktree base is reachable" and "This run can push and
open a PR", which the trigger text below calls launch check 3. Answer the
`ask collect` line it prints, and escalate a collect hit. The call escalates
nothing itself. Each is trigger 6, does not depend on an answer, and cannot be
fixed mid-run. Every path needs both: every path cuts a review worktree under
the base, and every path pushes. The teams-flag check stays where it is — it
only matters once the goal has been sent to the full path, so that rule runs
it, not the sweep. A run that asks the
preference questions first and fails a launch check afterwards has
interrupted the principal twice.

Check 3's failure is a preference question, not a plain block: offer the
three ends `simple-path.md`'s "End the run" names. Write it with
`escalation add` using the trigger text `launch check 3 (trigger 6): no
remote` — a fixed phrase, so "End the run" can find this entry among any
others trigger 6 wrote. It reads the answer instead of asking again: one
answer, recorded once, settles both ends of the run.

Send the batch the way the goal arrived (Reach the principal, above). A
principal that sent the goal by message answers by message; one that typed it
answers in the session. Write each question with `crew-record.py escalation add`
(`record-format.md`) — never `run set`, which replaces the whole list — and
set `run_state: blocked`. Then wait — and when the batch went by message, wait
by **ending your turn**. A message reaches an idle session as a new turn; a
project lead that sits inside its own turn may never see the answer (design
§15.72i). `park.md` says when to park the session instead of waiting in
place. Never start the split under an assumption: the split is what the
answers shape, and every later moment costs a fix round.

An unanswered batch never becomes an assumption. A session that dies holding
one is marked `interrupted`, and `--resume` reopens the run `blocked` on the
same entries (`record-format.md`). Nothing else expires it.

A run whose sweep finds no preference question, or decides every one,
escalates nothing and goes straight to the split. Record the sweep in
`decisions.md` either way, so an audit can tell "none found" from "never
looked". `record-format.md` owns that entry.

## Council

`council.md` owns the council: when you convene one, its one form, the
adjudication and its entry. Read it when a council starts.

## Escalation triggers

Stop and ask the principal on any of these. **This list is a floor, not a
ceiling.** Ask whenever being wrong would take the run off the rails, and
record that the ask was your judgment rather than a trigger. A question costs
one interruption; a run built in the wrong direction costs a day.

1. No falsifiable acceptance criterion can be written for the goal. Abort
   before you do any work. On the investigation path it fires later, from
   Phase 1, because only a scouting pass can tell you that the symptom has no
   reproduction (design §9.5). Abort there on that one pass: leave the
   diagnosis deliverable in the state it reached, and change nothing in the
   repo.
2. A preference question that no instruction resolves and the reversible
   rule in "The preference sweep" does not decide. The sweep above collects
   these before the split. One found later still stops the run.
3. Removed. A question that no one can settle goes to the project lead's
   decision, as `council.md` says.
4. Any action outside the deliverable branch: the main branch, production,
   or credentials. A merge the principal asked for is the answer, not the
   trigger: `crew:delivered-window`'s "A merge request" runs it.
5. Removed. After the second fix round, the project lead fixes the package or
   hands over with the failure named, as the path file says.
6. One of the three launch checks in `full-path.md`'s "Check the launch
   conditions" fails: the goal needs the full path and agent teams are off,
   or — on any goal — no worktree base is reachable or the checkout has no
   remote to push to. None can be fixed mid-run.
7. The goal needs more than one **deliverable**. `full-path.md` runs one
   deliverable's packages; nothing loops over deliverables or reads
   `split.md`'s `Depends on` yet. Say which deliverables you would cut it
   into, and ask whether to run the first alone.
8. A round of the delivered window takes the go-ahead gate. The trigger text
   is `go-ahead (round <round-id>[, <round-id>])`, one entry per wake that
   names each gated round. `crew:delivered-window`'s "The go-ahead
   gate" owns which rounds take it and what the ask holds.
9. The plan review cannot run: the reviewer that the `Plan reviewer` setting
   names is absent, the account is logged out, the quota is used, the call
   times out, the call fails or the setting cannot run
   (`plan-review.md`'s "When the review cannot run"). The principal chose that
   reviewer, and no other reviewer takes its place. The ask says that the plan
   review could not run, the reviewer, the cause and the evidence lines that
   `plan-review.py` printed, and it offers three answers: "try again", another
   reviewer for this run, or a word to go on with no plan review. The ICs stay
   stopped after their plans until the answer lands. The same trigger holds for
   a plan that no review read after round 2 (`plan-review.md`'s "The owed
   plans"). Only the principal's word answers, and you never decide a skip.

Do everything that does not depend on the answer first, then ask once. Batch
what you can into one interruption.

## How to escalate

**Check three sources first, before every escalation except triggers 8 and 9.**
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

Write the ask into `state.json`'s `escalations` with all four of its
fields — `trigger`, `question`, `asked_at`, and `answer: null` — set
`run_state: blocked`, and fill `answer` and set `run_state` back to the state
it left when the answer lands: `active`, or `delivered` when every deliverable
holds a terminal state (`record-format.md`'s transitions table).

**Then send it, the way the goal arrived** (The principal, above). This holds
for every trigger above, not only the sweep. An escalation that reaches the
record and no reader stalls the run.

Make the ask productive. Name the options with evidence, name your
recommendation, and offer to record the answer as an instruction:

```
Two patterns exist for <job> and no instruction covers it:

A. <pattern> — <N> usages, e.g. <path:line>
B. <pattern> — <M> usages, e.g. <path:line>
Age: <does the split track age, or not>
My recommendation: <which, and why>

Which should this repo use? Want me to record the answer in <CLAUDE.md or
the right .claude/rules/ file> so the question does not come back?
```

**Propose the instruction text. Never write it without explicit approval.**
An instruction is configuration, and changing it is the principal's
decision, not a side effect of a run.

## Record the answer as precedent

An answer that stays in the record settles the question for this run alone.
The next run on the same repo finds no precedent and asks it again. So every
preference answer the principal approves becomes **one rule in the target
repo's own instruction files**, on the deliverable branch.

**You write it yourself, at integration** — "Integrate" in `simple-path.md`
or in `full-path.md` — beside the other shared-file edits you make there.
Dispatch nothing for it, for two reasons. A repo's instruction files are
shared files, and you own every shared file; an IC that edits a root
`CLAUDE.md` from its worktree collides with every other package. You also
hold the answer already, so a dispatch would re-send the contract, the brief
and the checklist to deliver one line.

Write the wording the principal approved, and **commit it in that step**. An
uncommitted rule reaches no reviewer and no PR: the stale-status sweep and the
final diff both read committed history.

`writing-standard.md`'s `## Before you open the PR` checklist picks the
container for a rule about the code: a rule every session in the repo needs
goes in the root `CLAUDE.md`, and a rule that covers one area of the repo
goes in a `.claude/rules/` file scoped to that path. A fact about running
crew in this repo goes in `.claude/crew.md`, under its section in
`SKILL.md`'s "Standing instructions". You ran that checklist at the
sweep, on the wording you proposed. Run its container check again now, since
the repo may have changed under you, and **name the file you wrote the rule
into on the sweep entry's `Answer:` line**, with a second `decision update`
(`record-format.md`).

`crew:ic-instructions` owns the answer that cannot pass the checklist as one
rule. That is a package, so it goes in the split — which is why the sweep,
not this step, judges the fit.

Write nothing when the principal refuses, or answers the question and not the
`Record it?` line. Record the refusal in the sweep entry instead, with the
same `decision update` (`record-format.md`), so an audit can tell a refusal
from a step you skipped.

**A corrected repo fact gets the same offer.** At the hand-over and in the
delivered window, the principal can correct you on a fact about this repo:
a test that is red on main, a hook and its workaround, the team a ticket
goes under. Then offer to write it to `.claude/crew.md` under the right
section, and quote the wording word for word. On approval, write it on the
deliverable branch and commit it. It goes out with the branch's next push.

## The usage limit line

A charter can carry `Usage limit: <pct>` (`record-format.md`). Only the
orchestrator writes it. With no line, nothing in this section applies.

With the line, run `python3 <plugin>/skills/orchestrator/scripts/crew-usage.py
check --limit <pct>` before each dispatch and before each push. While ICs
work, keep `crew-usage.py watch --limit <pct> --until stopped` running as a
background Bash command. It costs no turn until it exits 20, and a turn spent
waiting on an IC runs no `check`. At `slowed` (exit 10) go on: the
orchestrator decides how many implementers work. At `unknown` (exit 30) go on
as at `slowed`: `usage.md` says why.

At exit 20 (`stopped`), and on a pause message from the principal for the
usage window, do this:

1. Commit.
2. Dispatch nothing more.
3. Tell each working IC to commit its work and stop at once. Start no new
   step.
4. Tell the principal in one line.
5. Arm `crew-usage.py wait` as a background Bash command. It costs no turn,
   and its exit wakes you. `park.md` says when to park the session after you
   arm it, and when to wait in place.

When `wait` exits while you wait in place, resume with no word from the
principal, and arm the `watch` again. A new value of the line, sent to you, replaces the old one.
`skills/orchestrator/references/usage.md` owns the levels, the limit and the
file.

## Spend

A run's cost is measured from its transcripts, in dollars at list price.
After each package integrates, again before the PR opens, again after each
skeptical round of a review run returns and its session id is recorded, and once more at
the ship word (`crew:delivered-window`'s "The word that the work
shipped"), run
`python3 <skill-dir>/scripts/spend.py <record-dir> <checkout> --write`. It
prices this run's own sessions — yours, your subagents' and the teammates' —
into `spend.transcript` (`record-format.md`). Nothing else counts the project
lead's own session or a teammate, and those were 90% of two measured runs
(design §15.50). `<checkout>` is `run.checkout`, and the script reads it only
when the run's sessions wrote no transcript. The script also splits the cost
by role and prints the Codex line apart from it (`record-format.md`'s Spend).
State your own share and the Codex line in the closing report.

**Spend is a report, not a gate.** No figure stops a run, and no trigger
fires on cost (design §8, §15.76). State the run's spend in the closing
report, and let the principal decide what to do with it. The loops that could
run away are bounded by the fix-round cap and the nudge cap.

**A dollar figure in the brief is a preference, not a limit.** Record it in
`decisions.md` on the preference route and report the run's spend against it.
Escalate on it only when the principal asked to be told.
