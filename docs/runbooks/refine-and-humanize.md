# Refine and humanize

1. The agent runs `article-refiner` on `articles/<folder-name>/article.md`. It
   reads the voice and positioning guides, then works on structure, the opening
   hook, flow and the close, and flags gaps for the author. The refiner returns
   its rewrite in the reply. Once the author accepts the refined draft, the
   agent writes it to `articles/<folder-name>/article.md` in the private repo,
   the refiner's declared write target.
2. The agent runs `humanizer` in file mode on that saved file. It reads the voice
   guide first, edits sentences and phrasing in place, keeps every marker, and
   lists any tell that needs restructuring instead of fixing it.
   When `outline.md` records a chosen opening, the refiner keeps it as it stands in the
   article, and both passes keep the leading word.
3. The author reads the diff and the agent's summary, resolves flagged items,
   and edits the draft as needed.
4. Go to [Run a persona round](run-a-persona-round.md).

If the text changes after a persona round (author edits, another refine or
humanize pass), run `scripts/writing article hash <folder-name>` again before
the next round, so the recorded hash is always of the exact text reviewed.
