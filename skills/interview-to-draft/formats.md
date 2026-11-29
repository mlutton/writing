# Formats

Files this skill writes in the article folder and in the private repo's `guides/`.

## `fragments.md`

    # Fragments

    - [author] "Words exactly as the author said them." (analogy; round 1, A2)
    - [proposed] Wording you offered. (sharp sentence; author liked it, round 1, B1)

- Origin tag: `author` or `proposed`.
- Kind, in the parentheses: sharp sentence, vignette, analogy, half-thought or quote,
  then where it came up.
- When the author rewrites a fragment in their own words, tag it `author`; otherwise
  the tag stays.

## `outline.md`

    # <working title>

    Leading word: <word or short phrase, or none>
    Reader already knows: <prerequisite concepts, comma-separated>

    1. <section name>. Claim: <one line>. Evidence: <A1, B2 | report file | [unverified]>.
       Relies on: <concepts>. Introduces: <concepts>.
    2. ...

    ## Chosen opening
    Angle: <what it takes>. Grounds: <what it sets up>.

    <the opening paragraph>

`Relies on` and `Introduces` read `none` where they are empty.

A candidate opening is the paragraph plus two lines naming its angle (the approach it
takes) and what it grounds (the concepts and leading word it sets up). The chosen one is
recorded under `## Chosen opening` with those lines; `Grounds:` lists the leading word
when the opening uses it.

## `guides/voice-fragments.md`

Create with this header when missing:

    # Voice fragments

    Spoken-register phrasing samples. Only the author sets `status: confirmed`.

Append one entry per nomination:

    - "Fragment, verbatim." date: YYYY-MM-DD; article: <article folder name>; status: nominated

Nomination rules:

- Up to three `author` fragments, at hand-back, that sound most like the author.
- Skip any fragment that refers to an employer, its people or its decisions (named or
  not), names any person, carries confidential detail, or holds any figure.
- Only the author sets `confirmed`, by editing the file or telling the agent.
- Confirmed entries are phrasing samples, never a source of content or facts.
