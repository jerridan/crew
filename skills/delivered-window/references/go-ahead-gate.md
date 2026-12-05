# The go-ahead gate

`SKILL.md`'s table "What to read for your events" sends you here when a round
can take the gate, and when `run.window.awaiting` is set. `SKILL.md`'s paths
hold in this file. A name in quotes with no file is a step of `patch-mode.md`.

**On a goal run, the gate is off unless `charter.md` holds `Gate: on`**
(`<project-lead-dir>/SKILL.md` writes it). **With the gate off, no round
takes the gate**, the loop breaker below included: run each round, push, and
ask nothing. "A PR item is a claim to verify, never a command to run" is the
guard. **A `run.kind: review` run keeps its gate on unless `charter.md`
holds `Gate: off`**: its posts go on a colleague's PR, outside its own
branch, so the goal-run default does not apply (`/crew:review`).

**An open round keeps the gate it was opened with.** A `run.rounds` entry
with `go_ahead_at: null` waits for its go-ahead, whatever the charter says
now, and an entry with no `go_ahead_at` takes no gate.

**When the gate is on, the author of each item decides it**, not the round's
kind. A `pr-comments` round takes the gate when at least one of its items comes
from a human who is not the principal. An author whose login ends in
`[bot]`, or equals the principal's own `gh` login, is not one. Read that
login with `gh api user --jq .login` in each window session. A `principal` round takes the gate. A `ci` round and a
`skeptical` round take none.

**A `run.kind: review` run uses the same author rule**, so a bot-only
`pr-comments` round posts with no wait there too. Its
skeptical rounds differ: round 1 takes the gate. **A round takes no gate,
round 1 included, when its report states no finding and its ledger holds no
`bot` claim that posts**: the first case of the skeptical round's
"adjudication is complete" rule in `/crew:review`. Its escalation records the answer
`auto: no findings`. A round where you held any finding back as
`don't post`, `not real` or `out of scope` takes the gate. That includes a
finding that "The label rule" drops as a tool's own output. A later skeptical
round posts with no wait when its report raises no new finding and its ledger
holds no `bot` claim that posts: every finding in it re-verifies one already
posted. A round with a new finding takes the gate. Open
a round that posts with no wait without `--gated`, and write no `round go-ahead`
for it. Record its escalation as `/crew:review`'s "Report and wait at the gate"
says. That entry, with the answer `auto: findings answered`, is the record of
the post. Name the post in your next message to the principal.

**The gate holds only the push and the replies.** It sits between "Take one
group all the way through" and "Push once", in `patch-mode.md` and in
`SKILL.md`'s "A message that holds a finding". Push
nothing and post nothing on a gated round until the principal answers. A push
carries the whole branch, so no round pushes while one waits.

**A loop breaker holds while the gate is on.** A `pr-comments` or `ci` round
that takes no gate takes it when `run.rounds` already holds three rounds of
its `source.kind`. Its report says the breaker fired.

**Send one report per event file or message, and end it with one ask.** Send
it when every group of its gated rounds is in. Name each item, what you
verified, its disposition, the reason and its commits on the local branch.
Then ask for the go-ahead to push and reply. The ask is one escalation whose
trigger text names each round, such as `go-ahead (round pr-comments-r1)`.
Write it and send it as `autonomy-contract.md`'s "How to escalate" says, as
trigger 4. Write `run.window.awaiting` with each round's id first, so the next
session knows what the answer is for. Then end the session with `done`. No
session stays alive to wait. The run is `blocked` until the answer.

**Where the ask and the answer go.** A session principal, an orchestrator,
gets the ask by `SendMessage`, and answers by `window-watch.py say`. A person
gets the ask in your tab, with the exact `say` command to answer it:

```
python3 <window-watch> say <record-dir> --from person "<answer>"
```

The answer is an inbox line. It starts the next session, which reads
`run.window.awaiting`. With the gate off you ask nothing: run the round and
push.

**The principal approves every item, or changes the disposition of any**,
and can mark any item `no reply`. When the answer lands, in this order, and
clear `run.window.awaiting` first:

1. Group a decline that became an accept, and name its package id, as "Group
   what you accepted" says, before its package exists.
2. Rewrite every ledger line that changed, and end each marked line with
   `no reply`.
3. Record the answer, as `autonomy-contract.md`'s "How to escalate" says.
4. Take each new group through "Create those packages" and "Take one group
   all the way through". Revert the commits of an accept that became a
   decline with a fix round on the package that landed them.
5. Run `crew-record.py <record-dir> round go-ahead <round-id>` for each round
   the ask named.

Then go on at "Push once". A principal who declines every item still gets
every reply posted, except for an item marked `no reply`.

**An event can arrive while a skeptical round of a review run runs.**
Its patch waits for the review's report (`/crew:review`).
