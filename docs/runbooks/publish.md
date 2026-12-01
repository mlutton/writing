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
6. Run `scripts/guard --all` before committing the entry. If it reports
   findings, fix them and run the guard again.
7. The publish command changes both repos, so it leads to two pull requests. Merge the public repo's entry first. The private repo's check (`scripts/writing check`) fails with `entry-missing` until the entry is on the public repo's `main`; if it already failed, re-run it after the public merge.
