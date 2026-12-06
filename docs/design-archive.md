# crew design: the archive

This file holds the entries of `docs/design.md` §15 that describe a removed or
replaced feature. No file under `agents/`, `skills/` or `hooks/` runs these
features today. Each entry keeps its number and its text as it was. In
`docs/design.md` §15, one line stays for each moved entry, so a citation of its
number still resolves. Read an entry here as history, not as the current
design.

## Archived §15 entries

3. **The spend ceiling value.** Unknowable until the first runs produce
   cost-per-package data. Start deliberately low and raise it.

   Decided 2026-08-31 (T4): the default is 2,000,000 tokens, set by
   `SKILL.md` step 1 (now "Take the goal", §15.71) when the principal names
   no ceiling. It is a
   placeholder chosen low on purpose, not a measurement. Raise it from the
   first runs' `spend.by_agent` totals.

8. **The plan gate collides with the idle hook.** Every IC must stop and wait
   after writing its plan (§9.2 step 3), but the `TeammateIdle` check must
   find a *report* on disk before it lets an IC idle, not a plan (§13.1's
   report-on-disk rule; `record-format.md` lines 36-37). The two collide by
   construction. The hook is stage 5, and was unprobed when this item opened
   (probed 2026-08-31, §15.29), so neither file could resolve this alone;
   `ic-contract.md` only names the post-plan wait as an expected pause, not an
   idle to fix.

   Decided 2026-08-29: the record carries the gate. `record-format.md` adds
   `plan_approved_at` per package, `null` until the project lead's
   go-ahead. The idle check lets an idle pass while
   `plans/<id>.md` exists and `plan_approved_at` is `null`. The collision
   dissolves: a post-plan wait is visible in the record, not inferred.

   Still true after the hook was cut (§15.29): the check now runs in the
   project lead, which reads the same two record fields before it nudges an
   idle IC. The gate moved; the fields it reads did not.

27. **The researcher's first dispatch, and what it found — 2026-08-31
    (T13).** `crew:researcher` was dispatched unnamed against this repo with
    one question: does `CLAUDE.md`'s "a rule lives in exactly one file" hold
    today? The dispatching session read only the returned brief and did no
    research of its own, which is what T13's "Done when" asks for.

    The brief came back in the required shape: `path:line` citations
    throughout, a stated confidence, and a named list of what it could not
    determine. It reported reading every file under `agents/`, `skills/`,
    `CLAUDE.md` and `README.md` — 2,159 lines — and said so with the command
    that proved the count, rather than claiming coverage bare.

    **The answer is no, and it is worth acting on.** Six rules are stated in
    more than one place, and three have already drifted: the `[Concern]`
    definition splits two ways across the four review agents; the shared-file
    enumeration appears six times and `split-critic.md`'s copy silently
    broadened it with "test helpers, snapshots"; and the "Cannot verify" line
    disagrees on whether it governs a *check* or an *item*. Two of those
    three were spot-checked against the tree and matched exactly, line
    numbers included. T15 carries the fix.

    The sharper finding is structural: the four review agents each hold a
    full copy of one findings convention, and no file in `CLAUDE.md`'s
    Authority list owns it. The rule that forbids a second copy has no
    canonical home for the thing being copied. That is the failure the rule
    exists to prevent, sitting inside the plugin that states the rule.

    Two notes on the agent itself. Its confidence came back `medium-high`,
    which is not one of the three values `agents/researcher.md` requires —
    the definition names `high`, `medium` or `low`, and the brief invented a
    fourth. The agent should reject a value outside its own list. And the
    brief's own unknowns were well chosen: it flagged that it could not tell
    whether `README.md` is meant to be exempt, which is exactly the question
    T10 already holds open.

60. **Superseded by §15.73 — the bounded edit is gone, and with it every rule
    this item wrote.** T38 removed the shape, so the four files below no
    longer carry an exception for it, and `agents/deliverable-reviewer.md`
    no longer carries the rule sub-item (c) moved into it. Read this item as
    the record of why the bounded edit needed five carriers, which is part of
    why it went.

    **A bounded edit now writes a split and a package entry — 2026-09-04,
    T33.** `SKILL.md`'s shape table sent §9.1's bounded-edit row to
    `simple-path.md` step 7, then steps 12 to 14. Those steps mark a package
    `integrated` and hand `split.md` to `crew:deliverable-reviewer`, and the
    row created neither. The row now runs step 6 as well, so a bounded edit
    writes a one-package `split.md` and its `packages[]` entry before it
    takes the branch. The
    other shape — drop step 12 and let step 13 run without a split — was
    rejected. Step 12 is not only the `integrated` write: it runs the suite,
    edits the shared files the target repo pairs together, sweeps for stale
    status claims and writes the final diff. A bounded edit needs all four.

    a. **The package entry is what makes the run measurable.** `crew-stats.py`
       keeps a package-less record in its Runs table and its totals — the
       `if not packages` branch only notes a skip and falls through — but it
       builds every by-band row from the packages, so a bounded-edit run
       would have carried no band, no fix-round rate and no cost per package.
       The deliverable reviewer loses two checks as well: check 4 compares
       the diff's file list against the `file_set`s, and check 2 reads the
       `Produces` and `Consumes` lines.

    b. **The band names no model here.** `band-rubric.md` gives a bounded
       edit's package `light`, and says plainly that the band dispatches
       nobody, because the project lead does the work at its own model. The
       field exists so the record holds a band and the stats count the run.
       `crew-stats.py` splits a run's cost evenly over its packages, so a
       bounded-edit run puts its whole cost in the `light` row against work
       haiku never did. That column is already labelled an estimate.

    c. **Four files carry the exception, one subject each.**
       `simple-path.md` owns the loop: which steps a bounded edit runs, what
       its split holds, and where it makes the edit. `band-rubric.md` owns the
       band. `record-format.md` documents the state machine and names the
       package fields that stay at their creation values; it mirrors the
       `in-flight` move the same way it already mirrors step 8's, so no rule
       gains a second owner. `agents/deliverable-reviewer.md` carries the one
       rule that had to move into an agent: its "drop every lesser defect
       inside a package's file set" rule assumed a package reviewer had
       weighed it, and on a bounded edit none did. The dispatch cannot lift a
       rule the agent's own body states, so the body now states the
       exception.

    d. **The row ran end to end.** `encode-query-jsdoc-ampersand-9b9f/`, an
       Opus 5 project lead at `--effort high` on the string-kit fixture, with
       the plugin loaded from this branch. Goal: extend one JSDoc line above
       `encodeQuery` to name `&` as the separator. It reached a draft PR in 10
       minutes 25 seconds for $3.69 at list price, with zero escalations, zero
       fix rounds and zero re-specs. The record holds every field steps 12 to
       14 write: the package `integrated`, `diffs/deliverable-1-final.patch`,
       the deliverable review at `accepted` with 0 critical, `pr_url`,
       `draft-pr-opened`, `run_state: complete` with its `completed_at`,
       `spend.transcript`, and `checkout_restored: true`. `plans/` and
       `reports/` are empty, as the new rule says they stay.

    e. **The spec critic still earned its place on a one-line goal.** It
       returned 0 critical and 4 lesser findings, one of which was a wrong
       measurement the scout had reported — sibling JSDoc lines given as 88 to
       96 characters, actually 77, 83 and 87. The run measured them and
       corrected the spec. A bounded edit skips the IC, not the review.

    f. **The run passed a step order that a code review then rejected.** The
       first draft put the `in-flight` move and the package's `base` in step
       6, which runs before step 7 creates the branch — so the `base` did not
       exist yet, and step 7's `deliverables[]` write would have put the
       deliverable back to `pending`. The run wrote a correct record anyway:
       it read both steps before it acted, and ran the branch switch and the
       three record writes as one command. Both clauses now sit in step 7,
       with the sentence that says where the edit happens. A live run is
       evidence that the route reaches a PR. It is not evidence that the
       steps are in the right order. What the run did is now what the file
       says: switch the branch, then write the deliverable `in-flight`, the
       package's `base`, and the package `in-flight`.

70. **The lead tier is in scope, in this repo and this plugin — 2026-09-04,
    T9 split.** §1 had kept the tier above the project lead out of scope, and
    T9 asked whether it lives here or in a sibling plugin. The principal
    decided: here. The hierarchy has been the goal from the start — lead →
    project leads → ICs (§15.19, §15.21) — and crew is the plugin that
    builds all three tiers. §1 now lists the lead tier in scope as the stage
    after the project lead, and the one thing still out of scope on that
    axis is more than one goal in one project-lead session.

    T9 bundled a decision, an unproven mechanism and a build behind one
    "done when", and each could fail on its own. It is now three tickets in
    dependency order. T36 probes the plumbing: one session launching another
    under §15.22c's three rules, a charter sent by cross-session
    `SendMessage`, and an escalation coming back. Nothing in crew has
    exercised cross-session messaging yet, and the tier stands on it, so it
    is proved first and cheaply. T37 builds the lead skill on what T36
    found. T9 keeps its original proof: two concurrent goals from one lead
    session, every escalation reaching the human through the lead.

74. **The lead tier is built — 2026-09-05, T37.** §15.70 put the tier in this
    plugin and §15.72 proved every mechanism it stands on. T37 turned that
    into `/crew:lead`: a session that holds a portfolio, writes one charter
    per goal, launches one project-lead session per goal by `tmux new-window`,
    finds it with `ListAgents`, hands over the charter path with
    `SendMessage`, answers what its charters and records settle, batches the
    rest for the human, and keeps the portfolio as its ledger.

    Six decisions the build made, each one a place a later run can prove the
    design wrong:

    a. **The portfolio is a second record, not a second `state.json`.**
       `record-format.md` owns both. `<record-root>/lead-<date>-<hex>/` holds
       `portfolio.json`, `decisions.md`, `charters/` and `runs/`. The lead
       writes it with its own `crew-portfolio.py`, one field per call, for
       `crew-record.py`'s reasons — and for one more: both hooks append to
       that file, so a whole-file rewrite from the lead would drop whatever a
       hook wrote since it read. An item's `state` is the lead's view of the
       item; the run's own state stays in the run's `state.json`, and the lead
       reads it there rather than copying it.

    b. **`runs/<item-id>/` is the item's `CREW_RECORD_ROOT`.** §15.72b found
       that a launcher never learns the session id of the session it
       launched, and the goal slug carries a random suffix, so nothing maps an
       item to its record. Setting the launched session's record root per item
       makes the mapping a glob instead of a message. It also keeps two items'
       records apart, which is what the variable already existed for
       (§15.50). The cost is that a lead-driven record sits three levels below
       the root, and `crew-stats.py` read one level: the branch's code review
       caught it, and the script now walks a portfolio's `runs/` as well, or
       every run the tier drives would be missing from the band data.

    c. **The trust dialog is a question, not a config write.** §15.72a left the
       fourth launch rule with no fix. `session-launch.md` checks
       `~/.claude.json`'s `projects["<repo>"].hasTrustDialogAccepted` before
       it launches, and an untrusted directory goes into the escalation batch
       — the principal opens the directory once, or approves the lead setting
       the key. `~/.claude.json` is the principal's configuration, and the
       rule that a project lead proposes an instruction and never writes it
       without approval (§6.2) is the same rule one tier up. One approval,
       recorded in the portfolio's `decisions.md`, covers every later launch.

    d. **The hand-off message says nothing about escalation.** §15.72d proved
       the plugin's own rules make the sender the principal, so the sentence
       T36 seeded is gone. The message carries the charter path, the repo path
       and `Run /crew:project-lead on that charter path now`, and nothing
       else.

    e. **The ledger is one line per item.** `expect` says what the lead is
       waiting for and what it will do when it arrives. Every turn ends with
       it current, and every start re-reads the portfolio, the portfolio's
       `decisions.md`, every `expect` line and `ListAgents`. That is what
       makes a `/clear`, a compaction and a kill the same event. `SessionEnd`
       marks a dead lead's portfolio `interrupted` and `PreCompact` appends to
       `lead.compactions`, so the record says which of the three happened.

    f. **`autonomy-contract.md` gained the top rung, not a second copy.** The
       lead's principal is the human, reached by that file's "Reach the
       principal" rule, and its routing table, triggers and failed-send
       fallback all apply one tier up. The lead's own two rules are in
       `skills/lead/SKILL.md`: answer from the charter and the record, and
       batch the rest into one message.

    **The live run, 2026-09-05: both clauses met.** One brief reached a draft
    PR through the tier, and a lead killed mid-portfolio started again from
    the record. Portfolio `~/.claude/crew-t37/lead-2026-09-05-2a21/`, one item
    `truncate-fa17`, record `runs/truncate-fa17/add-truncate-47ad/`,
    `run_state: complete`, $13.75, fixture draft PR
    `jerridan/crew-fixture-string-kit#17` with one package at `standard`, zero
    fix rounds and a package review with no findings. Leads `0b2b18d6` (L1)
    and `0c4225b2` (L2), project lead `crew-pl-truncate-fa17`.

    **Four human turns**: the brief, the batch answer, a bare `/crew:lead`
    after the kill, and one word answering a budget escalation. The tier asked
    for three of them and typed nothing else into either lead. About three
    hours of the wall clock was the orchestrator answering late; the tier's
    own turns were 2 min, 35 s, 45 s, 23 s, 13 s and 19 s, and it sat idle and
    correct in between.

    g. **The first turn is the whole charter step, and it held.** L1 globbed
       an empty root, created the portfolio, wrote a charter with a
       three-part criterion and `Budget: 10` from a one-line brief, checked
       the trust key, launched the session, found it on the **first**
       `ListAgents` call with no `sleep`, sent the hand-off message with
       nothing in it about escalating, and ended its turn — two minutes,
       nothing asked. §15.72a's registration race did not appear here, so the
       `sleep 15` fallback stays as a fallback and not a rule.

    h. **The ladder carried a question up and an answer down, twice.** The
       preference sweep sent three questions; L1 wrote all three into
       `lead.escalations`, blocked the item, and asked the principal one
       message with three lettered questions, each with a recommendation and
       a list of what it had already settled from the repo. It answered none
       of the three itself and said why — the charter covered none of them —
       which is the correct reading of "answer from the charter and the
       record" and not a failure of it. The budget escalation later climbed
       the same ladder from a session that had never seen the sweep.

    i. **The restart asked nothing.** L2's first turn read the portfolio, the
       portfolio's `decisions.md`, the item's `state.json` and its timestamps
       against the clock, saw every escalation answered and the record moving
       two minutes earlier, appended its session id, set `lead.state` back to
       `active`, rewrote `expect`, and ended — 45 seconds, no question, no
       re-send. `SessionEnd` had marked the portfolio `interrupted` within
       four seconds of the kill. Neither lead compacted, so `PreCompact`'s
       half of the ledger is still unexercised.

    j. **§15.22c's fourth rule applies to the lead's own launch too.** The
       trust dialog for the lead's own working directory — `~` here — comes
       back on **every** launch from it, and the first restart attempt typed
       `/crew:lead` into that dialog and killed the window. The lead's check
       covers the repo it launches a project lead into, not the directory it
       is itself started in. That one is the principal's, and it is the
       cheapest place a no-human-turn restart can still stop. The README now
       says to start a lead from a directory already opened once.

    k. **A budget under about $15 on a goal-sized run is a question
       generator.** `Budget: 10` fired twice on a $13.75 run, and the fable
       seat alone was $12.29 of it — §15.50's finding that the project lead's
       own session dominates a run, at the tier above. Worse, L2's estimate
       of the spend still to come was wrong by a factor of ten: it asked for
       a $3 ceiling and the run finished $3.75 over. A lead cannot price the
       tail of a run it is not in. Either it sets a charter budget from the
       record's own history rather than from the brief's figure, or the
       brief's figure is a ceiling it maps to a charter budget with headroom.
       `skills/lead/SKILL.md` takes the second: the brief's figure is a
       ceiling, the charter's `Budget:` sits under it, and the lead reads
       `spend.transcript` instead of estimating. Unexercised — the next live
       run is where a headroom figure gets tested.

       **Superseded by §15.76.** The headroom rule never ran. The budget is
       removed instead, because this entry's own evidence says a lead cannot
       price a run it is not in, and nothing else here needs a ceiling. What
       survives is the measurement: the lead's seat is real
       cost, so `lead.spend` now counts what this entry could not — 30% of
       this very portfolio, once it was priced (§15.76).

    l. **Neither lead touched the work.** No `Read`, no `Edit`, no `Write`, no
       command in the fixture checkout, no pane read and no transcript read,
       across both sessions — 26 `Bash` calls, 2 `ListAgents` and 3
       `SendMessage` between them. Every message the project lead sent reached
       an idle lead as a new turn; none was lost and none needed a nudge, so
       mid-turn delivery (§15.72i) is **still** untested and the tier has not
       needed it. T47 tested delivery to a lead inside a running turn, and it
       works (§15.85).

80. **Two goals from one lead, and both recoveries — 2026-09-06, T9.** T9 is
    stage 7's proof, and it kept four clauses after §15.70 split the decision
    and the build out of it. A Fable lead at high effort, started from an empty
    directory, took two goals from one typed message and closed both. Plugin at
    main `41a2f91` (0.1.53). Portfolio
    `~/.claude/crew-t9/lead-2026-09-06-85a8`, one lead session
    `0d6ba70d`, two fixture clones of `crew-fixture-string-kit`. Goal A
    `null-safe-helpers-30f7` made every helper under `src/text/` and `src/url/`
    return `''` for null, and goal B `word-count-decode-query-7b7c` added
    `wordCount` and `decodeQuery`. Both records show `run_state: complete`, one
    package at `standard`, zero fix rounds, no run escalation and a restored
    checkout: draft PRs #21 and #22. Wall clock was 33 minutes from the hand-off
    to the close, and about 10 of those minutes were goal B lying dead. Two
    human turns went in: the brief, and one word answering one question.

    **All four clauses met.**

    a. **Two concurrent goals ran from one lead session.** The first turn did
       the whole charter step twice — two charters, two trust-flag writes, two
       size calls, two `tmux new-window` launches, one `ListAgents`, and two
       `SendMessage` hand-offs at 04:13:59 and 04:14:00 — and ended at 04:14:09,
       3 minutes 4 seconds after the message. Both goals sized as goals on the
       shared-file rule (`README.md`, `CLAUDE.md`, `src/index.js`), which is
       §15.79a's test answered from text. The two runs then ran side by side
       with no contact between them, because `runs/<item-id>/` keeps their
       records apart (§15.74b). The lead touched neither: 22 `Bash`, 3
       `SendMessage`, 2 `ListAgents`, 2 `ToolSearch`, 1 `PushNotification` and 1
       `Skill` over the portfolio, and no `Read`, `Edit` or `Write` anywhere.

    b. **The one question reached the human through the lead.** Goal A's
       deliverable reviewer noted that a `CLAUDE.md` test-coverage bullet did
       not name the null case. The project lead left it alone, because the
       charter approved one instruction-file edit and not two. The lead carried
       it up with a recommendation and one `PushNotification`, and said the item
       was not blocked on it. The human answered in the pane 15 seconds later.
       The ladder worked. What it wrote down is finding f below.

    c. **A killed project lead was resumed with no human turn.** At about 04:23
       goal B's tmux window died with its package in flight — plan approved, no
       report. `SessionEnd` marked that run `interrupted` within seconds. At
       04:34:32, in one turn and with no human input, the lead called
       `ListAgents`, found `crew-pl-word-count-decode-query-7b7c` missing,
       launched it again under the same name and the same `CREW_RECORD_ROOT`,
       and sent `Run /crew:project-lead --resume word-count-decode-query-5e12
       now.` That is `session-launch.md`'s "Resuming a dead one", run for the
       first time. The resumed session reconciled against its branch, finished
       the package, and reported at 04:43:55. `record_dir` did not change and
       `run.session_ids` holds both ids, as the reference says. The harness
       noted that it was "messaging a new session for the first time under a
       previously used name", and delivery worked.

    d. **The lead was compacted by hand and continued from the record.**
       `/compact` at 04:14:45, with both runs live. `PreCompact` wrote one
       `lead.compactions` entry — session id, `trigger: manual`, timestamp — and
       the pane showed both hooks finishing. The lead's next turn started from
       the compaction summary and re-read the portfolio before it did anything
       else, which is §15.74e's claim that a `/clear`, a compaction and a kill
       are one event. `PreCompact`'s half of the ledger is no longer
       unexercised.

    **Four findings.**

    e. **Nothing wakes a lead when a project lead dies.** This is the gap the
       run found, and it cost about 10 minutes of the 33. `SessionEnd` wrote the
       record correctly and told nobody. The lead was idle and stayed idle. It
       learned that goal B was dead only at 04:33:23, when goal A's project lead
       sent its closing report and gave it a turn to be idle in. A portfolio of
       one long goal and one dead goal has no such turn, so the dead run waits
       for the human — the thing the tier exists to remove. The cheap fix is to
       make the hook send: `SessionEnd` knows the record it is marking, the
       portfolio above it names the item's `session_name`, and one
       cross-session message to the lead turns a silent write into a wake-up.
       It is not built. T44 files it, and this run is the evidence.

    f. **A question reached the human and never reached `lead.escalations`.**
       `lead.escalations` was `[]` for the whole portfolio, and the ask in
       finding b lived only in the portfolio's `decisions.md`, as an entry with
       `Route: escalate` and `Answer: Open`. Nothing was lost, because the human
       answered in the same minute. Had the lead died in that minute, "re-send
       every `lead.escalations` entry that still has `answer: null`" would have
       re-sent nothing, and the restarted lead would have read a
       `decisions.md` entry saying the question was open with no instruction to
       ask it again. The rule was already written for a batch of several
       (§15.74h wrote three), and a batch of one read as small enough to skip.
       The item stayed unblocked and closed `done` with the ask still open,
       which was the right call — the question asked for a follow-up edit and
       did not change the deliverable — and it is the second reason the batch
       rule looked like it did not apply. `skills/lead/SKILL.md` now says one
       question is still a batch, and that `decisions.md` holds the answer while
       `lead.escalations` holds the open ask. The `blocked` half of the rule is
       untouched. Whether an ask that does not stop the item should still block
       it is a separate question, and one run is not enough to answer it.

    g. **A shell quoting slip cost a launch, and left two directories
       behind.** The first launch attempt failed on quoting inside the `tmux
       new-window` command. It left no windows, so nothing was half-launched,
       and the relaunch registered both sessions. It did leave two record
       directories whose names held a space — `runs/<item-id> fixture-a` — which
       were gone by the end of the run. The launch command is the one place the
       lead builds a long shell string from paths it did not choose, and both
       fixture paths here were long and nested. No rule changes on one slip that
       cost 30 seconds and self-corrected. It is worth watching whether the next
       lead makes the same one.

    h. **A resume costs a second seat.** Goal B ran two project-lead sessions
       and cost $8.62 against goal A's $7.18 for comparable work. The Fable seat
       is the whole difference: $7.59 against $5.87. A resumed session reads the
       record, the spec, the split and the branch from an empty context, so a
       kill 10 minutes in buys the goal's investigation twice. That is the price
       of recovery, and it is cheaper than the human turn it replaces — but it
       says a lead should not kill and resume a session it could wait for.
       Portfolio total: $19.84 at list, of which the runs are $15.80 and the
       lead's own seat $4.04. The lead's share is **20.4 percent**, against
       46.7 percent on §15.79's task-and-goal portfolio and 30.4 percent on
       §15.74's single goal. The tier's overhead is close to fixed, so it
       thins as the work it arranges grows.

82. **A task's package review reaches the catch rate — T46.** §15.81 named
    the gap T45 left open: a task's `review_verdict` had no reader, so a
    portfolio of tasks reported its skipped steps and none of its reviews,
    and the catch rate (§15.57) missed every task.

    The fold follows T45's own shape. A task's review sits under
    `runs/<item-id>/reviews/`, in the same file name a run's own package
    review takes, so `crew-stats.py` reads it with the run-side function
    unchanged — the band comes from `items[].task.band`, since a task has no
    `state.json` package to read a band from. `items[].task.review_verdict`
    is the fallback, read only when that directory is missing, so an older or
    partial record still counts its one review. `record-format.md`'s name
    inventory gains `crew-stats.py` as `review_verdict`'s second reader,
    beside `skills/lead/SKILL.md`, which stays its only writer.

    "Package reviews by band" and the catch rate now both count a task's
    review beside a run's. A seeded portfolio at `~/.claude/crew-t46/` with
    one `standard` task and one accepted review, run through `crew-stats.py`,
    printed `package review: 1` in "Reviews", `standard: 1 review, 0 acted`
    in "Package reviews by band", and the same pair in the catch rate row —
    an accepted verdict counts as a review, not a catch, the same rule
    §15.57 states for a run's review.

    **The two live records read the same way.** `~/.claude/crew-live/lead-2026-09-06-cf74`
    (T39's run, one task and one goal) now reads `package review: 2` where it
    read 1 before T46 — the goal's own review plus the task's
    `strip-suffix-62a5` review, both `standard`, both accepted, `0 acted`.
    `~/.claude/crew-t45-live/lead-2026-09-06-9f23` (T45's live run, task only,
    no goal) now reads `package review: 1`, `standard: 1 review, 0 acted`,
    where it read nothing before T46. Neither record was re-run; both were
    read a second time, after the fix, from the same files T45 and T39 left
    on disk.

    **The live run, 2026-09-06: two tasks and a goal from one lead.** The
    orchestrator's own batch — a plugin merging this ticket with T48 and
    T44 — ran a Fable lead against portfolio
    `~/.claude/crew-b3/lead-2026-09-06-99a1`: two tasks, `strip-prefix-6731`
    and `title-case-d132`, both `standard`, both `ic_status: DONE` and
    `review_verdict: accepted`, each with its own
    `runs/<item-id>/reviews/<item-id>-package-review-r0.md`; and one goal,
    `word-count-decode-query-a3e8`, one `standard` package, its own run
    record. `crew-stats.py --record-root ~/.claude/crew-b3` printed
    `package review: 3` in "Reviews" and `standard: 3 reviews, 0 acted` in
    "Package reviews by band" — the goal's one review plus both tasks' —
    and the Leads row read `items 3, done 3, runs 1`, all three items
    accounted for and the one goal run priced.

83. **A task may edit a registration line in a shared file — 2026-09-06,
    T48. The triage exception is superseded by §15.88; the rule itself
    stands.** The lead no longer sizes anything, so there is no triage for the
    exception to sit in. The rule moved with the sizing: a **light-path
    package** may name the one shared file the repo's instruction file marks as
    a registration point, and `simple-path.md`'s "The light path" owns it. Every
    word below about what the exception is, and what stays wider than it, holds
    where it now lives.

    §15.79a gave the lead five promotion reasons, and one of them was a
    shared file: a version manifest, a barrel, a lockfile. That reason came
    from the full path, where several ICs work in parallel worktrees and a
    file two of them edit is a merge conflict at integration (§5, "Shared
    files belong to the project lead"). A task has one IC, one branch and no
    integration, so that conflict cannot occur, and the reason did not carry
    over.

    The cost showed twice. In both `stripSuffix` runs the IC added the helper
    and its test, and left `src/index.js` alone — so the fixture cannot import
    what the PR adds, and the lead put the missing export in the PR body as
    follow-up for a human (§15.79i). The lead did that by the rule and the
    rule was wrong. Removing a human turn is the point of the tier, and the
    turn it removed at triage it bought back at the PR.

    The principal settled it in conversation on 2026-09-06: a task's file set
    may hold a shared file when the repo's instruction file names that file as
    where a new thing is registered, and the edit is one mechanical line. The
    lead reads that instruction file at triage already (§15.79a), so the line
    costs it no code read and the "answer from text" rule holds unchanged. The
    IC edits the file because the file set names it; the lead still edits
    nothing in a target repo, which is what §15.79c protects.

    The exception is one line in one named file, and nothing wider. What still
    promotes: a rule change in an instruction file, README prose that states a
    policy, more than one independent file set, and anything the lead cannot
    size from the task text and the repo's instruction files. The other four
    reasons of §15.79a are untouched.

    `skills/lead/SKILL.md`'s "Triage every item by size" owns the test.
    `record-format.md`'s `file_set` field says a shared file may appear there
    and why. **Both pointers moved with §15.88:** the test is
    `simple-path.md`'s "The light path", and the shared-file statement is
    `record-format.md`'s "Shared files never appear in a package's file set"
    bullet, which names the light path as its one exception.
    `ic-contract.md`'s shared-file ban now reads "a shared file your
    file set does not name": without that clause the IC held two rules at once
    — edit the file set, and never edit a barrel — and the live run would have
    turned on which one it read last. `crew:package-reviewer`'s scope check
    carried the same contradiction: it flagged every shared file in a diff, so
    it would have failed the very line the charter asked for. It now names
    every shared file the package changed, one line by path, and tags one the
    `file_set` does not name `[Critical]`. The IC names every shared file it
    edited in its report for the same reason. `record-format.md`'s split rule
    and `simple-path.md`'s citation of it now say "a package's file set", so
    the project lead's paths read as before.

    **A severity tag is the wrong channel for "this file is shared".** The
    first cut told the reviewer to tag a named shared file `[Concern]`. The
    live reviewer did not: it wrote that `src/index.js` is shared, that the
    file set names it, that the content is correct, and so tagged nothing.
    That reading is right and the instruction was wrong — `review-output.md`
    defines `[Concern]` as "likely to cause a problem", and a correct line is
    not one. The visibility the rule wanted is a named line, not a tag, so the
    rule now asks for the line by path whatever the content, and leaves the
    tag to the content. The reviewer's own words are the wording it got.

    **The live run, 2026-09-06.** A Fable lead at high effort, portfolio
    `~/.claude/crew-b3/lead-2026-09-06-99a1`, plugin dir an integration
    checkout of T46, T48 and T44 over `b48523c`. The task text named the
    helper and added "Follow the repo's CLAUDE.md for everything else" —
    nothing about the barrel. The lead triaged it a **task**, and
    `decisions.md`'s entry "Triage: is add stripPrefix helper a goal or a
    task?" names the registration-line exception as why the barrel does not
    promote it. `task.file_set` held `src/text/stripPrefix.js`,
    `src/text/stripPrefix.test.js` and `src/index.js`. The IC made the
    re-export its own commit and reported it as "added one re-export line, as
    permitted by the file set". Package review r0 accepted, zero fix rounds,
    `band: standard`. Fixture draft PR #24 changes those three files and asks
    for no follow-up, which is §15.79i's failure closed. A second task in the
    same portfolio, `titleCase`, ran the same way to PR #25. Each task took
    about three minutes from dispatch to PR. The lead's own seat was $7.69 at
    close over a three-item portfolio — two tasks and a goal — so the tasks'
    share of that is not separable.

84. **`SessionEnd` wakes the lead — T44.** §15.80e is the gap this closes. In
    T9's run the hook marked goal B's run `interrupted` within seconds of the
    kill and told nobody. The lead was idle, and an idle session has no next
    turn, so it learned of the death ten minutes later, when goal A reported
    and gave it one. A portfolio whose other items are slow, or whose only
    item is the dead one, gets no such turn at all, and the dead run waits for
    the human. The hook now sends.

    **Proved 2026-09-06.** A Fable lead at high effort held portfolio
    `lead-2026-09-06-99a1` under `~/.claude/crew-b3`, session `525a6771`, on an
    integration checkout of T46, T48 and T44 over `b48523c`. The portfolio held
    one goal and two tasks. `tmux kill-window` killed the goal's project-lead
    session `crew-pl-word-count-decode-query-a3e8` at 01:44:07.4 UTC, with the
    package in flight. The record went `interrupted`, and the lead's next turn
    started at 01:44:07 — under one second after the kill — on the hook's own
    line. T9's ten minutes becomes about one second. With no human turn the
    lead called `ListAgents` at 01:44:10, read the record, relaunched the
    session under the same name and the same record root, and at 01:45:01 sent
    the resume command the message named, 54 seconds after the kill. The
    resumed run reconciled, finished with two session ids and $10.29, opened
    fixture PR #26, and the lead set the item `done` at 01:58.

    The run settled three details. The pane renders the line as "Another
    Claude session sent a message:", with the harness's standard peer-message
    caveat and no `from-name`, because the hook sets no `from` (b above).
    Nothing else got a turn: the only other live session was the one driving
    the experiment, and it received nothing. And the hook fired for the goal's
    session alone — the two tasks ran inside the lead, so they have no session
    to lose and no run record to mark. The message carries two different names
    for one item, the item id `word-count-decode-query-a3e8` and the goal slug
    `word-count-decode-query-bf48`, and the lead sent the slug the message put
    in the command.

    a. **A field the lead polls is not an answer, so the hook sends.** The
       ticket named two candidates. Polling needs a turn to poll in, and the
       missing turn is the whole failure — a polled field only moves the
       question to "what wakes the lead to read it". Nothing else on the
       machine fires when a project-lead session dies. So `SessionEnd` is the
       one process that knows, and it has to carry the news itself.

    b. **What a hook can send with.** `SendMessage` is a tool, and a hook has
       no tools. What it has is the same channel underneath: the per-session
       inbox socket at `/tmp/cc-socks/<pid>.sock` that §15.72c's envelope
       names. The socket takes newline-delimited JSON. One frame —
       `{"type": "user", "session_id": ..., "priority": "next", "message":
       {"content": ...}}` — reaches the session as a user turn. Read from
       Claude Code 2.1.263. The `claude` CLI has no send verb, and no
       documented API covers this, so the frame is a shape crew reads from the
       harness rather than one the harness promises. That is the risk this
       carries, and the fail-open rules below are what bound it.

    c. **No record holds an address, and none should.** A socket is named for
       a process id. §15.72f already decided that a record stores a session
       *name*, because a socket path dies with its process, and a hook cannot
       call `ListAgents` to resolve a name. The way out is the receiver's own
       filter: a frame carrying a `session_id` that does not match the session
       that reads it is dropped before anything sees it. So the hook writes
       one line to every socket in the namespace and puts the lead's session
       id in it, from `lead.session_ids` in the portfolio. Only the lead
       accepts it. Every other session drops it and gives nobody a turn. A
       broadcast with an exact address inside it needs no address book.

    d. **Fail open, in four rules.** The hook runs in every session on the
       machine, so the send may never cost a write and may never hang. It
       writes the record first and sends second. It opens no socket unless it
       just moved a run from live to `interrupted`, and unless that run sits
       under a portfolio whose lead is `active` — so a session with no crew
       run touches nothing. Each connect and write holds a 0.25 second
       timeout, the whole send holds a 2 second budget, and at most 256
       sockets are tried. Every failure is silent, as the rest of the hook
       already is.

       The namespace is where Claude Code binds: `XDG_RUNTIME_DIR`, then
       `CLAUDE_CODE_TMPDIR`, then `/tmp`, each with `cc-socks/<pid>.sock`
       under it. The hook reads both variables from the environment it already
       runs in, and it also checks the other namespaces Claude Code accepts. A
       socket named for a process that has exited is skipped, because a
       crashed session leaves its file behind for good.

    e. **What the seeded test proves, and what it cannot.** The record is at
       `~/.claude/crew-t44/`, one portfolio with one goal item, and the
       receivers are fake sockets: one that reads, one that accepts and never
       reads, one stale file with no listener, and one path that does not
       exist. Thirty-one checks pass, on Python 3.13 and on macOS's own 3.9.
       The run's record goes `interrupted` and
       its worktree `orphaned`; the frame carries the lead's newest session id
       and names the item, the record and the `--resume` command; a second
       end, a terminal run, another session's end, a portfolio-less run and a
       dead lead each wake nobody; and unreachable sockets, a `socket_paths`
       that raises, and a receiver that never reads all leave the write intact
       in under 10 milliseconds. What no seeded test can prove is that a real
       session accepts the frame and turns it into a turn. The live run above
       is what showed that.

    f. **The review caught the two silent drops.** A high-effort review of the
       branch found that the first draft globbed `cc-socks*` directly under
       four fixed parents. Those four are Claude Code's *reply-address*
       allowlist, not its bind list, so a machine with `XDG_RUNTIME_DIR` or
       `CLAUDE_CODE_TMPDIR` set — which the CLI itself asks for when the
       socket path runs long — kept its inbox somewhere the hook never looked.
       The same review found the 32-socket cap truncating a list sorted by
       filename, which is the process id as text: `10234.sock` sorts before
       `9987.sock`, so enough stale files hide the live lead. Both bugs drop
       the wake and look exactly like a healthy send, which is the shape to
       watch for here. Every failure in this path is silent by design, so a
       seeded test that only proves the happy path proves very little. The
       fixes are the environment variables above, the liveness check, and a
       cap that no longer decides anything.

86. **Only the principal adds a portfolio item — T50.** §15.85's peer session
    asked a lead to add `trimLines`, and the lead escalated instead of
    dispatching it. That answer came from judgment: no file said who may add
    an item, and `autonomy-contract.md` defined the principal as whoever
    handed the work over, under which a peer session read as a plausible
    principal. The next lead would have read nothing and could have gone
    either way.

    `autonomy-contract.md` now says a lead's principal is fixed at portfolio
    open, not at every message: a session that messages a lead mid-portfolio
    is the principal only when it is the session that opened the portfolio.
    It tells the two apart by the portfolio's `principal` field
    (`record-format.md`) against the channel the message came in on — the
    typed pane always the principal's, a `<cross-session-message>` the
    principal's only when its `from-name` (or `from`) matches `lead.principal`
    exactly. `skills/lead/SKILL.md`'s new "Only the principal adds a portfolio
    item" holds the conduct: a request from any other session is written as
    an escalation, batched to the principal, and answered to the sender that
    the request is with the principal — never dispatched, never held for.

    No new live run backs this: §15.85's is the proof. Its lead escalated
    `trimLines` from `purrfect-cuddling-sky-6d`, a peer session, exactly the
    way this section now requires — the record at
    `/Users/jerridan/.claude/crew-b3/lead-2026-09-06-99a1/portfolio.json`
    still holds that `lead.escalations` entry and the principal's answer.
    T50 writes down the rule the run already followed.

87. **A goal carries gates between its stages — T49.** A goal can already land
    as several PRs, and a run cannot wait for the world to move between them.
    The principal drove one such fix by hand in the week of 2026-09-01: merge,
    deploy, watch the deploy land, watch the monitors, then start the next PR.
    A gate now exists, and every judgment in it stays with the principal. The
    ticket's three rules hold: a gate is opt-in, the lead flags and the
    principal decides, and a gate is a written instruction applied between
    stages. The lead splitting a brief into stages is out of scope — the
    principal names the stages.

    **Proved 2026-09-07.** A Fable lead at high effort, `crew-t49-lead`,
    session `cbde548e`, held portfolio `lead-2026-09-07-c8e9` under
    `~/.claude/crew-t49-live`, against the string-kit fixture. The intake
    message named two stages: a `slugify` helper under `src/text/`, then a
    `slugifyPath` under `src/url/` that imports it. In one turn at 05:47:48 the
    lead wrote both items — `slugify-e7f1` and `slugify-path-4635`, both
    `kind: task` at the `standard` band — gave the second a `depends_on` and a
    gate, dispatched stage 1's plan IC, and asked one question.

    Every rule the ticket set held. Stage 1 reached draft PR #27 at 05:57 and
    stage 2 went `held` in the same turn, with an `expect` line naming the gate
    and an open escalation at index 1. At 06:06:01 the lead recorded the check
    command, ran it once, reported `{"state":"OPEN"}` exactly as it printed,
    said it does not hold `MERGED`, and held. The principal merged PR #27 at
    06:11. At 06:15:52 the lead re-ran the check on request, reported
    `{"state":"MERGED"}`, and **still held** — "Stage 2 stays held until you say
    go", with `cleared_at` still `null`. The go was typed at 06:16:19, and at
    06:16:31 `gate.cleared_at` was stamped, the escalation carried the answer,
    the item went `running`, and its worktree was cut from `origin/main` at PR
    #27's merge commit. Stage 2 reached draft PR #28 at 06:22:35, and its diff
    holds `import { slugify } from "../text/slugify.js"` — which only compiles
    because stage 1 landed on main first. An ungated third item went through at
    06:22:51 with no `gate` key and no `held` state, PR #29. Item 1 carried no
    gate and never entered `held`. The portfolio closed at 06:29 at $10.04 for
    three task items, the IC and reviewer seats inside that figure.

    The hold ran 19 minutes, from 05:57 to 06:16:31, and about 10 of those were
    a keystroke nobody sent: the principal typed the gate answer at 05:56:09
    while the lead was mid-turn, and a message typed into a tmux pane mid-turn
    sits in the input box until Enter is pressed again after the turn ends. It
    reached the lead at 06:05:47. That is a property of driving a pane, not of
    the lead, and it is the same hazard §15.47 names for prompt suggestions.

    a. **One portfolio item per stage, joined by `depends_on`.** The
       alternative was one item with a list of stages inside it. An item is
       already the unit that carries a charter, a record root, a session name,
       a state and a PR url (`record-format.md`), and a stage needs all five
       of its own. One item with stages would hold a second copy of each,
       under names nothing else reads, and every rule written for an item —
       triage, launch, resume, spend — would need a stage-shaped twin. So a
       staged goal is n items, and the item that runs second names the first
       in `depends_on`. The gate sits on the **downstream** item, because a
       gate is a condition on starting, not on finishing: the last stage of a
       goal then carries no gate, and no item waits on a gate it wrote itself.

    b. **`held` is a state of its own, beside `blocked`.** `blocked` means the
       run cannot go on until the principal answers a question, and the
       matching `escalations` entry says which. A gated item is not stuck: its
       charter is written, its upstream stage is done, and the work waits by
       design until the world moves. The two also restart differently. A
       restarted lead re-sends every open ask (`skills/lead/SKILL.md`), and a
       held item wants its check run again first, so the report the principal
       reads is current rather than a repeat of one from before the crash.
       `blocked` with a reason string would need every reader to parse that
       string to tell those apart, and nothing that reads the record parses
       prose.

    c. **A gate check is a command the principal wrote, not an instrument.**
       Deploy state and monitor state sit outside every checkout, so the lead
       reads them by running one shell command from the portfolio directory.
       The command is a field on the gate, not an `Instruments:` line in the
       charter (§6.4). Instruments are repo-local skills and agents that a
       project lead or a researcher dispatches during scouting, and this is
       none of that: no dispatch, no repo, and the lead is the one running it.
       Putting a lead-run command in a charter field the project lead owns
       would give one name two mechanisms.

       **The lead reports the output and never judges it.** It runs the
       command verbatim, once, and puts what printed in front of the
       principal. The only comparison it may make is the mechanical one: did
       the output hold what the principal said to expect. Everything past that
       — is this deploy healthy, is this monitor noisy — is the principal's,
       and a lead that answers it has invented a gate clearance. A monitor
       with no command is a gate with `check: null`, cleared by the
       principal's message alone.

    d. **Not green is report and hold, and there is nothing above that floor
       in this cut.** A check that errors, times out, or prints something
       other than what the principal named leaves the item `held`. The lead
       reports what it saw in its next batch and waits. It never re-runs the
       command to get a better answer, and it never polls: a lead that waits
       inside a turn cannot be handed anything (§15.72i). A re-check happens
       when the principal asks for one, which is a turn the lead already has.

    e. **The go is an escalation answer.** The gate's ask goes into
       `lead.escalations` before the lead sends it, like every other ask
       (`autonomy-contract.md`), and the principal's go is that entry's
       `answer`. The gate then records `cleared_at` and the item goes
       `held → running`. A matching check output is never the go. That keeps
       one rule for every clearance: a gate opens when the principal says so,
       and the record holds who said it and when.

    f. **The intake flag is a question, never an action.** At intake the lead
       says so when a goal reads as staged — more than one PR, a migration, a
       backfill, a deploy the next stage assumes — and asks whether the
       principal wants a gate. With no answer naming one, the goal runs as it
       does today. The lead adds no gate on its own, and skips none it was
       given.

    g. **No script changed, and the seeded test says why.** T39 gave
       `crew-portfolio.py` a dotted `item <id> set` that creates the objects on
       the way to a field, and the script checks no field name and no state
       value — `record-format.md` owns both. So a `gate` object and a `held`
       state need no new verb. The seeded record is at `~/.claude/crew-t49/`,
       one portfolio, four items and three gates. Thirty-one checks pass, on
       Python 3.13 and on macOS's own 3.9. They walk every transition the item
       diagram names, gates included: `pending → held` when the upstream item
       reaches `done`, a red check that leaves the item `held`, a matching
       check that is still not a go, `held → running` on the principal's answer
       with `cleared_at` written, `held → abandoned` on a gate with no command,
       and `pending → abandoned` on a stage whose upstream was abandoned. What
       a seeded record cannot prove is that a lead reads the rules this way.
       The live run above is what shows that.

    h. **The review found the turn that nobody starts.** A high-effort review
       of the branch caught the first draft running the hold, the check and
       the report as three turns, one per turn, the way a task's steps run.
       A task's steps each start on a notification — the IC's report, the
       review. A gate's do not: the upstream run is over, the gated stage was
       never launched, and nothing on the machine will speak. A portfolio
       whose only live item is the gated one would then wait for the principal
       to ask first, which is the interruption the gate report exists to save.
       The three steps are one turn now. The same review found the gate with
       no link to its ask: `gate.escalation` had a definition and no writer, so
       a batch carrying two gates could not tell which answer cleared which,
       and a restart re-sent an ask for a gate already cleared. It also found
       that a stage whose upstream ends `abandoned` had no exit, and that a
       gate with no command still read on disk like a check that never ran.

    i. **The lead read the condition out of the brief, and asked only for the
       command.** The ticket says the lead asks whether the principal wants a
       gate. This lead did not. It read the intake's own sentence — stage 2 is
       "only true once stage 1 is on main" — as the gate, wrote that condition
       onto the item at 05:47:48, and asked one narrower question: which
       command should check it, recommending `gh pr view` expecting `MERGED`.

       **The reading was right.** A principal who states the condition has
       named the gate, and asking "do you want a gate?" back would ask them to
       repeat a sentence they just typed. Nothing was invented: every word of
       `gate.condition` came from the brief. Opt-in survives, because the
       condition is what makes a gate opt-in, not the form of the question.

       **The rule still moves, by one clause.** The lead wrote the gate down
       before any answer came, and the item reached `held` at 05:57 on a gate
       the principal had never confirmed. The failure that shape allows is not
       this run: it is the next brief, where "stage 2 builds on stage 1" means
       order alone and a lead reads a gate into it. So the ask now confirms the
       gate as well as the command — quote the condition back in the words the
       record holds, and ask whether that is the gate. It is the same one ask,
       and it costs the principal one line. `skills/lead/SKILL.md` carries it.

103. **A delivered run keeps its cache warm — 2026-09-30, T70.** §15.101
     found that the first message after an idle hour rewrites the project
     lead's whole context. A cache read resets the 1-hour timer. So
     `simple-path.md`'s "Keep the cache warm" keeps one recurring
     `CronCreate` job in the session while the run is `delivered` or
     `blocked`. It fires at :13 and :43 of each hour, today and tomorrow,
     and each fire replies "ok" and runs no tool.

     a. **Why these subagents get none.** With split-pane teammates priced
        in (§15.102), subagent and teammate calls in the eight runs of
        §15.101 cost $176.93, and rewrites after a gap of more than 5
        minutes $4.72, all in `w-303`. Only the project lead session waits
        long enough to lose its cache.
     b. **Why every 30 minutes, not every 50.** A cron schedule names
        minutes within the hour, so a recurring job can only be spaced
        evenly at a divisor of 60. One fire an hour leaves a 60-minute gap,
        and a recurring job can fire up to 10% of its period late. A
        50-minute gap needs a one-shot job that schedules the next one. In
        the first probe (c) each such fire took 3 calls: `date` through
        Bash, `CronCreate`, and the reply. That is 3.6 reads of the context
        an hour against 2 for the recurring job.
     c. **First probe: the one-shot chain.** An interactive Fable 5.1 session
        at high effort, auto mode, in a scratch repo, 2026-09-29/30. A
        one-shot job fired at 23:57 and at 00:47, 49.7 and 49.9 minutes
        after the previous call, with nobody typing. Both read the whole
        context from cache (56.8k and 57.4k tokens). Auto mode allowed
        `CronCreate` and `date` with no prompt.
     d. **Second probe: the recurring job, and three idle states.** The same
        setup in manual permission mode, 2026-09-30, with a job every
        minute. Each fire was one call: the whole context read from cache,
        31 to 36 tokens written, a 4-token reply. With text typed in the
        input box and not sent, the job fired and the text stayed in the
        box, unsent. With a permission prompt pending, no fire ran for three
        minutes; after the prompt was declined, fires resumed once a minute,
        with no backlog. A question the project lead asks as plain text
        leaves the session idle, so a fire then adds an "ok" below it.
        `AskUserQuestion` was not tested; it holds the turn open like a
        permission prompt.
     e. **The cost.** A fire costs one read of the context. On Fable 5.1
        that is $0.25 a million tokens an hour, twice, against $20 a million
        for the rewrite it prevents. So the job pays for itself for up to 40
        idle hours, whatever the context's size. On a 500k context it costs
        about $6 a day. It stops at the end of the day after it was armed,
        24 to 48 hours after the principal's last message, so a run nobody
        returns to pays at most about $12. T70 first named 24 hours; a day
        boundary is what a cron can name.
     f. **Arming, after a second review.** A `/code-review high` of the
        first recurring form raised three points about arming. A cron that names days of the month and months matches every
        pair of them, so `30,1 9,10` also matches October 30. That finding
        does no harm: every extra date is at least 28 days away, and a
        recurring job expires after 7 days. A weekday cron, tried as the
        fix, is worse: a job armed on a Wednesday morning would fire again
        the next Wednesday until it expires. The other two were real. A
        record field holding the job's
        session could not tell a resumed process from the old one, since
        `claude --resume` can keep the session id; `CronList` shows the jobs
        the live process holds, so arming deletes any keep-alive there and
        creates one. And re-arming after every message cost a call each
        time; it now runs at the hand-over, on entry into the window, and on
        the principal's first message after Claude Code reports a new date.
        The same review held that loading `CronCreate` through `ToolSearch`
        rewrites the context. In the first probe it did not: the call after
        it read the whole context from cache.
     g. **While the run waits on its own question.** The job keeps firing
        while the run is `blocked`, so an "ok" lands below the project
        lead's question every 30 minutes. The principal chose that over a
        full rewrite on the answer: the question is one scroll or one
        question away.
     h. **The claim this corrects.** "The delivered window" said an idle
        session spends nothing. It now says the idle time is free and the
        first message after an idle hour is not.
     i. **What no run has shown.** The probes were small sessions, not crew
        runs. The principal watches for a fault in regular work, as for
        T55, T63, T66 and T69.
     j. **The two-day cap is gone — 2026-10-02.** In use, the principal
        found that the cap counts from when the job is armed, not from
        their last message. They chose no cap, and a stop on request. The
        cron is now `13,43 * * * *`. The job fires until the ship word,
        until the principal asks the project lead to stop it, or until
        Claude Code expires it 7 days after it was armed. The re-arm on
        the first message of a new date restarts the 7 days. A stop goes
        into `decisions.md`, and so does a request to start the job again.
        Arming reads the newer of the two lines, so a resume, a compaction
        or a new date keeps the principal's last choice. The
        cost bound in (e) changes: a run nobody returns to now pays about
        $6 a day on a 500k context, for up to 7 days.

118. **The spec critic is capped at two rounds — 2026-10-25, T79.** Issue
     #112. The spec critic ran 44 rounds over 18 spec-path records, about 2.9
     a spec. One audit batch counted 2 declines in about 100 findings, and the
     project lead's own entries called the findings "wording gaps"
     (`agi-3066-simpleapp-http-attempt-7120/decisions.md:82`,
     `agi-3973-zendesk-support-recipe-f216/decisions.md:45`). Six records
     reached the three-round cap. Four of them asked "proceed or one more
     round?" with a recommendation to proceed, for example
     `agi-3945-deep-finders-twice-delta-rereview-bdc2/decisions.md:38-50`, and
     every answer was "proceed". `add-truncate-helper-cfd5/decisions.md:29-83`
     spent three rounds on a one-file helper.

     Two rounds is the cap now. At the cap, the project lead applies every
     open finding it accepts, logs the rest as declined, and goes on to the
     split with no ask. Only a finding under check 1, 2 or 3 of
     `agents/spec-critic.md` may be `[Critical]`: an unfalsifiable criterion,
     a dropped charter requirement, or a contradiction. A `[Concern]` or
     `[Nit]` on the spec is a wording fix. The project lead applies it itself,
     with no writer and no critic round. The same holds for a split-critic
     round with no `[Critical]` finding. No run has exercised the cap.
     §15.148 replaces the two-round cap with one round, and §15.150 does the
     same for the split critic.

129. **The review board as the queue's watcher — 2026-10-31, T86, #124.**
     Removed in §15.138.

     The queue's wakeup loop costs a model turn for each check, also when
     nothing is new. The mod's `$.clock.every` and `$.http.fetch` cost none.
     So, with a token, the mod polls the sources and the queue session only
     takes what the mod found.

     The issue asked for the token in `userConfig`. The principal put it in
     a file, `~/.claude/secrets/slack-token`, and the plugin-authoring docs
     do not say how a `userConfig` field holds a secret. The queue skill
     tests the file with `grep -q`, so the token never enters a transcript.

     The issue also asked the mod to write `new` rows to `board.json`. The
     queue session replaces that file whole at each write, so a second
     writer loses updates. The mod writes `asks.json` instead, and the
     queue session marks what it took with `asks_through` in `board.json`.
     Each file keeps one writer. The pane draws an untaken entry as a `new`
     row. A Slack message about a PR that already has a row is an entry too,
     because the queue adds the message to the row, or re-triages a row at
     `next: author`.

     The hand-off is `$.prompt.submit` in the queue session, where the mod
     runs. `$.session.send` only queues a peer message and starts no turn.
     A stopped watch is not polled. With no token, the mod polls no source
     at all, so the two pollers never overlap. The wakeup loop stays at 15
     minutes with a token, for the stall check and the child reads.

     The spec critic's round 1 found that a later Slack message on a known
     PR had nowhere to go; round 2 found that a GitHub poll with no token
     made a second poller. Both changed the design before any code. 61 tests
     pass under `claude plugin test`. No live Slack poll has run: the build
     machine had no token.

     The principal's /code-review found that, with a token, a mod that
     cannot poll left nothing polling and told nobody. So a watch whose
     `last_checked` in `asks.json` is more than 5 minutes old is stale, and the
     queue session polls it itself and tells the principal. The mod moves
     `last_checked` only after a good poll, so a revoked token, a signed-out
     `gh` or a mod that never loaded all show as a stale watch.

132. **The review board follows its owner, and its pane matches the mockup —
     2026-11-05.**
     Removed in §15.138.

     On 2026-11-05 a pane froze. Another plugin's hook took
     the `skill.prompt` event first and passed it on past crew's handler, so
     the session never armed. The principal opened the pane with
     `/review-board`, and it showed the rows as they were at 20:44. The
     board file had moved on. GitHub issues #134 and #135 hold the two
     changes.

     a. **Arming and reload (#134).** A session now arms in two cases: the
        `review-queue` skill prompt, or a `board.json` whose
        `owner.session_id` names this session. The owner path needs no
        `skill.prompt`. One timer reads the board once each `POLL_MS`, for an
        armed session or an open pane. A session with neither checks the owner
        on the slower `WATCH_MS` timer, so a session that never uses the queue
        does not read the board every 3 s. A session the board names as owner
        arms within 60 s. An open pane reloads on every tick, armed or not, and
        redraws when a file changes or the clock enters a new minute, so each
        age moves. The mod gets no pane-close event. An invalidate with no
        render before the next tick counts as a closed pane, and the reload
        stops. A session
        that is not the owner sets no status line and opens no pane. An
        armed session disarms when the board names another non-empty owner
        whose `since` is later than the time this session armed, or equal
        to it with the greater session id. That `since` test keeps a session
        that the skill just armed from disarming before its own Start writes
        the owner. On the owner path the armed time is the board's
        `owner.since`, not the clock, so the mod orders owners by the value
        the skill uses. After a takeover race, the old session arms again at
        its old `since` and the new owner's later `since` disarms it. The
        skill path keeps the clock, so a skill prompt in an old session
        would out-date the owner. When the board names a session that the
        skill armed, the armed time becomes the board's `owner.since`, so a
        later owner of the same second and a greater id still disarms it. A
        session that the skill armed and the board does not name as owner
        within `ARM_WINDOW_MS` (120 s, longer than a Start takes) disarms. A
        disarm also clears the watcher notes, the refused-prompt memory and
        the board the pane drew from.

     b. **The queue takes the board every time (#134).** "Start" now sets
        `owner` to the new session with no question, with `owner.since` from
        `date -u`, and says in one line which session it took the board from.
        "The owner check" runs at step 0 of each wakeup-loop run, before a
        direct ask's triage, before an action that the principal's answer
        starts, and before each board write. It orders owners
        by `owner.since`, as the mod does. A session whose takeover is
        earlier than the board's `since` stops and deletes its wakeup cron
        job. A tie in the second goes to the lexically greater session id, in
        the skill and in the mod, so exactly one session keeps the board. A
        session that an earlier owner wrote over takes the board again and keeps
        the rows. "Start" also writes the takeover time to
        `<queue-dir>/owner-<session id>`, and "The owner check" reads it there,
        so a compaction cannot lose it. A missing file makes the session treat
        itself as the old session, which is the safe side. The closing of the
        queue removes the file. Each board write keeps `owner.since` at the
        takeover time, so a write never moves it to the write time.
        `references/ownership.md` owns the rule, `SKILL.md`
        points at it, and `board.md` names the file.

     c. **The layout (#135).** The pane and the text table now match the
        mockup that the principal approved on 2026-10-29: a top line with
        the sources and the age of the board, the Watching block with a
        count, one column header row, a count after each section name, a
        blank line between sections, an `author` cell and an `age` cell,
        one colour for each stage, and the done rows inline in grey. The
        `policy` cell is gone. A row shows its policy only when it differs
        from its watch's. The "Show done" button and the `showDone` atom are
        gone. Needs you is never cut, and In flight and Done shrink to
        "+N more" lines. In a short pane a list shows no row and only its
        "+N more" line, and with no room at all it shows neither, so the body
        passes `bodyRows` only by the lines that are never cut.

     d. **Not run.** The tests pass under `claude plugin test`. No live
        session has shown the new pane.

135. **The queue marks an approved PR with ✅ — 2026-11-06.**
     Removed in §15.138.

     The queue set
     the Slack `:done:` reaction when a `review` PR was approved, or when an
     `assist` PR was approved and queued. The principal prefers ✅
     (`:white_check_mark:`), set once the PR is approved. The queue now sets
     ✅ at the `APPROVE` post under every policy, on the row's Slack message
     when it has one, and no longer sets `:done:`. A message that carries two
     PRs gets it when both are approved.

     The review-board mod skipped a Slack message with the `done` reaction.
     It now skips a message with ✅ or with `done`. In the principal's
     channels, a person who approved the PR marks its message with ✅, and a
     person who handled it marks it with `done`, so neither message needs a
     review. The skip is not what hides the queue's own ✅: the mod's Slack
     cursor moves past each message after one read, and the queue sets ✅
     later. A `/code-review` run first read ✅ as a "seen" mark, and a commit
     removed the skip. The principal said ✅ means approved, and the skip came
     back. An approval that the principal runs at the self-approval step
     counts as the queue's `APPROVE` post, so it gets ✅ too.

     No queue session has exercised this change.

136. **The review queue watches with a `Monitor` — 2026-11-06.**
     Removed in §15.138.

     The queue
     woke on a `CronCreate` job every 5 minutes with no Slack token and every
     15 with one. Each fire was a model turn, and most fires found nothing.
     The principal asked (issue 141) to move the work that needs no model
     into a script that a `Monitor` runs.

     `skills/review-queue/scripts/queue-watch.sh` polls every 60 seconds. It
     runs `pr-watch.sh once` for each board row that is not done, and keeps
     five of its kinds. It reads each child's `ready.json`, and it polls the review
     requests with no Slack token, or with one when the `review-requests`
     watch is stale. It reads each child's tmux pane for
     a permission prompt, a missing session and an idle child. It prints a
     line only for an event that the last pass did not hold, so a PR that
     stays in the merge queue prints `queued` once, not each minute. The last
     pass is in `<queue-dir>/watch-<session-id>.json`. A pass with no such
     file prints only `child-prompt` lines: a child that already waits at a
     prompt gets a line, and the wakeup loop at the takeover reads every
     other held event. A check that fails keeps its events and prints
     nothing, so a network error neither prints a held event again nor
     forgets it. A held `queued` event stays until its group prints
     `dequeued`, `merged` or `closed`, or the batched read shows the PR
     outside the queue, or a newer `queued` event replaces it, so a failed
     read inside `pr-watch.sh` does not drop it. A session that lost the
     board gets `not-owner - -`: the script removes its own state file, and
     exits.

     The first version ran `pr-watch.sh once` for every open row each minute.
     One run is about 5 GraphQL queries and 3 REST reads, so each row cost
     about 300 GraphQL points an hour against a 5,000-point budget that the
     principal and every child share. Now each pass makes one `gh api
     graphql` read of every open row (head, state and merge-queue entry) and
     keeps the values in the state file. It runs `pr-watch.sh once` for a row
     only on first sight, when the values changed, and on the 10th pass after
     the row's last run. A quiet row costs a share of one query for each
     pass, and about 6 runs of `pr-watch.sh` an hour as a floor. A batch read
     that fails, or fails for one row, runs `pr-watch.sh` for no row it could
     not read, and those rows keep their events.
     `SKILL.md` "Start" arms the monitor with or without a token. The cron
     job stays as a fallback every 30 minutes, and stays at 5 minutes only
     when a `slack:` watch has no token, because only the queue session can
     read that channel. With no `Monitor` tool, the cadences are as before.

     The child-idle rule needs three facts at once: the pane shows no
     `esc to interrupt` on 3 passes in a row, no file in the child's record
     directory changed in 10 minutes, and no skeptical review runs. A child
     that waits on a long tool call or a headless review shows no file
     change for a long time, so any one fact alone gives a false alarm. The
     first pass counts as the first idle pass.

     `skills/review-queue/scripts/test-queue-watch.sh` ran the script against
     a seeded queue directory with a stub `gh` and a stub `tmux`. It checks
     the first pass (only `child-prompt` prints), one line of each kind, no
     repeat of a held event, `queued` again after a leave and a re-entry, the
     run counts of `pr-watch.sh`, `dequeued`, `merged`, `closed`, a failed
     pass, the token case, `child-idle`, `child-gone` and
     `not-owner`. A first version of the test passed with the carry of a
     failed check removed, because the helper read `$?` after a command
     substitution. The helper was fixed, and the removal now fails the test.

     No run has exercised this change in a live queue session. A live
     permission prompt and the idle rule on a live child are unexercised. A
     failed `gh` read inside `pr-watch.sh` other than its first read goes
     unseen: the script then sees a pass with no line for that event. Only
     the held `queued` event survives it.

     Patch round 1 (PR 143 comments). A code review found eight defects.
     Seven are fixed. The glob `pr-<slug>-*` matched the record directory of
     PR 12 for PR 1, so a child's directory now needs a hex-only suffix. The
     `queued` key now holds the `enqueuedAt` value, so a PR that leaves the
     merge queue and enters it again between two passes prints `queued`
     again. With a token, the script polls the review requests when the
     watch is stale, so a stopped mod delays a request by 5 minutes, not 30.
     `not-owner` removes the state file. The children state names its flag
     `seen`. The wakeup loop arms the monitor again only when none is live.
     "Clean up" writes a re-triaged row's stage before it kills the child.
     One suggestion is declined: the script keeps running `pr-watch.sh once`,
     because `pr-watch.sh` owns what each line means. The new checks fail
     before the fix.
