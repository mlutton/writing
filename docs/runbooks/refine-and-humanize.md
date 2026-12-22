# Refine and humanize

1. The agent runs `article-refiner` on `articles/<folder-name>/article.md`. It
   reads the voice and positioning guides, then works on structure, the opening
   hook, flow and the close, and flags gaps for the author. The refiner returns
   its rewrite in the reply. Once the author accepts the refined draft, the
   agent writes it to `articles/<folder-name>/article.md` in the private repo,
   the refiner's declared write target.
   For a dictated article, where the author and agent have already worked
   through structure, opening and close together section by section, the
   refiner may be skipped. Go to step 2. If the author has also approved the
   wording, say so in the request, so the pass runs in report-first mode.
2. The agent runs `humanizer` in file mode on that saved file. It reads the voice
   guide first, edits sentences and phrasing in place, keeps every marker, and
   lists any tell that needs restructuring instead of fixing it.
   When `outline.md` records a chosen opening, the refiner keeps it as it stands in the
   article, and both passes keep the leading word.
   When the author has already approved the wording, the request that starts the
   pass says so, and the pass runs in report-first mode: it writes nothing. It
   lists suggested edits, each with the section, the current text, the suggested
   text, and the pattern or reason. The author picks, and the agent applies only
   the picked ones. With nothing said, the pass edits in place.
3. The author reads the diff and the agent's summary (or, in report-first mode,
   the suggestions), resolves flagged items, and edits the draft as needed.
   For an item marked "needs author's detail", the author supplies the detail or
   leaves the passage as it is; no agent fills it in. A figure the author
   supplies needs a recorded source in the article's notes.
4. Go to [Run a persona round](run-a-persona-round.md).

If the text changes after a persona round (author edits, another refine or
humanize pass), run `scripts/writing article hash <folder-name>` again before
the next round, so the recorded hash is always of the exact text reviewed.
