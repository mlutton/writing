# Maintain a skill

Each skill this repo hosts keeps a record of its evaluation in the frontmatter of
its own `skills/<name>/evals/README.md` (the `---` block at line 1). The record
never goes in `SKILL.md`. A shared inventory reads these records, so the field
names below are spelled exactly as shown. Quote a value that contains `#` or
begins with a quote.

## The record

For a skill written here:

- `last_evaluated`: `YYYY-MM-DD`, or `never`.
- `evaluated_at_commit`: the commit on `main` the evaluation ran against,
  7 to 40 hex characters.
- `result`: free text, a line on what the evaluation found.
- `last_reviewed`: `YYYY-MM-DD`, for a pass that only read the skill.

A field that is absent has no value. A skill with no record counts as never
evaluated.

A skill copied in from another author may carry the evaluation fields above
(optional for it) and records:

- `source`: `<owner>/<repo>:<path>`.
- `upstream_commit`: the upstream commit the copy matches, 7 to 40 hex
  characters.
- `copied_on`: `YYYY-MM-DD`.

`source`, `upstream_commit` and `copied_on` are all required. When an upstream
change was looked at and declined, the three hold fields go together, and a hold
is set only when the author asks:

- `held_upstream_commit`: the upstream commit declined, 7 to 40 hex characters.
- `hold_reason`: why.
- `held_on`: `YYYY-MM-DD`.

A skill adapted from another author's and changed here counts as written here:
it keeps the evaluation fields and credits its origin in its own files, as
`humanizer` does. The copied-in fields are only for a skill kept unchanged
against an upstream commit. As of 2026-11-29, no skill here is copied in, so
none carries these fields.

## Procedure

1. Change a skill, or its record, only when the author asks. Nothing updates
   either on its own, and no script or hook does.
2. Make the change as a reviewed change: a branch and a pull request.
3. A branch commit may not reach `main` (pull requests here are often
   squash-merged), so run an evaluation the author asked for against a commit
   on `main`, after the skill change has merged. Set `last_evaluated`,
   `evaluated_at_commit` (that `main` commit) and `result` in a follow-up pull
   request.
4. After a pass the author asked for that only read the skill, set
   `last_reviewed`.
5. An evaluation the author did not ask for is reported to the author, and
   recorded only if the author asks.
6. Keep the body of the README to a line or two on what the record is.
7. Run `scripts/guard --all` before committing.

## What the inventory flags

For a skill written here, the inventory flags an evaluation or review older than
90 days, a skill never evaluated, and a skill changed after its last evaluation.
A review clears neither the never-evaluated flag nor the changed-after-evaluation
flag; only a newer evaluation does.

A copied skill gets no age flags. It is flagged when its files stop matching
`upstream_commit`, or when upstream has changed since, unless a hold covers it.
A hold covers only an upstream change, not a copy whose files differ from
`upstream_commit`.

The flags only report; they change nothing. Checks ignore the skill's whole
`evals/` folder, so writing the record, or adding eval cases alone, does not
count as changing the skill.
