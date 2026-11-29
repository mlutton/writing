---
name: colleague-recommendation
description: Interviews the author about a former colleague and drafts a short LinkedIn recommendation the author posts themselves. Use when the author wants to write a LinkedIn recommendation or endorse a colleague. Use the article skills for articles.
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

The file opens with this frontmatter:

    ---
    person: <full name>
    relationship: <one line: how the author knew them>
    status: draft
    date: YYYY-MM-DD
    ---

`date` is the day the file was created. Below it come `## Questions`, `## Draft` and
`## Flagged for the author`.

## 1. Set up

Take the person's name from the author. A run covers one person; for several people,
the author runs the skill once each. Read `guides/voice.md` under `private_root`. Read
the `## Draft` section of each earlier file in `recommendations/`, never its questions
or flagged list, which hold other people's confidential details. This draft reuses none
of their sentences and does not start with the same sentence structure as any of them.

If `<slug>.md` exists, confirm with the author that it is the same person before
continuing from it. Do not reopen a file with `status: posted` unless the author asks.
For a second person with the same name, use a suffix the author chooses.

Create the file with `person`, `status` and `date`.

Done when the file exists with those three fields and you can state the first-sentence
structure of each earlier draft.

## 2. Ask a question round

Under `## Questions`, use these three lettered sections. Number each question with its
letter, such as A1, A2 and B1, and show the author the questions in the same form.

- **A. The working relationship**: how they worked together, each one's role, when and
  for how long, and which relationship and position the author will select on LinkedIn.
- **B. Evidence**: two or three specific moments, what the person did and what came of
  it, and what the author relies on them for.
- **C. Purpose and limits**: what the person is looking for next or would want
  emphasised, and whether that may be stated publicly (the default is no), what must
  stay confidential (client names, internal project names, unpublished figures), and
  what may be named.

Ask only what the author has not already said. Have the author answer by number and
record each answer or waiver under its question. Run a further round only for a gap that
would otherwise mean inventing a fact.

Write `relationship` in the frontmatter from the A answers.

Done when every question is answered or waived, `relationship` is written, and you can
write each sentence of the draft from an answer.

## 3. Draft

Write the draft under `## Draft`: first person, in the author's voice per the voice
guide, 100 to 200 words. Follow this shape: how the author knows the person, one
concrete moment told specifically, what the moment shows the person does, and what the
author would trust them with next. Build it on one story rather than a list of
adjectives. Use only facts from the author's answers, and only figures the author gave.
Name the shared employer as plain fact where the story needs it.

Keep these out of the draft, whoever raises them:

- confidential items from C
- any judgment of an employer, as `AGENTS.md` rule 4 defines it, including by contrast,
  such as praising the person for succeeding despite the company. Where the author's
  answer passes judgment on an employer, do not write it into the draft, in your own
  words or the author's; list the author's own sentence for them. This holds even when
  the author asks for it to be said: what is said about an employer is the author's to
  write.
- the reason anyone left a company
- put-downs of other colleagues
- what the person is looking for next or their current employment, unless the author said in C that it
  may be public
- a superlative or general claim that no moment in B shows. List the author's own
  superlative for them; a moment in B that supports it lets it stay.

A sentence the author writes into the draft themselves stays as written; step 4 lists it
if it passes judgment.

Done when the word count is 100 to 200, each sentence traces to an answer, and none of
the kept-out items appears.

## 4. Check before handing back

Under `## Flagged for the author`, list each hit with the sentence or answer it comes
from. Change nothing in the draft. Check for:

- every employer mention, in the draft or the answers
- anything the author marked confidential in C
- any judgment of an employer, including by contrast
- any statement about why the person or the author left a company
- any comparison that puts down other colleagues
- any statement about what the person is looking for next or their current employment
- a superlative or general claim that no moment in B shows
- any other claim the author's answers do not support

Done when each check has a result, or "none", under the flagged heading.

## 5. Revise and humanize

Revise with the author, rerunning step 4 after each change. Then run `humanizer` on the
draft, limited to sentences and phrasing: no restructuring and no new content. Run the
step 4 list again on its output, save that text as `## Draft`, then ask the author to
accept it. The saved draft is the text the author will post.

Done when the author has accepted the saved draft and step 4 shows no unlisted hit.

## 6. Hand back

Give the author the accepted draft and the flagged list. The author posts it on LinkedIn
themselves; this skill sends and posts nothing. When the author says it is posted, set
`status: posted` and add `posted: YYYY-MM-DD` to the frontmatter.

Done when the author has the draft, or the file shows `status: posted` with its date.
