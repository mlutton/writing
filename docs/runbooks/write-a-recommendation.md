# Write a recommendation

This runbook sits outside the article workflow. It covers one LinkedIn recommendation
for one former colleague.

1. The author names the person. For several people, the author runs the steps once each.
2. The agent starts `colleague-recommendation`, reads the voice guide and the Draft
   section of each earlier recommendation, and creates `recommendations/<slug>.md` in the
   private repo. If the file exists, the agent confirms with the author that it is the
   same person; a posted file is not reopened, and a new file gets a suffix the author
   chooses.
3. The agent asks one question round (relationship, evidence, purpose and limits). The
   author answers by number or waives questions.
4. The agent drafts 60 to 200 words and keeps the skill's sensitive items out of the
   draft. It then lists those items, every employer mention, proper noun and figure, the
   author's employment status and unsupported claims for the author. It changes nothing
   when listing.
5. The author revises with the agent. The agent runs `humanizer` on the Draft text only
   (sentences and phrasing, no added opinion), applies the sensitive-items list to the
   output, and saves that text as the draft. The author accepts it; it is the text they
   will post.
6. The author posts the recommendation on LinkedIn by hand. The agent never posts. When
   the author says it is posted, the agent sets `status: posted` and the date.
