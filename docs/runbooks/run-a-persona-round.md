# Run a persona round

1. Confirm the draft has been through [Refine and humanize](refine-and-humanize.md).
2. The author identifies the draft to review. The agent runs
   `scripts/writing article hash <folder-name>` against the exact article file.
3. The agent runs `draft-persona-fanout` on that draft with the supplied personas
   or the reader personas in the private repo. The agent saves the round under
   `reviews/round-N/` in the article folder and records the hash at the top.
4. The author reviews the findings and chooses any changes. For a new round,
   if the text changed for any reason (author edits, another refine or humanize
   pass), the agent runs `scripts/writing article hash` again and records the new
   round with `draft-persona-fanout`.
