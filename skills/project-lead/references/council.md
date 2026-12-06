# Council

This file owns the council: when you convene one, the one form it takes, how
you adjudicate, and its entry in `decisions.md`. Read it when a council
starts. A run that convenes none reads none of it.

A council is adversarial advocacy with one judge. You hold a position, one
advocate argues against it, and you decide. It is not a poll. Agreement
between agents built on the same base model measures shared priors, not
correctness, which is why you assign the opposing position instead of asking
for an opinion.

## When a council starts

`autonomy-contract.md`'s "Routing" sends a question here when the repo does
not settle it and it is hard to reverse: a data model, a public interface, a
service boundary or a cross-cutting pattern.

A council is not for these:

- **A question the repo settles.** Route it to `precedent` and record the
  citation. An instruction, a prior decision from this run, or repo precedent
  each end the question.
- **A preference question.** It goes to the sweep in `autonomy-contract.md`,
  which decides it on your recommendation.
  Never debate what the principal wants.
- **A choice that is easy to reverse.** Decide it, and make it a fix round
  later if it was wrong.

**The council is discretionary.** If you are confident, answer the question
and record why. If you are unsure and the choice is hard to reverse, convene a
council. You are not obliged to convene one for a question you can already
answer.

**An inline answer is a `precedent` entry.** You may answer a question inline
only when you can cite why every alternative is implausible. Write it with
`decision precedent`, with that citation. Never write an inline answer with
`Route: council`. An answer with no citation is not confidence, and it goes to
a council.

## The one form

1. **Write your prior first.** Put your answer and your confidence in it on
   the `Prior:` line of the entry's first write, with `--pending`, before you
   dispatch. An answer written after the advocate reports is a reaction, not a
   prior, and nobody can compare it with the adjudication later. When a second
   answer is live, name it in the prior.
2. **Dispatch one `crew:council-advocate` to argue the opposite.** Give it the
   question, the repo path, your prior as the position to argue against, and
   the reasoning and citations that produced the prior. An advocate that gets a
   bare answer has nothing to aim at. Name it as `SKILL.md`'s "Every dispatch
   is named" says, or give it no name in the plan phase (`plan-phase.md`). Take the model from `band-rubric.md`. Pass no
   `reasoning_effort`. When it ends with no report, take "An advocate with
   no report" below.
3. **Adjudicate at your own model**, as "How to adjudicate" says. Once you
   read the case, shut down the advocate, as `SKILL.md`'s "Every dispatch is
   named" says.
4. **Rebut the case in writing, or change your answer.** To keep your prior,
   write one rebuttal of the advocate's strongest point, with a citation. A
   prior you cannot rebut in writing does not stand: adopt the advocate's
   position when its case decides the question.

When you can settle the question neither way, you decide anyway. Pick the
answer you can defend best, and say in the entry that the case was close. Never
stop the run for it. List the choice in the PR body's `## Choices to check`
(`simple-path.md`'s "End the run"). `decisions.md` goes into the body too, so
the entry shows the whole case.

## An advocate with no report

An advocate's report is its case. On a root cause, a concession with its
citation is a report too, and "The investigation path" below says what it
does. An advocate that ends with no report gave nothing: a task notification
says that no report was delivered, or its final message holds no case and no
concession. Only that advocate takes this rule.

1. Dispatch one more advocate with the same brief. A project lead names it
   as `SKILL.md`'s "Every dispatch is named" says.
2. When that one also ends with no report, the council has failed. Steps 3
   and 4 of "The one form" have no case to work on. Decide on your prior.
   Complete the entry with your prior as `Answer:`, and the line `Losing: no
   case came back from two advocates`.
3. Show the choice to the principal. With a PR, list it under the PR body's
   `## Choices to check`. On a `no change` ending
   of the investigation path, which has no PR, write the same sentence in
   `reviews/diagnosis-adversary.md` in place of the case. Name it in the
   last message, beside `diagnosis.md`'s path.

## How to adjudicate

Read the case at your own model. Check each citation against the repo. A case
that cited a line that does not say what the advocate claimed loses on that.
The judgment is the expensive part of a council, which is why the advocate
runs cheaper than you.

**Look each cited line up. Never judge an anchor by eye.** A project lead that
did this from memory has reported drift in citations that were correct (design
§15.46), which costs an advocate a point it earned.

## The investigation path

`investigation-path.md` runs the loop. Two rules come from it:

- **Competing hypotheses are not a council.** Test each one with one minimal
  test, in order of likelihood. That file says how.
- **An `Outcome: no change` diagnosis gets one council.** No diff exists
  there, so the advocate is the only review. The advocate argues that your
  written root cause is wrong. Name the same evidence paths in its prompt, and
  let it gather none of its own: an advocate that argues from other evidence
  argues about a different bug.

An advocate on a root cause may concede when a line in the evidence set
supports your root cause. It then made no case, so nothing is left to rebut.
Your prior stands on the citation the concession carries, and that citation is
what `Losing:` holds.

## The entry

A council entry has three lines that other entries do not have: `Prior:`,
`Answer:` and `Losing:`, the rebuttal. `Route`, `Citation`, `Confidence` and
`Timestamp` are in every entry (`record-commands.md`'s "The decision forms").
Write it twice. The first write comes before the dispatch:

```
python3 <skill-dir>/scripts/crew-record.py <record-dir> decision council "<question>" --pending --line "Prior: <the answer> (<confidence>)"
```

That write holds `Answer: pending` and `Confidence: pending`. The adjudication
completes it, and gives no `Prior` again:

```
python3 <skill-dir>/scripts/crew-record.py <record-dir> decision update "<question>" --answer "<the answer>" --citation "<the evidence>" --confidence <high|medium|low> --line "Losing: <the rebuttal, or what changed>"
```

- `Prior:` is your own answer and the confidence you held it at, as `<the
  answer> (<high | medium | low>)`. Never rewrite it to match the answer. The
  line exists so that a later pass can compare it with `Answer:`.
- `Answer:` is the answer you decided on. When you kept your prior, write it
  as the prior reads, so `crew-stats.py` counts the prior as kept.
- `Losing:` is your written rebuttal of the advocate's strongest point. When
  you changed your answer, it is the best point of your prior and why it lost.

An entry with high confidence and no citation is a defect, as for any other
entry. The advocate's tokens are in the run's cost, which `spend.py` measures.
A council entry holds no `Models:` line and no `Spend:` line.

```markdown
## Where does the retry budget live: the client or the call site?
Route: council
Prior: the client owns it (medium)
Answer: the client owns it.
Citation: src/http/client.ts:44 already holds the timeout and the backoff, and CLAUDE.md "HTTP" says one place owns transport policy.
Losing: The advocate argued call sites vary (src/sync/push.ts:80 retries 5 times). The per-request override at src/http/client.ts:61 already covers that, so the variation needs no second owner.
Confidence: high
Timestamp: 2026-08-24T14:32:00Z
Updated: 2026-08-24T14:51:00Z
```
