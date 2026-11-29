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
5. Optional dig: once round one settles the claim, the agent offers a dig and runs
   `article-research` (dig) when the author agrees, for evidence, the strongest counterargument, and sources for unsourced items.
   Findings not confirmed in a primary source stay `[unverified]`.
6. The agent proposes a working title and outline through `interview-to-draft`, with
   each section's claim and the evidence under it. The author accepts the outline, and
   the agent saves it as `outline.md` in the article folder before writing the first
   draft.
7. The agent delivers the draft, claims list, flagged mentions, and open
   questions through `interview-to-draft`. Go to
   [Refine and humanize](refine-and-humanize.md).
