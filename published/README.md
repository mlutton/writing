# Published entries

Create one Markdown file per published article. Include a short summary after the frontmatter. Seeded entries carry the article's published subtitle or opening sentences. The full article text stays in the private repo.

```yaml
---
title: How to Keep a Field Notebook
status: published
published_date: 2026-01-15
url: https://example.org/field-notebook
series: Field Notes
---
```

The `series` field is optional.

An entry's filename matches the name of the private article folder, whose date is the working date. `published_date` is the date the article went live, so the two can differ.
