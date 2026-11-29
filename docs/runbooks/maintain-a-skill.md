# Maintain a skill

Each skill this repo hosts keeps a record of its evaluation in the frontmatter of
its own `skills/<name>/evals/README.md` (the `---` block at line 1). The record
never goes in `SKILL.md`. A shared inventory reads these records, so the field
names below are spelled exactly as shown.

## The record

For a skill written here:

- `last_evaluated`: `YYYY-MM-DD`, or `never`.
- `evaluated_at_commit`: the commit in this repo the evaluation ran against,
  7 to 40 hex characters.
- `result`: free text, a line on what the evaluation found.
- `last_reviewed`: `YYYY-MM-DD`, for a pass that only read the skill.

A field that is absent has no value. A skill with no record counts as never
evaluated.

A skill copied in from another author also records:

- `source`: `<owner>/<repo>:<path>`.
- `upstream_commit`: the upstream commit the copy matches.
- `copied_on`: `YYYY-MM-DD`.

and, when an upstream change was looked at and declined:

- `held_upstream_commit`: the upstream commit declined.
- `hold_reason`: why.
- `held_on`: `YYYY-MM-DD`.

A skill adapted from another author's and changed here counts as written here: it keeps the evaluation fields and credits its origin in its own files, as `humanizer` does. The copied-in fields are only for a skill kept unchanged against an upstream commit. No skill here is copied in today, so none carries these fields.

## Procedure

1. Change a skill, or its record, only when the author asks. Nothing updates
   either on its own, and no script or hook does.
2. Make the change as a reviewed change: a branch and a pull request.
3. After an evaluation the author asked for, set `last_evaluated`,
   `evaluated_at_commit` and `result` in the same pull request, or one that
   follows it.
4. After a pass the author asked for that only read the skill, set
   `last_reviewed`.
5. Keep the body of the README to a line or two on what the record is.
6. Run `scripts/guard --all` before committing.

## What the inventory flags

The inventory flags a skill when its last evaluation or review is older than 90
days, when it was never evaluated, or when it changed after its last
evaluation. The flags only report; they change nothing.

Checks ignore the skill's own `evals/` folder, so writing the record does not
count as changing the skill.
