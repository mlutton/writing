# Writing tooling

This repository holds tooling for an author’s article workflow with coding agents. The workflow runs in this order: web research scans what is published and digs for evidence (`article-research`); the author answers question rounds while the agent keeps fragments, settles the leading word and the reader's prerequisites, and offers candidate openings with the outline before drafting (`interview-to-draft`); the draft is refined for structure, hook, flow and close (`article-refiner`, which may be skipped for a dictated article); the humanizer removes AI-writing tells at sentence level (`humanizer`); the author reads the draft; the draft is hashed and goes through persona review rounds (`draft-persona-fanout`), hashed again whenever its text changes; visuals are proposed (`visual-asset-proposal`); the author runs the header and figure checks, publishes by hand and adds a published entry.

Tooling and published entries are public. The private repo holds guides, personas, topics, drafts, and full article text. Keeping that material in a separate tree reduces the risk of including it when copying or sharing this repository.

- `skills/` holds, in workflow order for the article skills, `article-research` (scan before the interview, dig after round one), `interview-to-draft`, `article-refiner`, `humanizer` (runs after refining and before the review hash), `draft-persona-fanout`, and `visual-asset-proposal`. Rewriting skills read the private voice guide first.
- `skills/colleague-recommendation` sits outside the article workflow: it interviews the author about one former colleague and drafts a short LinkedIn recommendation, saved in the private repo's `recommendations/` folder. The author posts it themselves.
- `agents/` holds agent definitions: `article-researcher`, the restricted web-research agent that `article-research` spawns.
- `scripts/` holds the writing commands and guard.
- `.githooks/` and `.github/workflows/` run local and continuous integration checks.
- `docs/` holds decisions and the runbook index.
- `examples/` shows the formats for guides, personas, and local settings.
- `published/` holds summaries and links to published articles.

Run `scripts/install-hooks` from the repo root. Copy `examples/settings.example.toml` to `settings.local.toml` and set `private_root` to the private repo’s location. The `WRITING_PRIVATE` environment variable takes precedence. In a linked worktree the guard and `scripts/writing` also look for `settings.local.toml` in the main checkout (the current worktree's file wins), and a relative `private_root` is relative to the file holding it. The pre-commit hook checks staged content and the commit-msg hook checks each commit message with `scripts/guard --text`; `scripts/install-hooks` enables both. `scripts/guard --text [FILE...]` (stdin for `-` or no file) checks text that is not a repository file, such as an issue or pull-request body or a comment, with the content rules and the private deny list but not the path and binary rules. Both hooks and text mode require the private deny list. The pre-commit hook fails, with a message, when it finds no private deny list or the list is empty; `scripts/guard --all` still falls back to the built-in rules with a warning. The guard requires Python 3.11 or newer.

To install a skill or an agent, symlink it into Claude Code's directories: `ln -s <this repo>/skills/<name> ~/.claude/skills/<name>` and `ln -s <this repo>/agents/<name>.md ~/.claude/agents/<name>.md`. `article-research` needs both `article-research` and `article-researcher`.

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

The seven skills, writing commands, and runbooks for drafting, reviewing, and
publishing are available. Legacy content was seeded on 2026-11-18; no runbook was written for it.

Run the tests with `python3 -B -m unittest scripts/test_guard.py scripts/test_header.py scripts/test_figure.py scripts/test_writing.py scripts/test_check.py`.
