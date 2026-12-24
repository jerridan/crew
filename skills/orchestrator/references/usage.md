# Plan usage and the slow-down

This file owns the plan usage figures of the account, the levels, and the
orchestrator's slow-down rule. `crew-usage.py` computes the levels. The
project lead side (`autonomy-contract.md`'s "The usage limit line") points
here and copies none of it.

Every command below is `python3 <plugin>/skills/orchestrator/scripts/crew-usage.py
<command>`. Written `crew-usage.py <command>` in short.

## The shared file

`<record-root>/usage.json` holds the newest figures of the account. The
record root is `$CREW_RECORD_ROOT` or `~/.claude/crew/`. `crew-usage.py` is
its only writer. Writes are atomic and safe when many sessions write at once.

| Field | Holds |
|---|---|
| `five_hour`, `seven_day` | `used_pct` and `resets_at` (epoch seconds) of each window |
| `updated_at`, `source` | when the newest sample arrived, and which session or command wrote it |
| `five_hour_at`, `seven_day_at` | when a reading last replaced the figure of that window: the age of the figure |
| `plan_limits` | `false` when the account has no plan limits, else `true` |
| `checked_at` | when `plan_limits` was set to `false` |
| `refresh_attempt_at`, `refresh_failed` | when the last fresh reading started, and whether it failed |
| `sessions` | per session id: `at` and the last `[used_pct, resets_at]` of each window it sent |
| `window_first` | the first sample seen in the current five-hour window: `resets_at`, `at`, `used_pct` |

The merge rule applies to each window. A sample with a later `resets_at`
replaces the stored one. Within the same `resets_at`, a status line sample
wins only with a higher percent, so the old sample of an idle session never
lowers the figure. The fresh reading reads the account, and so its figure
replaces the stored one in the same `resets_at` also when it is lower. That is
how a partial reset of a window shows: the next fresh reading lowers the
figure. A lower five-hour figure from a fresh reading also starts
`window_first` again from that figure. The file keeps in `sessions` the last
figure of each window that each session sent, for 2 days. A sample that
repeats the last figure of its own session is an old sample: it changes
nothing, so an idle session cannot raise a lowered figure again. A session
that gets an API response sends a new figure, and that figure is merged by the
rule above. The first sample of a session has no last figure and is merged. A
sample with no figures changes nothing. A sample with figures clears `plan_limits: false`.

`updated_at` and `source` move only when the five-hour figure advances: a
higher percent in the same window, or a later window. A repeat of the stored
figure, a lower one from a status line sample, and a seven-day-only advance do not move them. An idle
session repeats its old figure and so cannot hide that the figure is old. The
fresh reading is the one writer that moves `updated_at` on an equal or a lower figure.

## Which sessions contribute

| Session | Contributes |
|---|---|
| A launched implementer | A sample on every status line refresh |
| The orchestrator session | Nothing |
| A session the user starts by hand | Nothing |

The figures of a session change only when it gets an API response, or at its
start. An idle session keeps its old figures.

An idle session sends the seven-day figure and no five-hour figure after a
reset. So a stored five-hour figure can stay as it was, and then it belongs to
the window that ended.

A session that no launcher started has no wrapper. It gets a figure in one of
two ways: `crew-usage.py show --fresh` or `refresh` takes a fresh reading, or
the session starts with `--settings` set to the output of `crew-usage.py
settings`. When neither gives a figure for the current window, `show` and
`check` say that no current figure exists (below). They withhold a current
level, and they print the last reading of that window with its age.

The fresh reading covers the sessions that contribute nothing. It starts a
bare `claude` and reads the account's figures (below). It does not read a
session.

## What the figure is worth

The figure is as old as its newest sample. `check` and `watch` take a fresh
reading when the newest sample is older than 5 minutes. So the figure lags by
at most 5 minutes plus the burn in that time. `show` takes no fresh reading
unless you give `--fresh`, because the board calls it. It prints the age of
each window.

A figure that no reading supports is no level. That is a figure whose window
has reset, because the figure says nothing about the new window. `show` and
`check` never print it as a current level. `check` and `watch` take a fresh
reading first, and that reading gives the figure of the new window. `unknown`
stays only when the fresh reading failed or the last attempt is less than 5
minutes old.

Take the worst case: a session works and contributes no sample. The measured
burn is 2 points a minute. In 5 minutes that is at most 10 points.

The five-hour figure starts `slowed` at 80. That is 15 points below the
default limit of 95, and it is larger than the 10-point worst case. So a figure
that reads below `slowed` cannot hide a limit that the account already
crossed, unless the burn is more than 2 points a minute. The 80 is a fixed
number. It does not move with `--limit`.

## The fresh reading

`crew-usage.py refresh` starts `claude --restricted --strict-mcp-config
--settings <json>` with no prompt. The start loads no user plugin and reads no
settings file. It takes no model turn. It records the figures its status line
gets and ends the process. It gives up after 30 seconds.

| Result | Exit code | File |
|---|---|---|
| The status line ran and gave figures | 0 | the figures are recorded |
| The status line ran and gave none, and the file holds no five-hour window | 0 | `plan_limits: false` |
| The status line ran and gave none, and the file holds a five-hour window, reset or not | 1 | `refresh_failed: true`; the stored figures stay |
| `claude` did not start, or ran no status line | 1 | the attempt is recorded; the figures stay |

Only `refresh` records `plan_limits: false`. An account with no plan limits,
for example an API-key account, has no five-hour figure. A timeout on a plan
account never turns the meter off, because the stored window outranks it. A
window that has reset outranks it too: a start that gives no figures is no
proof of no limits.

`check`, `watch` and `watch --until stopped` start `claude` only when the
newest figure is older than 5 minutes and the last attempt is 5 minutes old or
more. The attempt is claimed under the file lock. So two processes that find
the file stale start one `claude`, and a failed start is not retried for 5
minutes. The `refresh` command always starts.

`claude` reads its user settings from `$CLAUDE_CONFIG_DIR/settings.json` when
that variable is set, else from `~/.claude/settings.json`. The status line
wrapper reads the same file.

Run `refresh`, `check` and `watch` from a directory that `claude` already
trusts, for example the orchestrator's repo. In a directory it does not trust,
`claude` asks for trust, the status line never runs, `refresh` exits 1 after 30
seconds, and `check` falls back to the stored file.

## The levels

`check [--limit <pct>]` prints the level and exits with its code. The limit
defaults to 95. `check` reads no other copy of the limit. Its line carries
`sampled=<UTC ISO>`, the time of the figure it read.

| Level | Exit code | When |
|---|---|---|
| `normal` | 0 | below `slowed`, or with no plan limits or no figures |
| `slowed` | 10 | the five-hour figure is at or above 80 and below the limit, or the seven-day figure is at or above 90 and its window has not reset, also after the five-hour window reset |
| `stopped` | 20 | the five-hour figure is at or above the limit |
| `unknown` | 30 | the stored five-hour window has reset and no reading came after it, and no seven-day figure of a current window is at or above 90 |

The `unknown` line is `unknown last_five_hour=<pct>% window_reset=<UTC ISO>
sampled=<UTC ISO> age=<age> source=<source>`. It has no `five_hour=` word,
because that word names a current figure. A `slowed` line after a five-hour
reset shows the old figure in the same words. Every `check` line carries
`age=`.

The two thresholds, 80 and 90, are fixed numbers. They do not move with
`--limit` or `pace.limit_pct`. With a limit of 80 or less, the five-hour
figure reaches `stopped` before `slowed`. A seven-day figure whose window has
reset counts for nothing. The forecast sets no level. It gives only `full_at`:
it is linear, from `window_first` to the newest sample, and it needs at least
10 minutes between the two. With less, there is no `full_at`.

`show --json` prints `{"five_hour": {...}, "seven_day": {...}}`, with
`updated_at` and `source` beside it. Each window holds `used_pct`,
`resets_at`, `reset`, `known`, `last_pct`, `sampled_at` and `age` (seconds,
`null` when the file holds no time for it). The five-hour window holds `full_at`
too: the forecast epoch of 100 percent, or `null`. `used_pct` is `null` and
`known` is `false` for a window that has reset: `last_pct` holds the old
figure. Plain `show` prints one line per window, with `sampled` and `age`.
For a window that has reset it prints `unknown`, the last figure and its age,
and, for the five-hour window, how to get a figure.

| `show` exit code | Meaning |
|---|---|
| 0 | figures printed |
| 1 | no figures yet: no file, or no five-hour figure |
| 2 | the account has no plan limits |

After a window's `resets_at` has passed, `show` prints `used_pct` `null`,
`full_at` `null` and `reset: true` for that window, until a new sample
arrives. It never prints 0 for it: no reading says the new window is at 0.

The board reads `show --json` (`orchestrator-record.md`'s board section). It
treats any non-zero exit, and a `null` `used_pct` of the five-hour window, as
no meter.

A reading that you send to another session, or write in a message, carries the
sample time of the figure: the `sampled=` value of `check` and `watch`, or
`sampled_at` of `show --json`. Never write a time from memory. A figure with
no time reads as current, and it is not.

## The launch value

An implementer contributes through the status line of its session. Print the
launch value, then pass it to the launcher as `start --settings`
(`launcher.md`):

```
crew-usage.py settings --cwd <worktree path>
```

`<worktree path>` is `<checkout top level>/.claude/worktrees/<name>`.
`launcher.md` says how to compute it before `start` runs.

The value is JSON. It sets a `statusLine` command that records the sample, and
then shows the user's own status line with the same stdin and its exit code.
It keeps `padding` and `refreshInterval` of the user's line when the user sets
them. With no user line, it shows nothing. A fault in the recording never
removes the user's line. No command here changes a settings file.

## The watch

The orchestrator arms no usage watch. `crew-orch.py wait` checks the level at
each poll, with `check --limit` set to `pace.limit_pct`
(`orchestrator-record.md`'s "`wait`" owns the command). It writes `pace.mode`
and `pace.slots.max` itself, and it wakes the orchestrator only for a rise to
`slowed` or `stopped`, or for a reset after a level that was not `normal`.
After a window that stayed `normal`, a reset costs no turn. Each wake line
carries the `sampled=` time of the figure.

The orchestrator acts on the wake line as "The slow-down rule" says. It
writes no mode itself.

`crew-usage.py watch --limit <pct>` stays for a person and for a project
lead. It prints one line when the level changes, and one on a reset. It
prints nothing otherwise. A five-hour figure of a window that has reset shows
as `five_hour=none (last reading <pct>%)`, at `unknown` and at `slowed`. Each
line carries `sampled=<UTC ISO>`.

```
usage level=<level> five_hour=<pct>% limit=<n>
usage reset: level=<level> five_hour=<pct>%
```

The first level that `watch` reads prints nothing, whatever it is.

`watch --limit <pct> --until stopped` prints nothing while the level is below
`stopped`. At `stopped`, even on its first read, it prints one `usage
level=stopped ...` line and exits 20. When the level goes to `unknown`, it
prints one `usage level=unknown ...` line and goes on. A project lead runs it
in the background (`autonomy-contract.md`).

## The slow-down rule

The mode, the slot counts and the limit live in `pace` of the orchestrator
record (`orchestrator-record.md`). There is no second copy. `wait` writes
the mode, and it owns the temporary `slots.max` of a slow-down. You write
neither. You can change the configured maximum at any time, as the `pace set`
rule of `orchestrator-record.md`'s "`pace`" says.

- At `slowed`: start no new implementer, and dispatch no new subagent for a
  subagent item (`subagent-items.md`). `wait` has set `slots.max` to 1. Tell
  each implementer above that number to pause: it finishes its current
  package, commits, and waits for your resume word. The pause does not end at
  the reset, because a seven-day `slowed` outlasts it. Tell each implementer to defer optional work that starts a
  new process on the plan, until the reset. A push that starts a CI run is such work.
- At `stopped`: tell each implementer to stop. It commits and starts no new
  step. Dispatch no new subagent.
- At the reset: `wait` has set the mode to `normal` and restored `slots.max`
  to the number that it held before the slow-down, which `wait` kept in
  `pace.slots.normal_max`. The wake line says `reset level=normal`. Send the
  resume word to each paused implementer, up to the restored `slots.max`.
  A paused implementer starts again only on that word.
- At `unknown`: `wait` treats it as `normal`. The five-hour window of the
  figure has ended, and the new window starts empty. `check` tries a fresh
  reading at most every 5 minutes, and a launched implementer sends a figure
  at its first response. So a real figure replaces `unknown` soon after crew
  burns usage. One risk remains: use outside crew, while each fresh reading
  fails, shows only when a current figure arrives. A seven-day figure at or
  above 90 whose window has not reset gives `slowed`, not `unknown`. After a
  slow-down, `wait` prints the reset line, so send the resume word as at the
  reset. The orchestrator itself never sets the level.
- With no plan limits: there is no meter and no slow-down. The level stays
  `normal`.

An implementer's own project lead acts alone only at `stopped`
(`autonomy-contract.md`). It takes your pause message as a plain pause and
waits for your resume word (`park.md`'s pause row). At its own `stopped`, it
waits with `crew-usage.py wait`, which exits 0 once the stored five-hour window
has reset, or a later window shows in the file. With no figures it exits 1 at
once. At exit 30 (`unknown`) it goes on as at `slowed`: it defers optional work
that starts a new process on the plan, and it never stops for an unknown level.

`slots` limits the working implementer items only (`SKILL.md`'s
"Concurrency" owns the count). A subagent item takes no slot. A slot is not a
brake on burn. In one window, a single working implementer moved the five-hour figure from 61% to 82%
in 19 minutes. A headless review run, a CI review run on the same plan, and the
implementer's own ICs burn usage outside the slot count. The level is the
brake: the five-hour figure at 80, and the seven-day figure at 90.

## The limit

The limit is 95 by default. `pace.limit_pct` holds it. Two things change it:

- The principal's word.
- A `Usage limit` section of the standing instructions
  (`skills/project-lead/SKILL.md`'s "Standing instructions").

Pass the limit to every `check` and `watch` that you run as `--limit`. Write `Usage limit:
<pct>` into each goal you send, as a copy of `pace.limit_pct` at that time.
When the limit changes, write the new value to `pace.limit_pct` with `pace
set`, and send the new value to each implementer. The next poll of `wait`
reads it.
