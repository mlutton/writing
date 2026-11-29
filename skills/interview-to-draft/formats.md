# Formats

Files this skill writes in the article folder and in the private repo's `guides/`.

## `fragments.md`

    # Fragments

    Raw material, not evidence.

    - [author] "Words exactly as the author said them." (analogy; round 1, A2)
    - [proposed] Wording you offered. (sharp sentence; author liked it, round 1, B1)

- Origin tag: `author` or `proposed`.
- Kind, in the parentheses: sharp sentence, vignette, analogy, half-thought or quote,
  then where it came up.
- When the author rewrites a fragment in their own words, tag it `author`; otherwise
  the tag stays.

## `outline.md`

    # <working title>
    Status: not yet accepted | accepted

    Leading word: <word or short phrase, or none> (origin: author | proposed, accepted)
    Reader already knows: <prerequisite concepts, comma-separated>

    1. <section name>. Claim: <one line>. Evidence: <A1, B2 | report file | [unverified]>.
       Relies on: <concepts>. Introduces: <concepts>.
    2. ...

    ## Chosen opening
    Angle: <what it takes>. Grounds: <what it sets up>.

    <the opening paragraph>

With `none` as the leading word, record no origin. `Relies on` and `Introduces` read `none` where they are empty. They are working notes,
shown to the author only on request.

A candidate opening is the paragraph plus two lines naming its angle (the approach it
takes) and what it grounds (the concepts and leading word it sets up). The chosen one is
recorded under `## Chosen opening` with those lines; `Grounds:` lists the concepts it sets
up and the leading word when it uses it.

## `guides/voice-fragments.md`

Create with this header when missing:

    # Voice fragments

    Spoken-register phrasing samples. `confirmed` entries are the author's chosen
    samples; `nominated` ones are candidates an assistant picked.

Entry text is as recorded in `fragments.md`, never paraphrased. When an entry is confirmed,
add `confirmed: YYYY-MM-DD`.

Append one entry per nomination:

    - "Fragment, verbatim." date: YYYY-MM-DD; article: <article folder name>; source: round N, <question> | setup | outline reply; status: nominated

Nomination rules:

- Up to three `author` fragments, at hand-back, that sound most like the author.
- Skip any fragment that refers to an employer, its people or its decisions (named or
  not), names any person, carries confidential detail, or holds any figure.
- Only the author confirms: by editing the file, or by telling any session to set `confirmed`.
- Confirmed entries are phrasing samples, never a source of content or facts.
