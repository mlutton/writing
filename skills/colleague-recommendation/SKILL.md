---
name: colleague-recommendation
description: LinkedIn recommendation for a former colleague, drafted from an interview with the author, who posts it themselves. Use when the author wants to write a LinkedIn recommendation. Use the article skills for articles.
---

# Colleague Recommendation

## Locations

Run once:

    python3 "<this skill's directory>/../../scripts/writing" paths --require-private

Resolve the symlink to the SKILL.md you are reading and use its containing directory for
`<this skill's directory>`; `../../scripts/writing` is the tooling repo's script.
Use the `public_root` and `private_root` from its output.

Before starting, read `AGENTS.md` at `public_root` and follow it.

Write only to the private repo, one file per person at
`private_root/recommendations/<slug>.md`, where `<slug>` is the person's name in
kebab-case. Create the folder when it is missing. Never write to the public repo.

Step 1 creates the file with this frontmatter:

    ---
    person: <full name>
    status: draft
    date: YYYY-MM-DD
    ---

`date` is the day the file was created. Step 2 adds `relationship: <one line: how the
author knew them>`. Below the frontmatter come `## Questions`, `## Draft`,
`## Author's own sentences` and `## Flagged for the author`.

## Sensitive items

Steps 3, 4 and 5 use this list:

- confidential items marked in C
- any judgment of an employer, as `AGENTS.md` rule 4 defines it, including by contrast,
  such as praising the person for succeeding despite the company. The position the
  author selects on LinkedIn identifies the employer, so a verdict on "the company",
  "leadership", "management" or the team's support is a judgment even with no name in
  the draft.
- the reason anyone left a company, whether the person, the author or anyone else
- put-downs of other colleagues
- what the person is looking for next, or their current employment, unless C clears it
- personal-life details about the person (health, family, leave)
- the author's own employment status, unless the author writes it themselves
- a superlative or comparative claim that no specific moment in B supports;
  neither the relies-on answer nor the take-away answer supports one

## 1. Set up

Take the person's name from the author. A run covers one person; for several people,
the author runs the skill once each. Read `guides/voice.md` under `private_root`. Read
only the `## Draft` section of each earlier file, so the rest never enters context.
Run:

    cd "<private_root>/recommendations" && awk 'FNR==1{print "== " FILENAME; p=0}
      /^## /{p=($0=="## Draft")} p' $(ls *.md 2>/dev/null | grep -v '^<slug>\.md$') </dev/null

This draft reuses none of their sentences and varies their whole structure.

If `<slug>.md` exists, confirm with the author that it is the same person before
continuing from it. Do not reopen a file with `status: posted` unless the author asks; a second recommendation
for that person gets a new file with a suffix the author chooses, as does a second
person with the same name.

Create the file with `person`, `status` and `date`.

Done when the file exists with those three fields and you can state the structure of
each earlier draft in one line.

## 2. Ask a question round

Under `## Questions`, use these three lettered sections. Number each question with its
letter, such as A1, A2 and B1, and show the author the questions in the same form.

- **A. The working relationship**: how they worked together, each one's role, when and
  for how long, and which relationship and position the author will select on LinkedIn.
- **B. Evidence**: two or three specific moments, what the person did and what came of
  it, what the author relies on them for, and what the author most wants a reader to
  take away about the person's overall impact.
- **C. Purpose and limits**: what the person has said they want emphasised and whether
  that may be stated publicly (the default is no), what must stay confidential (client
  names, internal project names, unpublished figures), and what may be named.

Ask only what the author has not already said. Have the author answer by number and
record each answer or waiver under its question, in the author's words. Leave out
personal-life and departure detail the author volunteers. Run a further round only for
a gap that would otherwise mean inventing a fact.

Add `relationship` to the frontmatter from the A answers.

Done when every question is answered or waived, `relationship` is written, and you can
write each sentence of the draft from an answer.

## 3. Draft

Write the draft under `## Draft`: first person, in the author's voice per the voice
guide, 60 to 200 words. Follow this shape: how the author knows the person; one
concrete moment told specifically (one story, not a list of adjectives), left to show
what it shows, with no sentence naming what the moment showed; a close in two parts.
First, a specific kind of work the author relied on them for (the relies-on answer in
B). Then one sentence that advocates for the person on their overall impact, in the
author's voice, drawn from the moments in B and, where answered, the take-away answer.
It is not a comparison with colleagues, and not a superlative the moments in B do not
support; a superlative in the take-away answer is not support for one. It says or
implies nothing about hiring, availability, "any position" or "any role", or what the
person does next. Use only facts from the author's answers, and only figures the author
gave. Name the shared employer as plain fact where the story needs it.

Keep every sensitive item out of the draft, whoever raises it. Where the author's answer
passes judgment on an employer, do not write it into the draft, in your own words or the
author's; quote the answer under the flagged heading. This holds even when the author
asks for it to be said: what is said about an employer is the author's to write. The one
exception is the author's own sentence: the author has written a sentence when they edit
the file, or when they give exact wording and confirm it goes in as their own sentence.
When the author gives wording without confirming it ("put this in: ..."), ask once whether
it goes in as their own sentence exactly as written, and put it in only on yes. Keep such
a sentence as written, fixing dictation slips and nothing else, and copy it under
`## Author's own sentences`. Step 4 lists it if it is a sensitive item. A line about
hiring or availability enters the draft only this way, as the author's own sentence,
and step 4 flags it. The author's answers are not draft text for `AGENTS.md` rule 4;
only text the author puts into `## Draft` is.

Done when the word count is 60 to 200, each sentence traces to an answer, the close has
both parts and no hiring or availability line unless it is the author's own sentence, and
the draft holds no sensitive item except an author-written sentence.

## 4. Check before handing back

Under `## Flagged for the author`, list each hit with the sentence or answer it comes
from. Change nothing in the draft. Check for every sensitive item, in the draft or the
answers, and, whatever C says, for:

- every employer mention
- every proper noun other than the person and the shared employer (clients, projects,
  products, other people)
- every figure
- the author's own employment status
- any claim the answers do not support
- any line about hiring or availability (it may stand only as the author's own
  sentence)
- the close: both parts present, what the author relied on them for, then one advocacy
  sentence on overall impact

Done when each check has a result, or "none", under the flagged heading.

## 5. Revise and humanize

Re-read the file and copy any `## Draft` sentence you did not write under
`## Author's own sentences`. Revise with the author. The sensitive-items list applies to
text you or the humanizer write; text the author wrote stays as written and is listed.
Then run `humanizer` on the `## Draft` text only, never the whole file: sentences and
phrasing, no restructuring, no added opinion or reaction. Restore any author sentence it
changed. List anything it says needs a structural fix under the flagged heading. Undo any
change that adds a sensitive item or a claim not in the answers, rerun step 4, recheck
the 60 to 200 word count, and save the text as `## Draft`. Then ask the author to accept
it. The saved draft is the text the author will post.

Done when the author has accepted the saved draft and it holds no sensitive item except
a sentence the author wrote themselves, which is listed.

## 6. Hand back

Give the author the accepted draft and the flagged list. The author posts it on LinkedIn
themselves; this skill sends and posts nothing. When the author says it is posted, set
`status: posted` and add `posted: YYYY-MM-DD` to the frontmatter.

Done when the author has the draft, or the file shows `status: posted` with its date.
