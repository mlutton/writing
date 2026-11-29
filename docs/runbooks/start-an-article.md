# Start an article

1. The author selects a topic note or describes the piece. The agent can use
   `scripts/writing topic list` to find a note or `scripts/writing topic add` to
   record a new one at the author's request.
2. Optional scan: before the interview, the agent runs `article-research` (scan) to
   map what is already published. The report goes in the private repo's `research/`
   folder and is linked from the topic note.
3. The agent starts `interview-to-draft`, reads the guides and any earlier series
   entries, and runs `scripts/writing article new` as directed by the skill.
4. The agent uses `interview-to-draft` to record and present question rounds.
   The author answers by number or waives individual questions. The agent
   records the answers and resolves the remaining design and business questions.
   Throughout, it keeps lines worth keeping in `fragments.md`.
5. Optional dig: once round one settles the claim, the agent offers a dig and runs
   `article-research` (dig) when the author agrees, for evidence, the strongest counterargument, and sources for unsourced items.
   Findings not confirmed in a primary source stay `[unverified]`.
6. The agent proposes a working title, an outline and two or three candidate openings in
   one message through `interview-to-draft`. The outline has the leading word, the
   reader's prerequisites, and for each section its claim, the evidence under it, and the
   concepts it relies on and introduces (shown only on request). The author replies once
   ("accepted, opening B") or composes a hybrid, and the agent saves `outline.md` with the
   chosen opening before writing the first draft. A reorder that still grounds needs no
   second acceptance; one that breaks grounding, or adding or dropping a section, does.
7. The agent delivers the draft, claims list, flagged mentions, open questions, and
   any voice fragments nominated and skipped (with reasons) through
   `interview-to-draft`. The author confirms a nominated voice fragment by changing its
   status to `confirmed` in `guides/voice-fragments.md` or by telling the agent. Go to
   [Refine and humanize](refine-and-humanize.md).
