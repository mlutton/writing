# Writing tooling

This repository holds tooling for an author’s article workflow with coding agents. The workflow runs in this order: the author answers question rounds and the agent drafts (`interview-to-draft`); the draft is refined for structure, hook, flow and close (`article-refiner`); the humanizer removes AI-writing tells at sentence level (`humanizer`); the author reads the draft; the draft is hashed and goes through persona review rounds (`draft-persona-fanout`), hashed again whenever its text changes; visuals are proposed (`visual-asset-proposal`); the author runs the header and figure checks, publishes by hand and adds a published entry.

Tooling and published entries are public. The private repo holds guides, personas, topics, drafts, and full article text. Keeping that material in a separate tree reduces the risk of including it when copying or sharing this repository.

- `skills/` holds, in workflow order, `interview-to-draft`, `article-refiner`, `humanizer` (runs after refining and before the review hash), `draft-persona-fanout`, and `visual-asset-proposal`. Rewriting skills read the private voice guide first.
- `agents/` is reserved for agent definitions.
- `scripts/` holds the writing commands and guard.
- `.githooks/` and `.github/workflows/` run local and continuous integration checks.
- `docs/` holds decisions and the runbook index.
- `examples/` shows the formats for guides, personas, and local settings.
- `published/` holds summaries and links to published articles.

Run `scripts/install-hooks` from the repo root. Copy `examples/settings.example.toml` to `settings.local.toml` and set `private_root` to the private repo’s location. The `WRITING_PRIVATE` environment variable takes precedence. The guard requires Python 3.11 or newer.

## Commands

- `scripts/writing paths` — locate the public and private repos.
- `scripts/writing topic add` — create a topic note or merge evidence into one.
- `scripts/writing topic list` — list topics, optionally filtered by status.
- `scripts/writing topic set-status` — update a topic's status.
- `scripts/writing article new` — create the working files for an article.
- `scripts/writing article hash` — compute the SHA-256 of the exact article bytes.
- `scripts/writing article list` — list articles, optionally filtered by status.
- `scripts/writing header init`, `build` and `check` — make and check an article's header image (needs Chromium; see the runbook).
- `scripts/writing figure init`, `build` and `check` — make and check an article's in-article figures from small TOML inputs (needs Chromium; see the runbook).
- `scripts/writing check` — check the private repo's records against a baseline (see the runbook).
- `scripts/writing publish` — preview a published entry or record it with the author's `--yes`.

Use `--help` on any command for its options. Topic, article, check, and publish commands
accept `--json`.

The five skills, writing commands, and runbooks for drafting, reviewing, and
publishing are available. Legacy content was seeded on 2026-11-18; no runbook was written for it.

Run the tests with `python3 -B -m unittest scripts/test_guard.py scripts/test_header.py scripts/test_figure.py scripts/test_writing.py scripts/test_check.py`.
