# Publish

1. Before uploading, the author runs `scripts/writing header check <folder-name>`,
   which must pass, and fixes anything stale. The header's `alt` text is in
   `header.toml`; paste it into the image's alt field when uploading.
2. Before uploading, the author runs `scripts/writing figure check <folder-name>`
   for an article with figures, which must pass, and fixes anything stale. Paste
   each figure's alt text from `figures/ALT-TEXT.md` into the image's alt field
   when uploading it.
3. The author publishes the final article by hand on Substack and provides the
   public link and publication date. The agent prepares a 20–120 word summary
   for approval.
4. The agent previews the entry and status updates with
   `scripts/writing publish <folder-name> --url URL --date YYYY-MM-DD --summary TEXT`.
   Without `--yes` the command only previews and exits with status 4. The author
   checks the exact preview.
5. The author repeats `scripts/writing publish` with `--yes` after approving the
   wording. The command runs the guard and records the entry and private statuses.
6. The author runs `scripts/guard --all` before committing the entry, resolves
   any reported findings, and reruns the command.
