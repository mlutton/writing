# Check the records

`scripts/writing check` reads the private repo and reports problems in its
records. It never writes, except with `--write-baseline`. The private repo runs
it on every pull request.

1. Run `scripts/writing check` (add `--json` for machine-readable output). New
   findings are listed first, then counts of known and stale entries. The exit
   status is 0 when there are no new findings and 1 when there are. A setup
   problem, such as an unreadable baseline, exits 2.
2. Each finding has a key of the form `code:relative-path[:detail]`. There are
   12 finding codes:
   - `article-status`: the article has no frontmatter, or its `status` is not
     `draft` or `published`.
   - `article-folder`: a folder under `articles/` is not a dated folder
     (`YYYY-MM-DD-slug`) or has no `article.md`. Such a folder is never skipped
     silently.
   - `frontmatter-duplicate-key`: an article or topic note repeats a frontmatter
     key. The first value wins, so the repeat is reported. The detail is the key
     name.
   - `published-fields`: a published article lacks `url` or a valid
     `published_date`.
   - `entry-missing`, `entry-orphan`: a published article has no entry in
     `published/`, or an entry has no matching published article.
   - `entry-mismatch`: `title`, `url`, `published_date` or `series` differ
     between an article and its entry. The detail names the field.
   - `series-part-duplicate`: two articles in one series share a `series_part`.
     Numeric parts compare as numbers, so `2`, `"2"`, `02` and `2.0` are the
     same part; other values compare as written. The published article keeps
     the part; the other is reported.
   - `topic-link`: an article's `topic:` is not a bare slug, or names a topic
     note that does not exist.
   - `topic-fields`: a topic note lacks `status`, `origin` or `first_seen`, or
     has a `status` or `origin` outside the CLI's vocabulary.
   - `dead-path`: a guide, in `guides/` or any folder below it, points at a
     `guides/`, `articles/`, `personas/`, `topics/` or `research/` path that
     does not exist. A trailing `:line` or `:line:col` is ignored and fenced
     code blocks are skipped. `docs/` is not checked, because a guide may cite
     the public repo's `docs/` and the check cannot tell the two apart.
   - `secret`: a credential-like pattern in a tracked text file. Only the file
     and an occurrence number are in the key, and the message gives the line,
     never the match.
3. No key or message holds raw frontmatter or file text. Where a value is needed
   to keep keys distinct (a status, an origin, a series, a part, a topic name, a
   path), it appears only if it is lowercase letters, digits, hyphens,
   underscores, dots and slashes, at most 40 characters, and not matching the guard's credential pattern.
   Anything else is
   replaced by a fixed token (`unknown`, or `missing` when empty; `unknown-1`,
   `unknown-2` for unsafe dead paths). A new, different bad value therefore
   produces a new key, and a credential-shaped value is never printed or written
   to a baseline.
4. Fix the problem. If it cannot be fixed now, the author may add its key to
   the private repo's `settings/check-baseline.txt` (one key per line, `#` for
   comments). A baselined finding is reported as known and does not fail the run.
   A byte-order mark at the start of the file is tolerated. A baseline that is
   not UTF-8 text or is a directory stops the run with exit 2.
5. A baseline line that no longer matches a finding is reported as stale, as a
   warning. Delete stale lines so the list only shrinks.
6. `scripts/writing check --write-baseline` rewrites the baseline from the
   current findings. Every comment line and blank line stays where it is; only
   key lines change. Keys that still match stay in place, stale keys are
   removed, and new keys are appended at the end. A new file gets a short
   comment header. The file is replaced atomically. The command prints the
   count and list of added keys (the `wrote` field with `--json`): read that
   list and the diff before committing, because an added key waves a new
   problem through.
7. Order matters when publishing: the published entry must be in this repo's
   `published/` before, or together with, the private change that marks the
   article published. Otherwise the check reports `entry-missing`.
