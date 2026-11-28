# Check the records

`scripts/writing check` reads the private repo and reports problems in its
records. It never writes, except with `--write-baseline`. The private repo runs
it on every pull request.

1. Run `scripts/writing check` (add `--json` for machine-readable output). New
   findings are listed first, then counts of known and stale entries. The exit
   status is 0 when there are no new findings and 1 when there are. A setup
   problem, such as an unreadable baseline, exits 2.
2. Each finding has a key of the form `code:relative-path[:detail]`. There are
   13 finding codes:
   - `article-status`: the article has no frontmatter, or its `status` is not
     `draft` or `published`.
   - `article-folder`: a folder under `articles/` is not a dated folder
     (`YYYY-MM-DD-slug`) or has no `article.md`. Such a folder is never skipped
     silently.
   - `frontmatter-duplicate-key`: an article or topic note repeats a frontmatter
     key. The first value wins, so the repeat is reported. The detail is a digest
     of the key name.
   - `published-fields`: a published article lacks `url` or a valid
     `published_date`.
   - `entry-missing`, `entry-orphan`: a published article has no entry in
     `published/`, or an entry has no matching published article.
   - `entry-mismatch`: `title`, `url`, `published_date` or `series` differ
     between an article and its entry. The detail names the field.
   - `series-part-duplicate`: two articles in one series share a `series_part`.
     Numeric parts compare as numbers, without floats and at any length, so
     `2`, `"2"`, `02`, `2.0` and `2.50`/`2.5` are the same part; `nan`, `inf`,
     exponent forms and other values compare as written. The published article
     keeps the part; the other is reported.
   - `topic-link`: an article's `topic:` is not a bare slug, or names a topic
     note that does not exist.
   - `topic-fields`: a topic note lacks `status`, `origin` or `first_seen`, or
     has a `status` or `origin` outside the CLI's vocabulary.
   - `dead-path`: a guide, in `guides/` or any folder below it, points at a
     `guides/`, `articles/`, `personas/`, `topics/` or `research/` path that
     does not exist. A trailing `:line` or `:line:col` is ignored, and fenced
     and indented code blocks are skipped. `docs/` is not checked, because a guide may cite
     the public repo's `docs/` and the check cannot tell the two apart.
   - `secret`: a credential-like pattern in a tracked text file. Only the file
     and an occurrence number are in the key, and the message gives the line,
     never the match.
   - `check-error`: the check failed unexpectedly on one file (the message names
     the exception type only). The run goes on with the other files.
3. No key, message or `--json` field holds a value taken from a file. Where
   keys must tell values apart (an unknown status, a topic's status or origin, a
   series, a non-numeric part, a topic name, a repeated frontmatter key name, a
   dead path), the key carries a digest instead: `v-` and the first 10 hex
   characters of the value's SHA-256. Only these stay readable: the relative
   path of the file the finding is about, a fixed field name, a normalised
   numeric series part of up to six digits (longer ones use a digest), the
   occurrence count of a `secret`, and the fixed tokens `missing` and
   `no-frontmatter`. A different bad value gives a different digest, so it is a
   new key, and nothing secret-like is ever printed or written to a baseline.
   To find which value a digest refers to, open the file named in the key and
   look at the field named in the message.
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
