# UPSTREAM: blader/humanizer

**Source:** https://github.com/blader/humanizer
**Pinned commit:** `772ddef05eaca885ea74a24eb3ff56c96a200a3b` (SKILL.md metadata version 5.0.2), tree `e10d48c129d048e29817c79ff46e0f28863ac934`
**Licence:** MIT, copyright (c) 2025 Siqi Chen. The full text is in `LICENSE` in this folder.
**Credit line:** on the line after the frontmatter of `SKILL.md`:
`<!-- Credit: author Siqi Chen (blader). Upstream blader/humanizer v5.0.2 at 772ddef, MIT (see LICENSE and UPSTREAM-blader-humanizer.md in this folder). -->`

## What we took
`SKILL.md` only, copied whole from the upstream repo root at the pinned commit (the root `SKILL.md` and `skills/humanizer/SKILL.md` upstream are byte-identical). Not taken: `scripts/validate-package.py`, `agents/`, the plugin manifests and `AGENTS.md`.

## What we changed locally, and why
1. **Credit line added** (Owner rule, credit third-party skills). The writing toolkit also adds its Locations section (paths, private repo, write target), in a `LOCAL` block, since upstream has none.
2. **Voice guide first** (2026-11-27). Voice: reads `guides/voice.md` and the samples it names before marking; falls back to the kind of text only with no guide and no sample, and says so. Stated once, in Voice; the "Before step 1" and Locations text only point to it.
3. **Guide overrides patterns** (2026-11-27). Voice: a guide ruling on a construction wins over a numbered pattern; the construction is not listed as a remaining tell. Where the guide and a pasted sample disagree, the guide wins. §8 (dashes) carries a short cross-reference to this rule.
4. **Workflow scope** (2026-11-27; extended 2026-11-28). How to work: in the article workflow, and in the humanize step of `colleague-recommendation` (where it also adds no opinion or reaction and keeps the sentences the file lists as the author's own), the skill edits sentences and phrasing only, and lists tells that need restructuring under "Needs a structural fix". Upstream behaviour stands on other text.
5. **Markers preserved** (2026-11-27). How to work: `[NEEDS INPUT: ...]`, `[unverified]`, `[LINK: ...]`, `[SOURCE: ...]`, claims lists and `## Notes` blocks stay unchanged and attached to their claims.
6. **Write target and review hash** (2026-11-27). What to return: file mode on an article edits `articles/<folder>/article.md` in place and reports a summary; the draft is hashed again if the pass runs after a persona round.
7. **Missing files** (2026-11-27). Locations: a failed `paths --require-private` or an absent guide is reported, never skipped silently.
8. **Employer judgments** (2026-11-27). How to work: a sentence that passes judgment on an employer, as the standing rules define it, is left as written even if it contains a tell, and listed for the author under its own heading, "Employer judgments", after the remaining patterns, in every mode.
9. **Leading word and chosen opening** (2026-11-28). How to work: the leading word stays as recorded in `outline.md`, and the chosen opening's angle is left to the refining pass; a tell in the opening is listed under "Needs a structural fix".
10. **Evals** (2026-11-27). `evals/evals.json` holds three local evals for items 3 to 5, a fourth for item 9 (2026-11-28), a fifth for item 11 (2026-12-20), and a sixth for item 12 (2026-12-21).
11. **No added detail** (2026-12-20, at the refresh to 5.0.2). How to work: upstream 4.0.0 and later let the skill add a true detail the draft lacks. In the article workflow and the humanize step of `colleague-recommendation` the skill adds no fact, figure, source, name, example or detail and does no arithmetic that makes a new figure; a generic passage stays and is listed for the author under "Needs a structural fix", marked "needs author's detail" (the heading the two workflows already read). Upstream behaviour stands on other text. Reason: no fact may be added or dropped in those workflows (writing `AGENTS.md`, rule 5).
12. **Report first on approved text** (2026-12-21). Article file mode: when the request that starts the pass says the author has already approved the wording, the pass writes nothing and lists suggested edits (section, current text, suggested text, pattern or reason); the agent applies only the ones the author picks. The skill does not guess that text is approved; with nothing said, in-place editing (item 6) stands. The other lists are reported as in file mode. Reason: text the author dictated and approved section by section should not change without the author's pick.

Every local addition sits between `<!-- LOCAL ... -->` and `<!-- /LOCAL -->` comments in `SKILL.md`, except the one-phrase note at the start of the §8 rule.

Since the refresh to 5.0.2 (2026-12-20) the local blocks are placed differently, because upstream was restructured: the `LOCAL` block with Locations follows the opening paragraph; the toolkit rules (changes 4, 5, 8, 9, 11) follow "What to protect"; the voice rules (2, 3) follow the "Voice" heading; the article file mode (6, 12) follows the "What to return" file paragraphs. Where upstream now says what a local rule said (quotations and conclusions are protected; a sample overrides the patterns), the local text keeps only what upstream does not. Upstream's return rule for pasted text (only the finished writing) stands on other text; the article file mode wins in the article workflow.

## How it is used
Use file mode on `article.md` after `article-refiner` and before the author reads the draft. For a dictated article the author has approved section by section, `article-refiner` may be skipped, and the pass runs in report-first mode (change 12): it edits nothing and lists suggestions. The draft is then hashed and goes to the persona round (`draft-persona-fanout`). It is a prose pass only: code, paths, YAML frontmatter and link targets stay unchanged, and no fact may be added or dropped.

## Refresh checklist (on a new upstream pin)
1. Fetch the new commit's `SKILL.md` and `LICENSE` (`gh api repos/blader/humanizer/contents/...?ref=<sha>`); record the commit and tree.
2. Read the whole new `SKILL.md` before installing (it is instructions to an agent); diff it against this pin.
3. Re-apply the credit line; update this file's pin, tree and version.
4. Re-apply local changes 2 to 9, 11 and 12 above (the `LOCAL` blocks and the §8 note), then check that `evals/evals.json` still matches the skill's behaviour.
