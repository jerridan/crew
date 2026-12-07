# Park

This file owns the park: when a project lead ends its large session at a long
wait, the call that does it, the rules of the small waiter session that takes
its place, and the wake. `crew-step.md` owns the `park` and `unpark` command
lines. `record-format.md`'s `park` and `parks` rows own those fields, and
its layout the `park/` files.

A park ends your session and starts a **waiter** in its place. The waiter has
your session name, working directory and model, and it holds only its first
prompt. A wake after hours then rewrites the waiter's small context, not the
build context. The run goes on from the record, as `resume.md` says.

For now, a park needs `run.orchestrator`. The orchestrator record holds the
launch identity of your session, and a hand-started session has none. A run
with no orchestrator waits in place, as `autonomy-contract.md` says. This is
the current limit, and a later change can add a park for a hand-started run. A `/crew:review`
run never parks.

## When you park

Every goal-run path parks the same way: the simple path, each slice
record, the investigation path and an older full-path record.

| The wait | What you do |
|---|---|
| `stopped` at the usage limit | Do steps 1 to 4 of `autonomy-contract.md`'s "The usage limit line". Then arm `crew-usage.py wait`. Wait in place when the wake of `wait` comes inside one hour of your last turn. The wake of `wait` is the reset plus one poll of `wait`. Else park with `--reason usage` and `--until <reset epoch>`. The reason: the prompt cache lives one hour, counted from your last turn. A wake inside that hour reads the cache and costs nothing. A wake after it rewrites the whole context. |
| A pause or stop message from the orchestrator | Commit. Then park with `--reason pause --by <the principal's name>` at once, whatever the length. The principal's name is `run.principal`. With an orchestrator, that is the orchestrator. Arm no `wait` and pass no `--until`: the pause ends only at the principal's resume word, whatever its cause. |
| An escalation, sent | The wait is for a person, and its length is unknown. When no IC works and no background task the run needs is armed, arm a background timer that ends inside one hour of your last turn. Arm it as the last tool call of your turn, so that nothing long runs between the arm and the end of the turn. An answer before the timer ends goes on in place, at no extra cost. When the timer exits, park with `--reason question`. The reason: the park turn must start inside one hour of the last turn, so that it reads the cache. Then the waiter holds the long wait. |

**Never park while an IC or the plan phase works, or while a worktree is
dirty.** An IC and a plan phase die with the session. A plan phase that
returned its result line does not work. Tell each IC to commit its work and
stop first, as the usage limit line says, and wait for its report.

## The call

1. Write `handover.md` with all nine headings filled, as
   `crew:delivered-window`'s "The hand-over" says.
   Heading 8 holds one line that points at `run.park`.
2. Commit.
3. Arm the in-place wait of the table above, when it has one. A failed park
   leaves this session alive, and its wait then runs as it would have.
4. Run `crew-step.py park` as `crew-step.md` says, with `--next` set to the
   step the resumed run takes first.
5. On exit 0, end your turn. The helper starts the waiter, then stops this
   session after its delay. A wake during that delay is safe: the helper
   reads the record again before each write and each stop, as
   `crew-step.md` says.
6. On exit 1, read the line. Nothing was parked. Fix the cause or wait in
   place.

A park that fails after the waiter started rolls back. The waiter stops, the
park moves to `run.parks` with a `failed` entry, and this session stays.

## The waiter

Follow this section when your first prompt names it. You hold the record
directory and the goal slug and nothing else. The waiter starts with the
launch base and no extra (`skills/orchestrator/references/launcher.md` owns the form). A tool that an extra
gave is gone after the wake. When the work needs it again, tell the
orchestrator in one line.

1. Answer the prompt with one line. Read `run.park` from `state.json`.
2. When `run.park.reason` is `usage` and the charter has a `Usage limit:`
   line, arm `crew-usage.py wait` as a
   background Bash command.
3. When `run.park.until` is set and no `crew-usage.py wait` runs, arm a
   background timer that ends at that epoch:
   `sleep $(( <until> - $(date +%s) ))`. No `wait` runs when step 2 armed
   none, or when `wait` exited 1. A time in the past ends the timer at once.
4. Wait. A message or typed text wakes you only as the table says.

| `run.park.reason` | What wakes the run |
|---|---|
| `usage` | `crew-usage.py wait` exits 0, or a resume word from the principal |
| `pause` | a resume word from the principal. `wait` never wakes it |
| `question` | a message that answers the open question |
| any reason, with `run.park.until` set | the timer of step 3 exits |

**Only exit 0 of `wait` is a reset.** Exit 1 means no usage figures exist.
Arm the timer of step 3 when `run.park.until` is set. Else stay parked, say
in one line that you wait for a word, and wait for one.

**Any other message keeps you parked.** A `rejoin` after an orchestrator
restart is one, and so is a status request, and so is a pause or stop word.
Answer in one line from the record: the stage, the park reason, the until
time when `run.park.until` is set, and the open question. Re-arm `wait` or
the timer when the reason needs one and none runs. Do not resume.

## The wake

On a wake, invoke `crew:project-lead` with `--resume <goal-slug>`. The wake
message stays in your context, and the resumed run acts on it. `resume.md`
owns what the resumed run does first.
