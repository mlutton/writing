# Check the records

`scripts/writing check` reads the private repo and reports problems in its
records. It never writes, except with `--write-baseline`. The private repo runs
it on every pull request.

1. Run `scripts/writing check` (add `--json` for machine-readable output). New
   findings are listed first, then counts of known and stale entries. The exit
   status is 0 when there are no new findings and 1 when there are.
2. Each finding has a key of the form `code:relative-path[:detail]`. The codes:
   - `article-status`: the article's `status` is not `draft` or `published`.
   - `published-fields`: a published article lacks `url` or a valid
     `published_date`.
   - `entry-missing`, `entry-orphan`: a published article has no entry in
     `published/`, or an entry has no matching published article.
   - `entry-mismatch`: `title`, `url`, `published_date` or `series` differ
     between an article and its entry. The detail names the field.
   - `series-part-duplicate`: two articles in one series share a `series_part`.
     The published article keeps the part; the other is reported.
   - `topic-link`: an article's `topic:` is not a bare slug, or names a topic
     note that does not exist.
   - `topic-fields`: a topic note lacks `status`, `origin` or `first_seen`, or
     has a `status` or `origin` outside the CLI's vocabulary.
   - `dead-path`: a guide points at a `guides/`, `articles/`, `personas/`,
     `topics/`, `research/` or `docs/` path that does not exist.
   - `secret`: a credential-like pattern in a tracked text file. Only the file
     and line are shown, never the match.
3. Fix the problem. If it cannot be fixed now, the author may add its key to
   the private repo's `settings/check-baseline.txt` (one key per line, `#` for
   comments). A baselined finding is reported as known and does not fail the run.
4. A baseline line that no longer matches a finding is reported as stale, as a
   warning. Delete stale lines so the list only shrinks.
5. `scripts/writing check --write-baseline` rewrites the baseline from the
   current findings. Read the resulting diff before committing it: an added line
   waves a new problem through.
