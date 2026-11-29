# Write a recommendation

This runbook sits outside the article workflow. It covers one LinkedIn recommendation
for one former colleague.

1. The author names the person. For several people, the author runs the steps once each.
2. The agent starts `colleague-recommendation`, reads the voice guide and any earlier
   recommendations, and creates `recommendations/<slug>.md` in the private repo.
3. The agent asks one question round (relationship, evidence, purpose and limits). The
   author answers by number or waives questions.
4. The agent drafts 100 to 200 words and lists employer mentions, confidential items,
   departure statements, put-downs, statements about what the person is looking for next and unsupported claims for the author.
5. The author revises with the agent. The agent then runs `humanizer` on the draft
   (sentences and phrasing only), reruns the check list on its output and saves that text
   as the draft. The author accepts it; it is the text they will post.
6. The author posts the recommendation on LinkedIn by hand. The agent never posts. When
   the author says it is posted, the agent sets `status: posted` and the date.
