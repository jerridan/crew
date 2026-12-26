# Band rubric

This file decides what a package or a council gets for its band: the model.
"What a band skips" says that no band changes which review steps run.

**A band sets a model, never an effort, and a spawn-time `model` overrides an
agent's frontmatter.** `reasoning_effort` cannot travel that way — a teammate
inherits the project lead's effort. Do not add an effort column to
this rubric. This file is the only place a spawn-time model is chosen.

## Bands

| Band | Model | The package looks like |
|---|---|---|
| **standard** | **sonnet** | **Default.** |
| deep | opus | A new interface others depend on. A concurrency, security, migration, or data-shape change. Or the project lead had to *interpret* the acceptance criterion rather than read it off the charter. |

A package has one of two bands, and its band never changes. An older record can
carry the value `light`; read it as `standard`.

## Haiku runs only an agent whose tools need no approval

Auto mode is not supported for Haiku
(https://code.claude.com/docs/en/permission-modes). A Haiku agent's calls
that need approval — `Bash`, `Write`, or `Edit` — fall back to a prompt in
the project lead's session, and a run nobody watches stalls on the first one.
`Read`, `Glob` and `Grep` inside the repo are approved without a prompt in
the normal case.

Today `crew:scout` is the only agent built from `Read`, `Glob` and `Grep`
alone, so it is the only agent Haiku runs. Every IC, instruction IC
and advocate carries `Bash`, `Write`, or `Edit`, and takes
`sonnet` as its floor.

## Observable inputs

Answer these from the package's file set and acceptance criterion before you
assign a band:

- Does the package define a new interface that other packages depend on?
- Is this a concurrency, security, migration, or data-shape change?
- Did the project lead have to interpret the acceptance criterion, rather than
  read it directly off the charter?

Any "yes" is a signal toward `deep`.

## Rules

- Assign `standard` by default.
- Assigning `deep` requires a written justification in `split.md`. An
  unjustified `deep` assignment is a defect.
- **Size never changes who does the work.** A one-line change is a package
  like any other. It takes a band from the rules above, and an IC does it.
- **A band never changes.** No package moves up a band after a failure. A
  failure earns a fix round, and after the second round you fix the package
  yourself or hand over with the failure named (`simple-path.md`'s "Fix
  rounds").
- **An `environment` block is yours to fix.** The project lead fixes the
  environment or performs the blocked action itself — `ic-contract.md`'s
  `BLOCKED` row owns the two causes.
- **On an older full-path record, a territory runs at the band of the
  package it starts on**, and keeps that model for every package the same IC
  carries, whatever those packages' own bands say. A `deep` first package therefore puts the whole
  territory on opus, and the context the IC keeps is what pays for it. Order
  the territory's packages with that in mind. The
  IC respawns at the new package's band only when `full-path.md`'s "The
  territory's next package" says to respawn.

## What a band skips

**No band skips a review step.** The plan review runs on every package's plan,
at either band (`plan-review.md`'s "When the plan review runs").

## Reviewers take their own model

A band is for a **package**. The plan review and the skeptical review of a
review run are not packages, and neither of them gets a band. The plan
review's model comes from the `Plan reviewer` setting (`plan-review.md`'s "The
reviewer"), never from a band. Reviewing a plan at the package's band is the
easy mistake: it reads like consistency and it quietly downgrades the check.

## The orchestrator's dispatches

This section is the only place that chooses a model for a dispatch of the
orchestrator (`skills/orchestrator/SKILL.md`). A spawn-time `model` is
always given, except for a design item ("The designer").

| Dispatch | Model | Why |
|---|---|---|
| A read-only lookup (`crew:scout`, `Explore`) | `haiku` | its tools are `Read`, `Glob` and `Grep`, which need no approval (see above) |
| The brief check: the brief and the whole diff in one file, and the deviations back | `sonnet` | it compares a diff with a brief, and that takes judgment |
| A subagent item, by the band its work would get | `standard`: `sonnet`. `deep`: `opus` | the band rules above apply to its work as to a package |
| A subagent item whose tools are `Read`, `Glob` and `Grep` alone | `haiku` | no tool of it needs approval |

A subagent item with `Bash`, `Write` or `Edit` never gets `haiku`. The
principal can name a model for an item, and the principal's word wins.

## The plan phase

The plan phase runs at the project lead's own model: it makes the run's spec
and split. Pass that model as the spawn-time `model`. `agents/plan-phase.md`
names none. The plan phase is not a package and takes no band.

## The designer

`crew:designer` takes no spawn-time model and no effort: its definition holds
both. It is not a package and takes no band.

## Council model rules

- The advocate of a council runs **sonnet**.
- **Sonnet is the floor.** Haiku produces weak cases, which corrupts the
  adjudication.
- Raise the advocate to **opus** when the decision belongs to a `deep`-band
  package.

`agents/council-advocate.md` carries `model: sonnet` as that default; the
`opus` case is a spawn-time override, passed on the advocate dispatch.
