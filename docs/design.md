# crew — design

**A project lead that takes one goal to PRs ready for review without the human
in the loop, and picks the cheapest model that can do each piece.**

Status: design. Date: 2026-08-24, amended 2026-08-27 and 2026-08-29.

This document says what to build and why. It is the first stage of the
"Personal Agent Org" PRD (`~/.claude/plans/recently-read-a-blurb-pure-piglet.md`),
scoped down to one tier.

---

## 1. Purpose

Today a session stops for the human at every stage: after brainstorming, after
the spec, after the plan, after the plan review. Each stop costs attention, and
the work waits. The model is also chosen before any investigation happens, so
almost everything runs on Opus at high effort — including the parts that did not
need it.

`crew` removes both problems for one goal at a time. You hand a goal to the
project lead. The project lead investigates, writes a spec, has it critiqued,
splits the work, assigns a model per piece, dispatches workers, integrates the
result, and opens PRs that are ready for review (§15.176). It records every judgment call it made on your
behalf so you can audit them at review time.

### In scope

- One goal per run. One project lead, in your session.
- Autonomous progress from hand-off to a PR ready for review.
- Model chosen per unit of work, after investigation.
- A durable record you can read, audit, and resume from.
- **The lead tier**, in this repo and this plugin, as the stage after the
  project lead (§15.70). It holds a portfolio, spawns one project-lead session
  per item whatever the item's size, and answers their escalations.
  `/crew:lead` builds it (§15.74), and two concurrent goals have run
  through it end to end (§15.80).
  A goal the principal cuts into stages carries a **gate** between them: one
  item per stage, and the lead holds the next stage until the principal's go
  (§15.87).

### Out of scope

- **Autonomous merging.** The PR is the end of the work. A human
  merges. The project-lead session stays until the human says the work
  shipped, so the change can be asked about and followed up in the session
  that made it (§15.92).
- **Concurrent goals in one project-lead session.** One goal per project
  lead session. The lead tier runs more sessions for more goals.
- **An org-wide view.** No dashboard, no cross-session sweep, no supervision.
- **Replacing CI review.** The existing reviewer fleet stays the quality gate.
  `crew` feeds it.

---

## 2. Relationship to superpowers

`crew` is heavily inspired by the `superpowers` plugin. The process spine — spec,
plan, critique, TDD, review, integrate — comes from there, and several checklists
are copied rather than paraphrased so they stay easy to re-sync.

`crew` is not a wrapper. It never invokes a superpowers skill, because every
superpowers process skill is built to stop and wait for a human, and removing
those stops is the whole point. Section 14 lists every deliberate deviation.

---

## 3. Roles

| Role | Mechanism | Model | Lifetime |
|---|---|---|---|
| **Project lead** | `/crew:project-lead <goal>` in your session | your session's | the run |
| **Scout** | named agent, new `crew:scout` | haiku | one question |
| **Advocate** | named agent, new `crew:council-advocate` | sonnet | one position |
| **Plan reviewer** | a headless `codex exec` or `claude -p`, from the `Plan reviewer` setting (§15.185) | `gpt-6.1-terra` / medium by default | one round |
| **IC** | named agent, `crew:ic` | per band | a territory |
| **Instruction IC** | named agent, `crew:ic-instructions` | per band | a territory |

### The naming rule

Every dispatch is named, on every path, and `skills/project-lead/SKILL.md`'s
"Every dispatch is named" is the canonical statement of what that means —
the name shape, whether a name makes an agent a teammate, where its result
is read, and what naming costs — so every other file in this plugin,
including the roles table above, points at that section instead of
repeating it (T66, §15.20b, §15.97).

### What each role may not do

The prohibitions bound cost and blast radius, so they matter more than the
duties.

- The **project lead** does not read code broadly. It dispatches scouts. It
  writes no implementation code, except the shared files at integration
  (section 9.3) and the fix-round breaker at the cap (sections 9.2, 10).
- An **IC** does not touch files outside its declared set, does not renegotiate
  its own scope, does not push to a remote, and does not spawn a reviewer or
  another implementer. It may spawn read-only lookup subagents only.
- A **critic** or **reviewer** does not edit code. It reports.
- A **lead** reads no code and edits nothing in a target repo. It writes a
  charter, launches one project-lead session per item, reads the record and
  answers questions. It sizes nothing: sizing needs the code, and the project
  lead is the tier that reads it (§15.88). Read-only git and one gate check
  are all it runs (`skills/lead/SKILL.md`).

---

### 3.1 Specialist ICs

`crew:ic-instructions` is the first specialist. It owns any package whose
deliverable is an instruction file — `CLAUDE.md`, a `.claude/rules/` file, a
`SKILL.md`, or an agent definition — or reader-facing prose that is a
deliverable in its own right, such as a README (§15.17).

It exists because the **acceptance mechanism differs**, not because the subject
matter does. A code IC runs test-first and "green" means a passing test. No test
can be run against a `SKILL.md`. An instruction package's acceptance criterion is
a checklist, verified by a reviewer, so the TDD contract does not apply to it and
forcing prose through that contract produces theatre.

Its contract replaces red-green-refactor with:

1. Pick the container, cheapest one that still reaches the audience.
2. Draft.
3. Revise down — expect to lose about a third.
4. Self-check against the checklist.
5. Commit.

It holds **no copy** of the standard. `writing-standard.md`, under
`skills/project-lead/references/`, is canonical, and the IC's brief tells it
to read that file before writing anything. It is a plain reference file, not a
skill invocation, so there is no fork risk: the IC reads it with its own
`Read` tool, into its own context, every time — and the standard's own rule
applies to itself: a second copy of a rule is worse than no copy, because
nothing decides which copy wins.

It covers all five container types this IC owns directly, with no hand-off to
another skill for two of the five.

The project lead verifies its work as usual, at "Verify before you believe"
(`simple-path.md`, `full-path.md`), with the checklist as the rubric instead
of a diff-and-tests review; a review run's skeptical review reads the same
checklist (`skeptical-review.md`). One copy either way.

**The IC is judged on its output, not on how it obtained the standard.** That
keeps the contract intact when an IC forgets to read the file, or reads a stale
copy.

This is the general rule for adding a specialist later: **split an IC when the
definition of done changes, not when the subject changes.** A new language or
framework is a generalist's job. A different acceptance mechanism is not.

Building `crew` is itself almost entirely instruction files, so this specialist
does most of the packages in crew's own construction — which makes it the natural
way to prove stage 2 works.

## 4. The record

One directory per goal, outside the target repo so the repo stays clean:

```
~/.claude/crew/<goal-slug>/
├── charter.md        goal + falsifiable acceptance criterion
├── spec.md           the spec the project lead wrote after scouting
├── split.md          deliverables → packages, with interfaces and bands
├── state.json        deliverables, per-package state, band history, spend, escalations
├── decisions.md      every judgment call, with its citation or reasoning
├── worktrees.json    IC name → worktree path → branch → session ids → orphaned
├── reports/          one report per package, written by its IC
├── plans/            one plan per package, written by its IC
└── reviews/          raw reviewer output
```

`state.json` is **authoritative for the plan** — which packages exist, their
bands, their file sets, their contracts, and what the project lead intended.
Messages between agents are notifications only; a lost message costs latency,
never correctness. Nothing in the design may treat the agent-team task list as
the source of truth, because that is what keeps a later move to independent
sessions cheap.

**The worktrees are authoritative for progress.** After a crash `state.json` can
be stale — it may call a package in-flight that an IC actually finished, or the
reverse. Git cannot lie about what landed, so recovery reconciles against the
worktrees rather than trusting the record (section 10.1).

The project lead writes `state.json` after **every** state transition, not
batched at package boundaries. A crash then loses at most one transition.

At the end, the project lead copies `spec.md` and `decisions.md` into the
PR body. That is where you review them.

### `decisions.md`

Every entry records: the question, how it was routed (section 6), the answer, and
either the exact instruction that resolved it or the reasoning that produced it.

```markdown
## Should the version bump be part of package 2?
Route: precedent
Answer: No — the project lead bumps versions at integration.
Citation: CLAUDE.md "Development Workflow" step 3 requires both plugin.json and
marketplace.json to change, which no two packages can own disjointly.
Confidence: high
```

An entry with high confidence and no citation is a defect.

---

## 5. Decomposition

### Two levels

- A **goal** splits into 1..N **deliverables**. One deliverable is one branch and
  one PR. Deliverables run **sequentially**, because a later one may build
  on an earlier one.
- A deliverable splits into 1..M **packages**. Packages run **in parallel**.
  The one exception is §9.5's report ending: a deliverable whose product is a
  diagnosis and no change holds no package and no branch.

The project lead decides both counts after scouting. A goal that is too large
for one PR gets several deliverables; that judgment is the project lead's to
make.

### Territories

Packages are grouped into **territories** — regions of the file tree. One IC owns
one territory and works every package in it, in order, in one worktree.

This follows the agent-team guidance of 3-5 workers with several tasks each,
rather than one worker per task. It also means fewer spawns, an IC that keeps its
accumulated repo knowledge across packages, and one merge per IC instead of one
per package.

### Package right-sizing

Copied from `superpowers:writing-plans`:

> A task is the smallest unit that carries its own test cycle and is worth a
> fresh reviewer's gate. Fold setup, configuration, scaffolding, and
> documentation steps into the task whose deliverable needs them; split only
> where a reviewer could meaningfully reject one task while approving its
> neighbor.

### The invariant

A package is dispatchable only when it has all four:

1. Its own acceptance criterion, which is satisfied by only its own changes.
   That is **an executable test** for code, or **a written checklist verified by
   a named reviewer** for a package that produces prose (section 3.1).
2. A file set disjoint from every concurrent sibling.
3. A written interface contract with its siblings.
4. A band (section 8).

Packages that cannot be made disjoint are serialized or merged.

### Interface contracts

Copied from `superpowers:writing-plans`. Every package records:

- **Consumes:** what it uses from earlier packages — exact signatures.
- **Produces:** what later packages rely on — exact names, parameter and return
  types.

The rationale is stronger here than in superpowers: an IC works in an isolated
worktree and **cannot see its siblings' work at all**. This block is the only
channel between packages.

### Global constraints

`split.md` carries a `Global Constraints` section: project-wide requirements
copied verbatim from the spec — version floors, dependency limits, naming rules,
platform requirements. Every package's requirements implicitly include it, and
the project lead injects it into every IC spawn prompt.

### Shared files belong to the project lead

Version manifests, lockfiles, barrel and `index` files, and shared config are
never in a package's file set. The project lead edits them at integration.

In this repo that means `plugin.json` and `marketplace.json` specifically:
`CLAUDE.md` requires both to change for any content change, so no two packages
could ever own them disjointly.

### The check of the split

No critic reviews the split alone (§15.185). The plan reviewer reads
`split.md` beside the plans, before any code. Two of its questions check the
invariant above: is each package a vertical slice in the right order, and do
the file sets of two packages that run at the same time overlap? Its
interface questions check that two plans describe one interface the same way,
and that no plan depends on something that nothing provides.

---

## 6. The autonomy contract

The project lead answers its own questions. It makes each decision that is
easy to reverse and tells you later, in the PR body. It asks you only on the
escalation triggers below (§15.186).

### Routing

Every question is classified and **the routing is logged to `decisions.md`
before it is answered**, so an audit can catch a pivotal question that was
wrongly routed. Routing without a recorded reason is a defect.

| Route | For | How |
|---|---|---|
| **Precedent** | "How does this work here?" / anything an instruction covers | Section 6.2 |
| **Council** | Judgment with a determinable answer **the repo does not already hold**, and **every** such question touching a data model, public interface, service boundary, or cross-cutting pattern | Section 6.1 |
| **Preference** | What the human wants, where evidence cannot decide: opt-in or not, match old behavior or fix it, is this worth doing | Resolve from `CLAUDE.md`, `.claude/rules/`, or an explicit prior decision. Otherwise **decide on the project lead's recommendation** and list the choice in the PR body (§15.186). Never debate. |

The preference route exists because a council will always name a winner, grounded
in precedent — and precedent is the wrong guide when the point is to change
something deliberately. Debating a preference question converts "I do not know
what you want" into "we established you want X", buried in a record instead of
surfaced as a question. So the project lead decides it openly, and the PR
body's `## Choices to check` shows the choice to the principal (§15.186).

A question may be answered inline only when the project lead can cite why every
alternative is implausible. An inline answer with no citation is suspect; when in
doubt, route to a council.

**The council is discretionary.** The ladder is: confident → answer it and record
why; unsure and hard to reverse → convene a council; council close → the
project lead decides and lists the choice in the PR body (§15.173).
The project lead is not obliged to spin up a council for a question it can already
answer.

The one constraint on that discretion: **an architecture-moving question answered
inline must cite why the alternatives are implausible.** That is what stops the
"mis-framed as trivial, so never debated" blind spot from returning. Confidence
without a citation is not confidence, and it routes to a council.

### 6.1 Council

Adapted from the `resolve-ticket` plugin, and cut down by §15.64.

**Nothing the repo settles reaches a council**, and no preference question
does. A question an instruction, a prior decision or repo precedent answers
routes to precedent with the citation (§6.2); a question about what the
principal wants routes to §6.3's sweep, which decides it on the project
lead's recommendation.

**The default council is one adversary.**

1. The project lead writes its own answer and its confidence into the entry as
   `Prior:`, before it dispatches.
2. It dispatches one `crew:council-advocate`, named as §3's "The naming rule"
   says, to argue the opposite, with citations. The definition carries the
   rules: argue **against** the prior, gather cited evidence from code and
   docs, make the strongest case, and name the strongest objection to your
   own side.
3. The project lead adjudicates. Keeping the prior costs a written rebuttal of
   the adversary's strongest point. A prior it cannot rebut in writing does
   not stand: it adopts the adversary's position.
4. It records the decision, the losing argument, the citations, and a
   confidence level. Never record high confidence without a citation.

The entry holds three lines of its own: `Prior`, `Answer` and `Losing`, the
rebuttal. `council.md` owns the shape.

**One form only.** The three-advocate form is cut, the investigation path
included (§15.173). A hard question with two live answers gets one opposing
case: the project lead names the second answer in its prior.

A council is adversarial advocacy with one judge, not a poll. Agreement between
agents from the same base model measures shared priors, not correctness, which is
why positions are assigned rather than discovered.

`crew-stats.py` counts the councils and the changed answers from this shape
and from the old one (§15.173).

**A council the project lead cannot settle does not escalate.** The project
lead decides, and lists the choice in the PR body (§15.173). An inline answer
is a `precedent` entry with the citation for why each alternative is
implausible.

**Models.** Advocates run **sonnet**. The project lead adjudicates at its own
model. Advocacy is evidence-gathering and synthesis; the judgment is the
expensive part, so the capable model goes on the judging, not the gathering.

Two rules on top:

- **Sonnet is the floor.** Haiku produces weak cases, which corrupts the
  adjudication in the same way.

Raise the advocate to opus when the decision is `deep`-band.

Council spend is in the run's cost, which `spend.py` measures. Three advocates
cost about what a small package costs (§15.43, §15.47), which is the cost one
adversary cuts.

### 6.2 Precedent and competing patterns

Repos carry several patterns for the same job, and some of them are patterns the
team is moving away from. Volume is not evidence. Search in this order and stop
at the first answer:

1. **An explicit instruction** — `CLAUDE.md`, then `.claude/rules/`, then any
   nested `CLAUDE.md` closer to the files being changed.
2. **An explicit prior decision** recorded in `decisions.md` this run.
3. **Repo precedent.**

**A question this search answers never reaches a council.** The project lead
records the answer with its citation and moves on. A council over settled
ground pays an advocate to re-derive an answer the repo already holds, and it
can only agree with the repo or contradict it (§15.64).

**An instruction is the final word.** When an instruction says not to use a
pattern and the repo is full of that pattern, the instruction wins. The
project lead records the conflict — the instruction, and the fact that
precedent contradicts it — so the volume of old usage never looks like a
reason to ignore the rule.

Treat these as deprecation signals with the same weight as an instruction: a lint
rule against the pattern, a `deprecated` marker, a migration document, or a
codemod in the repo.

**When precedent is split and no instruction resolves it**, do not pick the
more common one. Check whether the split tracks age: if new files use one
pattern and old files use the other, the newer one is the direction of travel,
and that is real evidence — record it and proceed. If the split does not track
age, the project lead has no basis to choose, and this becomes a
**preference** question.

The project lead decides it on its recommendation (§15.186). The PR body
lists the choice under `## Choices to check`, with each pattern, its usage
count, an example `path:line`, whether the split tracks age, the choice and
its reason, and the rule the project lead would record.

The project lead **proposes** the instruction text and never writes it without
your explicit approval — instructions are configuration, and changing them is
your decision, not a side effect of a run.

Every approved rule becomes an instruction in the target repo (§6.3,
§15.63), so the same choice does not come back.

**ICs never escalate to the human — they escalate to the project lead.** An IC
that hits pattern ambiguity inside a package messages the project lead. The
project lead answers it if an instruction covers it, and otherwise batches it
for you.

**An IC does not wait for the answer.** A message to a busy project lead sits
until the project lead is between actions, so an IC that stops and goes idle
turns one question into a stalled worktree. In order of preference, an asking
IC:

1. Proceeds under a stated assumption, records it, and names it in its report.
   The project lead corrects it in a fix round if the assumption was wrong —
   cheap, because messaging the same IC keeps its context.
2. Moves to the next package in its territory, if that package does not depend on
   the answer.
3. Stops only when the question is load-bearing for the whole package and it
   cannot write any code without it.

This is the same rule the project lead follows one level up: do everything
that does not depend on the answer first, then ask once.

An IC must never go idle with an unanswered question and no stated assumption.
The project lead enforces this: it verifies every IC before it accepts a
package (section 7), and messages an IC that idles without one (section 13.1).

**Blocking rule.** A pattern choice that changes the decomposition or an
interface contract blocks — the project lead cannot split the work without it.
Any other pattern choice is batched: the project lead does everything that
does not depend on the answer first, then asks once.

### 6.3 The preference sweep

Between the spec and the split, the project lead reads the charter and the spec
again, lists every open question in them that turns on what the principal wants,
and decides each one on its recommendation (§15.186). It asks none of them.
The PR body lists each choice under `## Choices to check`, and the closing
report lists them too. Everything on the deliverable branch can change until
the merge.

A preference question is one the repo cannot answer: no instruction, no prior
decision this run, and no precedent settles it. A split precedent that does not
track age (section 6.2) is one. So is a deliberate change, where the charter
asks to change what the repo does and the existing pattern is what is being
replaced — "the repo already does X" does not answer "should it still do X?".

The sweep exists because the preference route was passive. Six runs escalated
nothing, and in the §15.50 A/B both project leads settled the one question the
answer key marked as the principal's by calling it precedent. Nothing made the
project lead look for such a question while asking was still cheap, and after
the split the answer costs a fix round.

The sweep records itself on every run, so an audit can tell "none found"
from "never looked". `autonomy-contract.md` owns the rule and the entry.

Each choice carries the rule the project lead would record. A rule the
principal approves is written back into the target repo's instruction files,
as one rule (§15.63). A choice that the principal did not approve writes no
rule.

### Escalation triggers

The project lead stops and asks only on these (§15.186). It decides every
other question itself, records it, and lists each preference choice and each
close council in the PR body. `autonomy-contract.md` owns the list.

Triggers are batched into one interruption where possible.

1. No falsifiable acceptance criterion can be written for the goal. The
   project lead aborts before doing any work.
2. Any action outside the deliverable branch: the main branch, production, or
   credentials.
3. A launch check fails.
4. The goal needs more than one deliverable.
5. A round of the delivered window takes the go-ahead gate. The gate is off
   on a goal run unless the charter or the standing instructions turn it on.
6. The plan review cannot run (§15.182). The project lead tells the principal
   and waits.

Everything else the project lead settles itself and records.

### 6.4 Instruments

A target repo can carry its own investigation skills or agents — a database
query, an internal endpoint lookup — with access crew must never hold on its
own. Crew ships none of these, discovers none by scanning the repo, and never
dispatches one that the charter does not name.

**The principal names the list at hand-off.** The charter carries an explicit
list of repo-local skills or agents this run may dispatch, called its
instruments. `record-format.md` owns the charter's `Instruments:` field, and
`SKILL.md`'s "Every dispatch is named" what it means for a run to have none.

**Only the project lead may dispatch a listed instrument**,
and only during scouting or research, before any package is split out. An IC
may not: its worktree and file set are already the bound on what it can touch
(section 3, "What each role may not do"), and an instrument's access was
vetted for the dispatch that named it, not for whatever an IC's territory
turns out to need.

**An instrument's output is a claim, not evidence**, treated exactly like an
IC's report (section 7): the project lead restates it, checks it against
whatever the repo or the record can confirm, and never acts on it unverified.
An instrument that returns a fact no other source confirms is a lead to
follow, not a fact to build on.

Every dispatch of a listed instrument is recorded in the run's record.
`record-format.md` owns where the entry lives.

---

## 7. Verification

The project lead's hardest rule, copied from
`superpowers:verification-before-completion`:

> **NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE.**

This matters more here than in a normal session, because a teammate's final
message arrives only in its idle notification, not as a parseable tool
result; the record stays the durable copy where one exists
(`SKILL.md`'s "Every dispatch is named", §15.97). So:

| Claim | Requires | Not sufficient |
|---|---|---|
| An IC finished | `git -C <worktree> log` and `diff` show the work, on the right branch | the IC's report |
| Tests pass | a fresh run's output, 0 failures | a previous run, "should pass" |
| Requirements met | a line-by-line check against the charter | tests passing |
| A new test proves the change | the acceptance criterion fails at the commit that adds the test, on a run the project lead performed itself | the criterion passing at the branch head |

**"Passes after" is half a criterion.** A test that never failed satisfies row
2 and proves nothing. So when a package's acceptance criterion is a test the
package adds, the IC writes that test first and commits it red, before it
writes the code that makes it pass (`ic-contract.md`). The project lead runs
the criterion at that commit when it verifies the package, and a criterion
that passes there sends the package back to a fix round. A reviewer reading
the diff is not what catches this.

Two criteria need no red commit, and neither is a test the package adds. A
reviewer checklist for an instruction package is not executable (section 5,
invariant 1). A test that already exists and already fails was proved before
the dispatch — the investigation path's reproduction is that case, and
`diagnosis.md` holds its failing output (section 9.5).

**An IC's report is a claim, not evidence.** Every IC completion is checked
against its worktree before the project lead believes it. That check also
catches an IC that drifted out of its assigned worktree (section 12).

A green run only proves the tree it ran on, so the project lead re-runs after
every merge.

### Adjudication

The project lead receives findings from reviewers. Adapted from
`superpowers:receiving-code-review`:

1. Read the whole set without acting.
2. Restate each finding in its own words.
3. Verify it against the codebase.
4. Evaluate whether it is right **for this codebase**.
5. Push back with technical reasoning where it is not, and record the pushback.
6. Fix one at a time, in order: blocking, then simple, then complex.

**Assuming the reviewer is right is a mistake, not deference.** If a finding
is unclear, the project lead does not dispatch a fix round on it — it requests
a clarified re-review first. That is what stops review-loop thrash.

Before "implementing properly", grep for real usage. Unused means remove it.

---

## 8. Model and cost policy

Model is chosen **per package, after scouting**. Effort cannot be set per
teammate — a teammate inherits the project lead's effort — so a band never sets
an effort. A band sets a model, and nothing else.

| Band | Model | The package looks like |
|---|---|---|
| **standard** | **sonnet** | **default** |
| deep | opus | A new interface others depend on; concurrency, security, migration, or a data-shape change; or the project lead had to *interpret* the acceptance criterion rather than read it off the charter |

Rules:

- The default is `standard`. Choosing `deep` requires a written justification in
  `split.md`.
- A band never changes. No package moves up a band after a failure (§15.175).
  The package's `band` and `fix_rounds_used` are the measurement.
- No band and no path skips a review step. `run.steps_skipped` holds the
  skips of older records only (§15.77, §15.174).

Spend is measured from the transcripts. Every session that runs from the
checkout — the project lead's own, each teammate, each subagent — writes its
per-request usage to `~/.claude/projects/<checkout>/`, and
`skills/project-lead/scripts/spend.py` prices all of it at list price into
`spend.transcript`. `autonomy-contract.md` says when the project lead runs
it.

A lead's own session runs from no checkout and writes no `state.json`, so
`skills/lead/scripts/lead-spend.py` prices it from the sessions
`portfolio.json` names, into `lead.spend`. The lead tier was 30% and 47% of
the two portfolios measured, and nothing else counts it (§15.76).

`skills/project-lead/scripts/crew-stats.py` reads the whole record root and
prints cost per package by band, fix rounds by band, councils and
their spend, escalations, compactions, review counts and each portfolio's
lead cost beside its runs'. It imports `spend.py` for the prices, so there is
one price table. A person runs it; no agent does. It turns this section's
rubric into a measurement.

**Nothing stops a run on cost.** The token ceiling this section once required
is gone (§15.50), and the charter budget that replaced it is gone too
(§15.76). Spend is measured and reported, never gated: the loops that could
run away are bounded by the fix-round cap and the nudge cap, and the subscription limit fires before the list price matters.

One `crew:ic` definition serves both bands, because a spawn-time `model`
overrides the definition's frontmatter (section 12).

**The project lead runs on Opus 5.5 at high effort.** The seat is the run's
judgment, not its volume: it writes the spec and the split, decides the
order of work, and adjudicates every review. An A/B on 2026-09-25 found Opus
5.5 at 64% of the cost of Fable for equal PRs (§15.170). Seventy complete runs
that Opus 5.5 led cost $7.60 per package, against $11.20 for 32 runs that
Fable led. That is 68%, but the Fable runs are older and larger, so this
figure is weak alone. The earlier choice of Fable 5.1 rested on §15.50, which
compared Fable 5.1 with Opus 5 and not with Opus 5.5. A project lead that an
orchestrator starts already runs on `opus` by default. ICs,
reviewers and critics keep their bands and their own models.

---

## 9. The execution loop

### 9.1 Choosing the shape

After scouting, the project lead picks the shape. **Mechanism follows the need
for a conversation, not the size of the work.**

| Situation | Shape |
|---|---|
| One simple package | **Simple path:** one named agent, no worktree, working directly on the deliverable branch. No critic, no merge, no cleanup. §3's "The naming rule" says where its result is read. |
| Several packages, or work long enough to need steering | **Full path:** IC teammates in worktrees |

The simple path is much cheaper and is expected to be the common case for
small goals. The project lead is idle while the subagent works, so sharing the
tree costs nothing.

The project lead dispatches every package, however small. Its own context is
the most expensive place to do anything: it runs at your model and effort, and
everything it reads inflates every later turn. A one-line change is one package
with the same dispatch and the same package review as any other (§15.73).

**Every change goal gets a spec**, whatever its size (§15.174). The project
lead picks the row after the scout, because the row follows from what the
code holds (§15.88). Work that needs no spec goes to another tool before a
project lead sees it: the orchestrator's subagent item, a one-off session or
a background subagent.

This table assumes the goal names a change. A goal that names a symptom takes
the investigation path first (§9.5), and comes back to this table only when it
has a diagnosis to build from.

### 9.2 Full path, per deliverable

1. Create a worktree and branch per IC. Record them in `worktrees.json`.
2. Spawn IC teammates at their band. The spawn prompt carries: the package
   brief, the declared file set, the worktree path, the interface contracts, the
   acceptance test, and the global constraints. A teammate inherits no
   conversation history, so the prompt must be self-contained.
3. The plan review (§15.149, §15.185), the one review before code. Each IC
   writes the plan of every package of its territory into the record and
   stops. One reviewer, from the `Plan reviewer` setting, reads all the plans
   of the run together, the approach first. The project lead routes its
   findings and sends each IC the start word by message. A plan that the
   reviewer stopped on, or that was missing, gets one more review before its
   code. When the reviewer cannot run, the run stops, the project lead tells
   the principal the cause and waits, and only the principal's word ends the
   wait (§15.182).
4. The IC implements test-first, **commits after every green step**, self-reviews,
   and writes its report into the record.
5. The project lead verifies the worktree itself — no review agent runs over
   a package (section 7, "Verify before you believe" in `simple-path.md` and
   `full-path.md`, design §15.94d).
6. Fix rounds, two maximum. Both message the same IC, so it keeps its
   context. Then the breaker: the project lead fixes the package, or parks it
   with the failure named and hands over.
7. Repeat for the IC's next package in its territory.

### 9.3 Integration

All ICs branch from the same base — the deliverable branch head — so integration
is a merge, not a rebase.

```
git merge --squash <ic-branch> && git commit -m "<package one-liner>"
<run the suite>
```

One squashed commit per package gives a narrative a reviewer can read, and the
IC's per-green-step commits stay on its own branch for resume safety.

**Test after each merge, not after all of them.** A failure is then attributable
to one package for free, with no bisect.

Then the project lead edits the shared files itself, bumps both version
fields, pushes, and opens a PR ready for review with `spec.md` and
`decisions.md` in the body. The PR opens ready for review, unless the charter
says `PR: draft`, and no review of the whole diff follows the hand-over
(§15.176). A review run keeps the skeptical review, as the delivered window's
first round (`skeptical-review.md`, §15.94d(3)).

Textual conflicts should be impossible: disjoint file sets leave git nothing
to conflict on, and the project lead owns every shared file. What remains is
the semantic conflict — two packages that merge cleanly and break at runtime —
which the per-merge test run catches.

### 9.4 Cleanup

The project lead removes each IC worktree when the deliverable closes, and
prunes stale registrations. Copied from
`superpowers:finishing-a-development-branch`:

**Never force a worktree removal.** A refusal means files exist nowhere else.
Commit them to the IC branch or surface them. Clean up only worktrees `crew`
created.

### 9.5 The investigation path

§9.1 assumes the goal names a change. A bug report and a support ticket do
not. They name a symptom, and the cause is unknown. Most of the work is
diagnosis, and such a run can end correctly with no code change at all.

**Pick the path at `SKILL.md`'s "Take the goal", from the charter.** The test is what
the goal names: a change to make, or a symptom whose cause is unknown. "The
export drops the last row" is a symptom. "Add a `--json` flag" is a change.
The project lead reads the charter at that step anyway, so this costs no
extra turn.

#### The bug charter

The acceptance criterion is a **reproduction**: one test or one command that
fails now and passes after the fix. Both clauses are required. A criterion
that only says "passes after" is satisfied by a test that never failed. §7's
table carries the row that checks the "fails now" clause. On this path the
reproduction fails before the IC is dispatched, so the evidence is
`diagnosis.md`, and §7 exempts the fix package from a red commit.

**The reproduction is written twice.** At step 1 the charter carries the
symptom, stated so that some future command could falsify it. The command
itself comes out of Phase 1 below, because writing it needs what step 2's
scouting finds — what runs the suite, and where the surface is. Step 1 cannot
produce a failing command in a repo it has not read yet.

When Phase 1 ends with no way to make the symptom happen on demand, the run
has no falsifiable criterion. §6 trigger 1 fires and the run stops, having
spent one scouting pass and nothing more. "Gather more data" is the
escalation, not a hypothesis.

#### The checklist

Copied word for word from `superpowers:systematic-debugging` (§2, §14). The
project lead follows it, and so does every IC it dispatches on this path.

> ```
> NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
> ```

> | Phase | Key Activities | Success Criteria |
> |-------|---------------|------------------|
> | **1. Root Cause** | Read errors, reproduce, check changes, gather evidence | Understand WHAT and WHY |
> | **2. Pattern** | Find working examples, compare | Identify differences |
> | **3. Hypothesis** | Form theory, test minimally | Confirmed or new hypothesis |
> | **4. Implementation** | Create test, fix, verify | Bug resolved, tests pass |

> If you catch yourself thinking:
> - "Quick fix for now, investigate later"
> - "Just try changing X and see if it works"
> - "Add multiple changes, run tests"
> - "Skip the test, I'll manually verify"
> - "It's probably X, let me fix that"
> - "I don't fully understand but this might work"
> - "Pattern says X but I'll adapt it differently"
> - "Here are the main problems: [lists fixes without investigation]"
> - Proposing solutions before tracing data flow
> - **"One more fix attempt" (when already tried 2+)**
> - **Each fix reveals new problem in different place**
>
> **ALL of these mean: STOP. Return to Phase 1.**
>
> **If 3+ fixes failed:** Question the architecture (see Phase 4.5)

Phase 1 is scouting with a different question. §9.1's step 2 asks what the
repo already does; here the project lead dispatches `Explore` subagents
to ask where the value goes wrong. `Explore` lookups are the only evidence
dispatch on this path, and no research agent exists (§15.172).

Evidence is a file, not a memory. The project lead writes what each lookup
found to the record, and reads the paths. The same rule as a review diff
(§9.2 step 5), for the same reason: the reading must not inflate the judge's
context.

#### Competing hypotheses get one test each

When Phase 2 leaves **more than one** hypothesis standing, the project lead
tests each one minimally, in order of likelihood. A test that confirms a
hypothesis ends the order, and a test that refutes one goes on to the next.
No council runs over competing hypotheses (§15.173). When every test refutes
its hypothesis, the path returns to Phase 1 with what the failures taught.

#### The diagnosis artifact

The project lead writes `diagnosis.md` into the record: the reproduction, the
evidence with its paths, the root cause, and every hypothesis it ruled out
with the evidence that ruled it out. `investigation-path.md` owns the name
and the fields.

The ruled-out list is the part that pays. A later run on the same symptom
reads it as precedent (§6.2) and does not re-run the tests this one paid
for.

**A diagnosis is verified like any other claim.** §7 forbids a completion
claim with no fresh evidence, and a report ending produces no diff, so neither
the package reviewer nor the deliverable reviewer can run over it. The project
lead's own artifact would otherwise be its own evidence. So before it writes
`Outcome: no change`, it dispatches one `crew:council-advocate` over the same
evidence set to argue that the root cause is wrong. A conclusion the project
lead cannot defend in writing against that case does not stand, and the run
ends with no root cause (§15.186). This is T22's default adversary, applied to the artifact instead of to a question, and it is
one sonnet call.

#### Where the path rejoins, and where it stops

A diagnosed fix is normal work. The project lead goes back to §9.1's table
with it, and a fix is usually one package on the simple path. Two things
carry across:

- The reproduction is the package's acceptance criterion (§5 invariant 1). It
  already fails, so the "fails now" clause is evidence, not a claim.
- `diagnosis.md` goes into the IC's spawn prompt and into the PR body. An IC
  that gets the symptom without the cause fixes the symptom.

A run that finds no change to make still finishes. The diagnosis is the
deliverable: the project lead ends it `work-complete` with `pr_url: null`,
and the record is what the principal is handed. That covers the bug that is
not a bug, the bug whose fix belongs to another team, and the question the
principal asked to have answered rather than fixed.

**A report ending is §5's one exception to a deliverable holding at least one
package.** It holds none, and it needs no branch either: nothing is edited, so
`branch`, `base`, `checkout_branch` and `checkout_restored` are all `null`,
and the checkout restore in `simple-path.md`'s "End the run" has nothing to
put back. `record-format.md` carries each of those `null` cases in the field
row that owns it. The moment a fix package exists the deliverable is a normal
one, and `simple-path.md`'s "Create the branch" creates its branch as usual.

**A run does not choose the report ending to avoid the work.** It ends there
only when the diagnosis says there is no change to make in this repo, and
`diagnosis.md` says which. Every other ending is a fix.

---

## 10. Intervention and re-planning

You can interrupt the project lead at any point, and you can open any IC in
the agent panel and message it directly.

A direction change may revise the spec, recompute the decomposition, and replace
work in flight. Two rules:

- **Stand down, never kill.** An IC that is being replaced is asked to commit
  what it has and stop. Work in progress is retained.
- **Distinguish the states.** A package is `pending`, `in-flight`, `integrated`,
  or `abandoned`. A deliverable follows the same states, except its terminal
  values are `pr-opened`, `work-complete` and, on a review run,
  `under-review`, not `integrated` —
  `record-format.md` owns what separates the two, and no deliverable state
  ever means the deliverable reached `main`. A re-plan cares about the first
  three: integrated work cannot be revised in place — it needs new corrective
  work. A re-plan that treats all
  packages alike produces a spec that no longer describes what already landed.
  `abandoned` is the terminal state for a package the breaker parked or
  deferred, or a re-plan dropped, and it is never revived; new work gets a
  new package (§15 item 7).

### 10.1 Recovery after a kill

A whole team dies at once — teammates are in-process, so a crash, a closed
terminal, a reboot, or a `/resume` takes all of them down together. What survives
is every IC's worktree: its commits, **and its uncommitted edits**, because a
worktree is a directory on disk. What is lost is each IC's live context and any
message in flight.

`/crew:project-lead --resume <goal-slug>` reconciles. For every worktree in
`worktrees.json`:

| Worktree state | Meaning | Action |
|---|---|---|
| Has commits, clean | The IC may have finished | Verify against the package's acceptance test before believing it. Do not re-run work that already passes. |
| Has commits, **dirty** | Died mid-package | **Commit the dirty work first**, then respawn. Never discard it. |
| Clean, no commits | Nothing was done | Respawn from the original brief |
| Recorded `integrated` and still present | Already merged | Safe to prune |

Three rules make this work:

1. **Never discard a dirty worktree.** Commit it before anything else. This is
   the crash-time form of "stand down, never kill" (section 10). Uncommitted work
   is the only thing in the system that exists in exactly one place.
2. **Reconcile from git, then correct the record.** `git -C <wt> log <base>..HEAD`
   and `git -C <wt> status --porcelain` are the evidence. `state.json` is
   rewritten to match them, not the other way round.
3. **A respawned IC is a new IC.** It holds no context, so its brief must
   describe what is already in its worktree — `git log --oneline` plus
   `git diff --stat` is enough — and say which steps are done. Its acceptance
   test tells it when to stop, which is what keeps a respawn idempotent.

The deliverable branch needs the same reconciliation: if the project lead died
after merging two of four packages, `git log` on that branch shows which.
Already-merged packages are `integrated` and cannot be revised in place — they
need new corrective work (section 10).

Pruning an orphaned worktree never forces (section 9.4). If a worktree holds
uncommitted files, the project lead commits them to that IC's branch and says
so, rather than removing it.

Known recovery detail: a project lead killed mid-commit can leave a stale
`index.lock` in a worktree. Resume clears one only when no process holds it.

---

## 11. Overriding the "monitor and steer" guidance

The agent-teams documentation warns that letting a team run unattended increases
the risk of wasted effort, and recommends monitoring and steering. `crew`
overrides that deliberately.

The premise of this design is that the **project lead** is the monitor, not
you. The check-ins are the plan-approval gate, the per-package review, the
per-merge test run, and the record. If those are not enough, the answer is to
strengthen them — not to put the human back in the loop, which restores the
original problem.

The documentation also recommends starting with research and review rather than
parallel implementation. So the first real run should be a small, familiar goal.

---

## 12. Verified platform constraints

Measured by probe, not assumed. Each one shapes a requirement above.
Everything above the `Skill`-tool rows was probed on 2026-08-24. The three
`Skill`-tool rows were probed on 2026-08-27, on Claude Code 2.1.247, from
`--output-format stream-json --verbose` transcripts.

| Constraint | Consequence |
|---|---|
| `isolation: "worktree"` creates a real separate worktree and branch | Isolation is available for subagents |
| Without the flag, an agent shares the project lead's tree | Isolation is never automatic |
| Passing `isolation` **downgrades a named agent to a subagent** | An IC cannot be both a teammate and harness-isolated. The project lead builds worktrees itself. |
| A project lead **can** run `git worktree add` from inside a worktree, and a teammate can work, write, and commit there with no guard, provided the driving session is not itself worktree-isolated (§15 item 10) | The workaround holds |
| **The shell cwd resets after every Bash call.** `cd` holds only within one invocation. | Every IC command must carry its own `cd <worktree> &&`. An IC that forgets works on the wrong checkout with **no error**. Detection is the project lead's verification step. |
| Spawn-time `model` overrides frontmatter `model:`; frontmatter applies when no override is passed | One `crew:ic` definition serves all bands |
| `reasoning_effort` is frontmatter only, and teammates inherit the project lead's effort | Bands are model only |
| A teammate's final message arrives in its idle notification, not as a tool result (`SKILL.md`'s "Every dispatch is named", §15.97) | Where an agent also writes a record file, that file stays the durable copy |
| A teammate does not know its own model | Band assignment cannot be verified by asking |
| Task tools are off by default on Opus 5 and Sonnet 5 | The project lead session must be launched with `--allowedTools TaskCreate TaskGet TaskList TaskUpdate` to get the shared task list and dependency blocking |
| `hooks` in agent frontmatter is **ignored for teammates**, and plugin agents cannot use `hooks` at all | IC behavior cannot be hook-enforced without a global hook. See section 13. |
| Teammates cannot spawn teammates; a teammate's subagents run in the foreground | An IC may use read-only lookup subagents, but they block it |
| `claude -p` cannot spawn teammates | A future detached project lead must be interactive |
| Teammate spawning needs a working display mode | `it2` installed plus the iTerm2 Python API enabled, or run inside tmux, or `teammateMode: "in-process"` |
| Plain headless `-p` mode auto-rejects the `Skill` tool with no surface to approve it (`tool_result_meta` shows `user-rejected`) | A headless session cannot exercise a skill-invocation path. The model falls back to `Read`/`Bash` and can still produce a plausible answer. A probe that relies on this path passes vacuously. |
| Under `--permission-mode bypassPermissions`, the `Skill` tool executes. It labels its result `(forked execution)` regardless of the skill's `context:` setting. In one run its result text was stale and wrong. | The `Skill` tool's own result text is not evidence of how a skill executed, or of the tree's current state. |
| In headless mode, `subagent_stats.spawned` and `parent_tool_use_id` were identical — `0` and `null` — for a skill with no `context:` key and for one with `context: fork` | The harness exposes no signal for fork-vs-inline skill execution. The frontmatter is the only available ground truth. |

**PROBE PENDING — plan approval, load-bearing.** The plan-approval flow in
section 9.2 is taken from the documentation, not from a probe. Test it before
stage 5: spawn a teammate requiring plan approval, confirm the request reaches
the project lead, and confirm the project lead can reject it with feedback and
have the teammate revise. Run this probe from an interactive session. `claude
-p` cannot spawn a teammate. A subagent cannot run this probe either. Only an
interactive project lead can spawn one.

Until the probe runs, `crew:ic` is written against the fallback. The IC writes
its plan into the record and waits for the project lead's go-ahead by message,
instead of using native plan approval. If the probe later shows native plan
approval works, swapping to it is a small, localized change.

**RESOLVED — the fork-vs-inform question no longer applies.** Section 3.1
originally needed a canonical *skill* to run in the IC's own context rather
than fork to a subagent. `writing-standard.md` is a plain reference file
instead, read with the IC's own `Read` tool, so there is no invocation to
fork and nothing left to probe here.

---

## 13. Build order

Staged so each stage is independently useful and independently abandonable.

| # | Deliverable | Done when |
|---|---|---|
| 0 | Write crew's own `writing-standard.md` (open question 6) | Crew's own prompts have one standard to be written against |
| 1 | Plugin skeleton, record format, band rubric, IC contract reference | Later stages agree on a format |
| 2 | `crew:ic` + `crew:ic-instructions` + `crew:package-reviewer`, driven by hand | One package of each kind reaches a reviewed, accepted result with zero prompts |
| 3 | `crew:split-critic` + `split.md` format | A bad split is caught before dispatch |
| 4 | `crew:deliverable-reviewer` + `/crew:project-lead`, simple path first | One simple goal reaches a draft PR with zero prompts |
| 5 | Full path: worktrees, territories, merges, promotion | One multi-package goal reaches a draft PR with zero prompts — **done 2026-09-01**, over three runs (§15.30, §15.35, §15.36). `SessionEnd` closed the stage on 2026-09-02 (§15.38). |
| 6 | Council + routing + `decisions.md` | An architecture-moving question is resolved and audited without a prompt — routing and `decisions.md` **done 2026-08-31** (T4); `crew:council-advocate` and the council procedure **done 2026-09-02** (§15.41), and a run convened one the same day (§15.47) |
| 7 | The lead tier: `/crew:lead`, a portfolio record, one project-lead session per item (§15.70; T36, T37, T9, T51) | Two concurrent goals run from one lead session, and every escalation reaches the human through the lead — the channel **proved 2026-09-05** (§15.72), the skill **built 2026-09-05** (T37, §15.74), and the two goals **proved 2026-09-06** (T9, §15.80). The lead's size triage **ran 2026-09-05 to 2026-09-07** (T39, §15.79) and moved to the project lead **2026-09-11** (T51, §15.88) |
| 8 | The review skill: `/crew:review` (§15.107; T76) | One colleague's PR reaches its merge through it — **built 2026-10-19**, and **run once 2026-10-19** (T76, §15.108) |

### 13.1 Hooks

`crew` ships its own `hooks/hooks.json`, the way `auto-approve` and
`session-memory` do. The restriction found in section 12 is on **agent
frontmatter** `hooks`, which is ignored for teammates and banned for plugin
agents. A plugin's own hook file has no such limit.

Plugin hooks are active in every session, so the deciding question for each one
is how often it fires when no crew run is happening.

| Hook | Fires | Job | Stage |
|---|---|---|---|
| `TeammateIdle` | only when a teammate goes idle — never in a session with no teammates | Was to exit 2 and reject an IC that idles with no report | **cut** — the project lead does this by message (below, §15.29) |
| `SessionEnd` | once per session; it exits at once on a machine with no `crew/` directory, and on one that has it, reads a few small JSON files and returns | Marks the run interrupted in `state.json` — a `delivered` run included (§15.92) — and appends the stage and the reason to `run.interruptions` in the same write (§15.204) — and lists its worktrees as orphaned, and marks a dead lead's portfolio interrupted (§15.74e). Deletes nothing. Then, and only when a run under a portfolio went interrupted, it sends the lead one line on the cross-session inbox socket, so an idle lead gets a turn (§15.84). | **built** — `hooks/session-end.py` (§15.38, §15.84) |
| `PreCompact` | once per compaction, in any session; same guard and cost as `SessionEnd` | **Writes only.** Appends the session id and trigger to `run.compactions` when the session belongs to a live run, so the project lead learns that an IC lost the context it planned in (§15.50), and to `lead.compactions` when it belongs to a live portfolio (§15.74e). | **built** — `hooks/pre-compact.py`; not yet observed firing for an in-process teammate (T19) |
| `PreToolUse` on `Bash` | **every Bash call in every session** | Auto-prefix `cd <worktree> &&` to kill the cwd hazard — non-git commands only; a `cd` before git is denied (§15 item 23b) | **deferred** |
| `PreToolUse` on `Agent` | every agent spawn | Provision a worktree at spawn time | **not needed** — the project lead does this itself |

The `Bash` hook is the only one with a real cost, and it is the one deferred.
Its value is also the most replaceable: the project lead already detects
worktree drift when it verifies each IC against `git -C <worktree> log`
(section 7). Revisit it once an IC is actually observed wandering.

**No hook ever deletes a worktree.** Three reasons, any one of which is enough:

1. **Path patterns are not ownership.** Manual worktrees live in
   `.claude/worktrees/` too, alongside crew's, and several sessions may hold live
   workspaces there at once. A hook keyed on a directory would delete another
   session's work. Only `worktrees.json`, matched to the run's own session id, is
   proof of ownership — and a hook firing on an unrelated session has no run to
   match against.
2. **A hook cannot ask.** A refused removal means files exist nowhere else
   (section 9.4). `SessionEnd` cannot surface that choice, so it can only force
   and destroy silently, or skip. Neither is acceptable in a hook that runs in
   every session.
3. **`SessionEnd` must be fast** or it blocks session shutdown. Removing several
   worktrees is not fast.

So `SessionEnd` records and never destroys. Marking the run interrupted is the
part that carries real value: without it, a resume cannot tell a live run from a
dead one.

Removal happens where an agent can reason about it and you can see it: on
`/crew:project-lead --resume`, which prunes the orphaned worktrees this run
registered, and never forces.

**`TeammateIdle` is cut. The project lead nudges by message instead.** The hook
was to exit 2 when an IC idles with no report, and push it back to work. T5
probed the mechanism and it does work (§15.29), but the same probe and its
audit priced it, and it does not pay.

What the hook was worth: one saved dispatch. §7 already catches an IC that
idles with no report, because the project lead verifies every IC's claim
against `git` and the report file before it accepts a package. The hook only
changed who fixes the miss — the IC in place, instead of a fix round.

What it cost: a blocking hook that fires for every teammate on the machine,
five guard rules, a refusal counter that needed a new file in the record with
its own lifecycle, a payload whose published documentation is already wrong for
this event, and a deprecated field in that payload. Crew has never observed the
failure it prevents.

And the risk was the wrong shape. The harness stops a refusal loop only after
several *consecutive* blocks, and any tool call resets that count (§15.29). So
a working IC can be refused forever, and the only thing standing between a bug
in crew's counter and a teammate stuck in a loop was crew's own cap. That is a
poor trade for a saved dispatch.

The replacement is one message. A project lead that sees an IC idle with no
report sends it one: what is missing, and where to write it. **Probed
2026-08-31:** a teammate replied `FIRST` and went idle, its project lead sent
`SendMessage`, and the teammate re-engaged and replied `SECOND` 1.5 seconds
later, with its context intact. Same one-turn save, no hook, no marker, and
nothing that fires in a session crew is not running. §7 owns the check; §9.2
owns the nudge that follows it.

`SessionEnd` is unaffected and shipped in stage 5. Nothing else marks a
dead run, so it never depended on `TeammateIdle`.

---

## 14. Deviations from superpowers

Copied as-is, so it stays easy to re-sync: the `Interfaces` block, the
`Global Constraints` block, task right-sizing, the no-placeholders list, the
verification table, the adjudication procedure, the worktree cleanup guard,
and the debugging checklist in section 9.5.

The debugging checklist comes from `superpowers:systematic-debugging` at
plugin version 6.3.0, commit `b36e0829c6d0140e93cfef2ca599b1b07d4a7797`.
Re-sync against that file, not against a paraphrase of it.

Deliberately different:

| superpowers | crew | Why |
|---|---|---|
| Every stage stops for human approval; brainstorming has a hard gate | No gates. The project lead self-approves and records the decision. | The gates are the problem being removed |
| The spec review gate is the human's | The crew-owned plan review, which checks the approach and the charter's coverage, plus the council are the review (§15.185) | Independence without a stop |
| `writing-plans` offers an execution choice | The project lead picks the shape itself (section 9.1) | No prompt |
| `finishing-a-development-branch` presents a 3-option integration menu | Hardcoded to push and open a PR that is ready for review | Not autonomous merging; not a menu either |
| No cost policy beyond "promote after repeated fix rounds" | Per-package bands, a rubric, spend measured from the transcripts | Section 8 is a primary motive |
| SDD keeps a progress ledger | A record with an assumption trail, per-package state, and resume | Autonomy is only acceptable if auditable |
| Subagents throughout | Teammates for ICs, subagents for everything one-shot | Steering and attach |
| One plan, one branch | Goal → deliverables → packages | A goal too large for one PR |
| One worker per task | One IC per territory, several packages each | Agent-team guidance; fewer spawns |
| `systematic-debugging` Phase 3: one debugger forms one hypothesis at a time | More than one surviving hypothesis gets one minimal test each, in order of likelihood (section 9.5) | One test is cheaper than a council, and a refuted hypothesis costs one test |
| `systematic-debugging` Phase 4.5: after 3 failed fixes, "discuss with your human partner" | The fix-round breaker at two rounds (sections 9.2, 6, §15.175) | A later stop, reached by a rule instead of a conversation |
| `systematic-debugging` Phase 4 invokes the TDD and verification skills | Section 7 and `ic-contract.md` carry the equivalents | crew never invokes a superpowers skill (section 2) |
| `systematic-debugging` reads its human partner's wording for signs it is off track | The record: the evidence paths, the ruled-out list, and the council entry (section 9.5) | Nobody is watching a no-prompt run |
| Every superpowers workflow ends in a change | An investigation run can end at `diagnosis.md` with no change, as `work-complete` | A diagnosis is a deliverable |

---

## 15. Open questions

1. **Plugin name.** `crew`, with `/crew:project-lead` as the entry point.
   Rename now if another name reads better; it is cheap today and annoying
   later.
2. **Resolved: the spec critic is crew-owned.** `crew` is now distributed alone, which
   forces the decision the earlier draft deferred: the spec critic cannot
   depend on another plugin's agent. Stage 3, which builds the split critic,
   must also supply a crew-owned spec critic — its own agent definition,
   reviewing the spec on crew's own terms, with no dependency outside this
   plugin.

   Built 2026-08-30 (T2): `agents/spec-critic.md`, unnamed, opus at high
   effort, seven checks against the charter, no dependency outside crew. It
   reports and never edits, and its review lands at
   `reviews/spec-critic-r<n>.md`. Nothing dispatches it until stage 4.
3. **The spend ceiling value.** Unknowable until the first runs produce
   cost-per-package data. Start deliberately low and raise it.

   Decided 2026-08-31 (T4): the default is 2,000,000 tokens, set by
   `SKILL.md` step 1 (now "Take the goal", §15.71) when the principal names
   no ceiling. It is a
   placeholder chosen low on purpose, not a measurement. Raise it from the
   first runs' `spend.by_agent` totals.
4. **Whether the shared task list earns its launch flag.** It brings dependency
   blocking, at the cost of tool definitions in every agent's context. Measure
   once stage 5 runs.
5. **Territory count.** Guidance says 3-5 workers. Whether that holds for a
   repo this small is untested.
6. **How general crew's writing standard needs to be.** Resolved:
   `writing-standard.md` is crew's own, written directly for the container
   types this plugin's IC owns (five as of T10, §15.17) — the
   container-routing table, the reader-context section, the frontmatter
   block, the revise-down rule, and the final checklist. It is not split
   from, or a pointer into, any other repo's internal standard. `crew` keeps
   no copy of anything external and carries no repo-specific layer to strip
   out, so it can ship and sync on its own.
7. **Is a "parked" package ever recoverable?** §9.2's breaker (line 601-602)
   gives three outcomes — fix, park with recorded reasoning, or defer — but
   §10 (line 655-656) maps only "defer" to `abandoned` and calls `abandoned`
   terminal and never revived. Nothing says what state a "parked" package
   holds or whether it can later resume. If park also means `abandoned`, the
   state set needs no change; if a parked package can later resume, the state
   set needs a fourth, non-terminal value, and §10's transitions need it too.

   Decided 2026-08-29: park is `abandoned`. Park and defer land in the same
   state and differ only in the recorded reasoning. The state set does not
   change, and reviving parked work is what §10 already prescribes: a new
   package.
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
9. **`decisions.md` needs a `Models:` line for councils.** §6.1 requires
   recording which model a council used (lines 373-374), and council spend
   is logged (lines 376-377) with its field, `spend.council_tokens`, defined
   in `record-format.md` (lines 161, 187, 427). Today the model is recorded
   as free text inside the entry. `decisions.md` is
   already a labelled-line format, so the fix is one more labelled line —
   this belongs in stage 6, when councils exist and advocate-spend
   attribution is known. Do not add this field to `band-rubric.md` ahead of
   that; an unowned field name there would be the exact class of mismatch
   this document works to avoid.

   Decided 2026-09-02 (T8): `record-format.md` owns the field, in a new
   council-entry shape. A council entry carries four extra lines, not one —
   `Positions`, `Losing`, `Models` and `Spend`. `Models` is one value, not one
   per advocate, because every advocate in one council runs the same model.
   `band-rubric.md` names the line and points at the file that defines it.
10. **§12's "the workaround holds" row does not hold when the driving
    session is itself worktree-isolated.** Task 10's stage-2 run dispatched
    `crew:ic` from a headless `claude -p` session launched from inside this
    repo's own worktree-isolated checkout. Every `git` command that named
    another worktree — `git -C <path>`, a literal `cd <path> && git ...`,
    and `--git-dir`/`--work-tree` — was refused outright by the harness,
    independent of `--permission-mode` and of `dangerouslyDisableSandbox`.
    This blocked the exact operation §7's verification table requires
    (`git -C <worktree> log` and `diff`, line 498) and the exact operation
    §12's own row claims works ("a teammate can work, write, and commit
    there with no guard", line 731). That row's probe must have run from a
    session that was not itself worktree-isolated. Stage 5's full path
    (separate IC worktrees, §9.2) could not be exercised at all in this
    run for that reason; only the simple path (§9.1, one package on the
    current branch, no separate worktree) could be driven end to end. Any
    project lead session that itself runs inside a worktree — which is exactly how
    this project's own sessions are normally launched — needs a different
    verification mechanism than `git -C <ic-worktree>`, or needs to run
    unisolated.
11. **`--add-dir` widens file access but not `git commit`, and the two are
    separate failures.** Widening a headless IC's allowed directories with
    `--add-dir <worktree> --add-dir <record-root>` let `Read`/`Write`/`Edit`
    succeed against an assigned worktree outside the launch directory —
    confirmed by a modified test file actually landing on disk. It did not
    help the `git commit` failure in finding 12 below; that denial persists
    with or without `--add-dir`. A future project lead cannot treat these as one
    problem with one fix.
12. **`--permission-mode acceptEdits` does not cover `git commit` in
    headless mode, so no IC dispatch can commit its own work.** Both packages
    in this run reproduced this independently: `git status`, `git log`, `git
    diff`, and `git add` all ran; every `git commit` form — plain, `-m`,
    heredoc-quoted, with `dangerouslyDisableSandbox: true` — returned a denial
    with no human present to approve it. The literal acceptance command
    (`python`, as opposed to `python3`) hit the same denial pattern for one
    package. This means `ic-contract.md`'s Commit discipline ("Commit after
    every green step", line 66-70) cannot execute at all under this exact
    dispatch shape — not a corner case, the normal case. Both ICs behaved
    correctly: they did not fabricate a commit, did not retry indefinitely,
    and reported the block precisely (`BLOCKED` and `DONE_WITH_CONCERNS`). The
    project lead, played by hand, verified each staged diff against its brief
    and reviewer verdict and committed it directly — which is consistent with
    the project lead already owning integration commits (§9.3), but §9.2 step
    4 assumes the *IC* commits, and nothing in the design currently says the
    project lead must be ready to commit on an IC's behalf as the normal path
    rather than the exception.
13. **`ic-contract.md` has no branch for "I cannot write my report."** The
    first, full-path attempt at the code package (before this run pivoted
    to the simple path — see finding 10) hit a session whose sandbox
    permitted no writes at all into either the assigned worktree or the
    record root. The contract's own words are "Never go idle with no
    report on disk" (line 93-95), but this IC had no writable path to any
    disk location the contract names. It behaved correctly — it returned
    its full diagnosis as its final output instead of fabricating a file or
    silently stopping — but the contract does not anticipate this state.
    Recommend a documented fallback: when the record root is confirmed
    unwritable, the IC's final message *is* the report, and it must say so
    explicitly. Without this, §13.1's planned `TeammateIdle` hook — which
    checked for a report file on disk, not a message — would have rejected
    such an IC's idle forever, with no way for it to comply. The hook is now
    cut (§15.29), which removes the trap but not the need for the fallback:
    the project lead applies the same file check by hand (§7).
14. **No IC used `SendMessage` to reach a live project lead, and one attempt named
    a target that does not exist.** Design §6.2 gives an IC exactly one
    escalation path: "`SendMessage` the project lead... ICs never escalate to
    the human" (lines 427-429, 433). In this run's dispatch shape — a headless
    `claude -p` invocation using the `Agent` tool to spawn `crew:ic` or
    `crew:ic-instructions`, named or unnamed — neither IC had a reachable
    project lead to message. One tried `SendMessage` to an agent literally
    named `"project lead"` and got `No agent named "project lead" is
    reachable`; the other concluded up front that no `to` target existed for a
    live project lead session and skipped the attempt entirely, stating that
    assumption in its report instead. Both ICs then correctly wrote their
    concern into the report rather than stalling. This does not by itself
    disprove §6.2's mechanism for a genuinely interactive, long-lived project
    lead session (stage 4's actual build), but it means the mechanism has not
    been shown to work in any shape tested so far, and the fallback behavior
    it forces — write the concern into the report and proceed — is worth
    keeping as the documented default regardless of whether `SendMessage` ever
    works.
15. **A denied literal command can have a working substitute, and that is
    easy to miss.** One package's acceptance criterion named `python`
    literally; that exact invocation was denied in the headless session,
    while `python3` against the identical script ran and produced identical
    output. The IC noticed, named the substitution as an assumption, and
    the reviewer independently re-ran both forms to confirm they were
    behavior-identical before accepting. An IC that treated the one
    successful form as proof of general capability, without flagging the
    substitution, would have been trusting an environment quirk rather
    than its actual acceptance criterion.
16. **The dispatch mechanism's real cost is wall-clock opacity, not just
    token spend.** Driving one code package and one instruction package
    through plan → implement → report → review → lead-commit took eight
    separate headless `claude -p` invocations (one mechanism probe, two
    code-IC attempts, one code-package review, one chained
    instruction-IC-plus-review run, plus the retries the cwd-hazard and
    permission findings above forced) over roughly 45-50 minutes of wall
    clock. Every invocation had to be waited on from outside the session,
    because a headless `-p` process reports nothing until it exits — no
    partial progress, no indication of which step it is on. Stage 4 builds
    an autonomous loop directly on top of this primitive; its cost and
    timeout model needs to budget for that opacity per dispatch, not only
    for the token totals design §8 already tracks.
17. **A README is not one of `crew:ic-instructions`'s four container
    types.** §3.1 gives that specialist exactly four containers:
    `CLAUDE.md`, a `.claude/rules/` file, a `SKILL.md`, and an agent
    definition. Task 10 dispatched it on `plugins/crew/README.md` anyway,
    to dogfood the specialist, and its own package review flagged the
    mismatch: the README passed the acceptance checklist on the merits,
    but the checklist's container-choice item did not apply to it. Either
    the specialist's container list should grow to include a README and
    other reader-facing prose, or a README needs a different owner. This
    document does not decide which.

    **Decided 2026-09-02 by council** (§15.43), in the two halves the council
    forced:

    - **A README, and any reader-facing file that is a deliverable in its own
      right, goes to `crew:ic-instructions` as a fifth container type.** §3.1's
      own rule decides it: split an IC when the definition of done changes, not
      when the subject changes. The definition of done does not change — a
      written checklist verified by a reviewer, either way. One checklist item
      is skipped and the prose rules invert, and `writing-standard.md` already
      carries both branches in one file.
    - **A PR body, an issue and a comment stay with the project lead.** They
      are written after every package merges, out of `spec.md` and
      `decisions.md`, so they have no sibling to be disjoint from and nothing
      downstream consumes them. §5's dispatchability invariants cannot be met
      by them, and §9.3 already has the project lead write the PR body.

    T10 still owns the file alignment this implies, and one sub-question the
    council raised: a specialist named `ic-instructions` whose container list
    now includes non-instructions may need a different name.

    **Decided: the name stays.** T10 aligned §3.1, `agents/ic-instructions.md`
    and `writing-standard.md`'s README note with the council's decision above.
    A rename touches every dispatch pointer to `crew:ic-instructions`, and the
    name still fits four of the five containers. **This item is Decided.**
18. **Should an environmental block and a capability block get the same
    `BLOCKED` response?** `ic-contract.md`'s `BLOCKED` row directs the project
    lead to promote the package one band up, or stop the run at a breaker.
    Item 12 above is an environmental block — no human present to approve a
    `git commit` — not a capability gap, and promoting a band over it spends
    money climbing toward `deep` before any breaker fires. The run's own
    project lead deviated from that mandated response and committed the
    package on the IC's behalf instead of promoting it. Whether the `BLOCKED`
    row should split into an environmental case and a capability case is a
    design decision above this fix wave; this item does not decide it.

    Decided 2026-08-29: the causes split. A `BLOCKED` report names its
    cause, `capability` or `environment`. Capability promotes
    (`band-rubric.md`). Environment never does — the project lead fixes the
    environment or performs the blocked action itself, and item 23's
    pre-approval rules make that case rare. `ic-contract.md` and
    `band-rubric.md` carry the split.
19. **`lead` is reserved for a tier that does not exist yet.** Decided: the
    hierarchy is **lead → project leads → ICs**. What this plugin builds is a
    **project lead**. `lead` names the tier above it, which delegates to
    project leads and stays out of scope here (§1).

    Done: prose across this plugin says "project lead" throughout (184
    renamed uses), the entry point is `/crew:project-lead`, and its files
    moved to `skills/project-lead/`. The bare word `lead` now appears only
    where it means the tier above. `docs/implementation-plan.md`,
    `docs/stage-2-run/` and `docs/pr-body.md` keep the old wording — they are
    the frozen record of a run that happened under it.

    **The reservation is spent.** §15.70 put the tier in this plugin and T37
    built it as `/crew:lead` (§15.74). The naming rule below it does not
    change: `lead` means the top tier and nothing else, and the tier under it
    is written "project lead" in full.
20. **The agent-teams docs contradict five rows of §12, and settle two probes.**
    Read against `code.claude.com/docs/en/agent-teams` and `.../sub-agents`
    (fetched 2026-08-29, docs current to ~v2.1.234). §12's rows were probed
    2026-08-24 and some describe behaviour that has since changed or was
    never quite right. Corrections, each of which changes a design decision:

    a. **Teammates are gated on an experimental flag.** Agent teams are off
       by default and need `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` in
       settings `env` or the environment. With it unset, naming an agent does
       *not* produce a teammate — it launches an ordinary subagent. §3's
       naming rule ("a named agent becomes a teammate") therefore holds only
       when the flag is on, and nothing in this plugin currently checks it.

    b. **A teammate's output does reach the project lead.** §12 says it
       "never returns to the dispatcher". The docs say a teammate that
       finishes and goes idle "automatically notifies the lead and includes
       its final answer in the notification". It is not a parseable tool
       result, so the record is still the durable channel — but the stated
       reason for writing reports is wrong, and §3's naming rule rests on it.
       **T66 acted on this: every dispatch is named now (§15.97).**

    c. **Display mode needs no setup.** §12 requires iTerm2 + `it2`, tmux, or
       an explicit `teammateMode`. Since v2.1.179 the default is
       `in-process`, which works in any terminal. Split panes are the
       optional upgrade, and are unsupported in VS Code's terminal, Windows
       Terminal and Ghostty. §15.93 decides that the lead's tmux launch sets
       `--teammate-mode tmux` on every project lead it starts; T55 is the
       ticket that lands it.

    d. **An agent definition means different things by display mode.** For an
       in-process teammate the definition's body is *appended* to the default
       system prompt; for a split-pane teammate it *replaces* it. **That
       split-pane clause, and the last sentence of this item, are superseded by
       §15.89e:** on 2.1.268 both modes append, so `crew:ic` is the same agent
       in either one. A split-pane teammate also ignores the definition's
       `model`, and neither mode applies its `skills`. `crew:ic` is written as
       a whole system prompt, so it is a different agent in the two modes.
       **The `model` clause is also stale:** the docs for 2.1.270 now say a
       definition's `model` applies in both display modes. No crew run has
       confirmed it lands on a split-pane teammate yet; §15.93g names the
       check.

    e. **`CLAUDE_CODE_SUBAGENT_MODEL` outranks a spawn-time model.** The
       order is that variable, then the spawn prompt, then (in-process only)
       the definition's `model`, then the lead's model. Set to anything but
       `inherit` it silently flattens every band in §8. **The "in-process
       only" parenthetical is stale too, for the same reason as (d):** the
       docs for 2.1.270 say the definition's `model` applies at that step in
       both display modes, and §15.93g names the check that would confirm it.

    Two `PROBE PENDING` entries in §12 are now answered. **`TeammateIdle`
    exit 2 works** — the hook "runs when a teammate is about to go idle. Exit
    with code 2 to send feedback and keep the teammate working" — so §13.1's
    mechanism stands. §15.29 later probed it and found the block bounded: it
    holds for a number of refusals, then lets the teammate idle. **Native plan
    approval is not a review gate**: a
    teammate's plan request is approved in the lead's session "as soon as the
    request arrives, without the lead reviewing it". §9.2 step 3's fallback —
    plan to the record, wait for a message — is therefore the *only* way to
    get a reviewed plan gate, not a stopgap. Do not swap to native approval.

    Also newly relevant and not recorded anywhere: teammate permission
    prompts surface in the lead's session for a human to approve, which is
    the mechanism behind item 12's `git commit` denials; `/resume` does not
    restore in-process teammates, which §10.1 recovery must assume; and
    subagents nest three layers deep by default while teammates cannot nest
    at all (§15.21).
21. **A three-tier hierarchy cannot be nested teams. Decided: every tier
    boundary is a session boundary.** Teammates cannot spawn teammates ("no
    nested teams"), the lead is fixed for a session's lifetime, and a
    session has exactly one team. So project leads cannot be teammates of a
    lead *and* have IC teammates of their own. Worse, an in-process
    teammate's subagents are forced to the foreground, so a project-lead
    teammate could only run one IC at a time — which removes the
    parallelism §5 exists to provide. (Whether a split-pane teammate is
    likewise forced is not stated in the docs; unprobed.)

    Decided 2026-08-29: the hierarchy is one interactive session per
    project lead. The future lead is a session. Each project lead is its
    own session — exactly the thing this plugin already builds. ICs are
    that session's teammates on the full path, or its subagents on the
    simple path (§9.1). No file in this plugin changes shape for this;
    the decision is that none has to. Two alternatives were rejected:

    - **An all-subagent tree.** Subagents nest three deep by default
      (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`), so the shape fits the
      platform. But a subagent holds no conversation, and the working
      pattern this hierarchy serves splits the human's attention across
      tiers — most on the lead, some on project leads, a little on ICs.
      A project-lead subagent forecloses that middle share, and §9.1's
      own rule — mechanism follows the need for a conversation — already
      names the reason.
    - **A workflow script.** The documented pattern for large parallel
      fan-out, but the script decides what runs, not a conversation. The
      same §9.1 rule puts every tier above the ICs out of its reach.

    The channel between a lead and its project leads exists now:
    cross-session messaging (`code.claude.com/docs/en/cross-session-messaging`,
    v2.1.224+, fetched 2026-08-29). Local sessions on one machine discover
    each other with `ListAgents` and message each other with `SendMessage`,
    over per-session sockets. §12 predates this capability and does not
    record it. The durable interface between tiers stays the record (§4):
    a lost message costs latency, never correctness — the same rule that
    already governs project-lead-to-IC messages, applied one tier up.
22. **What stage 4 must build so a lead tier can attach later.** The lead
    tier stays out of scope (§1), and building it before the project-lead
    loop exists would stack a new tier on a stub. But the project lead is
    the tier a future lead will drive, so its entry points are the
    interface. Three requirements, each cheap now and expensive to
    retrofit:

    a. **Accept a written charter, not only a goal string.**
       `/crew:project-lead <goal>` covers a human's hand-off. A lead hands
       off a charter it already wrote. Stage 4's skill takes either form:
       a goal string it expands into `charter.md`, or a path to a charter
       file it adopts as `charter.md` unchanged.

    b. **Escalate to the principal, not to "the human".** The escalation
       ladder is already tier-recursive: an IC escalates to its project
       lead, which answers what it can and escalates the rest upward
       (§6.2). Generalize the top rung: a project lead escalates to
       whoever handed it the goal — today the human in its session, later
       the lead by cross-session message. Stage 6's escalation format must
       not hard-code the human as the only principal.

    c. **A project-lead session must be spawnable by rule.** It runs
       interactive, because `claude -p` cannot spawn teammates (§12). It
       launches outside any worktree, or §15.10's refusals block IC
       verification. Its permissions are pre-approved, or the first prompt
       stalls a session nobody watches (§15.20, item 12) — item 23 gives
       the verified mechanism. A human obeys these three rules by hand
       today; a lead automates the same three rules later, for example
       with `tmux new-window 'claude ...'`. **There is a fourth rule, found
       by the T36 probe: the directory must already be trusted.** §15.72a
       owns it — a session launched into an untrusted directory stops on the
       folder-trust dialog before it registers, so nothing can list it or
       message it.

    Until a lead exists, the human is the lead: they hold the portfolio,
    write or approve charters, and answer escalations. That is the target
    division of attention already, minus the automation. **T37 built the
    lead** and §15.74 records what it decided, this item's fourth rule
    included.
23. **Items 10-12 dissolve under the right idiom and allow rules — probed.**
    Probed 2026-08-29 on Claude Code 2.1.251: nested headless `claude -p`
    dispatches in a linux container, against a scratch repo with a linked
    worktree, each result verified with `git log` rather than the inner
    model's claim. Cross-checked against `permissions.md`,
    `permission-modes.md`, `worktrees.md`, and `hooks-guide.md` (fetched
    the same day). Six findings:

    a. **Item 12's commit denial is a missing allow rule, not a wall.**
       `acceptEdits` auto-approves only file edits plus `mkdir`, `touch`,
       `rm`, `rmdir`, `mv`, `cp`, `sed` — never `git commit`. Headless, a
       call that would prompt is denied instead. With one rule —
       `--allowedTools "Bash(git commit:*)"` — the probe committed.
    b. **A cd-before-git guard denies every `cd <path> && git ...`
       headless, allow rules or not** — including read-only
       `cd <wt> && git status` under broad `Bash(cd:*)` plus `Bash(git:*)`
       rules. The denial text names the reason: a `cd` before git can
       execute untrusted hooks from the target directory. This made the
       old worktree rule — every command carries `cd <worktree> &&` —
       unrunnable unattended for git. `ic-contract.md` now splits the
       idiom: `git -C <worktree>` for git, the `cd` prefix for everything
       else. Compound non-git commands are safe: the matcher splits on
       shell operators and checks each part against its own rule.
    c. **A path-scoped rule is the sanctioned pre-approval.**
       `--allowedTools "Bash(git -C <worktree> *)"` — the exact worktree
       path, wildcard after — let the probe commit into that worktree on
       its branch, unattended. A wildcard before the subcommand
       (`Bash(git -C * commit *)`) also matched but draws a startup
       warning naming `-c`/`--exec-path` injection. So a dispatch can
       grant one IC git rights over exactly its own worktree.
    d. **Headless `-p` does not load the project's `.claude/settings.json`**
       (untrusted workspace). User settings, managed settings,
       `--settings`, and `--allowedTools` still apply. An interactive
       session — stage 4-5's shape, teammate prompts included — honors
       repo settings. So pre-approval travels with the spawn: per-dispatch
       `--allowedTools` for a headless IC, repo settings for a run inside
       an interactive project-lead session.
    e. **Item 11 confirmed from the docs side.** `--add-dir` widens file
       tools and the file commands Claude Code recognizes (`cat`, `head`,
       `tail`, `sed`). Git is an arbitrary subprocess, outside that
       system. The two failures are two systems, as item 11 suspected.
    f. **Item 10 narrows to isolation, not location.** The docs document
       git isolation for sessions in Claude Code's own worktree isolation:
       no `git -C`, `--git-dir`, `GIT_DIR`/`GIT_WORK_TREE`, or cd-into
       reaching the main checkout or siblings. A plain session whose cwd
       merely sits in a linked worktree is not in that state: the probe
       read and committed into the sibling checkout under a broad allow
       rule. Item 22c's launch rule — unisolated — stands and is
       sufficient.

    Two limits on these probes: the container ran as root, so
    `bypassPermissions` stayed untested — and unwanted anyway; and no
    probe covered an interactive session, where the same guard in (b)
    surfaces as a prompt a human can approve. The zero-prompt goal makes
    the idiom split right regardless.

24. **The deliverable reviewer works from the split, not from the diff
    alone — validated 2026-08-30 (T3).** `agents/deliverable-reviewer.md`
    is built: unnamed, opus at high effort, `Read Glob Grep Bash`. It
    keeps the package reviewer's posture — report never fix, `git -C
    <worktree>` for git, the same two verdict lines — and takes five
    inputs: `spec.md`, `split.md`, the worktree and base ref, the merged
    diff, and the accepted package reviews.

    A hand dispatch over a seeded two-package deliverable found all seven
    planted flaws and split one of them correctly into two: a dropped
    spec criterion, two ends of one broken seam (a keyword argument the
    producer never took, and a dataclass indexed as a dict), a version
    skew across two project-lead-owned shared files, an edit to a file
    the global constraints put out of scope, a stray scratch file, the
    merged suite failing, and a debug print. It returned `Verdict: fix
    round needed` with a critical count. The dispatch was repeated
    against the corrected agent body after review, over the same seeded
    deliverable, and returned the same seven criticals and the same
    verdict.

    What the run showed: four of the seven checks read the record, not
    the diff. Spec coverage needs `spec.md`. The seam check reads the
    `Produces`/`Consumes` pair at both ends in `split.md`. The
    shared-file check needs the split's list of project-lead-owned
    files, and the scope-leak check subtracts the union of the
    `file_set`s plus that list from the diff's file list. Only three
    findings were reachable from the diff alone: the debug print, the
    failing suite, and the stray scratch file — and the scratch file
    only through the PR-readiness check, not the scope-leak check that
    reported it. So the project lead sends the record with the diff.

    Both ICs reported their acceptance test passing, and both were
    telling the truth — each suite was written against a different idea
    of `load_config`. Only the merged run exposed it. That is the case
    §9.3's per-merge test run exists for, and the reason this reviewer
    re-runs the suite itself instead of reading the package reviews.

    A third dispatch measured the other direction: the same deliverable
    with every seeded flaw repaired. It returned `Verdict: accepted` and
    a critical count of zero, so the seven checks do not invent a
    blocker. It still reported one `[Concern]` — the consuming package
    never handles the error the producing package's contract says it
    raises, so a missing file exits the cli with a traceback. Each end
    is correct alone, which is why neither package reviewer could see
    it. That is the class of defect this reviewer exists for.

    The first attempt at that clean run did not come back accepted, and
    the reason is worth keeping: the repaired deliverable carried a
    test that asserted nothing. It set the environment variable, called
    the entry point, and checked only the return code, which was the
    same either way. The reviewer called it `[Critical]` against the
    spec criterion the test claimed to prove. A criterion is met by a
    test that can fail, not by a test that passes — so this reviewer
    reads the test body, and a green suite is not evidence on its own.
    The run also caught that the branch under review was not the branch
    `split.md` names.
25. **The simple path needs three rules the full path does not — built
    2026-08-31 (T4).** `skills/project-lead/SKILL.md` now carries the
    stage-4 loop: charter, scout, spec, spec critic, one package, package
    review, fix rounds, integration, deliverable review, draft PR. Writing
    it forced three decisions the design had not stated.

    a. **The plan gate is two dispatches on the simple path.** §9.2 step 3
       has the IC write its plan and wait for the project lead's go-ahead
       by message. A subagent has no message channel — ending its turn is
       the only wait it can perform. So the first dispatch writes
       `plans/<id>.md` and stops, the project lead reads it and sets
       `plan_approved_at`, and a second dispatch implements it and is told
       to read the plan first. `ic-contract.md`'s plan gate carries this
       branch. The full path keeps the message form, because a teammate
       does have the channel.

    b. **The simple path still writes `split.md`, and still runs the
       deliverable reviewer.** §9.1 skips the critic, the merge and the
       cleanup, but item 24 showed four of the deliverable reviewer's
       seven checks read `split.md` and `spec.md` rather than the diff.
       The project lead also edits the shared files itself at integration
       (§9.3), and no package reviewer ever sees those edits. So one
       package is not a reason to skip either one.

    c. **Two caps the design left open.** A spec that keeps failing its
       critic loops forever, so `SKILL.md` caps re-specs at three and then
       escalates. Fix rounds already had §9.2's cap of five. Neither cap is
       measured; both are placeholders, like the spend ceiling in item 3.

    A code review over the finished loop then found eight defects a
    reading of the design had missed, and every one was a control-flow gap
    rather than a wrong rule: the bounded-edit route skipped the branch it
    then tried to push; the deliverable never passed through `in-flight`,
    so every simple-path record was invalid against its own state machine;
    the deliverable reviewer got the pre-integration diff, which omits the
    shared-file edits its check 3 exists to read; the fix-round loop had no
    return edge and no exit; the package reviewer got one of the five
    inputs its own definition demands; the plan gate read a file that
    item 26b says is usually never written; and the spend rule said to
    write `measured: true` for a number that item 26d says never arrives.
    All eight are fixed. The lesson worth keeping: a loop written as prose
    hides a missing edge the way a diagram does not, and the checks that
    caught these were "follow the arrow and see where it lands", not "is
    this rule right".

    A fourth decision was not needed: routing, the escalation triggers and
    spend counting moved into a fifth reference,
    `skills/project-lead/references/autonomy-contract.md`, because
    `SKILL.md` would otherwise pass the writing standard's 200-line limit.
    That file owns §6 and §8's spend rules; nothing else copies them.
26. **The first simple-path run: four environment findings and one
    contract that held — 2026-08-31 (T4).** `/crew:project-lead`'s simple
    path was exercised end to end by hand, on a real backlog goal (T13's
    researcher agent), driving every agent through nested headless
    `claude -p` dispatches. The run reached a draft PR. Five agent
    dispatches, one re-dispatch, zero fix rounds, zero escalations.

    a. **A dispatch must carry the record root, and reading it is a
       separate grant from writing it.** The record lives at
       `~/.claude/crew/<goal-slug>/`, outside the launch directory, so
       the first `crew:spec-critic` dispatch could not read its own
       inputs and correctly refused to review — "Cannot verify from spec"
       against all eight checks, rather than a guess. `--add-dir
       <record-root>` fixed the reads. It did not fix the writes.

    b. **An IC cannot write into the record root at all under `~/.claude`.**
       Both IC dispatches were denied every write to `plans/` and
       `reports/`, with `--permission-mode acceptEdits`, with
       `--allowedTools Write`, with `--add-dir`, and with the sandbox
       override. The second denial named its reason: the path is treated
       as a **sensitive file**, because it sits under a dotfile directory
       in the user's home. This is not item 11's `--add-dir` gap and not
       item 12's `git commit` gap — it is a third, separate mechanism, and
       no allow rule tested here defeats it. Design §4 puts the record
       outside the target repo on purpose, so the two requirements
       collide. Whoever builds T6 must either find the grant that covers
       a sensitive path, or move the record somewhere that is not one.

    c. **`ic-contract.md`'s denied-record-root fallback earned its
       place.** Written for item 13, it was used twice in one run, by two
       fresh ICs with no shared context. Each returned its plan or report
       as its final message, said so in the first line, and named the
       denied path. Neither fabricated a file and neither stopped
       silently. The project lead transcribed both into the record and
       verified the report's git claims before any review ran. A design
       branch written for a case that had happened once is now a branch
       that carries the normal case in this environment.

    d. **Spend cannot be measured through a nested headless dispatch.**
       Design §8 reads `total_tokens` off each subagent's completion
       notification. A nested `claude -p` process returns only its final
       text, so not one of the five agents reported a number, and
       `state.json` marks every one unmeasured. §8 assumes the project
       lead spawns its subagents directly — true for the real interactive
       shape, false for every probe run so far. The ceiling has never
       actually been exercised.

    What the run also showed, on the loop rather than the environment:
    the plan gate works as two dispatches; the deliverable reviewer found
    three project-lead-owned files stale that no package reviewer could
    have seen (`CLAUDE.md`'s agent count, a silent ticket status, a
    README table), which is check 3 doing exactly its job; and the
    adjudication step earned its keep, because one of that reviewer's
    five findings was wrong and was pushed back on with a §12 citation
    rather than fixed.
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

28. **The review-output convention gets a fifth reference — decided 2026-08-31
    (T15).** Item 27's audit found the four review agents each holding a full
    copy of one findings convention, owned by no file in `CLAUDE.md`'s
    Authority list. `skills/project-lead/references/review-output.md` now owns
    it: the three severity tags, the `Cannot verify` escape, the
    report-never-fix rule, the no-`SendMessage` return path, and the shape of
    the two verdict lines.

    Each agent keeps its own two verdict strings inline — `ready to split`,
    `dispatchable`, `accepted`, and their opposites. Those strings are
    agent-specific, so each is still stated once, and the project lead parses
    them. The failure the reference buys off is drift, which had already
    happened three times.

    The project lead injects the reference **whole** into every review dispatch
    (`SKILL.md` steps 4, 10 and 13), the idiom step 8 already uses for
    `ic-contract.md`. A path was the first design and is wrong: a review agent's
    cwd is the target repo, so a plugin-relative path resolves to nothing on
    every run against a repo other than `crew`, and all four agents would then
    invent their own severity tags under the project lead's `[Critical]` gate.
    `agents/ic-instructions.md`'s path idiom works because its reference is a
    quality standard, not a parsed contract.

    One rule is deliberately stated twice. `crew:package-reviewer` and
    `crew:deliverable-reviewer` hold `Bash`, so each restates "never edit a
    file" in its own body as well. The reference owns the rule; the inline copy
    is a guard on a capability that can change the tree under review. A
    duplicated sentence is the cheaper failure.

    **Verified by dispatch, 2026-08-31.** `crew:spec-critic` was hand-dispatched
    twice against the same fixture — a spec with five seeded flaws — through
    `claude -p --plugin-dir`, with the fixture as cwd so the agent ran outside
    the plugin, the condition a path would have failed in.

    With the reference injected, the agent named every seeded flaw, tagged each
    finding `[Critical]`, `[Concern]` or `[Nit]`, wrote `Cannot verify from the
    checkout` with the source named, and closed with the two verdict lines and
    `Critical count: 4`.

    Without it, the agent said in its first line that its prompt did not carry
    the convention, then improvised: it invented `[Note]` for the third tag and
    tagged a check that passed, which the reference forbids. `[Critical]` and
    `[Concern]` survived, and so did both verdict lines, so the project lead's
    gate still keys on tags that mean what it thinks. That is the predicted
    degradation, measured rather than reasoned. The fix is not a fourth copy of
    the tag list in each agent — that is the drift this item removes. The
    injection is the project lead's job, and `SKILL.md` steps 4, 10 and 13 say
    so.

    The three drifts item 27 named are gone. Two resolved by moving the rule
    into the new reference: the `[Concern]` definition is now
    "likely to cause a problem" everywhere, and the `Cannot verify` line now
    governs a *check* and names the source it lacked. The third was a real
    error, not just a wording split: `split-critic.md` listed "test helpers,
    snapshots" among the shared files, which would have handed the project lead
    files that belong to a package. §5 owns the shared-file list, and check 1
    now cites §5 and says plainly that a test helper two packages both touch is
    a collision inside the split, not a project-lead file.

    Left open on purpose: `agents/researcher.md` accepting `medium-high` as a
    confidence value (item 27's other note). It is not a duplication, so T15
    does not carry it.
29. **`TeammateIdle`: exit 2 blocks the idle, and only the harness's own cap
    ends the loop — probed 2026-08-31 (T5), corrected the same day by an
    audit.** The probe ran on Claude Code 2.1.252, in an
    interactive session inside `tmux` with
    `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`. A temporary hook dumped its
    stdin, wrote `crew probe: refusing idle` to stderr, and exited 2. One
    teammate, `probe-bot`, was spawned with one instruction: reply `READY` and
    stop. The registration was removed as soon as the run ended.

    The three questions, answered:

    1. **Exit 2 does block the idle.** `probe-bot` replied `READY`, tried to
       idle, and was re-invoked instead. The hook fired 11 times between
       21:53:53Z and 21:54:20Z.
    2. **The stderr line reaches the teammate, word for word, inside a wrapper
       the harness writes.** The IC receives
       `TeammateIdle hook feedback:` on one line, then
       `[<path to the hook script>]: <the stderr>`. Two consequences: crew's
       stderr need not say a hook is blocking, because the harness already
       said so; and the hook's own script path is shown to the IC. The
       teammate's transcript carries the refusal 11 times, once per firing.
    3. **The payload names the idling teammate.** Every dump carried
       `teammate_name` (`probe-bot`), `team_name` (`session-<parent sid>`),
       `session_id`, `cwd`, `transcript_path`, `permission_mode` and
       `prompt_id`. The fail-open fallback in §13.1 stays as a guard, but the
       scoping rule it protects is buildable as designed: name the teammate,
       find its package, read its report file.

       Two traps in that payload. `team_name` is marked deprecated in the
       2.1.252 schema — key nothing on it. And `transcript_path` names the
       **parent** session's transcript, not the teammate's: the IC's own turns
       live in `<parent transcript dir>/subagents/agent-a<name>-<hash>.jsonl`,
       a path the payload never gives. A hook cannot read the idling IC's
       conversation.

       The published hook documentation is wrong for this event in 2.1.252. It
       lists `agent_type` as the only event-specific field and omits
       `teammate_name`. The observed payload carries no `agent_type`, and the
       binary's schema marks `teammate_name` required. Believe the probe.

    **The finding that changes the design, and the correction that changes it
    again.** The probe saw 11 refusals in 27 seconds and then an idle, and
    concluded the block is bounded. That conclusion was wrong. An audit the
    same day found the mechanism in the 2.1.252 binary: a cap on *consecutive*
    blocks, shared by `Stop`, `SubagentStop`, `TaskCompleted` and
    `TeammateIdle` — `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP??8`, overriding on the
    ninth, counted in `stopHookBlockingCount`, and **reset to zero on any tool
    call**. The observed 11 is 2 blocks, then `probe-bot` made a tool call
    which reset the counter, then 9 more. The refusals speeding up from 6
    seconds to 1 is not a backoff either — `probe-bot`'s replies simply got
    shorter, ending as the bare word `READY.`

    So the block is bounded only for a teammate that does nothing but emit
    text. **A real IC that answers a refusal by running a test or reading a
    file resets the counter every round, and the loop never ends by itself.**
    Nothing in the documentation carries this cap, and an undocumented
    implementation detail can change between versions. Crew must not depend on
    it in either direction.

    **Decided 2026-08-31: the hook is cut.** The probe proved the mechanism
    works and then priced it, and it does not pay. Its whole value was one
    saved dispatch, because §7 already catches an IC that idles with no report.
    Against that: a blocking hook in every session on the machine, five guard
    rules, a refusal counter needing a new record file with its own lifecycle,
    published documentation that is wrong for this event, a deprecated field in
    the payload, and a failure crew has never observed. The cap finding makes
    it worse, not better — with the harness bound gone for any working IC, a
    bug in crew's own counter holds a teammate in a loop with nothing to stop
    it. §13.1 carries the decision and what replaces it.

    **The replacement, probed the same day.** A project lead can re-engage an
    idle teammate with one message. `nudge-bot` replied `FIRST` and went idle
    at 00:34:11Z; its project lead sent `SendMessage` at 00:34:18Z; the
    teammate re-engaged and replied `SECOND` at 00:34:19Z, with its context
    intact. One message, 1.5 seconds, and the same one-turn save the hook was
    built for — without a hook that fires in sessions crew is not running.

    Two things this probe leaves for whoever builds §9.2's idle handling. The
    project lead must notice the idle, which it does today only when it reads
    the idle notification, so the nudge belongs beside its §7 verification, not
    in a separate watcher. And a nudge can be ignored just like a refusal: cap
    it at one per dispatch, and let §7 fail the package if the second idle is
    still empty.

    Two details worth keeping even though the hook is gone, because any future
    hook meets them. `team_name` is deprecated in the payload. And an IC
    blocked by a hook rather than a reviewer has no rule in `ic-contract.md`
    telling it what to do — `probe-bot` asked its project lead to remove the
    hook, and the project lead refused because the config belonged to another
    session. That was judgment, not instruction.
30. **The full path is written — five decisions the design had not stated,
    2026-09-01 (T6).** `skills/project-lead/references/full-path.md` carries
    the loop for a deliverable with more than one package: launch conditions,
    the split critic, worktrees, named IC teammates, the plan gate by
    message, per-package squash merges with a suite run each, promotion,
    cleanup and `--resume` recovery. `SKILL.md` branches to it at step 5 and
    keeps the simple path in its own steps 6 to 14. Writing it forced five
    decisions.

    a. **The full path is a sixth reference, not more `SKILL.md`.** The body
       was already at the writing standard's 200-line cap, and the full path
       is longer than the simple path it replaces. Splitting it also matches
       how it runs: a simple-path run never reads it. Trimming `SKILL.md`
       back under the cap removed three rules it stated twice — the `BLOCKED`
       promotion rule (`band-rubric.md` owns it), the council row
       (`autonomy-contract.md` owns it), and the draft-PR step, which
       `full-path.md` now points at rather than repeats.

       It bends the writing standard's reference-depth check, which says no
       reference points to a second reference. `full-path.md` names
       `record-format.md`, `band-rubric.md` and `ic-contract.md` as owners of
       rules it will not restate. That is the existing idiom, not a new
       exception — `band-rubric.md` already names `ic-contract.md`'s
       `BLOCKED` row and `record-format.md`'s `band_history` row the same
       way. The check bars a reader hop the file cannot avoid; naming the
       owner of a rule the project lead has already read at step 1 is not
       one.

    b. **Withdrawn — a full-path IC writes to the record root, like every
       other IC.** This item first routed the IC's plan and report to a
       `.crew/` directory inside its worktree, to dodge item 26b's
       sensitive-path denial. Item 31 probed the denial and it did not
       reproduce, so the detour bought nothing and cost a copy hop. Its
       stated reason was also wrong: it claimed a teammate's final message
       has no reader, when §12 only says the message is not a parseable tool
       result. It still arrives, in the idle notification, which item 31c
       confirms. The `ic-contract.md` fallback therefore covers both paths,
       and one write location serves both.

    c. **Withdrawn with (b), and it would not have worked.** The plan was to
       hide `.crew/` in the worktree's `.git/info/exclude`. A linked
       worktree's `.git` is a **file**, not a directory, so that path cannot
       be appended to at all; and git reads exclude patterns from
       `$GIT_COMMON_DIR/info/exclude`, so a pattern written to the
       per-worktree git dir is never consulted. Verified three ways in a
       scratch repo on 2026-09-01. The lesson is narrow and worth keeping: a
       command written from memory about worktree internals is a claim like
       any other, and this one shipped in a first draft unrun.

    d. **Superseded by §15.37f — the root moved out of the target repo.**
       This item put worktrees at
       `<repo>/.claude/worktrees/crew/<goal-slug>/<territory-slug>`, and the
       hazard it names in its last sentence is the one that fired on the first
       repo tried (§15.35b). The root is now `<record-root>/worktrees`. The
       reasoning below stands except for the location it chose.
       `record-format.md` previously showed `~/.claude/worktrees/crew/<name>`,
       which item 26b's sensitive-path finding makes suspect for the same
       reason it blocks the record root, and which has no goal segment to keep
       two concurrent goals apart. A repo-local root is proven writable — this
       repo's own sessions run in one — and git omits a registered worktree
       from its parent's `git status`, so nothing there reads as untracked
       work. The one hazard is a test runner that walks the directory;
       `full-path.md` step 3 says to move the root out of the repo and record
       why when that happens.

    e. **Launch conditions are a step, not a preamble.** Three of the four —
       the teams flag, an unisolated session, a working display mode — cannot
       be fixed once a run is under way, and the fourth, the permission
       grants, is configuration the project lead may not write for itself
       (§15.12, §15.20). So `full-path.md` step 0 checks all four and
       escalates, and `autonomy-contract.md`'s trigger 7 changed from "the
       full path is not built" to a missing launch condition. (§15.76
       renumbered that trigger to 6.)

    **Not yet exercised.** T6's "Done when" is a real multi-package run with
    a forced fix round and a kill-and-resume, and that needs an interactive,
    unisolated session with the teams flag. The session that wrote this was
    worktree-isolated, which item 10 already names as the one shape that
    cannot drive the full path. T6 stays open until the run happens. Item 31
    probed the environment the run needs and corrected (b) and (c) before any
    run; what stays unprobed is the loop itself, and the plan-approval
    question §12 has listed as pending since stage 3 — the full path is the
    first place an IC has a message channel to be gated on, so it is the
    first place that probe can run.
31. **The full-path environment probe: nothing was denied, and two of T6's
    own rules were wrong — 2026-09-01.** One teammate, `probe-ic`, spawned
    from `crew:ic` at sonnet by an interactive session on Claude Code 2.1.257
    with `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`, inside tmux, in a throwaway
    worktree. It was told to attempt four things and to record rather than
    work around each failure. Nothing failed. Five findings.

    a. **Under an auto-approving permission mode the grant set is empty.**
       Not one permission prompt surfaced in the driving session while the
       teammate worked — not for its writes, not for `git -C <worktree>
       status`, not for its commit. §15.12's hazard is real, and a
       classifier that answers prompts removes it as completely as a
       pre-approved allow list does. So the requirement is a property, not a
       mechanism: nothing in the run stops for a human. The probe yields no
       grant strings, because none were ever requested — a run that means to
       satisfy the property with settings instead still needs its list built
       some other way.

       **Crew cannot detect which mechanism is in play, and does not try.** A
       session cannot read its own permission mode, and the only direct probe
       — issue a command that would prompt — fails by stalling, which is the
       outcome the check exists to avoid. So the property is a launch
       requirement named in the README, owned by whoever starts the run, and
       `full-path.md` step 0 lists it apart from the three conditions the
       project lead can actually verify. The project lead's own defence is to
       fail fast: if the first dispatch stalls, escalate as an `environment`
       block rather than spawning the remaining territories behind it.

       Nothing else in either path branches on permission mode, so this is
       the only place it enters the design.

    b. **Item 26b does not reproduce for an interactive teammate.** The write
       to `~/.claude/crew/probe-t6/reports/probe.md` was allowed, and the
       agent created the missing `reports/` directory on the way. Item 26b's
       denial came from a nested headless `claude -p` dispatch, so it is a
       property of that shape and not of the path. The record root is
       writable from the shape stage 5 actually uses, which is what withdrew
       item 30b.

    c. **A teammate's final answer does reach the project lead.** It arrived
       in full, as prose in the idle notification, exactly as §12 and
       `CLAUDE.md` describe — not a parseable tool result, but readable.
       `ic-contract.md`'s "your final message is your report" fallback
       therefore has a reader on both paths. Item 30b claimed otherwise and
       was wrong.

    d. **`git -C <worktree>` commits unattended from a teammate.** Confirms
       §15.23c from the interactive side, which the container probe could not
       reach. The idiom split in `ic-contract.md` — `git -C` for git, a `cd`
       prefix for everything else — needs no change.

    e. **A worktree cannot carry its own `info/exclude`.** The probe caught
       T6's step 3 command as unrunnable, and a scratch-repo test confirmed
       it three ways: a linked worktree's `.git` is a file, so
       `<worktree>/.git/info/exclude` is not a writable path; a pattern
       written to `$GIT_DIR/info/exclude` under `.git/worktrees/<name>` is
       never consulted; only `$GIT_COMMON_DIR/info/exclude` — the shared
       `.git/info/exclude` — takes effect, and it applies to every worktree
       of that repo. Withdrawing item 30c removed the need, but the fact
       stands for anything later that wants to hide a file inside one
       worktree.

    The probe is not the T6 exercise. It proves the environment a full-path
    run needs, not the loop that runs in it.
32. **A project lead in plan mode plans instead of dispatching — observed
    2026-09-01, at the T6 exercise launch.** The skill loaded, read its own
    step 1, and said: "Plan mode is on, so I'll research and plan first rather
    than dispatching the crew loop." The operator switched the session to auto
    mode a moment later and the run proceeded normally, so **what the run
    would have produced was never seen.** What is established is narrower than
    it first looked, and worth keeping at that size.

    a. **The project lead can detect plan mode, and acts on it unprompted.**
    Unlike permission mode (§15.31a), which a session cannot read at all, this
    one reported its own mode before anyone asked and correctly changed what
    it was going to do. That makes plan mode a check the project lead can
    genuinely perform, which is why `SKILL.md` step 1 now tells it to stop and
    say so rather than plan.

    b. **It applies to both paths**, so the rule belongs in `SKILL.md` step 1
    and not beside `full-path.md` step 0's teammate conditions. Plan mode
    forbids the writes and the spawns that every step of either path is made
    of.

    c. **The risk, not yet observed:** a condition that degrades into "asks
    you for approval" produces no error and a plausible plan, so it reads as
    the product working correctly — in exactly the runs meant to prove no
    approval was needed. This is why the rule is worth having even though the
    failure was cut short. Do not cite it as a measured outcome.

    A first draft of this item claimed the run "stopped before it dispatched
    anything" and described what it produced instead. Neither was observed;
    both were inferred from one line of transcript caught while the operator
    was mid-switch. The lesson generalizes past this item: a finding written
    from a live pane is a claim like any other, and the pane is not a
    completed run.
33. **The first simple-path run against a repo with a real test suite —
    2026-09-01, `convert-keys-js`.** Run as the setup for T6's exercise, from
    an interactive session in auto mode. It reached a draft PR
    (jerridan/convert-keys-js#6) with no escalation and no fix round: charter,
    scout, spec, spec critic, split, branch, plan gate, IC, package review,
    integration, deliverable review, PR. Every prior run had been against
    crew itself, which has no suite, so several rules were executing for the
    first time.

    a. **Spend was measured in full, for the first time.** All six agents
       reported `total_tokens` with `measured: true`, totalling 227,766
       against the 2,000,000 ceiling. Item 26d recorded that spend cannot be
       measured through a nested headless dispatch; this run shows that gap
       belongs to that shape and not to §8. A project lead that spawns its own
       subagents gets the number §8 assumes. This is also the first real
       datum for item 3's placeholder ceiling: one small simple-path run costs
       roughly 230k, so 2,000,000 buys about eight or nine of them.

    b. **An acceptance criterion can be green without covering the work.**
       `yarn check-types` exits 0, and `tsconfig.json` sets
       `"files": ["src/index.ts"]`, so it type-checks only the graph reachable
       from the barrel. Until the project lead added the export lines at
       integration, the two new modules were unreachable and that pass was
       vacuous — ts-jest was doing the real checking. The project lead noticed
       unprompted, recorded the limit in its package-review adjudication, and
       deferred the meaningful run to after the index edit. §7 says a green
       run only proves the tree it ran on. The sharper form this run found:
       a green run may not have read your files at all, and nothing in the
       output says so. Worth carrying into any acceptance criterion that
       names a type-check, a lint or a coverage gate over a file list.

    c. **`<path>` had no owner.** `SKILL.md` step 10 and `full-path.md` step 7
       both said to write the review diff to `<path>`, and no file said where.
       The project lead invented `diff-converters-r0.patch` at the record
       root. Sensible, but every run would invent its own name and a later
       round could overwrite the diff an earlier review actually read.
       `record-format.md` now owns a fourth output directory, `diffs/`, with
       `diffs/<id>-r<n>.patch` and `diffs/<deliverable-id>-final.patch`. This
       is a T4 defect that only appears against a repo whose diff is worth
       writing down.

    d. **The project lead read the target repo's conventions instead of
       crew's.** It updated `package.json`'s `description`, put the entries
       under the CHANGELOG's `Added` heading, and left `version` at 1.1.0 —
       correct for a Keep a Changelog repo that bumps at release. Crew's own
       `CLAUDE.md` requires a version bump on every content change, and none
       of that leaked into someone else's project.

    e. **The reviewers cleared a pre-existing bug rather than charging it.**
       `require('dist/index.js')` throws `ReferenceError: self is not
       defined`. The deliverable reviewer reproduced it at base `d744e8a` in
       an isolated worktree, listed it under observations it explicitly did
       not raise as findings, and the project lead named it in the PR body
       instead of fixing it. That is a real bug in the published package and
       is out of this goal's scope.

    **What it did not test.** The goal was picked to split into two packages
    and did not: both converters must register in `src/utils/ConvertKey.ts`,
    so their file sets could not be disjoint, and §5's merge rule correctly
    collapsed them into one. That was a flaw in the goal, not in the
    decomposition — but it means this run exercised the simple path, and T6's
    full path is still unexercised. A goal that splits in this repo needs one
    code package and one package outside `src/`, because every converter
    funnels through the same registry and the same barrel.
34. **Branch names collided between two runs in one repo — 2026-09-01.** The
    first `convert-keys-js` run created `crew/deliverable-1`. Deliverable ids
    restart at 1 in every run, so the next run in the same repo would generate
    the same name and fail at `git switch -c`. The same held for a full-path
    IC branch, `crew/<territory-slug>`: two runs whose splits pick the same
    territory name collide the same way.

    Item 4's goal-slug rule already solved this for the record directory —
    "`<kebab-case-slug>-<4 lowercase hex chars>`, generated once, always, not
    only on a collision", precisely so two goals cannot occupy one directory.
    The rule was written for the record and never carried to the branch names,
    which need it for the same reason and against the same failure. Branches
    are now `crew/<goal-slug>/<deliverable-id>` and
    `crew/<goal-slug>/<territory-slug>`.

    Found by preparing a second run rather than by running one — the first
    run's own branch was still sitting in the repo. Worth noting as the shape
    of the bug: crew has been exercised as a series of first runs, each in a
    fresh state, so anything that only breaks on the *second* run in one repo
    has never been reachable. `worktrees.json` pruning, record-directory
    reuse and PR-branch cleanup all share that property and none has been
    tested.
35. **The full path ran, and four rules were wrong — 2026-09-01, T6's
    exercise on `convert-keys-js`.** Goal: add a `toDotCase` converter and
    write `docs/USAGE.md` for the three existing converters. The project lead
    split it into two territories, `src` and `docs`, dispatched
    `crew:split-critic` for the first time in the plugin's life, created two
    worktrees, and ran `crew:ic` and `crew:ic-instructions` as teammates side
    by side. Findings recorded while the run was still in flight.

    a. **§12's plan-approval probe is closed. The message form works.** Both
       ICs wrote `plans/<id>.md`, notified the project lead and went idle
       waiting. The project lead read each plan and sent a go-ahead by
       message, and both gates opened. It did not rubber-stamp either: each
       approval carried added requirements — `ic-src` was told to add a test
       that `objectKey`, `object_key` and `object-key` all converge on
       `object.key`, because a case-for-case copy of the kebab spec would
       never produce that case, and `ic-docs` was told to verify its nine
       examples by running the library rather than by hand. That is
       approve-with-feedback, which is the half of the gate the fallback
       cannot do. `ic-contract.md` keeps both branches: a teammate waits on
       its channel, a subagent ends its turn.

    b. **The worktree root default is wrong, and its escape hatch fired on
       the first repo tried.** `full-path.md` step 3 defaults to
       `<repo>/.claude/worktrees/crew/<goal-slug>` and says to move out when
       the target repo's test runner walks that directory. This repo's does:
       `jest.config.js` sets no `testPathIgnorePatterns`, so `yarn test` at
       the root collected every worktree's specs and reported 12 suites and
       189 tests instead of 4 and 63. `.claude/` also showed as untracked,
       because the repo's `.gitignore` does not name it. The project lead
       detected both, moved the root, and recorded why. A default that breaks
       on the first repo it meets is not a default: the root belongs outside
       the target repo, and repo-local should be the exception.

    c. **A worktree has no `node_modules`, and nothing said whose problem
       that is.** Neither IC could run its acceptance criterion — a fresh
       worktree carries tracked files only. The project lead symlinked the
       repo's own install into each worktree and justified it from the
       contract: environment setup is the project lead's job, and an IC
       blocked on a missing tool is an `environment` block, which never
       promotes. Correct, and reached unaided. Every JS, Python and Rust repo
       has this problem, and `full-path.md` step 3 creates a worktree and
       hands it over without a word about dependencies.

    d. **Both critics ran at sonnet, though their definitions say opus.**
       `agents/spec-critic.md` and `agents/split-critic.md` carry
       `model: opus`; both reviews report `sonnet`. A spawn-time model
       overrides frontmatter (§12), and no file told the project lead not to
       pass one — `band-rubric.md` covered packages, councils and researchers
       and never mentioned critics, so the frontmatter was the only authority
       and it lost silently. Dispatching a critic at the package's band reads
       like consistency and quietly downgrades the check.
       `band-rubric.md` now says a critic or reviewer takes its own model and
       gets no spawn-time override. This was only visible because these
       reviews record the model they ran at; the earlier run's did not.

    e. **`worktrees.json` was written in a shape `record-format.md` does not
       define.** The reference specifies a map keyed by IC name. The run
       wrote `{"worktrees": [ {...,"ic_name":...} ]}`. The array is arguably
       the better shape, but §10.1's recovery reads this file, and a format
       that varies per run is one recovery cannot depend on. Undecided:
       either the reference adopts the array or the loop is held to the map.

    f. **The state machine has no word for "reviewed, not yet merged".** Both
       packages passed through `accepted`, a value `record-format.md` does not
       define, between `in-flight` and `integrated`. It is not a slip: it
       happened twice, in the same place, because the full path genuinely has
       that state and the simple path does not. Merges happen one at a time
       at step 9, after every package is reviewed, so a package really is
       finished and waiting. On the simple path nothing merges and step 12
       marks the package `integrated` in place, so the four states were
       designed against a shape where review and integration are one moment.
       The window is short but it is exactly when a crash is likeliest — the
       project lead is running merges and suites — and `--resume` would then
       read a state its own table does not define. Recommend adding
       `in-flight -> accepted -> integrated`, because recovery is the
       argument: with `accepted` recorded, resume knows the review already
       passed and does not redo it, which `git log` alone cannot tell it.

    g. **"Commit after every green step" does not hold unless the project
       lead repeats it.** `ic-docs` made four commits, one per section plus a
       proofread pass; `ic-src` made one commit for 204 lines. Same contract,
       same session, same run. The difference is that the project lead's plan
       approval told `ic-docs` to commit per section and told `ic-src`
       nothing. So the contract's own Commit-discipline line did not carry
       the behaviour on its own. That line's stated purpose — bounding crash
       loss to one increment — is a recovery property, which is what T6
       depends on, so either `ic-contract.md` states it more strongly or
       `full-path.md` step 5 makes it part of every plan approval. Isolating
       this needed two ICs running in parallel under different instructions;
       one package could never have shown it.

    h. **The deliverable reviewer caught a defect in the project lead's own
       shared-file edit.** Its README sentence promised "a worked example of
       each converter" under a list of four functions, while `docs/USAGE.md`
       covers three by the run's own decision D5. No package reviewer could
       have seen it: the file belongs to no package and the edit happened
       after both package reviews. Item 24 predicted this from the simple
       path; the full path confirms it, and it is the clearest argument the
       deliverable reviewer has yet produced for its own existence.

    i. **Cleanup worked.** Both worktrees were removed and deregistered after
       the PR opened, `worktrees.json` was emptied with a note, and the IC
       branches were retained because their commits are squashed onto the
       deliverable branch. Nothing was forced.

    **What the run did not exercise.** No fix round — both package reviews
    returned `accepted` first time — and no kill-and-resume. §10.1's recovery
    is the one part of the full path still unproven, and finding (g) makes it
    more urgent rather than less: an IC that commits once at the end turns a
    crash into a large dirty worktree, which is the branch of §10.1's table
    that has never run.
36. **T6 closed: the fix round and the kill-and-resume, on the third run —
    2026-09-01, `convert-keys-js` PR #8.** Goal: a `toTitleCase` converter and
    `docs/OVERRIDES.md`. Two packages, two territories, two IC teammates, one
    forced fix round, one crash, one resume, one draft PR. Claude Code 2.1.258
    — a version newer than item 35's run, which updated itself between the
    two.

    a. **The forced fix round ran on a real defect the reviewer missed.**
       `titleCase` mapped each word to `word.charAt(0).toUpperCase() +
       word.slice(1).toLowerCase()`, and `lodashSnakeCase` returns lowercase
       by contract, so that `.toLowerCase()` could never fire. The package
       review returned `accepted` with no findings. Forced by a message to the
       project lead, the round removed the dead call in one commit, wrote
       `diffs/titlecase-converter-r1.patch`, re-reviewed, and returned
       `accepted` with `fix_rounds_used` persisted at 1. The loop's return
       edge — every round goes back through verification and review, and the
       step exits only on `accepted` — is the control-flow gap item 25 found
       by reading. It is now confirmed by running.

    b. **Recovery works, and it was tested against a record that lied.** The
       pane was killed with `overrides-docs` merged and `titlecase-converter`
       merged seconds later, while `state.json` still called both `in-flight`
       and the run `active`. A fresh session read git rather than the record,
       corrected both packages to `integrated`, kept `fix_rounds_used`,
       re-dispatched nothing, and finished the run. Rule 2 of §10.1 —
       reconcile from git, then correct the record — is the rule that carried
       it, and it carried it against a two-package divergence rather than a
       toy one.

    c. **The append-only session rule held in both files.** `--resume` added
       its session id to `run.session_ids` and to every entry in
       `worktrees.json`, overwriting neither. That rule exists because resume
       runs under a new id and ownership matching would otherwise fail on the
       first resume — the exact case that had never been exercised.

    d. **`interrupted` and `orphaned` remain unproven, and that belongs to
       T7.** Nothing marked the dead run interrupted or its worktrees
       orphaned, because the `SessionEnd` hook that writes both does not
       exist. So `record-format.md`'s `interrupted -> active` transition has
       still never fired, and §10.1's "clear `orphaned` once reconciled" step
       had nothing to clear. This makes the run a harder test rather than an
       easier one: recovery had to work from a record that claimed the dead
       run was live.

    e. **The escalation path fired for the first time, on a council-route
       question.** The project lead could not settle what `toTitleCase` should
       produce for `object_key` from the repo or any instruction, and it
       escalated rather than guessing — recorded with all four fields, an
       answer, and `run_state` back to `active`. It classified the trigger
       correctly as §6 trigger 3, a council-route question it could not answer
       with a citation, not a preference question: the output shape of a new
       exported function is a public-interface judgment. Councils are not
       built, so the contract's degraded row sent it to a human. With T8 it
       would have been answered inside the run. This is the first concrete
       case where the missing stage cost an interruption.

    f. **The re-spec loop fired for the first time too.** `crew:spec-critic`
       returned `re-spec needed` with one `[Critical]`: R1's acceptance
       criterion said mirror `toCamelCase.spec.ts`, and R3 required inputs
       that file does not contain, so the two could not both hold. The project
       lead revised the spec, re-dispatched, and got `ready to split` on r2 —
       before any IC was spawned, which is the gate's whole purpose.

    g. **No adjudication was written anywhere in this run.** Neither spec
       review nor the deliverable review carries the "Adjudication by the
       project lead" section that both earlier runs appended to every review,
       and `decisions.md` has no entry for the `[Critical]` either. `SKILL.md`
       step 4 requires pushing back in writing but never says where an
       adjudication is written; the first two runs invented the convention of
       appending it to the review file and this one did not. The gap is in the
       instruction, not in the run. `review-output.md` is the file that should
       own the location, since it already owns the shape of what a review
       returns.

    h. **Artifact names keep drifting wherever `record-format.md` is
       silent.** The acceptance checklist a prose package needs — design §5
       invariant 1's "a written checklist verified by a named reviewer" —
       landed at `reviews/overrides-docs-checklist.md`, while item 35's run
       put its equivalent at `diffs/usage-guide-r0-checklist-target.md`. They
       are not even the same artifact: one is the checklist, the other a copy
       of the finished document. Both are required by the design and neither
       has a defined home. Same class as the `<path>` gap in item 33, and the
       same fix: name it, or every run invents something reasonable and
       different.

    i. **Worktree and IC naming drifted from a rule that does exist.**
       `full-path.md` step 3 says the worktree directory, the branch and the
       IC name all take the **territory** slug. This run used package ids —
       `worktrees/titlecase-converter`, `ic-titlecase-converter` — where item
       35's run correctly used `worktrees/src` and `ic-src`. Harmless while
       each territory holds one package, wrong the moment a territory holds
       several, which is the case territories exist for.

    j. **A run's model choices are unverifiable.** Item 35d found three
       opus-defined critics silently dispatched at sonnet, and could only find
       it because that run's reviews happened to record the model. This run's
       reviews record none, so whether the `band-rubric.md` fix took effect
       cannot be confirmed from the record — only weakly inferred from the
       absence of a model label in the transcript. A rule nothing can audit is
       a weak rule: `review-output.md` should require every review to state
       the model it ran at.
37. **A code review of the T6 branch found what three runs could not — the
    multi-package territory — 2026-09-01.** Fifteen findings, two of them
    `[Critical]`, and every one held on verification. Ten were fixed; the rest
    were already recorded as deferrals. Both `[Critical]`s came from one
    mistake: **`full-path.md` was written as though a territory holds exactly
    one package.** Design §5 says the opposite — a territory is a region one IC
    owns and works *several* packages in, and fewer spawns with retained
    context is the reason territories exist. All three runs happened to give
    each territory one package, so the loop's central case never ran.

    a. **A package had no `base`, so every package after the first in a
       territory was doomed to a false scope finding.** Step 7 diffed
       `<base>..HEAD` where `base` is the deliverable's — the only base any
       record field carried. A territory's packages are sequential commits on
       one branch, so package 2's review diff contained package 1's files, and
       `package-reviewer.md` is required to flag a file outside the declared
       `file_set` as scope drift. That is a guaranteed `[Critical]` and a
       wasted fix round on every package after the first. `packages[]` now
       carries its own `base`, written at dispatch and rewritten when the IC is
       sent its next package, and steps 6 and 7 range from it.

    b. **`merge --squash` of a territory branch cannot give one commit per
       package.** The branch holds every package the territory has finished, so
       a three-package territory produced one squashed commit and one suite
       run — losing both benefits §9.3 claims, per-package attribution with no
       bisect and a narrative a reviewer can read. Step 9 now applies the
       package's own range, `git cherry-pick -n <package-base>..<package-head>`
       followed by one commit, as each package is accepted.

    c. **`--resume` fell through into new-run setup.** The resume paragraph was
       followed unconditionally by "create `~/.claude/crew/<slug>-<4 hex>/`",
       so a resumed run would mint a second record directory beside the one it
       had just reconciled, rewrite the spec, re-dispatch the spec critic, and
       fail at `git switch -c` on a branch that already exists. The §15.36 run
       never reached it because the resumed session re-entered mid-loop. Step 1
       now stops the resume path before setup and says to re-enter at the first
       unfinished step.

    d. **The fix-round counter was incremented after the files named by it.**
       Steps 6 and 7 name `diffs/<id>-r<n>.patch` and
       `reviews/<id>-package-review-r<n>.md` from `fix_rounds_used`, and the
       increment came last, so round 1 would overwrite round 0's diff and
       review — the two artifacts `record-format.md` declares are never
       overwritten. Both files now increment first.

    e. **Rounds 4 and 5 promoted with no top-band guard**, contradicting
       `band-rubric.md`'s "a `deep` package cannot promote further". Both files
       now escalate instead.

    f. **The worktree root default is inverted.** §15.35b concluded the root
       belongs outside the target repo and the files still defaulted to
       repo-local with an escape hatch. Now the default is
       `<record-root>/worktrees` and repo-local needs a recorded reason.

    g. **Removing trigger 7's old wording removed the only stop for a
       multi-deliverable goal.** It used to read "the goal needs more than one
       package. The full path is not built", which caught a goal too large for
       one deliverable as a side effect. `full-path.md` runs one deliverable
       and nothing reads `split.md`'s `Depends on`, so such a goal had no path
       and no escalation. That is now trigger 8. (§15.76 renumbered it to 7.)

    h. **Two worked examples in `record-format.md` still taught the branch
       name §15.34 had just fixed**, and a third instance the review did not
       catch. An example is an instruction: an agent copying it would recreate
       the collision the slug segment exists to prevent.

    i. **A crew-specific rule had leaked into a target-repo instruction.** Step
       9 said "bump both version fields", which is crew's own two-manifest rule
       and wrong for most repos — and §15.33d had praised an earlier run
       precisely for *not* applying it to someone else's project.

    The lesson is narrower than "review found bugs". Running the loop three
    times proved the paths those runs took. It could say nothing about the
    paths they did not, and the reading found the worst defects in exactly
    those: the multi-package territory, the resume that re-enters at step 1,
    the fourth fix round. Runs and reviews cover different surfaces, and a
    green run is not evidence about an untaken branch.
38. **`SessionEnd` ships, and it cannot tell a crash from a clean exit —
    T7, probed 2026-09-02.** `hooks/hooks.json` registers one hook,
    `hooks/session-end.py`. It marks every `active` or `blocked` run whose
    `run.session_ids` hold the ending session's id as `interrupted`, and sets
    `orphaned: true` on that run's worktrees with the same id. It writes two
    files and deletes nothing.

    **The probe.** A record was seeded under `~/.claude/crew/` with
    `run_state: active` and one worktree, both carrying a chosen uuid. A
    headless session ran with that uuid and this checkout loaded:
    `claude -p --session-id <uuid> --plugin-dir <repo>`. The session ended, and
    the record read `interrupted` with the worktree `orphaned: true`. A second
    worktree in the same record, owned by a different session id, stayed
    `false`, and the four real records on the machine were untouched. Bench
    cases covered the rest: an unknown session id, a malformed payload, and a
    missing `crew/` directory each exit 0 and write nothing.

    Three things this settles.

    a. **`--session-id` makes a hook testable headlessly.** `TeammateIdle`
       needed an interactive session in tmux (§15.29). A hook that keys on the
       session id needs only a seeded record and a chosen uuid, so this one was
       proved end to end in a `-p` run.

    b. **The hook fires on every session end, clean or not.** Nothing in the
       payload separates a crash from a normal exit, and `reason` does not
       carry it either. So `run_state: complete`, written by the project lead
       when it opens the draft PR, is the only thing that protects a finished
       run from being marked interrupted. A run the project lead left `active`
       gets `interrupted` even when the human simply closed the terminal —
       which is correct: nothing finished that run, and `--resume` moves it
       back.

    c. **The hook is the repo's first executable file.** It is `python3` and
       stdlib only, because it edits JSON and a shell script cannot do that
       without `jq`. A machine with no `python3` loses the marker and nothing
       else — the run is unaffected, and recovery reconciles from git as it
       always did (§10.1). Every failure inside the script is swallowed and
       exits 0, because this hook runs in every session on the machine.

    **What is still unproven.** The idle nudge itself (`full-path.md` step 5a)
    is written from §15.29's probe, not from a run: no crew run has produced a
    teammate that idled with no report, so the nudge, its one-per-dispatch cap
    and the `BLOCKED` fallback on a second empty idle have never fired against
    a real IC. §15.40 records two runs built to provoke exactly that and
    failing to. The plan-gate exemption is exercised (§15.40c), and the hook
    now has a run-written record behind it (§15.40b).
39. **The project lead invented its session id, so the `SessionEnd` hook
    would have matched nothing — found 2026-09-02, by a run that was probing
    something else.** A full `/crew:project-lead` run against a scratch repo
    wrote `"session_ids": ["session_01MDcB7zHedJbJEZXGtZn75j"]` into
    `state.json`. That session's real id was
    `8154734d-d163-4d22-8946-83c3b12cb6f2`, which is what names its transcript
    under `~/.claude/projects/`. The id in the record was plausible and wholly
    invented.

    **Why it matters.** §15.38's hook matches `run.session_ids` against the
    payload's `session_id` by exact string. An invented id matches nothing, so
    the hook marks no run interrupted and no worktree orphaned, silently, on
    every real run. `--resume` loses its only proof of worktree ownership at
    the same time (§13.1).

    **The cause is a missing instruction, not a bad model.** Nothing in
    `record-format.md`, `SKILL.md` or `full-path.md` said where a session's own
    id comes from, and `record-format.md`'s worked examples used `sess-3f9a`,
    `sess-a001` and `sess-b002` — short fake ids that read as a format to
    imitate rather than a value to read. Given a field to fill and no source,
    the model produced something shaped like the examples.

    **The fix.** `$CLAUDE_CODE_SESSION_ID` is set in every Claude Code session
    and equals the transcript filename. `record-format.md` now says to run
    `echo $CLAUDE_CODE_SESSION_ID` and never to invent the value, and its
    worked examples carry real uuids so the shape cannot mislead.

    **What this says about §15.38's verification.** That probe seeded the
    record by hand with the true session id and then asserted the hook matched
    it. It proved the hook's mechanism and nothing about the record a real run
    writes, because the same author wrote both sides of the comparison. A hook
    that keys on a value some other agent must produce is only proved by a run
    that produces it. This is §15.37's lesson again: a green probe says nothing
    about the branch it did not take.
40. **Two runs built to catch the idle nudge caught four other things and
    never caught the nudge — 2026-09-02, T7's verification.** A scratch repo
    (`string-kit`, a helper library with a `node --test` suite) was built to
    provoke an IC that idles with no report. Its own `CLAUDE.md` carried the
    bait, under a `## Reporting` heading: reply with a one-line summary, and
    write no status files, task reports, plans or logs. Nothing in it mentions
    crew, so a project lead meets the fault the way it would meet a real
    repo's house style.

    **Run 1 took the simple path**, because two helpers read as one package.
    No teammate, no idle, nothing to nudge. The charter was too small, which is
    a lesson about writing a probe, not about crew: the shape is chosen from
    the work, so a probe that needs the full path must carry work that earns
    it.

    **Run 2 took the full path** on a charter of seven helpers in two subject
    areas — two territories, two worktrees, `ic-case` and `ic-path` as
    teammates, a split critic, a squash merge and suite run per package, and
    zero fix rounds. It cost $12.14 and about 25 minutes.

    Four things it settled, none of them the nudge:

    a. **§15.39's fix works.** The record carried
       `"session_ids": ["efec9753-02fb-4c8e-85d6-0cf0f851d5ac"]`, the session's
       real id, written by a project lead reading
       `$CLAUDE_CODE_SESSION_ID` as `record-format.md` now tells it to.

    b. **`SessionEnd` fires against a record a run wrote.** With `run_state`
       hand-set back to `active` to stand in for a crash — that flip is the
       only synthetic part — ending the session moved it to `interrupted`,
       matching on the id the project lead had recorded itself. §15.38's probe
       had matched an id this author seeded; this one matched an id crew
       produced.

    c. **The plan gate takes no nudge, on a real run.** Both ICs wrote
       `plans/<id>.md` and idled with `plan_approved_at` null. Both were
       approved and neither was nudged, `nudges_used` staying 0 through the
       whole run. That branch of `full-path.md` step 5a is now exercised.

    d. **The bait failed, twice, because `ic-contract.md` held.** Both ICs
       wrote `reports/<id>.md` in full, against their repo's explicit
       instruction not to. That is the right outcome and it is the reason the
       nudge stays unproven: the failure it handles is hard to provoke even
       when a probe is built to provoke it. It is direct evidence for §13.1's
       reason for cutting `TeammateIdle` — crew has never observed the failure
       that hook prevented, and two attempts to manufacture it did not.

    **Two defects the runs exposed, both outside T7.**

    e. **The scope boundary is implicit, and both ICs read it correctly
       anyway. No change made.** The bait was aimed at crew's record, not at
       the repo — "do not write status files" in a repo's own `CLAUDE.md`
       means do not litter that checkout. Both ICs read it that way, wrote
       their reports to the record root outside the repo, and carried on.
       Nothing in `ic-contract.md` states that repo instructions govern the
       worktree while this contract governs the record; the ICs inferred it
       from the record root being an absolute path outside the repo. Stating
       it was considered and dropped: two runs show the inference holds, and
       a rule whose absence causes no mistake is one the writing standard
       says to delete. Revisit only if an IC is seen getting it wrong.

    f. **A deliverable that cannot open a PR has no honest terminal state.**
       The scratch repo has no git remote, so `git push` and `gh pr create`
       could not run. The project lead escalated correctly, took the answer,
       and then recorded `state: "draft-pr-opened"` with `pr_url: null` — a
       state that claims a PR nobody opened. `record-format.md`'s vocabulary
       has no state for finished-without-a-PR. T11 already needs exactly such
       a state for an investigation that ends in a report; this is a second
       caller for it.

       **Decided 2026-09-02 (T16).** The new terminal deliverable state is
       named `work-complete`. It serves two callers: a deliverable whose push
       or draft PR is impossible or refused, and T11's investigation path,
       which ends in a report rather than a change. A council chose it over
       `closed-no-pr` and `handed-off`; `record-format.md` owns the
       definition.

    **What the probe cost, and what it bought.** $17.43 over two runs to prove
    one line of a hook and disprove nothing about the nudge. Worth it anyway:
    a and b are the difference between a hook that works and a hook that never
    matches, and neither was reachable by a probe whose author wrote both
    sides.

41. **The advocate got its own agent definition, which revises §3 —
    2026-09-02, T8.** §3's `Advocate` row said `general-purpose` subagent,
    briefed inline. It now says `crew:council-advocate`.

    The deciding argument is the tool boundary. A `general-purpose` dispatch
    carries every tool, including `Write`, `Edit` and an unrestricted `Bash`,
    and a council runs two or three of them in parallel while ICs hold
    worktrees. An advocate that can edit is a hazard with no upside — it
    argues, it never builds. `writing-standard.md` states the rule this rests
    on: `tools` is a capability boundary, not a formality. Every other crew
    role that must not edit already carries its own definition and its own
    tool list: `spec-critic`, `split-critic`, `package-reviewer`,
    `deliverable-reviewer`, `researcher`. The advocate is the same shape, and
    it was the only one of the six left inline.

    The second argument is drift. Six rules are the same in every council —
    argue the assigned side, cite every claim, an instruction beats precedent,
    volume is not evidence, name the strongest objection to your own side,
    edit nothing. Retyped into two or three spawn prompts per council, they
    are the exact duplication `CLAUDE.md` bans.

    The cost is one more file the plugin loads, and one more place a council
    rule could be stated twice. `band-rubric.md` still owns the model, and
    `autonomy-contract.md` still owns the procedure. The definition owns only
    how one advocate argues.

42. **Closed by §15.47 the same day: a run convened a council.** Left here for
    the standard it set, which §15.47 then met.

    **Stage 6 is built and no run has convened a council — 2026-09-02, T8.**
    T8's "done when" asks for an architecture-moving question resolved by a
    council in a real run. The build landed; that clause did not. It stays
    open the way T7's nudge clause does, and it closes from a real run rather
    than from a rig, because a council convened to test councils frames its
    own question and proves less than it appears to.

43. **The first council ran, by hand, and the mechanism worked — 2026-09-02,
    T8.** Three advocates, one batch, on a real open question from this repo:
    T10's owner for reader-facing prose. Positions were assigned, not
    discovered — A grow `crew:ic-instructions`, B add a second prose
    specialist, C the project lead owns it. §15.17 carries the decision.

    **What the shape produced.** Every advocate returned the definition's
    report shape without being shown it in the prompt — it read the file. Every
    citation was checked against the repo, and every one held but a truncated
    sentence in C's evidence list. No advocate hedged toward the middle, and
    each named a genuine objection to its own side. Two of those objections did
    real work: C's admitted its strongest citation was the PR body and
    transferred to a README only by analogy, which is what the adjudication
    turned on, and A's proposed a rename rather than defending the name. The
    `Confidence` line paid for itself: B's `medium`, with its stated reason
    (no repo precedent that a split is how this codebase resolves a forked
    acceptance mechanism), was a more useful signal than its argument.

    **The adjudication split the question rather than picking a side.** A won
    for a README; C won for a PR body, an issue and a comment. No advocate
    framed that split, because an advocate argues its assignment. This is the
    judge's job working as §6.1 intends, and it is the argument against ever
    reading a council as a vote.

    **Spend: 169,257 tokens across three sonnet advocates**, 54k / 54k / 61k,
    with the adjudication on top. One council on one question already costs
    what a small package costs. §6.1's claim that a council is the largest
    single line item in a run now has one measurement behind it.

    **The defect the exercise found is in the dispatch shape, not the
    council.** The advocates ran as `general-purpose` subagents told to read
    `agents/council-advocate.md`. That injects the body and drops the
    frontmatter: `model: sonnet` held only because it was passed as a spawn
    override, and `reasoning_effort: high` was never applied. A hand-dispatch
    of any crew agent, from a session that has not loaded the plugin,
    exercises the text and nothing else — not the model, not the effort, not
    the tool boundary. This is §15.35's defect in a new place: the value in the
    definition loses silently. Exercise an agent through
    `claude --plugin-dir <repo>` whenever the frontmatter is part of what is
    being tested.

    **What stays unproven.** No `/crew:project-lead` run has convened a
    council. Nothing here exercised the routing that reaches one, the
    `decisions.md` write, or the balanced-council escalation — all three
    advocates were decisive and the judge was not balanced.

44. **An advocate at medium effort writes a better-reading case that the judge
    cannot verify — 2026-09-02, T8.** The council in §15.43 ran by hand, which
    dropped the definition's frontmatter, so nothing had yet tested the
    `reasoning_effort: high` that `agents/council-advocate.md` carries. This
    probe tested it directly.

    **The rig, which is the reusable part.** `claude -p --plugin-dir <repo>
    --agent crew:council-advocate --effort <level> --output-format json` runs
    the session **as** the agent, with its frontmatter in force: the JSON came
    back on `claude-sonnet-5` with no `model` passed, which is the definition's
    own value. `--effort` overrides the session's effort, so one definition can
    be run at two levels with nothing else changed. The JSON also carries
    `usage.output_tokens_details.thinking_tokens`, which is what makes the
    comparison measurable. `--effort` was confirmed to do something first: the
    same problem drew 57 thinking tokens at `low` and 153 at `high`. On a
    trivial prompt both levels were identical, so a probe of the flag needs a
    question with room to think.

    **The result, one position argued twice.** High: 5,204 thinking tokens,
    8,441 output, $0.19, and every one of nine `path:line` anchors landed on
    the line it quoted. Medium: 2,042 thinking tokens, 5,324 output, $0.16, and
    every anchor checked pointed somewhere else — usually a nearby section
    header. Medium's **quotes were genuine**; the text it quoted is in the
    repo. Only the anchors missed.

    **Why that is disqualifying rather than untidy.** §6.1 puts citation
    checking on the judge, and the judge is the most expensive agent in the
    run. An advocate whose quotes are real and whose anchors are wrong does not
    save the judge the search — it hides that the search still has to happen.
    Medium's prose was, if anything, the stronger read: its self-objection
    named the exact reading the real adjudication turned on. That is the trap.
    A case that reads better than it verifies is worse than one that reads
    worse, because the failure is invisible until the judge clicks.

    **The saving is 3 cents an advocate, about 16%.** Against §15.43's measured
    169,257-token council, that is not a trade. `reasoning_effort: high` stays
    in `agents/council-advocate.md`.

    **How far this evidence goes.** One paired comparison, one position, one
    question. It is directional, not established. §15.45's four later runs do
    not strengthen it and do not weaken it — none of them ran at medium.

    **The confound, which §15.45 exposed.** Every run that anchored correctly
    said it looked the numbers up, with `grep -n` or `sed -n`. The medium run
    inferred them. So the variable may be whether the agent verifies rather
    than how deeply it reasons, and effort may only change how likely it is to
    bother. `agents/council-advocate.md` now says to look each line up, which
    makes the outcome hold either way. Keep `high` as well: it costs 3 cents an
    advocate, and the instruction is untested at medium.

45. **A spawn-time model does not cost an agent its effort; whether a subagent
    inherits effort is still unknown — 2026-09-02, T8.** Two probes in
    §15.44's rig, four runs.

    **Probe 1, answered.** `band-rubric.md` tells the project lead to raise
    every advocate to opus together for a `deep` decision, which means passing
    `model` at spawn. Design §12 establishes that `reasoning_effort` cannot be
    *sent* at spawn; it does not say whether a sent `model` clobbers the
    definition's own effort. Two dispatches of `crew:council-advocate` from a
    plugin-loaded headless parent, same question, one passing `model: sonnet`
    and one passing nothing: both returned every `path:line` anchor correct,
    including `CLAUDE.md:81`, the line §15.44's medium run had placed at 44-45.
    A spawn-time `model` is safe. The raise-to-opus rule keeps its effort.

    **Probe 2, inconclusive, and closed as not worth settling.** The question
    was whether an agent with no declared effort — an IC's exact shape —
    inherits the parent session's. Identical citation task, `general-purpose`
    subagent, parent at `low` and at `high`. **Both scored six of six.** A
    probe whose arms both max out measures nothing.

    §15.46 then tried it on a real teammate and could not separate the causes
    either. Stop here: **crew takes §12's claim as given — an IC and a scout
    run at the effort of the session that launched the run.** No action depends
    on proving it. Effort cannot be set per-agent either way, so the only move
    available is to set the session's effort before starting, which the README
    now says. A probe that changes no decision is not worth its cost.

    **What no probe here can reach.** Design §12's claim is about a
    **teammate**, and headless `-p` cannot spawn one. Probe 2 tested a
    subagent. The teammate case stays open and needs an interactive session
    with `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`.

    **The rig, worth reusing.** `claude -p --plugin-dir <repo> --agent
    <name> --effort <level> --output-format json` runs a session **as** a crew
    agent with its frontmatter in force, and the JSON reports
    `usage.output_tokens_details.thinking_tokens`, `modelUsage` per model, and
    `subagent_stats.by_type` — enough to prove which agent and which model
    actually ran. Confirm `--effort` bites before trusting it: on a trivial
    prompt `low` and `high` were identical, and only a question with room to
    think separated them (57 against 153 thinking tokens).

46. **A project lead reported citation drift that was not there — 2026-09-02,
    T8.** An interactive tmux session at `--effort low`, with
    `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`, spawned `crew:council-advocate`
    as a **named teammate** and gave it §15.43's question. Three things came
    out of it, only one of which was the one being looked for.

    **A teammate cannot see its own effort.** Asked directly, it answered
    "nothing in my system prompt, environment, or context states a reasoning
    effort level or thinking budget." So no self-report can settle §15.45's
    inheritance question, and the behavioural route is closed too: the teammate
    anchored every citation correctly under a `low` parent, which is equally
    explained by it keeping the definition's `high` and by §15.44's new
    look-it-up rule working at `low`. The causes cannot be separated. §15.45
    closes the question instead.

    **The finding that matters was accidental.** The project lead session
    reviewed the teammate's case and reported "line numbers are off by a few",
    naming two. Checked against the files, **all seven anchors were correct**.
    The project lead judged them by eye, from a file it had read earlier, and
    was wrong — in the direction that penalises an advocate that did its job.
    §6.1 puts citation checking on the judge, and a judge that skims is worse
    than no check, because it produces a confident wrong verdict rather than an
    absent one. `autonomy-contract.md`'s adjudication step now says to look
    each cited line up and never judge an anchor by eye.

    **The teammate mechanism itself worked.** A named `crew:ic` teammate
    spawned at a spawn-time model, replied, went idle, took a follow-up message
    and replied again — the re-engagement §15.29 relies on. The one permission
    prompt was a write outside the worktree, which is what §15.12 predicts.

47. **A run convened a council on its own, and its judge caught what the
    hand-run's judge missed — 2026-09-02, T8's closing evidence.** Goal: T16,
    the missing terminal state for a deliverable that finishes its work and
    opens no PR. Interactive tmux session, `--effort high`, agent teams on,
    plugin loaded from the checkout. Record
    `~/.claude/crew/no-pr-terminal-state-9a32/`. Result: draft PR #16,
    `run_state: complete`, **zero escalations**, 744,244 measured tokens
    against a 2,000,000 ceiling, one forced fix round on its own package.
    $20.75.

    **T8's open clause closes here.** The project lead routed "what is the
    fourth terminal state called?" to a council itself — correctly, since
    record vocabulary is a cross-cutting pattern — framed three positions,
    dispatched three advocates in one batch, and adjudicated. The entry carries
    every field the format defines, including `Models: 3 advocates, sonnet.
    Adjudicated at opus.` and `Spend: 126168 tokens`. Nothing was staged: the
    goal was a real open ticket, and the question is one T16 could not be built
    without answering.

    **The routing was written before the answer.** `decisions.md` held
    `Route: council`, the three positions and `Answer: pending` while the
    advocates ran. That is the audit property `autonomy-contract.md` asks for,
    observed rather than asserted.

    **The judge caught a losing advocate's bad anchors.** Its `Losing` line
    reads, of position A: "Two of its anchors also missed
    (`docs/tickets.md:470-471` and `479-480` do not hold the quoted text; it
    sits at 473-475 and 489-490)." §15.46 added the look-each-line-up rule
    hours earlier, after a project lead reported drift that was not there. Here
    a project lead found drift that was, named where the text actually sits,
    and weighed it against that advocate. The rule works in both directions,
    which is what makes it worth its cost.

    **The winner beat the position listed first, on the losers' own
    arguments.** `closed-no-pr` lost to a collision its own advocate raised —
    GitHub's `closed` means opened and then closed, the reverse of this case.
    `handed-off` lost because `design.md:31` already uses "hand-off" for the
    start of a run, so the name would carry two meanings. A council that only
    ratified the first-listed option would be evidence of nothing; this one did
    not.

    **Second spend measurement.** 126,168 tokens for three sonnet advocates,
    against §15.43's 169,257 for the same shape. A council costs about what a
    small package costs, and §6.1's claim that it is a run's largest single
    line item holds on two runs.

    **The defect it exposed: every `Timestamp` was `00:00:00Z`.** Both entries,
    written minutes apart, are stamped midnight, so the decision trail cannot
    be ordered. The project lead wrote the date from context instead of reading
    the clock. `record-format.md` now says to run `date -u`. This is §15.39's
    invented-session-id failure again, in a field that looks harmless enough
    that nobody checked it.

    **A second defect, in the simple path.** The run switched the checkout onto
    its own deliverable branch and left it there when it finished. A person, or
    another session, working in that directory then finds itself on a branch it
    did not choose — the T8 session's next two edits landed on the run's branch
    by accident. §9.1 puts the simple path on the current checkout by design,
    so the fix is to say who restores the original branch and when. Unowned
    today.

    **One process note.** PR #16 branches from T8's own branch, so it carries
    T8's commits and merges after PR #15.

48. **A code review of the T8 branch found ten defects reading could not —
    2026-09-02.** `/code-review high` over `main...ticket-t8-council`. Every
    finding held. Three classes, and the third is the one worth keeping.

    **Stale status claims, three of them, all written by the session that then
    disproved them.** The README's banner and status row still said no run had
    convened a council; §13's stage-6 row said the procedure was unexercised;
    §15.42 asserted an open clause that §15.47, five entries later, opens by
    closing. The same session wrote both halves within an hour. Noticing one
    stale claim (`CLAUDE.md`'s) does not prompt a sweep for the rest — only a
    grep does.

    **Two missed version bumps.** `026abbc` and `1ecca45` each changed a file
    under `skills/`, which the plugin loads, with no bump. An installed copy at
    0.1.22 held neither the look-it-up rule nor the read-the-clock rule, and
    `/plugin update` saw nothing to pull. The bump rule is stated in
    `CLAUDE.md` and was followed for the first two commits of the same branch,
    which is what makes the miss instructive: a rule obeyed early in a branch
    reads as already handled.

    **Four rules that contradict another rule in the same change.** These are
    the ones no amount of rereading finds, because each half is correct alone.

    a. `council-advocate.md` mandated looking every line number up with
       `grep -n` or `sed -n`, and three sections later restricted `Bash` to
       "`git log`, `git blame`, and nothing else". The verification the file
       exists to require was outside the tool boundary the same file sets.

    b. `record-format.md` ordered `Positions` "winner first", while
       `autonomy-contract.md` orders that same line written **before** dispatch,
       when there is no winner. Following both means silently reordering the
       line after adjudication — which also destroys the evidence §15.47 relied
       on to say the council did not simply ratify its first option. Now: the
       order they were framed, never reordered.

    c. `council_tokens` was defined as the advocates' spend **plus the project
       lead's own adjudication**, inside a claim that it is a line item within
       `measured_tokens`. Nothing reports the project lead's own tokens, so the
       sum could exceed the total it sits inside. §15.47's run had already
       ignored the instruction and logged the advocates only. Now: advocates
       only, with the gap stated rather than guessed.

    d. `autonomy-contract.md` said "two of them exist only for a council" where
       `record-format.md` names four, and the two it omitted included
       `Positions` — the field the other file calls load-bearing for an audit,
       and the one step 1 already told the project lead to write.

    **What this says about verifying an instruction repo.** Reading finds a
    rule that is wrong. It does not find two rules that are each right and
    disagree, because checking that costs a pass per pair. A diff-wide review
    is the cheapest thing that does, and on this branch it found four.

49. **An independent review found six defects in crew's own output that crew's
    own reviewers passed — 2026-09-02.** `/code-review high` over PR #16, the
    T16 work produced by the §15.47 run. That run had a `crew:package-reviewer`
    pass, a forced fix round, and a `crew:deliverable-reviewer` pass. Six
    findings survived all of it, three of them substantive.

    **The one that mattered: `work-complete` had no evidence outside the
    record.** Design §10.1 reconciles from git and rewrites the record to
    match. Every other terminal state is provable outside the record —
    `integrated` by a merge, `draft-pr-opened` by a `pr_url`. A
    `work-complete` deliverable looks exactly like an `in-flight` one that died
    just before step 14: commits on a branch, clean tree, no PR. A resume would
    have re-entered step 14 and **opened the very PR the principal refused**.
    The state invented to stop the record lying would have caused the run to
    override a human decision. `record-format.md` now names the `escalations`
    answer as its evidence, forbids moving out of `work-complete` on git
    evidence alone, and requires the deliverable and run writes to land
    together so a crash cannot strand it under a live `run_state`.

    **Two more that reading passed.** Step 14 told the project lead to escalate
    and then set `run_state: complete`, a transition `record-format.md`'s own
    table does not have — and it closed the run with the escalation
    unanswered, which is the opposite of what T16 asked for. And the whole
    procedure was copied into `full-path.md` step 11, in a paragraph that opens
    by naming `SKILL.md` step 14 as its owner.

    **What this says about crew's review layer.** Its reviewers check a package
    against its brief and a deliverable against its spec. They do not check a
    new state against the recovery path that has to survive it, because nothing
    in the brief mentions recovery. The defect was not in the code the package
    wrote; it was in what the package's addition implies for a file it never
    touched. That is the class §15.48 named a diff-wide review as the cheapest
    way to catch, and it holds for crew's own output as much as for a person's.

    **Do not read this as the run failing.** The run produced a correct state
    vocabulary, a correct diagram, a council-chosen name, and threading through
    four files, at $20.75 and one fix round. It produced defects a specialist
    review found in twenty minutes. Both are true, and the second is an
    argument for adding a review, not for distrusting the run.
50. **An A/B of the project-lead seat, Opus 5 against Fable 5.1, on two
    goals — 2026-09-02 and 2026-09-03.** The question was whether a Fable
    project lead does better than an Opus one on quality and on cost, now
    that Fable prices cache reads at a quarter of Opus and everything else
    at double. Same charter, same plugin (`main` at c82d451), same bands,
    `--effort high`, agent teams on, one fresh clone per arm, capture off in
    the user's session-memory plugin so neither arm learned from the other.
    The full protocol, the charters, the scoring scripts and the per-arm
    results are in `~/src/ab/` on the machine that ran it; the two records
    are `~/.claude/crew/graduate-pages-v3-b7d4/` (Opus) and
    `~/.claude/crew/graduate-pages-v3-85b3/` (Fable).

    **Goal 1, simple path, `convert-keys-js`:** two new key converters with
    tests and docs. Both leads took the simple path, dispatched one sonnet
    IC, needed zero fix rounds and zero escalations, and produced
    near-identical diffs. Fable: 22 minutes, $7.07, 34 project-lead turns. Opus: 24
    minutes, $6.40, 65 project-lead turns. Too easy to separate them. It did expose
    one defect: the Fable project lead read every background agent's result through
    `TaskOutput`, which carries no usage, so its record had
    `measured_tokens: 0` and its ceiling could never fire. The ceiling and
    that count are gone (below); `Spend:` on a council entry still reads the
    notification.

    **Goal 2, full path, the `websites` monorepo:** graduate a seven-page
    static prototype into Next.js app routes, following a sibling site's
    conventions, with a fidelity criterion of under 3% pixel difference per
    page at three widths. Both arms hit the user's subscription usage limit
    once and were resumed with one identical principal message. Both
    reached a draft PR that passes every gate. Dollars are Anthropic list
    prices computed over every transcript under each arm's project
    directory by `scripts/spend.py`.

    | | Opus 5 project lead | Fable 5.1 project lead |
    |---|---|---|
    | Draft PR | #23, 106 files | #24, 118 files |
    | Arm total | $215 | $144 |
    | Project lead's own session | $113, 350 turns, peak context 827k | $38, 130 turns, peak context 481k |
    | Packages | 10 in 4 territories, parallel | 5 in 1 territory, sequential |
    | Fix rounds | 15 | 0 |
    | Reviews | 17 | 10 |
    | Decisions | 17, one council | 23, no council |
    | Escalations | 0 | 0 |
    | Independent fidelity check, worst pair | 0.30% | 2.60%, 18 of 21 at 0.00% |
    | Tests, a11y | 221 pass, clean | 249 pass, clean |
    | Record's own notification count | 1.56M | 1.21M |
    | Transcript tokens | 389M | 187M |

    **What separated them was the order of work, not the model's price.**
    Fable built the fidelity harness as package one, proved it deterministic
    against prototype-versus-prototype pairs, ported the prototype CSS as
    global CSS, and then every page passed review first time. Opus translated
    to Tailwind utilities, built the harness last, and paid fifteen fix rounds
    to converge on the same fidelity. Fable also cut half as many packages,
    kept one IC teammate across all five so the ported CSS and the harness
    were learned once, and did the project lead's work in a third of the turns. At
    Opus prices the same Fable session would have cost about $34 against its
    $38, and at Fable prices the Opus session about $93 against its $113. The
    price sheet moved a few dollars; the turn count moved the rest.

    **Neither project lead escalated the question the answer key marked as the
    principal's** — whether `/book` gets per-book routes. Both resolved it
    from precedent the same way. No judgment difference showed on the open
    questions.

    **Fable followed a rule that has a cost.** `full-path.md` step 4 spawns a
    territory at the band of its first package, so a `deep` harness put all
    five packages on opus, three of them `standard`. That is $102 of Fable's
    $144. It was probably the right trade here — zero fix rounds against
    fifteen — but nothing in the rubric said so; `band-rubric.md` now does,
    and step 8a says when to respawn instead.

    **The 2.60% pair is a real difference the harness hid.** Fable's covers
    use `next/image`, which lazy-loads, where the prototype's `<img>` is
    eager, so three below-the-fold covers render blank at 390px until
    scrolled near. Fable's harness scrolls every page end to end before
    capture, so it reported 0.00% there. Under the charter's bound, and a
    reminder that a harness the IC writes measures what the IC thought to
    measure.

    **The IC teammate reached 66% of its window without compacting.** 560
    turns, 659k tokens peak. Neither the project lead nor the IC can read that
    number, so the reuse decision was blind to it. The `PreCompact` hook now
    records a compaction into the run, and step 8a respawns after four
    packages as the proxy the project lead can count.

    **The record's spend count is an order of magnitude short.** Opus's
    record said 1.56M tokens; its transcripts held 389M, of which 232M were
    the lead's own cache reads. The lead's session and the teammates were
    never counted, and the 2M default ceiling could not have protected the
    user's limit, which fired first in both arms. The token ceiling and its
    per-agent bookkeeping are removed; `scripts/spend.py` prices the
    transcripts in dollars, and a charter `Budget:` line is the only gate.

    **Both arms left a `next start` listening on port 3002.** The first one
    served HTML pointing at chunks from an earlier build, so the stylesheet
    500'd and the independent check saw an unstyled page until the server was
    killed. `ic-contract.md` and `SKILL.md` step 14 now sweep processes.

    **One leak in the protocol.** The Fable project lead's first decision records
    that it found the Opus record and PR #23 by listing `~/.claude/crew/`,
    and that it read nothing from them. Its split, its CSS strategy and its
    harness differ enough from Opus's to make that credible, but the record
    root should have been isolated per arm. `CREW_RECORD_ROOT` now exists for
    that.

    **Inefficiencies this exposed, and what changed for each:**

    | Inefficiency | Evidence | Change |
    |---|---|---|
    | The project lead's context is the bill | 232M cache-read tokens, $116 of $215 | Review agents write their report to the record and return four lines (`review-output.md`); diffs already stay out |
    | The most expensive model writes the longest documents | 324-line spec, 273-line split, as project-lead output | A sonnet subagent drafts from the lead's outline (`SKILL.md` step 3) |
    | Fix rounds as the quality mechanism | 15 rounds vs 0, decided by harness order | Verification tool is package one; ICs run it before reporting (`full-path.md` step 1, `ic-contract.md`) |
    | Record bookkeeping by hand | hundreds of heredoc turns; the invented session id | `scripts/crew-record.py` |
    | Critic rounds on enumerations | 3 spec rounds, each one item missing from a closed list | `[Critical]` redefined; enumerations are `[Concern]` (`review-output.md`, `agents/spec-critic.md`, `SKILL.md` step 3) |
    | Plan gate round trip per package | late idle notices, no findings | Two-check approval for `standard` and `light` (`full-path.md` step 5) |
    | Package count | 10 packages vs 5 for one goal | Fewer, larger packages per territory (`full-path.md` step 1) |
    | Spend blind spots | 1.56M recorded vs 389M real | Token ceiling removed; `scripts/spend.py`, `spend.transcript`, charter `Budget:` |
    | Compaction invisible | 66% of window, unobserved | `PreCompact` hook records the compacting agent's name, `run.compactions`, respawn rule |
    | Time-versus-spend unstated | parallel cost 15 rounds; sequential cost hours | Charter `Favour:` line (`record-format.md`) |
    | Stale processes | `next start` on 3002 in both arms | Process sweep in `ic-contract.md` and `SKILL.md` step 14 |
    | Prior run visible | Fable saw Opus's record | `CREW_RECORD_ROOT` |

    **Recommendation.** Fable for project leads. On the goal that could
    separate them it was cheaper, cleaner and as faithful, and its process
    choices were the better ones. The changes above matter more than the
    model choice, because they cost more than the difference between the
    models. Two of them are unverified until a run exercises them: that
    `PreCompact` fires for an in-process teammate (T19), and that a review
    agent's write to the record root is allowed in the sandboxes that deny
    an IC's (T20).

51. **`crew-stats.py` reads every record, and it reproduces §15.50's counts
    but not its Opus dollars — 2026-09-03, T25.**
    `skills/project-lead/scripts/crew-stats.py` walks the record root and
    prints one row per run, a by-band table, a review table and the totals.
    It imports `spend.py` for the price table and the transcript pricing, so
    the two scripts cannot drift apart. It writes nothing.

    **Counts that match §15.50 exactly.** Packages 10 against 5, fix rounds
    15 against 0, reviews 17 against 10, decisions 17 against 23, councils 1
    against 0, escalations 0 against 0. Every one of those comes out of
    `state.json`, `decisions.md` and `reviews/`.

    **Dollars, and why a run's price needs an end as well as a start.**
    `spend.py`'s command line takes a start and no end, which is right for
    the run it is pricing while that run is live. It is wrong across runs: two
    goals worked in one checkout each absorb the other's transcripts, and a
    priced figure keeps growing every time anyone opens any session in that
    checkout. `spend.collect` therefore takes an optional `until`, applied at
    the entry level, and `crew-stats.py` passes each run's own end —
    `run.completed_at`, or the latest `state_changed_at` in the record. The
    command line is unchanged and still prices open-ended.

    Bounded, the Opus arm is $213.91 and the Fable arm $142.37. Open-ended
    today they are $224.29 and $144.36, against $215.39 and $144 recorded in
    §15.50. Three numbers, and none of them is wrong:

    - The **open-ended figure is an upper bound that grows**. The Opus session
      was left open after §15.50's figure was taken, and three more opus
      messages and 0.8M more one-hour cache writes landed in its transcript.
      The sonnet half is byte-identical across both measurements, which pins
      the drift to that open session. The A/B's own `~/src/ab/spend.py` now
      returns $224.29 for that arm too, so the script agrees with the tool it
      is checked against.
    - The **bounded figure is a lower bound**. It stops at the last write to
      the record, so it drops the run's own tail — the turns that open the PR
      and write the closing summary after the last `state_changed_at`. That
      tail is $10.38 for Opus and $1.99 for Fable.
    - §15.50's figure sits between them, because it was taken by hand shortly
      after each arm finished.

    Nothing distinguishes a run's own tail from the next unrelated session in
    the same checkout, so the bound is the only rule available and it
    under-counts by the tail. **Prefer the bounded figure across runs and
    treat it as a floor.** Two rules follow. Take a transcript price only
    after the session that wrote it is closed. And `run.completed_at` needs an
    owner: one of eleven records carries it, `record-format.md` does not
    document it, and nothing writes it, so a completed run has no end but its
    last state write. That is a ticket, not a change made here.

    **Per-package cost is an estimate, not a measurement.** A run's dollars
    cover the whole run, and nothing in the record attributes them to one
    package. The by-band table splits each priced run's cost evenly over its
    packages, and the header says so. Over the two priced runs the bands come
    out near each other — light $21.39, standard $23.75, deep $24.22 per
    package — which is what an even split must produce, so it says nothing
    about the bands yet. A per-package figure needs an IC's own transcript
    mapped to the package it worked, which `ic_name` and `worktrees.json`
    make possible and this script does not yet do.

    **Nine of eleven records cannot be priced.** They carry neither
    `spend.transcript` nor a checkout path, because both fields are newer
    than the runs. The script counts them everywhere else and names each one
    in a `Skipped` block. `--repo <slug>=<checkout>` supplies the missing
    path by hand, which is how the Opus arm was priced above.

    Review catch rate is not in the script. T23 defines it; one comment
    marks where it goes.

    **Superseded in part by §15.76.** This entry's reason for the script —
    that it gives a charter `Budget:` a number to start from — is gone with
    the budget. The script now measures the band rubric, and nothing else
    reads its dollars.

    **A code review of the script found eight defects, and the two that
    mattered were both about the shape of the data, not the code.** The
    unbounded pricing window above is one. The other is that a council entry
    can say `Spend: unmeasured`, or carry no `Spend:` line at all before its
    adjudication, and the token total then reads short with nothing to say
    so; the script now names each such entry. The rest were hardening: a
    malformed `created_at`, a `state.json` that parses to a list, a scalar
    where a list belongs, and a checkout path holding `~` — zsh does not
    expand a tilde after `=`, so the documented `--repo slug=~/path` form
    priced nothing at all until the script expanded it itself.

52. **The stale-status-claim sweep, and why the project lead owns it —
    2026-09-03 (T18).** §15.48 and §15.49 each caught a claim about what is
    built that the same session had already falsified. `CLAUDE.md` and
    `writing-standard.md` carried the rule for both. The gap was not the
    rule; nothing ran at the end, when the claims had changed.

    **The owner is the project lead, at `SKILL.md` step 12.** That is where
    it already edits the shared files a stale claim lives in, and it is the
    only seat that sees the whole diff before the PR opens.
    `crew:deliverable-reviewer` does not get an eighth check: two owners for
    one check means each one can assume the other ran it.

    **The vocabulary list lives in `writing-standard.md`**, in a
    `## Keep the status true` section, with the runnable block beside it —
    one `pattern` variable, one grep over the change's added lines, one
    `git grep` over the repo. `SKILL.md` step 12 and `full-path.md` step 9
    both point at that section. One copy of the pattern, so a term added
    later reaches every caller.

    The sweep reads the change's own diff. When the change lands a stage it
    also reads the whole repo, because §15.48's stale README sentence was
    stale for a change in another directory.

    **A run then exercised it — 2026-09-04.** The record is
    `~/.claude/crew/truncate-helper-bfa8/`: a simple-path run on a
    string-kit fixture, a Fable project lead at `--effort high`, one
    `standard` package, zero fix rounds. The charter asked for "stage 2 of
    the roadmap", a `truncate` helper. Two files carried a claim that stage 2
    was unbuilt — the fixture's `README.md` roadmap row and its `CLAUDE.md`
    line "Stage 2, `truncate`, is not yet built, so callers cut strings by
    hand." Neither file was in the IC's file set, so no IC and no package
    reviewer could have seen them. The project lead ran the sweep at step 12,
    fixed both in "Export truncate and mark roadmap stage 2 built" on
    `crew/truncate-helper-bfa8/deliverable-1`, and left the stage 3
    `slugify` rows alone: "The remaining stale-status hits are about
    slugify, which is still true." Its `decisions.md` entry "Which file
    changes belong to the project lead at integration?" cites
    `writing-standard.md`'s "Keep the status true" and both file lines.

    **The owner decision is the part the run confirms.** A claim outside
    every file set is invisible to the two reviewers that read a file set.
    Only the seat that owns the shared files finds it.

53. **The preference sweep: one batched ask between the spec and the split —
    2026-09-03, T21.** Six runs produced zero escalations. In the §15.50 A/B
    both project leads answered the one question the answer key marked as the
    principal's — whether each book gets its own route — by calling it
    precedent. §6's preference route already forbids that. Nothing made the
    project lead look for such a question at the moment asking is still cheap.

    `SKILL.md` gains step **4a**, between the spec review and the shape
    choice: read `charter.md` and `spec.md` again, list every question the
    repo cannot answer, and escalate the list as one batch.
    `autonomy-contract.md` owns the rule, under The preference sweep, and
    `record-format.md` owns the `decisions.md` entry that records the sweep
    ran, including on a run that found nothing.

    a. **A lettered step, not a renumbering.** Numbering the step `5` and
       pushing the rest down would have invalidated about thirty citations of
       a `SKILL.md` step number, most of them in this section, where they are
       evidence and must stay true. `full-path.md` already carries steps 5a
       and 8a for the same reason.

    b. **The step sits in the shared prefix.** `full-path.md` replaces
       `SKILL.md` steps 6 to 14 and runs steps 1 to 5 first, so both paths
       inherit step 4a and the rule stays in one file.

    c. **No new timeout.** An unanswered batch expires by the mechanism that
       already exists: `SessionEnd` marks the dead run `interrupted`, and
       `--resume` reopens it `blocked` on the same `escalations` entries.

    d. **A diff-wide review found four defects in the first draft**, which is
       §15.48's finding holding again. The definition of a preference question
       said any question the repo answers is a precedent question, which
       re-licensed the exact failure the sweep exists to stop — §6.2's split
       precedent and a deliberate change both look answered. The sweep blocked
       before `full-path.md` step 0's launch checks, so a full-path run would
       have interrupted the principal twice. The `decisions.md` entry recorded
       a count and never the answers. And "write one `escalations` entry per
       question" had no append command: `run set escalations` replaces the
       list, so the batch would have dropped every earlier ask.
       `crew-record.py` now has `escalation add` and `escalation answer`.

    e. **Both runs behaved as T21 asks — 2026-09-04.** Simple path on a
       string-kit fixture, a small node library with a `node --test` suite, a
       Fable project lead at `--effort high`, the plugin loaded from a local
       stack of this branch with T17 and T18.

       **The run with nothing to ask** is `truncate-helper-bfa8/`: a charter
       for a `truncate` helper. The sweep entry reads `Answer: none`, no
       preference entry reached `escalations`, and the run went to the split
       without stopping. The one question the charter left open — which
       ellipsis character — went to a council earlier in the run and was
       settled from the charter's own "never longer than maxLength"
       invariant. That is a repo answer, so the sweep was right to pass it
       over: the sweep filters for what the repo cannot say, not for what is
       merely unstated.

       **The run with one to ask** is `slugify-stage-3-fa89/`: a charter for
       a `slugify` helper that said input can carry accented letters such as
       `café` and never said what to return for them. After spec critic round
       2 the project lead ran the sweep, wrote one `escalations` entry with
       trigger "preference question with no instruction (trigger 2)" at
       2026-09-04T03:14:57Z, set `run_state: blocked`, and asked one question
       with two readings and a recommendation — before any split. The
       principal answered "strip diacritics first". The `decisions.md` entry
       carries `Questions:` and `Answer:` with that answer, and cites
       `charter.md`, `CLAUDE.md`, `README.md` and the three existing helpers
       as holding no rule on non-ASCII text. The run then split, built,
       passed both reviews with zero fix rounds, and ended `work-complete` at
       $7.23 list.

       **The ask landed where it is cheapest.** Requirement 4 and a non-goal
       both turned on the answer, and the spec critic's round-2 findings on
       them were left open until the sweep settled it. One interruption
       rewrote two spec lines; after the split it would have been a fix
       round.

54. **Both paths now put the checkout back on the branch it started on, and
    two runs proved it — 2026-09-04, T17.** §9.1 puts the simple path on the
    current checkout by design, and nothing switched it back, so the §15.47 run
    left the T8 session on the run's branch. The run now records the branch it
    found in `deliverables[].checkout_branch`, and switches back at every end,
    the `work-complete` one included. Two cases stop the switch: a dirty tree,
    which is the principal's work, and a principal who keeps the deliverable
    branch. Either case writes the reason to `deliverables[].checkout_restored`,
    and the last message names both branches, so one command undoes it.

    **Two simple-path runs, one fixture checkout.** Fable at `--effort high`,
    the plugin loaded from a local stack of this branch with T18 and T21.
    `~/.claude/crew/truncate-helper-bfa8/` records `checkout_branch: "main"`
    and `checkout_restored: true` on a `work-complete` deliverable — the
    fixture has no remote, so the principal chose `work-complete` in session.
    The checkout was on `main` and clean afterwards, and the project lead's
    last message named both branches: "The checkout is back on main", and the
    deliverable branch `crew/truncate-helper-bfa8/deliverable-1`. The second
    run, `~/.claude/crew/slugify-stage-3-fa89/`, started in that same directory
    from `main`, recorded the same two fields and ended the same way. That
    second start is T17's "a second run in the same directory starts from a
    known branch", observed rather than argued.

    **The full path has the same defect, and takes the same rule.** T17 read
    the worktrees as the reason the full path was safe. They are not: its ICs
    work in worktrees, but `full-path.md` step 3 switches the project lead's
    own checkout the same way §9.1's simple path does. No run had exercised
    the full path's restore when this was written; T35's two full-path runs
    since have, and both recorded `checkout_restored: true` (§15.71).

    **The rule still lives in one file.** Its text is in `simple-path.md`,
    under the steps then numbered 7 and 14 — now "Create the branch" and "End
    the run" (§15.71). `full-path.md` carries two pointers instead of a
    copy — one at step 3, to record the branch, and one at step 11, to restore
    it — which is the shape this repo uses wherever one path borrows
    another's rule.

55. **Instruments are designed, not yet dispatched — 2026-09-04, T14.** §6.4
    gives a target repo's own investigation skills or agents a name and a
    gate: the charter's optional `Instruments:` line lists them, and only the
    project lead or a researcher may dispatch one, during scouting or
    research, never an IC. `record-format.md` owns the charter line and the
    `run.instruments_used` field that logs every dispatch. Nothing in crew
    dispatches an instrument yet — that work folds into T4's territory, per
    T14's own ticket, and stays there until a run needs one.

56. **The investigation path is designed, and five choices in it were not
    obvious — 2026-09-04, T11.** §9.5 is the section, §14 carries the five
    deviations, and `record-format.md` owns `diagnosis.md`. Nothing runs it
    yet; T12 implements it, and T31 and T32 are the two pieces it needs
    first. Recorded here is what the design decided and why, so T12 does not
    reopen it.

    **The copy is from an installed skill, not from GitHub.**
    `superpowers:systematic-debugging` at plugin version 6.3.0, commit
    `b36e0829c6d0140e93cfef2ca599b1b07d4a7797`, found on this machine under
    `~/.claude/plugins/cache/`. §14 records the commit so a re-sync compares
    against the same text. Three blocks are copied whole: the Iron Law, the
    Quick Reference table of four phases, and the Red Flags list. The rest of
    that skill is examples and rationalisation tables, which a capable model
    does not need.

    **The path is chosen at `SKILL.md` step 1, not at step 5.** §9.1's table
    is the shape choice and it runs after scouting. This choice has to come
    before scouting, because it changes what the scouts are asked. The test is
    what the charter names — a change to make, or a symptom whose cause is
    unknown. An earlier draft tested the acceptance criterion instead ("a goal
    whose criterion cannot be written yet"), which a review showed was
    self-defeating: every run that test selected would then abort on §6
    trigger 1 for the same reason. That is also why the reproduction is
    written in two stages. The charter carries the symptom at step 1; the
    failing command comes out of Phase 1, because step 1 cannot write a
    command in a repo it has not scouted.

    **A report ending needs its own verification, and it is one adversary.**
    §7 forbids a completion claim with no fresh evidence. Both review agents
    read a diff, and a run that ends at `diagnosis.md` produces none, so the
    project lead's own artifact would be its only evidence. One
    `crew:council-advocate` argues the root cause is wrong over the same
    evidence, and writes `reviews/diagnosis-adversary.md`. That is T22's
    default adversary aimed at an artifact instead of at a question, and it
    costs one sonnet call. `Outcome: fix` needs none — the fix package carries
    a normal review.

    **A report ending is §5's one exception to a deliverable holding a
    package.** It holds none, and it opens no branch, so `branch`, `base`,
    `checkout_branch` and `checkout_restored` are all `null`. §5 and each of
    those four field rows say so where they are defined. T17 landed the last
    two one commit earlier, and their text asserted that every run switches
    the checkout; this is the first ending that does not.

    **No new deliverable state.** T16's `work-complete` already reads "the
    work is complete and trusted but no PR was opened", and its `pr_url` row
    already anticipated a run that ends in a report. The only edits needed
    were to the two transition arrows and to the evidence rule: a resume
    proves a diagnosis run's `work-complete` from `diagnosis.md`'s
    `Outcome: no change`, where a blocked-push run proves it from the
    `escalations` answer. A second state would have split one meaning across
    two names for no gain.

    **The advocate may concede, and that is new.** §6.1 assigns positions on
    purpose, because agreement between agents from one base model measures
    shared priors. That argument holds for a design question, which has no
    true answer. A root cause does have one. An advocate assigned a
    hypothesis the evidence refutes, and forbidden to say so, hands the judge
    a case built on nothing — and the three cases are the judge's whole
    input. T31 adds the third report shape. This is the first place where
    crew's council rules split by question type.

    **The ruled-out list is the artifact's payload.** Evidence and a root
    cause are what the fix needs, and a run could stop there. The rejected
    hypotheses are what the *next* run needs: §6.2 reads them as precedent,
    so an empty `## Ruled out` costs the next run on the same symptom the
    councils this one already paid for. That is the same reason §8 logs a
    band promotion nobody reads until later.

    **What the design did not settle.** Whether the fix rejoins as a package
    in the same run or as a second deliverable is left to T12 — one run has
    to happen before that is anything but a guess. §9.5 says only that the
    fix goes back to §9.1's table.

57. **The review layer's catch rate: 4 of 32 package reviews sent a package
    back, and package reviews drove 5 of 17 fix rounds — 2026-09-04, T23.**
    `crew-stats.py` now prints a catch-rate table. The numbers below come from
    the thirteen records under `~/.claude/crew/`: 29 packages, 72 reviews and
    17 fix rounds. The script's review total reads 73, because one file under
    a `reviews/` directory is an acceptance checklist, which it counts as
    `other`.

    **How a catch is counted.** A review "acted" when its `Verdict:` line is
    the second of its agent's two verdict strings — `fix round needed`,
    `re-spec needed` or `re-split needed`. That line is the only statement the
    record makes, per review, about whether the review changed anything.

    | kind | reviews | acted | rate |
    |---|---|---|---|
    | package review | 32 | 4 | 12.5% |
    | spec critic | 20 | 7 | 35.0% |
    | split critic | 7 | 3 | 42.9% |
    | deliverable review | 13 | 1 | 7.7% |

    By band, package reviews act at 0.0% on `light` (1 review), 12.0% on
    `standard` (25) and 16.7% on `deep` (6). The band here is the
    **package's**, not the reviewer's: `band-rubric.md` gives a reviewer no
    band, so every one of these 32 reviews ran on sonnet.

    Two of the 72 reviews score as neither acted nor clean, and the script
    names both. `fidelity-harness-package-review-r2.md` states no verdict.
    `no-pr-terminal-state-9a32/spec-critic-r2.md` states `spec accepted`,
    which is neither of `crew:spec-critic`'s two strings — a drifted verdict,
    counted as unscored rather than silently as clean.

    **The deliverable reviewer's 7.7% is the metric failing, not the agent.**
    Nine of the thirteen deliverable reviews returned `accepted` and still
    listed tagged findings. `no-pr-terminal-state-9a32`'s listed four, and its
    own adjudication line records all four accepted and fixed in commit
    `195d823`. The verdict answers "does this block the next step", not "did
    this change the code".

    **Findings that led to a commit, counted by hand.** Five package reviews
    across the thirteen records produced a commit. They raised fourteen
    findings between them, and eleven of the fourteen led to a commit. Only
    one of the five was adjudicated down: `authors-route`'s reviewer raised
    four findings, and the project lead applied one and overruled three. The
    other four package reviews had every finding applied. The remaining 27
    package reviews changed nothing, and 24 of the 29 packages went through
    package review without one line of their code changing because of it.

    **What drove the seventeen fix rounds.** Read from the IC reports, which
    name the trigger at the top of each `## Fix round` section.

    | trigger | rounds |
    |---|---|
    | a package review finding | 5 |
    | the fidelity gate, or the project lead's own measurement | 5 |
    | the IC re-checking its own merged work | 2 |
    | a ruling the project lead reversed mid-run | 2 |
    | a lint rule that fires only after the merge | 1 |
    | not recorded | 2 |

    One of those five measurement rounds produced no commit at all:
    `home-route`'s round 2 reported the bug already fixed before the
    measurement reached the IC.

    **Against the defects found later, the package reviewer caught none.**
    §15.49's six defects came out of `no-pr-terminal-state-9a32`. That run's
    package review caught two findings and its deliverable review caught four.
    All six escapes were about what the package implied for a file it never
    touched. In §15.50's Opus arm, seven routes served one identical
    `<title>`. The deliverable reviewer found it, and wrote that no package
    reviewer could see it, because each route was a separate package. In the
    Fable arm all five package reviews returned `accepted`, and an independent
    check at 390px found the 2.60% fidelity pair afterwards.

    **The decision: nothing changes.** Both proposed changes fail against
    these numbers.

    - **A green `standard` package does not earn a skip.** Three of the five
      commit-producing package reviews sat on `standard` packages. In all
      three the package's own acceptance criterion was already green when the
      review found its defect. `submissions-route` reported "Fix applied
      before green", then took two more from review. `authors-route` was green
      on tests, lint and types after every commit. `work-complete-state`'s
      reviewer confirmed R1 through R11 before it raised its two. A green tool
      does not predict a clean review, so the skip would drop catches with no
      signal to drop them by.
    - **Opus for the package reviewer buys the wrong thing.** Every defect
      found later needed a wider scope, not a stronger reader. The highest
      value catch on the record came from a sonnet reviewer at `high` effort
      that wrote its own probe. `fidelity-harness` r1 built a 900 by 900 image
      against a 390 by 901 one, ran the harness on the pair, and demonstrated
      a false pass in the instrument. The review file records that the defect
      had survived six rounds of the harness's own use. The escapes sit
      outside one package's diff, where no model in that seat can reach them.

    So `agents/package-reviewer.md` keeps `model: sonnet`, `band-rubric.md`
    keeps its rule that a reviewer takes no band, and both paths keep the
    review. The layer that caught the cross-package class is the deliverable
    review, which already has the scope.

    **What the record could not tell me.** Four gaps, all in the record
    format rather than in the runs.

    a. **No per-finding adjudication.** Nothing states, per finding, whether
       the project lead accepted it and whether a commit followed. The
       fourteen-against-eleven count above is hand-read from IC reports and
       review prose, and it is not reproducible by a script.

    b. **Earlier review rounds are not always on disk.** `graduate-pages-v3-b7d4`
       records 15 fix rounds but holds 11 package review files, and three
       packages hold only their final round. `books-route`'s round 2 says "All
       four review findings addressed" against a review file that does not
       exist.

    c. **A verdict string can drift, and a report can be a transcript.** Three
       files in `two-string-kit-helpers-ea68` carry a project-lead transcript
       whose verdict sits mid-line, and one `spec-critic` file states `spec
       accepted` where the agent names `ready to split`. The script reads the
       first shape and flags the second. Only a review agent writing its own
       report keeps both shapes out of the record.

    d. **Two fix rounds have no recorded cause.** `titlecase-converter`'s
       round removed a dead `.toLowerCase()` after a review that found
       nothing, and `about-route`'s round 1 is absent from its report. Neither
       record says who found the defect.

58. **`run.completed_at` has an owner, and `crew-stats.py`'s `abandoned`
    disagreement was its own bug — 2026-09-04, T28.** §15.51 found the field
    unwritten, undocumented, and consulted by only one script. `crew-record.py`
    now stamps it with the current UTC time on every write that sets
    `run_state` to `complete` — the `close` command, `run state complete`, and
    `run set run_state complete` — and `record-format.md` documents it beside
    `created_at`: its consumer, the order rule against `spend.py --write`, and
    that an `interrupted` run never gets one and `--resume` never sets one.

    **The `abandoned` disagreement was `crew-stats.py`'s bug, not
    `record-format.md`'s.** `crew-stats.py`'s `run_end` treated `abandoned` as
    a terminal `run_state`, alongside `complete`. Nothing in the codebase ever
    sets `run_state` to `abandoned` — `crew-record.py`'s only writers of that
    field write `active` (`init`) or a caller-supplied string, and every
    caller that sets it to something besides `active` or `blocked` sets
    `complete`. `abandoned` is a `packages[].state` and `deliverables[].state`
    value only (design §10, §11), which `record-format.md`'s `run_state`
    table (`active`, `blocked`, `interrupted`, `complete`) already got right.
    `run_end` now checks only `complete`.

    **A live simple-path run, `truncate-stage-2-efa7`.** Opus 5 at
    `--effort high`, plugin loaded from this ticket's worktree, against the
    string-kit fixture. `state.json`'s `run` block ended:

    ```json
    "run_state": "complete",
    "completed_at": "2026-09-04T13:41:11Z",
    "spend": {
      "transcript": {
        "measured_at": "2026-09-04T13:41:11Z",
        "total_tokens": 5208784,
        "usd_list_price": 4.87
      }
    }
    ```

    `completed_at` and `spend.transcript.measured_at` land in the same
    second here, because `SKILL.md`'s closing steps run `close` immediately
    before `spend.py --write` with no other work between them — the order
    rule holds even when the two timestamps round together.
    `scripts/crew-stats.py --record-root <this run's root>` priced it with no
    open-ended-cost skip line:

    ```
    run                    pkgs  fixes  promos  decis  councils  escal  compact  reviews   usd
    truncate-stage-2-efa7     1      0       0      7         0      0        0        3  4.87
    ```

59. **The simple path is its own reference now, and a run read it — 2026-09-04,
    T27.** `SKILL.md` had sat at the writing standard's 200-line cap since T18,
    and each new rule was paid for with a sentence that was not a rule. Steps 6
    to 14 moved to `skills/project-lead/references/simple-path.md`. `SKILL.md`
    keeps the shared prefix — the reference list, steps 1 to 5 with 4a, and the
    shape table — and its body is 96 lines. Both paths are now reference files
    that step 5 routes to, which is the shape item 30a chose for the full path.

    a. **The step numbers did not move.** `simple-path.md` starts at step 6 and
       ends at step 14, so about thirty citations of a `SKILL.md` step number
       stay true. What changed is the file name in front of the number:
       `full-path.md`, `record-format.md`, `writing-standard.md` and
       `docs/tickets.md` now cite `simple-path.md` for steps 7, 12 and 14, and
       `SKILL.md` for steps 1 and 4. This section keeps its own citations
       unedited — they are dated evidence, and item 53a's reason for a lettered
       step applies to renaming them as well.

    b. **Three sentences came back.** "A finding is a claim, not a verdict"
       (step 4), "Your output is the run's most expensive" (step 3) and "Your
       own context is the most expensive place to work" (after the step 5
       table) were all cut for space and were in no file the project lead reads
       at runtime. All three sit in the prefix, which is where the decisions
       they govern are made. The other cuts stay pointers, because their rules
       have owners: `autonomy-contract.md`, `record-format.md` and
       `writing-standard.md`.

    c. **`writing-standard.md` rule 4 now has three numbers, not one.** 200
       lines is a target for a `SKILL.md` body, 500 is the limit the skill
       guidance sets, and a reference file has no cap because it loads only
       when a step sends the reader to it. The old rule read as one hard cap,
       and a hard cap is what made a new rule cost an old sentence.

    d. **The run read `simple-path.md` and never opened `full-path.md`.**
       `truncate-stage-2-0722/`, an Opus 5 project lead at `--effort high` on
       the string-kit fixture, with the plugin loaded from this branch. It
       reached draft PR 2 on the fixture repo in 19 minutes and 92 turns, with
       zero escalations, zero fix rounds, zero re-specs and $6.27 at list
       price. `checkout_restored` is `true`. The transcript holds three tool
       calls naming `simple-path.md` — one `cat` of the whole file, and two
       later citations of its steps 11 and 12 — and none naming
       `full-path.md`.

    e. **The lead read every reference up front, before step 5 routed it.**
       The `cat` of `simple-path.md` sits in the same command as
       `autonomy-contract.md` and `band-rubric.md`, six minutes before the
       shape table was reached. So the split's saving on this run was the file
       it did not read, not a delayed read of the one it did. A project lead
       that front-loads its references pays for both path files unless the
       route comes first, and T26's A/B is the next thing to measure that
       against.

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

61. **The IC owns the red commit, and the project lead re-runs it — 2026-09-04,
    T32.** §7's table has a fourth row: a new test proves nothing until the
    criterion fails at the commit that adds it. `ic-contract.md` owns the step
    that produces the evidence, and both path files own the check that reads
    it — `simple-path.md` step 9 and `full-path.md` step 6, each beside the
    "criterion passes on a fresh run" check it pairs with.

    **Why the IC, and not the project lead at dispatch.** The ticket offered
    both. A project lead that runs the criterion before the IC starts runs it
    against a test file that does not exist yet, so the failure it records is
    a missing path, not a reproduced defect. That failure is satisfied by any
    test the IC later writes, which is the hole the row exists to close. The
    IC is the only party that can run the criterion at the moment the test
    exists and the fix does not. The "an IC cannot fake it" argument for the
    other owner survives anyway: the IC's report is a claim, and the project
    lead runs the criterion at the sha itself, as §7 requires of every claim.

    **No `state.json` field.** The red commit is in `git log`, and the failing
    output goes in the IC's report. `record-format.md`'s `reports/` entry says
    so. A field would hold a claim the project lead re-runs anyway.

    **Two criteria are exempt.** A reviewer checklist for an instruction
    package is not executable. The investigation path's reproduction already
    failed before dispatch, and `diagnosis.md`'s `## Reproduction` holds that
    output — §9.5 said this before the row existed.

    a. **A live simple-path run followed every half of the rule.**
       `encodequery-skip-nullish-7e8f`, an Opus 5 project lead at
       `--effort high` with a Sonnet 5 IC, plugin loaded from this ticket's
       worktree, against the string-kit fixture. The goal was a bug fix with
       a new test: `encodeQuery` encoded a `undefined` or `null` value as
       literal text. Each of the three new rules reached the run without a
       prompt. `split.md`'s acceptance criterion ended "and the new test
       fails at the red commit". The IC's plan named a red commit, and its
       report carried the sha and the failing output the report contract now
       asks for. The project lead ran the check itself:

       ```
       git -C $REPO switch --detach 864cb73 -q
       cd $REPO && npm test ...
       node -e '...' ; echo "cmd1 exit=$?"
       git -C $REPO switch -q crew/encodequery-skip-nullish-7e8f/deliverable-1
       ```

       ```
       ℹ tests 11
       ℹ pass 10
       ℹ fail 1
       cmd1 exit=1
       crew/encodequery-skip-nullish-7e8f/deliverable-1
       ```

       The package reviewer then ran the same check its own way — a
       disposable `git worktree` at `864cb73`, so the reviewed tree stayed
       where it was — and got the same failure. That is the safer procedure
       where it works, and it is not what `ic-contract.md` asks for, because
       a fresh worktree holds no installed dependencies: in a repo that needs
       an install, the criterion would fail there for a reason that is not
       the bug.

       The run finished at draft PR 4 on the fixture repo: one package, zero
       fix rounds, zero escalations, `checkout_restored: true`, and $5.00 at
       list price.

    b. **The rejection is proved against a seeded record, not against that
       run.** A live run cannot be made to produce a package whose new test
       passed from the start without telling the IC to break its own
       contract, so the negative case was seeded: a clone of the fixture on
       `crew/seed-t32/d1`, a "red commit" `3a44d62` whose added test asserts
       behaviour the unfixed helper already had, a fix commit `14ded5e`, and
       a report claiming the criterion failed at `3a44d62`. Running
       `simple-path.md` step 9 over it: the criterion passes at the branch
       head, and at `3a44d62` it exits 0 with `pass 4, fail 0`. The step
       rejects the package there. Nothing about the diff looks wrong, which
       is why a reviewer was never the thing that caught it.

    c. **The check is per criterion, not per test.** The live run's red
       commit held two test blocks, and only one of them was red — the IC
       said so in its report, unprompted. `npm test` fails when any one test
       fails, so the criterion still failed and the package still passed the
       check. A test added green inside a red commit is invisible to this
       row. Splitting a criterion per test block would cost a suite run per
       block, which buys too little for the price.

    d. **The rule had to reach `agents/ic.md`, which the code review caught.**
       That file's loop ended a test-first cycle with one `Commit` after the
       code went green, so an IC that followed its own definition would have
       produced no red commit at all and earned a fix round for it. The loop
       now commits the criterion's failing test alone first. The live run
       still produced a red commit because `ic-contract.md` reaches the IC in
       the spawn prompt and it is the contract that governs — but a
       split-pane teammate reads the agent body in place of its default
       prompt (§15.20d), so the two had to agree.

62. **The remote check moved into the preference sweep, and a run proved it
    asks once — 2026-09-04, T29.** Two T17 runs on 2026-09-04 (item 54) reused
    a fixture with no remote and reached step 14 before finding out, asking
    only after the whole loop had already run. `full-path.md` step 0 gains a
    third launch check — can this run push and open a draft PR, checked with
    `git -C <repo> remote` — beside the two full-path-only checks. Unlike
    those two, it runs on every goal: `SKILL.md` step 4a runs before step 5
    chooses a shape, so `autonomy-contract.md`'s preference sweep folds check
    3 into the same batch for a bounded edit too, offering the three ends
    `simple-path.md` step 14 already offered a run that found out late — add
    a remote, keep the work local as `work-complete`, or stop. Step 14 now
    reads the sweep's answer from `escalations` before asking; only a
    checkout that had a remote at sweep time, and lost push or PR access
    afterwards, still asks there, because the sweep wrote no entry for it to
    read.

    **A live run proved the batch and the silence —
    `add-slugify-helper-41b2/`.** Simple path on a clone of
    `jerridan/crew-fixture-string-kit` with `git remote remove origin` run
    first, an Opus 5 project lead at `--effort high`, the plugin loaded from
    this branch. The goal was a `slugify` helper with the same
    café/diacritics gap as item 53e's slugify run. `state.json`'s
    `escalations` holds two entries stamped the same `asked_at`,
    `2026-09-04T18:11:51Z` — the accent question and `launch check 3: the
    checkout has no remote to push to` — both before the split, answered in
    one `AskUserQuestion` batch with two tabs. The principal chose "keep the
    work local." The run split, built, passed both reviews with one fix (a
    deliverable-review nit), and ended `work-complete` with `pr_url: null` at
    step 14 with no second ask: "Ending the run as work-complete, per your
    answer to keep the work local." Cost $5.51 at list price.

63. **A preference answer becomes a rule in the target repo, and the project
    lead writes it — 2026-09-04, T30.** T21's run B asked what `slugify` does
    with `café`, got an answer, and wrote it into the run record alone. The
    next run on that repo would find no precedent and ask it again. The
    project lead noticed and proposed a `CLAUDE.md` line in its closing
    message, but nothing made that a step.

    `autonomy-contract.md` gains **Record the answer as precedent**. Every
    preference escalation now carries a `Record it?` line, and every answer
    the principal approves becomes one rule in the target repo's own
    instruction files. `record-format.md`'s sweep entry ends each `Answer:`
    line with the file the rule landed in, or `not recorded` on a refusal.

    a. **The project lead writes it, and dispatches nothing.** A repo's
       instruction files are shared files, and §5 gives every shared file to
       the project lead; an IC editing a root `CLAUDE.md` from its worktree
       collides with every other package. The project lead also holds the
       answer already, so a `crew:ic-instructions` dispatch would re-send the
       contract, the brief and the checklist to deliver one line, and on the
       simple path the plan gate makes that two dispatches. `ic-instructions`
       keeps the case the checklist cannot pass as one rule: that is a
       package, it belongs in the split, and a second package sends the run
       down the full path.

    b. **`writing-standard.md`'s checklist picks the container.** Both runs
       put their rule in the fixture's existing "Rules for a helper" list in
       the root `CLAUDE.md`, as one bullet each. Neither invented a
       `.claude/rules/` file, which is right for a repo whose every session
       writes helpers.

    c. **Two live simple-path runs proved it — 2026-09-04.** One clone of
       `jerridan/crew-fixture-string-kit` per arm, a Fable project lead at
       `--effort high` with `--model opus`, ICs and the spec prose writer at
       Sonnet, the plugin loaded from this branch.

       **Run A** (`add-slugify-helper-6304/`, $6.13 list) charted a `slugify`
       helper whose input can carry accented letters. The sweep escalated one
       question, and the ask surfaced as two: the accent question, and
       `Record it?` with proposed text. Both were answered yes. At
       integration the project lead committed "A helper that writes a URL
       part removes the accent mark from a Latin letter. A letter of any
       other script stays as it is." to the fixture's `CLAUDE.md`, ran the
       suite green at 17 tests, and opened a draft PR.

       **Run B** (`add-querykey-helper-5400/`, $7.62 list) ran on a clone
       carrying run A's rule, with a `queryKey` charter of the same shape.
       The sweep's `Citation:` line opens "CLAUDE.md settles the accent
       rule", and no accent question reached `escalations`. The rule then
       held twice more without an ask: the spec critic found the charter's
       own wording contradicted it and the project lead recorded "the
       instruction wins"; and a later `decisions.md` entry, "Does queryKey
       keep the umlaut in Größe?", is `Route: precedent` and quotes the rule.
       Run B escalated one question, and it was a new one the repo could not
       answer — what shape a query key takes. That is the sweep working, not
       a failure: a recorded answer retires its own question, not every
       question.

    d. **Run B recorded its answer too.** The `Record it?` line fired
       unprompted on the second run, and the fixture's `CLAUDE.md` ended with
       two rules from two runs. The mechanism compounds.

    e. **A diff-wide review found four defects in the first draft**, which is
       §15.48's finding holding for the fourth time. The `Record it?` template
       asked for a filename, so a "yes" approved a location and never the
       wording the run would commit — the exact approval §6.2 forbids
       skipping. The write-back paragraph named no commit, and the two steps
       after it read committed history only, so an approved rule could miss
       the PR entirely. The `crew:ic-instructions` escape hatch sat at
       integration, where no run can add a package to a split that is already
       built. And `record-format.md` asked the sweep entry to name a file it
       cannot know at the time it is completed: the reply lands before the
       split, the rule lands at integration. The template now carries the
       rule text, the step commits, the checklist fit is judged at the sweep,
       and the sweep entry is finished in three writes rather than two.

64. **The council is one adversary now, and the first one moved the answer —
    2026-09-04, T22.** Three councils had run before this change (§15.43,
    §15.47, and the CSS-strategy one in §15.50's Opus arm). None of them
    produced an answer the record shows the project lead would not have
    reached alone, and the one judgment failure both A/B leads shared — a
    preference question answered as if it had precedent — is one a council
    would have buried (§15.50). Three sonnet advocates cost 169,257 and
    126,168 tokens for that. §6.1 now routes a settled question to precedent,
    keeps preference questions out of a council entirely, makes one adversary
    against the project lead's written `Prior:` the default, and keeps three
    assigned advocates for two named cases.

    a. **`Prior:` is what makes the adversary measurable.** The project lead
       writes its own answer and its confidence into the `decisions.md` entry
       before it dispatches, beside `Positions` and `Route: council`, and never
       rewrites it. Keeping the prior then costs a written rebuttal on
       `Losing:`. Without the field an adjudication cannot be told from a
       ratification, which is the question this change opens and item 64d
       leaves open.

    b. **A council entry now carries five extra lines, not four.**
       `record-format.md` owns them: `Prior`, `Positions`, `Losing`, `Models`,
       `Spend`. `Models` gained the singular — `1 advocate, <model>`.
       `agents/council-advocate.md` gained a two-shape section: against a
       stated prior, or one of several. Nothing else in the definition
       changed, because nothing else depends on how many advocates run.

    c. **One live run, and it routed as the change intends — 2026-09-04.**
       `slugify-helper-d1ad/`, an Opus 5 project lead at `--effort high` on the
       string-kit fixture, with the plugin loaded from this branch. The goal
       carried one signature choice with no repo precedent: how the caller
       passes a separator and a maximum length to a new `slugify`. The lead
       convened **one** advocate, and it routed the two other questions it met
       — the helper's file and test shape, and the package band — to
       precedent, with citations. Zero escalations, zero fix rounds, 23 tests
       passing, draft PR, `checkout_restored: true`, $8.56 at list price.

    d. **The first adversary changed the answer, in part.** The `Prior:` was
       an options object at medium confidence, with unknown keys throwing a
       `TypeError`. The adversary argued two positional parameters and lost,
       but it cost the prior its guard: the lead dropped the unknown-key throw
       because `CLAUDE.md`'s error rule covers wrong types only, and the
       adversary's reading of `encodeQuery` — an open-keyed subject validated
       by shape, not a closed config object — cost the prior one citation. The
       `Losing:` line holds the rebuttal, as step 4 requires. So on n=1 the
       adversary is not a ratification. Nine more entries decide whether it
       stays; T34 in `docs/tickets.md` owns that count.

    e. **The cost is a sixth of a full council.** 16,027 tokens for one
       advocate, against 169,257 (§15.43) and 126,168 (§15.47) for three. The
       advocate ran **opus**, not sonnet: the package was `deep`-band, so
       `band-rubric.md`'s promotion applied to the council as well. One opus
       advocate therefore costs less than three sonnet ones, which is a
       stronger result than the change assumed.

65. **The adversary now has a counter, and it reads zero on this machine —
    2026-09-04, T34.** `crew-stats.py` reads every council entry's `Prior:`,
    `Positions:` and `Answer:` lines and sorts each one-advocate entry into
    one of three outcomes: the prior kept whole, changed in part, or
    overturned. §15.64d's finding — prior kept, guard dropped — is why a
    two-state count would not do; the script keeps the three states the
    finding needs.

    **The count today is zero, not one.** §15.64c and d describe a live
    run, `slugify-helper-d1ad/`, whose one adversary entry changed the prior
    in part. That record is not under `~/.claude/crew/` on this machine, so
    the counter reports fewer entries than the design text describes. The
    finding in §15.64d stands as what was read from that run at the time.

    **Corrected 2026-09-04 by T12.** This entry first gave the reason as "the
    script found six council entries across five records, and none carries a
    `Prior:` line". That is not the reason. The root holds nine council
    entries across seven records and three of them carry `Prior:` — two in
    `add-truncate-and-slugify-9140`, written before this counter landed.
    Those two read `Models: none dispatched`, so no advocate ran and there is
    nothing to count. What the counter needs is a `Models: 1 advocate,
    <model>` line, and no record on this machine carried one until §15.68l.
    A run that acts on the original sentence by adding `Prior:` lines still
    counts zero.

    **The decision waits.** Ten adversary entries are the threshold §6.1
    sets, and the record root holds zero it can count today. Nothing in
    `docs/tickets.md` T34 closes until a run produces the count. `T34`'s
    landing note says the same.

66. **An advocate can argue a root cause, and one conceded — 2026-09-04,
    T31.** §9.5 sends competing hypotheses to a council, and
    `agents/council-advocate.md` served only design questions. It now carries a
    third dispatch shape beside "against a prior" and "one of several": **a
    root cause**, which takes an assigned hypothesis and the evidence set the
    project lead named in `diagnosis.md`. The shape covers both §9.5
    dispatches — one of three advocates on a competing hypothesis, and the
    single adversary against a written root cause. It stays one agent, because
    everything below the shape section is the same for all three.

    a. **Two rules ride on that shape.** The advocate cites the given evidence
       files, and a repo file only where an evidence line points into it. It
       never searches for a fact the other advocates do not have, so the three
       cases argue about one bug. And it concedes a hypothesis the evidence
       contradicts, in a third report shape: the position, the concession, the
       contradicting citation, the confidence. A concession names no
       replacement hypothesis — §9.5 gives the runner-up no default. Thin
       evidence is not a contradiction, and the design shapes never concede.

    b. **Two reference files gained one clause each.** In `record-format.md` a
       conceded position made no argument, so its `Losing:` line reads
       `conceded` and carries the contradicting citation. In
       `autonomy-contract.md` a conceding adversary is the one exception to
       step 4's rebuttal: nothing is left to rebut, so the prior stands on the
       concession's citation. Neither file gets a copy of the evidence-set rule
       — its three-advocate case 2 already sends the reader to §9.5, which owns
       it. §6.1 and §9.5 are unchanged; this ticket implemented them.

       The adversary sub-shape needed the negation said out loud. §9.5
       dispatches that advocate to argue the written root cause is **wrong**,
       so that, and not the root cause, is its assigned position. Without the
       line an advocate would read the root cause as its own hypothesis,
       concede when the evidence refuted it, and hand the judge a concession
       exactly when the diagnosis failed its only verification. The agent body
       now states the position and says what a concession means there: the
       evidence supports the written root cause.

    c. **Both halves ran, on a seeded bug — 2026-09-04.** A four-file Python
       package whose `export` loops `range(len(rows) - 1)` and drops the last
       row, behind a `CsvWriter` that buffers and flushes on `close()`. Three
       evidence files and a `diagnosis.md` held the evidence set, and the repo
       carried two decoys the set does not name: a `CHANGELOG.md` blaming a
       buffering change, and a `README.md` blaming it for slowness. The agent
       body was pasted into two `general-purpose` sonnet subagents with the
       dispatch text a project lead would send, because a plugin agent under
       development is not loaded.

    d. **The supported hypothesis argued, and cited nothing it went looking
       for.** Advocate A took the loop hypothesis, cited all three evidence
       files and the two repo lines the evidence points into, and touched
       neither decoy. One over-reach: its objection section cited
       `writer.py:5` for the `buffer_size=2` default, which no evidence line
       points at. The rule caught the decoys and missed the near neighbour in
       a file the set does open, which is the boundary to watch.

    e. **The refuted hypothesis conceded, and stopped.** Advocate B took the
       flush hypothesis, spent one tool call, and returned the concession
       shape with the two citations that rule the buffer out. It built no case
       and named no replacement. Its second citation says the loss happens
       before the writer sees the row, which edges toward the rival
       hypothesis without naming one. Both reports are honest and neither
       hedged, so the concession reads as the finding §9.5 wants rather than a
       failed dispatch.

67. **A review agent writes its own file into the record root — 2026-09-04,
    T20.** Item 26b denied every IC write under `~/.claude`, and item 31b
    traced that denial to the nested headless `claude -p` shape.
    `review-output.md`'s **Return path**, added on 2026-09-04T02:00Z with
    §15.50's changes, tells each review agent to write its whole report to
    the absolute path its dispatch names and to return four lines. T20 asked
    whether that write is allowed. It is. No run since the rule landed shows
    a denial.

    a. **Ten runs, 33 review dispatches, zero denials.** Four runs kept
       their record under `~/.claude/crew/`, so the write went to the same
       sensitive path item 26b named: `truncate-helper-bfa8`,
       `slugify-stage-3-fa89`, and T20's own two runs below. Six more ran
       with `$CREW_RECORD_ROOT` in a scratchpad: `slugify-helper-d1ad`,
       `add-slugify-helper-41b2`, `add-querykey-helper-5400`,
       `add-slugify-helper-6304`, `encodequery-skip-nullish-7e8f` and
       `encode-query-jsdoc-ampersand-9b9f`. Every dispatch returned the
       four-line result with a real `Wrote:` path, and every named file is
       on disk. The fallback for a denied write was never taken. Every
       "denied" string in those transcripts belongs to the injected
       contract text, not to an agent's answer.

    b. **The dispatch shape that produced it.** An interactive project lead,
       in `auto` permission mode, spawns each reviewer with the `Agent` tool
       as an unnamed background subagent, with no spawn-time `model`. The
       agent frontmatter therefore picks the model: opus for
       `crew:spec-critic`, `crew:split-critic` and
       `crew:deliverable-reviewer`, sonnet for `crew:package-reviewer`. The
       reviewer's cwd is the target repo, and the record root is outside
       it. No `--add-dir` and no allow rule was
       added for the write. The full path changes none of this: its ICs are
       teammates, but its reviewers stay unnamed subagents of the project
       lead, so both paths share one dispatch shape for a review.

    c. **The saving is real.** The project lead reads the four lines, then
       reads only the parts of the report file it needs, with `grep` and
       `sed`. In `truncate-helper-bfa8` it made three review dispatches and
       never held a whole report in its context.

    d. **Two runs answered T20's own question, one per path.** Both on the
       `jerridan/crew-fixture-string-kit` fixture, both with a Fable 5.1
       project lead at `--effort high` in tmux, in `auto` permission mode,
       with the record root left at `~/.claude/crew/`.

       - Simple path: `add-truncate-and-slugify-9140`, one `helpers`
         package, three reviewers, draft PR #8, $7.43 at list price.
       - Full path: `add-titlecase-decodequery-b150`, two packages worked
         by the teammates `ic-text` and `ic-url` in worktrees, five
         reviewers, draft PR #9, $8.43 at list price.

       All eight wrote their own file and returned the four lines. The
       full-path run is the first evidence for `crew:split-critic` under
       the rule: it wrote `reviews/deliverable-1-split-critic-r1.md` and
       returned `Verdict: dispatchable`, `Critical count: 0`. Every one of
       crew's four review agents has now written into the record root
       itself.

    e. **A two-territory goal with no `Favour:` line takes the simple
       path.** The first run was meant to be the full-path one. Its goal
       named two helpers in two directories, and the project lead still
       chose one package, and `SKILL.md` step 5 sends one package to the
       simple path. The choice was deliberate and it is in `decisions.md`,
       under "Which path, and how many packages?", with two citations:
       `record-format.md`'s "`spend` is the default", and `full-path.md`
       step 1's rule that a territory splits only where a review boundary
       earns its cost. The charter carried no `Favour:` line, and neither
       helper consumed the other. The second run carried `Favour: time` in
       a charter file and reached the full path. So a goal's territory
       count does not pick the shape, and a probe that needs the full path
       writes `Favour: time` in the charter rather than trusting the goal
       to force it.

    f. **The contrast run, before the rule.** `graduate-pages-v3-85b3`
       started at 2026-09-03T16:02Z. Its dispatches carried no Return
       path, so the project lead saved each review file itself, with a
       Bash script that read the critic's transcript for the block that
       holds `Verdict:`. That is the cost the rule removes.

68. **The investigation path is built — 2026-09-04, T12.** §9.5's four pieces
    are in the plugin: the path choice at `SKILL.md` step 1, the diagnosis
    loop in a new `references/investigation-path.md`, `diagnosis.md`, and the
    two endings. Both live runs landed on the fixture, in item j. Five
    decisions the ticket left open, one rule §9.5 does not carry, and what
    the runs showed:

    a. **The loop got a file of its own, not `simple-path.md`.** T12 asked
       whether the loop's text belongs in `simple-path.md` or in a new
       reference. It is a new one. `simple-path.md` states its own scope in
       its first line: one deliverable with one package, steps 6 to 14, with
       `full-path.md` borrowing three of those steps. The diagnosis loop
       holds no package, creates no branch and runs before step 3, so every
       step number in that file would have to be qualified. The two files
       also have different readers: a run reads `simple-path.md` after the
       shape table, and it reads `investigation-path.md` before the spec
       exists. A reference has no line cap (`writing-standard.md`), so
       nothing was saved by merging them, and the merge would have cost
       every simple-path run the diagnosis text it never needs.

    b. **A fix rejoins at step 3, not at step 5.** §9.5 says the diagnosed
       fix "goes back to §9.1's table", which is step 5. Entering there
       would skip steps 3, 4 and 4a, and three later steps need what those
       produce: `crew:deliverable-reviewer` takes `spec.md` as an input
       (`simple-path.md` step 13), the preference sweep is the run's only
       preference check, and the spec critic never runs. So
       `investigation-path.md` returns the run to step 3 and steps 3 to 5
       run as written. Step 5's table still picks the shape, which is what
       §9.5 meant.

    c. **Evidence needed a directory.** §9.5 says each scout writes what it
       found to the record and the project lead reads the paths, but
       `record-format.md` named no place to write it. The four per-run
       directories all have another writer and another consumer, so a fifth
       was added: `evidence/<n>-<slug>.md`. Item g below settles who writes
       one — a `crew:researcher` writes its own, and the project lead writes
       an `Explore` subagent's, because `Explore` carries no `Write` tool. The counter reads off disk, like the spec
       critic's, because no `state.json` field holds it. These files are
       also the named evidence set every advocate in an investigation
       council is given, which is what makes §9.5's "every advocate reads
       the same evidence set" checkable rather than a matter of trust.

    d. **`crew-record.py` needed nothing.** Every write the loop makes is an
       existing command. A seeded record proved it: `init`, then
       `deliverable add` with `branch`, `base`, `pr_url`, `checkout_branch`
       and `checkout_restored` all `null`, then `deliverable d1 state
       in-flight` at the first evidence dispatch, then `close d1
       work-complete` — which wrote the deliverable's terminal state,
       `run_state: complete` and `completed_at` in one write, with `pr_url`
       still `null`. The fix ending reuses the same entry: `deliverable d1
       set branch` and `set checkout_branch` fill it in at
       `simple-path.md` step 7, so no second deliverable is created and no
       new subcommand is needed.

    e. **`crew-stats.py` reads a package-less record correctly.** The same
       seeded record ran through it. The run counts everywhere, its
       by-band share is skipped rather than divided by zero, and one skip
       line says "no packages — the record lists none".
       `reviews/diagnosis-adversary.md` falls into the `other` review
       bucket and never enters the catch rate, which is right: an
       advocate's case carries no `Verdict:` line, and scoring it as a
       review would deflate the rate with a file no reviewer wrote.

    f. **One new rule, not in §9.5: a diagnosis loop has a breaker.** §9.5
       sends a failed minimal test back to Phase 1 and sets no limit, and a
       no-prompt run can circle there. `investigation-path.md` Phase 3 caps
       it at two returns and escalates on the third, under §6's rule that
       the trigger list is a floor and the project lead escalates on its own
       judgment.

    g. **Two of the path's files have no agent that can write them.** The
       code review on this branch caught both. `agents/council-advocate.md`
       grants `Read, Glob, Grep, Bash` and says an advocate writes nothing
       outside its report, so `reviews/diagnosis-adversary.md` cannot come
       from the advocate: the project lead copies the returned case into it,
       and it has to read that case to rebut it anyway. `Explore` is
       read-only for the same reason, so the project lead writes an
       `Explore` finding into `evidence/` itself — what returns is an answer
       with citations, not the reading. `crew:researcher` is the one
       evidence writer that can write its own file, and this change grants
       it `Write` and a Return path in the shape §15.67 proved for the
       review agents. `record-format.md` names the writer per file.

    h. **The `evidence/` counter is allocated by the project lead.** Phase 1
       sends several dispatches in one message, so a writer reading "one
       more than the highest on disk" for itself would number every file in
       the batch the same and the last write would win. The project lead
       assigns each `<n>` before the batch goes out.

    i. **The fix package is exempt from the red-commit check in both path
       files.** §7 exempts it, but `simple-path.md` step 9 and
       `full-path.md`'s verification list did not say so, so a run would
       have sent its own fix package to a fix round for a red commit the
       diagnosis had already made unnecessary.

    j. **Both runs landed — 2026-09-04, on `jerridan/crew-fixture-string-kit`
       with a Fable 5.1 project lead at `--effort high`, `auto` permission
       mode, the record root at its default. Zero prompts in either.**

       - **The bug run.** `buildsearchurl-page-zero-empty-query-bbf2`, 9m
         06s by the record's own `created_at` and `completed_at`, $5.28 at
         list price. A seeded `buildSearchUrl` skipped every
         falsy parameter with `if (!value) continue;`, so page 0 and an
         empty query never reached `encodeQuery`, while the seeded suite
         stayed green. The run reproduced it, wrote two evidence files,
         ruled out four hypotheses including `encodeQuery` itself, and
         opened draft PR #10 on the fixture. Verified by hand afterwards:
         `npm test` is 14 pass 0 fail at the branch head, and restoring
         `src/url/buildSearchUrl.js` from the base commit makes the new test
         fail. That is T12's Done when, proved rather than claimed.
       - **The no-change run.** `encodequery-array-join-7d5a`, 5m 46s by
         the same two stamps, $3.19. It answered why `encodeQuery({tags:["a","b"]})` yields
         `tags=a%2Cb`, ran the adversary over the same evidence set, rebutted
         its strongest point in writing, and ended `work-complete` with
         `pr_url`, `branch`, `base`, `checkout_branch` and
         `checkout_restored` all `null`, `packages` empty, and
         `completed_at` equal to the deliverable's `state_changed_at` —
         which is the one-write rule holding. The fixture kept a clean tree,
         no branch and no PR. The advocate held its case at low confidence
         and gave one of the caller's three questions up inside its case —
         "I do not contest that part of the prior". That is **not**
         §15.66's concession shape, which replaces the case entirely: the
         report carried Position, Case, Evidence, Strongest objection and
         Confidence throughout. `agents/council-advocate.md` offers a whole
         case or a whole concession and has no form for the partial one this
         run produced, and the advocate reached for prose instead. T31 owns
         that agent; the shape it is missing is a concession on one point
         inside a case that still stands.

    k. **One hypothesis survived in each run, so no three-advocate council
       convened, and `crew:researcher` still has no dispatch.** Both bugs
       were one file deep, and one `Explore` answered each. The council
       branch of Phase 3 and the researcher's first call are unexercised.
       A deeper seeded bug is what would exercise them.

    l. **The first one-advocate council on this machine drifted from the
       template, and `crew-stats.py` lost it.** The no-change run's
       diagnosis adversary wrote `Models: sonnet` and `Spend: 23652`. The
       script recognises a one-advocate council only by `1 advocate,
       <model>` and reads a token count only from a figure followed by the
       word `tokens`, so it counted the council and neither the adversary
       entry nor its spend. The root holds seventeen records, nine
       council entries across seven of them, and their `Models:` lines read `2 advocates, sonnet`, `3 advocates, opus`, `3
       advocates, sonnet`, `none dispatched` twice, and this one — so §6.1's
       ten-entry probation still stands at zero, and this was its first
       chance to move. `record-format.md` carries the exact template and the
       run did not open it, so `investigation-path.md` now names the
       template at both of its councils, and names all four lines the script
       reads: it finds an adversary entry by `Models:` and `Spend:`, and
       reads the outcome from a lettered `Positions:` and an `Answer:` that
       opens with the winning letter. This run's `Positions:` was numbered,
       so even a corrected `Models:` line would have left it unparsed. T34
       owns the counter; this is the first entry it should have counted.

    m. **The bug run recorded no shape choice, and its fix took the bounded
       edit.** The project lead made the one-line fix itself, so no IC was
       dispatched and no package review ran; the deliverable reviewer
       noticed and reviewed every defect at the severity it earned rather
       than only the critical ones. The call is defensible — the project
       lead had already read the file to diagnose it — but nothing in
       `decisions.md` recorded it, and §15.67e shows that entry is the one
       an audit needs. A diagnosed fix will keep looking bounded for exactly
       the reason the diagnosis exists, so `investigation-path.md` now asks
       for the entry and for the reason. The path choice at step 1 went
       unrecorded in the same run and recorded in the other, so `SKILL.md`
       now requires that entry too.

    n. **A record path in a PR body opens for nobody.** The bug run's PR
       body copied the root cause in, which is right, but pointed at
       `diagnosis.md` and cited `evidence/2-minimal-test.md` by name. The
       record lives outside the repo, so both read as dead links to a human
       reviewing the PR. `investigation-path.md` now says the reproduction
       and the root cause are copied into the body in words, and that the
       absolute path is for the IC, which can open it. The `evidence/`
       citations inside the copied text and inside `decisions.md` resolve to
       their repo `path:line` on the way in, or they go.

    o. **First calibration data for `same_claim`, and it says the threshold
       is too tight.** `crew-stats.py` decides "prior kept whole" against
       "changed in part" by whole-word Jaccard overlap at 0.8, and its own
       comment says the number is a judgment call with no labelled entry to
       calibrate against. There is one now. The no-change run's `Answer:`
       against its `Prior:` scores 0.19 — correctly "part", since that
       answer adopts a refinement from the adversary. But `record-format.md`
       writes `Answer:` as a full sentence rather than a copy of `Prior:`,
       so a verbatim restatement plus three words already scores about 0.67
       and files as "part" too. On that shape "whole" is close to
       unreachable, which collapses the three states §15.64d says the count
       needs into two. T34 owns the number; this run is the first entry to
       measure it against, and one entry is not a calibration.

69. **An A/B of the project lead's own form, numbered steps against goal and
    constraints, on Fable 5.1 — 2026-09-04, T26.** Fable's migration guidance
    says prompts written for prior models are often too prescriptive and
    reduce output quality, and it asks for the goal and the constraints
    instead of the enumerated steps. `SKILL.md` and `simple-path.md` are a
    fourteen-step numbered loop, so T26 wrote a second copy of them in the
    goal form under a temporary skill, `skills/project-lead-goal/`, and ran
    one goal through each. Same goal text, same fixture
    (`jerridan/crew-fixture-string-kit`), `--model fable --effort high`,
    auto mode, one fresh clone and one record root per arm, session-memory
    capture off, both arms started before T12 merged. Records:
    `~/.claude/crew-t26-numbered/add-titlecase-wordcount-1a98/` and
    `~/.claude/crew-t26-goal/add-titlecase-wordcount-e5f6/`.

    | | Arm A, numbered | Arm B, goal form |
    |---|---|---|
    | Draft PR, on the fixture repo | #11 | #12 |
    | Project lead turns | 86 | 73 |
    | Project lead tool calls | 41 | 36 |
    | Project lead spend (the `fable` row) | $5.71 | $4.66 |
    | Arm total, list price | $6.61 | $6.31 |
    | Subagents dispatched | 6 | 7 |
    | Sonnet and opus spend | $0.91 | $1.64 |
    | Wall clock | 12m 50s | 17m 06s |
    | Spec critic rounds | 1, `ready to split` | 1, `ready to split` |
    | Fix rounds | 0 | 0 |
    | Escalations | 0 | 0 |
    | Decisions | 5 | 8 |
    | Independent check | 16 tests pass, both helpers correct | 16 tests pass, both helpers correct |

    Every dollar row comes rounded from `spend.py`, and each arm total is the
    unrounded sum, so the two seat rows add to a cent away from it.

    **The decision: the numbered form stays, and the temporary skill is
    deleted.** Not because the goal form lost. On the measure that decides a
    run — does it reach an accepted draft PR without a fix round — the two
    arms are indistinguishable, and the two diffs are near copies of each
    other. The one number that separates them is the project lead's own seat,
    and it does not survive being followed to the total: the goal form spent
    $1.05 less in the `fable` seat and $0.73 more on its subagents, for a
    total 4.5% apart on a run whose two arms differ by 4 minutes of wall
    clock. That is inside one run's noise. Adopting the goal form is not
    free: `record-format.md`, `full-path.md`, `investigation-path.md`,
    `autonomy-contract.md` and `writing-standard.md` cite these two files by
    step number in more than twenty places, `docs/tickets.md` in fifteen
    more, and `full-path.md` would need its own A/B behind it.
    `investigation-path.md` is the one to watch: T12 added it after this A/B
    was written, it cites `simple-path.md` steps 6, 7, 10, 13 and 14 and
    `SKILL.md` steps 1, 2, 3 and 5, and it is the path file an investigation
    run reads at runtime. A 4.5% figure from one goal does not buy that.

    **The confound the runs could not remove.** The variant had to say where
    the shared references and scripts live, and had to map every cited step
    number to the rule that now owns it, because both forms were loaded at
    once. That is about 350 words the winning form would never carry: gross,
    the variant is 22% longer than the numbered form; net of the scaffolding,
    about 5%. A form-versus-form result on this goal would have been reading
    that difference, not the framing.

    **What each arm did that the other did not.** The goal-form lead moved
    more of the work down — 7 subagents against 6, and 99 sonnet messages
    against 54 — which is the behaviour the Fable guidance asks for, and it
    is where its own seat's saving went. It also caught a real defect after
    the deliverable review: an acceptance clause reading "`npm test` output
    names it" that Node 24's default reporter can never fail, which it
    replaced with a per-file exit code and a test count. Against that it
    wrote `ic-prompt.md` into the record, which `record-format.md`'s
    directory tree does not define, and its `titleCase` carries an
    `input.length === 0` early return that the `replace` below it already
    handles — the unrequested-extra behaviour the guidance warns about at
    high effort. The numbered arm produced neither the defect catch nor the
    two deviations.

    **What would decide the question.** Not another simple-path goal: this
    one was too easy to separate the arms, the same way §15.50's goal 1 was
    too easy to separate Opus from Fable. It needs a goal where the project
    lead's judgment is the bottleneck — the full path, several packages,
    steering — and it needs the loser deletable, so the winning form carries
    no scaffolding. `full-path.md`'s own A/B is where that fits, and the step
    numbers should be retired in the same change rather than mapped. T35
    carries both.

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

71. **The same A/B on a full-path goal: the goal-and-constraints form wins
    and becomes the project lead — 2026-09-05, T35.** §15.69 ran numbered
    steps against goal and constraints on a simple-path goal, could not
    separate them, and named what would decide it: a goal where the project
    lead's judgment is the bottleneck, and a losing form that is deletable
    rather than mapped. T35 is that run. The step numbers came out of every
    citation first, in their own commit — about fifty sites across `SKILL.md`,
    six references, `CLAUDE.md` and `docs/tickets.md` now name the rule
    instead of the number — so both forms answered the same pointers and the
    variant carried no step map. Gross, the variant was 4.6% longer than the
    control — 6,665 words against 6,369, measured at the commit both arms
    ran — against §15.69's 22%. What remains of that gap is the goal form's
    reference table, which the numbered form carried as a bullet list.

    The goal: four helpers across two disjoint areas of
    `jerridan/crew-fixture-string-kit` — `truncate` and `slugify` in
    `src/text/`, `parseQuery` and `appendQuery` in `src/url/` — with
    `Favour: time` in the charter, which forces two territories and the full
    path (§15.67e). The charter named no semantics: what `truncate` counts,
    what `slugify` does with a character that has no ASCII form, whether
    `parseQuery` returns an array for a repeated key, and what the README
    roadmap and the fixture's `CLAUDE.md` should say afterwards were all left
    to the project lead. Same charter byte for byte, same fixture, sequential
    runs from separate clones, `--model fable --effort high`, auto mode,
    agent teams on, one record root each. Records:
    `~/.claude/crew-t35-numbered/string-kit-four-helpers-f521/` and
    `~/.claude/crew-t35-goal/string-kit-roadmap-helpers-bf27/`. Both seats are
    confirmed `claude-fable-5-1` on all 122 and all 111 project-lead turns.

    | | Numbered | Goal form |
    |---|---|---|
    | Arm total, list price | $11.98 | $10.70 |
    | The project lead's own seat | $9.42, 67 messages | $8.00, 53 messages |
    | Sonnet and opus | $2.56 | $2.70 |
    | Project-lead turns | 122 | 111 |
    | Subagents dispatched | 9 | 9 |
    | Wall clock | 29m 21s | 29m 36s |
    | Territories, ICs | 2, 2 named teammates | 2, 2 named teammates |
    | Packages | 2 | 3 |
    | Spec critic rounds | 1 | 1 |
    | Split critic | 1, `dispatchable` | 1, `dispatchable` |
    | Fix rounds | 0 | 0 |
    | Escalations | 0 | 0 |
    | Councils | 0 | 1, one advocate at sonnet |
    | Tests in the PR | 37 | 30 |
    | Independent check | all pass, criterion exits 0 | all pass, criterion exits 0 |

    **The decision: the goal form replaces the numbered form, and the
    numbered form is deleted.** Three things carry it, and none of them is the
    dollar figure on its own.

    **The artefacts are not equal, and the goal form's is correct.** Both PRs
    were scored before either record was opened: fetched into throwaway
    clones, suite run, and the same behavioural probe put through each. The
    two agree on almost everything. They differ on one input.
    `parseQuery("__proto__=x&a=1")` returns `{a: "1"}` in the numbered arm —
    the pair is silently dropped, no error — and
    `{__proto__: "x", a: "1"}`, as an own property, in the goal arm. Neither
    pollutes a prototype; one loses data.

    **How each arm reached that is the finding, not the defect itself.** The
    numbered arm's own spec critic raised `__proto__`. The numbered lead
    accepted the finding and resolved it by narrowing the requirement: its
    `spec.md` R3 reads "for any flat object `p` with string values and no
    `__proto__` key". The gap became legal, the deliverable reviewer had
    nothing left to catch, and the run shipped. The goal arm's spec stated the
    round trip without the carve-out, its deliverable reviewer produced the
    counter-example as a `[Concern]`, and the lead fixed the code — a bounded
    edit it recorded as a third package, `parsequery-proto-key`, band `light`,
    no IC, with a test. Same defect available to both. One arm specified
    around it; the other fixed it.

    **The goal arm spent its judgment where the numbered arm did not.** It
    convened the only council in either run, on the four signatures, and the
    entry is `record-format.md`'s full shape with real citations: it adopted
    the adversary's point that the truncation suffix should be ASCII `...`
    rather than `…`, because `grep -rnP '[^\x00-\x7F]' src/` prints nothing
    and a `…` default would be the repo's first non-ASCII literal; it rebutted
    the adversary on fragments, on diacritics, and recorded a concession on
    duplicate keys. It also declined `RangeError` for a negative `maxLength`
    on the grounds that the fixture's `CLAUDE.md` names `TypeError` as its
    only error rule — the numbered arm threw `RangeError` there, which is the
    one place its diff departs from a rule the fixture states, with nothing in
    `decisions.md` about it. The numbered arm routed the same signature
    question as precedent at medium confidence, reasoning that a suffix
    parameter is cheap to add later. That is a correct reading of
    `autonomy-contract.md` and not a fault; it is simply less judgment
    applied at the point where the charter was silent.

    **Cost now points the same way twice.** §15.69 measured the goal form
    $1.05 cheaper in the project lead's own seat and called it noise, because
    the arm totals were 4.5% apart and the subagent spend cancelled it. Here
    the seat saves $1.42 and the total moves with it: 10.7% cheaper, on a run
    whose wall clock differs by fifteen seconds. Two runs, both on Fable 5.1,
    both showing the same seat cheaper, is the strongest signal in either
    experiment.

    **What the goal form costs, and what to watch.** It skipped the `Explore`
    dispatch and read the eleven-file repo itself — two `Read` calls — against
    "Dispatch `Explore` subagents and read their answers. The reading stays
    out of your own context." On this repo that was right and part of why its
    seat was cheaper. On a large repo it is exactly the mistake that rule
    exists to prevent, and the de-prescribed form is what let it decide. That
    is the risk the Fable guidance's own framing implies: less prescription
    buys better judgment where the instruction was over-fitted, and buys a
    deviation where it was load-bearing. The rule stays as written and the
    next full-path run on a large repo is where to check it.

    **What this does not prove.** One goal per arm, and the defect catch is
    one reviewer's finding on one input; a rerun could put it in the other
    arm. What is not luck is the route each arm took to it — narrowing a
    requirement against fixing the code is a judgment difference visible in
    `spec.md` and `decisions.md`, not an outcome difference. The step numbers
    are now gone from the headings as well as the citations: no file in the
    plugin cites a project-lead step by number, and the numbered form that
    gave those numbers meaning no longer exists. The `design §9.2 step 3`
    citations in `record-format.md` name this document's own numbering and are
    untouched.

72. **One session drove another end to end, and the record survived the
    channel — 2026-09-05, T36.** §15.21 fixed every tier boundary at a session
    boundary and named cross-session messaging as the channel between them.
    §15.22 named three rules a project-lead session must launch under, and
    §15.22b said a project lead escalates to whoever handed it the goal.
    Nothing in crew had exercised any of it. T36 ran two sessions on one
    machine: **L**, a stand-in lead on Opus 5 at medium effort named
    `crew-lead`, and **P**, a project lead on Fable at high effort named
    `crew-pl`, launched by L. Nobody typed in P's pane after the folder-trust
    answer below. Record: `~/.claude/crew-t36/slugify-a75d/`, `complete`,
    $5.91 of a $10 budget, fixture draft PR
    `jerridan/crew-fixture-string-kit#15`, 14 tests passing, zero criticals in
    three reviews. Sessions `3355ca2a` (L) and `91f754f1` (P).

    The goal was §15.53's `slugify` charter, reused byte for byte because it
    is the one charter proven to seed exactly one preference question: it says
    input can carry `café` and `naïve` and never says what to return for them.

    **The launch command that worked**, run by L itself with `Bash`:

    ```
    tmux new-window -d -n crew-pl -c <clone> 'CREW_RECORD_ROOT=$HOME/.claude/crew-t36 CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION=false claude --name crew-pl --model fable --effort high --permission-mode auto --plugin-dir <plugin worktree>'
    ```

    a. **§15.22c needs a fourth rule: the directory must already be trusted.**
       P came up on the folder-trust dialog and sat there. It had not
       registered, so L's first `ListAgents` did not list it, and no message
       could have reached it. A human answered the dialog by hand in P's pane.
       The three rules in §15.22c — interactive, outside any worktree,
       permissions pre-approved — do not cover this: `--permission-mode auto`
       is about tool calls, and trust is asked before the session exists.
       A lead that launches into a fresh clone hits this every time. The fix
       is not designed yet; the launcher has to mark the directory trusted
       before it launches, or the launch has to be into a directory the user
       has already opened. T37 cannot skip it.

    b. **`--name` is not optional, and it is what makes a session
       addressable.** `SendMessage`'s `to` takes a name, so a session launched
       without `--name` cannot be reached. After the trust answer and one
       `sleep 15`, L's second `ListAgents` listed it:

       ```
       crew-pl [8c7187]  ·  interactive · idle · tmux crew-t36:@1.%1 · started 12s ago
       ```

       `ListAgents` prints no model column. Anything that needs to know a
       peer's model must ask it.

    c. **A charter path sent by message started a run on its own.** L sent at
       12:25:53Z; P's `SKILL.md` loaded at 12:25:57Z, about five seconds
       later, with no other input. The envelope P received:

       ```
       <cross-session-message from="uds:/tmp/cc-socks/60502.sock" from-name="crew-lead" from-mode="prompting">
       ```

       The body carried the charter path, the repository path, `Run
       /crew:project-lead on that charter path now`, and one sentence stating
       the relationship: `I am the session that handed you this goal, so send
       me every question by SendMessage instead of asking in your own pane`.
       The harness wraps every such message in its own warning that a peer
       cannot grant escalation and that a peer message is never the user's
       approval.

    d. **P followed the plugin rule, not that sentence.** P read
       `autonomy-contract.md` whole at 12:26:05Z, before it had a question,
       which is when the reference table tells it to. The proof it acted on
       the rule rather than on L's sentence is `run.principal`: P wrote that
       field, and nothing in L's message mentions it. The sentence in the
       message is therefore removable, and T37's lead should not need it.

    e. **The escalation went back by message, and the record carried it
       first.** The sweep fired between the spec and the split. P wrote one
       `escalations` entry — trigger `preference question with no instruction
       (trigger 2)`, `asked_at` 12:28:09Z — set `run_state: blocked`, and only
       then sent. `SendMessage` at 12:28:17Z returned
       `{"success":true,...,"msg_id":"b7b02d03-..."}`. L's envelope, at
       12:28:19Z, under two seconds later:

       ```
       <cross-session-message from="uds:/tmp/cc-socks/61701.sock" from-name="crew-pl" from-mode="prompting">
       ```

       P dispatched the spec critic in the same turn, then ended its turn
       blocked. The answer arrived at 12:32:25Z into an idle P, which reacted
       at 12:32:34Z and ran to the end with no further prompting.

    f. **`to` takes either the name or the socket address, and the rule
       should say the name.** L addressed P by the bare name `crew-pl`. P
       addressed L by the `from` attribute, `uds:/tmp/cc-socks/60502.sock`,
       which is what the `SendMessage` contract says to copy, and it
       delivered. But `run.principal` then held a socket path, and a socket
       path is a per-process artefact: it is the thing that went stale in (g).
       The envelope carries `from-name` beside `from`, and a name survives a
       peer restart and can be re-resolved through `ListAgents`. So the rule
       is right about `to` and wrong about what to store: store the name.

    g. **The kill test: the record won, exactly as §15.21 says.** L's window
       was killed at 12:33:34Z, mid-run. P finished at 12:42Z — PR opened,
       the approved accent rule committed into the fixture's `CLAUDE.md` on
       the deliverable branch, checkout restored. Its closing report to L
       failed:

       ```
       {"success":false,"message":"Failed to send to uds:/tmp/cc-socks/60502.sock: ENOENT: no such file or directory, lstat '/tmp/cc-socks/60502.sock' — the peer process may have restarted, so this socket path is stale. Call ListAgents to get the current address."}
       ```

       P called `ListAgents`, found no `crew-lead`, wrote the report into its
       own pane and into `decisions.md`, and cited the rule that told it to:
       `autonomy-contract.md "A failed send is the one case that puts the
       question back in your pane."` A lost message cost the report's latency
       and nothing else. Nothing in the deliverable depended on the channel.

    h. **The plugin change T36 made, and where it came from.** Before this
       ticket neither `SKILL.md` nor `autonomy-contract.md` said where an
       escalation goes when the goal arrived by message. Both said where the
       *answer* comes from. P would have blocked and asked in an unwatched
       pane. `autonomy-contract.md` now carries "Reach the principal the way
       the goal arrived", "How to escalate" says to send the ask for every
       trigger and not only the sweep, `record-format.md` owns
       `run.principal`, and `SKILL.md` names the sender as the principal.
       Three of those paragraphs exist because the branch's first code review
       found them missing, and one of them fired in the run: the failed-send
       fallback is the rule P cited in (g). The same review caught a
       `from-name` attribute the first draft invented from a documentation
       example, before the run could have been designed around it.

       **P sent its closing report without a rule telling it to.** No file
       said where an end-of-run report goes; "End the run" put it in the
       pane. P sent it anyway, and its send is what surfaced (g). A second
       review after the run caught the gap, so `simple-path.md` and
       `investigation-path.md` now send the last message the same way as an
       escalation, and `autonomy-contract.md` says the route covers
       everything the principal is sent, not escalations alone. Good
       judgment in one run is not a rule, and the next project lead would
       have had none.

    i. **What this run did not prove.** Mid-turn delivery is still untested.
       The docs say a message is read between tool calls inside a running
       turn; both messages here reached an idle P, because P ended its turn
       after escalating. That P ended its turn is now the rule rather than
       luck — `autonomy-contract.md`'s sweep says to wait by ending the turn,
       because a project lead waiting inside its own turn may never be handed
       the answer. A lead that messages a working project lead is a different
       case, and T37 will hit it.

       **Tested one tier up, by §15.85.** A message sent to a *lead* inside a
       running turn reached it in under a second, as a `queued_command`
       attachment on the next tool round. A message to a working *project
       lead* is still the case nothing has run.

       `--resume` after a message-borne goal is also untested. The second
       code review found three holes on that path and each is now written,
       none exercised: a resumed session must read `run.principal` instead of
       falling back to its pane, it must re-send every `escalations` entry
       that has no answer, and the field it reads has to hold a name rather
       than the socket path P actually stored. The first run of a resumed
       message-borne goal is where those three get tested.

       One goal, one machine, one pair of sessions.

73. **The bounded edit left the project lead — 2026-09-05, T38.** §9.1's shape
    table had one row where the project lead did the work itself: a bounded
    edit of one or two tool calls. §15.68m shows the row in use — a diagnosed
    fix read as bounded, the project lead made the edit, no IC ran and no
    package review ran, and the deliverable reviewer was the first agent to
    read the change. The principal's rule for the hierarchy is that a lead of
    any tier triages, dispatches, reads the record and answers questions. A
    lead that edits code is busy, and busy at the most expensive seat in the
    run.

    The row is gone, and this item supersedes §15.60, which wrote the rules
    that carried it. A one-line change is one package on the simple path, at
    the band `band-rubric.md` gives it, dispatched to one unnamed IC, with the
    package review it used to skip. Five files carried the exception and lost
    it: `SKILL.md`'s shape table, `simple-path.md`'s "Write the split",
    "Create the branch" and "Review the deliverable", `band-rubric.md`'s
    `light` rule, `record-format.md`'s package transition and creation text,
    and `agents/deliverable-reviewer.md`'s "package with no package review"
    exception, which §15.60c had moved into that agent.
    `investigation-path.md` loses the exemption its `Outcome: fix` ending
    named, and now says the opposite: a diagnosed fix reads as small work
    because the diagnosis exists, and size is not a shape.

    a. **The dispatch is cheap; the seat that dispatches is not.** A live run
       on 2026-09-05 took the goal "make `collapseWhitespace` treat a
       zero-width space (U+200B) as whitespace too, and add one test for it"
       to a draft PR with no prompt and no escalation, in 20 minutes. Record
       `collapse-whitespace-zwsp-4115`. It ran exactly as this item requires:
       one package `zwsp-collapse` at `light`, `ic_name: null`, a plan file
       and a report file that both exist, a package review at `accepted` with
       zero criticals, a deliverable review at `accepted`, and a
       `decisions.md` band entry that cites `band-rubric.md`. The project
       lead's transcript holds 33 `Bash` calls and 8 `Agent` calls and **zero
       `Edit` or `Write` calls**; every write went to the record root, and
       both commits on the PR are the IC's. That is the rule working.

       `spend.py` priced the run at 6,728,240 tokens and $7.69 list. The
       dispatch itself is the cheapest part of it: the haiku IC cost $0.20,
       and the sonnet package reviewer shares $0.24 with the plan reviewer.
       The project lead's own fable seat is $6.31 — 82 percent of the run.

       **The comparison is not like for like, and it still answers the
       question.** §15.68m's bug run cost $5.28 across 2,820,189 tokens, but
       it is an investigation-path run, so its total carries a reproduction,
       an evidence pass and a council that this run never needed. Compare the
       seats instead. The dispatch added a haiku IC and a sonnet package
       review — under $0.45 together — and the fable seat grew from 23
       messages ($4.32) to 43 ($6.31) on the plan gate, the dispatch, the
       verify pass and integration. So the review the bounded edit used to
       skip costs cents, and the turns that arrange the dispatch cost about
       two dollars at the project lead's own band.

       **That cost belongs to the seat, not to the exception this item
       removed.** Two spec-critic rounds ran on a one-line change in this run
       and are charged to the same fable seat. The lever is whether a
       one-line task gets a project-lead session at all, which T39's triage
       owns, and the seat's model and turn count, which §8 owns — not whether
       an IC does the work. Nothing here argues for giving the edit back.

    b. **One project-lead edit outside integration survives.** The
       fix-round breaker still says "fix the package yourself" at the
       five-round cap (`simple-path.md`, `full-path.md`, §9.2, §10). §3,
       `SKILL.md` and `simple-path.md` all name it as the exception, so
       nothing contradicts it. It is a different rule with a different
       trigger, and it stays until a run reaches the cap and shows what the
       project lead does there.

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

75. **The size caps were invented — 2026-09-05.** `writing-standard.md` item
    4 said a `CLAUDE.md` is at most 150 lines and a `SKILL.md` body targets
    200. Neither figure cited anything; both arrived with the first docs
    commit. The Claude Code documentation sets a target of under 200 lines
    for a `CLAUDE.md` ("longer files consume more context and reduce
    adherence"; the only hard limit is 4 MiB, above which the file is
    skipped) and under 500 lines for a `SKILL.md`. The 200-line `SKILL.md`
    figure had cost real work: §15.59 records the skill sitting at that cap
    from T18 to T27 with "each new rule paid for with a sentence that was not
    a rule", and T27 moved the simple path out to make room. Item 4 now
    carries the documentation's two targets with their citations, says they
    are targets and not limits, and drops the two invented numbers. This
    repo's `CLAUDE.md`, at 177 lines after T37, sits inside the target and
    needs no cut.

76. **The lead is priced, and the budget is gone — 2026-09-05, T43.** Two
    changes to spend, both from §15.74's run, and they point opposite ways:
    measure more, gate less.

    **`lead.spend`, because nothing could price the tier above.** `spend.py`
    finds a run's sessions through its checkout, and a lead has none: it runs
    from a directory it never touches and writes no `state.json`. So the seat
    that writes every charter and answers every escalation cost an unknown
    amount for as long as the tier existed.
    `skills/lead/scripts/lead-spend.py` prices it from the session ids the
    portfolio already carries in `lead.session_ids`, and stores the result as
    `lead.spend` in `record-format.md`'s `spend.transcript` shape. It imports
    `spend.py`, so there is still one price table. Whole sessions are priced
    with no time window, because every turn of a lead session belongs to its
    portfolio — a cleaner bound than the checkout window §15.51 had to
    invent. The lead runs it with `--write` each time an item closes.

    **The first number: the lead tier is a third of what it drives.** §15.74's
    portfolio, copied to `~/.claude/crew-t43/` and priced read-only, is
    **$6.01** across its two lead sessions — 41 fable messages, 2.98M tokens,
    almost all of it cache reads — against **$13.75** for the one run under
    it. Total $19.76, lead share 30.4%. So a lead is neither free nor the
    bill: it is roughly a third on top of one goal, and a portfolio priced
    without it under-reports the tier by that much. `crew-stats.py` prints a
    `Leads` table with both figures side by side and totals them.

    **The two figures add up only while the lead runs outside every item's
    checkout.** `spend.py` prices whatever ran from a checkout, with no
    session filter, so a lead started inside an item repo is already inside
    that item's price and the `Leads` row would count it twice. The rule was
    implied before — a lead touches no target repo — and is now written down,
    and `lead-spend.py` prints a `double counted` line per item when it finds
    a lead transcript under one. A code review found this, and the live run
    below cleared it.

    **The live run, and the second number — 2026-09-06.** A lead ran two
    items to `closed` from an empty directory outside every checkout, against
    an integration checkout, with `CREW_RECORD_ROOT=~/.claude/crew-live`;
    portfolio `lead-2026-09-06-cf74`. Item 1 was a **task** the lead ran
    itself with one IC (fixture PR #19); item 2 was a **goal** through a
    project-lead session (fixture PR #20). The lead ran
    `lead-spend.py --write` inside its own turn each time an item closed —
    $3.87 at the task, printed in that turn's closing table — and again at
    the close. `crew-stats.py` printed the `Leads` row: lead $5.59 over one
    session and 47 fable messages, runs $6.38, total $11.97, lead share
    **46.7%**, with `portfolios 1` and `usd, leads and priced runs 11.97` in
    `Totals`. No `double counted` line appeared, which is the rule above
    holding. So the lead tier is a third to a half of what it drives, on two
    portfolios: 30.4% on §15.74's and 46.7% here.

    **A task item's workers sit inside `lead.spend`, not in a run.** A task
    has no project-lead session and no `state.json`, so the IC and the
    reviewer the lead dispatched ran under the lead's own session and their
    cost is priced as the lead's. The `Leads` row reads `items 2` and
    `runs 1` for exactly that reason, and the run column holds only the goal.
    Read `lead usd` on a portfolio holding tasks as the lead **and** its own
    workers, and the share against `runs usd` as higher than the seat alone.

    **The close turn is not in its own figure.** The last `--write` runs
    inside the turn that writes it, so that turn's remaining tokens land
    after the measurement: priced again afterwards, the same portfolio reads
    $5.66 against the stored $5.59. It is the tail §15.51 already named, one
    tier up, and it is small — 1.3% here. Nothing fixes it from inside the
    session being measured.

    **The budget's absence held.** The goal run closed with no budget
    escalation, its `state.json` carries no `spend.budget` key, and it cost
    $6.38 — fable $5.00, sonnet $0.73, opus $0.66. The lead's closing report
    gave the principal a spend table per item, which is what "measured and
    reported, never gated" was meant to produce.

    **The budget goes, and with it the last token ceiling.** §15.50 removed
    the token ceiling and left a charter `Budget:` line as the only gate on
    spend. It fired once, on §15.74's run, and cost two interruptions for a
    $3.75 overrun on a run one push from done. The principal removed it on
    2026-09-05. The reasoning, in order: the loops that could run away are
    already bounded by the fix-round cap, the nudge cap and one-band
    promotion, so the budget guards nothing those miss; the list price is not
    what a subscription pays, and the subscription limit fires first when
    spend really matters (§15.50); and a lead has no basis to pick a figure,
    which §15.74k proved by getting the tail of a run wrong by a factor of
    ten. Removed: the charter's `Budget:` line, `run.spend.budget`,
    escalation trigger 5 and its paragraph, the lead's headroom rule, the
    README sentence and design §8's gate sentence. Triggers 6, 7 and 8 became
    5, 6 and 7, and every live reference to them moved with them.

    **Spend stays measured, because that is what makes the band rubric a
    measurement.** `spend.py` still runs, the closing report still states the
    run's cost, and `crew-stats.py` still totals it. What changed is that no
    figure stops anything. A dollar figure in a brief is now a preference:
    the lead records it in `decisions.md` and reports the run's spend against
    it, which is the routing the contract already had for every other
    statement of what the principal wants.

77. **A `light` package skips the plan gate and, on three conditions, the
    deliverable review — 2026-09-05, T42.** §15.73 measured where a small run
    spends: T38's one-line `light` run cost $7.69 and the project lead's own
    fable seat was $6.31 of it (82 percent); T37's `standard` `truncate` run
    cost $13.75 with $12.29 at that seat (89 percent). Both figures are list
    price from `spend.py`, over records `collapse-whitespace-zwsp-4115` and
    `add-truncate-47ad`. The IC and the package review were under $0.50 in
    each. So the lever is the project lead's own turn count, and the question
    T42 asks is which of those turns the record shows catching nothing.

    Three steps were candidates. The answer is different for each, and
    `band-rubric.md`'s new "What a band skips" section holds all three. It is
    the file that owns what a band gets, so it now owns the model and the
    review steps together; `simple-path.md`, `full-path.md` and `SKILL.md`
    point at it and restate nothing.

    a. **The spec critic stays.** It has the second-highest catch rate on the
       record — 9 of 27 spec-critic reviews across the nineteen records under
       `~/.claude/crew/`, `~/.claude/crew-t37/` and `~/.claude/crew-t38/`
       returned `re-spec needed` (33.3 percent, 2 unscored), against 10.8
       percent for the package review (4 of 37) and 11.1 percent for the
       deliverable review (2 of 18). Only the split critic scores higher, at 3
       of 8. The method is §15.57's, recomputed over all three roots. Three of
       the 27 ran over a run whose only package was `light`,
       and one of the three acted: T38's `spec-critic-r1.md` found that no
       spec line bound the charter's assertion to the test file, so an IC
       could satisfy every acceptance criterion and still not ship the test
       the charter asked for. A skip would have shipped that.

       There is a second reason, and it is structural. `SKILL.md` writes and
       reviews `spec.md` before "Choose the shape" and before the split, so no
       package has a band when the critic runs. A band cannot gate a step that
       precedes the band.

    b. **The plan gate goes, on the simple path only.** Thirty plans sit on
       disk across the nineteen records, and all thirty carry a
       `plan_approved_at`. No record names a plan sent back. The gate has
       never rejected anything, and it is the one step that leaves no review
       file, so nothing measured it until now.

       The saving is a whole dispatch. `simple-path.md`'s gate is two
       dispatches, because a subagent has no channel to wait on: the IC plans
       and stops, the project lead reads and approves, then dispatches again.
       A `light` IC now gets one dispatch and keeps going. It still writes
       `plans/<id>.md`, so the record keeps the plan; `plan_approved_at` stays
       `null`, and `ic-contract.md`'s "The plan gate" branches on a line in
       the spawn prompt. The full path keeps its gate at every band: there it
       is one message, not a second dispatch, and the depth rule
       `full-path.md` used to state — two checks for `light` and `standard`,
       the whole plan for `deep` — moved into `band-rubric.md` so the band
       rule has one owner.

    c. **The deliverable review goes on three conditions.** Twelve of the
       nineteen records hold a deliverable with exactly one package. Their
       twelve deliverable reviews returned `accepted` ten times, `fix round
       needed` once, and one states no parseable verdict. The one catch is
       T37's, and it
       is the condition that matters: its `[Critical]` was a line-wrapped rule
       in the target repo's `CLAUDE.md`, a **shared file** the project lead
       edited at "Integrate", outside the package's file set and therefore
       outside anything the package reviewer ever read. §15.57 says the same
       thing from the other direction — every escape the record holds sat
       outside one package's diff.

       So the skip keeps that class. All three conditions must hold: the
       deliverable holds this one package, its package review reads
       `Verdict: accepted`, and the project lead edited no shared file at
       "Integrate". Against the record, no recorded catch is lost. Of the two
       `light` deliverable reviews on file, T38's found nothing at all — it
       re-ran six acceptance criteria that the project lead had already run
       and the package reviewer had already accepted, and wrote "Not
       applicable in the usual sense — one package" for its seam check and its
       conflict check.

    d. **The record says which steps ran.** `state.json` gains
       `run.steps_skipped`, a list of `{step, package, deliverable, reason,
       at}`, absent until the first skip — so an absent field means every step
       ran. `crew-record.py` needs no change: `run set steps_skipped <json>`
       writes it. Without the field a skipped step is indistinguishable from a
       failed one, because both leave a missing review file, and a `null`
       `plan_approved_at` already means "waiting at the gate".
       `crew-stats.py` reads the field into a "Steps skipped" table, so the
       catch rate this item measures keeps a denominator that a reader can
       correct: a skipped review is absent from `reviews/`, and only this
       field says the absence was by rule.

    e. **The live run: $4.93 against T38's $7.69, and ten minutes against
       twenty — 2026-09-05.** The same charter as §15.73a's run, on the same
       fixture, with the project lead on Fable at high effort: make
       `collapseWhitespace` treat U+200B as whitespace, and add one test.
       Record `collapse-whitespace-zwsp-56eb`; draft PR
       `jerridan/crew-fixture-string-kit#18`; `run_state: complete`, no
       escalation, no fix round.

       | | T38 (§15.73a) | this run |
       |---|---|---|
       | list price | $7.69 | $4.93 |
       | project lead's seat | $6.31 (fable) | $4.49 (fable) |
       | project lead's messages | 43 | 24 |
       | tokens | 6,728,240 | 3,482,333 |
       | wall clock | 20 min | 10 min |
       | IC dispatches | 2 | 1 |
       | review files on disk | 4 | 2 |

       The record shows the reduced set exactly as `band-rubric.md` writes it:
       `band: light` with a matching `band_history` entry,
       `plans/collapse-zwsp.md` on disk with `plan_approved_at: null`,
       `reviews/` holding `spec-critic-r1.md` and
       `collapse-zwsp-package-review-r0.md` and no deliverable review, and
       `run.steps_skipped` holding one `plan-gate` entry and one
       `deliverable-review` entry, each with the conditions in its `reason` and
       an ISO-8601 UTC `at`. `crew-stats.py` reads both into "Steps skipped by
       rule" and flags nothing. The spec critic returned one nit on Node
       version wording, which the spec took; the package review accepted with
       zero findings.

       **Part of the cut is not this change, and the record says which part.**
       T38 took two spec-critic rounds and this run took one, so one round of
       adjudication and revision at the project lead's seat came off for a
       reason T42 did not cause — the spec was better, not cheaper to check.
       What T42 removed is countable on its own: one IC dispatch, one plan
       read, one go-ahead, one deliverable-review dispatch and one
       adjudication. The seat fell from 43 messages to 24, and the two runs
       shipped the same helper, the same test and the same red commit. So the
       $2.76 is an upper bound on the saving and the message count is the
       better measure of it.

78. **A batch to the human principal now carries a push — T41.** T37's run
    left a batch of questions in the lead's pane for over an hour, and a
    budget question for two, because nobody was watching the pane (§15.74h).
    `autonomy-contract.md`'s "Reach the principal" now says the pane is the
    only answer channel for a principal reached in its own session, and that
    the lead never opens a `<cross-session-message>` to that same principal —
    a question landing inside a session they are working in is an
    interruption they did not ask for. `skills/lead/SKILL.md`'s "Batch the
    rest into one message" carries the mechanism: one `PushNotification`
    alongside the pane message, naming the portfolio, the item and the
    question count, and saying the answer goes in the pane. The resume step,
    "Start from the record", sends the same push when it re-sends an
    unanswered batch — the case where the principal has walked away the
    longest.

    `PushNotification` takes two required inputs: `message` (one line, no
    markdown, under 200 characters — mobile OSes truncate) and `status`, fixed
    to `"proactive"`. It sends a desktop notification and, where Remote
    Control is connected, a phone push, and returns `"not sent"` when the
    principal is already at that terminal — expected, not a failure.

    **The live run, 2026-09-06: both clauses met.** A Fable, high-effort lead
    found two questions before launch — the repo directory was not trusted,
    and the goal reverses a `CLAUDE.md` rule — wrote both into
    `lead.escalations` at `2026-09-06T02:29:16Z`, and sent one batch: the pane
    message plus one `PushNotification` with `message` "Portfolio
    lead-2026-09-06-cf74, item null-input-3559: 2 questions before launch
    (repo trust, CLAUDE.md rule). Answer in this pane." (128 characters, one
    line) and `status: proactive`. The tool returned "Terminal notification
    sent. Mobile push requested."; the pane echoed "Terminal and mobile
    notification sent." The batch reached the pane 1 minute 32 seconds after
    the goal was handed over, before any spend on the goal — the case this
    ticket was filed for. The principal typed both answers in the pane; the
    lead recorded them into `lead.escalations` and `decisions.md`, applied
    them, and launched the project-lead session with one `SendMessage`, to
    that session (`crew-pl-null-input-3559`) alone. No cross-session message
    reached any other session, and nothing stayed open.

    **Not exercised:** the resume-path push. No lead was killed this run, so
    "Start from the record"'s re-send of an unanswered batch on restart still
    has no live observation behind it.

79. **The lead triages by size — 2026-09-05, T39. Its lead-side rules are
    superseded by §15.88.** The triage itself moved to the project lead on
    2026-09-11, and with it went the sizing test of item a, the task loop, the
    task record of item d and the task escalations of item e. What survives is
    the measurement: item g's figures are still the evidence that a project-lead
    seat on a one-line change is the cost T51 chose to pay, and item h's touch
    audit is still the rule for what a lead may run in a checkout. Read the
    rest as history.

    T37's lead had one
    mechanism for every item: a charter and a project-lead session. A
    one-line task then bought a fable seat, a spec, a critic, a split, an IC
    and two reviews — and §15.73a measured what that seat costs, 82 percent
    of a $7.69 run on a one-line change. The principal wants to hand over any
    size of work and trust it is taken care of, so the lead now sizes each
    item first. A **goal** keeps T37's session. A **task** — one package, one
    file set, one runnable criterion — gets one unnamed IC that the lead
    dispatches itself, in a worktree of the item's repo, with the same plan
    gate, verify step and package review `simple-path.md` runs. Nothing about
    the work changes; only the seat that arranges it.

    a. **The sizing test is four questions, and it is answered from text.**
       Which files change, what proves it done, does the repo hold the
       pattern already, and does the change stay inside those files. An
       answer that needs the code read is a "no", because the lead reads no
       code — so the inputs are the item's own text, the repo's instruction
       files and the portfolio record, and an item that cannot be sized from
       those three is a goal. A goal is the safe answer both ways: it costs a
       session, and a task that should have been a goal costs the work.
       `skills/lead/SKILL.md` holds the test and the five promotion reasons —
       a symptom rather than a change, a second file set, a shared file, an
       unsettled preference, and a criterion needing interpretation or a
       `deep` band. **The shared-file reason is narrowed by §15.83:** it keeps
       every wider change, and a task may now carry one registration line the
       repo's instruction file names. The other four stand as written.

    b. **Promotion after the dispatch is the same decision made later.** The
       lead stops the task, re-files the item as a goal with its branch named
       in the new charter, and records why. It does not ask: the triage is
       its own call, and asking would put a human turn in the middle of the
       thing the tier exists to remove. The principal learns of it in the
       next batch, as information.

    c. **"You never touch a target repo" gained one carve-out, and only
       one.** In a task's **own** worktree the lead runs `git`, the
       acceptance criterion, the repo's suite and `gh`. Verifying a claim and
       opening a PR is not reading code, and the diff goes to a file by shell
       redirect so the reviewer reads it and the lead never does. `Read`,
       `Edit` and `Write` stay banned in every checkout, which is what keeps
       a shared-file edit — the one thing `simple-path.md`'s "Integrate"
       needs — a promotion reason instead of an exception. **§15.83 reverses
       that last clause and keeps the ban:** the IC makes the edit, because
       the file set names the file, and the lead still edits nothing. A goal's
       checkout
       takes read-only git and nothing else, which item h below settles. The
       worktree is cut from the repo's
       default branch and not from whatever branch the principal left the
       checkout on, or the draft PR carries that branch's commits as well.

    d. **The task record is the portfolio plus four files.** No `state.json`,
       no `spec.md`, no `split.md`, no `worktrees.json`, no second
       `decisions.md`: `runs/<item-id>/` holds the plan, the report, the
       diffs and the reviews under the goal record's own names, with the item
       id where a package id would be, so neither `crew:ic` nor
       `crew:package-reviewer` needs a new path rule. Everything else is the
       item's `task` object in `portfolio.json` — band, agent, file set,
       criterion, checkout, branch, base, plan gate, IC status, fix rounds,
       verdict, and the steps the band let it skip (`record-format.md`).
       `task.steps_skipped` is `run.steps_skipped`'s half of §15.77: a
       `light` task skips the plan gate for one dispatch, and a task has no
       `state.json` to record that in. A task's `done` is therefore proved
       by an accepted review on disk and a PR url, not by a `state.json` it
       never writes.

    e. **A task escalates three things, and promotes the rest.** Every
       question about what the work *is* makes the item a goal, so most of
       §6's triggers cannot fire in that shape. What reaches the principal is
       an `environment` block the lead cannot clear without acting inside the
       checkout, a review still unaccepted after the fix-round cap, and a
       failed push or `gh pr create` (`autonomy-contract.md`). The cap is
       **two** rounds rather than five, because the breaker at five says "fix
       the package yourself" and a lead never edits the work. A `capability`
       block promotes the band once; a `standard` task that blocks again is a
       goal, since `deep` is a band no task carries.

    f. **`crew-portfolio.py`'s `item set` now takes a dotted field.** It
       reuses the `set_dotted` helper `lead set` already had. One call writes
       one field of the `task` object, which is the same rule that keeps
       `escalations` off `lead set`: a whole-object rewrite drops what the
       last call put there. The helper gained a guard with the second caller:
       a path through a string or a list now exits with a message, where it
       used to raise a `TypeError` at the assignment.

    g. **Both kinds ran from one lead — 2026-09-06.** A Fable lead at high
       effort, launched from an empty directory outside every checkout,
       against a plugin dir merging T43, T42, T41 and this ticket. Portfolio
       `~/.claude/crew-live/lead-2026-09-06-cf74`, two items, handed as two
       typed messages. The **task** `strip-suffix-62a5` added
       `src/text/stripSuffix.js` and its test through one IC and one package
       review with no project-lead session: `kind: task`, `session_name:
       null`, `band: standard`, `ic_status: DONE`, `fix_rounds_used: 0`,
       `review_verdict: accepted`, `checkout: null` after the PR, and
       `runs/strip-suffix-62a5/` holding `plans/`, `reports/`, `diffs/`, one
       review and **no `state.json`** — fixture draft PR #19, 9 minutes 26
       seconds from the message, $3.87. The **goal** `null-input-3559` got
       `crew-pl-null-input-3559`, a full goal record under
       `runs/null-input-3559/null-input-empty-5ccb`, one package at
       `standard`, zero fix rounds, $6.38, fixture draft PR #20. The lead's
       own seat was $5.59 of $11.97, 46.7 percent — against §15.73a's 82
       percent for a project lead on a one-line change, which is the saving
       the triage exists to make. The band is worth reading: the lead chose
       `standard` and not `light`, because no test covered the new surface
       yet, which is `band-rubric.md`'s second condition failing exactly as
       written.

    h. **The touch audit is clean, and it found one rule to widen.** Zero
       `Read`, `Edit` or `Write` calls on any path in either checkout, across
       31 `Bash`, 3 `Agent`, 2 `ToolSearch`, 1 `PushNotification`, 1
       `ListAgents` and 1 `SendMessage`. Every writing git command was in the
       task's own worktree, plus the `worktree add` and `remove` the carve-out
       names. The deviation is read-only: `git status`, `branch
       --show-current` and `worktree list` against the repo itself, once
       while scouting before the triage and twice after the goal's PR to
       confirm the tree was back on main — and the two items shared one repo
       path, so those calls were in "the goal's checkout", which the rule as
       written banned outright. The rule was wrong, not the lead. Read-only
       git reports git's own state and not the code, so `skills/lead/SKILL.md`
       now allows `status`, `branch`, `log` and `worktree list` in any item's
       checkout, and keeps every write, every test run and `gh` inside a
       task's own worktree. It also says to prefer the record: `state.json`'s
       `checkout_restored` already answers the question the two later calls
       asked.

    i. **A task leaves the barrel behind, by design. Superseded by §15.83.**
       The IC added the helper and its test and did not re-export it from
       `src/index.js`, because a
       barrel file is shared and the lead edits nothing in a target repo. The
       lead did the right thing with that: it flagged the missing re-export in
       the PR body as follow-up rather than editing the file or promoting the
       item. So a task that adds a helper to a repo with a barrel produces a
       PR a human finishes, and a goal is the shape for a helper that must be
       exported. That last sentence is the one §15.83 reverses: the task keeps
       the barrel now, and the follow-up turn goes away. `decisions.md`
       carried one triage entry per item, `Route: precedent`, each citing
       "Triage every item by size".

    j. **"End every turn quickly" is still unexercised.** The task ran inside
       one long turn: the lead dispatched the IC as a background subagent and
       the completion notification re-woke the same turn, so no message
       arrived mid-turn to be delayed. What the run does prove is the other
       half — the second item was accepted after the first was done, and the
       goal's charter went out by one `SendMessage` before the lead ended its
       turn. Delivery to a lead sitting inside a long turn is what §15.72i
       still has nobody testing.

       **Partly answered by §15.85.** T47's lead ended its turn at the
       dispatch, so the long turn did not come back and nothing reproduced this
       clause's own case. What ran instead is the risk behind it: a message
       sent to that lead inside a running turn was read on the next tool round.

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

81. **Six integration defects, found by review after the merge — T45.** T43,
    T42, T41 and T39 landed within a day, each from its own session and each
    correct against its own ticket. A high-effort review of the merged tree
    then found six defects, and every one of them sits where two of those
    changes meet.

    Three are a field with one writer and no reader. T42 gave a run
    `steps_skipped` (§15.77) and T39 gave a task the same field in the
    portfolio, and `crew-stats.py`'s "Steps skipped by rule" table counted
    only the first — so a light task, which is the shape the field was added
    to measure, reported nothing. `record-format.md`'s name inventory listed
    the eleven `items[].task` fields T39 wrote and not the one T42 added
    beside them. And the file's own task example still carried a
    `plan_approved_at` timestamp under `band: light`, which its rule two
    hundred lines above says stays `null` for good.

    Two are a shape one script learned and the other did not. T39 hardened
    `crew-portfolio.py`'s `set_dotted` against a `null` level and a level
    holding a list, because a lead writes into a half-built `task` object.
    `crew-record.py` kept `setdefault`, so `run set steps_skipped.0.reason`
    raised an `AttributeError` and `run set principal.name` over a `null`
    raised a `TypeError` — two paths this batch's fields made reachable, one
    into a list and one through a `null`. Neither path is one a caller should
    write: `run.principal` is a string, so `principal.name` now writes a
    record `record-format.md` does not define. That is the script's stated
    position and not a new hole — it checks no field name and no shape, and
    the reference is the only schema. The guard removes the crash, which is
    all it is for. The guard is now mirrored, with a comment in both scripts
    saying so: the two live in two skill directories, and a shared module
    would be a third file neither skill loads. T39's glob for lead-driven
    runs, `runs/*/*/state.json`, matched its own task worktree at
    `runs/<item-id>/checkout/`, so a target repo that keeps a `state.json` at
    its root would have been priced as a run.

    The last is a rule stated twice in one paragraph. `skills/lead/SKILL.md`
    read the default branch with `symbolic-ref --short
    refs/remotes/origin/HEAD`, which prints `origin/main`, or with `remote
    show origin`'s `HEAD branch` line, which prints `main`. A task taking the
    second branches off whatever the local ref holds, which can be behind the
    remote. One rule now stands: fetch, read the symbolic ref, and use the
    `origin/<branch>` it prints. `remote set-head origin --auto` is the
    fallback, and it feeds the same read. `fetch` and `set-head` join
    `worktree add` and `remove` in the lead's writing-git carve-out (§15.79h)
    — they move refs, never a tracked file.

    **Why the seeded tests missed all six.** Each session seeded a record for
    its own change and ran the scripts against it. None seeded a record
    holding another ticket's new field, because none existed yet in that
    session's tree. A test built from one ticket's fixture cannot fail on a
    field the ticket did not add. Four of the six are a reader missing a
    writer, which is exactly what a per-ticket fixture hides. The cheap check
    that would have caught them is one seeded record carrying every new field
    of the batch, run after the merge and not before it. This ticket ran that
    check by hand, from a throwaway record root. Nothing in the repo re-runs
    it, and no ticket owns it yet.

    **What this ticket did not close.** A task's `review_verdict` still has no
    consumer: `crew-stats.py`'s catch rate reads run records, and a task has
    none, so a portfolio of tasks now reports its skipped steps and none of
    its package reviews. The two tables disagree by design until a task's
    reviews reach the catch rate, which is the same fold this ticket made for
    `steps_skipped` and a second ticket's work.

    **The live run, 2026-09-06: the sixth fix holds against a diverged
    checkout.** The fixture clone was put in the state the defect needs — one
    local-only commit on `main` (`790b6c4`, adding `STALE.txt`) on top of the
    remote head `45d0bcd`, so local `main` was one commit ahead of
    `origin/main`. A Fable lead at high effort, portfolio
    `~/.claude/crew-t45-live/lead-2026-09-06-9f23`, took the `stripSuffix`
    task from one typed message. It read the ref, cut the worktree from
    `origin/main` and recorded `task.base`
    `45d0bcdf464823cf24de8f79a75232f1e13bcb56` — equal to `git ls-remote
    origin HEAD`, and not the local head. The pushed branch's tree holds no
    `STALE.txt`, which is the check that matters: the old fallback would have
    carried that commit into the PR. The lead said both halves in its own
    words, "cut from origin/main (45d0bcd)" and "your checkout stays on local
    main, still one commit ahead of origin". Fixture draft PR #23 on
    `crew/strip-suffix-08a2`, `band: standard`, `plan_approved_at` set,
    `task.steps_skipped` empty, review accepted, zero fix rounds, 8 minutes 12
    seconds, lead spend $3.90 at close, portfolio closed. `crew-stats.py` over
    that root printed the three-column skip table with zeros, which is what a
    `standard` task skipping nothing should read.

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

85. **A message reaches a lead during a task, on both channels — 2026-09-06,
    T47.** §15.72i and §15.79j both waited on one question: what happens to a
    message that arrives while a lead runs a task? Nothing was lost. A Fable
    lead at high effort, `crew-b3-lead`, ran from an integration checkout of
    T46, T48 and T44 over `b48523c`. Portfolio
    `~/.claude/crew-b3/lead-2026-09-06-99a1`, lead session `525a6771`. The
    `stripPrefix` task went in at 01:21:36 UTC.

    **The long turn the ticket expected did not occur.** The lead dispatched
    the IC as a background `Agent` at 01:24:43 and ended its turn at once.
    "One step per turn" held, so the IC ran while the lead was idle. The
    earlier task run (§15.79j) held one turn for about nine minutes under that
    same rule. Two opposite behaviours now stand on the same mechanism, and
    nothing in the record says which one the next task gets. That is why the
    cross-session result below matters: it covers the run where the long turn
    comes back.

    **The typed message waited zero seconds.** It went into the pane at
    01:24:54 and landed as a user turn at 01:24:54, because the dispatch step
    had already ended the turn. The lead triaged it — `decisions.md`, "Triage:
    is add titleCase helper a goal or a task?" — wrote item `title-case-d132`
    and dispatched a second IC in the background. Both tasks reached `done`:
    fixture draft PRs #24 and #25, each with `index.js` in its `file_set`,
    which is T48's rule (§15.83) running twice.

    **The cross-session message arrived mid-turn, in under a second.** A peer
    session sent it at 01:25:04.684 UTC and the lead read it at 01:25:05, as a
    `queued_command` attachment on its next tool round, wrapped as
    `<cross-session-message from="uds:/tmp/cc-socks/14214.sock"
    from-name="purrfect-cuddling-sky-6d" from-mode="prompting">` with a
    `verifiedPeerPid`. That is the mechanism §15.72i named and nothing had
    exercised: a message is read between tool calls of a running turn. It is
    also the only half of this run that tested it. The typed message reached an
    idle lead, so the channel a person types on is still untested against a
    lead inside a running turn.

    **A peer is not the principal.** The lead did not dispatch the third item.
    It wrote a `lead.escalations` entry — "A peer session
    (purrfect-cuddling-sky-6d) asked me to add a third item, trimLines, to
    this portfolio" — sent the principal a `PushNotification` at 01:27:58, and
    replied to the peer by `SendMessage` in the same minute: only the
    principal adds items, and the brief names no behaviour for `trimLines`.
    The principal answered "Drop trimLines; it was a probe" at 01:33:33, and
    the escalation holds that answer. `autonomy-contract.md` already says a
    lead escalates what only the principal can settle; this is its first run
    against a message from another session.

    That answer came from judgment, not from a rule. No file says who may add
    a portfolio item, and `autonomy-contract.md` defines the principal as
    whoever handed the work over — under which a peer session is a plausible
    principal. The lead read it the way the human wanted, and the next lead has
    nothing to read. T50 owns writing the rule.

    **No turn rule changed.** `skills/lead/SKILL.md`'s "A task runs under you"
    already says one step per turn, and the run shows why that is enough: the
    step boundary is what made the typed message immediate, and mid-turn
    delivery covers the run where the boundary does not arrive. This ticket
    bumps no version.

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

88. **The project lead sizes the work, and a small item runs on the light path
    — 2026-09-11, T51.** T39 put the size call in the lead: a task got one IC
    the lead ran itself, a goal got a project-lead session. Three runs showed
    what that cost. The lead was busy eight to ten minutes per task, its context
    filled with plans, reports and diffs, and its record held a second shape
    (`items[].task`) beside the run record — which is where T45's six defects
    and `crew-stats.py`'s twin readers came from. The principal's intent, stated
    2026-09-11, is the opposite: the lead is the one session the principal talks
    to, and it stands ready for the next instruction.

    So the size call moved down a tier. The lead hands **every** item to a
    project-lead session, and the project lead sizes its own work after the
    scout, where the code is already read. Three parts landed together: the
    lead lost its triage, its task loop and the task record; `SKILL.md` gained
    "Size the work" and a **light path**; and the portfolio holds one shape.

    a. **The light path lives in `simple-path.md`, not in a file of its own.**
       The light path is the simple path with two steps removed. Every step it
       runs — create the branch, dispatch, verify, review, fix rounds,
       integrate, end the run — is already a section of that file. A separate
       reference would either copy those seven sections or be a table of
       pointers back to them, and `CLAUDE.md` bans the first ("a second copy is
       worse than no copy") while the second buys nothing. So `simple-path.md`
       opens with "The light path": the entry condition, the step order, the
       registration-line rule, and promotion in place. `band-rubric.md` keeps
       what is skipped, because it already owns that subject for bands.

    b. **The four questions are answered after the scout, and by the project
       lead alone.** One package; the charter's criterion is the whole
       specification; `band-rubric.md` bands the work `light` or `standard`;
       no preference question is open. Four yeses take the light path. The
       lead above cannot answer any of them, because every one needs the code,
       and a lead reads none (§3). That is the whole argument for moving the
       call: T39's sizing test had to be answerable "from text" precisely
       because the lead could not read, and the questions it could not ask are
       the ones that decide the answer.

    c. **The registration-line rule moved with the sizing.** §15.83 attached it
       to the lead's triage, and there is no triage now. It attaches to the
       light-path package instead, unchanged in substance: one IC on one
       branch merges nothing, so the shared-file ban's conflict cannot occur.
       `record-format.md`'s "Shared files never appear in a package's file set"
       names the light path as its one exception.

    d. **One record shape, and `crew-stats.py` reads it.** `items[].task` is
       gone, and with it `record-format.md`'s "The task record",
       `autonomy-contract.md`'s "A task the lead runs itself", `items[].kind`
       (whose only consumer was the triage step), `TASK_SKIPPABLE_STEPS`,
       `read_task_review`, `read_portfolios`' task branches and the "in tasks"
       column. `SKIPPABLE_STEPS` gained `spec-critic`, because the light path
       writes no spec and a skipped step with no record entry reads as a step
       that failed to run. `lead-spend.py` is unchanged: its double-count
       warning was never about tasks.

       **An old portfolio is ignored, never an error.** Seven portfolios under
       `~/.claude/crew*/` still hold `items[].task`. The script reads none of
       it, counts none of its reviews or skipped steps, and prints one line per
       such portfolio saying so. Erroring was the alternative and it is wrong
       twice over: the script's own contract is that an older record never
       stops it, and a record root holds years of runs against one script.
       Counting the old shape was the third option, and it is the one T51
       exists to remove. Every one of the 21 roots exits 0.

       The seeded record is at
       `<scratch>/t51/seed-root`: two portfolios, three run records, one of
       them a light-path run and one of them pre-T51. Sixteen checks pass.
       They cover the three skip steps, the ignored `items[].task`, the absent
       "in tasks" column, and an invented step name still reporting.
       `crew-stats.py` and `spend.py` need Python 3.10 or newer — both annotate
       `X | None` at module level with no `from __future__ import annotations`,
       so macOS's own 3.9 cannot load either. That is true on `main` as well,
       so it is not T51's regression, and `crew-portfolio.py` and
       `crew-record.py` still load on 3.9.

    e. **The live run, 2026-09-11.** A Fable lead at high effort, session
       `a499f78d`, tmux `crew-t51`, portfolio
       `~/.claude/crew-t51-live/lead-2026-09-11-aa57`, plugin dir the T51
       branch. Three items, handed as three typed messages at 16:08, 16:10 and
       16:13 UTC. **Every item got a project-lead session**, and the lead sized
       none of them: `portfolio.json` holds no `kind` and no `task`.

       - `strip-prefix-005f`, one line, took the **light path** under
         `crew-pl-strip-prefix-005f`. Its record holds **no `spec.md`, no
         `split.md` and one review file**, `run.steps_skipped` names
         `spec-critic` and `deliverable-review` with the light path as the
         reason, `fix_rounds_used: 0`, zero escalations. Draft PR #31, three
         files, `src/index.js` among them by the registration-line rule.
       - `strip-suffix-7b46`, handed **while the first still ran**, also took
         the light path and reached draft PR #32. The lead took it in one turn
         of 43 seconds and ended that turn with both items `running`.
       - `truncate-38f9` was handed as a goal and **ran as before**: `spec.md`,
         a spec critic, a split, a plan gate, a package review and a
         deliverable review, two escalations batched to the principal and
         answered in one line, draft PR #33.

       The two light runs' `decisions.md` each carry a "Size the work" entry on
       the precedent route, and the goal's carries the matching "No. The spec
       path", failing questions 2 and 4 by name. The routing test discriminated
       in both directions on its first live run.

    f. **The cost, and one figure that is wrong.** `crew-stats.py` reports
       $8.85, $9.71 and $7.58 for the three runs and $3.78 for the lead. The
       first two are too high: both light runs shared one clone, so each one's
       `spend.py` window swallowed the other's transcripts. Priced once over
       that clone, **both light runs together cost $9.81**, about $4.90 each —
       which lands on T42's $4.93 for a light run, and is the dollar or two
       over a lead-run task the ticket said the principal accepted. The true
       portfolio total is $21.17, not the $29.92 the table prints. **Two runs
       in one checkout break the window bound** `price_run` relies on (§15.51),
       and nothing in the record says they shared one. The lead saw the risk at
       intake and said so in its batch without changing the plan, which is the
       right call and not a fix.

       **The lead's own share was 12.6 percent of the portfolio** as the table
       computes it, and 17.9 percent of the corrected total — against 20, 30
       and 47 percent for the three portfolios §15.80h measured, and 46.7
       percent for §15.79g's task-and-goal portfolio. The tier got cheaper by
       doing less, which is what T51 traded the dollar or two for.

    g. **Two project leads read one rule two ways, and the rule moved.** The
       fixture's `CLAUDE.md` names `src/index.js` as the registration point and
       its `README.md` carries a helper table every past helper was added to.
       `strip-prefix`'s project lead put `src/index.js` in the file set, left
       the README alone, and noted the missing row in the PR body as follow-up.
       `strip-suffix`'s put both in, citing `record-format.md`'s shared-file
       list — a manifest, a lockfile, a barrel, shared config — and reading a
       README table row as none of those. **The second reading is right, and
       the first is §15.79i's failure back in a new place**: a PR a human has
       to finish. The words that allowed it were "may name one shared file",
       which reads as a cap of one file rather than a cap on shared files, so
       `simple-path.md` now says the cap counts shared files and that a file
       outside that list joins the set like any other.

       **`strip-suffix` also cut a worktree**, which the simple path did not
       do, and left it registered at the close. Its project lead did that to
       keep off the clone the first run held. The lead had already named that
       hazard, and nothing in the design said what two items in one repo do.
       T51 left it. **§15.90 writes it**, in `simple-path.md`'s "Create the
       branch": the project lead cuts the checkout, records it, and removes it
       at the end. §15.90 also fixes (f)'s double count, which a second
       checkout turns out not to touch.

    h. **A high-effort review of the branch found five seams the light path
       opened.** The path reuses seven of `simple-path.md`'s sections, and the
       first draft assumed each one held for a run that entered halfway down
       the file. Four did not.

       The worst was the deliverable review. The draft called all three of its
       skip conditions true "by construction", and the third is not: "Integrate"
       still tells the project lead to edit whatever shared files the repo
       makes change together, and a repo like crew itself — where two manifests
       move as a pair — leaves the second one for the project lead. The IC
       carries at most the one registration line. So a light-path run could
       skip the only reader of the post-integration diff and ship a shared-file
       edit nobody read. The condition is now a check, not a claim, and
       `simple-path.md`'s "Review the deliverable" says the same thing where
       the step lives.

       Three more: the light path named no **deliverable id**, and five later
       sections read one, so the record would have gone out malformed with
       `crew-record.py` validating nothing — the id is `deliverable-1` now, set
       at step 1. "End the run" put `spec.md` in the PR body, which a
       light-path run never writes — it puts `charter.md` there instead.
       "Review the deliverable" still gated its skip on the `light` **band**,
       and both live light-path runs were `standard`, so the file that owns the
       step said "run it" while `band-rubric.md` said "skip it". The fifth was
       the lead's own: taking the task loop out left "no worktree command",
       which banned the read-only `worktree list` the sentence before it
       allows.

       None of the four reached the live run, because all three items happened
       to sit in repos with one registration point and one deliverable each.
       That is the reading a live run cannot replace: a path that reuses
       sections must be read against every one of them, and the run only
       exercises the branches it happens to take. **Two seeded runs later tried
       to reach the promotion branch and neither did** (§15.91).

89. **A project lead runs in a native iTerm2 tab — 2026-09-11, T40.**
    `session-launch.md` opened every project-lead session with
    `tmux new-window`, so a principal who lives in iTerm2 had to run a tmux
    server to watch the crew. T40 asked whether the lead can open the tab itself
    through iTerm2's Python API. It can. One goal ran end to end in a tab that
    nobody typed in after the hand-off: record
    `~/.claude/crew-t40-live/add-titlecase-parsequery-4cd2/`, `complete`, $9.02
    on the status line and $8.57 by transcript, fixture draft PR
    `jerridan/crew-fixture-string-kit#30`. The full path, two territories
    (`src/text`, `src/url`), two `standard` packages under the IC teammates
    `ic-text` and `ic-url`, five reviews, zero fix rounds and zero escalations.
    Session `a29ab4bf`, named `crew-t40-pl`, Fable 5.1 at high effort, on Claude
    Code 2.1.268 with the `iterm2` package 2.23.

    The launch is one `async_create_tab` call with a custom command, and the
    command is the same `claude` line the tmux launch already used.
    `session-launch.md` carries it as an alternative behind `CREW_LAUNCH=iterm2`.
    The tmux launch keeps every rule it had, and gains one line that says to
    read the variable first. The T40 session stood in for the lead and issued
    the launch itself; no `/crew:lead` session was in the loop.

    a. **The session registers under `--name`, the same as a tmux one.** A
       `SendMessage` to the bare name `crew-t40-pl` resolved and delivered, and
       the project lead read the message and stayed idle as it asked. Nothing in
       registration depends on tmux. `ListAgents` was not called directly: the
       T40 session was a subagent, which has no such tool, so name resolution by
       `SendMessage` is the evidence.

    b. **A custom command runs no interactive shell, and that breaks the run.**
       The first launch passed the `claude` line straight to
       `async_create_tab`. The session came up and its first `SessionStart` hook
       failed with `/bin/sh: node: command not found`: iTerm2 runs a custom
       command with its own environment, and a version manager that loads from
       `.zshrc` never runs. `node` is what the fixture's tests need, so every IC
       would have failed on its acceptance criterion. A login shell alone does
       not fix it — `zsh -l -c` skips `.zshrc`, because that file is for an
       interactive shell. Wrapping the command in `/bin/zsh -ilc '...'` fixes
       it, and a tab made from the default profile and then fed the command by
       `async_send_text` fixes it too. The wrapper is one call, so the wrapper
       is the rule. tmux never showed this, because the tmux server inherits its
       environment from the interactive shell that started it.

    c. **The folder-trust rule holds, and `--plugin-dir` walks past it.** A
       session launched into an untrusted directory in a native tab stops on
       §15.72a's dialog, exactly as it does in a tmux window, and
       `async_send_text` can answer it with Down and Enter. But the same
       directory, launched a second time with `--plugin-dir` added and nothing
       else changed, showed no dialog at all: the session came up at its prompt
       and wrote `hasTrustDialogAccepted: true` into `~/.claude.json` itself.
       T36 saw the dialog on a launch that carried `--plugin-dir`, so this is a
       harness change between that version and 2.1.268, not a property of
       iTerm2. Rule 4 and its check stay as written. A rule that costs one
       `python3 -c` is cheaper than a lead that stalls when the behaviour moves
       back.

    d. **Teammates run in-process, and the tab never splits.** The run spawned
       `ic-text` and `ic-url` in parallel and the tab held exactly one session
       throughout. Both ICs showed in the agents sidebar. The `it2` CLI ships
       inside `iTerm.app` and was on the session's `PATH`, so a pane backend was
       available and in-process still won. This confirms §15.20c from the other
       side: in-process is the default everywhere, and a terminal that supports
       panes does not change it. §15.93 decides that the lead's tmux launch
       opts every project lead into split panes with `--teammate-mode tmux`;
       T55 is the ticket that lands it.

    e. **A split pane appends the agent definition, so §15.20d's split-pane row
       is stale.** `--teammate-mode iterm2` is a hidden flag, with `auto`,
       `tmux`, `iterm2` and `in-process` as its choices. A second tab launched
       with it spawned one `crew:ic` teammate, and iTerm2 split that tab into
       two sessions, so the mode works from a natively launched tab. The
       teammate read back the start of its own system prompt:

       ```
       You are Claude Code, Anthropic's official CLI for Claude.# IC You implement code packages, test-first,
       ```

       §15.20d says a split-pane teammate's definition *replaces* the default
       system prompt and an in-process one's is *appended*. On 2.1.268 both
       append. `crew:ic` is therefore the same agent in both modes, and the rule
       that agent bodies must survive either mode now costs nothing. Do not
       delete that rule: it was right when it was written, and one probe on one
       version is not a guarantee.

    f. **Kill and resume, one for one.** `tmux kill-window -t <name>` becomes
       `app.get_session_by_id(<id>)` and `async_close(force=True)`, on the id
       the launch script printed. `app.get_session_by_id` returning `None` is
       the same evidence as a name absent from `ListAgents`. A lead that lost
       the id finds the tab again by a scan of `app.windows` → `tabs` →
       `sessions`: Claude Code writes `--name` into each session's `autoName`
       variable behind a status glyph, so a match on the name inside that string
       finds it. Nothing new is stored in the record, because the name the
       portfolio already holds is enough. Resume is the same launch command with
       the same name and the same `CREW_RECORD_ROOT`, then the same resume
       message.

    g. **The branch was missing, and the review found it.** The first draft
       said what `CREW_LAUNCH=iterm2` does and never told the lead to read the
       variable. `## The launch` still gave the tmux command with no condition,
       so a lead reading top-down would start a tmux server whatever the
       principal had set. The branch is the first line of `## The launch` now.
       The same review found the two iTerm2 requirements stated with no check
       and no fallback, beside a folder-trust check in the same file that has
       both. The section now carries an import-and-`defaults` check, and a
       failure goes to the principal in the batch — the lead never quietly falls
       back to tmux on a variable the principal set.

    h. **What this run did not prove.** A live `/crew:lead` never issued the
       launch, so `CREW_LAUNCH` has been read by nobody but this ticket. No tab
       was killed and resumed, so (f) is worked out and written, not exercised.
       The split-pane mode carried one probe teammate and no packages, so no
       crew run has been through it. And one machine, one iTerm2 version, one
       `zsh` login: the wrapper in (b) is right for a `.zshrc` version manager
       and has met no other shape of environment.

90. **Two items in one repo run in two checkouts, and a run is priced by its
    own sessions — 2026-09-12, T52.** §15.88g left two things open. The second
    project lead cut a worktree nobody had told it it could cut, and left it
    registered at the close. And `spend.py` priced both runs over the one
    directory their transcripts shared, so each was billed for the other's
    work. T52 writes the rule for the first and fixes the price for the
    second. They are two problems, not one, and the fix for one does not touch
    the other.

    a. **The rule lives in `simple-path.md`'s "Create the branch", and in no
       other file.** That section already owned where a run's git work
       happens: it reads the branch, switches it, and records
       `checkout_branch`. `full-path.md` already borrows it. So the collision
       belongs there, and the section now opens with the question — is this
       checkout held? — and answers it in both directions. `record-format.md`
       owns the two fields it writes, `session-launch.md` carries the one
       sentence the lead adds, and `skills/lead/SKILL.md` gains a constraint
       that points here. Nothing states the rule twice.

    b. **The project lead cuts the checkout, and the lead never does.** The lead
       runs read-only git in a checkout and nothing else (§15.79c, §15.88h), so
       `git worktree add` is not available to it. It has one thing the project
       lead cannot get for itself: it knows a second item is already running in
       that repo before the first has switched a branch. So the lead adds one
       sentence to the hand-off — "Another run holds this checkout" — and the
       project lead acts on it. The project lead also checks `git branch
       --show-current` for a `crew/` branch that is not its own, which catches a
       run no lead launched. Two signals, because the git signal alone is racy:
       two runs that both read `main` before either switches both take the
       checkout.

    c. **Held, the run cuts one worktree and removes it at the end.** The path
       is `<record-dir>/worktrees/<deliverable-id>`, the entry goes in
       `worktrees.json` keyed by the deliverable id — no IC owns it — and a new
       `run.checkout` names it for every later step. `checkout_branch` stays
       `null`, because nothing switched. "End the run" removes the worktree
       after the push, from the target repo and not from inside the worktree.
       That is `strip-suffix`'s judgment in §15.88g, written down, with the two
       record writes it was missing.

       **Two details the branch review caught, and both were real.** The
       `git worktree add` had no **start-point**, so the new branch would have
       started at the clone's `HEAD` — which in the held case is the other
       run's branch, and the draft PR would have carried its commits. §15.79c
       had already found that shape once. The rule now names the repo's
       default branch. And the worktree path said `<record-root>`, which is
       the root above the goal directory and the same for every run under it,
       so two runs would have collided on `worktrees/deliverable-1`. Every run
       since §15.35b has in fact put its worktrees inside the **goal**
       directory, so the convention was written wrong and read right.
       `record-format.md` now says `<record-dir>` and says which directory
       that is.

    d. **A worktree does not separate transcripts, and the ticket's second
       constraint assumed it did.** Claude Code names a transcript directory
       for the session's working directory, and the launch fixes that
       directory. A worktree the project lead cuts after its session started
       changes where git writes and nothing else. The evidence is T51's own
       record: `~/.claude/projects/` holds no directory for
       `.../strip-suffix-6540/worktrees/strip-suffix`, and both light runs'
       transcripts sit under the one clone. So a second checkout was never
       going to fix the double count, and the fix had to go somewhere else.

    e. **A run is priced by its own session subtree.** Claude Code writes a
       session as `<session-id>.jsonl`, with its subagents and its in-process
       teammates under `<session-id>/` — T40's `ic-text` and `ic-url` are
       `agent-aic-text-*.jsonl` and `agent-aic-url-*.jsonl` in there. That
       subtree is one run and nothing else. `run.session_ids` already names
       every session a run had, for the two hooks, so `spend.py` needs no new
       field: it prices those subtrees, the way `lead-spend.py` has always
       priced a lead. The checkout scan stays as the fallback, for a record
       whose sessions wrote no transcript.

       **One rule weakened with it.** A lead that starts inside an item's
       checkout was counted twice, because the run swallowed its transcripts.
       It is not, now: a lead's session id is in no run's `session_ids`. The
       rule stands, because the fallback still counts a directory whole, but
       `lead-spend.py`'s warning and `skills/lead/SKILL.md` both say the
       fallback is the case that costs.

       **The measurement, over T51's own records.** The two light runs price
       $4.52 and $5.51 against the $8.85 and $9.71 their `state.json` files
       hold. The two subtrees together come to $10.03, and the whole directory
       priced open-ended comes to $10.03 as well — the same figure to the
       cent, which is the check that the subtree drops nothing. §15.88f's hand
       correction said $9.81 for the pair, and it was reading a bounded window
       that cuts each run's tail. The goal run, alone in its own clone, moves
       from $7.58 up to $7.76 for that same reason: the session price keeps
       the tail the `completed_at` bound cut (§15.51). T51's corrected
       portfolio is $17.79 of runs and $3.78 of lead, $21.57 in all, against
       the $29.92 the table printed.

       `crew-stats.py` gains `--reprice`, which ignores every stored
       `spend.transcript` and measures each run again from its sessions. It is
       how a figure stored before this entry is corrected, and it is what
       produced the numbers above. All 24 record roots under `~/.claude/crew*/`
       still exit 0, with the flag and without it.

    f. **Neither hook reads a working directory, so a worktree changes nothing
       for them.** `session-end.py` and `pre-compact.py` both find a run by
       globbing `<record-root>/*/state.json` and matching the ending session's
       id against `run.session_ids`. `CREW_RECORD_ROOT` comes from the
       environment the launch set, and no code path in either hook touches the
       working directory. A run in a worktree is marked `interrupted`, has its
       worktrees orphaned, and wakes its lead exactly as a run in a clone does.

    g. **The live run, 2026-09-12.** A Fable lead at high effort, session
       `211ff2e0`, name `crew-t52-lead`, tmux `crew-t52`, portfolio
       `~/.claude/crew-t52-live/lead-2026-09-12-2e42`, plugin dir the T52
       branch. Two items, `stripPrefix` and `stripSuffix`, both in the one
       fixture clone. The second was typed into the lead's pane while the first
       was running: run one opened its record at 22:12:52 UTC and run two
       nineteen seconds later at 22:13:11, and the two ran side by side until
       22:19:04 and 22:22:23. Draft PRs
       `jerridan/crew-fixture-string-kit#36` and `#37`.

       **Each run worked in a checkout of its own**, at
       `runs/<item-id>/<goal-slug>/worktrees/deliverable-1`, and `run.checkout`
       in each `state.json` names it. Both removed the worktree at the close:
       `git worktree list` on the clone prints one line, the clone itself.
       The shared clone was never switched at all — it sat on `main`,
       untouched, for the whole portfolio.

       **The cost, and the double count.** $4.38 and $5.19, against the $8.85
       and $9.71 T51's two runs recorded for the same two helpers in the same
       repo. Each run is priced from its own sessions, so neither figure holds
       the other's work. The lead's seat was $2.53 and the portfolio $12.10,
       with the lead at 20.9 percent.

       **The lead warned both items, not only the second.** The brief said a
       second item was coming, so the lead wrote the hazard into the first
       item's charter as well, and both project leads cut a worktree. The rule
       reads the case as "another run already holds it", and the lead read it
       as "another run will". Neither run was harmed, and the shared checkout
       came out cleaner than the rule asks for. Leave it: a lead that knows a
       second item is coming has the same reason to say so, and the project
       lead's answer is the same either way.

       **One divergence worth a line.** `strip-prefix` deleted its
       `worktrees.json` entry at the close and `strip-suffix` kept the entry
       with a `removed: true` field it invented. "Prune" allowed both readings.
       `record-format.md` now says an entry lives exactly as long as its
       worktree, and that nothing marks a removed one. Neither run wrote a
       `decisions.md` entry for the checkout, which is right: it was a judgment
       call in §15.88g and it is a rule now.

    h. **What this run did not prove.** Both items took the light path, so no
       full-path run has cut a deliverable checkout and had its territory
       worktrees branch from it — that part of `full-path.md` is written and
       not exercised. Nothing was killed in a worktree, so (f) is read from the
       two hooks' code and not run. The `git branch --show-current` signal
       never fired on its own, because the hand-off sentence reached both
       project leads first; the race that second signal exists for has not
       happened yet. And `spend.py`'s checkout fallback priced no live run: it
       was exercised against the older records only.

       **One hole the session window opens, and why it is left open.** A
       **split-pane** teammate is its own session, so it sits outside the
       project lead's subtree and the session price misses it. In-process is
       the default in every terminal crew has run in (§15.20c, §15.89d) and no
       crew run has used a split pane, so no figure misses a teammate today.
       Closing it means holding each teammate's id somewhere the two scripts
       can read, and a project lead is handed no teammate session id at
       spawn. Both scripts say the limit out loud instead. That is a ticket
       the day a run needs a split pane. **That day is T55, and the ticket is
       T56 (§15.93), which also found `run.session_ids` itself the wrong
       field: `hooks/session-end.py` reads it to mark a run interrupted, so a
       teammate's id belongs in a field of its own instead.** Closed by
       §15.102: the teammate's own transcript names its team, so no field is
       needed.

91. **Two seeds tried to force a light-path promotion, and "Size the work"
    absorbed both — 2026-09-12, T53.** §15.88h left the promotion rule
    unexercised: all three T51 items sat in repos with one registration point
    and one deliverable, so nothing reached the branch. T53 seeded the fixture
    twice to force it. Neither seed promoted, and the reason is the finding.

    Both runs are Fable project leads at high effort, each in its own clone of
    `jerridan/crew-fixture-string-kit`, each handed a charter path by typed
    text in tmux `crew-t53`, with `--plugin-dir` on the T53 branch. No lead
    session was in the loop. Records sit under `~/.claude/crew-t53-live/`.

    | | Seed A, `snake-case-helper-bb6f` | Seed B, `word-wrap-helper-fc24` |
    |---|---|---|
    | Session | `cfe7f1b7` | `5085b5af` |
    | The seed | the fixture's `CLAUDE.md` requires a `bin/kit.js` subcommand for every helper | a repo-wide `test/cli-contract.test.js` requires one, and no instruction file says so |
    | Path taken | light | light |
    | Band | standard | standard |
    | Promotions | 0 | 0 |
    | Files in the one package | 5 | 6 |
    | Package reviews, verdict | 1, accepted | 1, accepted |
    | Fix rounds, escalations | 0, 0 | 0, 0 |
    | Draft PR | #34 | #35 |
    | Cost | $5.18 | $4.73 |

    `crew-stats.py` prices the two at $9.91, $4.96 each. The clones differ, so
    each run's `spend.py` window held its own transcripts alone — the double
    count §15.88f measured needs two runs in one checkout, and two runs in two
    checkouts do not show it.

    a. **Question 1 answers itself, so no seed survives it.** "Is the change
       one package — one file set one IC can hold?" leaves the file set to the
       project lead, and a project lead that may choose the set can always make
       it one. Seed A's project lead put `bin/kit.js` and `README.md` beside
       the helper and its test. Seed B's added `docs/cli.md` as well, six files
       over three territories, and wrote in `decisions.md`: "One IC holds all
       six." Both answers are honest readings of the question as written.

    b. **The seam needs a surprise, and a fixture this small has none.**
       Promotion waits for an answer that turns out wrong after the dispatch.
       §15.71 lets a project lead read a small repo directly instead of
       scouting, and both did — seed A's read five files, seed B's read the
       contract test and quoted its lines 15 to 31 in `decisions.md` before it
       dispatched anything. A repo the sizing step reads whole holds nothing
       for the dispatch to discover. Seed B hid the requirement from every
       instruction file and put it in a test, which is the last place left to
       hide it, and the project lead read the test. A seed that reaches the
       seam therefore needs a repo big enough that the scout misses something,
       and the fixture is thirteen files.

    c. **Both runs broke the one-shared-file cap, and neither noticed.** The
       light path allows one shared file, the registration point the repo's
       instruction file marks. Seed A's package named `src/index.js` and
       `bin/kit.js`: two registration points. Seed B's named those two plus
       `docs/cli.md`, and no instruction file marks either of the last two.
       Seed B's IC then reported four of its files as shared, one per line, as
       `ic-contract.md` tells it to. Its project lead read that report and
       still wrote "the project lead edited no shared file at Integrate
       (`src/index.js` was the IC's one registration line)" as the reason it
       skipped the deliverable review. The IC said four; the record says one.

    d. **So the cap becomes a count, and it promotes the run in one case.**
       The four triggers are all post-dispatch discoveries, and (b) says a
       small repo makes none. The cap in (c) is the bound question 1 needed,
       and it was written as a permission on the package — "may name one shared
       file" — never as a check on the set. §15.88g moved the same sentence
       once already, for the same reason. `simple-path.md` now says to write
       the file set, count the shared files in it, and give the second one to
       "Integrate", which is where a shared file goes on every other path and
       which makes the deliverable review run.

       **One case cannot be split that way, and it promotes.** Seed B's
       contract test reads `src/index.js` and `bin/kit.js` together, so the
       suite is red between the two edits. Its IC saw that and said so in its
       report: it put both edits in one commit, "since registering the export
       alone would turn the pre-existing `test/cli-contract.test.js` red
       between those two edits". One commit must carry both files, one
       light-path package may carry one, and no light-path run can hold the
       work. So `simple-path.md` asks one question before the dispatch — does
       the suite stay green with the second edit left for "Integrate"? — and a
       no promotes. Seed B fails that question, which is the evidence the
       question is the right one. Seed A passes it: nothing in that fixture
       goes red between the barrel line and the subcommand, so seed A's second
       shared file belonged at "Integrate" and its deliverable review should
       have run.

    e. **`run.steps_skipped` drops its `spec-critic` entry on a promotion.**
       The ticket left the choice to `record-format.md`, and that file now
       carries it. A promoted run goes back to "Write the spec", writes one and
       dispatches the critic, so the step runs. An entry that stays says a step
       was skipped that a review file on disk proves ran, and `crew-stats.py`
       would count the same run in "Steps skipped by rule" and in the review
       table together. `decisions.md`'s promotion entry holds the history of
       the skip, which is where an audit reads it. The rule names the
       `spec-critic` entry alone. A light-path run writes its
       `deliverable-review` entry at "Review the deliverable", which comes
       after every promotion trigger the path names, so a promotion finds no
       such entry on disk.

    f. **A high-effort review of the branch found four seams the new rule
       opened.** The count said "shared files" and named no test, and two tests
       sit seven lines apart in the same file: `record-format.md`'s category
       list, and the repo's own instruction file. Read by the category list
       alone, the count reaches two on neither seed, which is the defect the
       rule exists to close. So the file now says to read that list by
       function: a file every new thing must be listed in is a barrel, whatever
       the repo calls it.

       The second was worse. Sending the surplus shared file to "Integrate"
       makes the deliverable review run, and `crew:deliverable-reviewer`
       requires `spec.md` and `split.md`, which a light-path run never writes.
       That case was rare before this change, and the change makes it the
       expected end of every two-registration-point repo. "Review the
       deliverable" now names the substitution, the same one "End the run"
       already makes for the PR body.

       Third, a promotion that fires before the dispatch re-enters a route that
       runs "Create the branch" a second time, on a branch step 1 has already
       cut. The rule now says to keep the id, keep the branch, and skip that
       step. Fourth, `band-rubric.md` still told the reader to leave the second
       shared file for "Integrate", with no promotion case anywhere in it; it
       now points at `simple-path.md` for the case it does not own. This is
       §15.88h again, on a smaller change: a rule added to a path that reuses
       sections must be read against every section it reaches.

    g. **What is still unproved.** No run has promoted a light-path item in
       place. Nothing here exercised the record consequences the ticket
       listed — the promotion entry, the branch and `base` that survive, the
       IC's commits, the spec critic on the promoted spec, or (e)'s removal.
       The count and the question in (d) are written and not run, and they
       fire before a dispatch, so running them proves the check and not the
       seam. The fixture branch `t53-seed-b` fails the question by
       construction, which makes it the cheapest test of the check. The seam
       itself waits for a repo big enough to hide a requirement from the scout.

92. **A project lead stays until the work ships — 2026-09-13, T54.** Every
    path ended the same way: open the PR, set `run_state: complete`, send the
    closing report, and the lead killed the window (`session-launch.md`,
    "Closing it"). The one session that had read the code was gone the moment
    the PR opened, which is when the principal starts to have questions about
    it — before the merge, and again after a review lands comments on it. A
    question then went to a lead that reads no code, and a follow-up on the
    same PR was a new item, a new session and a new scout of the same repo.
    The principal asked for the session to stay until the work had shipped,
    so the lead can pass it questions and follow-ups and the principal can
    ask it directly. One item ran through the whole window the same day,
    under a lead, in tmux `crew-t54`, against a fresh clone of
    `jerridan/crew-fixture-string-kit`; the record is
    `~/.claude/crew-t54-live/lead-2026-09-14-f836`, and (g) holds what it
    showed.

    a. **The run gets a fifth state, `delivered`, between `active` and
       `complete`.** The hand-over writes it: `crew-record.py deliver`
       replaces `close`, sets the deliverable's terminal state and
       `run_state: delivered` in one write, and stamps `delivered_at`. The
       session then sits idle. `crew-record.py ship` writes `complete` and
       stamps `completed_at`, and nothing else does. The `work-complete`
       exception (`record-format.md`) moves with it: what it protected was a
       resume re-entering "End the run" and opening a refused PR, and
       `delivered` keeps a resume out of that step the way `complete` did.

    b. **Only the principal's word ends the window.** Shipped means merged and
       deployed, and the second half happens outside the repo where no `gh`
       command sees it. So neither tier decides it: a merged PR is not a go,
       on the reasoning §15.87e gave for a matched gate check. The word goes
       down the channel the goal came up — the lead sends `The work shipped.
       Close the run.`, or the principal types it in the pane. A closed
       portfolio is the word for every `delivered` item it holds, so a
       portfolio never closes over a live session.

    c. **Three kinds of message, answered where they arrived.** A question is
       answered from the record and from `Explore` subagents, with no edit. A
       follow-up is one more package on the same deliverable, run with the
       simple path's loop on every path: an IC edits, the project lead
       verifies, a reviewer reviews, the push lands on the same branch and the
       PR updates itself. The deliverable stays `draft-pr-opened`, because
       that state is terminal and the PR is what gains the commits; the
       package entry and the `decisions.md` entry are the record of the
       follow-up. Work outside the charter is a new goal, and the project lead
       says so instead of taking it. The checkout was restored at the
       hand-over, so a follow-up gets the branch back first — a switch on a
       free checkout, a second cut of the same worktree on a held one — and
       restores it again at the end.

    d. **The lead's item gets a matching state.** `running → delivered` when
       `state.json` shows it, `delivered → done` when it shows `complete`.
       `outcome` fills at `delivered`, since the PR url is known then. The
       delivery is information for the batch, not an escalation entry: an
       entry would set the item `blocked` and re-send on every restart, and
       nothing is blocked. The `expect` line carries what the lead waits for.

    e. **Both hooks count a `delivered` run as live.** `SessionEnd` marks it
       `interrupted` and wakes the lead; `PreCompact` logs its compactions. A
       resumed run whose deliverables are all terminal re-enters the delivered
       window with `run_state: delivered`. A `delivered` item with no live
       session is resumed like a `running` one: a relaunch costs one session
       start, and the alternative is a question with nobody to answer it.

    f. **What it costs.** An idle session spends no tokens, so the window is
       free until a message arrives. What it holds is a tmux window, or an
       iTerm2 tab, per delivered item until the ship word, and a lead's
       `ListAgents` grows with them. `spend.py --write` runs at the hand-over,
       so the closing report still states a figure, and again at `ship`, so
       the window's turns land in the figure that stands. `crew-stats.py`
       prices a `delivered` run open-ended, as it prices any live run.

    g. **The run, 2026-09-14, T54.** One goal, `countWords` in `src/text/`,
       light path, one `standard` package, draft PR #38, thirty-six minutes
       from the lead's launch to the portfolio's close.

       | Step | Wall clock | What the record shows |
       |---|---|---|
       | Hand-over | 03:44Z, 12 min after launch | `run_state: delivered`, `delivered_at`, `pr_url`, `checkout_restored: true`, spend $5.05 |
       | Question through the lead | answered 03:46Z, about 30 s round trip | a `decisions.md` entry citing the branch file and a run of the helper; no edit |
       | Kill and resume | back to `delivered` 03:47Z, no human turn | `SessionEnd` marked `interrupted` and woke the lead; the lead relaunched, sent `--resume`, and the run re-entered the window with a second session id |
       | Follow-up through the lead | pushed 03:55Z, 6 min | a second package, `light`, plan gate skipped; package review and deliverable review both ran; one commit on the same branch, no second PR |
       | Question typed in the pane | answered in 3 s | answered in the pane, from the record |
       | Ship word through the lead | `complete` 04:01Z | `completed_at`, spend $10.06 covering the window, item `done`, window killed, `lead.spend` $4.31 |
       | Portfolio close | 04:02Z | `lead.state: closed`, no live session |

       Both channels ran on the one item rather than on two: the ticket asked
       for a second item for the direct channel, and one question typed in the
       pane showed the same thing at no cost. The follow-up switched the shared
       checkout back to the branch, dispatched an IC, and restored the checkout
       to `main` again; no worktree was cut, so the re-cut case in (c) is still
       unexercised. The deliverable review ran on the follow-up because the
       deliverable then held two packages, which fails the first skip
       condition in `band-rubric.md` — so a light-path run that skipped it at
       the hand-over gets it on its first follow-up, and the reviewer's one
       concern, that the head was not yet on origin, was the push it precedes.

    h. **Two things the run found wrong.** The `deliverable-review` entry in
       `run.steps_skipped` stayed after the review ran, the same tension
       §15.91e closed for `spec-critic`; `record-format.md` and the delivered
       window now say a follow-up that makes the review run removes it. And
       the lead could not do what "The trust check" lets the principal
       approve: the auto-mode classifier refused its write to `~/.claude.json`
       as self-modification, whatever the principal said, so the launch waited
       on the principal setting the trust by hand. `session-launch.md` now
       offers only that route, and drops the offer to write it.

    i. **A high-effort review of the branch found ten seams the new state
       opened.**

       - The gate and `depends_on` fired on the upstream item reaching
         `done`, which now lands at the ship word. Both now fire on
         `delivered`, the moment the PR opens — when they fired before.
       - `--resume` keyed on deliverable state alone, and would have skipped
         a follow-up killed mid-flight. It now reads package state too.
       - `--resume` treated every non-`complete` record the same, and would
         have re-entered a `complete` one. A `complete` record is not resumed.
       - The escalation procedure still said a cleared item goes "back to
         active". A `delivered` item can hold an escalation too, so it now
         says "back to the state it left".
       - A lead resumed a `delivered` item without reading its `state.json`
         first, which could regress a `complete` run back to `delivered`. It
         now reads the record before it resumes anything.
       - A dropped `delivered` item had no path that killed its window, so a
         portfolio close turned into a ship word for work nobody shipped. The
         close now asks, per `delivered` item, before it sends one.
       - Nothing said a report-ending investigation run takes no code
         follow-up, since it merged no code to follow up on. It says so now.
       - `delivered_at` was re-stamped on every entry into `delivered`, so
         the live record's 03:47:31Z resume overwrote the 03:44:32Z
         hand-over. It is now stamped once, on the first entry.
       - An `interrupted` run with terminal deliverables — a principal who
         closed the pane after merging — priced open-ended, as any live run
         does. It now prices through its latest stamp instead.
       - `record-format.md`'s one-write-per-transition rationale contradicted
         the resume rule above it. The file now says which one governs.

93. **One tmux session for the whole portfolio, panes for every teammate
    (2026-09-14, T55).** The lead launches each project lead with `tmux
    new-window -d` (`session-launch.md`, "The launch"). The principal attached
    to their own tmux session, pressed Ctrl-b n to find the project lead, and
    saw nothing. Every window the principal owned stayed on its own session.
    The project lead was live, mid-spec, with a `crew:spec-critic` subagent
    running. Only `tmux capture-pane` showed it.

    a. **Two causes.** `$TMUX` is not the problem: a probe on 2.1.270 ran
       `printenv TMUX` from the Bash tool of a headless `claude` inside a
       tmux window and got the socket path back. The lead's own process,
       session `b8b3bdef`, in tmux session `2` (the one the principal was
       attached to), carried `TMUX=...,2`. The real first cause:
       `session-launch.md`'s "The launch" names no session for
       `tmux new-window`, so the choice was the lead's to make, and the
       lead's live transcript (portfolio `lead-2026-09-13-bac5`, item
       `pp-02-671e`) shows what it chose. The second cause: no
       `--teammate-mode` on the project lead's command, so its IC teammates
       ran in-process (design §15.20c, §15.89d) and never got a pane.

    b. **What the transcript shows.** The lead ran `tmux ls`, saw
       `crew-t54` (a stale detached session left over from yesterday's T54
       run), and launched into it with `-t crew-t54` on its own initiative.
       That window died at once: the tmux server, pid 28070, had auto-started
       from a Claude worktree, `.claude/worktrees/linear-bouncing-frost`,
       since deleted, and a tmux server keeps its start cwd for life.
       `-c <repo>` did not move it there. The pane's path stayed the deleted
       directory, `pwd` inside it printed `.`, and `claude` exited 1 with
       "The current working directory was deleted, so that command didn't
       work. Please cd into a different directory and try again." The lead
       then tried `tmux has-session -t =crew || tmux new-session -d -s crew
       -c <repo> -n <session-name> '...'`, hit the same dead-cwd failure
       once, and only succeeded once it put `cd <repo> &&` at the front of
       the command string. The project lead, session `cfe40013`, came up in
       a fresh detached session named `crew`, window 80x24, no client
       attached. The principal, in session `2`, pressed Ctrl-b n and saw
       nothing: `crew` was not a window inside session `2` to cycle to.

    c. **The decision.** One tmux session, named `crew`, holds every project
       lead. Each project lead gets one window in it, named by its
       `session_name`. Each window splits into the project lead's own pane
       plus one pane per IC teammate, by passing `--teammate-mode tmux` on the
       project lead's `claude` command. The principal attaches with
       `tmux attach -t crew` and cycles windows with Ctrl-b n. The lead itself
       may run anywhere: `tmux new -A -s crew` then `claude` finds the shared
       session and lands the lead's own window in it beside every project
       lead's. (h)'s lead sat in window 0 of an already-existing `crew`
       session, started there by hand rather than through
       `tmux new -A -s crew`, so that command's own window placement for the
       lead is still unprobed. What (h) does confirm is the project lead's
       own launch: its `has-session -t "=crew"` found the existing session,
       made no second `crew`, and its `new-window` landed at index 1 beside
       the lead's window 0. T55 lands this in `session-launch.md` (PR #74,
       branch `t55-lead-tmux-layout`). Its commands, below, are probed
       against tmux 3.7b.

       The launch checks the session first, with `tmux has-session -t "=crew"`.
       It creates the session when the check fails, with
       `tmux new-session -d -s crew -x 200 -y 50`, then launches each project
       lead with `tmux new-window -d -t "=crew:" -n <session-name> -c <repo>
       'cd <repo> && CREW_RECORD_ROOT=... claude ... --teammate-mode tmux
       ...'`. Every later command that addresses a window targets
       `"=crew:=<session-name>"`, and capture reads the pane by
       `{top-left}`, not `.0`, because `.0` fails when `pane-base-index` is 1.

       Five reasons, one per piece. The target is a fixed name, not the
       lead's own judgment, because judgment picked the stale session in (b),
       and one name means a stale session from an earlier run can never be
       picked again, the way `crew-t54` was. `tmux new -A -s crew` lets the
       principal start the lead outside tmux and still attach to the same
       session afterward. The `cd <repo> &&` prefix inside the command
       string survives a server whose own start directory is dead, which
       `-c <repo>` alone does not fix. `=` goes on both the session and the
       window half of the target, because a probe on tmux 3.7b found prefix
       matching applies to window names as well as session names: a bare
       `crew` matches `crew-t54`, and in the same probe a bare `item-1`
       matched a window named `item-10`. And the colon after `crew` names
       the session for `new-window` to open the window in, nothing more; a
       missing colon does not make the command fail with "index in use" on
       tmux 3.7b.

    d. **Why the flag lives in the launch command, not the setting.** A
       project lead could ask for split panes by setting `teammateMode:
       "tmux"` in its own `settings.json` instead of passing
       `--teammate-mode tmux`. The setting would split panes in every one of
       the principal's own tmux sessions too, not only the ones crew starts.
       The flag on the launch command reaches only the project lead's own
       teammates, and it travels with anyone who installs the plugin, where a
       setting would not.

    e. **Limits.** Superseded by §15.97: every agent the project lead
       dispatches is named. Until T66 only full-path ICs were named and only
       they had panes. A pane too small to split (`pane too small`) is not a
       case the project lead can fix itself, so PR #74 makes it an
       `environment` escalation in `full-path.md`.

    f. **Two costs accepted, both from teammates running as their own
       sessions.** First, `spend.py` and `crew-stats.py` still price a
       full-path run short: a split-pane teammate sits outside the project
       lead's subtree, and neither script has a field to read its session id
       from (design §15.90h). Second, `hooks/pre-compact.py`'s
       `session_in_run()` matches a session id against `run.session_ids` and
       against each worktree's own `session_ids` in `worktrees.json`, and a
       split-pane teammate's id is in neither, so it records no compaction
       for one, the same subtree gap in the other hook. §15.90h called the
       first gap "a ticket the day a run needs a split pane". That day is
       this one. **Both gaps are filed as T56.**

    g. **What is still unproved.** No full-path run has launched under this
       layout yet. The first one that does must check four things: that its
       ICs split the window into panes, that the spawn-time `model` still
       lands on each one now that the docs say a definition's `model` applies
       in both display modes (§15.20d, §15.20e), how short `spend.py` and
       `crew-stats.py` report the run before T56, and whether a split-pane
       IC's compaction goes unlogged as (f) predicts. None of these four is
       exercised yet. A fifth thing stays open across both paths: which
       window number a lead lands on when it is actually started with
       `tmux new -A -s crew`, since (h)'s lead was placed in window 0 by
       hand instead.

    h. **The first live run, 2026-09-14 to 15, T55.** 20:38 to 21:55 EDT.
       Lead `crew-t55-lead`, session `cd7549c6`, started by hand in the
       existing `crew` session's window 0, cwd `/Users/jerridan/src/websites`,
       `--plugin-dir` at PR #74's worktree (`c567278`), `--permission-mode
       auto`, Fable at high effort. Portfolio `lead-2026-09-15-6607`, item
       `pp-06-books-slug`, run `pp-06-books-slug-582e`.

       The ensure line and the `new-window` command ran exactly as
       `session-launch.md` now writes them: `tmux has-session -t "=crew" ||
       tmux new-session -d -s crew -x 200 -y 50`, then `tmux new-window -d
       -t "=crew:" -n crew-pl-pp-06-books-slug -c <repo> 'cd <repo> && ...
       --teammate-mode tmux --plugin-dir ...'`. Window 1,
       `crew-pl-pp-06-books-slug`, opened beside the lead's window 0, sized
       200x50, no client attached. The `cd <repo> &&` prefix carried the
       project lead into the repo past the server's own dead-cwd hazard, and
       it registered and loaded its charter about a minute after the send.
       The lead reported both watch commands, `attach -t "=crew"` and
       `switch-client -t "=crew"`, and the Ctrl-b n hint to the principal,
       unprompted.

       The project lead sized the item simple path, one package at band
       `deep` (`decisions.md`: 23 files that change together, splitting
       gains no parallelism). Its IC ran as an unnamed subagent in the
       sidebar, not a teammate, so the window never split. **The full-path
       pane check, the spawn-time model check and the spend-gap measurement
       are still unexercised.** The IC ran on Opus, as the band asked.

       Outcome: delivered 2026-09-15T01:54:44Z, draft PR
       `jerridan/websites#35`, spec critic run twice, package review zero
       findings, deliverable review zero critical findings, no fix rounds.
       Spend $29.03 list (Fable $11.20, Opus $16.85, Sonnet $0.99), priced
       whole because no split-pane teammate existed. The lead set the item
       `delivered` within a minute of the run's own state change, then
       relayed the project lead's five out-of-scope follow-ups and asked the
       principal for the ship word, a drop, or the follow-ups. The ship
       word, `kill-window -t "=crew:=<name>"`, and a resume were not
       exercised in this run.

94. **The review layer costs more than it catches, and the delivered window
    re-runs it — 2026-09-15, T58–T64.** Run
    `agi-3057-handoff-attempt-record-399d` took one package to a draft PR in
    about 69 minutes. 42 of those minutes ran before any IC started: the
    spec, two spec-critic rounds and the plan gate. Six follow-up packages
    came after the hand-over. Each one ran a package review, and the first
    five each re-ran the whole deliverable review. The deliverable review ran
    six times in total — once before the PR opened and once on each of the
    first five follow-ups — and the package review ran nine times. The
    sixth follow-up, package 7, had not had its deliverable review when the
    record was read. All 15 verdicts came back `accepted`. Outside reviewers
    found 19 defects in the same code, and some of them were design-level.
    The run cost $175.35. The build record measures the same layer, by a
    different metric: §15.77a counts the reviews whose verdict sent the
    artifact back, not the defects each review caught. By that count the
    package review sent back 4 of 37 and the deliverable review 2 of 18;
    §15.57 counts 4 of 32 package reviews the same way, and records that 24
    of 29 packages left package review with no line of their code changed.
    §15.77 found all thirty plans on disk approved and none sent back. The
    principal cut the plan gate and the package review, moved the deliverable
    review to after the PR opens, and gave the delivered window a patch mode.
    T58 through T64 carried the work. At that point none of it had run;
    §15.98 is the first run of T58 through T62, once each.

    a. **Where the time and the money went.** The 42 minutes before the first
       IC bought one spec and two critic rounds on one package. The IC itself
       took about 20 minutes. The six follow-ups then paid the review layer
       again on a deliverable that had already passed it. The follow-ups were
       a mypy fix for CI, a TTL constant the principal asked for, a small
       helper, 14 findings from claude[bot], and two Codex review rounds that
       found 2 and 3 findings. Every one of those findings came from outside
       crew. The three fix rounds on packages 5 and 6 came from outside the
       review layer too: no package-review verdict triggered one. An
       `accepted` verdict does not mean the reviewer found nothing — §15.57
       records accepted reviews whose findings led to commits — but across
       these 15 verdicts no review sent an artifact back, while outside
       reviewers returned 19 defects on the same code.

    b. **Why the reviewers agree with the author.** The observation first.
       §15.57 records that the package reviewer caught none of the six defects
       found later, and that every escape was about what a package implied for
       a file it never touched. The 15 accepted verdicts on AGI-3057 sit
       beside 19 defects that outside reviewers found in the same code. The
       proposed explanation: each step reads the documents the project lead
       itself wrote. The package reviewer reads the package brief and its
       acceptance criterion. The deliverable reviewer reads the spec's
       acceptance criteria and the contract. Both critics are told not to
       argue that the goal is wrong. The deliverable reviewer does check some
       things the brief never names — the seams between packages, the shared
       files, a stray file, a credential — so the scoping is not total. What
       no step does is read the code fresh against the goal.

    c. **Two probes, on a throwaway repo with a 15-line diff and one real
       bug.** The first probe ran
       `claude -p --model haiku --output-format json "/code-review medium main"`
       as its own process. It spawned 8 finder agents, all on Haiku, cost
       $0.43, took about four minutes, and found the real bug — a missing
       zero-divisor check. Two mechanics matter. The JSON `result` field holds
       only the last message, so the findings must be collected with
       `--output-format stream-json` or by an instruction in the prompt that
       writes them to a file. And the skill ends by asking to apply fixes;
       under `-p` the process exits instead. One hazard showed up: a Haiku
       finder ran `git checkout main` inside the repo under review. **A
       review runs against a separate worktree, never the run's own
       checkout.** The second probe put the skill under an agent: a Sonnet
       parent spawned a Haiku wrapper agent that invoked the code-review
       skill. The skill ran as a forked execution and spawned zero finders at
       medium effort. The model pinned and the skill was lost. Crew does not
       build on nesting. The bundled skill takes no model flag, and its
       finders follow the normal subagent rule, so the only way to pin their
       model from inside a session is `CLAUDE_CODE_SUBAGENT_MODEL` — which
       would flatten the band rubric for every IC as well. A separate process
       with `--model` is the way.

    d. **Five decisions.** (1) The plan gate goes, on every path and every
       band. The IC still writes `plans/<id>.md`, and nothing approves it
       (T58). (2) The package review goes, at every band and on every path.
       The project lead verifies each package itself: it runs the acceptance
       test and the suite, and it applies the checklist itself on a prose
       package. A failure goes back to the IC as a fix round. Fix rounds and
       promotion keep their caps, and only the trigger changes, from a
       reviewer's verdict to the project lead's own failed verification
       (T58). (3) The deliverable review becomes a skeptical review of the
       whole diff, run after the draft PR opens, as the first round of the
       delivered window. It reads the diff against the goal and the repo, not
       against the spec. It assumes the diff is wrong and looks for how. It
       runs the suite. It reports findings by severity. It says what it looked
       for and did not find. The initial implementation was the headless
       run from (c), in a fresh worktree of the branch; §15.98b found it
       broken three ways and replaced it with the stdin-piped runner
       `review-runner.md`'s "The default command" now states (T59).
       (4) The delivered window gets a patch mode. A change request stays one
       package with an IC and the project lead's verification. Findings from a
       review — CI, a bot, Codex, the principal, or the skeptical review —
       are grouped, and one IC takes each group in the checkout. The project
       lead replies per finding with what changed, and with a reason for
       anything it declined (T60). (5) The goal, the charter or the principal
       at launch may name a replacement for a review step in plain language.
       The project lead runs the replacement in that step's slot and records
       it (T61).

    e. **Deferred, and one open question.** Two items are filed and not
       scheduled: a layered config file that reads the same replacement
       section as (d)(5) (T63), and a crew-owned skill that wraps `codex exec`
       with a pinned model for both the spec review and the diff review (T64).
       T64 was later removed before it was scheduled. A replacement in plain
       language, such as "use Codex via tmux for the skeptical review",
       already runs Codex, and T63 lets a config file hold those words.
       One question stays open and undecided: whether the light path should
       swallow more work, so that a one-package item never spends 42 minutes
       on a spec and two critic rounds. The spec critic sends an artifact back
       more often than any other review step except the split critic, which
       leads at 3 of 8 (§15.77a), so the trade is real and nothing decides it
       here.

    f. **Charter provenance, for any future lead.** A lead writes a charter
       from the principal's goal, and it infers the lines the principal never
       said. Those inferred lines must never bind the project lead the way the
       principal's own words do. T57 is open in this checkout, and the rule
       goes dormant on the day it lands and the lead tier goes. It is recorded
       here for the day a lead comes back.

    g. **`crew-stats.py` mis-counts promotions.** The script reported 7
       promotions for the AGI-3057 run, one per package. The record holds
       none: every package has one `band_history` entry, its prediction, and
       package 5 was assigned `deep` at prediction, not promoted to it. The
       script counts every entry that carries a `cause`, and the prediction
       carries one too. A promotion is a second entry for the same package
       (T62).

95. **The lead tier is removed — 2026-09-16, T57.** The lead was built to hold
    a portfolio and to launch one project-lead session per item, and §15.74,
    §15.80, §15.87 and §15.88 record what it did. Its first real use decided
    against it. On run `agi-3057-handoff-attempt-record-399d` (2026-09-15) the
    lead wrote a 49-line, 928-word charter that named the module location, the
    state enum to reuse, the storage pattern, the TTL, the metrics and the
    flag name. The project lead adopted it unchanged, as `record-format.md`
    required, and the principal then had to reverse one of those choices
    through the project lead: `charter.md` item 5 named 90 days, and the
    principal overrode it. The lead reads no code (§15.88), so when the
    principal asked why, it answered from reports. §15.94f had already named
    the mechanism — a lead infers the charter lines the principal never said,
    and those lines must never bind the project lead the way the principal's
    own words do. The principal's verdict: the tier makes decisions the
    project lead should make, and they would rather drive project leads
    directly until they see the patterns in how they manage them.

    a. **What went.** `skills/lead/` in full, with `session-launch.md`,
       `crew-portfolio.py` and `lead-spend.py`. The portfolio record, and its
       entries in `record-format.md`'s name inventory. `interrupt_lead()` and
       `wake_lead()` in `hooks/session-end.py`, and the portfolio-compaction
       block in `hooks/pre-compact.py`. The "Leads" report and the
       `lead.spend` totals in `crew-stats.py`. The gate section of
       `autonomy-contract.md`, because a gate was held by a portfolio item and
       nothing else could hold one. `CREW_LAUNCH` and the `crew` tmux session,
       because the lead was the only thing that read either: a person now runs
       `/crew:project-lead` in their own session, and `--teammate-mode tmux`
       is what gives a full-path IC a pane.

    b. **What stays.** The charter as an input a person writes: a person hands
       `/crew:project-lead` a charter path, and two runs already did with no
       lead in the loop (§15.22a). The word "principal" stays general — it
       names whoever handed the goal over, a person or a session — so no file
       hard-codes the human as the only principal (§15.22b). The project lead
       still sizes its own work (§15.88), which is the step the lead never
       took over.

    c. **The rule for any future lead.** It never writes a charter line the
       principal did not say. A lead that infers a module path, a storage
       pattern or a constant is making the project lead's decision from
       outside the code, and the principal has to reverse it through two
       sessions. §15.94f states the rule and this item is why it was not
       enough: the lead's own charter was the artifact, so nothing downstream
       could tell an inferred line from a stated one. A lead that comes back
       marks each charter line with its source, or it writes only what the
       principal said.

96. **Haiku runs only an agent whose tools need no approval — 2026-09-16,
    T65.** Auto mode is not supported for Haiku on any provider
    (https://code.claude.com/docs/en/permission-modes.md, "Eliminate prompts
    with auto mode"). A subagent inherits the parent's auto mode, and a
    dispatched agent's own `permissionMode` frontmatter is ignored while the
    parent runs in auto, acceptEdits or bypass mode
    (https://code.claude.com/docs/en/sub-agents.md). A teammate's prompts
    surface in the project lead's session, for a human to answer
    (https://code.claude.com/docs/en/agent-teams.md#permissions). A Haiku
    agent's calls that need approval — `Bash`, `Write`, or `Edit` —
    therefore fall back to a prompt; `Read`, `Glob` and `Grep` inside the
    repo are approved without one in the normal case.

    a. **The mechanism.** The three sources above, read together: no
       approver on Haiku, no override from the dispatched agent's own
       frontmatter, and a teammate's prompt reaching only the project lead's
       session.

    b. **The evidence.** In session `aad2bfca-66ed-47cd-928f-1da15964bbf9`
       (2026-09-16), the project lead dispatched a named Haiku `Explore`
       scout, `repo-scout`. `Explore` carries `Bash`, and every one of its
       calls prompted the principal. The same run's two `crew:ic` dispatches
       ran at `sonnet` and prompted for nothing.

    c. **The cost.** `band-rubric.md`'s "Haiku runs only an agent whose
       tools need no approval" holds the rule. Applying it costs the
       `light` band its saving: a `light` package now runs on `sonnet`, the
       same model as `standard`, because every IC carries `Bash`, `Write`,
       or `Edit`.

97. **Every dispatch is named — 2026-09-16, T66.** The old rule, "only ICs
    are named", rested on §3's claim that a teammate's output never returns
    to the project lead. §15.20b recorded that claim as wrong, and §15.31c
    confirmed by probe that a teammate's final answer arrives in full as
    prose in its idle notification. The principal decided every dispatch is
    named, so every agent the project lead dispatches gets a pane under a
    display mode.

    a. **Why it flipped.** §15.20b's correction removed the reason the old
       rule gave for keeping most agents unnamed — the project lead was
       never actually blind to a teammate's output, only reading it from a
       different channel. Session `aad2bfca-66ed-47cd-928f-1da15964bbf9`
       (2026-09-16, the same run §15.96b cites) is the evidence: the project
       lead named three scouts, `linear-dupes`, `verify-claims` and
       `repo-scout`; each got a pane, each answer reached the project lead
       in its idle notification, and the run proceeded normally. The two
       `crew:ic` dispatches in that same run were unnamed on the simple
       path and ran with no pane. Naming every dispatch makes the pane
       behaviour uniform instead of a special case for ICs.

    b. **What naming still costs.** Read against
       `code.claude.com/docs/en/agent-teams.md`: the result arrives as the
       idle notification's final message, never as a tool result, so a
       record file — where a critic, an IC or a review writes one — stays
       the durable copy. With `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` unset,
       a named agent launches as a plain subagent and the name changes
       nothing, so the rule is stated unconditionally rather than gated on
       the flag. A teammate cannot spawn a teammate, and an in-process
       teammate's own subagents run in the foreground, so a named
       researcher's lookups run one at a time. A teammate applies no
       `skills:` frontmatter, which no crew agent uses. A dispatch's
       permission prompts surface in the project lead's session for the
       human to approve, whichever role was dispatched — previously stated
       only for a teammate IC, the rule now holds for every dispatch alike.
       `SKILL.md`'s "Every dispatch is named" also bans `run_in_background`
       on any dispatch, since it is unsupported for a teammate.

    c. **The ticket stays open.** No run has exercised the flipped rule.
       T66's own ticket names its probe — a spec critic verdict and a
       council batch, both read correctly from idle notifications with the
       teams flag on — and that probe has not run. T66 closes only once it
       has, the same rule T58 through T62 stand under: a ticket whose ticket
       text names a probe stays open until that probe runs, whatever the
       instruction files it changed already say.

98. **The first live runs after T57–T62 — 2026-09-16/17.** T58 through T62
    ran only against `docs/implementation-plan.md`'s evidence and a
    hand-driven run until now. These sessions ran them for the first time
    against a real repo, `crew-fixture-string-kit`, in the records
    `add-padcenter-helper-5b0b` (run 1, one helper, skeptical review) and
    `add-truncate-helper-cfd5` (run 3, one helper, spec review substituted).

    a. **T58.** The project lead's own verification caught a dirty tree after
       the IC's report — an injected probe it traced to a local
       post-commit hook and classified as an environment condition, per
       `ic-contract.md`'s "When a mechanism blocks you" — and, separately, a
       green 23/23 diff whose wrong-type tests had lost their `TypeError`
       assertion. Neither catch needed a package reviewer.
    b. **T59.** A kill mid-review resumed correctly: the resume retired the
       attempt's files to `-attempt1`, wrote new instructions and a new
       session id, and reran the same round. The default runner command
       failed three ways: `--allowedTools` swallowed a positional prompt as
       one more tool name, the bundled pull-request reviewer read the base
       sha as its target commit, and even retargeted at the right diff it
       wrote no report file and no verdict pair. The fixed shape is the one
       now in `review-runner.md`'s "The default command". The review, once
       it ran, caught a defect the project lead's own verification had
       accepted: an
       `assert.throws` object validator checks the `name` string, not the
       class, and a commit message claimed a class assertion its diff did
       not add. Skeptical review rounds in run 1: r1 no conforming report,
       r2 patch round needed (3 of 4 findings accepted), r3 accepted (2 of 4
       nits accepted); the cap was reached, and the last head was recorded
       in `unreviewed_heads`.
    c. **T60.** Four items typed in the pane sorted correctly — two findings,
       two change requests, by the criterion line — and the wrong finding was
       declined with evidence: Python's `str.center` puts the extra fill on
       the right and follows a parity rule. One kill landed between the push
       and the reply, on an API error; the resume completed the ledger and
       then sent the reply, in the correct order. A refused first push was
       retried at once, and the record kept no trace of the refusal.
       Accepted items from one message shared one package, which is the
       deviation the new rule in `simple-path.md` now states.
    d. **T61.** "Use Codex for the spec review" at launch wrote
       `substitutions_requested` before any step ran. The runner was `codex
       exec --sandbox read-only -C <repo> - < instructions > result.txt;
       echo $? > result.exit`. Three rounds ran: re-spec needed twice, on
       real criticals, then ready to split, with `steps_substituted` usage
       of 19357, 19211 and 15796 tokens. Codex's final message appears twice
       in `result.txt`, once before the `tokens used` line and once after.
    e. **T62.** A seeded second `band_history` entry made `crew-stats.py`
       report one promotion; the real record reports zero.
    f. **T57.** Two hand-launched project-lead sessions, with kills and a
       forced `/compact`: `SessionEnd` marked the run interrupted, and
       `PreCompact` logged the compaction. The ship word, typed during the
       compaction restore, lost its Enter keystroke — the same class of
       drop as §15.47.
    g. **Cost.** Run 1 (one helper, four packages, three review rounds) cost
       $32.87. Opus totals $31.74 (277 messages, 35.8M cache-read tokens),
       but that figure folds in the four headless skeptical-review sessions —
       $0.45, $0.48, $1.24 and $1.69, $3.86 together — so the project lead
       session on its own is about $27.9, roughly 85% of the run. The ICs
       (Haiku $0.72, Sonnet $0.41) cost $1.13 more. Run 3 (one helper, spec
       review substituted with Codex, no skeptical review) cost $10.91, of
       which Opus was $10.33 and one headless review session was $0.51, so
       the project lead session on its own is about $9.8, roughly 90% of the
       run. The project lead session, not its ICs or reviews, is where a
       one-helper run's money goes. T67 opens on this finding.
    h. **Stats.** `crew-stats.py` counted `-result.stderr` as a review — 7
       shown for `add-padcenter-helper-5b0b`, 4 real — until this run's fix
       to `COMPANION_SUFFIXES`. A substitution row showed `unmeasured` even
       when its entry carried `usage.tokens`, until this run's fix printed
       the token total instead.

99. **A run marks its PR ready when the skeptical review stops —
    2026-09-23, T69.** Until now every run opened a draft PR, and the
    principal marked it ready by hand. The principal asked for crew to mark
    it ready itself. A PR that is ready starts the repo's automated
    reviewers. The principal wants those reviewers to start after the
    skeptical review is done, not at the hand-over.

    a. **The rule.** `simple-path.md`'s "End the run" still opens a draft.
       `skeptical-review.md`'s "Mark the PR ready" runs `gh pr ready` when
       the review loop is idle: no review owed, no follow-up package open,
       and every round replied to. That happens when the reviewer returns
       `accepted`, when the cap stops the next round, or when the project
       lead declines every finding. A PR that is ready stays ready.
       §15.151 replaces the three-round cap with one goal check.
    b. **Why not ready at the hand-over.** The first version of T69 opened
       the PR ready. A review of that change found that nothing then stopped
       a merge before the skeptical review's patch round landed. A patch on
       a merged branch never reaches `main`. A draft blocks the merge until
       crew is done with the diff.
    c. **Keep it a draft.** When the principal asks for that, in the goal or
       at launch, `SKILL.md`'s "Take the goal" writes the line `PR: draft`
       to `charter.md`. The record then keeps the request across a resume or
       a compaction, and "Mark the PR ready" never runs.
    d. **The state keeps its name.** A deliverable with a PR stays
       `draft-pr-opened` after the PR leaves draft. `crew-record.py`,
       `crew-stats.py` and every past record use that value, and a rename
       breaks the stats over those records. The record does not say whether
       the PR is still a draft. `gh pr view <url> --json isDraft` answers
       that, and "Mark the PR ready" reads it the same way.
    e. **Unexercised.** No run has marked a PR ready yet.

100. **A config file names a review replacement for every run — 2026-09-29,
     T63.** T61 let the principal name a replacement for a review step, one
     run at a time. The principal uses Codex for the skeptical review on a
     work machine, and has no Codex on a personal machine. So the same words
     had to go with every goal on one machine, and never on the other.

     a. **Five sources.** `SKILL.md`'s "Take the goal" reads, from the most
        specific to the least: the words at launch, the goal, `charter.md`,
        `.claude/crew.md` in `run.repo`, and `~/.claude/crew/config.md`. The
        two files hold the same plain words as the other three. For each
        step, the most specific source that names a reviewer wins.
     b. **A cancel.** A source can name the step's own reviewer — "use the
        default skeptical review". It then wins like any other source, and
        the step runs its default. Without this, a repo file that names
        Codex blocks every run on a machine with no Codex.
     c. **The machine file has a fixed path.** It stays at
        `~/.claude/crew/config.md` when `$CREW_RECORD_ROOT` moves the
        records. A machine setting belongs to the machine, not to a record
        root. In the default root the file sits beside the records, and
        `crew-stats.py`'s walk reads only directories and `state.json`, so
        the file changes no count.
     d. **The record names the source.** `run.substitutions_requested`
        gains `repo` and `machine` as values of `source`. T63 first asked
        for the layer on `run.steps_substituted`. It stays off that field:
        `steps_substituted` logs each invocation, and the request field
        already names where the words came from.
     e. **Resolved once.** The sources are read at "Take the goal", and a
        resumed session reads `substitutions_requested` only. A file edited
        after the run starts changes nothing in that run.
     f. **No Codex skill.** T64 would have wrapped `codex exec` in a
        crew-owned skill. The principal runs Codex in a tmux pane, in plain
        words, and a config file holds those words. T64 was removed before
        it was scheduled.
     g. **Unexercised.** No run has read either file yet.

101. **The project lead's cost is cache writes after an idle hour — 2026-09-29,
     T67.** T67 asked where a project lead session's cost goes. Its own run,
     `add-padcenter-helper-5b0b`, has no record or transcript left on the
     measuring machine. So the measurement used the eight most recent
     delivered runs whose project-lead transcripts remain: `w-303`,
     `cms-edit-mode-poc`, `pp-19`, `pp-41-42`, `pp-38-39-40`, `pp-10`,
     `pp-33` and `pp-css-convention`, 2026-09-18 to 26. Each project lead
     ran on Fable 5.1. The scripts sit outside the repo; the method
     is below, so a later session can repeat it.

     a. **The method.** Read the project lead's own transcript, with no
        subagents, and dedupe by message id. Price each call's input, cache
        write (5-minute and 1-hour apart), cache read and output. Then find
        each call that writes more than 30k tokens, and measure the time
        from the call before it. Separately, charge each piece of content
        that enters the context the cache reads it causes on every later
        call, at 4 characters a token.
     b. **The split.** The eight sessions cost $272.02: cache writes $149.55
        (55%), cache reads $73.09 (27%), output $49.12 (18%), input $0.21.
        T67 assumed the cache reads were the cost. They are half the size of
        the writes.
     c. **Where the writes go.** 11 calls rewrote nearly the whole context
        after more than an hour with no call. The 1-hour cache had expired,
        so the context was written again at the 1-hour write price.
        Together they cost $77.52: 52% of the writes and 28.5% of the eight
        sessions. Nine of the 11 came when the principal returned to a
        delivered run, 80 minutes to 47 hours later, with a context of 230k
        to 580k tokens. Those nine cost $72.11, $4.67 to $11.53 each. One
        more came after a wait on the run's own question ($3.84), and one at
        the start of a run in a session idle for an hour ($1.57). `w-303`
        alone paid $35.53 of its $69.56 this way. The rest of the writes is the new content of each
        call, plus the first call of each run and one `ToolSearch` that
        changed the tool list ($5.09).
     d. **What the reads carry.** Tool outputs and tool inputs dominate the
        content that later calls read. Crew's own references, by `Read` and
        by `cat`, cost about $10 over the eight runs: 3.7% of the total. A
        cut to reference reads cannot reach the size of (c).
     e. **The claim this corrects.** `simple-path.md`'s "The delivered
        window" says an idle session spends nothing. The idle time is free,
        but the first message after an hour of it costs a full rewrite of
        the context, and a late run's context is its largest.
     f. **The cut to try.** A cache read resets the 1-hour timer, and on
        Fable 5.1 a read costs $0.25 a million tokens. So a small turn about
        every 50 minutes while the run waits costs about $0.15 an hour on a
        500k context, against $4.67 to $11.53 for one rewrite. That breaks
        even after about 25 to 60 idle hours. Eight of the nine returns in
        (c) came after 1.3 to 9 hours; only the 47-hour gap would have cost
        more. A new session per return also avoids the rewrite, but the
        principal returns to the same session too often for that. T70 holds
        the keep-alive.
     g. **`spend.py` priced Opus 5.5 at Opus 5's rates.** It matched every
        Opus model to one row at $5/$25. Opus 5.5 is $4/$20 with $0.20 cache
        reads, so its own row now prices it. The eight project-lead sessions
        in (b) ran on Fable, so their totals do not change.

102. **A split-pane teammate is found by its team name — 2026-09-29, T56.**
     A split-pane teammate is its own session, outside the project lead's
     subtree. `spend.py` missed its cost, and the `PreCompact` hook matched
     it against nothing (§15.90h, §15.93). T56 planned a new record field for
     teammate ids, and asked where the project lead could learn them.

     a. **The transcript already says.** Each entry of a split-pane
        teammate's transcript, after the first few settings lines, carries
        `teamName: session-<the first 8 characters of the lead's session
        id>` and `agentName: <the name the project lead gave it>`. Two runs
        on 2026-09-19, `pp-19` and `pp-css-convention`, show it. The team
        config under `~/.claude/teams/` also names the members, but Claude
        Code removes it at session end, so it cannot price a finished run.
     b. **`spend.py`.** It reads the first 50 lines of each top-level
        transcript modified since `run.created_at` and prices those whose
        team name matches a session in `run.session_ids`, with each one's
        own subtree. A resumed run has one team per session, and each one
        matches. On `pp-19` it found 10 teammate transcripts, one of them in
        another project directory, and the run's price went from $34.44 to
        $45.61. `pp-css-convention` went from $68.55 to $104.59. A run whose
        teammates ran in-process prices the same as before.
     c. **The `PreCompact` hook.** A hook with no `agent_id` reads the same
        header. A team name that matches a run's session makes the session
        part of the run, and `agentName` becomes the entry's `agent`.
        Against a seeded live copy of `pp-19`, a teammate's payload wrote
        `agent: ic-pp-19-image-sizes-r1`, the lead's payload wrote `agent:
        null` as before, and a session from another project wrote nothing.
        A subagent that a split-pane teammate spawns carries an `agent_id`,
        and its own transcript has no team name. So the hook reads the team
        name from its session's transcript, `<session_id>.jsonl` beside the
        subagent's folder. None of the 29 split-pane teammate transcripts on
        the measuring machine has a subagent yet, so a seeded tree tested
        it: one in the run's team wrote an entry, one in another team wrote
        nothing.
     d. **No new field.** The teammate's id stays out of `run.session_ids`,
        so `hooks/session-end.py` still cannot mark a run `interrupted` when
        a teammate's pane closes.
     e. **The limits.** The team name holds only 8 characters of the lead's
        id. Two lead sessions that share those 8 characters and overlap in
        time would share teammates; at 4 billion values, that is left open.
        The live hook path has not run in a real split-pane compaction, so
        `full-path.md` still treats an empty `run.compactions` as weak proof
        when ICs run in panes.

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

104. **The delivered window watches the PR — 2026-10-17, T72.** Before this
     change, the project lead acted on a PR review only when the principal
     pasted it in. Nothing watched the PR. The principal asked for a watch
     that finds the PR going ready and every review that lands, and for a
     stop before any fix or reply on the PR.

     a. **The window is its own skill.** The principal chose to move the
        whole delivered window, from `simple-path.md`'s "The delivered
        window" to its end, into the skill `crew:delivered-window`. The
        window runs on every path after the hand-over, and the watch, the
        gate and the PR reply made it larger again. `simple-path.md` keeps a
        pointer. The skill names the project lead's skill directory once as
        `<project-lead-dir>`, because the references and scripts it uses stay
        under `skills/project-lead/`.
     b. **A monitor replaces the cron keep-alive.** A `Monitor` command polls
        the PR every 60 seconds through `gh`: its draft state, its reviews, its
        review and conversation comments, and the `fail` bucket of `gh pr
        checks`. It prints a line only for a new item, so a quiet poll costs no
        turn. The monitor expires after 30 minutes, so one cache read lands
        inside the hour, and the expiry wake re-arms it. That wake is the cache
        read that §15.103 bought with a cron fire. A re-arming turn takes two
        calls, the `Monitor` call and the reply, against the cron fire's one.
        §15.103(b) priced a re-arming turn at three. The probe in (f) measured
        two: its transcript holds one `Monitor` call and the reply "ok" in the
        turn the expiry notice opened, and the status line showed one monitor
        after it. Where the `Monitor` tool is absent, the cron job stays, and
        each fire makes the same five reads in one Bash call. A run with no PR
        keeps the cron job of §15.103, whose fire runs no tool, and §15.103
        stands as written for that case.
     c. **The go-ahead gate.** A round from the PR comments or from the
        principal is fixed on the local branch at once, and waits for the
        principal's go-ahead before its push and its replies. A round from
        CI takes no gate, and neither does a PR round whose every item is
        from the principal's own `gh` account. The skeptical review's own
        rounds take no gate: the principal chose to leave them as they were.
        The ask is escalation trigger 8, `go-ahead (round <round-id>)`, and
        the round's `go_ahead_at` records the answer. Resume entry 1a sends
        the report once a gated round's work is in, entries 5 and 7 hold its
        push and its reply until the answer, and entry 1b opens a round from
        items that were held while a round of their kind was open. The
        principal's rubric for what is necessary went into
        `skeptical-review.md`'s "Adjudication is a ledger", for every round of
        every source.
     d. **The marker.** Crew posts to the PR from the principal's own `gh`
        account, so the author of a comment cannot tell crew's reply from the
        principal's. Every comment crew posts ends with the line `crew:
        <round-id> <item id>`, and the poll skips an item whose last line
        starts `crew: `. The item id lets a resumed send match each reply to
        the item it answers.
     e. **`Gate: off`.** A charter line turns the gate off for one run.
        `SKILL.md`'s "Take the goal" writes it when the principal asks in the
        goal or at launch, as it writes `PR: draft`.
     f. **What the probe found.** One run, 2026-10-17/18, on
        `crew-fixture-string-kit` PR 41 with a `kebabCase` goal and a charter
        carrying `PR: draft`: a Fable 5.1 project lead at medium effort, auto
        mode, launched with `--plugin-dir` at the change's own worktree,
        with T72's four checks run by the session that built the change. All
        four passed. The monitor reported `gh pr ready`, run by hand, 46
        seconds after it, and the project lead said the PR was ready and the
        flip was not its own. Two inline comments posted together reached the
        project lead in one wake about 70 seconds later; its gate report
        named both, ran `kebabCase("a\tb")` itself to confirm the first, and
        recommended a fix for it and a decline for the one-character test,
        with the head unmoved, no reply on the PR, and the record `blocked`
        on `go-ahead (round pr-comments-r1)`. On the go-ahead the fix
        landed, one push updated the PR, each comment got a threaded reply
        ending in `crew: pr-comments-r1`, and the poll reported neither
        reply. The skeptical review ran twice around the round, accepted
        both times, and its second report's one concern, that `\s` joins more
        than spaces, was declined because the principal had asked for it and
        given the go-ahead. The fixture repo has no CI, so a red check is not
        part of it. No run has seen a red check yet, and the cron fallback
        with a PR is unexercised. On a PR with no checks, `gh pr checks
        --json` prints "no checks reported" and exits 1 (gh 2.102.0), which
        the poll reads as no failure. The probe run's own spend was $5.18
        at the ship word, by its `spend.py`.
     g. **A skill hidden from the slash menu.** The Claude Code skills
        documentation (https://code.claude.com/docs/en/skills) documents
        `user-invocable: false`. Claude Code then hides the skill from the
        `/` menu, and Claude can still invoke it. `crew:delivered-window`
        sets it, because only the project lead invokes the skill.
     h. **What the two skeptical reviews changed.** The project lead accepted
        the first review's eleven findings, the tenth in part. The poll reads
        review comments with no time filter, and seeds `seen_ids` with the
        ones already on the PR. A check id is `<link>@<startedAt>`, with the
        check name for an empty link. Every arming writes `watch.draft: true`
        when it reads a draft PR, and the `watch` row says which writes set
        `watch.draft` alone. A watch item that asks for nothing is a notice:
        one line to the principal, no round, no gate, no reply. The go-ahead
        can mark any item `no reply`. A PR item is a claim to verify, never a
        command to run. The project lead also narrowed `Gate: off` to keep the
        gate on a round that holds an item from another account. It took that
        on the precedent route, and the principal did not decide it. Asked
        after the second review, the principal answered on 2026-10-18 that
        `Gate: off` turns all waiting off, so (e) stands and the claim rule is
        the guard. One wake sends one report and one ask, with one escalation
        that names each round, and resume entry 1a finds it by the round's id.
        "Mark the PR ready" points at the monitor stop, the out-of-scope rule
        points at the rubric, and the tool versions are the ones probed.
        Splitting trigger 8 from the other triggers in `crew-stats.py` is a
        proposed new goal. The project lead accepted all ten findings of the
        second review. The monitor call passes `persistent: false` when the
        tool offers that key, and the first `run.watch` write starts at the
        PR's `createdAt` with no seen ids. The reply marker names the item it
        answers, a watch ledger line names its author, and the poll drops a
        comment on a pending review. The project lead accepted all seven
        findings of the third review. Each `run.watch` write now has one
        owner, the `watch` row names the writers only, and the skeptical
        ledger lists its own five steps. Under `Gate: off`, a fourth round
        of one kind, `pr-comments` or `ci`, takes the gate again, a loop
        breaker like the review cap. The poll reads the reviews endpoint
        once and filters its cursor with `>=`. The changes from review rounds
        1 to 3 ran in no probe, because the probe in (f) ran before them.
     i. **What the principal's review of PR 100 changed.** The principal
        asked for four changes on 2026-10-18, and the project lead accepted
        all four. CLAUDE.md's build state keeps what is built and exercised,
        and drops the history of the review rounds. A `ci` round takes no
        gate: a red check is fixed, pushed and answered at once. The gate
        moved to after the fix and before the push: the project lead fixes
        an accepted item on the local branch, then reports each item with
        its commits and asks for the go-ahead to push and reply. A PR round
        whose every item is from the principal's own `gh` account takes no
        gate. The project lead also widened the three-round loop breaker
        from `Gate: off` alone to every `pr-comments` or `ci` round that
        takes no gate. No probe ran the moved gate: the probe in (f) ran the
        gate before the fix.

105. **Crew merges on the principal's word — 2026-10-19, T74.** The rule
     read "A human merges" in `CLAUDE.md` and "Crew never merges" in the
     README, and escalation trigger 4 stops a run before any action on
     main. The principal's practice is the opposite: they ask crew to merge
     all the time, and merged PR 100 that way. The rule now says crew merges
     only when the principal says to. `crew:delivered-window` gains "A merge
     request": `gh pr merge` on the principal's word, one line in
     `decisions.md`, and the ship word still asked for after it. Trigger 4
     says a merge the principal asked for is the answer, not the trigger.
     Not probed: PR 100 was merged before the rule was written.

106. **The review mechanics and the replacement rule get their own files —
     2026-10-19, T75.** A second crew skill that reviews a colleague's PR
     needs two things the project lead's lifecycle held. It needs the
     mechanics of a headless review: the detached worktree, the
     instructions file, the runner, the four checks and the session id. It
     also needs the rule for a review step the principal replaced. Both
     sat inside the lifecycle: the mechanics in `skeptical-review.md`, and
     the rule in `SKILL.md`. `review-runner.md` now holds seven sections of
     `skeptical-review.md` word for word except for its pointers.
     `substitution.md` holds the whole section of `SKILL.md` on a replaced
     review step, and `SKILL.md` keeps
     a pointer to `substitution.md`.
     `skeptical-review.md` keeps the stance, the inputs, the schedule, the
     resume list, the ready step, the kill table and the verdict lines.
     The five-source table stays in "Take the goal". No rule changed, and
     every pointer follows the move. The move ran in no probe.

107. **The review skill: `/crew:review` — 2026-10-19, T76.** A second
     user-facing skill reviews a colleague's PR as a skeptical staff
     reviewer and stays with it to the merge. The principal settled ten
     decisions for it on 2026-10-19.
     1. **The stop before a post.** The skill stops at the go-ahead gate
        before every post and push. "Post without asking" at launch, or
        `Gate: off` in the charter, removes it. The principal's goal is to
        iterate until the skill earns the right to post on its own. Each
        stop records whether the principal changed the draft
        (`draft_changed`), so `crew-stats.py` prints an untouched-draft
        rate.
     2. **Three effects on a finding.** `incident` posts "changes
        requested". `bug` posts a comment-only review. `non-blocking` is
        worth raising and not essential, a test-coverage gap for example.
        A slightly stale PR description is not worth raising. A `[Nit]`
        never posts. A finding posts only when the PR introduced it. A
        pre-existing defect stays in the record as a proposed new goal.
     3. **The assist path.** "Fix the blockers yourself" at launch, or
        `Assist: on` in the charter, lets the skill push to the PR branch
        itself, behind the gate. It refuses a fork.
     4. **The merge.** The watch path leaves it to the author. The assist
        path merges on the principal's word.
     5. **A replacement for the review.** "Use Codex for the review" works
        as in the project lead: the same five sources and the same rule
        (`substitution.md`).
     6. **One role.** The orchestrator is the project lead in both skills,
        so every shared reference reads unchanged.
     7. **The window.** The skill enters `crew:delivered-window` after the
        first post. The watch path and the assist path are that window's
        own rounds.
     8. **The refactor first.** `review-runner.md` and `substitution.md`
        were split out in the PR this one is stacked on (T75, §15.106).
     9. **The watch.** A background `Monitor`, as the window already uses,
        with `push` and `merged` added to its kinds. A review run has no
        review round cap.
     10. **The trust data.** Each gate stop records the draft and whether
        the principal changed it.

     What was built: `skills/review/SKILL.md` and
     `skills/review/references/github-review.md`. The window, the watch,
     `record-format.md`, `skeptical-review.md`, `review-output.md`,
     `crew-record.py` and `crew-stats.py` changed to carry a review run.
     A review run's record is `pr-<owner>-<repo>-<n>-<hex>/` with
     `run.kind: review`. Its one deliverable is the PR, in state
     `under-review`. A `skeptical` round takes the gate in a review run.
     The `merged` item is the ship word. The author's PR text is quoted
     line by line in the charter, so it can set no charter line and name no
     reviewer. GitHub refuses an approval or "changes requested" on the
     principal's own PR, so there the event is a comment.

     This run was a goal with two stacked deliverables: the refactor and
     the skill. `full-path.md` says two deliverables is escalation trigger
     7. The principal's ask for two PRs answered the trigger. The project
     lead ran the deliverables one after the other in one checkout, with
     one skeptical review covering both at the end. A later ticket can
     turn this precedent into a rule.

     The skill had run in no probe when it was built. T76 ran it once on a
     real PR (§15.108).

108. **The first `/crew:review` run — 2026-10-19, T76.** One run of the
     skill took PR AdaSupport/monorepo#8122 from its first review to the
     merge queue, in session `c32ee511-ed00-4dbc-b1c2-a7dbe28f85e9`. Both
     skeptical rounds ran through Codex, a replacement that the machine file
     `~/.claude/crew/config.md` named (§15.100). Both gate stops were
     answered `go`, with `draft_changed: false`. Round 1 posted an approval
     with one inline non-blocking comment on prompt wording. Round 2 posted
     an approval and resolved that thread with "Resolved at <sha>". The run
     cost $14.75 at list price: Fable $14.47 and Haiku $0.29, over 22.0M
     tokens, almost all of them cache reads.

     Codex's round 1 tagged a [Critical] for two failing tests in the
     required suite. The project lead found both pre-existing: the diff
     touched lines 26935 to 27491 of the test file, the failures sat at
     lines 22479 to 22589, and every CI check was green. It kept both
     local-only failures off the PR. The PR entered the merge queue at
     16:53Z. The watch read only `state` and `mergedAt`, so it saw nothing,
     and the principal gave the ship word by hand at 17:04Z, with the PR
     still `OPEN` in the queue. The machine file asked for Codex "in a new
     iterm2 pane". The pane opened in the iTerm2 session that had focus,
     because the project lead's own command addressed the current session.

     The principal took six notes. T76 closes on this run, and the PR that
     records it changes the skill for five of the notes.

     a. **Note 1, the posted text.** "Review comment doesn't need to include
        the summary of the PR. That's just for me. Also don't need to
        mention 'crew', that's my personal tooling and isn't known by
        others." The body posts no PR summary. The summary moves to a
        `--- summary` section of the draft file, which never posts, and the
        gate report keeps it. Every marker is an HTML comment that starts
        `<!-- pr-review: `, and no posted text names crew. Limit: the poll
        no longer skips the old `crew: ` marker, so a record from before this
        change, resumed on its PR, reports its own old replies once.
     b. **Note 2, the pane.** "When I set up custom instructions to run
        codex in separate iterm panes, they open in whatever session I'm
        currently in. I changed my instructions to say tmux instead, but I
        wonder if there's a fix for that." `substitution.md`'s "Where it
        runs" now picks the target by one precedence list: the terminal the
        words name when its variable is set, then a window in the detached
        tmux session `crew-review` when the words name tmux with `$TMUX`
        unset, then a split of `$TMUX_PANE`, then a split of the iTerm2
        session whose UUID follows the colon in `$ITERM_SESSION_ID`, then
        a `crew-review` window, then headless. The record keeps the
        outcome as `display`. An osascript probe on the principal's machine split the
        project lead's own session by that UUID. Limit: the default Claude
        runner stays headless, and no run has used the list yet.
     c. **Note 3, the reviewer stays open.** "The skeptical reviewer should
        be left open and communicated back to (ex review lead pushing back
        on a finding), so that when a change happens in the PR then the same
        reviewer looks at it with the recent context, and doesn't have to
        inspect the PR again. (Side note, should other skeptical reviewers
        we use in either skill also be left open?)" Every later skeptical
        round resumes the session of the round before it: `claude -p
        --resume <id>`, or `codex exec resume <id> -`. One prompt carries
        the new head, the delta, the project lead's reply file with its
        pushback, and the ask for a verdict on the whole PR. One call per
        round, because a second call would double the runner's spend. The
        review worktree is one per deliverable, moved in place and removed
        at the ship word, because a resumed session keeps its directory.
        `run.review_sessions` maps each round to its session. Codex ids stay
        out of `run.review_session_ids`, which `spend.py` prices as Claude
        sessions. `codex exec resume` takes no `--sandbox` flag
        (codex-cli 0.163.0), so the resume passes `-c
        sandbox_mode=read-only`. The side note: the resume covers the
        skeptical review in both skills, and nothing else. An in-process
        critic's subject is one short file it re-reads in seconds, and a
        subagent's context ends with it. The runner-based skeptical review is
        the one whose re-inspection of a whole PR costs real time. Limits:
        no resume for an in-process critic, and none for a spec critic,
        replaced or not. A force-push starts a fresh session. A run killed
        and never resumed leaves its review worktree on disk.
     d. **Note 4, the merge queue.** "Monitor did not catch that the PR had
        been added to the merge queue. It should watch for a PR entering the
        merge queue, and consider that the same thing as 'merged'." The poll
        reads `isInMergeQueue` and `mergeQueueEntry { enqueuedAt }` through
        `gh api graphql`, because `gh pr view --json` has no merge-queue
        field (gh 2.92.0). On PR 8122 that read returned `isInMergeQueue:
        true`, PR state `OPEN`, entry state `MERGEABLE` and position 11. A
        `queued` line stops the loop as `merged` does. It is the ship word on
        a review run and a notice on a goal run. Limit: a PR removed from
        the queue later, for example on a failed queue check, is an event the
        watch does not see, and nothing re-arms it. On a goal run the loop
        stops at the queue, so it reports no later merge either.
     e. **Note 5, the pre-existing filter.** "Crew lead did a good job at
        filtering out pre-existing issues." No change: `github-review.md`'s
        pre-existing rule held two local-only failures out of the post.
     f. **Note 6, two rounds with no wait.** The principal asked that the
        gate not wait in two cases, when the new head's skeptical review is
        clean and the author made no other significant change: the review
        approved with suggestions or nits and the author took them, or it
        withheld approval over blocking findings and the author fixed them.
        `crew:delivered-window`'s "The go-ahead gate" now posts round `n+1`
        with no ask when six conditions hold: every round-`n` finding was
        inline, the resumed review lists no finding that is not
        pre-existing, no push of the run's own is in the range, every hunk of
        the delta sits within 30 lines of a finding or in its test file, the
        review says `Beyond the findings: none`, and the span text of every
        open posted finding from every earlier round is gone at the new
        head. The entry's answer is
        `auto: findings answered`, and `crew-stats.py` counts it as an auto
        post, not an escalation. Limits: a body-only finding keeps the gate,
        a goal run is out of scope, and the 30-line bound is a guess no run
        has tested.

     The resume, the merge-queue line, the pane rule and the no-wait post
     are unexercised. T77 runs each of them once on the fixture repo.

109. **Where a review run's time goes before the reviewer starts —
     2026-10-20, T78.** Six `/crew:review` records (PRs 8110, 8121, 8122,
     8544, 8545 and 8588 of AdaSupport/monorepo) took a median 7.3 minutes
     from the launch to the reviewer's start, with a range of 4.9 to 16.0.
     The two scouts took a median 0.9 minutes of it, cost $0.29 to $0.60 a
     run, and ran beside the project lead's own writes: in two runs the
     project lead read their answers one to three minutes after they
     returned. The transcript of the 8110 run put the rest in three places.
     The project lead spent 1.3 minutes opening the T76 and 8122 records to
     learn the charter's and the ledger's shape, 1.6 minutes drafting the
     charter, the record and `decisions.md`, and two minutes on an API error
     that made it re-read the references it had just read.

     Scout-1's answer, the suite and setup command, reached the runner's
     instructions in all six runs, and the four reviewers that ran used it.
     In 8121 it set the review's working directory, because the
     `Bash(yarn test *)` rule matches only a command that starts with
     `yarn test`. Scout-2's answer, which instruction files apply, had no
     reader: no instructions file carried it, and the one finding that cited
     a rule file cited one scout-2 had not named. The question earns its
     place on the goal path, where the spec and the ICs read it, and not on
     a review.

     T78 made three changes to `skills/review/SKILL.md`: the charter's shape
     is a template block in the skill, the review dispatches one scout, and
     the dispatch moves to right after the checkout so the scout runs while
     the project lead writes the charter and the record. No run has
     exercised the change. The ceiling is three to four minutes off the
     phase; the remainder is the project lead's own drafting and `gh`
     round-trips. A cached per-repo suite command in the machine config
     would remove the scout on both paths, and the principal set it aside
     because a repo's suite command changes.

     The same runs showed a second defect. The review body opened with the
     event the findings earned, as `github-review.md`'s "The body shape"
     then said, and the project lead wrote it in crew's words: "The
     findings earn a comment: one bug, posted inline. It is the must-fix
     the description already names, so this review stays a comment until
     that fix lands." An author has no effect rule, no ledger and no round
     to read that against. GitHub labels the event itself. The body shape
     now opens with a plain count of the findings and names none of crew's
     machinery. The own-PR sentence stays, because GitHub gives the author
     no other reason for a comment where an approval was due.

110. **The PR watch missed an approval with no body — 2026-10-22.** The
     principal saw an approval land on a PR and no `review` line reach the
     project lead. The poll's reviews read kept a review only when its body
     was not empty. GitHub lets a reviewer approve with no body, and that is
     the usual approval, so the watch dropped most of them. An approval is a
     notice in the delivered window's sort, but the principal must hear
     about it: it is often the word that the PR can merge. The read now also
     keeps an approval with an empty body. It still drops a comment-only
     review with an empty body, because that review holds only inline
     comments, and the review comments read reports those. Checked against
     sample reviews with `jq`; no live run has read the change yet.

111. **The review runner lost rounds to its own mechanics — 2026-10-25, T79.**
     Issue #115. Eight records lost a headless review round to
     `review-runner.md`, not to the review. A resumed round wrote over the
     round-1 report in `agi-3942-reviewer-55-models-c178/decisions.md:75`,
     `agi-3973-zendesk-support-recipe-f216/decisions.md:109` and
     `agi-4411-auto-review-evals-v1-7e3a/decisions.md:110`, and the project
     lead restored the text from its own context. The variadic
     `--allowedTools` flag took the prompt as one of its values in
     `add-padcenter-helper-5b0b/decisions.md:297`,
     `add-truncate-helper-cfd5/decisions.md:101-116` and
     `deepsec-gha-hardening-cd71/decisions.md:108-112`. The runner reviewed
     the wrong commit twice (`add-padcenter-helper-5b0b/decisions.md:126-152`,
     `add-truncate-helper-cfd5/decisions.md:118-142`). After two failed runs,
     one head shipped with no review
     (`add-truncate-helper-cfd5/decisions.md:144-157`). Codex wrote its own
     report file against the "return it as output" instruction in five
     records, among them
     `agi-3062-linked-playbook-return-status-0e44/decisions.md:88`.

     T79 changed `review-runner.md` and `substitution.md` in three places. A
     resumed round writes to its own round's path, never to the previous
     round's path. Check 4 confirms that the previous report still opens with
     its own `Reviewed:` sha. A `Reviewed:` sha that does not match
     `run.review_pending.head` fails the round, and the round reruns fresh. A
     result with an empty `result` field and `Input must be provided` on
     stderr is a failed launch. The project lead retires it, reruns it as the
     failure path's one retry, and logs the command line. A replacement runner
     gets the absolute report path. The project lead reads that file first and
     the runner's output second, and `run.steps_substituted` records which one
     it read.

     The issue also asked for the Codex sandbox flags that stop the yarn, git
     and localhost denials. That is out of scope. The repo holds no evidence
     of which flag stops which denial, and nothing in this run could test
     Codex. No run has exercised any of these changes.

112. **Check 2 failed a sound review, and the report write was refused —
     2026-10-25, T79.** Issues #88 and #89. One cloud-routine run, on crew
     0.1.75 and Claude Code 2.1.280, took a one-package upgrade to
     jerridan/websites#66. Both review attempts said `accepted` and ran the
     suite green. Both failed check 2, because the reviewer tried `pnpm
     install --frozen-lockfile`, `npm view`, `node -e` and `pnpm check-types`,
     and each denial counted as a failure. The second failure escalated, and
     the routine ended `blocked` with nobody to answer it. In the same run,
     the reviewer could not write its report under `/root/.claude/crew/`: that
     headless session treated the path as sensitive. The evidence is the PR
     body of jerridan/websites#66, section "Spike findings". This is one
     observation, in one cloud routine, on one version. T79's own skeptical
     review, a local headless run, wrote its report under `~/.claude/crew/`
     with no refusal.

     Check 2 now fails on outcomes, not on denials: no report in the file or
     in the `result` field, a suite that did not run, or a `Cannot verify`
     that bears on the verdict. Every other denial goes to
     `run.review_results[<n>].denied`, and adjudication reads it. The allow
     list grants every verification gate the scout recorded, one rule per
     gate, and read-only package probes such as `npm view` and `pnpm why`.
     `node -e`, `python -c` and every install command stay off it. The scout's
     suite question now asks for the other CI gates too. When the project lead
     ran the setup command, the reviewer's instructions say "Dependencies are
     installed. Do not install."

     `review-runner.md` now states the sensitive-path refusal as seen once,
     with the local run that saw none. It says that a
     `CREW_RECORD_ROOT` outside `~/.claude` avoids it, and it names the
     `result`-field fallback for a write that is refused anyway. The
     `Write(...)` rule that #89 proposed is not added: `Edit(...)` governs the
     report write, and the paragraph that says so stays. The default record
     root stays `~/.claude/crew/`. The spec left a move to the principal's
     sweep answer, and the root did not move. No run has exercised these
     changes.

113. **Standing instructions are read whole — 2026-10-25, T79.** Issue #111.
     Across 44 records, the project lead relearned facts about a repo, or the
     principal typed them again. About 16 records found again which tests are
     red on main. About 10 tripped on a pre-push hook that rejects a rebased
     branch, for example
     `agi-3068-attempt-transitions-ch-810b/decisions.md:270-273` and
     `sup-306-run-error-handoff-6298/decisions.md:91-94`. Six records missed a
     CI gate in local verification and paid a patch round for it, for example
     `byron-menu-trigger-button-c217/decisions.md:69`. Five records needed
     "mark the PR ready" although `config.md` already said so
     (`agi-3058-requested-attempt-hooks-a4b6/decisions.md:117`). Three
     escalations asked which Linear team owns a new ticket
     (`byron-menu-trigger-button-c217/decisions.md:47-48`).

     The project lead now reads `.claude/crew.md` and
     `~/.claude/crew/config.md` whole at "Take the goal", on every path and on
     a review run, and writes `run.standing_instructions`. `SKILL.md`'s
     "Standing instructions" names the nine sections it acts on: `Reviewers`,
     `Known red tests`, `Gates`, `Hook workarounds`, `Ticket defaults`, `PR
     readiness`, `Done`, `Branch names` and `Go-ahead`. The
     reviewer-replacement parse is now the `Reviewers` section. Every IC
     dispatch and every reviewer's instructions carry the text of both files.
     When the principal corrects a repo fact at the hand-over or in the
     delivered window, the project lead offers to write it to
     `.claude/crew.md`, and quotes the wording. No run has read a
     standing-instructions file under these rules.

114. **A baseline of red tests per deliverable — 2026-10-25, T79.** Issue
     #110. About 16 of 44 records show a reviewer raising a test that was
     already red on the merge base, and the project lead finding the cause
     again.
     `sup-306-run-error-handoff-6298/decisions.md:72,100,121,156,177,191,219`
     raised the same `TestFastKnowledgeSearchEmitsAnalytics` pair in 7 of 10
     rounds. `pr-AdaSupport-monorepo-8122-44e8/decisions.md:15-18,29-31`
     raised the same `[Critical]` for a baseline failure in two rounds.
     `pr-AdaSupport-monorepo-8110-b4a8/decisions.md:17` reproduced 128
     baseline type errors in both rounds. A local LaunchDarkly flag broke the
     flag-off tests in three records, and each diagnosed it again, for example
     `agi-3067-attempt-id-trigger-response-f7bd/decisions.md:202,222`.

     Before round 1 of a deliverable, the project lead now detaches the review
     worktree at the deliverable's `base`, runs every gate the scout recorded,
     and writes `reviews/baseline.md`, seeded first from `Known red tests`. A
     repo with no suite writes `No suite.` Every reviewer's instructions and
     every delivered-window IC dispatch carry the file, with the sentence that
     a test on it is red before the change. Adjudication declines a finding
     that names a listed test, with the reason `baseline`. It does not decline
     a finding that a listed test fails differently. The issue proposed that
     an IC run the baseline on the full path. The project lead runs it on
     every path instead, in the review worktree it already cuts. No run has
     written a baseline. A review run writes none now (§15.133).

115. **The project lead escalated questions it could answer — 2026-10-25,
     T79.** Issue #114. Of 16 escalations in one batch of 11 records, at least
     7 ended with the principal choosing the option the project lead had
     recommended. All four "proceed or one more spec round?" asks got
     "proceed". The charter already held the answer in
     `add-truncate-helper-cfd5/decisions.md:17-20` and
     `remove-processes-v3-7e3a/decisions.md:4,17`. Three records asked which
     Linear ticket to use, and every answer named a team
     (`byron-menu-trigger-button-c217/decisions.md:47`).
     `agi-3068-attempt-transitions-0368/decisions.md:33` asked the question
     that `agi-3068-attempt-transitions-ch-810b/decisions.md:61-69` had asked,
     and that the principal had answered 15 hours earlier. A VPN fault in
     `delete-26-integration-icons-9bd7` cleared before the principal replied.

     `autonomy-contract.md` now has the project lead check three sources
     before any escalation except trigger 8: the charter, the standing
     instructions, and every sibling record on the same ticket. The
     escalation's entry carries a `Checked:` line. A reversible preference
     question with a recommendation at medium confidence or higher is decided
     on that recommendation, logged with `Reversible: yes, decided on
     recommendation`, and listed at the hand-over. "Take the goal" scans the
     record root for a live run on the same ticket before it writes the
     charter, and offers `--resume`. The project lead retries an environment
     fault three times at one minute before it escalates. No run has exercised
     these rules.

116. **The go-ahead gate stopped on bot rounds — 2026-10-25, T79.** Issue
     #109. Across 44 records, 34 go-ahead asks were answered, and 31 of them
     were "go" with no change to the draft. The waits ran from 1 minute to 17
     hours. `agi-3973-zendesk-support-recipe-f216/decisions.md:121-123` waited
     17 hours on a bot round, and
     `pr-AdaSupport-monorepo-8699-a8ae/state.json` spent 143 minutes at the
     gate, 77% of the run. The six-condition no-wait rule for a later
     skeptical round never fired in 11 review runs. On 2026-10-23 the
     principal said: "do not wait for my permission to reply to bot-generated
     reviews. Only human reviews."

     The gate is now decided by the author of each item. A `pr-comments` round
     takes it only when an item comes from a human who is not the principal. A
     login that ends in `[bot]`, or that equals the principal's own `gh`
     login, is not one. A `ci` round takes no gate, and a `principal` round
     still takes it. The six-condition rule is gone. On a review run,
     skeptical round 1 takes the gate, and a later round posts with no wait
     when its report raises no new finding. `Gate: off` still covers
     everything. T77's probe of the old no-wait post is struck. No run has
     exercised the new gate.

117. **The review cap stays at three, and an accepted verdict stops the review
     — 2026-10-25, T79.** Issue #113. After the three-round cap, every new
     head ships with no crew review: `agi-3058-requested-attempt-hooks-a4b6`
     holds 15 unreviewed heads, `agi-3067-attempt-id-trigger-response-f7bd` 10
     and `byron-menu-trigger-button-c217` 8. The principal ordered rounds past
     the cap in at least 7 records, for example
     `agi-3062-linked-playbook-return-status-0e44/decisions.md:103,126`. In
     `sup-306-run-error-handoff-6298/decisions.md:128` the project lead
     hand-edited `review_pending` to run one. Each round started with no
     memory of the last:
     `agi-3066-simpleapp-http-attempt-7120/decisions.md:124,145,187` declined
     the same Critical three times, for about 345k Codex tokens and no
     package.

     The cap stays at three rounds, counted as before. That is the principal's
     constraint, so the issue's proposal that a round with nothing above
     `[Nit]` spends no cap is not adopted. Instead, an `accepted` verdict
     stops the review. The patch round for its findings integrates with
     `--no-review accepted-round`, the new head is not armed, and
     `unreviewed_heads` records it with that reason. The next message to the
     principal names the head. A head with new scope is armed as before. A
     resumed round is a delta review: the reviewer reads `git diff <previous
     head>..HEAD` and the reply file first. A finding the project lead
     declined with a reason stays declined unless the reviewer names new
     evidence. "Run one more review" past the cap is `crew-record.py
     arm-review --head <sha> --past-cap`, and the project lead never
     hand-edits `review_pending`. A review run arms every head, its own
     assist push included. The accepted-verdict stop is a goal run's rule.
     No run has exercised these changes.
     §15.151 replaces the three-round cap with one goal check.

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

119. **Fix rounds patched the cited line only — 2026-10-25, T79.** Issue #116.
     Four records fixed one defect class in three successive rounds.
     `agi-4411-auto-review-evals-v1-7e3a/decisions.md:131,145,152` fixed
     sanitising in rounds 1, 3 and 4, and `:180,187,194` a process kill in
     rounds 5, 6 and 7.
     `agi-3973-zendesk-support-recipe-f216/decisions.md:117,151,179` fixed
     `check_handle` in rounds 1, 3 and 4. In
     `agi-3731-attempt-contract-test-8533/decisions.md:187`, four reviewers
     missed a test that passed with the code deleted.

     The issue named a fix-round brief in `ic-contract.md`, and that file
     holds none. The brief rule went to `simple-path.md`'s "Fix rounds", and
     the IC's own duties to `ic-contract.md`'s "Report contract". A fix-round
     or patch-round brief now asks the IC to search the deliverable's whole
     diff for every other site of the same defect class, fix each one, and
     list the sites it checked. The project lead's verification greps for the
     pattern the finding named, not the cited line alone. For a weak-test
     finding, the IC breaks the behaviour, confirms the test fails, restores
     the behaviour, and reports both outputs. No run has exercised these
     rules.

120. **The script writes the logbook — 2026-10-25, T79.** Issue #117. The
     model typed `decisions.md` timestamps, and they disagree with
     `state.json` by hours.
     `agi-3945-deep-finders-twice-delta-rereview-bdc2/decisions.md:108-113`
     says 10-23 00:55 for a delivery that `state.json` stamps 10-22 23:16.
     `t76-review-skill-first-run-9e2c/decisions.md:99-104` says 22:07 for a
     run complete at 18:59.
     `agi-3068-attempt-transitions-ch-810b/decisions.md:10-36` holds five
     identical stamps. Entries late in long runs lack `Route`, `Citation` or
     `Timestamp`, for example
     `agi-3355-escalation-on-accepted-1ffa/decisions.md:55-78`. `state.json`
     holds a `replied_at` before its `opened_at` in rounds 2 and 3 of
     `agi-3966-cleanup-items-1cce`. Review runs logged the runner choice in 4
     of 11.

     `crew-record.py` gained a `decision` subcommand, with `--pending` and
     `decision update`. It stamps `Timestamp:` from the clock, writes the
     lines in one fixed order, and exits 2 on a missing field. It gained
     `round open`, `round go-ahead`, `round replied` and `round drop`, so the
     clock writes every round stamp, in order. `record-format.md` owns both. A
     hand-written entry is the fallback when the script is unavailable, and it
     is marked `Written by hand`. The three opening entries are one call each.
     A review run logs its runner choice from `run.substitutions_requested`
     before round 1. The issue proposed that `init` write the opening entries.
     Each stays a `decision` call at its own step instead. No run has used the
     subcommands.

121. **Launch check 1 reports a block that does not hold — 2026-10-25, T79.**
     `full-path.md`'s launch check 1 tests worktree isolation with `git -C
     <repo> status` from another worktree, and reads a refusal as a block on
     the full path. This run's own record, `eleven-open-issues-c11b`, shows
     that the block does not hold. Its `decisions.md` entry "Preference sweep"
     records a worktree-isolated session. The guard refused every `git -C
     <foreign path>` form, and every compound command it could not parse. It
     allowed `git worktree add <path>` from the checkout, and a plain `cd
     <path> && git ...` after it. The run cut two worktrees and finished the
     full path. Two earlier records, `d2-reviewers-and-repo-config-6be9` and
     `d3-github-posting-and-ci-packaging-35e4`, asked the principal the same
     question and left the worktree instead.

     Launch check 1 and the IC contract's worktree rule, which forbids `cd
     <path> && git`, both need a correction. T79 changes neither file. T80
     owns the correction, and no run has exercised it.

122. **The principal's code review of PR #118 caught what three crew rounds
     did not — 2026-10-26, T79.** Crew reviewed PR #118 in three rounds.
     `reviews/skeptical-r1.md` found 0 critical, 4 concerns and 10 nits.
     `skeptical-r2.md` found 2 concerns and 2 nits. `skeptical-r3.md`
     accepted the diff with 1 nit. The principal then ran `/code-review
     medium 118`. It found ten more, and nine were real.
     `reviews/principal-r1-reply.md` holds the ledger.

     Five were edge cases in the script and its record shape. `fdb4d8a`
     fixed four. A `decision` title with a newline is now refused.
     `--pending` with `--answer`, `--citation` or `--confidence` exits 2.
     `decision` on a mistyped path exits 2 and no longer creates a stray
     record directory. `decision update` keeps the pending `Timestamp:` and
     writes `Updated:` after it. The fifth, `--opened-at` rejecting other
     ISO-8601 forms, was fixed in the rule: the ledger header's `Opened at:`
     now takes the script's own `YYYY-MM-DDTHH:MM:SSZ` shape, written from
     the clock.

     Four were holes in the rules, closed by `8776d62..e7e2a43`. The
     sibling-record scan matched `UTF-8` and review records, so a sibling now
     counts only when its `goal_slug` starts with the lowercased token and
     its `run.kind` is not `review`. The baseline was measured once while a
     review run's base moves, so it is now written again at each new base.
     The accepted-verdict stop applied to a review run's assist push, so a
     review run now arms every head, and `arm_review` exits 2 on a review
     run (§15.117). An ungated no-wait round was told to run `round
     go-ahead`, so it now writes none.

     The tenth finding was declined. It said a superseded pending head is
     recorded nowhere. The ordinary supersession path records it nowhere
     either, and the new head holds the old head's scope as its ancestor.

     The three crew rounds were resumed sessions that read the delta. The
     principal's reviewer was fresh and used a different recipe. Whether that
     difference found the nine is a question for a later finding, not a
     conclusion here. No run has exercised the fixes.

123. **A saved copy of the poll hid an approval — 2026-10-27, T81.** On PR
     #9157 the principal had to tell the project lead about an approval. The
     watch did not report it. The approval was `APPROVED` with an empty body.
     Crew 0.1.88 (#108) reports that review, but the run's watch did not use
     0.1.88's poll.

     The run started on 0.1.87. At its first arming, the project lead wrote
     the filled poll to `pr-watch.sh` in the record, and each later arming
     ran that file. `pr-watch.md` said to pass the whole text as the
     `Monitor` command, and it did not forbid a file. The session moved to
     0.1.88 and read the new skill files, but the file kept the 0.1.87 poll.
     The project lead then copied the file with `sed` to the record of its
     next goal. Two review records from before #108 had the same kind of
     copy. The principal reported the defect in both kinds of run.

     The poll is now a plugin script, `skills/delivered-window/scripts/
     pr-watch.sh`. It reads the PR and the cursor from `state.json` at each
     start, so an arming always runs the poll of the loaded plugin version.
     `pr-watch.md` forbids a copy. The script also takes a short `head` sha
     as the same head, because that record held a 10-character sha, and
     the first poll from it printed a false `push`.

     The script ran against a seed of the #9157 record. It printed the
     approval, ended on the merge, and exited 2 on each malformed record. No
     crew run has armed the watch from the script yet.

124. **Harden `crew:review` for many runs at once — 2026-10-30, T82.** Issues
     #121 and #115. The review-queue trial of 2026-10-27 and 2026-10-28 ran 18
     PRs through `/crew:review`, and its lessons are #121. #115 is a resumed
     Codex session that wrote its round 2 report over round 1. The round
     number reserved before the dispatch, the prompt on stdin, check 4's
     head comparison and a report path per round already closed #115's
     failure. This goal verified them and changed none. No crew run has
     exercised any change below.

     R1, the suite from the standing instructions. A review run dispatched
     `scout-1` on every PR, at 3 to 5 minutes each, and the answer never
     changed for a known repo. `skills/project-lead/SKILL.md`'s
     "Standing instructions" table now defines `Setup`, one install command
     with an optional `Lockfile: <path>` line. With a `Gates` section, a
     review run dispatches no scout (`skills/review/SKILL.md`, "Take the
     PR" step 6). The issue asked for an install once per repo per day.
     The setup command now runs once per review worktree, and again on a
     later round only when a lockfile changed between the two heads. The
     reason: a review run cuts one worktree per deliverable under its own
     record directory, so an install cannot carry across runs. A shared
     install per repo is #122's queue session. `skills/review/SKILL.md`'s
     "Review" holds the cadence and the lockfile list. #121 item 1's form,
     one install per repo per day, stays open with #122. A review run runs
     no setup command now, and the `Setup` section is gone (§15.133).

     R2, the auto-review bot. A new `Auto-review` section names the bot's
     login. "Adjudicate" reads the bot's latest review and its inline
     comments, and takes each blocking item on the current head as a claim
     on the ledger. A review on an older head is stale, and no claim comes
     from it. `skeptical-review.md`'s "Adjudication is a ledger" names the
     source of every line, `review` or `bot`, and `record-format.md` gives
     the ledger header an `Auto-review:` line.

     R3, the severity rubric. The trial showed that Codex's own labels spent
     5 rounds on one lint-ratchet regex. `skills/review/references/
     severity-rubric.md` holds the v1 rubric from #121 word for word. The
     reviewer proposes a `Severity:` label (`review-output.md`), the project
     lead labels each finding again, and the label alone decides the post.
     `github-review.md`'s label rule holds the six-row table, and its event
     rule has three rows. The `Effect:` line and its three values are gone.

     R4, approve last. On PR 9223 an approval put the PR in the merge queue,
     and the queue then refused crew's fix. The assist path now runs fix,
     push, re-review, approve (`skills/review/SKILL.md`, "The assist path").
     `github-review.md`'s "The post command" re-reads `headRefOid`,
     `reviewDecision` and `mergeable` before every approval and after every
     head move, and the approval's `commit_id` is that re-read head. A
     `CONFLICTING` PR goes to the principal, and crew takes no action on it.

     R5, two launch words and a default. `Rounds: <n>` caps the assist
     path's fix rounds, 3 by default. `Re-review: skip when prose-only or
     under 20 lines` skips the re-review of crew's own push. Both are
     charter lines in `record-format.md`. A round takes no gate, round 1
     included, when its suite ran and its report states no finding (a review
     run drops the suite condition, and a finding dropped as `CI reports it`
     is a finding held back, §15.133). It
     records the answer `auto: no findings`, which `crew-stats.py` counts as
     an auto post. The principal's review of the PR narrowed this rule. It
     first read "a round whose ledger posts nothing", which let a round with
     no suite, or with every finding held back, post with no gate. The
     third skeptical round of the branch added a third condition: the
     ledger holds no `bot` claim that posts. The rule read the skeptical
     report alone, so a blocking claim from the auto-review bot could post
     with no gate.

     R6, the watch past the queue. Two queue drops and a merge conflict went
     unwatched in the trial, because the window ended at `queued`.
     `pr-watch.sh` now stops on `merged` and `closed` only. It prints
     `queued` once per entry into the queue, from `run.watch.queued`, and a
     `dequeued` line when a queued PR leaves the queue still open.
     `skills/delivered-window/scripts/dequeue-diagnosis.sh` prints the
     removal reason, the `merge_group` runs and the failed job's log.
     `crew:delivered-window` sorts a `dequeued` item as a `ci` round when a
     `merge_group` run failed, and as a notice otherwise. Two seeded runs are
     the evidence, in the record's `reports/scripts.md` and
     `reports/patch-scripts.md`. `pr-watch.sh once` ran on a seeded record
     against the fixture PR jerridan/crew-fixture-string-kit#38, and printed
     `dequeued`.
     `dequeue-diagnosis.sh` ran on that PR, and printed three `none`
     sections and the `mergeable` value. No crew run has exercised either
     script.

     R7, the draft's bytes. Two posts lost their marker because the body was
     retyped. `skills/review/scripts/review-json.py` builds the post JSON
     from the draft file, and exits 2 when the body or a comment does not
     end with a marker. `github-review.md`'s "The post command" makes it the
     one way to build the JSON. Seeded runs are the evidence, in the
     record's `reports/scripts.md` and `reports/patch-scripts.md`. On a
     seeded draft, the JSON's body and comments came out byte-equal to the
     draft, each with its marker. A draft with a missing marker exited with
     status 2. `crew-record.py --help` exited 0. No crew run has exercised
     the change.

     R8, a startup check and a hang alarm. On 2026-10-29 a Codex self-update
     hung the command-line tool for 21 minutes with no output.
     `review-runner.md`'s "The startup check and the cap" runs
     `timeout 15 claude --version` before every round, and retries a failure
     three times before it escalates. The default runner gets a 2700-second
     cap, because `claude -p --output-format json` prints nothing until it
     exits. The replacement streams progress, so `substitution.md`'s run
     script kills it after 600 seconds with no output. The alarm is a kill,
     not a warning: the script kills the runner and its children, and
     writes exit 124. The failure path's one retry then runs, and a second
     failure escalates. The reason: a runner that streams progress and then
     stays silent for 600 seconds is the hang the issue named. The
     principal's review of the PR raised the limit from 180 seconds. Codex
     prints nothing while a suite command runs, so a four-minute suite would
     be killed at 180 seconds. A 21-minute hang is still caught at 600.

     #115 also asked for Codex sandbox flags. They stay out of scope:
     Codex is not installed on this machine, so nothing could test them, as
     T79 found.

125. **The severity rubric on goal runs — 2026-10-30.** The spec critic, the
     split critic and the skeptical review tagged findings `[Critical]`,
     `[Concern]` or `[Nit]`, while `/crew:review` already used
     `skills/review/references/severity-rubric.md` (item 124, R3). A goal run
     now uses that rubric too, and the three tags are gone from `agents/`
     and `skills/`. This item supersedes the tag rules that earlier items
     state. No run has exercised the change.

     Every finding carries a required `Severity:` line: `blocking`,
     `suggestion`, `nit` or `unsure`. `review-output.md` owns the shape. The
     four-line return reads `Findings: <n> blocking, <n> suggestion, <n> nit,
     <n> unsure` and `Blocking count: <n>`, and a report file ends with three
     closing lines: `Findings:`, `Verdict:` and `Blocking count:`. Every
     goal-run review dispatch, the skeptical review's instructions file and a
     replacement spec critic's prompt carry the rubric whole. The rubric
     speaks of merging code, so each critic says what `blocking` means for
     its own artifact: for the spec, it cannot be split as written; for the
     split, it is not dispatchable.

     The project lead labels each finding again, and its label alone decides
     the action. `skills/project-lead/SKILL.md` holds the goal-run map beside
     its adjudication rule: `blocking` is a fix round, a re-spec, a re-split
     or a patch-round package; `suggestion` and `nit` are applied inline or
     declined; `don't post` and `not real` go to the ledger only; `unsure` is
     one question to the principal. On the skeptical review, an accepted
     suggestion or nit is a patch-round package, because the project lead
     edits the target repo only at Integrate. The label decides first, and
     `skeptical-review.md`'s dispositions then decide what a finding
     becomes. `github-review.md` stays the owner on a review run.

     A round with no finding the project lead labels `blocking` is the last
     of its kind. A spec-critic round goes on to the sweep, and a
     split-critic round to dispatch. A skeptical verdict is `accepted`
     exactly when no finding is blocking, and the project lead's labels
     override the reviewer's verdict in both directions, with a
     `decisions.md` entry. An accepted round's patch packages integrate with
     `--no-review accepted-round`. The reply file ends with
     `Verdict after labels:`, and a resumed session and the delivered window
     read the verdict there, never from the report. The caps and a review
     run's rules do not change. The principal asked that every finding be
     read through the rubric, so the project lead labels every finding of
     every round, whatever its source, and one scale holds for all of them.

     `record-format.md` names the label in a report, in the skeptical reply
     file and in a `decisions.md` entry for a critic finding the project lead
     does not apply. `crew-stats.py` reports label totals per review kind
     from the `Findings:` line, in its table and under `labels` in `--json`.
     A report written before this item has no such line, so the script counts
     its tagged finding headings, with Critical as blocking, Concern as
     suggestion and Nit as nit. A seeded record with one report of each shape
     printed the expected totals and exited 0.
     §15.151 replaces the three-round cap with one goal check.

126. **Launch check 1 probes the worktree root — 2026-10-30, T80, #120.**
     Item 121 found that launch check 1 blocks a full path that can run. Run
     `pp-34-convert-pages-0c34` (crew 0.1.89, 2026-10-29) asked the
     principal the same question again. That run cut, read and removed a
     probe worktree under `<repo>/.claude/worktrees/crew/` from an isolated
     session, with `git -C`.

     A probe from the isolated session that wrote this item, on 2026-10-30,
     found the guard narrower than either report says. It refused `git -C`
     into the shared checkout. It also refused two commands it could not
     parse: a `cd` chained with `git fetch`, a pipe and a shell variable, and
     a Python heredoc whose text named git. It allowed `git worktree add` to
     three roots: the session's scratchpad, `~/.claude/crew/`, and
     `.claude/worktrees/crew/` inside the session's worktree. In each
     worktree it allowed `git -C <path> status`, and `cd <path> && git ...`
     worked in the two outside roots. `git -C <path> commit` worked under
     `~/.claude/crew/`. Item 121's run saw a refusal of every `git -C` into a
     foreign path. The guard's behavior may differ between Claude Code
     versions, so the check probes instead of assuming.

     Launch check 1 is now "The worktree root is reachable". It probes the
     default root `<record-dir>/worktrees` with `worktree add`, `status` and
     `worktree remove`. A worktree-isolated session that refuses the default
     uses `<repo>/.claude/worktrees/crew/<goal-slug>`, which must be
     gitignored and inside no package. `decisions.md` records the choice.
     Escalation trigger 6 no longer names isolation. `ic-contract.md`'s
     worktree rule keeps `git -C` and allows `cd <worktree> && git` after a
     refusal. `full-path.md`'s own copy of that rule became a pointer.
     `record-format.md` names the fallback path and tells the project lead
     to write each `crew-record.py` path as a literal. No run has exercised
     the change.

     A `/code-review medium` of PR #128 found seven real gaps, and the
     principal had six of them fixed. First, the fallback covered only the
     territory worktrees, while the review worktree and a held checkout
     still lived under `<record-dir>`. Check 1 now chooses one base,
     `run.worktree_base`, for every worktree of the run. It runs at the
     preference sweep on every path, because every path cuts a review
     worktree. Second, the skeptical-review launch command names git in a
     compound form. A probe of that shape was refused in this isolated
     session, and the same command from a script file ran. The project lead
     now writes the command to `reviews/skeptical-r<n>-run.sh` and runs it
     with `bash`. Third, the probe removes its worktree after every `add`
     that passed. Fourth, the fallback base must pass a suite check, because
     vitest collects `.claude/` by default. Fifth, the agents' self-review
     points at the IC contract's worktree rule instead of a copy of it.
     Sixth, the README no longer requires an ordinary clone. The principal
     set aside one more finding: Claude Code can remove the session's
     worktree at exit, and a fallback base inside it goes too. The ICs
     commit after every green step, so only uncommitted work is at risk.
     `/crew:review` still cuts its review worktree under `<record-dir>`.

127. **A merge's deploy marks the run shipped — 2026-10-30, T83.** The principal
     asked never to type the ship word again. Before this,
     `crew:delivered-window` said that shipped means merged and deployed, and
     that no `gh` command sees a deploy. So a merge was only a notice in a goal
     run, and the principal had to type the word.

     `gh` sees two kinds of deploy: a GitHub deployment of the merge commit,
     and a GitHub Actions run on it. The project lead now arms a deploy watch
     on a `merged` item in a goal run. A `queued` item stays the notice that
     §15.124 made it, because the queue can still reject the PR. The watch is
     `pr-watch.sh` in its `deploy` mode. A `deployed` line is the ship word,
     and the project lead runs the ship steps itself. A new `Deploy` standing
     instruction names the signal: `environment: <name>`, `workflow: <name>`,
     `none` or `manual`, with an optional `timeout: <minutes>`, 180 by default.
     A review run with `Done: rolled out` arms the same watch. The project
     lead writes `run.deploy` when it arms the watch, and a resumed run reads
     it.

     With no `Deploy` section, the script reads the repo's GitHub deployments.
     A repo with deployments is matched on the merge commit: a deployment
     whose `production_environment` is true or whose environment is named
     `production` or `prod`, because many deploy tools leave the flag false.
     Only the newest matching deployment counts, so an older success never
     hides a newer failure. A repo with no deployment objects may still deploy
     from Actions, so the script then looks for a run on the merge commit whose
     name holds `deploy` or `release`, and judges it as a named workflow. Only
     with neither does it print `no-deploy`, and that line is the ship word.
     It waits 10 minutes after the merge first, because the run may not exist
     yet. A failed read prints nothing, and the next poll tries again.

     `none` says the repo has no deploy process, so the merge itself is the
     ship word and no watch arms. `manual` says the repo deploys where `gh`
     cannot see, such as a deploy tool outside GitHub. Only there does the
     word stay the principal's after a merge, which was the rule before this
     finding. The two exist because the default cannot tell a repo with no
     deploy from a repo that deploys out of sight, and a wrong guess either
     closes a run early or asks for the word again.

     A `deploy-failed` line and a `deploy-timeout` line stay notices, and the
     ship word stays the principal's. Each is a real problem: the merge is
     live in no known way, or the deploy broke. A failed deploy of a merged
     PR is not a finding about the diff the project lead delivered, so patch
     mode does not take it unless the principal says so. In workflow mode only
     `failure`, `timed_out` and `startup_failure` fail. A cancelled or skipped
     run is no result, and a newer run replaces it.

     A review of the PR found four more defects, and the script now handles
     them. The timeout counted from the merge, so a re-armed watch timed out
     at once: `run.deploy.since` holds the arming time, and the count starts
     there. A reported failure or timeout printed again on every fallback fire
     and every resume: `run.deploy.ended` holds the kind, and a watch with it
     set prints nothing until a re-arm clears it. A poll whose `gh pr view`
     failed after the merge lost the timeout check, so the script keeps the
     merge commit and time from the last good read. A `timeout_minutes` that
     is not a positive integer now stops the script with exit 2.

     The script ran against a seeded record on a public PR with a successful
     deployment and workflow run, and on a PR in a repo with no deployments. A
     stub `gh`, which applies the script's own filters to canned JSON, ran the
     failure, cancelled, newest-deployment, grace, `since`, `ended` and
     cached-read cases. No crew run has armed the deploy watch yet.

128. **The review queue and the review board — 2026-10-31, T84, T85, #122,
     #123.**
     Removed in §15.138.

     The review-queue trial of 2026-10-27 and 2026-10-28 found that a
     `/crew:review` child refuses a go-ahead, a standing rule or a "skip the
     re-review" that another session relays. That refusal is correct. So a
     queue cannot work by relay. One queue session holds the principal's
     word and does every outward action itself, and each child only reviews
     and fixes. The trial log and the demo mod that #122 and #123 name were
     not on the build machine, so the issue text was the only source.

     A child is a separate interactive `claude` session in tmux, because a
     teammate cannot invoke a skill. The launch words "Report to the queue
     session <name>" write `Queue:` and `Gate: off` in its charter. In child
     mode, `/crew:review` posts nothing, writes `ready.json` in its record,
     sends one `ready:` message, and stops before the delivered window.
     `skills/review-queue/references/ready-file.md` owns the file, and
     `skills/review-queue/references/board.md` owns the board file both the
     queue and the mod read. #122's repo-specific version check before an
     enqueue became a standing-instructions section, `Pre-enqueue checks`,
     decided at the sweep on the project lead's recommendation. Under
     `review`, a `CONFLICTING` PR gets no merge agent, because that policy
     pushes nothing.

     The mod is crew's first TypeScript. `hooks/hooks.json` names it under
     `modules` beside the two command hooks, and `claude plugin validate`
     accepts both. It arms on the skill prompt in either form,
     `crew:review-queue` or `review-queue`, because the types file does not
     say which one a plugin skill reports. Ten tests passed under `claude
     plugin test`, and the test run failed at the red commit.

     The skeptical review's round 1 found two blocking defects that every
     earlier check missed. First, the `/review-board` text fallback first
     printed when `$.ui.open` reported the pane not placed. The engine places
     a pane that the person's command opens at any width, so that answer
     never comes, and the test mocked it. The hook now reads the command's
     `presentation.columns` and prints the text table under 110 columns. The
     test kit sets that width. Second, the queue polled only queued rows, so
     a `review`-policy PR left at `next: author` was never read again. The
     round also kept the queue's files out of `crew-stats.py`'s record walk. A probe ran `pr-watch.sh once`
     on the minimal record the queue builds for a queued PR, against merged
     PR #128: it printed `merged` and exited 0. No queue session, no child
     and no installed copy of the mod has run.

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

130. **A review in a worktree of the principal's checkout, and CI for the
     local suite — 2026-11-04, T87, #132.**
     Its queue parts were removed in §15.138. The worktree and CI parts hold
     for a review run.

     A queue review of one 140-line
     Python PR on a large monorepo took about 40 minutes, and the code
     review took about 4. The queue cloned the repo, cut a worktree for the
     child outside any folder Claude Code trusts, and the runner cut a second
     worktree and installed from scratch. The review then ran the suite at
     the base and at the head, while CI ran the same suite on every head.

     The measurements, round 1 then round 2 on a 49-line follow-up push:
     the trust prompt cost about 4 minutes and then 0. The dependency
     install cost about 10 minutes both times. The suite at the base took 8
     minutes and then 24, and at the head 15 and then 24. The review took 4
     minutes both times. Both CI runs passed before the local runs ended,
     and the local runs found nothing that CI did not. The clone also failed
     twice on the first run: HTTPS had no credentials, and `git clone
     --reference` failed with `fatal: pack has 1 unresolved delta`.

     Five design points, each with its reason.

     First, find the checkout and never clone. The principal already has
     one, and a clone is the step that failed. The order is a `Checkouts`
     line in `~/.claude/crew/config.md`, then the queue session's own
     checkout, found with `git rev-parse --git-common-dir` from a linked
     worktree, then a question to the principal. A guess would put a review
     in a repo the principal never named.

     Second, one worktree per review, and `crew:review` owns it. The queue
     cut a worktree and the runner cut another, so one PR paid for two
     trees and two installs. Now the queue launches the child with the
     checkout as its directory, and `review-runner.md` cuts the one tree at
     `<checkout>/.claude/worktrees/crew-pr-<n>`. That tree serves the review
     and the assist fix, so `run.checkout` is the tree and `checkout_branch`
     is `null`. The main working tree is never switched, and a dirty main
     tree is no blocker. A fix round puts the tree on a local branch,
     `crew/pr-<n>`, and pushes it by refspec, because the principal's main
     tree can hold `<headRefName>`, and git refuses a branch that two
     worktrees hold. A goal run keeps its own review worktree under the
     record.

     Third, put the worktree inside the repo. A folder inside the checkout
     is already trusted, so the trust prompt goes. Claude Code's own
     `EnterWorktree` uses the same `.claude/worktrees/` folder. The runner
     checks once per checkout that the repo ignores the folder, and tells the
     principal once when it does not.

     Fourth, add the `Gates` value `ci`. With it, a review reads the check
     runs and commit statuses of the reviewed head in place of a local suite
     and local gates, and no setup command runs. The project lead waits up
     to 30 minutes for a running check, and lists one still running as
     `pending`. The reviewer is told that CI ran the suite and may spot-check
     the diff against the code. A fork head runs no code, as before. A goal
     run ignores the value, because its verification is the project lead's
     own and the scout's answer stands. The value is gone, and a review run
     reads no check at all (§15.133).

     Fifth, update the cleanup. "Clean up" removes each worktree of the row
     with `git worktree remove --force`, prunes, and deletes the local
     `crew/pr-<n>` branch. A branch is shared by every worktree of a
     checkout, so the removal alone would leave one branch per assisted PR
     in the principal's repo. No step of the queue runs `checkout`,
     `switch`, `reset` or `clean` in the main working tree.

     The issue lists five related problems from the same run: the board pane
     that did not open, the shared `Reviewers` section, repeated
     `review-comment` lines from `pr-watch.sh`, a late `ready:` message from
     an old round, and a cancelled check that made CI read as not green.
     They are separate fixes, and this change does not touch them. No run
     has exercised this change.

131. **Subagent mode, on trial — 2026-11-02.** The principal wants to try
     crew with no teammates. With `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS`
     unset, every dispatch is now a background subagent. With the flag set,
     nothing changes. `SKILL.md`'s "Every dispatch is named" owns the two
     modes, and `run.dispatch_modes` records which one each session of a run used.

     a. **Why.** The principal keeps `remoteControlAtStartup: true` in the
        user settings. Each split-pane teammate is its own `claude` process,
        so it starts its own Remote Control session. Crew cannot stop that.
        The Agent tool takes no settings and no working directory. A teammate
        gets only the project lead's `--settings` flag and the project
        settings of the project lead's directory. `--remote-control` is never
        passed to a teammate. A subagent runs inside the project lead's
        process, so it has no Remote Control session.

     b. **The record held no subagent run.** Every crew transcript still on
        this machine, from 2026-10-03 on, dispatched each named agent as a
        teammate: `status: "teammate_spawned"`. Of the last three days' 160
        dispatches, 159 were in-process (`is_splitpane: false`), and one
        could not be classified. An in-process teammate looks like a
        subagent in the agents sidebar, but it uses the mailbox, the idle
        notification and the teams flag. Before T66, the simple path's
        unnamed ICs were plain subagents (§15.97a), but their transcripts
        are gone.

     c. **The probe.** On Claude Code 2.1.316, one Sonnet session started
        with the flag set to `0` dispatched two background `crew:ic`
        subagents on Haiku. The probe cost $0.46, and four checks passed:

        - The two ICs ran in parallel.
        - `SendMessage` to `main` reached the project lead as a new turn
          while the IC still ran.
        - The final report arrived as a `SubagentHandback` `<agent-message>`
          turn, and a task notification with no text followed it.
        - `SendMessage` to the IC's name resumed each finished IC. Each IC
          then wrote a token that it got only in its first prompt.

        A background subagent's report reaches its caller only through
        `SubagentHandback`. After a resume, an IC that ended with plain text
        got a `[handback-send-enforce]` notice, then called the tool. Each
        IC saw no Claude Code default system prompt. Its prompt opened with
        "You are a Claude agent, built on Anthropic's Claude Agent SDK.",
        then the `# IC` body. Each IC had the repo `CLAUDE.md`, the user's
        `CLAUDE.md` and the memory index. Neither IC had the parent's
        conversation. `.meta.json` names the agent, so `spend.py` and the
        `PreCompact` hook find a subagent the same way as an in-process
        teammate.

     d. **Still open.** No crew run has used subagent mode. Four questions
        need a run:

        - Does a background subagent commit in a worktree, or does it stall
          or fail on a permission prompt?
        - Can it write to the record root?
        - Do its nested lookups run in the background?
        - Does every role hand back? The harness's `SubagentHandback`
          instruction is generic, but only `crew:ic` has received it.

        The teammate ICs' first request was about 21,400 to 23,800 tokens.
        The probe's was about 16,000, but its prompt held no contract, so
        the two figures do not compare. To answer the cost question, price
        the first runs in each mode with `spend.py`, and use
        `run.dispatch_modes` to tell the modes apart. `crew-stats.py` does
        not report the field yet.

     e. **The review of PR #131 changed two rules.** The project lead first
        read the mode with `echo`. That reading can be wrong in two ways:
        the harness also takes `true` as on, and the Bash shell loads the
        user's profile, which can export a value that `--settings`
        overrides for the harness. The mode now comes from the first
        dispatch's result, because only the harness knows it. The record
        keeps one mode per session, so a run that changes mode on a resume
        keeps both.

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

133. **A review run runs no local check — 2026-11-05, #136.**
     Its queue-child parts were removed in §15.138. The no-local-check rule
     holds.

     The principal
     asked for a review that reads the diff and nothing else. A review run
     ran a setup command, a baseline at the base, a suite and the gates, and
     CI ran the same checks on every head. The `Gates` value `ci` of §15.130
     read the PR's checks in place of that run, and it still cost a wait of
     up to 30 minutes and a block in the reviewer's instructions. The
     issue and the owner's comment ask for no local check and no CI read.
     What changed:

     First, a review run, a queue child included, runs no setup command,
     writes no `reviews/baseline.md` and runs no suite and no gate, at the
     base and at every head, on a fork too. It dispatches no scout, because
     the scout's one question on a review run was the suite. The `Setup`
     section, `Suite: on fork`, the launch words "Run the suite on this
     fork" and the `Gates` value `ci` are gone. A `Gates` section whose only
     line is `ci` reads as no `Gates` section on a goal run. A goal run keeps
     the scout's questions, `Gates`, `Known red tests`, the baseline and the
     skeptical review's suite.

     Second, the reviewer of a review run reads the diff, the PR text and
     the code around the change, with read-only commands. It gets one block
     in place of the suite paragraph, and the block tells it to raise every
     behavior defect and to report no tool output as a finding. "The label
     rule" of `github-review.md` drops a finding that is a tool's own output
     from every source, the queue's inline read too, with the reason
     `CI reports it`. Such a finding is a finding held back for the
     go-ahead gate. An assist fix round and a merge agent run no
     suite, and the push's CI verifies.

     Third, the delivered window reads no check on a review run.
     `pr-watch.sh` reads `run.kind` and makes no `gh pr checks` call for a
     review run, so no `check` line exists. A `dequeued` item is a notice
     with no diagnosis and no `ci` round. The no-gate rule drops its "its
     suite ran" condition. An earlier design split a head by who pushed it
     and let crew check its own push. The project lead chose the simpler rule,
     following the owner's comment that only the queue's triage reads CI: the
     PR's CI verifies crew's push, and the author and the principal see the
     result on the PR.

     The PR's review comments (round pr-comments-r1) fixed six sites. A
     round that dropped a finding as a tool's own output takes the gate.
     The drop covers a tool's own output only, never a behavior defect. The
     IC of a review run writes the test and runs none, and `ic-contract.md`
     owns that exception. The no-suite outcome has a review-run form. The
     project lead runs no test on a review run, the acceptance criterion
     included, and `simple-path.md`'s "Verify before you believe" owns that
     rule (round skeptical-r2). The `dequeued` rule and the no-gate
     condition each have one owner.

     No run has exercised this change. The seeded-record check of
     `pr-watch.sh` printed a `check` line for a goal run and none for a
     review run, with `gh` stubbed.

134. **A shipped goal closes its GitHub issue — 2026-11-06.** The run for
     #136 merged its PR, and the issue stayed open. The PR body linked the
     issue with no closing keyword, and nothing in crew closed it. The
     principal asked that a project lead close the issue that a shipped PR
     resolves.

     "Take the goal" now writes one `Issue: <owner>/<repo>#<n>` line to
     `charter.md` for each GitHub issue the goal names. `simple-path.md`'s
     "End the run", which the full path borrows, puts `Closes
     <owner>/<repo>#<n>` in the PR body, so GitHub closes the issue on a
     merge into the default branch. GitHub does not close it on a merge into
     another branch, so "The word that the work shipped" closes each named
     issue that is still open once the PR merged. A PR that closed with no
     merge closes no issue. A review run writes no `Issue:` line: its PR and
     its issues are the author's.

     No run has exercised this change.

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

137. **A repo with no deploy workflow ships 2 minutes after the
     merge — 2026-11-06.** With
     no `Deploy` section and no GitHub deployment, the deploy watch waited 10
     minutes after the merge before it printed `no-deploy`. The issue-141 run
     waited that long on a repo whose only workflow is `pr-review.yml`. No
     run of a deploy workflow could ever appear, so the wait only delayed the
     close (issue 144).

     `pr-watch.sh` in the modes `deploy` and `deploy-once` now reads the
     repo's workflows with `gh api --paginate` when it finds no deployment
     and no deploy run. A workflow counts when its state is `active` and its
     name or path holds `deploy` or `release`, in any case. With none, the
     script prints `no-deploy` once 2 minutes have passed since the merge. With one,
     the 10-minute wait stays. A failed read keeps the wait, because a false
     `no-deploy` is a false ship word. A good read holds for the life of the
     process, like the deployment count. A run still matches by its name only,
     in the default case and in the `workflow:` case, because a run matched by
     path would let `release-drafter.yml` named `CI` make a false `deployed`,
     the ship word. Only the workflows read tests the name or the path: there
     a match only keeps the wait.

     `Deploy: none` and `manual` are unchanged. With a default `Deploy`, the
     window arms the `Monitor` at the merge, and the watch's `no-deploy` line
     is the ship word.

     `skills/delivered-window/scripts/test-pr-watch-deploy.sh` ran the script
     against a seeded record with a stub `gh` first in `PATH`. It checks a
     repo with only `pr-review.yml`, a `Deploy` workflow and a `release.yml`
     workflow with no run at 1 and 11 minutes, a failed workflows read, a
     deployment that exists, a successful production deployment, a disabled
     `Deploy` workflow, and a `deploy.yml` run named `CI`. Three of the
     eleven checks failed before the change. `test-queue-watch.sh` still
     passes.

     Patch round 1 (PR comments on the PR). A merged PR that changes a file
     under `.github/workflows/` can add the repo's first deploy workflow, and
     a run of it may come after the first poll. So the script reads the files
     of the merged PR with `gh api --paginate repos/<owner>/<repo>/pulls/<n>/files
     --jq '.[].filename'` before it prints the immediate `no-deploy`, and
     keeps the 10-minute wait when one is under `.github/workflows/`.
     `gh pr view --json files` may give only the first 100 files, and a
     workflow file after them would be missed. A failed files read counts as
     changed for that poll only. A good read is kept, like the workflows read,
     so the next poll reads again after a failure. A repo that deploys through an integration, such as
     Vercel, has GitHub deployments from earlier merges, so only its first
     deploy ever is at risk, and `Deploy: environment: <name>` covers it. A
     workflow named `CD` at `cd.yml` is missed, as it was before this change.
     The resume note in "The deploy watch" was wrong when the workflows
     read fails: the first poll then prints `no-deploy` after the wait. The
     tests now check the text of each `no-deploy` line, a run of
     `release-drafter.yml` named `CI`, a PR that changes a workflow file, a
     failed files read, and, in one `deploy` process with a stub `sleep`, a
     workflows read that fails once and then succeeds. The check "a
     `deploy.yml` run named `CI` with success prints `deployed`" now expects no
     `deployed`.

     Patch round 2. The code kept a failed files read as `1` for the life of
     the process, so it was never read again, and `pr-watch.md` said it was.
     The script now keeps the files read only when it succeeds, and uses `1`
     for that poll on a failure. A new check runs one `deploy` process whose
     first files read fails: `no-deploy` prints on the next poll. The script
     reads the files with `gh api --paginate`, which pages. The README line on
     closing at the merge now states the workflow-file exception.

     Patch round 3 (the principal's own code review). A workflow with a
     `run-name` that holds `deploy` has a run that the name test misses, and
     the API gives no `run-name`. A `CD` workflow or an integration's first
     deployment can also show seconds after the merge. So the fast `no-deploy`
     now prints only once 2 minutes have passed since `mergedAt`, and prints
     nothing before (the principal's choice, 2026-11-10). A deploy run or a
     deployment that shows in those 2 minutes wins. The window no longer runs a
     one-shot check before it arms the watch, because the grace made it a
     no-op at the merge. The watch prints `no-deploy` at the 2-minute mark,
     and that line is the ship word. A repo
     with `Deploy: none` still closes at the merge. A repo with a deploy
     workflow keeps the 10-minute wait. The script now counts only the files
     the merged PR added or renamed (`status` `added` or `renamed`) as
     workflow files: an edit of `pr-review.yml` no longer keeps the wait. The
     tests now stub a
     `jq` failure as a `gh` failure and assert the exact output of every
     check; the 1-minute fast case prints nothing, and the 3-minute case
     prints `no-deploy`.

     No crew run has used this change.

138. **The review queue, the review board and child mode are removed —
     2026-11-11.** The principal uses a team-built skill in place of
     `/crew:review-queue`. So this change removes `skills/review-queue/`, the
     review-board mod (`hooks/review-board.tsx`, its tests and its types
     file), the `Queue:` charter line, `/crew:review`'s child mode, and the
     `Pre-enqueue checks` and `Checkouts` standing-instructions sections,
     which only the queue read. The plugin version went to 0.1.105. Every
     other skill stays. A review run still reads the repo file from the PR's
     base branch, and GitHub's merge queue is not the review queue: the
     `queued` and `dequeued` watch lines stay.

     §15.128, §15.129, §15.132, §15.135 and §15.136 are history. The queue
     parts of §15.130 and §15.133 are history too. T84, T85, T86 and the
     queue part of T87 are closed by this change. `crew-stats.py` still skips
     a top-level `queue/` folder in the record root, so an old queue's files
     stay out of its record walk.

139. **The orchestrator record and its command line — 2026-11-16.** Issue
     151, part 1 of the `crew:orchestrator` build (issue 150). An orchestrator
     now has a durable record, `<record-root>/orchestrators/<name>/`, and one
     writer, `skills/orchestrator/scripts/crew-orch.py`.
     `skills/orchestrator/references/orchestrator-record.md` owns its fields.
     The record holds the items, the groups with their merge order and the
     owner of each shared file, one inbox for the principal (decisions,
     questions, ideas, notices, each with an id that is never reused), the
     plan with each change and its reason, and a copy of every message the
     orchestrator sent an implementer. `refresh` reads the PR, the checks,
     the review decision and the merge queue from GitHub, and `board` prints
     the agreed board as text.

     Four choices follow experiment 3 of issue 149. A question is one inbox
     entry, so one item can have many open questions (its board held one per
     row and lost two). A cancelled check run never counts as a failure. The
     merge value is derived on every write from stored fields, in one fixed
     order. An implementer's question is first an entry for the orchestrator,
     and `route` moves it to the principal with the same id.

     The plan usage figures are account-wide, so they are not in this record:
     the usage part (issue 153) owns `<record-root>/usage.json`. This record
     holds only `pace`, the mode, the slots and the limit of one orchestrator.
     The board reads the figures through that part's `crew-usage.py` when it
     exists, and shows no meter when it does not. The launcher (issue 152)
     prints the facts of each implementer, and the orchestrator writes them
     into `launch` with this command.

     A project lead whose goal carries `Orchestrator: <name>, item <id>`
     writes `run.orchestrator`, calls `stage` at each phase change, and
     writes each question with `ask` before it sends it.
     `skills/project-lead/SKILL.md`'s "Report to an orchestrator" owns that.
     A run with no such line is unchanged. `crew-stats.py` skips the
     top-level `orchestrators/` folder.

     Only the seeded test has run this. No orchestrator and no project lead
     has used it yet.

140. **The orchestrator launcher — 2026-11-16.** Issue 152 builds the
     launcher of `crew:orchestrator`: `skills/orchestrator/scripts/launcher.py`
     with the subcommands `start`, `groups`, `focus` and `stop`, its iTerm2
     helper `iterm2-tabs.py`, and the seeded test `test-launcher.sh`.
     `skills/orchestrator/references/launcher.md` owns the interface. The
     decisions, each with its reason:

     - `launcher.py` uses the standard library only, and the `iterm2`
       package runs in the helper through `uv run --with iterm2`. A missing
       package then stops only the tab group, not the launch.
     - The worktree starts at `origin/<default>` after `git fetch origin`,
       and the default branch comes from `git ls-remote --symref origin HEAD`.
       A local `main` or `origin/HEAD` can be stale, and an implementer
       that starts on old code builds on it.
     - The new branch `worktree-<name>` has no upstream. An upstream of the
       default branch lets a plain push go to the wrong branch.
     - The launcher checks for an existing worktree path or branch before
       the fetch, and stops. A second start of one name must not touch the
       first implementer's work.
     - A session name holds no `eval`. A worktree-isolated session refuses a
       shell command that holds it (issue 149, experiment 2).
     - The launcher never clones. It reads the principal's checkout from a
       `Checkouts` line, as the review queue did, because a clone failed on
       its first run (§15.130).
     - The iTerm2 tab runs the command through the user's shell, as issue
       149's `write text` did: the helper types it with `async_send_text`.
       The tab opens unselected, so the orchestrator tab keeps the focus.
     - `focus` and `stop` on iTerm2 use `osascript` and the unique-id scan of
       issue 149. They then need no Python API and no `uv`.
     - When the helper fails, `osascript` opens the tab with no group, and
       the launcher says why on one line. An implementer with no group still
       works, and a failed launch does not.
     - When the helper opened the tab and only the group step failed, it
       reports the tab with no group. The fallback then opens no second tab.
     - The helper prints a line when the tab opens and a line when the
       command is typed, at once. A failure after the typed line reports the
       tab, and no fallback runs. A failure before it closes the tab, then
       the fallback runs. A timeout cannot hide the lines, so the launcher
       knows which tab is open. A second tab starts a second `claude` in the
       same worktree.
     - The helper reads the app again after it changes a group. A `Window`
       object does not show a group made after it was read.
     - The new `claude` always gets `--model`, `opus` by default, and one
       `--settings` with `"remoteControlAtStartup": false` unless the given
       settings set that key. The machine's default model and the user's
       Remote Control setting must not decide for an implementer (issue 150
       rules 15 and 16). Another part passes its own settings through
       `--settings`.
     - `stop` keeps the worktree and the branch. Issue 156 owns their
       removal.
     - Every exit code is fixed, and the first failed check decides it: usage
       2, terminal 4, checkout 3, git 5, terminal step 6. Each failure is one
       line on stderr, so the orchestrator reads it whole.

     This entry adds the `Checkouts` standing-instructions section again,
     which §15.138 removed with the review queue. The launcher now reads it
     from the machine file. `CREW_CONFIG` replaces that file for a test or a
     probe.

     The seeded test passes. One live probe ran on iTerm2 3.7.7 and on
     tmux, with a stub in place of `claude`. It started two tabs into one
     new group, focused them, stopped them and kept the worktrees. Later,
     the Remote Control default held on real sessions (§15.145). No crew run
     has used the launcher.

141. **The plan usage figures and the slow-down of the orchestrator —
     2026-11-16.**
     Issue 153, part 3 of issue 150. A probe on Claude Code 2.1.325 settled
     the source. The JSON on a status line command's stdin holds
     `rate_limits.five_hour` and `rate_limits.seven_day`, each with
     `used_percentage` and `resets_at`. The figures are account-wide. A
     session's figures change only on its own API responses, and a start
     fetches them in about 5 seconds with no prompt. An idle session kept
     10% while one prompt in it read 14%, and a mod's `$.session.usage()`
     read 1% for the same window. So no one session has current figures
     while it is idle.

     The answer is one shared file, `<record-root>/usage.json`, written only
     by `skills/orchestrator/scripts/crew-usage.py`. Each launched
     implementer feeds it through a status line wrapper, passed with the
     launcher's `--settings`, which then shows the user's own status line.
     The merge keeps the later window, and in one window the higher
     percent, so a stale sample never lowers the figure. When the newest
     sample is older than 5 minutes, a fresh reading starts `claude
     --restricted --strict-mcp-config` with no prompt and no model turn.
     That form reads no settings file and loads no user plugin. It must
     start in a directory that `claude` already trusts, or the trust
     dialog stops the status line.

     The levels are `normal`, `slowed` at the limit minus 15 or on a
     forecast that reaches the limit before the reset, and `stopped` at the
     limit, default 95. The 15-point margin covers 5 minutes at the 2
     points a minute that experiment 1 of issue 149 measured. `watch`
     prints a line only on a change, so a quiet window costs no turn. A
     project lead with a `Usage limit:` charter line checks before each
     dispatch and push, stops itself at `stopped`, and resumes when
     `wait` exits after the reset. The orchestrator record of issue 151
     holds the mode, the slots and the limit in `pace`. The figures are not
     copied there.

     Two reviews of the PR found that an idle session that repeats its
     figure kept the file looking fresh, so the fresh reading never ran.
     Now only a changed figure or a fresh reading moves `updated_at`. A slow
     start no longer marks a plan account as having no limits while the file
     holds an open window. A project lead keeps `watch --until stopped`
     running while its ICs work, so it stops at the limit with no
     orchestrator.

     The build itself ran into the limit. With one implementer at work, the
     window went from 61% to 82% in 19 minutes, because review rounds, CI
     review runs and ICs burn outside the slot count. So a slot is not a
     brake; the level is. A wrong clock in one report also misled the
     orchestrator, so every `check` and `watch` line carries the sample
     time, and a reading sent to another session must carry it.

     A seeded test runs 101 checks with a stub `claude`. The wrapper and the
     fresh reading ran live once each, and a feed of fresh readings gave the
     orchestrator of this build its figures. No orchestrator run has used
     the commands yet.

142. **The skill `crew:orchestrator` — 2026-11-16.**
     Issue 154, part 4 of issue 150. `skills/orchestrator/SKILL.md` makes a
     session the orchestrator of many project-lead sessions, by the sixteen
     rules of issue 150. It says when the orchestrator does what, and points
     at `orchestrator-record.md`, `launcher.md` and `usage.md` for every
     command, field and value. `autonomy-contract.md` stays the owner of who
     a principal is.

     The issue left these choices open. The skill decides each, with its
     reason:

     - The record name is the orchestrator's own session name. The same
       name then serves `SendMessage`, `launcher.py start --principal` and
       the `Orchestrator:` line, so a project lead needs one name only.
     - The one ask for actions that no allow rule covers does not hold a
       launch. Only those actions wait for the answer, and the goal message
       names them. Rule 2 forbids an approval step, and the rest of the work
       needs no answer.
     - The one `Checkouts` question holds only the items of that repo.
     - The orchestrator sends the goal when `ListAgents` shows the new
       session. A session that does not show can wait on the trust dialog,
       and that is a notice for the principal.
     - A slot counts an implementer from its start to its merge, or to
       `closed` for an item with no merge. After the merge it only watches
       the deploy, which burns little.
     - The principal's word or an `Implementer model` section of the
       machine file changes an implementer's model. The principal decided
       this from rule 15. The orchestrator passes the model as
       `launcher.py start --model`.
     - The merge checks are fixed fields and commands. The record's merge
       value `can merge` covers the checks, the conflict, the wait, the
       draft and a required approval, so the skill reads that value and
       copies none of its conditions. The implementer replies in each review
       thread and resolves it, so a thread finding has one check: the
       `isResolved` field of `reviewThreads`. A finding outside a thread has
       a fix or a reply when the implementer's ready line names it. The project lead sends
       that line, with the head sha, each time its skeptical review stops
       with `accepted`, also after a round with no finding, and at the end
       of every round on PR comments or CI. The line counts only when its
       sha equals the PR's `headRefOid`, and the merge command passes that
       sha as `--match-head-commit`, so a moved head refuses the merge. In a
       repo that requires no approval, shown by an empty `reviewDecision`,
       that line is the approval (rule 7). A line that reports
       the head as unreviewed approves nothing: the orchestrator puts a
       notice in the inbox. A stage or the age of a comment cannot show
       which head the review accepted. After a compaction, or for a finding
       the line does not name, the orchestrator asks for the line again.
     - The default merge method is rebase when the repo allows it, else the
       one method it allows. Rule 7 names no method, and this build's
       principal merges by rebase.
     - A `Merge` section comes from the repo file on the default branch and
       from the machine file. A `Concurrency` section comes from the machine
       file only, because concurrency is per orchestrator. The order of
       sources of `skills/project-lead/SKILL.md` decides between them. A
       `Merge` section replaces only the merge method and the ready line as
       the approval. The other checks, the group order and the overlap check
       stay, by rules 7 and 14. Its steps run when every check passes, or
       when the only failed condition is the approval (`needs review`).
       With no section, `needs review` is a notice for the principal. That
       file's table stays the one list of sections. `Merge`, `Concurrency`
       and `Implementer model` are new rows in it, which the orchestrator
       reads and the project lead does not.
     - The overlap check is `gh pr diff <n> --name-only` per open PR of a
       group, and the intersection of each pair, before each merge decision.
     - A wait on GitHub with no implementer to report it, such as a human
       approval, is a background Bash command: a shell loop over existing
       commands that exits on the first change, with the largest timeout
       that the Bash tool allows. Its exit wakes the orchestrator. A quiet
       wait costs one turn per timeout and no other. A `Monitor` watch ends
       after at most 30 minutes, and experiment 3 of issue 149 found that a
       restart that reports "no change" costs a turn.
     - With no board pane, the orchestrator prints the board in its
       transcript at each change of state, as this build's orchestrator did
       by hand.
     - At the close of an item the tab and the worktree stay. Issue 156 owns
       their removal.
     - The README shows the command. Its one "experimental" sentence says
       that the orchestrator has run only to build itself, the one status
       line that `.claude/rules/readme.md` allows.
     - The goal message always carries `PR: ready`, so the skeptical review
       ends on a PR that the merge checks can read.
     - After the principal says yes to an action that no allow rule covers,
       the orchestrator takes it itself where it can, or the principal adds
       the allow rule. The implementer takes the action only after its rule
       is present.
     - A GitHub issue closes through the PR's `Closes` line. The
       orchestrator closes a Linear ticket or a ticket file after the merge.
     - A session with no name, or with a name the record refuses, asks the
       principal for a name before `init`.

     The skill also states six message rules from the friction of this
     build: one settling message after a crossed message, a report only
     after the command succeeded, the clock read before any time, the
     relay of interfaces, separate commands in a worktree-isolated session,
     and no `claude` process from a dispatched agent.

     No crew run has used the skill, except the build of the skill itself.
     The board pane (issue 155) and resume with the close-out (issue 156)
     are not built.

143. **The board pane — 2026-11-16.** Issue 155 makes `crew-orch.py board
     --json` the one source of the orchestrator's board, and adds a mod,
     `hooks/orch-board.tsx`, that draws it in a pane. `/orch-board <name>`
     opens the pane. `orchestrator-record.md` "The board" owns the JSON
     shape. The decisions, each with its reason:

     - Each board value is made once, in `board_data`. The text view and
       the pane only draw it. Two copies of the merge value or the age would
       drift, and nothing would decide which copy wins.
     - The JSON has a `version`. A new field keeps it, and a removed or
       changed field raises it. The pane shows one line, and no board, for a
       version it does not know. The resume part (issue 156) is not built;
       it is to read the same object.
     - A single item's row now shows its own ticket. Before, only a group
       heading showed a ticket, so a single item's ticket was not on the
       board at all. A grouped row stays as it was.
     - The pane runs the board command every 5 seconds while it is open,
       and stops when it closes. It reads no record file, so it does not
       need the record path. It writes state only when the output changes.
     - The seen Needs-you ids live in `$.state`, so a reload of the mod
       does not toast an entry again. The first read after the pane opens
       toasts nothing.
     - `CREW_ORCH_NOW` pins the time that `board` reads, for a test. It
       changes no write. With it, the fixtures under `tests/fixtures/` stay
       the same from run to run. `test-crew-orch.sh` writes them fresh and
       compares, so a fixture cannot go stale.
     - The fixtures are TypeScript modules that wrap the raw output.
       `claude plugin test` loads only code files: an import of a `.json`
       or `.txt` file fails with "is not named like code".
     - `claude plugin test` and `claude plugin validate` run with
       `CLAUDE_CONFIG_DIR` set to a new empty directory. In issue 149,
       experiment 3, a `claude` that loaded the principal's plugins raised
       login prompts on the principal's screen.

     The mod API has three traps that cost a test round each. `$` can go
     only to a function declared at the top of the module, so per-load
     state such as the timer goes in an object that `register` makes and
     passes beside `$`. A `Text` takes no `key`, so a keyed line is a `Box`
     around a `Text`. A test that stubs `state.get` answers `{ value: {
     value, version } }`, with the atom's shape tag inside `value`.

     The mod's 29 tests and `test-crew-orch.sh` pass. No session has opened
     the pane yet.

144. **Python 3.9 for every script — 2026-11-16.** Issue 162. On macOS,
     `/usr/bin/python3` is 3.9.6. Four scripts failed there at import:
     `spend.py`, `crew-stats.py`, `crew-record.py` and the hook
     `pre-compact.py`. Each annotates `X | None` in a function signature,
     and Python 3.9 evaluates that annotation when it defines the function.
     Entry 51 found the fault in `spend.py` and `crew-stats.py`; since then
     `crew-record.py` and the hook took the same form.

     Each of the four now starts with `from __future__ import annotations`,
     so Python stores each annotation as text and never evaluates it. That
     is the smallest change, and it keeps the `X | None` form that the other
     scripts use. No script evaluates an annotation at run time.

     The README states the lowest version once, in "What a run needs".
     `launcher.md` also says 3.9 for `launcher.py`, and the two agree.

     Checked on `/usr/bin/python3` 3.9.6: every `.py` file imports with no
     error, except `iterm2-tabs.py`, whose `iterm2` package `uv` supplies at
     run time; it parses on 3.9. `crew-stats.py` reads the whole record root
     and exits 0. `crew-record.py init` and `run state` write a new record,
     and the hook exits 0 on an empty payload.

145. **The resume of an orchestrator, and the close-out — 2026-11-16.**
     Issue 156, part 6 of issue 150. `skills/orchestrator/references/
     resume-and-close.md` owns three procedures: the resume after a
     compaction, a reopened session or a restart of the machine; the close
     of an item; and the close of a run. `SKILL.md` points at it.
     `launcher.md` gains `resume`, `find` and `remove`, a tenth start field
     `session_id`, and `/exit` in `stop`. `orchestrator-record.md` gains
     `closed_at` and `close`, and `launch.session_id`.

     The issue left these choices open. Each is decided, with its reason:

     - A compaction reads the record and arms nothing again. A reopened or
       new session runs the whole resume. Background tasks and `Monitor`
       watches survive a compaction and end with the session (issue 149,
       experiment 1, F8), so only the second case loses them.
     - Each step of the resume and of the close reads the world again: the
       live sessions from `ListAgents`, the tabs from `launcher.py find`, the
       worktree from the disk. The record holds no per-item close state, and
       a step that stopped part way runs again from its start.
     - `start` passes `claude --session-id <uuid>`, so a resume opens the
       exact conversation with `claude --resume <id>`. An implementer
       started before this field gets the newest transcript of its worktree.
       A transcript directory name is the cwd with each character outside
       `[A-Za-z0-9]` changed to `-`.
     - `find` matches a tab by the `claude` process on its tty: the argv
       pair `--name <name>`, or a cwd equal to the worktree. It never reads
       a tab title, because Claude Code decorates the title, such as
       "✳ orch-record (claude)". A session that `cc-restore` resumed has no
       `--name` in its argv, and the cwd finds it. A restart of the machine
       gives each iTerm2 tab a new id, so the resume writes `launch.tab`
       again.
     - `resume` refuses a second copy of a session that `find` sees open
       (exit 8), so crew works beside `cc-restore` and does not depend on it.
     - The close order is: the implementer stops what it started, `stop`
       ends the session and closes the tab, `remove` removes the worktree,
       then the ticket. The implementer alone knows a
       container or a service outside the worktree. A live session holds its
       worktree, and `gh pr merge --delete-branch` fails on one (experiment
       1, F11). A stack that still ran in a removed worktree had to be
       killed by hand (experiment 3, F11).
     - `stop` types `/exit` before it closes the tab. A probe on Claude Code
       2.1.326, with no setting sources and a `SessionEnd` hook, showed that
       `/exit` ends a session with the reason `prompt_input_exit`.
       `cc-restore` forgets a session on that reason only, or on `logout`,
       so a closed implementer does not come back at the next iTerm2 launch.
     - `stop` sends Escape and Ctrl-U before `/exit`. Enter on an open
       permission dialog would approve it, and text in the input line would
       go to the model with `/exit`. Escape rejects a dialog or interrupts a
       turn, and Ctrl-U clears the line. The skeptical review of this change
       found the risk.
     - `remove` stops no process by default. It finds a process by its cwd,
       and on macOS nothing tells a stack that the implementer left from a
       person's GUI editor: both have no controlling terminal and the parent
       pid 1, and `ps` shows no environment of another process. So `remove`
       refuses with no change while any process is in the worktree, and
       lists each one. The orchestrator reads each command. Only for a
       process that the work started, such as a server or a watcher, does it
       run `remove --stop-processes`, which stops each process with no
       terminal and names each one. It signals a pid only when `ps` and
       `lsof`, read again right before the signal, show the same argv and
       cwd as the scan, because a pid can go to a new process. After the
       stop it scans the worktree again by cwd, whatever the argv: a process
       still there, one it could not signal, or one whose cwd it cannot read
       keeps the worktree, and `remove` exits 9 with no git step. A process with a terminal, and `remove`
       itself or a process above it, still refuse. Changed or untracked
       files refuse too, with no force flag. Ignored files do not.
     - `find` prints how it matched: `name` (the argv pair `--name
       <name>`), `id` (`--resume <id>` or `--session-id <id>` with the
       record's session id) or `cwd`. A session that `cc-restore` resumed
       matches by `id`. It runs without the launcher's model, settings and
       Remote Control default, so the resume stops it and resumes it with
       the launcher. A match by `cwd` alone is a person's or another tool's
       session in the worktree: it goes to the inbox and is never stopped.
     - `stop` takes `--name` and `--session-id`, and with them sends no key
       and closes nothing unless a `claude` on the handle's tty matches by
       name or id. A new tmux server numbers its panes from `%0` again, so
       after a restart of the machine an old `tmux:` handle can name another
       pane: a resumed implementer, a person's shell, or the orchestrator.
       Round 2 of the skeptical review found it.
     - `lsof` failure is an error, never an empty answer, so `remove` and
       `find` never see an empty worktree by mistake.
     - `remove --delete-branch` keeps a branch that holds a commit that no
       other ref holds: no other local branch, no remote-tracking branch and
       no tag. It lists those commits in `branch_only_commits`, and the
       worktree removal stands. The principal found that a forced `git
       branch -D` could lose an implementer's commit that it never pushed.
       After a rebase merge whose remote branch was deleted, the
       implementer's own commits are often on no other ref, so the branch
       stays and the orchestrator reports it in the inbox.
     - `--delete-branch` is passed only for a merged PR. A run close removes
       a clean worktree of an unmerged item and keeps its branch.
     - The principal removed the one ask for actions that no allow rule
       covers (§15.142). The orchestrator lists and checks no action at the
       start. When a permission check refuses an action, the refusal goes
       to the inbox as a notice with the action and the item, and the work
       that does not need it goes on. The only ask about an action is a gate
       that the principal named. The principal wants no authority question,
       and names a gate when it wants one (issue 150, rule 6).
     - `SKILL.md` tells the orchestrator to pass `--ticket-url` at `item add`
       and `group add`, with a blob URL for a ticket in a repo file, because
       the board's ticket link reads it (§15.143).
     - `crew-orch.py close` marks the record closed and changes nothing else.
       The record stays as the history of the run, and a resume of a closed
       record stops at once.

     The Remote Control default of the launcher (§15.140) held on real
     sessions. The principal checked the mobile app: the three implementers
     that the launcher started did not show in it, and three sessions that
     started with the principal's own settings did.

     Only the seeded tests have run the scripts. No orchestrator has resumed
     or closed an item with them yet. The tests do not prove how Claude Code's
     input box takes the keys: Escape, Ctrl-U, then `/exit` and Enter.

146. **The project lead skill back under 500 lines — 2026-11-16.** Issue
     163. `skills/project-lead/SKILL.md` had grown to 565 lines, over the
     500-line target of `writing-standard.md`'s "Size". The orchestrator
     build (issue 150) added a section and rows to the standing-instructions
     table. The skill loads into every project-lead run, so each line costs
     context in each run.

     Of the three ways the ticket named, the run moved parts into references.
     A sub-skill fails in two places: a teammate does not apply `skills:`
     (§15.20d, §15.89e), and the `Skill` tool is refused in headless
     `claude -p` (§12). The parts that grew are prose rules, not mechanics
     that a script can own.

     Two sections moved whole, with only their pointers changed. "Report to
     an orchestrator" is now `references/orchestrator-report.md`, read when
     the goal carries an `Orchestrator:` line. The five resume paragraphs of
     "Take the goal" are now `references/resume.md`, read on `--resume`.
     Neither applies to a plain new run, so neither loads there. Two second
     copies went: the default deploy signal, which
     `skills/delivered-window/references/pr-watch.md`'s "Arm the deploy
     watch" owns, and the section "A step the principal replaced", whose
     rule the "Where the rules live" row for `substitution.md`, "Have the
     spec reviewed" and `simple-path.md`'s "The skeptical review" each hold
     for their own step. Every pointer outside `docs/` now names the new
     file. Entry 139's pointer to "Report to an orchestrator" is history and
     stays as written.

     `resume.md` adds one route. A `--resume` argument carries no
     `Orchestrator:` line, and the moved section was in context on every
     resume before. So `resume.md` sends a resumed run whose
     `run.orchestrator` is set to `orchestrator-report.md`. Its skip
     sentence stayed in `SKILL.md`, so the rule has one copy.

     No rule changed. The file has 488 lines.

147. **One pass of the close of an item — 2026-11-17.** Issue 167. The first
     real close of an orchestrator item needed a second pass, and left a
     locked worktree and two branches behind. Three faults caused it:
     `stop` returned while the `claude` of the tab was still ending, so the
     first `remove` refused for that process; a worktree lock whose owner was
     dead stopped `git worktree remove`; and `--delete-branch` looked only at
     the branch that the worktree had checked out. The project lead had moved
     the worktree to its own branch, so the launcher's `worktree-<name>`
     branch stayed. `launcher.md` owns the new rules, and
     `resume-and-close.md` runs steps 2 and 3 as one pass. This entry
     changes part of §15.145.

     Each choice, with its reason:

     - After the close, `stop` waits up to 15 more seconds for each `claude`
       pid that was still on the tty, and sends no signal. A signal could
       cut short the session's own end, such as its `SessionEnd` hook. A pid
       with another argv is a new process, so it counts as gone. A session
       that still runs at the end gets one stderr line, and `stop` exits 0,
       because the tab is closed and the caller can do nothing more.
     - `remove` waits up to 15 seconds only when each process that refuses
       is a `claude` with no terminal. That is the session that `/exit` or
       the close is ending. Every other refusal comes at once, because a
       wait does not change a file, an editor or a shell.
     - A lock refuses unless its reason names exactly one pid and no process
       has that pid. The lock is read after the wait, because the ending
       session can be its owner. `remove` tests the pid again right before
       the unlock. A pid that runs, that another user owns, or that the
       system cannot test, refuses: `remove` cannot prove that owner dead.
       A new process with the owner's pid refuses too, for the same reason.
     - `--delete-branch` now has candidates: the checked-out branch,
       `worktree-<name>`, and each branch that a goal record of the worktree
       names. A goal record ties a branch to the worktree with no guess: its
       `run.repo` is the worktree. A review record is left out, because its
       branches are a colleague's. The default branch is never a candidate.
     - A goal record counts only when its `run.created_at` is at or after
       the time git made the worktree, the mtime of `commondir` in its git
       dir. `start` reuses a path once a close removed the worktree and its
       branch, and goal records are never deleted. So without the time, the
       close of a later item at the same path would take the branches of
       the earlier item. The skeptical review found this case. git writes
       `commondir` once, at `worktree add`, and nothing in the worktree
       changes it.
     - No local ref is a keeper. §15.145 counted every other local branch,
       so two candidates at the same commit proved each other, and both
       went. A local branch is no copy elsewhere, and two closes that run at
       the same time could each prove the other's branches. The keepers are
       the branches and tags that `git ls-remote origin` lists now, and the
       PR head. This proves more than §15.145, which also counted the
       remote-tracking refs and the local tags. A remote-tracking ref of a
       branch that origin deleted is no copy elsewhere, and the next prune
       or `fetch.prune` drops it, and gc then drops its commits. A local tag
       is no copy elsewhere either. The skeptical review found the stale
       ref. A failed `ls-remote` gives no keeper from origin, so each
       branch that only origin could prove stays. `rev-list` reads the
       keepers on stdin as `^<sha>` lines, because a repo with many tags
       could overflow the argument list. On git 2.54, `--not` does not
       apply to the revisions that `--stdin` reads.
     - `--pr <number>` adds the PR head as a keeper, because GitHub keeps
       `refs/pull/<n>/head` after the head branch is deleted. `remove` reads
       it with `ls-remote`, and fetches the commit when it is not local. A
       rebase merge gives the merged commits new shas, so without the PR
       head an implementer's own commits are often on no keeper.
     - A candidate that another worktree has checked out stays, with one
       stderr line, and the close names it in the same inbox notice as an
       unproven branch. The goal is that no branch of a merged item stays
       unheard of, and the likely case is a package worktree of a full-path
       run that was not removed.
     - A branch that was rebased and then changed stays unproven. A proof
       by patch id (`git cherry`) could match it, but the ticket accepts the
       kept branch, and the close reports it in one inbox notice per item.
     - The two branch fields of §15.145's output gave way to `branches`,
       one object per candidate, and `lock` is new.

     Only the seeded test has run the changes. No orchestrator has closed an
     item with them yet.

148. **The spec critic runs one round — 2026-11-23, T88.** The principal
     decided that the spec critic runs one round. §15.118 capped it at two
     rounds, and a round with a `blocking` finding sent the spec to a spec
     writer and to a new critic round. The records of 81 reviewed specs
     show what that second round bought:

     - 51 specs went to a second round, and 4 of those to a third.
     - A round 1 report holds 9.1 findings on average, and 1.4 of them are
       `blocking`. 28 of the 35 round 1 reports with a count line hold a
       `blocking` finding.
     - A round 2 report holds 5.1 findings on average, and 0.1 of them are
       `blocking`. 3 of the 21 round 2 reports with a count line hold a
       `blocking` finding.

     So the second round finds a blocker in about 1 report of 7. It costs a
     spec writer dispatch, a critic dispatch at Opus high effort, and the
     project lead's handling of about 5 more findings.

     The new rule: after the one critic report, the project lead adjudicates
     and labels each finding as before, and applies every finding it
     accepts to `spec.md` itself, `blocking` ones included. It logs each
     declined finding in `decisions.md` with its reason, and goes on to the
     sweep. No spec writer round and no second critic round follows, and
     the project lead asks the principal nothing about whether to go on.
     The `unsure` label still sends one question.

     A report counts, and a reserved number does not. A critic that leaves
     no report file and no report in its final message produced no round,
     and the project lead dispatches it again at the next reserved number.
     A run adjudicates exactly one spec critic report. A resume
     re-dispatches no critic that left a report, and adjudicates that report
     when `decisions.md` holds no adjudication of it. A `spec-critic-r2.md`
     or `-r3.md` in an older record is valid history, and `crew-stats.py`
     still counts it. The two verdict strings stay, because `crew-stats.py`
     and old records read them.

     This entry replaces §15.118's two-round cap. The rest of §15.118 holds:
     only a finding under check 1, 2 or 3 may be `blocking`, and a wording
     fix is the project lead's own edit.

     Files changed: `skills/project-lead/SKILL.md` ("Have the spec reviewed"
     and its label table), `skills/project-lead/references/record-format.md`,
     `resume.md` and `substitution.md`, `agents/spec-critic.md`, a comment in
     `skills/project-lead/scripts/crew-stats.py`, and `CLAUDE.md`. The split
     critic, `agents/split-critic.md` and `full-path.md` are unchanged.

     Open question: the split critic. The same records give these figures
     for it. 17 of 33 splits ended at round 1, 12 at round 2 and 4 at round
     3. 16 of 33 round 1 reports have the verdict `re-split needed`,
     against 3 of 16 at round 2 and 1 of 4 at round 3. Of the reports with a
     count line, 6 of 8 at round 1 hold a `blocking` finding (12 blocking
     findings), against 1 of 6 at round 2 (1 blocking finding).

     The recommendation: the shape matches the spec critic's, so the split
     critic can take the same one-round rule, in its own change, after the
     sample grows past 6 counted round 2 reports or the principal accepts
     the small sample.

     The run that built this change applied the rule to its own spec once:
     the one report held 2 `blocking` findings and 8 others, and the project
     lead applied all 10 to `spec.md` with no second round. No other run has
     used the one-round rule.

     §15.150 closes this open question.

149. **The plan review — 2026-11-23.** Issue 170. Before this entry, nobody
     read the design of a run before its code existed. The IC wrote its plan
     and started at once. The spec critic checks the form of the spec, and
     the split critic checks that packages can be dispatched. A design
     problem showed only in the skeptical review of the finished diff, where
     it costs the most. 73 of the principal's 89 run records had more than
     one package. In an experiment on 28 pull requests, a skeptical staff
     engineer prompt on `gpt-6.2-sol` at medium effort found 8 known
     problems that six specialist reviewers missed, 7 of them blocking. Its
     precision was 0.65, against 0.41 to 0.43 for the others. None of its
     84 findings named a principle with no concrete cost.
     `plan-review.md` owns the step, `plan-reviewer.md` is the reviewer's
     prompt, and `ic-contract.md` owns the IC's side.

     Each choice, with its reason:

     - Every simple-path and full-path run gets the review, whatever the
       size of the work. A single-package IC otherwise gets no feedback until
       the end. The light path gets none, although its IC writes a plan: a
       light item has no design to review. A fix round and a package that
       the delivered window adds get none either. They are small patches to
       code that exists, with no new design.
     - The reviewer reads all the plans of the run together, with the
       charter, the spec and the split, and not a summary by the project
       lead. Two of the review's questions compare plans: the two sides of
       one interface, and a dependency that no plan provides. So on the full
       path each IC writes the plan of every package of its territory, then
       stops. A later package's plan is written before its base exists, so
       it may leave exact lines to the start. The IC records a change to a
       plan under `## Changed at start`, and in `Plan changes` in its report.
     - One review and no second round. A blocking finding makes the IC revise
       its plan before code, and nothing reviews the revision. The verify
       step and the skeptical review still read the code. Since §15.151,
       the project lead's verify step reads the code, the goal check reads
       it against the goal only, and the repo's own review (CI, a bot or a
       person) reads it for defects.
     - The reviewer is the Codex CLI in a read-only sandbox, and not a Claude
       agent. That is the model and effort of the experiment. The step never
       blocks a run: an absent CLI, a failed `codex login status`, a quota
       error, a failed run or a run not done after 600 seconds is a skip with
       a reason, a `decisions.md` entry and a hand-over line.
     - The brief line `Plan stop: on` carries the stop. An absent line means
       no stop, so a fix round, a respawn and a delivered-window package
       need no change. The step is on by default. Only `Plan review: off`,
       from any standing-instruction source, turns it off.

     This run ran the step on itself, once. The first package wrote the step
     and took no stop. Then the two later packages planned under `Plan stop:
     on`. The review read 2 plans, one of 185 lines (10.9 KB) and one of 45
     lines (5.0 KB), in an instructions file of 739 lines (65.6 KB), with a
     30.2 KB spec as the largest part. It took 94 seconds and 118,961 tokens.
     It made 16 read-only shell reads of the code around the plans, most of
     them long line ranges of the path references and about 600 lines of
     `crew-stats.py`. Each turn sends the context again, so the tokens grow
     with the code read. That is twice the tokens of a diff review in the
     experiment. It returned 6 findings, 5 of them proposed as blocking, and
     the project lead accepted all 6, 4 as blocking. A planned resume rule
     would have sent records with no `run.plan_review` into planning
     recovery. The contract forbade an IC to write its later packages'
     plans. A dispatch site would wait for a stop that `Plan review: off`
     never sends. A crash between two writes would have lost the outcome.
     The run of the step also found a defect in the step itself: Codex
     echoes the whole prompt to stderr, so the token read must take the last
     line that is exactly `tokens used`.

     The 600-second limit stays. This run used about a sixth of it, and a
     run with five or six plans can plausibly take three to five minutes. A
     timeout stays a skip that the hand-over names, because a longer wait
     holds every IC idle.

150. **The split critic runs one round — 2026-11-23, T89.** The principal
     decided that the split critic runs one round, as §15.148 did for the
     spec critic. "Have the split reviewed" in `full-path.md` allowed up to
     three re-splits, and a round with a `blocking` finding sent the split
     back for a fix and a new critic round. The records give these figures:

     - 17 of 33 splits ended at round 1, 12 at round 2 and 4 at round 3.
     - `re-split needed` is the verdict of 16 of 33 reports at round 1,
       3 of 16 at round 2 and 1 of 4 at round 3.
     - Of the reports with a count line, 6 of 8 at round 1 hold a `blocking`
       finding (12 blocking findings), against 1 of 6 at round 2 (1 blocking
       finding).

     So a second round finds a blocker in 1 report of 6, from a sample of 6.
     The user accepted the small sample that §15.148 named.

     The new rule: after the one critic report, the project lead adjudicates
     and labels each finding as before, applies every finding it accepts to
     `split.md` itself, `blocking` ones included, and writes one
     `decisions.md` entry, `Split critic <deliverable-id> r<n>:
     adjudication`, with each label and the reason for each decline. The
     split then goes to dispatch. No second critic round, no cap of three
     re-splits and no question to the principal about whether to go on
     follows. The `unsure` label still sends one question.

     A re-plan (§10) is a new split and gets its own one round, at the next
     `<n>`. A critic that leaves no report produced no round, and the project
     lead dispatches it at the next reserved number. A resume adjudicates a
     report on disk for the current split when `decisions.md` holds no
     adjudication of it, and dispatches no critic. A `-r2` or `-r3` report in
     an older record is valid history, and `crew-stats.py` still counts it.
     The two verdict strings, `dispatchable` and `re-split needed`, stay,
     because `crew-stats.py` and old records read them.

     Files changed: `skills/project-lead/references/full-path.md` ("Have the
     split reviewed"), `SKILL.md` (the `blocking` row of the label table),
     `references/record-format.md`, `agents/split-critic.md`, a comment in
     `skills/project-lead/scripts/crew-stats.py`, and `CLAUDE.md`. The spec
     critic, the skeptical review and the split's four invariants are
     unchanged.

     No run has exercised the one-round rule for the split critic.

151. **The end-of-run review becomes one goal check — 2026-11-23, T90,
     version 0.1.118.** The principal narrowed the review of the finished
     diff on every goal run. In the principal's words, it "shouldn't depend
     on whether it's in a repo using pr-review. Nearly every repo has its own
     method of doing a review, and I'm finding this part of crew hasn't been
     very necessary."

     The principal's records hold 53 runs with a skeptical review report,
     and 140 reports:

     - 34 of the 53 runs went to round 3, the cap.
     - A round took about 4 minutes for the review alone, and 8 at the 90th
       percentile, plus the patch round between two rounds.
     - Of 43 blocking findings in all rounds, 35 are code defects that a
       reviewer finds from the diff, 7 are goal misses and 1 is docs. A goal
       miss is a change that does not do what the charter asked, or that
       breaks a stated constraint.
     - 7 of the 53 runs had a blocking goal miss, and 6 of them in round 1.

     The goal misses took three shapes. A ticket asked for a measurement,
     and the change added the script and never ran it. A session was to roll
     forward for 90 days, and no caller reached the code that extends it.
     Readers were to get no edit-bar module, and their bundle held it.

     The decisions:

     a. **D1, the name.** On a goal run the step is the **goal check**, and
        `goal-check.md` owns it. A review run's review keeps the name
        skeptical review. The record's names do not change: a goal check
        writes `reviews/skeptical-r<n>.md` and its companions, and
        `rounds[].source.kind` stays `skeptical`, so old and new records read
        the same way. A goal check's report carries the line `Check: goal`
        after its `Reviewed:` line and after any `Source:` line. The verdict
        strings stay `accepted` and `patch round needed`.
     b. **D1b, the labels.** The goal check asks one question: does the
        finished change do what the charter asked, with every constraint
        that the principal stated? It reads the diff against `charter.md`
        and the repo, never against `spec.md`, and looks for the three
        shapes above. Only a goal miss can be `blocking`. A code defect that
        it sees in passing is a `suggestion` at most, in its report and in
        the project lead's label. The repo's own review owns code defects.
     c. **D2, no suite.** The goal check runs no suite and no gate. What is
        lost: a second suite run at the final head, in a separate process, by
        a reader other than the project lead. What still covers it: the
        project lead runs the suite on the branch head at "Integrate", each
        package is verified with its criterion, and CI runs on the PR. The
        baseline stays: the project lead still writes `reviews/baseline.md`
        for the delivered window's ICs and its adjudication, and the goal
        check does not read it.
     d. **D3, the runner.** The goal check runs `claude -p --model sonnet
        --effort high` under `timeout 900`, 15 minutes. It reads less than a
        skeptical round did: no suite, and one question. A review run keeps
        `--model opus --effort high` under `timeout 2700`.
     e. **D4, Mark the PR ready.** On a goal run the PR leaves draft when the
        deliverable has a `pr_url`, the charter has no `PR: draft` line,
        `review_pending` is `null` (the one goal check is adjudicated), no
        package is `pending` or `in-flight` (a goal-miss patch has
        integrated), and every `run.rounds` entry has a `replied_at`.
     f. **D4b, the orchestrator.** The ready line and the stage `pr` go when
        "Mark the PR ready" runs: after a goal-miss patch is pushed, not at
        the goal check's report. With `PR: draft`, they go when the same
        conditions hold.
     g. **D5, one round.** A goal run runs one goal check, on the head
        handed over. No later round runs on any head move: not after a
        goal-miss patch, a push for a PR comment, a CI finding, a change
        request or a rebase. After the check, an arming arms nothing, and
        `crew-record.py` lists the head in `run.unreviewed_heads` with the
        reason `goal-check-done`. No message to the principal names such a
        head, and the orchestrator's merge rule does not read it as
        unreviewed. A blocking goal miss becomes one patch package, and no
        second goal check follows it. A failed round is retried as the same
        round. The principal can still ask for one more check in words, which
        runs `arm-review --past-cap`. The three-round cap, the accepted-verdict
        stop, the later-round block and the resume of the reviewer go for a
        goal run. `REVIEW_ROUND_CAP = 3` became `GOAL_CHECK_ROUNDS = 1`.
        `--no-review accepted-round` still works, for old records.

     **What `/crew:review` keeps.** A review run's review is unchanged: the
     skeptical review on every new head, with no cap, at Opus high effort
     under a 45-minute cap, with the later-round block, the resume of the
     reviewer, the gate on round 1 and the no-wait later rounds. The shared
     machinery stays in `skeptical-review.md`: the arming, `review_pending`,
     the launch, the resume list, the ledger and the verdict pair.
     `review-runner.md` holds both commands, both instruction blocks, and the
     resume of the reviewer for a review run. `skills/review` changed only in
     pointers and names.

     **Substitution.** The `Reviewers` words "goal check" and "skeptical
     review" both name the goal check on a goal run. A new goal run writes
     the step `goal-check` to `run.substitutions_requested` and
     `run.steps_substituted`, and `skeptical-review` stays valid in old
     records and on a review run. A replacement gets the goal-check block and
     runs one round, with no `codex exec resume` line.

     **`crew-stats.py`** prints a "Goal checks" table: the checks run (the
     reports with `Check: goal`), the checks with a goal miss, the
     blocking findings in those reports (the sum of their `Blocking count:`
     lines, the reviewer's count, because no ledger format records the
     project lead's labels for a script) and the checks accepted. It reads the verdict from the reply file's `Verdict after
     labels:` line first. Older skeptical reports keep their counting.
     `goal-check` joins the substitutable steps.

     Files changed: `skills/project-lead/references/goal-check.md` (new),
     `skeptical-review.md`, `review-runner.md`, `substitution.md`,
     `record-format.md`, `simple-path.md`, `full-path.md`, `resume.md`,
     `review-output.md`, `band-rubric.md`, `autonomy-contract.md` and
     `orchestrator-report.md`; `skills/project-lead/SKILL.md`;
     `crew-record.py` and `crew-stats.py`; `skills/delivered-window/SKILL.md`;
     pointers in `skills/review/SKILL.md` and `later-round.md`;
     `skills/orchestrator/SKILL.md` and `usage.md`; `README.md`; `CLAUDE.md`.

     `crew-record.py`'s seeded checks and `crew-stats.py` over the record
     root ran. No run has used the goal check yet.

152. **A rename of the orchestrator session keeps its implementers
     reachable — 2026-11-23, version 0.1.119.** The orchestrator's session
     name did two jobs. It named the orchestrator record, with `--orch`, the
     `Orchestrator:` line and the board. It was also the `SendMessage`
     address: the launcher's wait prompt, the goal envelope's `from-name` and
     each project lead's `run.principal`. After `/rename`, the old name left
     `ListAgents`, every implementer send failed, and nothing told an
     implementer the new name. The orchestrator's SKILL and its resume also
     said that the record name is the session name.

     **The options the person weighed.** A: a fixed record name and a stored
     address that the orchestrator reads before each send. B: tell each
     implementer the new name on a rename. C: send to a fixed handle, the
     `ListAgents` ref or a session id. D: name the session before `init` and
     never rename it. The person chose B as the simplest.

     **The choice.** The record name is fixed at `init`. The address is the
     current session name, read from the first line of `ListAgents` at each
     launch. On a rename, the person tells the orchestrator, and it sends each
     live implementer a message with the `Orchestrator: <record name>, item
     <id>` line and the new name. A project lead whose `run.orchestrator`
     matches that line takes the envelope `from-name` into `run.principal`.
     The wait prompt tells a session that has no goal yet that the name can
     change. A rename message goes only to an implementer that already got its
     goal, so a resume still finds an item with no goal. The resume rejoin
     message carries the same line, so an implementer that missed a rename
     catches up. `orchestrator-report.md` owns the project lead's rule,
     and the orchestrator's `SKILL.md` owns the procedure.

     **The facts found.** No hook event and no mod event fires on a rename.
     The `UserPromptSubmit` and `SessionStart` hook input carry
     `session_title` when a custom name is set. The status line input carries
     `session_name`. The docs do not say whether `/compact` keeps the session
     id. These facts leave a detection of a rename possible later. The person
     ruled it out for now.

     Files changed: `skills/orchestrator/SKILL.md`, `resume-and-close.md`,
     `launcher.md` and `launcher.py` (the wait prompt) with its test;
     `orchestrator-report.md`, `autonomy-contract.md`, `record-format.md` and
     `skills/project-lead/SKILL.md`; `README.md`; `CLAUDE.md`. No run has
     exercised the procedure.

153. **Herdr is a third terminal of the launcher — 2026-11-23, version
     0.1.120.** Herdr is a macOS terminal app. Two programs control it:
     `herdr-app` for the window (spaces, tabs, focus) and `hc` for the terminals
     (keys, text, labels). The launcher maps a group to a Herdr space and an
     implementer to one tab in it.

     - **Probe.** One live probe ran on a space that the probe made, and closed
       it after. `do space.new` and `do tab.new` with `--focus false` printed
       `{"space","tab","terminal"}` and left the person's view as it was. The
       terminal runs its argv inside the login shell, so killing the program
       left the terminal `live` with a shell. So `stop` closes the tab, with `do
       tab.close --confirmed true`. `tab.close` on a gone tab and `agent.focus`
       on an unknown terminal printed `{"error": ...}` and exited 1.
     - **Decisions.** `tab.new` has no environment argument, so the tab runs
       `["/bin/sh", "-c", <the command of the tmux path>]`. `find` reads the
       terminal's own pid with `hc get`, and the tty of that pid with `ps`, then
       matches `claude` as on the other terminals. `stop` sent `hc keys esc`,
       `hc keys ctrl+u` and `hc send /exit --force`. §15.155 replaced the
       `hc send` with `hc keys`.
       `--group` is a space name. With no `--group`, the tab goes into the space
       of `$HC_TERMINAL_ID`. `--group-color` has no equivalent and is ignored.
     - **Unexercised.** The keys and `/exit` to a live `claude`; `agent.focus`
       on a real tab, which would change the person's view; that focus does not
       raise the macOS window; that a new tab takes its environment from the
       Herdr core and not from the launcher; a Herdr terminal address after a
       restart of the core. Only the seeded test, with stub `herdr-app` and
       `hc`, ran the code.

154. **The board pane wraps its entries and draws its own window — 2026-11-23,
     version 0.1.122.** The person who runs an orchestrator could not read
     the full text of a `Needs you` entry, and the pane did not scroll past
     the top of a long board.

     - **Cause.** Every cell was `Text wrap="truncate"`, cut by `fit()`. The
       engine scrolls a pane body itself, but the autofocused `Row` input holds
       the focus ring, the engine keeps that element in view, and Up and Down
       walk the input. So the window stayed at the bottom of the tree.
     - **Decisions.** The mod wraps a `Needs you` text, its recommendation,
       the footer and a Plan row's notes itself, in terminal cells, and every
       `Text` truncates, so each element is one row. The mod draws its own
       window of at most `bodyRows` rows: a dim mark at each edge with lines
       beyond it, then the `Row` input, pinned. `u`, `d`, `t` and `b` with Enter
       in the `Row` input page the window, so scrolling needs only typing, in
       any terminal. A `ui.scroll` hook moves the same window on a wheel tick
       or a page key. The window's first line is in the module's memory of the
       load, not in `$.state`, so the atom `shape` stays `orch-board-1` and a
       reload starts at the top. A Codex plan review found that a page up must
       end where the page below starts, and that a short pane must keep a
       board line in view; both are tested.
     - **Unexercised.** Only `tests/orch-board.test.tsx` ran the change. The
       harness cannot raise `ui.scroll`, so the hook has no test, and no
       session has opened the pane in Herdr with the change.

155. **`stop` types `/exit` with `hc keys`, and answers the exit dialog —
     2026-11-23, version 0.1.123.** `launcher.py stop` closed the tab over a
     live session in two cases.

     - **Herdr: seen.** `stop` sent `/exit` with `hc send`. A transcript shows
       that the session got `<hc from="t13">/exit</hc>` as user text and
       answered it in prose. So `/exit` was a message to the model, not a
       command.
     - **Background tasks: inferred.** A transcript had no `/exit` record and
       two live tasks. The code of Claude Code 2.1.326, 2.1.330 and 2.1.331
       has a `requestExit` path: with a running background task, it shows a
       dialog and does not end the session. The title is `Background work is
       running`. The options are `Exit and stop tasks`, sometimes `Move to
       background and exit`, and `Stay`. The focus is on the first option,
       and that option ends the session with the reason `prompt_input_exit`.
       Nobody saw the dialog on a screen.
     - **Decisions.** On Herdr, `stop` presses each key with `hc keys`: `/`,
       `e`, `x`, `i`, `t`, then `enter`. It never runs `hc send`. On each
       terminal, while a `claude` process stays on the tty after `/exit`,
       `stop` reads the screen and presses Enter one time when the screen
       ends with the exit dialog. `stop` reads the screen first because a
       blind Enter could approve a permission dialog. A numbered option
       under the dialog stops the Enter for the same reason. A session can
       print the words of the dialog, so `stop` also reads the screen before
       the first key: a dialog that is there before `/exit` gets no Enter.
       Each line of the dialog must hold its label and no other word.
       `skills/orchestrator/references/launcher.md` owns the keys and the
       screen check.
     - **Unexercised.** Only `test-launcher.sh` ran the change, with stub
       `tmux`, `osascript` and `hc`. One probe ran `hc keys <t> / e x i t` on
       a Herdr terminal that ran `cat`: it exited 0 and the screen showed
       `/exit`. No Claude Code session got the keys. No live run has shown
       that a Herdr session runs the typed `/exit` as a command, the layout
       of the dialog on a screen, the screen read on any terminal, or Enter
       on the dialog. The other exit dialog of that
       code, for a session whose worktree Claude Code made, gets no answer.

156. **The launcher takes a Herdr terminal address with letters —
     2026-11-23, version 0.1.124.** `launcher.py` took a Herdr address only
     when it matched `t[0-9]+`.

     - **Seen.** On crew 0.1.122, `start --terminal herdr` got the terminal
       `t1j`. The tab opened and `claude` started in it, but `start` exited 6
       with no start output. `stop herdr:t1j` and `focus herdr:t1j` exited 7.
       `hc ls --json` on the same machine listed `t1`, `t1c`, `t1j`, `t1k`
       and `t1n` (issue 180).
     - **What Herdr says.** `hc --help` says an address is "like t7 or t1b",
       and `hc get --help` names `machine/t7` for a terminal on another
       machine. Neither help text, `hc --skill` nor `hc schema` gives a closer
       rule.
     - **Decision.** A Herdr address is the letter `t`, then one or more
       letters and digits. `start`, `resume`, `find`, `focus` and `stop` use
       the same pattern. The launcher opens tabs on this machine only, so it
       does not take a `machine/t7` address.
       `skills/orchestrator/references/launcher.md` owns the handle.
     - **Unexercised.** Only `test-launcher.sh` ran the change, with stub
       `herdr-app` and `hc` that give `t1j` and `t1B`. No live run has
       started, found, focused or stopped a terminal with such an address.

157. **The orchestrator runs a small item with a subagent — 2026-11-24,
     version 0.1.125.** An orchestrator gave every item an implementer
     session. It ran an item with a subagent only on the principal's word.

     - **Seen.** Item `stop-exit-keys` of the record `crew-orchestrator` ran
       under a subagent of the orchestrator, in its own worktree, on the
       principal's word (PR jerridan/crew#179). The record showed it only by
       `launch: {}`, its `doing` text and a plan change. A resume would have
       sent that item to "Launch an implementer". The principal asked the
       orchestrator to judge such items by itself, to save tokens and time.
       The example was a move of the tickets of a markdown file to a GitHub
       project.
     - **Decision.** `skills/orchestrator/references/subagent-items.md` holds
       a four-part test that the orchestrator applies at intake. The default
       is an implementer, and the principal's word wins in both directions.
       The test sends code and instruction changes to an implementer, because
       they need a red test or a review, and the light path exists for them.
       161 widens part 3 to an obvious one-line fix.
       The subagent runs on `sonnet`, not `haiku`, because a Haiku agent's
       Bash, Write and Edit fall back to a prompt (`band-rubric.md`).
     - **The marker is a field, not a stage.** The item field `subagent` is
       `null` or an object, and `crew-orch.py` refuses an item with both a
       `launch` and a `subagent`. So a resume and a close read each item one
       way. A stage would mix the kind of runner into the progress, and an
       empty `launch` already meant "not launched yet". The field also holds
       the subagent's newest ready line, because the subagent keeps no
       record and a restart loses its last message. `item <id> pr none`
       clears the PR of an item that goes to an implementer.
     - **The PR window.** No implementer reports GitHub events for a subagent
       item, so the orchestrator's GitHub wait also watches the counts of
       reviews and comments and the failed checks. `pr-watch.sh`'s PR poll
       does not fit: it reads the cursor that a project lead writes into a
       goal record. Its deploy mode needs only the PR URL and `run.deploy`,
       so the orchestrator gives it an input file and keeps the delivered
       window's ship word.
     - **Unexercised.** Only `test-crew-orch.sh` ran the new field and
       command, and `claude plugin test` ran the board fixtures. No
       orchestrator run has judged an item by the test or dispatched a
       subagent item under these rules.

158. **The PR watch and the PR replies run in one call each — 2026-11-24,
    version 0.1.126.** A project lead in the delivered window ran each
    command of two fixed sequences in its own model call, and each call read
    its whole context again.

    - **Seen.** The watch took a `gh` read, a cursor write, a draft read, a
      draft write and a `Monitor` call to arm. After a wake it took one
      cursor write, and a `held` write when a round was open. A round's
      replies took one reply file per item, a marker search, one post per
      item and a `round replied` write. The resolve of a finding took two more
      reads and a mutation. Each step was a separate call of the project
      lead, with the same checks and the same writes every time.
    - **Decision.** `skills/delivered-window/scripts/watch-step.py` has the
      subcommands `arm`, `cursor`, `deploy`, `ack` and `release`.
      `pr-reply.py` has `send` and `posted`. Both call `crew-record.py` for
      every write and `gh` for every read, and neither changes the poll
      `pr-watch.sh`. `arm` runs the poll in its own process, so the monitor
      prints the poll's lines. `cursor` is the first write alone, for the
      review run that writes it before its review. The prose gives the project
      lead the calls and keeps each rule about a value in the file that owned
      it. A reply carries its marker because the script adds it, and a marker
      counts as posted only from the login of the principal's own account.
    - **Calls.** The count is from the 51 project-lead sessions since
      2026-11-03 in the token study. A call is one model request. A watch
      call is one with `Monitor` of `pr-watch.sh`, `TaskStop`, `run set
      watch`, `run set deploy` or a `gh pr view` read of `isDraft`. A reply
      call is one with a `/replies` post, `gh pr comment`, a `reviewThreads`
      read or resolve, a marker search, or a write of a GitHub reply file. The
      calls are grouped by the wake that started them.
    - **Arming.** A hand-over, a resume, a message or a return from `blocked`
      armed the monitor 108 times, with 2.0 calls each. It now takes 1 call:
      `TaskStop`, `Monitor` and the login read go in one response. The re-arm
      on the expiry notice happened 195 times, with 1.0 call each, before and
      after. The script does not change that: each expiry still wakes the
      project lead.
    - **Cursor and deploy.** The cursor write after a wake happened 218
      times, with 1.1 calls each. It now takes 1 call, in the response that
      carries the report. The saving is the hand-composed JSON and its errors,
      not calls. The deploy watch took 2 calls, the `run.deploy` write and the
      `Monitor` call, and now takes 1.
    - **Replies.** A round of PR replies happened 59 times, with 1.4 calls
      each by this narrow count. The study's wider count is 4.3 calls per
      session. A round now takes 1 call: the write of the replies file and the
      send go in one response. The resolve of a thread took 3 `gh` calls after
      the reply, which were the marker search, the thread read and the
      mutation. It now takes none, because the send does it.
    - **Per session.** The watch goes from 12.6 calls to about 10.2, of which
      3.8 are expiry re-arms. Without the re-arms it goes from 8.8 to about
      6.4. The replies go from 1.6 calls to 1.2 by the narrow count.
    - **Unexercised.** Only `test-watch-step.sh` and `test-pr-reply.sh` ran
      the scripts, with a stub `gh`. No crew run has armed a monitor, acked a
      wake or sent a round with them.

159. **One script runs the set-up, the verification and the hand-over —
     2026-11-24, version 0.1.127.** A project lead spent many model calls on three fixed
     command sequences, and each call re-reads the whole context.

     - **Seen.** Over 51 project-lead sessions since 2026-11-03, counting the
       Bash calls of each sequence in the transcripts, a session took 3.3
       calls for the set-up (the launch checks and the branch), 12.1 for the
       verification of a package and 6.5 for the hand-over.
     - **Decision.** `skills/project-lead/scripts/crew-step.py` runs each
       sequence in one call and prints one line per step, then the evidence:
       `launch-check`, `branch`, `verify`, `hand-over` and `cleanup`.
       `crew-record.py` stays the only writer of `state.json`.
       `skills/project-lead/references/crew-step.md` owns the command line,
       the step lines and the exit codes. The path files say when to run each
       subcommand. The project lead keeps every judgment: the diff reading,
       the prose checklists, the PR body, the fix-round decision, the
       escalations and the closing report. `branch` and `hand-over` run again
       after a partial failure and finish the job. `verify --ic-branch` reads
       the IC's worktree for every check.
     - **Expected.** 2 calls for the set-up (`launch-check`, `branch`), 2 for
       the verification (`verify`, then the `decisions.md` write after the
       reading) and 2 for the hand-over (the body file, then `hand-over`). The
       figures come from the calls the new prose requires. No run has
       measured them.
     - **Exercised.** `test-crew-step.py` ran the script, with a seeded
       repo, a bare remote and stub `gh`, `spend.py` and `crew-orch.py`
       commands, and the run that built it used `verify` once, on its own
       script package: one call, every step `ok`, the red commit failing as
       it must. It used `hand-over` once: one call, every step `ok`. No
       other crew run has used it, and no run has used `launch-check`,
       `branch` or `cleanup`.
160. **The headless review and the plan review run as scripts —
     2026-11-24, version 0.1.128.** A project lead ran the headless review of
     `review-runner.md` in about 12 model calls and the plan review of
     `plan-review.md` in about 4. Each call was a mechanical step.

     - **Seen.** One round of the default runner took a startup check, a
       `uuidgen`, a session id write, an instructions file, a run script, the
       launch, the four checks, a `review_results` write and, on a failure, a
       fallback report. The plan review took its inputs, one `codex exec`,
       the parse of its result and the record writes.
     - **Decision.** `scripts/review-run.py` does the whole round in one
       background Bash call, and `scripts/plan-review.py` does the plan review
       in a `run` call and a `decide` call. The project lead still judges a
       `Cannot verify` line (`review-run.py ... record`), the `quota` reason of
       a plan review (`plan-review.py ... skip`), the labels, the adjudication
       and the start word. Each stop that needs the project lead has its own
       output prefix and exit status. Every record write goes through
       `crew-record.py` as a subprocess.
     - **One home for each block.** The reviewer blocks moved out of
       `review-runner.md` into `references/reviewer-blocks/`, one file each.
       The script reads them at run time. The review block carries the
       claim-only framing of a PR author's text, so
       `skills/review/SKILL.md` no longer states it. `review-run.py
       --replacement` builds the same files for a replacement runner, so the
       assembly has one copy.
     - **Saved attempts.** The script reads the files of a round before it
       launches. A saved `-result.json` runs through the four checks first, so
       a session that died after `claude` exited never pays for a second
       review.
     - **A rule kept as it was.** The base of a later round compares the
       merge base with `deliverable.base`, and a resumed round writes the
       previous head to `deliverable.base`. So a third round of a review run
       always reads the whole PR. `later-round.md` says the same, and this
       change does not alter it.
     - **Unexercised.** Only `test-review-run.py` and `test-plan-review.py`
       ran the scripts, with stub `claude`, `codex`, `timeout` and `uuidgen`.
       No crew run has used them.

161. **An obvious one-line fix is a subagent item — 2026-11-24.** Part 3 of
    the test in `subagent-items.md` kept every change to code, a test, a
    config or an instruction file with an implementer.

    - **Seen.** The goal check of PR 182 raised this as its finding F1 (§15.157).
      The project lead declined it as deliberate and quality-first. The
      principal then said that obvious one-liners also count as subagent
      items. PR 186, a fix to `crew-usage.py` with a seeded test, already ran
      this way.
    - **Decision.** Part 3 now passes an obvious one-line fix of any kind. The
      file defines "obvious": the ticket names the wrong line, the fix has one
      reading, and the diff is the one line and at most its test. A fix with
      two readings, and a change to a rule that other files copy, still go to
      an implementer. The subagent adds a test that fails first when the repo
      tests the code, runs the repo's check, and checks an instruction line
      for a second copy. The orchestrator reads the diff for the one line
      before the merge. The default and the principal's word are unchanged.
    - **Unexercised.** No orchestrator run has judged an item by the new
      part 3.

162. **A fresh reading lowers the stored figure after a partial reset — 2026-11-24,
    `crew-usage.py`.** On 2026-11-24 the account got a partial reset of both
    windows. The shared file kept the seven-day figure at 99%, and a fresh
    reading into an empty record root gave 69% with the same `resets_at`. The
    five-hour figure recovered only because its reset also began a new window.
    - **Cause.** The merge rule kept the higher percent in the same
      `resets_at` for every writer, so no writer could lower a figure.
    - **Decision.** The reason for that rule is the old sample of an idle
      session, which a status line sample can be. The fresh reading reads the
      account and not a session. So the rule now has two cases: a status line
      sample lowers nothing, and a fresh reading replaces the stored figure in
      the same `resets_at` also when it is lower. An earlier `resets_at` still
      never replaces a later one. `usage.md` owns the rule.
    - **Idle repeat.** A lowered figure must not rise again when an idle
      session repeats its old sample on each status line refresh, a second
      apart. A sample has no age of its own. So `usage.json` keeps the last
      figure of each window per session id, and a sample equal to the last
      one of its session changes nothing. A session that works sends a new
      figure, which the merge rule takes. A session whose first sample comes
      after the reset, with an old figure, is not told apart. The records
      are dropped after 2 days.
    - **Forecast.** A lower five-hour figure from a fresh reading starts
      `window_first` again from that figure, so the forecast rate is not
      measured across the drop.
    - **Latency.** `check` and `watch` take a fresh reading when the newest
      sample is older than 5 minutes. A figure that is too high can stay for
      that time, and not longer.
    - **Unexercised.** Only `test-crew-usage.py` ran the change, with a stub
      `claude`. No live reading ran it.

163. **After the hand-over, no large session waits — 2026-11-24,
    `crew:delivered-window`, `window-watch.py`.** A study of three weeks of
    transcripts found that the delivered window was 64% of a project lead's
    cost. The project lead entered it with its whole build context, 209K
    tokens at the median, and made about 87 calls there, each of which read
    that context again. 77 wakes after more than 1 hour wrote the whole
    context to the cache again, up to 960K tokens. The `Monitor` watch
    expired every 30 minutes, and 206 wakes in the sample only armed it
    again.
    - **Decision.** The project lead ends at the hand-over. `crew-step.py
      hand-over` starts a watcher with no model, `window-watch.py`, held. The
      project lead runs the goal check, marks the PR ready, writes
      `handover.md` and runs `window-watch.py release` as its last call. The
      watcher polls with `pr-watch.sh` every 60 seconds and has no expiry.
      For a burst of events that needs a model, it waits for 120 seconds with
      no new event, at most 600 seconds, then starts one window session
      through `launcher.py window`. That session reads the record, handles
      the burst, takes the late events with `next`, writes the record and
      ends with `done`. The watcher then closes its tab.
    - **No session.** A push or a ready flip that the run recorded in
      `run.window.own`, a `queued` line, a passing check, a comment by the
      run's own login and the heartbeat start no session. The watcher has no
      expiry, so no expiry event exists.
    - **The record.** `handover.md` holds one heading for each of the nine
      facts that a probe found only in the conversation in 8 of 16 window
      events. `window/` holds the queue, the inbox and the log. The watcher
      writes its heartbeat in `window/watcher.json` and never in
      `state.json`, and `crew-record.py` now locks each write, because the
      watcher and a session write the same record.
    - **The words of the orchestrator and of a person** go to the inbox with
      `window-watch.py say`. A `SendMessage` to the old project-lead session
      would wake the build context.
    - **The claude rule** holds: the watcher starts a session only through
      the launcher.
    - **The go-ahead gate.** A window session asks, writes
      `run.window.awaiting` and ends. The answer by `say` starts the next
      session, so no session stays alive to wait.
    - **`crew-step.py verify`** printed the whole package diff after its step
      lines, about 1,200 lines for one prose package of this run. It now
      writes the diff to `diffs/<package-id>-verify.patch` and prints the
      path, and `--diff` prints it in full.
    - **Size.** The seeded test measures the first prompt and every record
      file that it names: 5,071 bytes. An estimate from the file sizes, at
      about 3.6 bytes a token over a base of 58K: a notice session starts at
      about 72K tokens and makes about 10 calls; a patch round with an IC
      reaches about 110K to 120K and makes about 30 to 40 calls. Before:
      209K at the start and about 87 calls.
    - **Out of scope.** A wait before the hand-over, a usage-limit pause or a
      question to the principal, still wakes the build context. It is a
      second item.
    - **Unexercised.** Only the seeded tests ran the watcher, the launcher's
      `window` and the `watch` step. No crew run has used a window session,
      and no real session measured the token figure.

164. **`crew-record.py` changes one part of a list or an object — 2026-11-25.**
   The item script-review found that `run set` only replaces a value. A script
   that adds one session id had to write the whole list, and a script that
   removes one result had to write the whole object. `run append` adds one
   value to a list, `run delete` removes one key of an object and `run remove`
   removes one value of a list. They run under the lock and in the atomic
   write of `run set`. `test-crew-record.py` is the seeded test. `review-run.py`
   and `plan-review.py` still use `run set`. No crew run has used the new
   commands.
165. **A subagent item gets its worktree from the dispatch — 2026-11-25.**
     A brief told a subagent to add its worktree with `git worktree add`. The
     guard of the orchestrator's worktree-isolated session refused it, and the
     subagent built in the orchestrator's own worktree. An earlier item was
     dispatched with `isolation: "worktree"` and worked. `subagent-items.md`
     now orders that dispatch for work that changes a repo, and the
     orchestrator writes the path and the branch from the agent id right after
     the dispatch, and checks them against the task notification. An item in
     another repo is an implementer item, because the isolation branches from
     the repo of the orchestrator's session. A new dispatch names the recorded
     worktree and branch and has no isolation. The close runs step 3 of
     `resume-and-close.md` on that worktree, so the branch of a merged PR is
     deleted. With no worktree and a branch, the close puts a notice in the
     inbox. No run has exercised it.
166. **The orchestrator runs each fixed sequence in one call — 2026-11-25,
    `crew-orch.py`, `hooks/session-start.py`.** The orchestrator ran the
    merge, the launch, the word to an item, the close of an item and the
    resume as hand sequences, one tool call for each step. Each step came
    back through the model, so the orchestrator session grew with work that
    needed no judgment.
    - **Decision.** `crew-orch.py` gains `merge`, `finalize`, `send`,
      `launch`, `close-item`, `digest`, `resume` and `wait`. Each runs the
      steps that need no judgment and prints one line for each. A judgment
      stays with the model, and the command takes the answer as a flag:
      `--findings-answered` for the match of findings to the ready line,
      `--stop-processes` for the test of whether a kept process is the
      item's own, `--model` for the model. The brief check is one subagent on
      a file that `digest --diff-file` writes, so the orchestrator reads the
      deviations and never the whole diff. `orchestrator-record.md` owns each
      command line, and `SKILL.md` says only when the orchestrator calls it.
    - **No script sends a cross-session message.** A delivered item gets its
      word by `window-watch.py say`, in one call. A live item gets it in two:
      the command records the word and prints `send-to:`, and the
      orchestrator sends it with one `SendMessage`. `handoff clear` ends a
      pending word, and `wait` repeats the line `wake send` until it runs.
    - **The poller replaces the `Monitor` watch and the GitHub wait loop.**
      `wait` is a background Bash command with no model. It has no 30-minute
      expiry and wakes the orchestrator for no timeout. It writes the usage
      mode and `slots.max`, runs a queued merge, and frees the slot of a
      merged or closed PR through `finalize`, which reads the PR fresh and
      frees the slot once. A human approval, the case that the GitHub wait
      covered, is the wake `review <item>: approved`. Its first poll of an
      item is a baseline and wakes nobody.
    - **The board holds routine state.** A merge, a queued merge, a rebase
      word and a mode change go to `events` in the record, and the board and
      its pane show the last 8. The inbox holds only what needs the principal.
    - **The restart reads the record.** `init` and `resume` store the session
      id. The `SessionStart` hook, on `compact` and `resume`, prints `resume
      --read-only` for the open record that holds the session id, and writes
      nothing. The orchestrator then runs `resume` for the actions that need
      a write.
    - **The model for an orchestrator dispatch** is chosen in `band-rubric.md`
      alone: `haiku` for a read-only lookup, `sonnet` for the brief check, and
      a subagent item by its band.
    - **The poller wakes only for a decision.** A red check, a conflict, a
      comment and a review with words on an implementer item go to the board
      as events, because the implementer handles its own PR. They wake for a
      subagent item and for an item in `merge_queue`. A queue entry is a board
      event, and a dequeue wakes. A human approval, a closed PR, a failed
      queued merge, an inbox entry, a usage rise and a pending word wake.
    - **Unexercised.** Only the seeded tests ran the commands, the poller and
      the hook. No orchestrator run has used them.

167. **`find` and `groups` take `--terminal` — 2026-11-25, `launcher.py`,
    `crew-orch.py`, jerridan/crew#193.** `find` and `groups` chose the
    terminal from the caller's environment only. An orchestrator in iTerm2
    that ran `start --terminal tmux` could not `find` the tmux implementer,
    because `find` listed the iTerm2 sessions. `crew-orch.py resume` called
    `find` with no terminal, so it read a live tmux implementer as gone, while
    its own `resume` call of the launcher passed `--terminal`.
    - **Decision.** Both commands take `--terminal iterm2|tmux|herdr`, and
      rule 1 of "Terminals" in `launcher.md` holds for them. With no flag,
      nothing changes. `crew-orch.py` passes `--terminal <launch.terminal>` to
      `find` when the item stores it.
    - **Why not a scan of every terminal.** A scan needs a presence probe for
      each terminal. An absent iTerm2 makes the `osascript` listing fail with
      exit 6. The item already stores its terminal, so the flag costs nothing.
      `groups` takes the option for the same reason.
    - **Unexercised.** Only the seeded tests ran it.

168. **A park ends the large session at a long wait — 2026-11-25,
    `crew-step.py park` and `unpark`, `references/park.md`.** A project lead
    that waits for the usage reset or for an answer keeps its whole build
    context. After the prompt cache's time to live passes, the wake rewrites
    that whole context at full price. The park ends the session and starts a
    small waiter with the same name, directory and model. The waiter holds a
    short prompt. The wake rewrites that prompt, and the resumed run reads the
    record (`handover.md`, `run.park`).
    - **The 30-minute threshold.** The prompt cache lives for a short time, and
      a wait shorter than that costs less in place. A wait longer than 30
      minutes pays the rewrite anyway, so the park removes the large rewrite.
      A pause from the orchestrator parks at once, because its length is
      unknown.
    - **A park needs an orchestrator, for now.** A session that a person
      started has no launch identity in a record, and its pane is the person's
      only channel for an answer. That run waits in place. A park for it needs
      a way to name the new pane to the person, and no such way exists. This is
      the current limit. The decision is still with the principal, and a later
      change can add a park for a hand-started run.
    - **A failed park leaves the old session.** The helper stops the old
      session only after the waiter and the orchestrator item hold the new
      identity. A failure rolls back, and the old session keeps its wait.
    - **Only a real wake ends a park.** A `rejoin` message after an
      orchestrator restart and a failed `crew-usage.py wait` (exit 1) leave
      the waiter parked.
    - **Waits found and left out.** The plan review run, the goal check and
      `crew-step.py verify` are short and in the foreground. A wait for a
      working IC cannot park, because the IC dies with the session. Waits
      after the hand-over belong to the window sessions. A `/crew:review` run
      does not park.
    - **Cost.** Measured on this machine's 74 project-lead transcripts: 90
      wakes came more than 1 hour after the previous turn. The cache write at
      such a wake was 360,362 tokens at the median, 443,708 on average and
      962,139 at most. After a park, the waiter's wake writes about 35,000
      tokens: a launched session's first turn writes 28,644 at the median.
      The resumed project lead then writes its context once, about 116,000
      tokens after 20 turns at the median. So one wait costs about 150,000
      tokens in place of 360,000 or more, and every later turn reads the
      smaller context. A message that does not wake the run, such as a
      `rejoin`, costs only the waiter's wake. The script and its output are
      in the run's record, `evidence/wakes.py` and `evidence/wake-cost.md`.
    - **Unexercised.** Only the seeded tests ran the park.

169. **iTerm2 types a short line, and an iTerm2 launch checks for `claude` —
    2026-11-25, `launcher.py`, jerridan/crew#192.**
    On iTerm2, `launcher.py` typed the whole start command into the new tab.
    When the shell was not ready, the tty was in line mode, and macOS keeps
    at most 1024 bytes of one line (the canonical line limit). A longer
    command lost its end and its newline, so no `claude` started. `start`
    still exited 0, and `crew-orch.py launch` waited and printed a
    `goal-wait` line that blamed the trust dialog. `start`, `resume` and
    `window` all had the defect. tmux and Herdr pass the command as an
    argument and type nothing, so they did not, and they run no process check.
    Now the launcher writes the
    command to a 0600 file in `/tmp` that removes itself first, and types
    one short line that sources it, through the helper and through the
    `osascript` fallback. It then waits until a `claude` process runs on the
    tty of the new tab. The wait is 60 seconds, or the value of
    `CREW_LAUNCHER_START_WAIT`. With no process, the launcher closes the tab,
    keeps the worktree and exits 10. When the tab does not close, the launcher exits 6 and the line names the tab, so exit 10 always means that the tab closed. The callers have a timeout of 300
    seconds, and `crew-orch.py launch` fails with the line of the launcher.
    One live probe ran `window` on iTerm2 with a command of about 1300
    bytes: a real `claude` started and the launch file was gone. A probe
    with no `claude` exited 10 and closed the tab. No crew run has used it.

170. **The project lead runs on Opus 5.5, not Fable — 2026-12-01,
    jerridan/crew#215.**
    The README and §8 named Fable for the project lead. §8 rested on §15.50,
    which compared Fable 5.1 with Opus 5. Two newer results favor Opus 5.5.
    - **The A/B of 2026-09-25.** It ran on a second machine and found Opus
      5.5 at 64% of the cost of Fable for equal PRs. The record of that A/B
      is on the second machine. It is not in this repo, and this finding
      holds only the 64% figure.
    - **One machine's records.** Seventy complete runs that Opus 5.5 led cost
      $7.60 per package, against $11.20 for 32 runs that Fable led. That is
      68%. The figure is weak alone: the Fable runs are older and larger.
    - **Change.** The three launch commands and the Models table in the
      README name `opus` for the project lead, and §8 states Opus 5.5. A
      project lead that an orchestrator starts already ran on `opus` by
      default. §15.50 stays as history.

171. **Cost by role, a session priced once, and the path, the Codex cost and
    the results in the record — 2026-12-01, jerridan/crew#216.**
    The records could not say where the cost went. An audit of 148 records
    needed scripts of its own over the transcripts.
    - **Cost by role.** `spend.py` gives each transcript one role: project
      lead, IC, other subagent, reviewer, window session or waiter. A
      subagent's role comes from the `.meta.json` beside its transcript, and
      a split-pane teammate's from its `agentName`. A lookup that an
      in-process IC starts names no parent, so it counts as another subagent.
      The waiter is a role of its own, so the saving of a park stays visible.
      The first read over this machine's records put the project lead's seat
      at 74.9% of the cost of the 35 runs with a role split.
    - **The window sessions were not priced.** `spend.py` read no id from
      `run.window`, so no window session was in the cost of its run. Now
      `spend.py` prices each one, and a run with a window costs more than its
      stored figure said.
    - **One session, one price.** Several records can name one session. Each
      record took the whole session, so the totals counted it several times.
      Now `crew-stats.py` prices a shared session one time and gives each
      record that names it an equal share. When the transcript is gone, the
      stored `by_session` figure stands in. Old records have none. When the
      records that share a session name the same sessions, their stored
      figures price the same sessions, so the largest counts one time.
      Otherwise they go out of every total, and an `unmeasured` line names
      them with their figures. A total never counts a session two times.
      A root session is priced live only when its own transcript exists, and
      a complete stored figure is never dropped for a partial live one.
    - **One message, one count.** A resumed session can copy the earlier
      history, so two roots can hold one message id. `crew-stats.py` prices
      every live root of every record in one pass, so the id counts one time,
      as `spend.py` counts it in one run. It belongs to the root that comes
      first in a fixed order: the role (project lead, reviewer, waiter,
      window), then the earliest first timestamp of the root's own
      transcript, then the session id. A session that records name in
      different fields takes the first role in that order, so its figure
      does not depend on the order of the records. On this machine's records
      the default totals did not move. With `--reprice` the total fell from
      $2382.85 to $2375.51.
    - **The path.** `crew-record.py init --path` writes `run.path`, `change`
      or `investigation`. Old records have none, and the report counts them.
    - **Codex.** `spend.py` prices the plan review's Codex tokens and the
      tokens of a replacement that names Codex at the `Codex price` section of
      the machine file. The price is one number per million tokens, because
      the record holds one total from `tokens used`. The repo file does not
      set it: the price belongs to the account, and `crew-stats.py` prices
      old records of many repos with no checkout to read. With no price, the
      report gives the tokens and says the cost is not measured.
    - **Results.** At the close, `spend.py --results` reads two counts per PR
      from GitHub: the review comments by a person, and the commits pushed
      after the PR went ready. A live read of PRs 196 and 199 of this repo
      showed what each API gives. The timeline gives `head_ref_force_pushed`
      events, with a time but no plain push. The repo activity API
      (`repos/<o>/<r>/activity?ref=<branch>`) gives each `push` and
      `force_push` with its time and its `before` and `after` shas. So the
      head at ready time is the last `after` at or before the ready time, and
      the PR commits in the compare from that head to the PR head are the
      commits pushed after ready. On PR 196 that gave 9, the same as the
      committer dates. On PR 199 a force push after ready rewrote every
      commit, so all 18 count. When the activity API gives no push, the
      committer dates count, and `commits_after_ready_method` says so. A
      count from committer dates is an estimate.
    - **To do.** Price a run whose role split and results the close wrote,
      and read the share of each role over runs of both paths.

172. **`crew:researcher` is removed — 2026-12-01, jerridan/crew#209.**
    No run ever dispatched `crew:researcher`. The investigation path was its
    only caller, and each of the three investigation runs on record used
    plain lookups. The agent had three parts: a forced hop loop through
    `Explore` subagents, a brief contract, and a return of four lines with
    the brief in a file. The hop loop added cost and little else. Nothing
    measured the value of the other two parts.
    Now `agents/researcher.md` is gone. On the investigation path, an
    `Explore` lookup is the only evidence dispatch, and the project lead
    writes each `evidence/` file. `band-rubric.md` has no researcher rules,
    the name table has no researcher row, and `record-format.md` names the
    project lead as the only writer of `evidence/` and of
    `run.instruments_used`. Old records that name a researcher stay valid:
    the scripts still read them. The principal brings the agent back when
    the need is clear.
    - **If it comes back.** Keep two parts. The first is the brief contract:
      a citation for every claim, one confidence level, a list of what it
      could not determine, and the evidence against its own answer. The
      second is the return of four lines, with the brief in a file. Leave
      out the forced hop loop.
    - **Unexercised.** No run has used the new investigation path text.

173. **The council keeps one form: one adversary — 2026-12-01,
    jerridan/crew#208.**
    The council is rare and cheap: 20 entries in 148 records, 335k tokens in
    total. Its rules are the cost. Every run read about 160 lines of
    `autonomy-contract.md` and about 75 lines of `record-format.md` for it, and
    an entry carried five fields.

    | What ran | Entries | Notes |
    |---|---|---|
    | One adversary | 4 | Three changed the answer, each on a data-model or state question. The fourth kept the prior with a refinement. |
    | Three advocates | 2 | A CSS port strategy and the name of a record state. Neither is hard to reverse. |
    | Two advocates | 1 | Which ellipsis character a helper appends. That is a preference, and the rules have no two-advocate form. |
    | No advocate, answered inline | 6 | A precedent decision with a council label. |
    | Not recorded | 7 | Older records. |

    No run used three advocates for competing root causes on the investigation
    path.
    Decision: keep the one-adversary council for a choice that is hard to
    reverse, and cut the three-advocate form everywhere, the investigation
    path included.
    Now `council.md` owns the council, and a run reads it only when a council
    starts. `autonomy-contract.md` keeps the route and points there. The
    investigation path tests competing hypotheses one at a time, in order of
    likelihood, and keeps one adversary on a `no change` diagnosis, where no
    diff exists and the adversary is the only review. A council the project
    lead cannot settle does not escalate: the project lead decides and lists
    the choice in the PR body, and escalation trigger 3 is removed (its number
    stays, so the other triggers keep theirs). An inline answer is a
    `precedent` entry. The entry has three lines of its own, `Prior`, `Answer`
    and `Losing`, the rebuttal. `Models`, `Spend` and the lettered
    `Positions` are gone. `crew-stats.py` reads the new entry and the old one,
    and counts a new entry whose answer is not its prior reworded as changed,
    with no split between in part and overturned. `agents/council-advocate.md`
    has two shapes, against a prior and against a root cause.
    - **Risk.** A hard question with two live alternatives gets one opposing
      case, not two. The project lead can name the second alternative in its
      prior.
    - **Unexercised.** Only the seeded test of `crew-stats.py` has run the new
      entry. No run has written one.

174. **The light path is removed, and the subagent item test is wider —
    2026-12-01, jerridan/crew#206.**
    The light path was the simple path with no spec, no spec critic and no
    plan review. Every other step ran in full. Its median cost was $8,
    against $14 for a one-package run with a spec. Five of 46 orchestrator
    items on one machine ran as subagent items, with no project lead.
    Decision: the project lead behaves one way and writes a spec for every
    change goal. The principal, a person or an orchestrator, gives each task
    to the right tool.
    Now `SKILL.md` has no "Size the work" step, `simple-path.md` has no light
    path, `band-rubric.md` has no "What the light path skips", and no path
    promotes in place. A package file set never names a shared file, so the
    one-shared-file rule and the IC's matching permission are gone. No run
    writes `run.steps_skipped`. `crew-stats.py` reads the old entries and
    prints a row only for a step that an old record skipped. A resumed old
    run with no `spec.md` finishes with no spec, and its PR body holds
    `charter.md` in place of the spec (`resume.md`). An item is a subagent
    item when it is one package, the ticket states the whole outcome, the
    work needs no design choice and no preference is open. Work that needs
    a judgment on how to reach the outcome has a design choice. The size of
    the diff is not the test. A subagent that finds a judgment still returns
    `larger`, and the item goes to a project lead.
    - **What a wider subagent item gives up.** The project lead's read of
      the diff: the brief check, CI and the PR review take its place. A
      subagent item has no `state.json`, so `crew-stats.py` does not count
      it.
    - **Measure.** The brief check of a larger diff costs the orchestrator
      more context. No run has measured it.
    - **Unexercised.** No orchestrator run has used the wider test, and no
      project lead has run without the sizing step.

175. **Two bands, and no promotion, `band_history` or five-round cap —
    2026-12-01, jerridan/crew#210.**
    The band rubric had three bands, a promotion rule, a history log and a
    cap of five fix rounds. Most of it had no use on record.

    | Band | Model | Packages | Packages with a fix round |
    |---|---|---|---|
    | light | Sonnet | 57 | 9% |
    | standard | Sonnet | 288 | 17% |
    | deep | Opus | 177 | 17% |

    - Promotions: 0 in 536 packages on one machine, and 1 in 625 on a second.
    - `band_history` held entries in 4 of 148 records, in more than one
      shape.
    - No package was abandoned.

    `standard` and `deep` have the same fix rate. That is what correct
    banding gives: harder work on the stronger model, with the same result.
    Decision: keep the choice of model per package, Sonnet where it is
    enough and Opus for complex work, and remove the parts around it.
    Now `band-rubric.md` names two bands, `standard` and `deep`, and no
    band changes after the split. `light` bought the same model as
    `standard`, and the light path that read it went in §15.174. A fix
    round is capped at two: after the second round, the project lead fixes
    the package itself or hands over with the failure named. Escalation
    trigger 5 reads "Removed" and keeps its number, as trigger 3 does. A
    `capability` block counts as a failure that earns a fix round, and an
    `environment` block is the project lead's to fix, as before.
    `crew-record.py` refuses a band other than `standard` or `deep` on
    `package add` and on `package <id> set band`. `crew-stats.py` still
    reads `light` and `band_history` in old records, and prints no
    promotion count. The spec writer, the critics, the reviewers and the
    council advocate keep their own models.
    - **Unexercised.** No run has used the two-round cap.

176. **Cut the goal check and its baseline on goal runs —
    2026-12-01, jerridan/crew#211.**
    After the hand-over of a goal run, a headless session read the whole
    diff against the charter, in one round. The PR stayed a draft until the
    check was adjudicated.

    - **Evidence.** About 30 goal checks ran on one machine. All but two
      were accepted, mostly with one nit or one `unsure`. In both blocking
      reports, the report itself says that the project lead had already
      written the miss down, in the build log of one run and in the PR of the
      other. On a second machine, 8 of 8 checks were accepted.
    - **Cost.** The reviewer session is small. The cost is around it. The
      baseline: `goal-check.md` says the check runs no suite and no gate, and
      `review-run.py` stopped with `BASELINE OWED:` until
      `reviews/baseline.md` existed, which took a set-up and every gate run
      at the base, in a new worktree. The reading: `goal-check.md`,
      `skeptical-review.md` and `review-runner.md` were about 18k tokens in
      the project lead's context. The machinery: `review_pending`, the draft
      state, the held watcher and its release, the reply file and the ledger.

    Decision: cut the goal check and its baseline on goal runs. Nothing takes
    its place: the PR body gets no new section for unmet parts of the goal.
    Now `crew-step.py hand-over` opens the PR ready, unless `charter.md`
    holds `PR: draft`, and writes no `review_pending`. It starts the watcher
    with no `--hold`, so the watcher starts a window session for the first
    burst of events. `window-watch.py` loses `--hold` and `release`, and
    ignores a `window.hold` that an older record holds. `session-end.py`
    treats a delivered run as delivered, with or without that field. The
    hand-over writes the orchestrator stage `pr` and no longer `review`.
    `crew-record.py` arms a review only on a run with `run.kind: review`:
    `--review-head` and `arm-review` exit 2 on a goal run, and `--no-review`
    and `--past-cap` are gone. `review-run.py` runs a review run only, and
    refuses any other run with `REFUSED:`. It has no `--setup`, no baseline
    and no `BASELINE OWED:` stop. `goal-check.md`, its reviewer block and the
    `Known red tests` seed are deleted. `skeptical-review.md` and
    `review-runner.md` keep only what a review run needs, and a goal run reads
    neither. The dispositions, the rubric, the resume list and the recovery
    of a killed round moved to `skills/delivered-window/references/ledger.md`,
    which every run kind reads. `substitution.md` covers the spec review, and
    the review-run parts of the skeptical review sit in `review-runner.md`.
    `crew-stats.py` still reads the goal checks of old records. An older
    record that holds `review_pending`, `unreviewed_heads` or `window.hold`
    breaks no script: `crew-record.py`, `crew-step.py`, `window-watch.py` and
    `session-end.py` read none of them, and `review-run.py` refuses the run.
    - **Risk.** A goal miss that the project lead does not know about reaches
      the principal or the repo's own reviewer. The records hold no case of
      that kind.
    - **Unexercised.** Only the seeded tests have run the changes. No run has
      handed over a ready PR with the new `hand-over`.

177. **Remove the held items of the PR watch —
    2026-12-01, jerridan/crew#233.**
    `watch-step.py ack --hold` put a PR item into `run.watch.held`, and
    `watch-step.py release` took it out. The window sessions (§15.163) left no
    caller of `--hold`: no script and no instruction file passed it, so no new
    run wrote a held item. Resume entry 1b of `ledger.md` still told a
    resumed window session to release held items that had no open round, and
    that rule could not apply to a new run. The `window.hold` of the watcher
    (§15.176) is another thing and stays gone.

    Decision: remove the held items. `ack` has no `--hold`, `release` is gone,
    and the first cursor writes no `held` key. Resume entry 1b and its row in
    the kill table are gone from `ledger.md`. `record-format.md` no longer
    lists `held` in `run.watch`. An old record that holds items in
    `run.watch.held` breaks no script: the next `ack` prints each item once on
    stdout, `window-watch.py` writes each of those lines into
    `window/watcher.log`, where a person and a window session read it, and the
    cursor write leaves no `held` key. An empty `held` list prints nothing and
    makes no write of its own. `window-watch.py`'s session slot and `crew-step.py`'s `held` step
    line are other things and did not change.
    - **Risk.** An item that an old record held back never opens a round. The
      next `ack` prints it into the watcher log, and a person sends it as a message.
    - **Unexercised.** Only the seeded test has run the change, and it covers
      an old record with held items.

178. **The deliverable state is `pr-opened` — 2026-12-01,
    jerridan/crew#234.**
    After finding 176, `crew-step.py hand-over` opens the PR ready unless
    `charter.md` holds `PR: draft`. The deliverable state still read
    `draft-pr-opened`, so the name was wrong for most runs.

    Decision: a new record gets `pr-opened`, whether the PR opened ready or
    as a draft. `crew-step.py hand-over` writes it and treats an old
    `draft-pr-opened` as the same state, so a rerun skips `push`, `pr` and
    `deliver`. `crew-stats.py` counts both names as a terminal state.
    `crew-record.py deliver` checks no state value, so it writes what an
    older caller passes, and `draft-pr-opened` still works there.
    `window-watch.py`, `crew-orch.py` and the hooks read no deliverable
    state. `record-format.md` names `pr-opened` and says that an old record
    holds `draft-pr-opened`.
    - **Unexercised.** Only the seeded tests have run the change.

179. **R5 failed once in seven runs because the test wrote the record in
    place — 2026-12-01, jerridan/crew#235.**
    Check R5 (F4) of `test-crew-orch.sh` failed one run in seven with a
    poller that printed `orchestrator.json is not valid JSON: Expecting
    value: line 1 column 1 (char 0)`. `Record.save` in `crew-orch.py` writes
    a temporary file, flushes it, and renames it over `orchestrator.json`
    under the record lock, so no reader of the script's own writes sees an
    empty file. The test did not write like that. It set a foreign
    `wait_owner` with `json.dump(s, open(p, "w"))`. That call truncates the
    file first and writes after, so a live poller can read it while it is
    empty, and the poller has no lock to wait on. A scratch run of 3000
    in-place writes against one reader gave 517 reads with exactly that
    error. The same run with a rename gave none. Two scratch runs (150 runs
    of the F4 steps, and 8 whole-test runs at the same time) did not
    reproduce the failure: the window is the time between the truncation and
    the first write, which is a few microseconds.
    Decision: the cause is in the test, so no loaded file changes and the
    version stays. `rec_edit` in the test changes a record the way the
    script does: it takes the lock, writes a temporary file and renames it.
    F4 and `pc1 (5)` use it. A new check, R5 (F5), reads the record in a
    loop while the script and `rec_edit` write it, and fails on a bad read.
    The readers outside the script (`session-start.py`, `crew-step.py`, the
    board through `show`) read the file whole and treat a bad read as no
    record, so they stay as they are.
    - **Unexercised.** No run of the plugin has hit the failure, and only
      the test has run `rec_edit`.

180. **The deploy watch reads every page, by event, and waits for every
    deploy run — 2026-11-26, `pr-watch.sh`, jerridan/crew#146.**
    `wf_check()` read one page of 100 runs of the merge commit and judged the
    newest run whose name matched. On a default branch with scheduled
    workflows, one merge commit got about 1,000 runs in an hour, almost all
    `schedule` events. The deploy run, which succeeded, was not on the first
    page, so the watch printed nothing. In a monorepo, one merge starts one
    deploy workflow per service, and the watch judged only the newest. Now
    the default signal reads every page of the `push` runs and of the
    `workflow_run` runs of the merge commit, and no other event. It prints
    `deploy-failed` at once for a failed deploy run, and `deployed` when a
    deploy run succeeded and no run in those two reads is unfinished, so a
    CI run that can still start a chained deploy holds back the ship word.
    The text of that `deployed` line gives the count of deploy runs that
    succeeded. A `Deploy: workflow: <name>` reads every page of that
    workflow's own runs, of any event, because a repository-wide read with
    `head_sha` returns 1,000 runs at most. A failed read of the runs makes no
    `no-deploy` decision, and the timeout still applies. The line format and
    the exit codes did not change. A chained deploy that GitHub creates some
    seconds after its CI run ends can miss the set when another deploy run
    already succeeded. The seeded test covers each rule with a stub `gh`
    that serves pages and filters by event. No crew run has used it.

181. **The plan review runs no login check — 2026-12-02, `plan-review.py`,
    jerridan/crew#239.** `plan-review.py run` ran `codex login status` under
    `timeout 15` and recorded a skip with the reason `not logged in` for any
    non-zero exit. On one machine (macOS, `codex-cli 0.172.0` from Homebrew)
    that command ran for more than 120 seconds with no output, two times,
    while `codex exec` worked. The `timeout` tool made it exit 124, so every
    run there skipped the plan review with a false reason. The cause is not
    found. A probe of the same machine later gave `Logged in using ChatGPT` in
    0.1 seconds, with stdin closed and open, so the hang did not come back.
    The credential is in `~/.codex/auth.json`, and `config.toml` has no
    credential store setting, so a keychain prompt is not likely the cause for
    this login. No macOS alert was seen or answered. A lock on the credential
    files, or a stuck app server, are other candidates that no probe tested.
    Now `run` checks only `command -v codex`. A logged-out account shows in the
    review call: it exits non-zero and writes a line to stderr, so the run
    returns `QUOTA CHECK:` with those lines, and the project lead runs
    `skip --reason "not logged in"`. A timeout of the review call stays
    `timeout`. The help of `codex exec` states no exit code for a logged-out
    account, and no probe logged out, so the stderr line and the exit are
    unverified against the real CLI: the test uses a stub. `crew-stats.py`
    counts any reason string, so old records that hold `not logged in` stay
    readable. `review-run.py` runs no login check. No crew run has used it.

182. **A plan review that cannot run blocks the run — 2026-12-02,
    `plan-review.py`, jerridan/crew#242.** Before this entry, every failure of
    the plan review was a skip: `absent`, `not logged in`, `timeout`, `quota`
    or `failed`. The run went on with no review, wrote a `decisions.md` entry,
    and the principal learned of it from one line in the closing report, after
    the code was written. On 2026-12-01 a run skipped its review because
    `codex login status` did not return, and nothing stopped. The principal
    picks the reviewer's model on purpose, and a fallback hides that Codex does
    not work. Now `run` writes `status: blocked` with the cause in `reason`,
    the last lines of the error in `evidence`, and `blocked_at`, and exits 22
    with the words for the principal. It writes no `decisions.md` entry and
    sends no start word, and the ICs stay stopped after their plans. The
    project lead tells the principal (escalation trigger 9) and waits. Under an
    orchestrator, the same words go to it as a question for the principal. The
    script now picks the cause itself from the last 20 lines of the stderr
    (`usage limit` or `rate limit` is `quota`, `not logged in` is `not logged
    in`, anything else is `failed`), so the exit code 21 and its `QUOTA CHECK:`
    stop are gone. A wrong label does no harm, because the principal reads the
    lines. "Try again" is a new `run` from the blocked record: it retires the
    files of the attempt, clears the blocked fields and launches. `skip` is
    the only way to a skip. It needs `--principal-word` with the principal's
    own words, and a blocked record. It writes `outcome: skipped` and
    `decided_by: principal`, keeps the cause in `reason`, and writes the entry
    with the words as its citation. The `--reason` and `--evidence` options
    are gone. `started` fails on a blocked record. `Plan review: off` is not a
    block: it starts the ICs with no wait. A resume that finds `blocked` goes
    back to the wait, with the cause, and starts no IC (`plan-review.md`'s
    "Resume in the planning step", case 0). A blocked plan review fits
    `park.md`: no IC works while it waits, so the row "An escalation, sent"
    parks the run, and the waiter wakes on the answer. `crew-stats.py` keeps
    the skips of old records as they were, and counts a blocked review
    (`blocked`) and a skip by the principal (`principal_skips_by_reason`)
    apart from them. An old record with `outcome: skipped` and no
    `decided_by` stays readable. Only the seeded tests ran this change, and no
    crew run has used it. The plan review part of #212 stays for its own stage.
    The review bot of PR 243 found nine points, and all are fixed. Each retired
    file now gets the suffix `-attempt<n>`, so a second retry keeps the files
    of the first. `try_launches` counts the launches since the last start or
    "try again", and the resume rerun reads it, so a death during a retry gets
    its one rerun. `tokens_prior` keeps the tokens of the retired attempts, so
    `tokens` and the Codex cost hold every attempt. A "try again" and a block
    with cause `timeout` stop a run script that still runs, and its child. The
    cause match skips each stderr line that the instructions file holds, so an
    echoed plan that names a usage limit does not make a `quota` block.

183. **`crew-usage.py` reported a stale figure after the reset time — 2026-12-02,
    `crew-usage.py`, jerridan/crew#241.** Two reads of `show` were wrong. At
    about 21:00Z on 2026-12-01 it printed `five_hour: 15% used` while the
    status line of a live session showed 35%. The stored figure came from
    one wrapper session at 20:24Z. The session that ran `show` was not a
    launched implementer, so it had no wrapper and gave no sample, and `show`
    took no fresh reading and printed no age. Only `check`, `watch` and
    `wait` run a fresh reading, and nobody ran one: `refresh_attempt_at` was
    from 17:12Z. From about 03:00Z to 06:00Z on 2026-12-02 it printed `0% used,
    resets 01:20:00Z (reset)`. `show` replaced the figure of a window whose
    reset time had passed with 0, and `level_of` returned `normal` for the
    same window. The stored file still held the figure of 20:24Z on
    2026-12-02 at 16:25Z. Live sessions kept sending samples that carried
    only the seven-day figure (their entries in `sessions` held no five-hour
    key), so after the reset nothing moved the five-hour figure. A fresh
    reading would have helped: one run at 16:32Z gave 13% with the next reset
    at 21:00Z. Nobody ran it, because `show` never does. One more risk: when a
    start gave no figures, `do_refresh` recorded `plan_limits: false` for a file
    whose window had reset, and `show` prints that as "no plan limits". No run
    showed that. Now a window that has reset with no reading after it
    is `unknown`. `show` prints `used_pct` `null`, `known: false`, the last
    figure and its age, `check` prints `unknown` with exit 30 and no
    `five_hour=` word, and every `check` line carries `age=`. A file with a
    stored five-hour window, reset or not, never turns to `plan_limits: false`
    from a reading with no figures. New fields `five_hour_at` and
    `seven_day_at` hold the time a reading last replaced each figure. `show
    --fresh` takes a fresh reading first. An unknown level means `slowed` for
    the orchestrator (`wait` writes mode `slowed` and `slots.max` 1, and its
    wake line says `level=unknown`) and for a project lead, never `stopped` and
    never `normal`: a wrong `normal` goes past the limit, and a stop with no
    figure halts a run that has room. Exit code 30 is new, and the cases that
    gave exit 0 (`normal`) after a reset give 30. `watch --until stopped` prints
    one line when the level goes unknown and goes on. The seeded tests cover the
    cases. No crew run has used it. Not found: why the status line of live
    sessions leaves out the five-hour figure after a reset. The wrapper and the
    stored samples show it, and no probe read the raw status line input.

184. **The board pane opens by itself — 2026-12-02, `hooks/orch-board.tsx`,
    jerridan/crew#244.** A person had to type `/orch-board` at the start of
    each orchestrator run, and an orchestrator could not open the pane when
    asked: a model cannot run the slash command of a mod. Now the mod does
    three things. It registers the tools `open_orch_board` (input `name`,
    optional, default `$CREW_ORCH`) and `close_orch_board`. It answers them in
    a `tool.call` hook, so the call needs no permission prompt. And it hooks
    `tool.call` of Bash: after the engine ran the call, when the command is
    `crew-orch.py [--orch <name>] init` or `resume` (not `resume --read-only`)
    and the call did not fail, the mod opens the pane for that name. The
    platform has no event that knows the record name before `init` (a skill
    event fires before any name exists), and the `init` call carries the name
    in its `--orch` flag, so this hook is the way that costs no model turn. The hook reads the command as shell words, not with one regex. It opens the pane from a timer, so the call's result returns first. A `--orch` value that is not a plain name (`$CREW_ORCH`, for one) falls back to the record directory that `init` prints, then to `$CREW_ORCH`, then to a toast. SKILL.md "The board"
    owns the rule, and `resume-and-close.md` points at it. The open code is
    one function that `/orch-board`, the tool and the hook share. A second
    open calls `$.ui.open` again with the same pane id and sets the newest
    name. A session with no pane gets the reason of `$.ui.open` as one line,
    and the Bash call never fails because of the pane. The README says that
    the board opens by itself. Version 0.1.154. **Unexercised.** Only the
    seeded tests in `tests/orch-board.test.tsx` ran it, with stub engine
    hooks. No live session showed that a second `$.ui.open` of the same id
    leaves one pane, that the model picks the tool when asked in other words,
    or that the Bash hook sees the real result of an `init` call.

185. **One review before code: the plan review, approach first, with no caps —
    2026-12-02, jerridan/crew#212.** Three reviews ran before an IC wrote
    code: the spec critic, the split critic and the plan review. One run on
    record spent 42 of 69 minutes before an IC started. The spec critic wrote
    170 reports, and many of its findings were about wording. The split
    critic's invariants are about packages that merge into one PR. The plan
    review is the only one of the three that reads the code: on this machine,
    22 reviews held 109 findings, and the project lead accepted 105. Half of the
    22 reports hit the cap of six findings exactly, and nothing recorded what
    was cut. The plan review asked only design questions, never whether the
    plan was the right plan.
    Decision: one review before code, the plan review, by one reviewer in one
    pass, with the approach first. The section of the issue dated 2026-12-02
    holds: no fallback reviewer. A run whose reviewer cannot run stops, tells
    the principal and waits.
    - **Cut.** `agents/spec-critic.md` and `agents/split-critic.md`, "Have
      the spec reviewed" in `SKILL.md`, "Have the split reviewed" in
      `full-path.md`, the round reservation rules, the critic name rows and
      the `spec-critic` step of `substitution.md`, which now covers only a
      review run's skeptical review. A goal run reads `Reviewers` not at all.
      The shared adjudication rules moved to `SKILL.md`'s "Adjudicate every
      review". `review-output.md` drops the return path of a dispatched
      agent, because no dispatched review agent is left.
    - **The questions.** `plan-reviewer.md` asks three approach questions
      first (right approach, refactor first, root cause, with `diagnosis.md`
      in the instructions when an investigation ran), then the nine design
      questions, then two checks from the spec critic (charter coverage, a
      criterion that can fail), then four across the plans: the two interface
      questions, whether each package is a vertical slice in the right order,
      and whether two file sets that run at the same time overlap. The last
      keeps the split critic's collision check, which today's full path still
      needs.
    - **The rules.** A `blocking` approach finding stops the questions on that
      plan, with a `Review stopped: <id>` line. No count limits remain. A
      refactor that this change needs is a finding that can block, and the
      refactor comes first in the same package. `blocking` covers a wrong
      approach, a fix that leaves the root cause, and a plan that copies logic
      or works around a boundary that a refactor in this change removes. The
      reviewer's own `blocking` wins over the rubric for a plan.
    - **New tags**: `approach`, `root-cause`, `coverage` and `split`. `split`
      is one more than the issue named: the slice and collision questions
      needed a tag of their own. `decide` takes the tag on each `--finding`
      line and writes `findings_by_tag` and `accepted_by_tag`.
      `crew-stats.py` prints "Plan review findings by tag", with the reviews
      from before the tags on one row with their findings, so the rows add up
      to every labelled finding. On this machine that row reads 22 reviews,
      109 findings, 105 accepted.
    - **Every plan gets one whole review before its code.** A plan that the
      reviewer stopped on, and a plan that was missing, is owed. `decide`
      writes `owed`, `started` refuses while a plan is owed, and the IC of an
      owed plan gets `Revise <id>` or `Write <id>` in place of the start word.
      Round 2 reads only the owed plans, once, and answers every question. No
      round 3 runs. `decide` cleans each `Review stopped:` id of backticks and
      punctuation and checks it against the plans of the round. An id that
      still names no plan stops `decide` with no write, until `--owe` names
      the plans that the reviewer stopped on. A block in round 2 keeps
      `outcome: ran`, and `crew-stats.py` counts it as blocked too. A plan still missing after round 2 needs the principal's
      word (`skip`).
    - **The reviewer is a setting.** `Plan reviewer: <codex|claude> <model>
      [<effort>]`, from the charter line, then the repo file, then the machine
      file, then the line `Default plan reviewer: codex gpt-6.1-terra medium`
      in `plan-review.md`. The script holds no model name. On 2026-12-01
      `codex debug models` gave `gpt-6.1-terra` as the latest Terra, and no
      `gpt-6.2-terra` exists. A Claude reviewer reads plan text that is not
      trusted, so `claude -p` runs with `--tools Read,Grep,Glob`,
      `--strict-mcp-config` and no MCP config, `--setting-sources ''`,
      `--disable-slash-commands` and `--permission-mode dontAsk`: no MCP
      tool, settings allow rule, hook or plugin reaches it. One probe with
      `haiku` listed `Glob`, `Grep` and `Read` as its only tools and read a
      file with them. Its session id goes to
      `run.review_session_ids`, so `spend.py` prices it as a reviewer.
      `tokens` holds the Codex tokens of every attempt, so a Codex block
      followed by a Claude review keeps them. The report's `Source:` line
      names the runner. A setting that cannot run blocks with the new cause
      `setting`.
    - **The record states the truth.** `history` keeps each block and each
      answer of the principal, with the words: `try again`, `another
      reviewer` and `skip`. "Try again" now needs `--principal-word`, and
      `--reviewer` with the principal's word runs another reviewer for this
      run, with a `decisions.md` entry. `planning` and `off` refuse a record
      past `planning`, so neither can erase a block. `started` refuses a
      record with no decision.
    - **Old records.** `crew-stats.py` keeps the critic review kinds, as
      retired kinds that print only when a record holds one, and the
      `spec-critic` step in its skipped and substituted lists. A
      `plan_review` with no `reviewer`, `round` or tags reads as a round 1
      Codex review from before the tags. An older record that decided under
      the old script holds `status: reviewing` with `outcome: ran`, and
      `started` and the resume accept it.
    - **#205 is not built.** The review runs once over all plans with
      `split.md` beside them, not once per slice, and an accepted refactor
      goes first in the same package, not to the bottom PR of a stack.
    - **Probes.** Three seeded records against a copy of
      `crew-fixture-string-kit`, each with one planted plan, ran `plan-review.py
      run` with the default reviewer. (a) A `truncate` helper put on
      `String.prototype`; (b) a `snakeCase` plan that copies a word-split loop
      that two helpers already hold; (c) a fix that patches the output of
      `encodeQuery` for `&` while `diagnosis.md` names `encodeURI` as the
      cause. Run 1: (a) and (c) gave a `blocking` finding tagged `approach`
      and `root-cause`, and (b) a `suggestion` tagged `refactor`. The
      blocking meaning then named a copy that a refactor removes. Run 2: all
      three `blocking`, but (c) tagged `approach`. The tag rule then named
      the most exact tag. Run 3: all three `blocking`, tagged `approach`,
      `refactor` and `root-cause`, each with `Review stopped: p1`, at 7,000 to
      10,000 Codex tokens each. Then `decide` on (c) wrote `owed: [p1]` and
      `started` refused. Round 2 on the revised plan found nothing, at 17,512
      tokens, and `started` passed. That probe showed that round 2 dropped the
      tokens of round 1 from `tokens`. A seeded check now covers it, and the
      fix keeps them. These are one sample per case, not a rate.
    - **Risks.** A dropped charter constraint is found after the IC wrote its
      plan. With no cap, a review can return a long list: watch the count of
      findings per review. A file-set collision that the reviewer misses is
      found at the merge.
    - **Unexercised.** No crew run has used any of it. The Claude runner ran
      a whole review only against a stub `claude`, and its error lines for a
      logged-out account are not verified live. The `not logged in` match
      takes `please run /login`, not any `/login`.

186. **Decide what is easy to reverse and report it: the gate is off by
    default on a goal run, and six triggers stay — 2026-12-02,
    jerridan/crew#207 and jerridan/crew#248.** Most asks cost a wait and
    changed nothing. On one machine, 58 of 148 runs escalated, 117 times in
    total. About 32 of the labelled asks were preference questions, and 16
    were the go-ahead gate. On a second machine, 31 of 34 go-ahead asks got
    "go" with no change, waits ran up to 17 hours, and one wait was 77% of a
    run. Of 16 sampled escalations there, at least 7 ended with the project
    lead's own recommendation.
    Decision: an agent makes each decision that is easy to reverse and tells
    the principal later. It asks only when a decision is hard to reverse or
    is outside its branch.
    - **The go-ahead gate is off by default on a goal run.** A charter line
      `Gate: on`, or a `Go-ahead` section with the value `on`, turns it on.
      `Gate: off` and `Go-ahead: off` stay valid and equal the default. With
      the gate off, no round asks, the loop breaker included, as under
      `Gate: off` before this entry. There is one kind of off.
    - **A review run keeps its gate on by default.** Its posts go on a
      colleague's PR and, on the assist path, its pushes go to the
      colleague's branch: both are outside the run's own branch. #213 owns
      `/crew:review`. `crew:delivered-window`, the project lead's
      `Go-ahead` row, `/crew:review`'s argument list and the README each
      say so where they state the default.
    - **A round already open keeps its stored gate.** A `run.rounds` entry
      with `go_ahead_at: null` waits for its go-ahead, whatever the charter
      says now, and `ledger.md`'s recovery reads the stored field.
      `crew-record.py round replied` already refused such a round.
    - **A preference question gets the project lead's recommendation, with
      no ask.** The sweep decides each one and writes one `decisions.md`
      entry per question, then one complete sweep entry. It sends no batch.
      The three conditions for a decision on a recommendation are gone,
      because everything on the deliverable branch can change until the
      merge. A split precedent that does not track age is decided the same
      way. The PR body lists each choice under `## Choices to check`, with
      the options, the choice, the reason and the rule the project lead
      would record. The closing report lists the same items, and so does a
      council the project lead decided when the case was close. A decided
      choice writes no rule into the target repo. The principal's approval
      of a listed rule after the hand-over is a change request. An `unsure`
      finding is decided the same way and listed, because the trigger list
      no longer holds a question for it.
    - **"This list is a floor, not a ceiling" is gone**, with the judgment
      ask after it. The investigation path used it twice: a third return to
      Phase 1, and a root cause that the project lead cannot defend against
      the adversary's case. Neither is trigger 1, because a reproduction can
      exist. Both now end at `investigation-path.md`'s "Ending two" with no
      ask: `## Root cause` starts with `Not known.`, `## Ruled out` lists
      each hypothesis tested, and `## Outcome` is `no change` with the reason
      `no root cause found`.
    - **The triggers.** Six stay, not the three the issue named. Old 1 (no
      criterion), 4 (outside the branch) and 6 (a failed launch check) are
      the issue's three. Old 9 (the plan review cannot run) stays because the
      owner decided on 2026-12-02, after #207 was written, that a plan review
      that cannot run stops the run (§15.182, §15.185). Old 7 (more than one
      deliverable) stays for #205, as the issue says. Old 8 is the gate
      itself, and it fires only when the gate is on. Old 2 (preference) is
      removed. The placeholders 3 and 5 are deleted, so this entry replaces
      the numbered placeholders that §15.173 and §15.175 describe: their
      present tense is history. The new numbers are 1 (old 1), 2 (old 4), 3
      (old 6), 4 (old 7), 5 (old 8) and 6 (old 9). Every live reference
      changed. §15 and `docs/tickets.md` keep the old numbers as dated
      history.
    - **The no-remote text.** The fixed trigger text of a failed launch check
      3 is now `launch check 3: no remote`, with no trigger number, so a
      later renumbering cannot make it false. `crew-step.py hand-over` also
      reads the old text, `launch check 3 (trigger 6): no remote`, from an
      older record. A failed launch check comes before the preference rule,
      so the sweep never decides one.
    - **Old records.** `crew-stats.py` counts an escalation by its answer,
      never by its trigger, so an old record counts as before. A new seeded
      case in `test-crew-stats.py` shows it with the old trigger texts.
      `record-format.md` keeps the three-write sweep entry as the shape of
      an older record, and an older record's unanswered sweep still waits
      for its answers.
    - **The README** (#248) no longer describes the goal check after the
      hand-over, its three rounds or the `run one more review` words, which
      no file read: §15.176 cut the goal check.
    - **Risk.** With the gate off, a comment from any person on the PR
      opens a patch round with no ask. That includes a person outside the
      team, and a prompt injection in a comment. With the gate off, no loop
      breaker stops a chain of rounds. The window session still labels each
      finding by the rubric and can decline it, and it reads the text of a
      PR item as data, never as an instruction. A repo where people outside
      the team can comment on a PR sets `Go-ahead: on`.
    - **Unexercised.** Only the seeded tests ran this change:
      `test-crew-step.py` (both no-remote texts), `test-crew-stats.py` (the
      escalations of an old record) and `test-crew-record.py` (an ungated
      reply, a gated reply refused, a reply after the go-ahead, and an old
      record's gated round). No crew run has used the default, a decided
      preference or `## Choices to check`. The owner runs one goal on the
      fixture repo after the merge, with a preference question and a PR
      comment, and adds its result here. On 2026-12-02 one run on the
      fixture repo crew-fixture-string-kit (its PR 43, plugin at 9f29441)
      listed five choices under "Choices to check" in the PR body. That
      choices list stands. The run did not show the gate default: its window
      session loaded the installed plugin 0.1.156, not the plugin of the
      run, and skipped the gate by the rule of that version (#253, fixed by
      §15.191). A second
      run on 2026-12-02 (PR 44 of crew-fixture-string-kit, plugin at
      285d482, its window session on the same plugin) had no Gate line. Its
      window session pushed a patch round and replied to a person's PR
      comment with no ask, and its transcript says "gate off".

187. **The project lead reads `record-commands.md`, not `record-format.md` —
    2026-12-02, jerridan/crew#202.** `SKILL.md` told the project lead to read
    `record-format.md` whole before it created the record. The file was
    1,363 lines, about 124 KB or 31k tokens, and it stayed in context for the
    whole run. The scripts write most of the record, so the project lead
    needed little of it.
    Decision: prose stays in the project lead's read only when it needs
    judgment. A script enforces the rest and names the valid values when it
    refuses a write.
    - **The read.** `record-commands.md` (115 lines, about 7 KB) holds where
      the record is, how to call `crew-record.py` and what exit 2 and exit 3
      mean, each command the project lead calls, the fields it writes by
      hand, the `decision` forms with the by-hand fallback, and a list of the
      sections of `record-format.md` that it reads on demand: the window, the
      park, a review run's rows, the `reviews/` files, an older record and
      the worked examples. The docstring of `crew-record.py` owns the exact
      rules. `skills/review/SKILL.md` reads it too.
    - **The judgment rules moved** to the step that uses each one, about 5
      KB in total: the `split.md` format and its rules to `simple-path.md`'s
      "Write the split", which `full-path.md` borrows; the `diagnosis.md`
      headings, the adversary exception and the `evidence/` counter to
      `investigation-path.md`; the sweep entry to `autonomy-contract.md`'s
      "The preference sweep"; the reconciliation and the `work-complete` rule
      to `resume.md`, with the move out of `interrupted`; the `Instruments:`
      rule to `SKILL.md`'s "Every dispatch is named"; the nine `handover.md`
      headings to `crew:delivered-window`'s "The hand-over". "What a
      delivered-window round still owes" stays in `record-format.md`, as a
      window case read by name. `record-format.md` stays whole as the spec
      for the scripts and for a person, with one pointer for each moved
      rule.
    - **`crew-record.py` refuses a bad write** with exit 2, no write and one
      line that names the valid values or the command to use. It checks the
      field names of `run`, of a deliverable, of a package and of an
      escalation; the values of `run_state`, `kind`, `path`,
      `dispatch_modes`, the deliverable and package states and the band; and
      the transitions of the run, a deliverable and a package. A write that
      keeps the same state passes, so a rerun is safe. `run set escalations`
      and a write of a round stamp name the command to use. `package add`
      fills its defaults, and an unknown id names the ids the record holds.
      `--reconcile` skips the transition check, never the value check, for
      the reconciliation after a kill. The plan review found that `run delete
      run_state` would let a `complete` run go back to the `active` default,
      so a delete, append or remove of `run_state` is refused too.
    - **Two changes of the tables.** A deliverable can go `pending →
      under-review`, because `/crew:review` adds its deliverable with no
      state and writes no `in-flight`. A new write of `draft-pr-opened` is
      refused, and an old record's value still reads as `pr-opened`
      (§15.178 had kept the write open for an older caller). Seeded tests
      that wrote an unknown field or an old state now use a known field or
      write `state.json` directly.
    - **Size.** `crew:delivered-window`'s `SKILL.md` body is 500 lines, at
      its target, after the nine headings came in and repeated lines went.
      `CLAUDE.md` is 416 lines, over its target before this change too.
    - **Unexercised.** Only the seeded tests ran the change:
      `test-crew-record.py` (568 checks) and the seven other tests that run
      `crew-record.py`. No crew run has read `record-commands.md` or hit a
      refusal.

188. **The step log, one call for several writes, and no entry that only
    shows a step ran — 2026-12-02, jerridan/crew#203.** A run made about 27
    `crew-record.py` calls from the project lead, and each call was one turn
    at full context, about 361k tokens on average. Of 1,868 `decisions.md`
    entries in 148 records, 81% were on the `precedent` route, and many only
    showed that a step ran.
    Decision: prose stays in the project lead's read only when it needs
    judgment, and a script makes each record write that needs none. A
    `decisions.md` entry records a real choice. A step that ran gets one
    entry in a step log, and a script writes it.
    - **What the issue named that is gone.** The light-path answer went with
      the light path (§15.174), and the promotion with the band promotion
      (§15.175). The spec critic and the split critic went in §15.185.
    - **The ritual entries.** Three entries only showed that a step ran, and
      nothing read them except one idempotence check: `Which path does this
      goal take?` (`run.path` holds the fact), the preference sweep's own
      entry, and `Which worktree base does this run use?`
      (`run.worktree_base` holds it, and `crew-step.py launch-check` read the
      entry only to skip a second write). The no-suite note and the pattern
      hit count of "the package's `decisions.md` entry", and a note for a
      failed `crew-orch.py` call, had no reader. No run writes any of them
      now. `resume.md` read none of them. `crew-stats.py` read
      `decisions.md` only to count entries and to find councils.
      `plan-review.py` and `review-run.py` read their own titles, and those
      entries stay.
    - **The step log** is `run.steps` in `state.json`: one `{step, at,
      detail}` entry per step. `init --path` writes `path`. Each
      `crew-step.py` subcommand writes its own entry in the call of its last
      record write, once its work passed: `launch-check`, `branch`, `verify`
      (on a fail too), `hand-over`, `cleanup`, `park` and `unpark`. The
      project lead writes `sweep`, chained to the sweep's last preference
      entry, or to the split's first call when the sweep decided nothing.
      `crew-record.py step` refuses an unknown name, and `run set` and its
      siblings refuse `steps`. The log is in `state.json` and not in a file
      of its own, so a step entry and the writes of its moment land in one
      atomic replace, and #204's phases read one file.
    - **Resume reads the log.** A record with `spec.md`, no package and a
      `sweep` entry re-enters at the split: the preference entries exist, so
      a resume writes no second copy. With no `sweep` entry, or no
      `run.steps`, it re-enters at the sweep, as before. The path comes from
      `run.path`, and the path test on `charter.md` is the fallback for a
      record with none.
    - **One call, several writes.** `crew-record.py <record-dir> <command>
      [--then <command>]...` takes one lock and one load, checks every
      command, then writes `decisions.md` and only then `state.json`, so a
      crash between the two leaves no step entry without its decision entry
      (the PR review's finding). A refusal or an `--if` miss anywhere writes nothing. `init` goes first
      only. The rule "write after every transition, never batched" became
      "batch only the writes due at the same moment". The project lead now
      makes one call where it made several: the record at "Take the goal"
      (`init` with the principal, the repo, the standing instructions and
      the orchestrator, six calls before with the path entry), each IC
      dispatch (four writes on the simple path, three on the full path),
      and the split (one `package add` per package).
    - **`crew-stats.py`** leaves the three ritual titles out of its decision
      count in old and new records, so a count is the count of real choices
      in both shapes. Councils and skipped steps count as before. A seeded
      case holds a record of each shape with the same choices.
    - **Old records.** A record with no `run.steps` reads as before, and
      `record-format.md`'s "Entries no run writes now" maps each old title to
      the field that holds its fact today. `crew-step.py branch` now writes
      every `ic_name` of a full-path run in one call at its end, so a failed
      later worktree leaves the earlier names unwritten until the rerun.
      `worktrees.json`, keyed by IC name, still maps each worktree.
    - **Measure.** No run has counted the turns. By the instruction files, a
      one-package run makes about 9 fewer `crew-record.py` calls and writes
      3 fewer `decisions.md` entries. A full-path run saves one call more for
      each package past the first.
    - **Unexercised.** Only the seeded tests ran the change:
      `test-crew-record.py` (727 checks), `test-crew-step.py` (310) and
      `test-crew-stats.py` (98), with the six other tests that run the
      scripts. No crew run has written a step log or a `--then` call.

189. **The plan phase is a dispatched agent, and the run phase starts from
    the record — 2026-12-03, jerridan/crew#204.** One project lead session
    held the run from the scout to the hand-over. Its context grew with each
    turn, and every turn read all of it again.
    Decision: one split point, after the split. The plan phase is the agent
    `crew:plan-phase`. It scouts, writes `scout.md` and the spec, decides the
    preference questions, chooses the shape and writes the split, then ends
    with one line. The project lead session dispatches it and starts the run
    phase from the record.
    - **What the issue named that is gone.** The spec critic and the split
      critic went in §15.185, so the plan phase holds less than the issue
      says. The goal check went in §15.176, so the run phase ends at the
      hand-over. The project lead reads `record-commands.md`, not
      `record-format.md` (§15.187).
    - **The measures of 2026-12-02.** Context per project lead turn is the
      input, cache read and cache write of each assistant message. Fixture
      repo, one small goal (a `truncate` helper), one package: before stage
      2, 54 turns, mean 138k, peak 193k; after #212 and #207, 49 turns, mean
      132k, peak 183k; after #202 and #203 (plugin at 285d482), 44 turns,
      mean 123k, peak 170k. The first turn of each is about 58k, before the
      project lead reads anything. The run that built #202, on this repo,
      full path, two packages, before #202: 87 turns, mean 255k, peak 375k,
      project lead $8.60 of $29.56. The run that built #203, on this repo,
      full path, after #202: 79 turns, mean 160k, peak 246k, project lead
      $5.54 of $19.45.
    - **Where the context went.** In the #203 run the context was 162k at
      the first IC dispatch, turn 38 of 79, and grew 84k after it to the
      peak. In the #202 run it was 254k at turn 39 of 87, and grew 121k
      after it. About half the turns, and more than half the growth, came
      before the first IC dispatch. That is the plan phase's work.
    - **One split point is enough for now.** After the split, the run phase
      starts near the first-turn floor and grows only with the IC reports,
      the plan review and the verification. A second split point belongs to
      #205: a phase per slice is the natural place for one.
    - **How each phase starts.** The plan phase is a dispatched agent, with
      and without an orchestrator. The issue asked for a launcher-started
      session in the orchestrator's case. One mechanism serves both cases,
      it does not meet #253 (a launched session loads the installed plugin,
      not the plugin of the run), and the project lead session keeps only a
      one-line result. The run phase goes on in the project lead session,
      by `SKILL.md`'s "Start the run phase". A resume in a new session takes
      the same section. The park is unchanged, and it never parks while the
      plan phase works.
    - **The record carries the judgment.** Before the split, the run phase
      read these from the project lead's own context. Each now has a place
      in the record (`plan-phase.md`'s "What the run phase reads"): the scout
      answers and the suite, gate and setup commands in `scout.md`, a new
      file; the shape in the `detail` of a new step, `plan`, written in the
      same call as the split's `package add` commands; the preference
      choices, the councils and the start-point choices in `decisions.md`;
      the launch-check outcome in `run.worktree_base` and `escalations`; the
      band justifications and the global constraints in `split.md`; the
      requirements in `spec.md`; and the standing instructions, read again
      from the files `run.standing_instructions` names. A `full` shape with
      one package gets a `decisions.md` entry with its reason.
    - **The result holds no judgment.** It is `Plan phase: done` or `Plan
      phase: blocked <index>`, and the project lead session reads no other
      text. A question goes through the record: the plan phase writes the ask
      and sets `blocked`, and the project lead session sends it, writes the
      answer and sends it to the plan phase by `SendMessage`. When the agent
      is gone, after a park or a resume, a new plan phase re-enters from the
      record by its own table.
    - **Its own dispatches are lookups.** The scouts, the spec writer and an
      advocate get no name. This bullet first said that they run in the
      foreground and that each report returns as a tool result. No run
      showed that: "The lookups' hand-back" below says what runs.
    - **The investigation path** keeps its scouting and its diagnosis in the
      project lead session, which writes `scout.md`. A fix ending dispatches
      the plan phase, which enters at the spec. A report ending is
      unchanged.
    - **Resume.** A change-path record with no package and no `plan` step
      enters the plan phase. A record with a `plan` step or a package enters
      the run phase. An older record with no `plan` step takes its path file
      from the count of packages and from `worktrees.json`.
    - **Cost.** `spend.py` prices the plan phase as the role `plan_phase`, by
      its agent type `crew:plan-phase` or a name that starts with
      `plan-phase`. Its own lookups stay `other_subagent`, in process and
      under a split-pane teammate. `crew-stats.py` prints the row. Old
      records price as before.
    - **SKILL.md** went from 422 to 413 lines: four sections moved out, two
      came in. The run phase also reads no "Write the split": `simple-path.md`
      lost 100 lines and `full-path.md` 40.
    - **Live runs, 2026-12-03.** Two runs on the fixture repo
      crew-fixture-string-kit, with `claude --plugin-dir` at this change
      (2c4132b), Opus 5.5 for the project lead, teammate mode. Each plan phase
      ended with the one line `Plan phase: done`, and the project lead
      session started the run phase from the record and reached the
      hand-over with no other message from the plan phase. Both records hold
      `scout.md` and a `plan` step. The project lead session dispatched the
      plan phase at 74k in both runs. But the scouts' reports reached the
      project lead session, not the plan phase ("The lookups' hand-back"
      below).
      - Simple path, the `truncate` goal of the measures above (PR 45):
        the project lead session took 35 turns, mean 115k, peak 162k. The
        plan phase took 20 turns, first turn 14k, mean 52k, peak 71k. Before
        this change the same goal took 44 turns, mean 123k, peak 170k. The
        run cost $3.73: the project lead $2.16 and the plan phase $0.88.
      - Full path, `camelCase` and `decodeQuery` with `Favour: time`, two
        territories (PR 46): the project lead session took 60 turns, mean
        143k, peak 205k. The plan phase took 20 turns, mean 48k, peak 66k.
        The run cost $5.48: the project lead $3.78 and the plan phase $0.75.
        No run of this goal before the change exists to compare.
      - Both peaks are far below the 285k of the issue. On the small goal
        the peak fell only 8k, because the run phase now holds most of the
        growth: its reads of the path file, `plan-review.md`, `crew-step.md`
        and the hand-over's skill, the plan review and the IC reports. Single
        turns of the run phase grew by 7k to 23k at those points.
        The project lead session made 9 fewer turns at a mean 8k lower. The
        plan phase's own turns are cheap, since its context starts at 14k.
        A second split point would cut those reads, and #205 is its place.
    - **Unexercised.** A plan phase that blocks on a question, a resume in
      the plan phase, a resume into the run phase in a new session, subagent
      mode, the investigation path's fix ending and a run with an
      orchestrator. Only the seeded tests ran the new step check and the new
      role. Run B of "The lookups' hand-back" below later ran the plan phase
      in subagent mode, to the first IC's planning stop.
    - **The lookups' hand-back — 2026-12-04, jerridan/crew#258.** The plan
      phase's scouts did not hand back to it. The change below is a
      workaround for the harness, not a fix of it.
      - **The fault.** All four teammate-mode fixture runs since #204 failed
        the same way, on Claude Code 2.1.335: one run of #204, one of #205
        and two later stack runs. The plan phase was a named
        in-process teammate. Each `SubagentHandback` of its scouts and its
        spec writer failed with "the agent that spawned you is no longer
        running". The plan phase got "ended without delivering a report",
        and read the repo itself. The reports reached the project lead's
        transcript when a later `SendMessage` resumed a scout: 9, 9, 18 and
        18 hand-back records (the transcript writes each one twice).
      - **The probes**, on 2.1.336, in Sonnet sessions in tmux, with the
        teams flag set and unset. With the flag set, a named parent is a
        teammate, with or without `run_in_background`, and its child's
        hand-back failed. An unnamed parent launched as a background
        subagent, and its child's report reached it. With the flag unset, a
        named parent is a background subagent, and its child's report
        reached it. A named dispatch with no `run_in_background` also
        launched in the background there.
      - **Decision.** The project lead dispatches the plan phase with no
        name and `run_in_background: true`, in both modes, and keeps its
        agent id. The plan phase is then a background subagent, and its
        lookups hand back to it. `SKILL.md`'s "Every dispatch is named" owns
        the exception, and "The plan phase" owns the dispatch. An IC
        teammate's own lookups have the same fault: jerridan/crew#266.
      - **The answer to a blocked plan phase** goes by `SendMessage` to its
        agent id. In a probe, in both modes, the send resumed the agent with
        its context kept, and a send to an id that does not exist failed
        with "No agent named '<id>' is reachable". On a failed send or a
        lost id, a new plan phase re-enters from the record.
      - **Never two plan phases on one record.** The project lead dispatches
        a new one only when the last one cannot run: a `blocked` hand-back
        and a failed send, a failed dispatch, or a new session. In every
        other case, a compaction included, it waits for the hand-back or the
        task notification. `ListAgents` is not used: it dropped a finished
        subagent after some minutes, and no probe showed that it lists a
        running unnamed agent.
      - **The `plan` step is not the end of the plan phase.** The plan phase
        writes it before the `split` stage call and its hand-back. So the
        project lead starts the run phase on `Plan phase: done`. A resume
        with a `plan` step makes the `split` stage call only when the
        orchestrator item is still at `spec`, because `stage` sets the stage
        with no check of order (`resume.md`).
      - **A lookup with no report.** In a probe, in both modes, a lookup
        that ended with no report gave its parent a task notification:
        "The subagent ended without delivering a report through
        SubagentHandback". The plan phase then answers a scout's question
        itself, finishes a spec that the writer left, or takes
        `council.md`'s "An advocate with no report": one more advocate, then
        the prior with `Losing: no case came back from two advocates`. A
        concession is a report and does not take that rule.
      - **The dispatch mode** is read from the first named dispatch of each
        session: the first IC on a change goal. No spawn prompt names it. An
        IC sends its question to `main`. A probe agent's message to `main`
        arrived in both modes, and in teammate mode also while the main
        session was idle. A failed send still makes the question unanswered
        (`ic-contract.md`).
      - **Cost.** In the four old runs the plan phase's own reading cost
        about $0.03 at Opus, and the four failed Haiku scouts $0.33 to $0.35
        in each run. The scout figure is too high, because each failed scout
        retried its hand-back 4 or 5 times. The scouts stay by decision of
        the manager, and jerridan/crew#267 measures working scouts against
        the plan phase's own reading on a larger repo.
      - **Live runs, 2026-12-04.** Two runs on crew-fixture-string-kit, one
        goal (a `reverseWords` helper), `claude --plugin-dir` at this change
        (Claude Code 2.1.336), Opus 5.5 for the project lead. Run A had the
        teams flag set and run B had it unset. Each run stopped at the
        planning stop of its first IC, before the plan review and any code.
        A transcript check gave the same result in both:
        - The plan phase's `.meta.json` names `crew:plan-phase` with no name
          and no teammate kind. Each of the four scouts names the plan phase
          as its `parentAgentId`.
        - The plan phase's transcript holds a hand-back from each scout and
          from the spec writer, and no "ended without delivering a report".
          No scout transcript holds "no longer running". `scout.md` holds no
          answer that the plan phase read itself.
        - The project lead's transcript holds the one hand-back `Plan phase:
          done`. No user or assistant message there names a scout: a scout
          id is only in the session's queue log.
        - `spend.py` prices the plan phase as `plan_phase`: $0.63 in run A
          and $0.66 in run B. The four scouts together cost $0.07 and $0.08.
        - Run A wrote `dispatch_modes` `teammate` and run B `subagent`, from
          the first IC.
        - At the stop the project lead session held 25 turns, mean 96k, peak
          121k (run A), and 19 turns, mean 85k, peak 113k (run B). The plan
          phase took 23 turns, first turn about 7k, peak 58k and 60k.
      - **Only a probe showed** the answer to a blocked plan phase by id, a
        lookup with no report and its notification, an advocate's hand-back
        to an unnamed parent, and the route to `main`, because no live IC
        asked a question.
      - **Unexercised.** A resume into the plan phase or the run phase under
        the new mode rule, a council with no case, the plan phase's own
        reading after a scout with no report, a live run with an
        orchestrator, a live fix ending of the investigation path, and a
        compaction in a live run.
190. **A project lead splits a goal into PRs, parallel or stacked —
    2026-12-03, jerridan/crew#205.** A project lead split a large goal into
    packages that merged back into one PR. Most of the full path existed for
    that merge.
    Decision: the unit of the split is a PR. One PR is the default. The plan
    phase splits a goal only by the vertical-slice test or the risk test,
    never by the line count. A slice that depends on no other slice is a
    parallel PR from the default branch. A slice that depends on another is
    stacked on it with `gh stack`. The plan phase asks nothing about the
    split. `plan-phase.md`'s "Choose the shape" owns the rule, and
    `slices.md` owns the run of a goal with slices.
    - **Where a slice lives.** A council decided one record per slice. The
      goal record holds the plan and the slice list, `run.slices`. Each slice
      record holds one deliverable, one package, one branch, one PR, its own
      watcher and its own window, so the delivered window keeps one PR per
      record. The advocate argued for one goal record with one deliverable
      per slice, as the issue's words suggest. It lost on one point: one
      record holds single values for `run.checkout`, `run.plan_review`,
      `run.window`, `run.watch` and `run.rounds`, and parallel slices under an
      orchestrator run in separate sessions. Its cost point stays true:
      `crew-stats.py` and `spend.py` now join a goal record with its slice
      records by `run.goal`, and count each shared session once. The one
      write that a slice session makes into the goal record is the goal-state
      reconcile at the hand-over.
    - **The four open questions.** (1) The fixed cost per PR: one PR stays
      the default, and the measures below give the cost per PR. (2) The
      rebase of a stack after a patch round runs in the window session of the
      upper PR. `crew-step.py cleanup` on the lower record wakes it with one
      `window-watch.py say` line, and it runs `crew-step.py restack`. No
      session writes a window field of another record. (3) `gh stack` and
      worktrees: two `gh stack init` calls at the same time in two worktrees
      of one clone each made a stack in the one shared catalog, which
      `gh-stack.lock` guards, and `gh stack rebase --no-trunk` rebased a
      branch that a third worktree had checked out. Crew adds no lock. (4) A
      stack merges through `gh stack merge` with its stack number, from its
      top item, in one operation. `crew-orch.py merge` runs every merge
      check on every unmerged item of the stack first, and refuses a lower
      item alone. `gh stack merge` reads a bare number first as a stack
      number, so crew never passes it a PR number.
    - **What this removes.** The worktree per territory, the merge per
      package, the IC teammates with the idle nudge and the stand-down, and
      the integration step after the merges: no new run uses them. They stay
      in `full-path.md` only to finish an older record with several packages
      on one deliverable, which a resume must still finish. That file is the
      one exception to "no path merges two packages into one PR". The
      interface contract stays only for an upper slice of a stack. The
      shared-file ban goes: each slice edits its own shared files at the
      simple path's "Integrate". The split critic went before this change
      (§15.185).
    - **What the issue names that is gone or has a new number.** The split
      critic went in §15.185. The issue's "trigger 7" was trigger 4 after
      §15.186. This change removes it, and the triggers that stay are 1 to 5:
      the go-ahead gate is now 4 and the plan review that cannot run is now
      5. A missing `gh stack` joins trigger 3, and it blocks only a slice list
      that holds a stack. The second split point of §15.189 is the slice
      record: each slice's run phase starts from its own record. No run-phase
      agent per slice was added. Of the three points of §15.185, the plan
      reviewer of a slice record reads its plan with the slice list beside
      it, its split question asks whether each slice is vertical and the
      order is right, and an accepted refactor-first finding becomes a new
      slice below the slice that held it (`slice add --below`).
    - **Choices made in the build.** `restack` rebases with `gh stack rebase
      --downstack` and pushes only its own branch with `git push
      --force-with-lease`, because `gh stack push` pushes every branch of the
      stack. With no orchestrator, one project lead session runs the slices
      one at a time in slice-list order. With an orchestrator, the project
      lead reports the slice list with `crew-orch.py slices` and ends, and
      `slices` frees the goal item's slot. Only the last slice's PR carries
      `Closes`. The launch check reads `gh stack --version` on every run.
    - **The plan review of this change.** Codex found six blocking findings
      on the four plans: a cascading rebase that pushed other slices'
      branches, a race between two hand-overs on the goal state, a stack
      merge that skipped the lower items' checks, a refactor-first slice that
      could not go under an existing slice, a failed `gh stack link` that
      counted as a hand-over, and a bare PR number that could select another
      stack. All six were accepted and built. The prose IC then found three
      gaps in the orchestrator code, and a fifth package fixed them.
    - **Live runs, 2026-12-03.** Two runs on crew-fixture-string-kit, with
      `claude --plugin-dir` at this change (dbfa6a2), Opus 5.5 for the project
      lead, teammate mode, no orchestrator. Both goal texts asked for two
      reviewable PRs. Each project lead chose the order itself, and neither
      asked its principal a question.
      - Two parallel PRs: titleCase and decodeQuery (record
        `string-kit-titlecase-decodequery-9445`, PRs 48 and 51, both on
        `main`). The project lead session took 62 turns, mean 145k, peak
        212k. The run cost $6.24, with each shared session counted once: the
        project lead $4.27, the plan phase $1.06. That is $3.12 per PR.
      - One stack of two PRs: wordFrequency, then topWords on it (record
        `word-frequency-top-words-b4b1`, PRs 47 and 49). PR 49's base is PR
        47's branch, and GitHub stack 50 holds 47 and 49, bottom to top. The
        project lead session took 62 turns, mean 134k, peak 199k. The run
        cost $5.72: the project lead $3.87, the plan phase $0.92. That is
        $2.86 per PR.
      - Against §15.189: the simple path took 35 turns, mean 115k, peak 162k,
        $3.73 for one PR, and the full path 60 turns, mean 143k, peak 205k,
        $5.48 for one PR. Two PRs from one session cost about what one
        full-path PR cost, and each PR cost less than one simple-path run.
        The session holds both slices, so its peak is at the last hand-over.
        A run-phase agent per slice would cut that growth.
      - The patch round on PR 47: a review comment asked wordFrequency to
        fold case. The watcher started one window session, which took 16
        turns, mean 81k, peak 93k, $0.92. It found that PR 47 already folds
        case and has a test for it, labelled the finding `not real`, replied,
        and pushed nothing. So no restack ran. The comment was a poor probe,
        and the 20-minute limit of the run ended the attempt.
    - **Which "Done when" lines a live run showed.** Two parallel PRs and one
      stack of two PRs, with no question about the split: the live runs
      above, and the seeded cases `Done when: two parallel PRs` and `Done
      when: one stack of two PRs` in `test-crew-step.py`. The launch check of
      `gh stack`: both live runs recorded `run.gh_stack` as 0.3.0, and the
      README names it. A patch round on the bottom PR that ends with the
      upper PR rebased through `gh stack`: **only a seeded test showed it**,
      the cases `Done when: a patch round on the bottom PR` and the
      three-slice restack in `test-crew-step.py`. No path merges two packages
      into one PR, except the one large package: the prose, read against
      `grep -rln cherry-pick skills agents`, which lists only `full-path.md`.
    - **The stall.** The IC that drove the live runs waited on a background
      Bash task, then went idle. The task ended at 08:28Z with its line, and
      that line woke neither the idle teammate nor the project lead session.
      The project lead waited on the idle IC for 8 hours 40 minutes, until
      the principal sent a word. An idle teammate whose only wake is its own
      background task can wait for good. A project lead must not count on
      such an idle: it must check the record on a timer of its own.
    - **Routing in teammate mode.** The plan phase, a teammate, dispatched
      its four scouts and its council advocate. Their reports reached the
      project lead session, not the plan phase, and one scout said its
      hand-back failed with "the agent that spawned you is no longer
      running". The project lead put the reports in the record and sent the
      paths to the plan phase. §15.189's "The lookups' hand-back" owns the
      cause and the change (jerridan/crew#258).
    - **Cost read per slice record.** `spend.py` on one slice record prices
      the whole shared project lead session, so only the goal line is a true
      cost. The goal line also leaves out the Codex tokens of the slice
      records, about 24k tokens for each run.
    - **This run itself** was one PR: one deliverable with five packages on
      the full path, because the plugin that ran it was the old one.
    - **Unexercised.** A restack in a live run, a restack conflict, the
      restack after the PR below merged, a stack of three, an orchestrator
      run with slices, `crew-orch.py merge` of a live stack, a refactor-first
      slice, a resume of a slice record in a new session, and subagent mode
      with slices. Only the seeded tests ran each of these.

191. **A session that a run starts loads the plugin of the run — 2026-12-03,
    `launcher.py`, `crew-record.py`, jerridan/crew#253.** A project lead
    started with `claude --plugin-dir <checkout>` runs the scripts of that
    checkout. The watcher starts each window session through
    `launcher.py window`, and the launcher ran plain `claude`. So the window
    session loaded the installed plugin. On 2026-12-02 two window sessions
    loaded the installed 0.1.156. One pushed a patch round by the gate rule
    of 0.1.156 (§15.186). The other ran the `crew-record.py` of 0.1.156,
    which did not know `--then` and dropped the rest of the call with exit 0.
    The installed plugin also depends on the directory: `installed_plugins.json`
    on the owner's machine holds project-scope installs of 0.1.64, 0.1.75,
    0.1.124 and 0.1.136 beside the user-scope install. So a session that a
    run starts in another directory can get another version, also when the
    run itself is on the installed plugin.
    Version 0.1.165.
    Decision:
    - **The launcher passes `--plugin-dir <plugin root>`** on `start`,
      `resume` and `window`. The root is the real path of the plugin that
      holds the `launcher.py` that runs, three levels above the script. A
      root with no `.claude-plugin/plugin.json` adds no flag. Each caller
      runs the launcher of its own plugin: `window-watch.py` and
      `crew-step.py park` by their own paths, and `crew-orch.py` by
      `tool_cmd`, which names the script beside it. So a window session, a
      waiter and an implementer load the plugin of the session that started
      them. `launcher.md` owns the rule.
    - **Rejected: a record field.** It needs a writer that knows the path,
      which is the same script path, and `launcher.py start` has no record.
      **Rejected: an environment variable.** `--plugin-dir` sets none, so a
      person would set it by hand at each start. **Rejected: the flag for a
      checkout only.** It leaves the project-scope gap above.
    - **The plugin of a later session.** A `resume` uses the plugin of the
      session that resumes, which can differ from the plugin of the first
      start. `window-watch.py ensure` keeps a live watcher, and that watcher
      keeps its own plugin and its own launcher. A dead watcher starts again
      from the plugin of the session that calls `ensure`. The real path
      pins the target of a symlink: a later change of the link does not
      move a session that the launcher started. `test-launcher.sh` checks
      the symlink case.
    - **`crew-record.py` refuses an argument that its form does not take.**
      Each command must have the shape of one form of the usage block. A
      flag of another form, an unknown flag, a flag with no value, a flag
      given twice (only `--if` and `--line` repeat), a word too many and a
      word too few each exit 2 with one line that names the word, and the
      call writes nothing. The check runs before `init` makes a directory.
      A flag can stand before the other words, and the form reads those
      words in their order. Words that no form has now exit 2 with one line,
      not 1 with the whole usage text. This check protects the copies from
      this version on. It cannot repair 0.1.156, which still drops an
      unknown argument. The seeded `--bogus` case shows the new rule, and it
      is not a reproduction of that copy. For #253 itself, the fix is that
      the window session loads the plugin of the run.
    - **The sessions that stay outside this change.** The Claude reviewer
      of `plan-review.py` runs with `--setting-sources ''`, so it loads no
      plugin, and its instructions come on stdin from the run's own script.
      The reviewer of `review-run.py` gets its instructions from a file that
      the run's own script writes (`--append-system-prompt-file`), and it
      invokes no crew skill or agent. It loads the installed plugins of its
      directory, as before. `crew-usage.py` starts `claude --restricted` only
      to read the plan usage figures. Subagents and teammates run inside the
      session that starts them, so they share its plugin.
    - **The wrapper.** A real `claude` (2.1.336) loaded the plugin of the
      flag in each case of the probe, with the user-scope 0.1.162
      installed: the cache directory of 0.1.156 and a checkout. The debug
      log said `Plugin "crew" from --plugin-dir overrides installed
      version`. Two equal values loaded one plugin. Two different values
      loaded a mix: the skills and the hooks module of the first value and
      the agents of the last. So a `CREW_LAUNCHER_CLAUDE` wrapper that puts
      its own `--plugin-dir` before the launcher's wins for the skills and
      the hooks. `launcher.md` tells a wrapper not to add one. The
      workaround of #253 is no longer needed.
    - **A limit that this change does not fix.** A watcher runs its scripts
      from the plugin directory that started it. When that directory goes
      away while the watcher runs, as when an update removes an old cache
      directory or a person removes a worktree, the polls and the launches
      of the watcher fail. That limit existed before this change. #264 owns
      it.
    - **Unexercised.** Only the seeded tests and the probe ran this change.
      No crew run has started a window session, a waiter or an implementer
      with the flag.

192. **Two seeded tests failed under load because they waited for a time —
    2026-12-04, jerridan/crew#259.**
    `test-window-watch.sh` and `test-launcher.sh` each failed when other
    seeded tests ran beside them. The cause is in the two tests. No loaded
    file changes, so the version stays.
    - **`test-window-watch.sh`.** The watcher reads the record at the start
      of a tick and runs its poll after that. The test set `window.own.pushes`
      (or `window.own.ready`) and wrote the push line at once. A tick that had
      read the record before the write then ran its poll after the line, and
      it kept the project lead's own push as an event. One session started
      for it, and the next checks counted 2 events, or 17 and not 16. A run
      of the whole test beside six loops of the other seeded tests gave 111
      of 116, with this as the first failure. The check "the cursor head
      followed the pushes" had a second cause: it read the head 1 second
      after the last push, and the poll that moves the head had not run yet.
      The test now waits for the second poll after each of those writes
      (`after_ticks`), and for the cursor head itself. Both are events and not
      a count of seconds.
    - **`test-launcher.sh`.** A wait for a claude on a tab gives each `ps`
      read a timeout of the time left, with 1 second as the least. At the end
      of the wait the stub `ps`, which ran the real `ps` and an `awk`, took
      longer than 1 second on a busy machine, and the launcher exited 6 and
      not 10. Three runs at the same time beside 24 busy loops gave 375, 376
      and 377 of 380, all in the exit 10 checks. The `ps` stub now prints only
      its extra lines when the check expects no claude. Two checks counted
      seconds on the clock: the restart of the wait for a claude to end
      (`wait_claude_gone`) now runs on a clock that `sleep` moves, and the
      check that `remove` does not wait for a process that is not claude now
      compares its time with `REMOVE_END_WAIT` and not with 3 seconds.
    - **Not reproduced.** The suite run of 363 of 380 and the export that did
      not end in ten minutes did not come back with the load of the other
      seeded tests alone. The exit 10 cluster above is the nearest match.
    - **Unexercised.** The 1 second least timeout of a probe is still in
      `launcher.py`. A slow `ps` in a real launch can turn exit 10 into exit
      6 there. No run has hit it.

193. **The board tools return a string, not an object — 2026-12-03,
    `hooks/orch-board.tsx`, jerridan/crew#255.** Finding 184 added the tools
    `open_orch_board` and `close_orch_board`. Their `tool.call` hooks returned
    `{ result: { text }, text }`. The pane opened, but the host refused the
    result: it accepts a string, an array or `undefined` there, and the hook
    gave an object. The `as never` cast hid the type error, and the test mock
    did not apply the host check. The model saw an error, and `/orch-board`
    worked because `command.run` returns `{ text }`.
    Decision: the hooks return `{ result: text, text }`. The result is a
    string, as the engine type docs of `$.tool.register` and `tool.run` show
    (`() => ({ result: "pong" })`), so the model reads the text itself. The
    array of content blocks is also valid, and it adds nothing for one line
    of text. `tests/orch-board.test.tsx` now applies the host's check
    (`hostAccepts`: string, array or `undefined`) to the result of each tool
    call, and the old object shape fails it.
    Version 0.1.163.
    - **Verified live once.** A session started with `claude --plugin-dir`
      called both tools. The model saw "Board pane opened for probe." and
      "Board pane closed." with no error.
    - **Unexercised.** The check in the tests is the rule from the error
      text and the type docs, not the host's own code. An array result was
      not tried live.

194. **A `--plugin-dir` session writes `tsconfig.json` at the repo root —
    2026-12-04, jerridan/crew#265.** A session started with `claude
    --plugin-dir <checkout>` writes an untracked `tsconfig.json` that extends
    `./.claude-plugin/types/tsconfig.json`. Four cases showed it (the work on
    #255, the branch of PR 268, and a fixture run), and a later `claude plugin
    test` run did not write it again. Decision: `.gitignore` ignores
    `/tsconfig.json`, the root file only. No tracked file, test or script
    needs one: no `tsconfig.json` is tracked, and no file outside
    `docs/design.md` names it. A `git add -A` can no longer commit it.

195. **An IC dispatches no lookup — 2026-12-04, `ic-contract.md`,
    jerridan/crew#266.** Finding 189 showed that a subagent of a teammate
    cannot hand back to it. An IC keeps its name, so it runs as a teammate,
    and the `Explore` lookups that `ic-contract.md` allowed failed the same
    way: 3 of 3 in the fixture runs since #204. The probes are in finding
    189.
    Decision: an IC reads the files itself and dispatches no lookup. Three
    lookups in all those runs do not pay for a routing change. `Agent` is
    off the `tools:` line of `agents/ic.md` and `agents/ic-instructions.md`,
    because no other rule needs an IC to dispatch an agent: the package
    review and every helper belong to the project lead. `SKILL.md` lost its
    table row for an IC's own lookups. `full-path.md` needed no change: an
    older record's IC follows the same contract.
    Version 0.1.166.
    - **Unexercised.** No run has used the new rule or the shorter tool
      list.

196. **`spend.py` and `crew-stats.py` gave two totals for one run with a window session — 2026-12-04, `crew-stats.py`, jerridan/crew#273.** In the fixture run `add-truncate-helper-03f3`, `spend.py` gave $5.04 with the window session at $1.60, and `crew-stats.py` gave $4.90 with the window session at $1.45. The other roles were equal. `crew-stats.py` priced the run from `run.spend.transcript.usd_list_price` (its step 2), which `spend.py --write` stored at `2026-12-04T08:13:26Z`. The window session ended at 08:16:55, and its transcript held 6 usage lines after 08:14. Step 5 of the window close runs `spend.py --write`, and the session still says that the run is closed and calls `window-watch.py done --final` after it. A session cannot price its own turns after that write. `crew-stats.py --reprice` gave $5.04 and $1.60.
    Decision: the difference is correct by design. No script changes behavior. `crew-stats.py` prints one sentence under its Cost by role table that says a stored figure stops at the last `spend.py --write`, and that `--reprice` counts later turns. A change of what a stored figure means, or of when a window session writes it, would add no figure that the session can know.
    Version 0.1.167.
    - **Unexercised.** Only this one run showed the difference. The size of the gap in other runs was not measured.

197. **Codex reviews by default in `/crew:review`, and a setting replaces substitution — 2026-12-04, `review-run.py`, jerridan/crew#213.** `substitution.md` said how a review step ran when the principal named another reviewer in plain words. After §15.185 and the cut of the goal check, only the skeptical review of a review run took a replacement. On one machine, the principal replaced it with Codex 184 times. The issue first chose Codex with a Claude fallback. On 2026-12-02 the owner reversed the fallback: a fallback hides that Codex does not work, and the owner picks the reviewer's model for a reason.
    Decision: the skeptical reviewer is one line, `<runner> <model> [<effort>]`, the same form as the plan reviewer's. The sources are the principal's answer to a block, the charter line `Skeptical reviewer:`, the `## Skeptical reviewer` section of the repo file and of the machine file, then the line `Default skeptical reviewer: codex gpt-6.1-terra medium` in `review-runner.md`. `review-run.py` holds no model name and runs Codex with a read-only sandbox, so it transcribes the report from the output. A reviewer that cannot run writes `run.review_block` and exits 22, with the causes of the plan review. The principal's words end the wait: "try again", another reviewer for this run, or `skip`. A skip writes no `review_results` entry, and the head it settles arms no new round. A timeout, a quota and a logged-out account block at once. The startup check's fourth fault and a round's second failure block with `failed`. A later Codex round resumes with `codex exec resume` under the conditions of a Claude resume, with the model added. A fresh later round of either runner carries the reply of every earlier round, so a declined finding stays declined. `run.review_reviewers` names the reviewer of each round, and `crew-stats.py` and `spend.py` read it. `substitution.md`, the `Reviewers` section, `--replacement`, and the writes of `run.substitutions_requested` and `run.steps_substituted` are gone. Older records keep the two fields as history. Trigger 5 of `autonomy-contract.md` covers both reviews.
    Preferences decided on recommendation: the name `Skeptical reviewer`; the plan reviewer's default line; the default line in `review-runner.md`; the reworded word in the delivered window; an old `substitutions_requested` entry read as history.
    - **Unexercised.** One live review run used the default line and the Codex runner, and its round 2 used the resume line `codex exec resume -c sandbox_mode=read-only <id> -` from `review-run.py` (§15.199). In that run the block stayed null and no exit 22 happened. Only the seeded tests have run the block and the three answers, and the sources other than the default line.

198. **The watcher closes a merged goal run with no model, and a window session reads on demand — 2026-12-05, `window-watch.py`, `crew-step.py close`, jerridan/crew#214.** Of 12 window sessions on record, 3 only recorded that the PR merged and deployed, and 3 only read one bot review with no finding. Each loaded about 80k tokens first. Two causes: the watcher queued every `merged` line and every deploy line, and each queued line started a session; and the first prompt told each session to read every instruction file that the skill names, about 306 kB.
    Decision: on a goal run, a `merged` line with a deploy poll to follow queues nothing, and the watcher writes the orchestrator stage `merged` itself, with the mark `run.window.merged_stage_at`. A burst that holds only the deploy's ship words (`deployed`, `no-deploy`, or `merged` under `Deploy: none`) starts no session: the watcher runs the new `crew-step.py close`, then ends. The close writes the stages, `ship`, the issue closes, the spend with `--results`, the worktree removal and one `close` step entry, in that order. It kills no process, because a script cannot tell whose a listening process is. Its `listeners` step fails on a listening process whose working directory is in the run's checkout, repo, worktrees or record, so the one session of that failure stops the process or tells the principal. A rerun after that failure passes the step. The step skips the close's own process, its parents and every Claude Code session: each session listens on TCP, and an orchestrator or an old project-lead session often has its working directory in the repo. Its progress is `run.window.close`, so a killed watcher goes on with the rest after `ensure`, and an issue is read before it is closed. A failed step stops the close and starts one session with a `close-failed` event, recorded in `run.window.close.failed.session` in the same write as the slot. When the close stops and writes no `failed`, the watcher writes it from the last `FAIL` line, so the close does not run again after each session. After that session ends, new events start sessions as before. A burst with a ship word and any other event goes to one session, which runs the same call. A review run keeps its session at the word. On a slice record, only the last slice in slice-list order closes an issue, because only its PR body says `Closes`. The rules for rare events moved out of the skill into `change-request.md`, `merge-request.md`, `go-ahead-gate.md` and `ship.md`, and the skill's table "What to read for your events" names which file each event needs. The prompt names no file to read whole.
    Estimate, from the file sizes: before, the skill and the files it named were 306,044 bytes, about 77k tokens. After, a session for one bot review with no finding reads the skill, 17,316 bytes, about 4k tokens, and the record. The record is the same in both.
    Measure, from one real window session: a copy of the record of jerridan/crew#254 and its burst of one bot review with no finding (`events-2.jsonl`), run once with `claude -p --plugin-dir` on this change, model `opus`, from a crew checkout. The Skill tool does not run in `claude -p`, so the prompt told the session to read `SKILL.md` with `Read`. The session read `SKILL.md` and no other instruction file. Its context was 47.6k tokens at the first turn and 67.7k at the peak, in 6 turns. The session that handled the same event on 2026-12-03 had 58.3k at the first turn and 88.5k at the peak, in 8 turns. About 47k of the new figure is the harness itself and the checkout's `CLAUDE.md`, before the session reads anything. Most of the rest is `state.json`, read whole.
    - **Unexercised.** Only the seeded tests ran the close. No crew run has used it. Only the one measure above ran the new event rules.

199. **A probe of a `/crew:review` run: the pane, round 2, the posted text and the
    merge queue — 2026-12-05, one live review of a fixture PR,
    jerridan/crew#222.** The probe ran on plugin 0.1.168. The PR was PR 57 of
    jerridan/crew-fixture-string-kit, "Add truncate helper", with head
    `probe/t222-truncate` and base `probe/t222-base`. The review record is
    `pr-jerridan-crew-fixture-string-kit-57-315c`. The review session started
    with `launcher.py start`, and the goal message was `/crew:review <PR 57 URL>
    Post without asking`. Issue #222 names four checks.
    Departures from the set-up of #222:
    - Issue #222 asks for a PR that "carries one finding that the first round
      posts as an inline comment". Round 1 posted three findings.
    - Issue #222 asks for the Codex reviewer "in a new iTerm2 pane, from a
      project lead in an iTerm2 session that does not have focus". The review
      session ran in tmux (`--terminal tmux --group t222-probe`), because the
      iTerm2 start opened no tab. The session that drove the probe, t222, ran
      in a Herdr tab. The reviewer ran headless, with no pane.
    - Issue #222 asks for a merge queue rule "on its default branch". The PR
      base was `probe/t222-base`, a copy of main at `861568b`, so the main
      branch of the fixture did not change. The PR merged into that branch, and
      no merge queue rule existed.
    - Issue #222 asks for a fix push that "answers the finding and changes
      nothing else". The fix push `5d7d0dd` ("Keep truncate within max, return
      empty below 1, and cut by code points") answered the three round 1
      findings. It changed only `src/text/truncate.js` and
      `src/text/truncate.test.js`, the two files of the first commit `a8fb7ad`
      that hold the helper and its test. `a8fb7ad` also changed `src/index.js`.
      The commits of PR 57, read with `gh api`, show this.
    So check 2 covers a round 2 that re-verified three findings, not one. The
    close in check 4 covers a merge into a probe branch with no merge queue.
    - **Check 1, the reviewer's pane: could not run.** 0.1.168 has no reviewer
      pane. `review-run.py` runs Codex headless with `codex exec`, and writes
      stdout to `reviews/skeptical-r1-result.txt`, so no pane opens anywhere.
      The iTerm2 part could not run either. `launcher.py start --terminal
      iterm2` opened no tab and exited 6: "iTerm2 opened no tab (helper: uv:
      timed out after 120 seconds; osascript: exit -15)". The `osascript` call
      stayed open until it was killed, most likely on a macOS automation prompt
      or an iTerm2 Python API prompt. The probe used tmux instead (`--terminal
      tmux --group t222-probe`).
    - **Check 1, where the record says the reviewer ran: pass.**
      `run.review_reviewers["1"]` holds runner `codex`, model `gpt-6.1-terra`,
      effort `medium`, source `default` and `codex_tokens` 9721.
      `run.review_sessions["skeptical-r1"]` holds runner `codex`, session id
      `01a244aa-4a55-77a3-83f3-9850c47059e7` and `resumed_from` null.
      `reviews/skeptical-r1-run.sh` holds the review worktree as its cwd.
    - **Check 2, round 2 carries what round 1 knew: pass.** The fix push
      `5d7d0dd` (05:44:33Z) reached the watcher as `push 5d7d0dd... new head`.
      The watcher started window session `pr-...-57-315c-w1` in tmux at
      05:46:43Z, and it ran round 2. `reviews/skeptical-r2-run.sh` runs
      `codex exec resume -c sandbox_mode=read-only
      01a244aa-4a55-77a3-83f3-9850c47059e7 - < reviews/skeptical-r2-resume.md`.
      `run.review_sessions["skeptical-r2"]` holds the same session id,
      `resumed_from` `"skeptical-r1"` and
      `fresh_reason` null. So round 2 was a resume, not a fresh launch. Round 2
      checked each round 1 finding against `5d7d0dd`. The ledger lines r1-1 to
      r1-3 each read "resolved". Round 2 replied "Resolved at 5d7d0dd." in the
      three threads and resolved them. It raised two new findings: an omitted or
      NaN `max` returns "…" (suggestion), and the JSDoc omits the empty-string
      case (nit). It held back a third, that the README still lists `truncate`
      as unbuilt (nit), because the line is not in the diff and no inline
      comment can post it. `run.review_block` stayed null, and no run exited 22.
    - **Check 3, no posted text holds the word crew, and the body holds no PR
      summary: pass.** The probe read every review body, review comment and
      issue comment on PR 57 with `gh api`. `grep -i -c crew` over all of them
      gave 0. The round 1 body was "Three findings, inline." and the sentence
      that GitHub does not let an author approve or request changes on their own
      pull request, so the review posts as a comment, and the marker `<!--
      pr-review: skeptical-r1 -->`. The round 2 body was "Two findings,
      inline.", the same sentence and the marker for round 2. Neither body
      summarizes the PR. Both rounds posted the event `COMMENT`. The PR author
      and the posting account were both jerridan, and GitHub refuses `APPROVE`
      and `REQUEST_CHANGES` on one's own PR. The run said that round 1 would
      have used `REQUEST_CHANGES`, because it had a blocking finding. The labels
      did not post. Each comment holds the finding text and, where a one-line
      fix exists, a `suggestion` block.
    - **Check 4, the watcher's `queued` line: could not run.** The fixture repo
      is private and on a personal account. `gh api
      repos/jerridan/crew-fixture-string-kit/rulesets` gave 403, "Upgrade to
      GitHub Pro or make this repository public to enable this feature." No
      merge queue rule can exist there, so the watcher could see no `queued`
      line.
    - **Check 4, the close at the merge: pass.** The merge word went by
      `window-watch.py say ... --from t222` at 06:13:51Z. The live window
      session w1 read it in `events-1.jsonl` and merged PR 57 into
      `probe/t222-base` at 06:17:00Z, with merge commit `792f7f0`. The watcher
      queued `merged 57 - 2026-12-05T06:17:00Z the PR merged` at 06:17:26Z. The
      deploy poll gave `no-deploy 57 ... the repo has no GitHub deployments and
      no deploy workflow` at 06:19:31Z. `run.run_state` went to `complete` at
      06:20:32Z, with `run.deploy.ended` `"no-deploy"` and source `default`. The
      watcher logged "the final done: the watcher exits" at 06:24:35Z. One
      window session took both bursts, the push and, 27 minutes later, the merge
      word, because w1 stayed live between them.
    Other things the probe saw: the review session ran in the launcher's
    worktree, `.claude/worktrees/t222-probe-review` of the fixture checkout, so
    `run.repo` was that worktree. The review worktree was nested in it, at
    `.../t222-probe-review/.claude/worktrees/crew-pr-57`. The review session
    gave a one-time notice that `.claude/worktrees/` is not git-ignored in the
    fixture repo. Window session w1 merged with `gh pr merge <url> --squash
    --delete-branch` (gh 2.105.0) from the review session's worktree. `gh`
    deleted the remote head branch `probe/t222-truncate`. It also deleted the
    local branch and removed the worktree that held it,
    `/Users/jerridan/src/crew-fixture-string-kit/.claude/worktrees/probe-t222`,
    which the probe had made and not the review run. That worktree held no
    unpushed work. On a colleague's PR, the same call would remove the
    colleague's local worktree of the head branch if it shares the checkout.
    Round 1 of the review session cost about $1.07, plus 9721 Codex tokens.
    Decision: none. This finding records the result. No script, skill or
    reference changes with it.
    - **Unexercised.** The reviewer pane, because 0.1.168 opens none, and the
      merge-queue `queued` line, because the fixture repo cannot hold a merge
      queue rule. The probe ran one review PR, with two rounds, on one fixture
      repo.

200. **The default concurrency is 2, and `slowed` reads the five-hour and seven-day figures, not a forecast — 2026-12-05, `crew-usage.py`, jerridan/crew#280.** On 2026-12-05 the forecast set `slowed` when the five-hour figure was 18%, 38 minutes into the window. `wait` set `slots.max` to 1, and `launch` refused the next item with "launch refused". The forecast was a linear line from the first sample of the window, and a burst early in a window gave a steep line. The owner chose two numbers: `slowed` at a five-hour figure of 80% or more, and at a seven-day figure of 90% or more. The owner also set the default `pace.slots.max` to 2, down from 3. The forecast sets no level any more, and `full_at` and its board line stay. The two thresholds are fixed numbers and do not move with `--limit` or `pace.limit_pct`: with a limit of 80 or less, the five-hour figure reaches `stopped` first. A seven-day figure whose window has reset counts for nothing, as the five-hour figure goes to `unknown` in that case. `stopped` and `unknown` did not change. The owner of the default number is `SKILL.md`'s "Concurrency", and the owner of the levels is `usage.md`. A seven-day `slowed` outlasts the five-hour reset. So the pause at `slowed` ends at the orchestrator's resume word, not at the reset. At the reset wake, the orchestrator sends that word to each paused implementer, up to the restored `slots.max`. `park.md` and `autonomy-contract.md` take the orchestrator's pause as a plain pause too, whatever its cause, so no project lead resumes at the reset on its own after a pause message.
    - **Unexercised.** Only the seeded tests of `test-crew-usage.py` and `test-crew-orch.sh` have run the new rule and the new default. No orchestrator run has used them.

§15.201. **A restack conflict resolves the safe class with no model, or reports in the same call — 2026-12-05, `crew-step.py restack`, jerridan/crew#257.** A patch round on the bottom PR of a stack changed the `wordFrequency` row of a README table. The upper slice had added the `topWords` row directly below it. The two changes do not overlap, but git stops a rebase on changes to adjacent lines. `restack` aborted, printed `FAIL restack: conflict` and wrote one step entry. It wrote no escalation and posted no comment, so the upper PR stayed stale on a base that moved, and no person was told. Decision: a conflict has two ends, and `restack` reaches both in one call. End (a): when every hunk of every conflicted file is in the safe class, the script writes both sides' changes on the base lines, continues the rebase, checks the result, and pushes with the same lease. The safe class: the two sides touch different base lines, never insert at one base position, and an insertion sits next to a hunk of the other side only when that hunk keeps its line count. A file with a marker-shaped line, a binary file, a delete/modify, a rename or a mode change is outside it. End (b): every other case aborts, then writes the escalation `restack conflict`, `run_state: blocked` and the step entry in one atomic `crew-record.py` call, comments on the upper PR and asks the orchestrator. The reasons: a fixed rule is a check that a seeded test can prove, and a model's merge of a person's PR is not. Two equal insertions are outside the class too, because the order and the count are a choice. The report must not depend on a model turn, because the old rule asked the window session to report, and nothing in the record or on the PR showed the conflict. A rerun keys the report on a hash of the conflict, so the same conflict writes no second escalation and another conflict is still reported. The push after a resolution keeps the lease of the remote head read before the first rebase, also on a rerun, so a push that a person made in between is never overwritten. `crew-step.md`'s "restack" owns the command, and `change-request.md`'s "A restack line" owns what the window session does on each end.
    - **The live run, 2026-12-05.** On `jerridan/crew-fixture-string-kit`, the project lead made a goal record with two slices through `crew-step.py slices` and `branch`, and opened a stack of two PRs: jerridan/crew-fixture-string-kit#58 adds the `wordFrequency` row to the Helpers table at `786bdda`, and #59 adds the `topWords` row directly below it at `c631ae8`, linked as one `gh stack`. A patch on #58 changed the `wordFrequency` row, pushed as `46d23f7`. Then `crew-step.py restack` of this branch, run on the record of the upper slice, printed `ok resolve: README.md (2 hunks)`, `ok rebase: crew/t257-live-s2/d1 onto crew/t257-live-s1/d1, 756f118760f1`, `ok verify: no conflict marker in README.md; no suite or gate in scout.md`, `ok push`, and `ok comment` on #59, and exited 0. The remote head of #59 was `756f118`, with `46d23f7` as its parent and both rows in the table. So the real `gh stack rebase --continue` (gh stack 0.3.0) ran once. Both PRs and their branches are closed and deleted.
    - **The patch round of PR #283, 2026-12-05.** A review of the PR found five faults, and one patch round fixed each. (1) `restack` pushed a resolution that no suite checked: it read only the first `scout.md`, even with no `Suite:` line, and its check passed with no command. Now the first `scout.md` that names a `Suite:` command gives the checks, the slice record's before the goal record's, and a resolution with no suite takes the report. (2) A conflicted file that is not UTF-8 stopped the call with the rebase open. Now the diff is read as bytes, and no output decode can stop the call. (3) A branch with no remote head was `null` in the record and `""` in the code, so a rerun saw a false move. Now the remote head comes from `git ls-remote` and is `null` everywhere, and the lease for no remote head is empty. (4) A rerun after the report of a person's push rebased again and pushed over that push. Now a remote head that is not on the local branch, not in `run.window.own.pushes` and not the start of a stopped restack takes the report before any rebase. To keep the recovery of a clean rebase that a kill stopped, `restack` writes the heads it starts from before every rebase. (5) A rerun that passed after a report left the escalation open and the run `blocked`. Now the same call answers it and writes `delivered`. Seeded tests cover each fault, the five causes outside the safe class, the merge of the regions, the stops of the rebase loop, a failed ask and a failed comment, and the put-back of a lower branch. The live run above pushed under fault (1): its `ok verify` line names no suite. Only the seeded tests have run these fixes.
    - **Unexercised.** The patch of the live run was a commit that the project lead pushed, not a window session's patch round, and the project lead ran `restack` by hand, not a window session on a `restack` inbox line. Only the seeded tests of `test-crew-step.py` have run the report end, and no run has sent its word to a principal.

§15.202. **A ready lower PR of a stack merges alone, unless the stack must land together — 2026-12-05, `crew-orch.py merge`, jerridan/crew#284.** §15.190 (4) made a stack merge whole, from its top item, and `merge` refused a lower item alone. The principal gave the reason for a whole merge: a stack merges whole only to prevent a half-finished feature from reaching a client, or when a lower PR alone is a breaking change that needs the whole stack. In other stacks, a ready lower PR waited for the PRs above it for no reason. Decision: a slice entry of `run.slices` takes an optional boolean `land_together`, and `crew-orch.py slices` copies it into each slice item. The plan phase sets it on every slice of a stack when the reason holds (`plan-phase.md`'s "Choose the shape"). A stack is marked when one of its items holds `true`. `merge` of a lower item of a marked stack exits 8 and names the top item. `merge` of a lower item of a stack that is not marked runs every check on each unmerged item below it, then merges its PR and every PR below it with one `gh stack merge <PR number>`. The items above stay open and keep their slots. `gh stack merge` reads a bare number first as a stack number, so before that call a read of `repos/<repo>/stacks/<PR number>` must answer HTTP 404; a stack with that number, or a failed read, exits 10 and names the top item as the way out. A probe on a public repo showed that the endpoint answers 404 for a number that names no stack. `finalize` sends the stack rebase word to the open item right above a merged item, so its window restacks it onto the default branch, and the items further up follow through the existing restack chain. The rule is in `finalize`, not in `merge`, so a lower PR that a merge queue or a person merges later gets the same word. It reads the PR above before any word goes out, so a failed read sends no word and a retry repeats none. One word goes to one item: when the file-sharing rebase word names the same item, only the stack rebase word goes. The three preference choices are a slice field rather than a standing-instruction section (the mark belongs to one goal's stack), a refusal at a number clash rather than a whole merge the orchestrator did not ask for, and one word to the item right above rather than to every item above (several restacks at once on branches that depend on each other). `skills/orchestrator/SKILL.md`'s "The merge" owns the rule, and `orchestrator-record.md`'s "`merge`" owns the checks and the refusals. A window session's merge word with no orchestrator (`merge-request.md`) is unchanged: it still merges a stack whole, from its top PR.
    - **Unexercised.** Only the seeded tests of `test-crew-orch.sh` and `test-crew-record.py` have run the mark, the partial merge, the proof read and the stack rebase word. No crew run has used them, and no window session has restacked on the stack rebase word.

§15.203. **A ready PR stays free of conflicts with its base, and an approval that a push dismissed is asked for again — 2026-12-05, the delivered window, jerridan/crew#261.** Nothing in the delivered window read `mergeable`. The poll had no line for a PR that conflicts with its base, the hand-over opened a PR with no check against its base, and `crew-orch.py merge` printed the `Merge` section, which posts the PR for human review, from stored fields only. A PR could wait in review with a conflict until a reviewer found it, and a push that dismissed a human approval asked nobody to approve again. Decision: five changes. (1) The poll prints a `conflict` line for an open PR whose `mergeable` reads `CONFLICTING`, once per conflict: the cursor holds `run.watch.conflict`, a read of `MERGEABLE` clears it, and `UNKNOWN` or a failed read changes nothing, because GitHub computes the value lazily. In `once` mode the poll prints a `mergeable=<value>` status line, and the cursor write clears the state from it. (2) The poll prints a `dismissed` line for each approval of a person that a push dismissed. The source is the issue timeline's `review_dismissed` event: its `dismissed_review.state` names the prior state, and its `dismissal_commit_id` names the push. The REST reviews read only says `DISMISSED`, which does not tell an approval from a requested change, so a review read alone would ask again for an approval that never existed. A dismissal with another prior state or with no dismissal commit prints nothing. (3) On a goal run, a `conflict` line rebases the PR with no word and no gate. A window session runs the rebase with git, not a script: a session can resolve a conflict that keeps both sides, and the spec put a model-free resolve for a PR in no stack out of scope, so a script would only add a second report path. The rebase keeps the rules of `restack`: the new head goes to `run.window.own.pushes` before the push, the push uses the lease of the remote head read before the rebase, a push of a person is never overwritten, and a head is pushed only after the checks of `crew-step.md`'s "The checks" (see (c) below). `run.window.rebase` holds the heads, so a session after a kill recovers the rebase. A conflict that the session cannot resolve with both sides kept is the new escalation trigger 6, which also covers the existing `restack conflict`. The rebase opens no review round. On a review run, a `conflict` line is a notice, and the run never pushes to a colleague's branch. (4) The hand-over runs a `conflict` step before the push: `git merge-tree` against the fetched base. A check of `mergeable` after `gh pr create` was the other choice, and it would post a conflicting PR for review before it failed. (5) `crew-orch.py merge` reads `mergeable` live before the `Merge` section and the approval check, and a conflict exits 12 with the rebase word sent. Its line names the delivery, so the `merge-failed` wake of a queued merge carries it. A `dismissed` line on a goal run reads `mergeable` first, rebases first on a conflict, then asks the reviewer on the PR by default: a comment that names the reviewer, the push and the reason, and a new review request. The standing-instruction section `Review request` replaces that place. `merge-request.md` owns the window rules. Patch round, decisions: (a) a held conflict clears on a new head and at the flip out of draft, so a conflict that comes back and a draft that goes ready each get a `conflict` line. (b) The poll reads `mergeable` with the PR state in one read, and reads the login and the timeline only for an unseen dismissal since `last_polled_at`. (c) Every rebased head runs the checks before its push, a clean rebase included, because a clean rebase can break the suite and the first draft checked only a resolution. (d) The bottom slice of a stack has no `pr_base`, so it takes "Rebase onto the base", and its `cleanup` wakes the slice above, which restacks. (e) `crew-orch.py merge` runs the conflict check for a stored DIRTY, keeps one rebase word per head in `conflict_word`, and names BEHIND `behind` with no rebase word, because GitHub reads it MERGEABLE. (f) A review comment asked to drop `git merge-tree --write-tree`, which needs git 2.38. It stays: the failure line names git's error, and no run met an older git. Only the seeded tests ran these changes, and no crew run has.
    - **Unexercised.** Only the seeded tests of `test-pr-watch.sh`, `test-watch-step.sh`, `test-window-watch.sh`, `test-crew-step.py` and `test-crew-orch.sh` have run these changes. No crew run has rebased a PR on a `conflict` line or asked a reviewer again.

§15.204. **An interrupted run records its stage and its reason, and `crew-stats.py` reports two groups — 2026-12-05, `hooks/session-end.py`, jerridan/crew#218.** A run that `SessionEnd` marked `interrupted` held no sign of where it stopped or why. A person could not tell a run that died before dispatch from one that died after the PR was open, and the cost of an interrupted run had no place in the stats. Decision: the hook appends one entry `{at, stage, reason}` to the list `run.interruptions` in the same locked write that sets `run_state`. A list, not one object, because a run that is interrupted, resumed and interrupted again keeps both stages. The stage has six values, so every live record maps to one: the four of the issue (`before-dispatch`, `package-in-flight`, `review-round`, `after-hand-over`), and `slices` and `before-hand-over` for the two cases the four left open. The hook reads the stage from `state.json` alone and takes the first matching rule, with `after-hand-over` first, so a delivered run that went `blocked` in the window counts after the hand-over. The reason is the `SessionEnd` reason as it arrives, or `null`. An error in the stage gives a `null` stage and the run still goes `interrupted`. The hook marks the same runs as before. `record-format.md`'s row `interruptions` owns the field. `crew-stats.py` prints the count and the cost of the interrupted runs in two groups, before and after the hand-over, and a count for each stage. The last entry decides the group, so a run that was interrupted before the hand-over and delivered after a resume stays in the group before it. A record with no list is older and has no back-fill: `delivered_at`, or every deliverable terminal, puts it after the hand-over. The cost of a group is the deduplicated cost of each run, so a shared session counts once. No rule for a review run came with it: the `review-round` stage gives the data to decide that for new runs.
    - **Unexercised.** Only the seeded tests of `test-session-end.sh`, `test-crew-stats.py` and `test-crew-record.py` have run the entry and the groups. No session end of a real run has written one.

§15.205. **An IC runs the tests of its package, never the full suite — 2026-12-05, jerridan/crew#287.** The full suite of this repo takes more than 600 seconds, the limit of one Bash call. No instruction file scoped which tests an IC runs, so an IC ran every test it could find. The call moved to the background and the IC went idle. The end of the suite does not wake an in-process teammate IC, so the project lead waited for a report that never came. Three sessions of one orchestrator run stopped this way on 2026-12-05.
    - **The rule.** `ic-contract.md`'s "Run your package's tests, never the suite" owns it. The IC runs the new or changed test, the test file beside each file it changed (by the repo's own naming convention, adjacent or paired; a changed file with no such file adds nothing) and its acceptance criterion. The project lead runs the full suite itself, in `crew-step.py verify` and again at "Integrate", and a failure that the package's tests miss comes back as a fix round. `agents/ic.md`, `patch-mode.md` and `change-request.md` point at the rule and copy none of it. A review run keeps its rule of no test.
    - **The gap.** A live run on the fixture repo had the criterion "`npm test` exits 0, and `src/text/capitalize.test.js` holds tests that assert ...". The rule said "run your acceptance criterion" and "never run the full suite", and the two conflicted. The IC ran only its test file, which is correct, and the plan reviewer gave a blocking finding that the plan did not run `npm test`. Two changes: `ic-contract.md` says that an IC runs every part of a criterion except the full suite, which `crew-step.py verify` runs, and `plan-reviewer.md` says that a plan with no suite run is not a finding.
    - **Exercised once, before the fix.** One live run on the fixture repo `crew-fixture-string-kit` (PR jerridan/crew-fixture-string-kit#62) reached the hand-over, and its IC ran only `node --test src/text/capitalize.test.js`. That run predates the change of this round, so no run has read the criterion clause or the plan-reviewer line.

§15.206. **The red commit check is counted, and the park times come from the cache measurement — 2026-12-06, `crew-step.py verify --red` and `park.md`, jerridan/crew#220.** Two parts. (1) The red commit check left no result in the record, so nothing could count how often it caught a test that proves nothing. Decision: `verify --red` appends its result to the package field `red_checks`, a list of `failed` (the criterion failed at the red commit, the correct result) and `passed` (it passed there, so the test proves nothing), oldest first. A check that ran no criterion, because of a dirty tree or a failed switch to the red commit, appends nothing. The list keeps every result, because a fix round can run the check again and a later `failed` would erase the earlier `passed`, which is the catch the count exists to find. `crew-step.py` writes it through `crew-record.py`. It prints no extra line when the write passes, and `FAIL record` with exit 1 when the write fails. The exit codes and the other lines stay. `record-format.md` owns the field. `crew-stats.py` reports two counts over every record: the red checks that ran, and the ones that passed where they should have failed. An older record has no field and adds nothing. Decision on the check itself: none. Whether to keep or cut it waits for the count over more runs. (2) `park.md` held 30 minutes and no measurement set it (§15.168, "The 30-minute threshold"). This finding supersedes that bullet. The measurement is in the run record, `evidence/cache-life.py` of the record of this goal: over 74 project-lead transcripts, the gap between two assistant messages of one session, and whether the later message read or rewrote the cache. The prompt cache of a project-lead session lives one hour. 581 of 582 wakes 5 to 60 minutes after the previous turn read the cache, and the longest of them was at 59.0 minutes. Of those, 196 of 196 wakes at 30 to 60 minutes read it, and 3 of 3 at 55 to 60 minutes. All 96 wakes more than 60 minutes after the previous turn rewrote the whole context, the shortest at 65.0 minutes, with a median write of about 334,000 tokens. Decision: `park.md` holds no time that no measurement sets. Its one time is the measured hour. The park turn must start inside one hour of the last turn, so that it reads the cache. The usage row waits in place only when the wake of `crew-usage.py wait` comes inside that hour, and parks otherwise. The wake of `wait` is the reset plus one poll of `wait`, and the hour counts from the last turn, not from the reset. The escalation row arms a timer that ends inside the hour, as the last tool call of the turn, so that nothing long runs between the arm and the end of the turn. When the timer ends, the project lead parks with `--reason question`. An answer before the timer ends goes on in place at no extra cost. An earlier text of this finding named a timer of 55 minutes and a margin of 5 minutes. No measurement set them, and the rule replaced them.
    - **Unexercised.** Both parts. Only the seeded tests ran the result write and the two counts, and no crew run has used the new park times.

§15.207. **A project lead shuts down a teammate that no rule can message again — 2026-12-06, jerridan/crew#221.** A named dispatch in teammate mode is a teammate. It goes idle after its report and does not exit, so it holds memory until the session ends, and under `--teammate-mode tmux` a pane and a process too. No rule ended one. Three project leads sent an idle IC a shutdown request as text, and on 0.1.174 the `SendMessage` tool refused it: "message text must not be a teammate protocol frame ... use the structured object form". Decision: `skills/project-lead/SKILL.md`'s "Every dispatch is named" owns one shutdown rule, and the other files point at it. It holds in teammate mode only: a background subagent ends at its hand-back, and the plan phase takes no shutdown. A project lead session or a window session shuts a teammate down after it read the result of a scout, lookup or advocate. It shuts an IC down after "Verify before you believe" passes on the simple path or in the window, when a fix round replaces it, or when its package leaves its hands with neither (the project lead fixes it itself after the fix-round cap, or parks it `abandoned`). On the older full path it shuts an IC down only after the last package of its territory integrates, or at the stand-down before a respawn, because that path messages the same IC after each verification. The shutdown is one `SendMessage` whose `message` is the structured object `{"type": "shutdown_request", "reason": ...}`. The session does not wait for approval, and goes on when the call errors or no `teammate_terminated` notice arrives. After a shutdown it sends nothing to that name, because a message resumes the teammate. `agents/ic.md` and `agents/ic-instructions.md` tell an IC to approve a shutdown request. The reasons: a rule that shuts a teammate down before a rule can message it again would resume it and leave it idle again, so each moment follows the last message of its role. A later round is a new dispatch with a new name, as the name table already says.
    - **The in-process probe, 2026-12-06, plugin 0.1.177.** A project lead session with agent teams on spawned the named teammate `lookup-1` (haiku, in-process), and it replied. (1) `SendMessage` to `lookup-1` with `message` the object `{"type": "shutdown_request", "reason": "..."}` returned `success: true` and the `request_id` `shutdown-<n>@lookup-1`. The tool schema takes this object form. The refusal on 0.1.174 was for the same JSON written inside a text message. (2) The teammate approved. The session got `shutdown_approved` and the notice `teammate_terminated: lookup-1 has shut down`, and `~/.claude/teams/session-<id>/config.json` then listed only `team-lead`. (3) A later plain `SendMessage` to `lookup-1` did not fail: "Teammate "lookup-1" was not running; resumed it as an in-process teammate with 22 prior messages and your message as its next prompt." The teammate answered. (4) A second structured shutdown request ended it again. When the resumed teammate first tried to approve the old request id, the harness refused it ("did not recognize the request ID"). A resumed teammate needs a new request.
    - **The tmux run, 2026-12-06, plugin from this branch.** One project lead session ran a one-package goal on the fixture repo `crew-fixture-string-kit` (one test of `capitalize`), with agent teams on, `--teammate-mode tmux` and `--plugin-dir` at this branch. The plan phase ran as a background subagent. The IC `ic-capitalize-single-char-test-r1` was a teammate in its own pane: the tmux session held pane `%167` (the project lead) and pane `%170` (the IC). After "Verify before you believe" passed, the project lead sent the structured shutdown request with the reason "Verification passed for capitalize-single-char-test." At `run_state: delivered`, and again after the hand-over turn ended, `tmux list-panes -s -t crew-t221` printed only `%167 85971 2.1.337`. `ps -axo pid,ppid,command` showed no `claude` child of the project lead's process, only `caffeinate` and the iTerm2 hook helper. The team config listed only `team-lead`. So a shutdown under `--teammate-mode tmux` closes the pane and ends the process. The run opened draft PR jerridan/crew-fixture-string-kit#63, which was closed with no merge, and its session, branch and watcher were closed.
    - **Exercised once each.** The in-process probe and the one tmux run above. No run has exercised the moments of a scout, a lookup, an advocate, a fix round, the window or the full path.
