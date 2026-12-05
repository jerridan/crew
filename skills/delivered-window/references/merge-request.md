# A merge request

`SKILL.md`'s table "What to read for your events" sends you here for a merge
word or a rebase word. `SKILL.md`'s paths hold in this file.

Only the principal can tell you to merge the PR, by an inbox line or a
message. On a PR in no stack, run `gh pr merge <pr_url> --squash --delete-branch`, or the
repo's own merge method, and write a `decision` entry. The watcher then
reports the `merged` line, and `ship.md`'s "The deploy watch" says what it
does. A `rebase`
word runs the same way: rebase the branch, write `run.window.own.pushes`
first, push, run `cleanup`, and write a `decision` entry.

**A PR of a stack merges through `gh stack merge`**, never through `gh pr
merge` alone on an upper PR. A slice record is in a stack when its
deliverable has a `pr_base`, or when another slice stacks on its slice in the
goal record's `run.slices`. Read the stack number with `gh api
'repos/<owner>/<repo>/stacks?pull_request=<n>'`, then run `gh stack merge
<stack number> --yes --<method>` in `run.checkout`. Pass the stack number,
never the PR number: `gh stack merge` reads a bare number as a stack number
first. It merges the whole stack, bottom first, in one operation, so take
the word only for the top PR of the stack. For a lower PR, answer that the
stack merges from its top PR, and merge nothing.
