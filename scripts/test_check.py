"""Test `scripts/writing check` against small fictional private repos."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parent


class CheckTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=SCRIPTS.parent)
        self.addCleanup(temporary.cleanup)
        workspace = Path(temporary.name)
        self.public = workspace / "public"
        self.private = workspace / "private"
        (self.public / "scripts").mkdir(parents=True)
        for name in ("writing", "writing_check.py", "guard"):
            shutil.copy2(SCRIPTS / name, self.public / "scripts" / name)
        self.script = self.public / "scripts" / "writing"
        (self.public / "published").mkdir()
        for name in ("articles", "topics", "guides", "settings"):
            (self.private / name).mkdir(parents=True)
        self.env = {**os.environ, "WRITING_PRIVATE": str(self.private)}
        subprocess.run(["git", "init", "-q"], cwd=self.private, check=True)
        # A clean baseline: one published article with its entry and one topic.
        self.topic("shelves")
        self.article("2026-01-10-label-the-shelves", series="tools", part="1",
                     topic="shelves")
        self.entry("2026-01-10-label-the-shelves", series="tools")

    # Fixture helpers.

    def topic(self, slug, status="proposed", origin="idea", first_seen="2026-01-01",
              drop=()):
        fields = {"status": status, "origin": origin, "first_seen": first_seen}
        for key in drop:
            fields.pop(key)
        text = "".join(f"{key}: {value}\n" for key, value in fields.items())
        (self.private / "topics" / f"{slug}.md").write_text(f"---\n{text}---\n\n# Topic\n")

    def article(self, folder, status="published", title="Label the shelves",
                url="https://example.org/shelves", published="2026-01-11",
                series=None, part=None, topic=None, drop=()):
        fields = {"title": f'"{title}"', "status": status}
        if status == "published":
            fields["published_date"] = published
            fields["url"] = f'"{url}"'
        if series:
            fields["series"] = f'"{series}"'
        if part:
            fields["series_part"] = part
        if topic:
            fields["topic"] = topic
        for key in drop:
            fields.pop(key, None)
        text = "".join(f"{key}: {value}\n" for key, value in fields.items())
        path = self.private / "articles" / folder / "article.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\n{text}---\n\nBody.\n")
        return path

    def entry(self, folder, title="Label the shelves", url="https://example.org/shelves",
              published="2026-01-11", series=None):
        text = (f'---\ntitle: "{title}"\nstatus: published\npublished_date: {published}\n'
                f'url: "{url}"\n')
        if series:
            text += f'series: "{series}"\n'
        (self.public / "published" / f"{folder}.md").write_text(text + "---\n\nSummary.\n")

    def baseline(self, *lines):
        (self.private / "settings" / "check-baseline.txt").write_text("\n".join(lines) + "\n")

    def run_check(self, *args, code=None):
        result = subprocess.run([str(self.script), "check", *args], cwd=self.public,
                                env=self.env, text=True, capture_output=True)
        if code is not None:
            self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result

    def keys(self, *args):
        result = self.run_check("--json", *args)
        return json.loads(result.stdout)

    def new_keys(self):
        return sorted(item["key"] for item in self.keys()["new"])

    # Each finding type.

    def test_clean_repo_passes(self):
        result = self.run_check("--json", code=0)
        self.assertEqual(json.loads(result.stdout), {
            "ok": True, "new": [], "known": [], "stale": [],
        })

    def test_article_status_unknown(self):
        self.article("2026-02-01-other", status="finished")
        self.assertEqual(self.new_keys(), ["article-status:articles/2026-02-01-other/article.md:finished"])

    def test_article_without_frontmatter(self):
        path = self.private / "articles" / "2026-02-01-bare" / "article.md"
        path.parent.mkdir()
        path.write_text("No frontmatter here.\n")
        self.assertEqual(self.new_keys(), ["article-status:articles/2026-02-01-bare/article.md:no-frontmatter"])

    def test_published_fields(self):
        for drop, detail in (("url", "url"), ("published_date", "published_date")):
            with self.subTest(drop=drop):
                self.article("2026-01-10-label-the-shelves", series="tools", part="1",
                             topic="shelves", drop=(drop,))
                self.assertEqual(
                    [k for k in self.new_keys() if k.startswith("published-fields:")],
                    [f"published-fields:articles/2026-01-10-label-the-shelves/article.md:{detail}"])

    def test_published_date_must_be_valid(self):
        self.article("2026-01-10-label-the-shelves", series="tools", part="1",
                     topic="shelves", published="2026-13-45")
        self.assertIn(
            "published-fields:articles/2026-01-10-label-the-shelves/article.md:published_date",
            self.new_keys())

    def test_entry_missing_and_orphan(self):
        (self.public / "published" / "2026-01-10-label-the-shelves.md").rename(
            self.public / "published" / "2026-03-03-stray.md")
        self.assertEqual(self.new_keys(), [
            "entry-missing:articles/2026-01-10-label-the-shelves/article.md",
            "entry-orphan:published/2026-03-03-stray.md",
        ])

    def test_entry_for_unpublished_article_is_an_orphan(self):
        self.article("2026-01-10-label-the-shelves", status="draft", series="tools",
                     part="1", topic="shelves")
        self.assertEqual(self.new_keys(), ["entry-orphan:published/2026-01-10-label-the-shelves.md"])

    def test_published_readme_is_not_an_entry(self):
        (self.public / "published" / "README.md").write_text("# Published\n")
        self.assertEqual(self.new_keys(), [])

    def test_entry_mismatch_names_each_field(self):
        folder = "2026-01-10-label-the-shelves"
        cases = {
            "title": dict(title="Another title", series="tools"),
            "url": dict(url="https://example.org/other", series="tools"),
            "published_date": dict(published="2026-01-12", series="tools"),
            "series": dict(series="elsewhere"),
        }
        for field, options in cases.items():
            with self.subTest(field=field):
                self.entry(folder, **options)
                self.assertEqual(
                    self.new_keys(),
                    [f"entry-mismatch:articles/{folder}/article.md:{field}"])
        self.entry(folder, series="tools")
        self.assertEqual(self.new_keys(), [])

    def test_series_part_duplicate_flags_the_unpublished_twin(self):
        self.article("2026-02-01-draft-part", status="draft", series="tools", part="1")
        self.assertEqual(self.new_keys(),
                         ["series-part-duplicate:articles/2026-02-01-draft-part/article.md:tools/1"])

    def test_series_part_standalone_and_missing_are_ignored(self):
        self.article("2026-02-01-a", status="draft", series="tools", part="standalone")
        self.article("2026-02-02-b", status="draft", series="tools", part="standalone")
        self.article("2026-02-03-c", status="draft", series="tools")
        self.article("2026-02-04-d", status="draft", series="tools")
        self.article("2026-02-05-e", status="draft", series="other", part="1")
        self.assertEqual(self.new_keys(), [])

    def test_topic_link(self):
        cases = {
            "2026-02-01-a": ("[[shelves]]", "topic-link:articles/2026-02-01-a/article.md:not-a-slug"),
            "2026-02-02-b": ("no-such-topic", "topic-link:articles/2026-02-02-b/article.md:missing"),
            "2026-02-03-c": ("shelves", None),
        }
        for folder, (topic, _) in cases.items():
            self.article(folder, status="draft", topic=f'"{topic}"' if "[" in topic else topic)
        self.assertEqual(self.new_keys(), sorted(key for _, key in cases.values() if key))

    def test_topic_fields(self):
        self.topic("no-origin", drop=("origin",))
        self.topic("bad-status", status="done")
        self.topic("bad-origin", origin="guessed")
        self.assertEqual(self.new_keys(), [
            "topic-fields:topics/bad-origin.md:origin-value",
            "topic-fields:topics/bad-status.md:status-value",
            "topic-fields:topics/no-origin.md:origin-missing",
        ])

    def test_dead_path_in_guides(self):
        (self.private / "research").mkdir()
        (self.private / "research" / "real.md").write_text("x\n")
        (self.private / "guides" / "voice.md").write_text(
            "See `research/real.md`, `research/gone.md`, [x](topics/gone.md#part),\n"
            "`personas/*.md`, `docs/<name>.md`, `scripts/other.py` and "
            "`research/gone.md` again.\n")
        (self.private / "articles" / "notes.md").write_text("`research/elsewhere.md`\n")
        self.assertEqual(self.new_keys(), [
            "dead-path:guides/voice.md:research/gone.md",
            "dead-path:guides/voice.md:topics/gone.md",
        ])

    def test_secret_reports_file_and_line_never_the_match(self):
        token = "gh" + "p_" + "a" * 36
        (self.private / "guides" / "notes.md").write_text(f"ok\nkey {token}\n")
        subprocess.run(["git", "add", "-A"], cwd=self.private, check=True)
        result = self.run_check(code=1)
        self.assertIn("secret:guides/notes.md:2", result.stdout)
        self.assertNotIn(token, result.stdout + result.stderr)
        self.assertNotIn(token, self.run_check("--json").stdout)

    def test_secret_only_in_tracked_files(self):
        token = "gh" + "p_" + "a" * 36
        (self.private / "guides" / "notes.md").write_text(f"{token}\n")
        self.assertEqual(self.new_keys(), [])

    # Baseline.

    def test_baseline_splits_known_new_and_stale(self):
        self.article("2026-02-01-other", status="finished")
        self.article("2026-02-02-two", status="odd")
        self.baseline("# header", "",
                      "article-status:articles/2026-02-01-other/article.md:finished",
                      "topic-fields:topics/long-gone.md:origin-missing")
        result = self.keys()
        self.assertFalse(result["ok"])
        self.assertEqual([i["key"] for i in result["new"]],
                         ["article-status:articles/2026-02-02-two/article.md:odd"])
        self.assertEqual([i["key"] for i in result["known"]],
                         ["article-status:articles/2026-02-01-other/article.md:finished"])
        self.assertEqual(result["stale"], ["topic-fields:topics/long-gone.md:origin-missing"])

    def test_known_findings_pass_and_stale_only_warns(self):
        self.article("2026-02-01-other", status="finished")
        self.baseline("article-status:articles/2026-02-01-other/article.md:finished",
                      "dead-path:guides/old.md:research/old.md")
        result = self.run_check(code=0)
        self.assertIn("known: 1", result.stdout)
        self.assertIn("stale: 1", result.stdout)
        self.assertIn("dead-path:guides/old.md:research/old.md", result.stdout)

    def test_human_output_lists_new_findings_first(self):
        self.article("2026-02-01-other", status="finished")
        self.article("2026-02-02-two", status="odd")
        self.baseline("article-status:articles/2026-02-01-other/article.md:finished")
        lines = self.run_check(code=1).stdout.splitlines()
        self.assertTrue(lines[0].startswith("new:"), lines)
        self.assertIn("article-status:articles/2026-02-02-two/article.md:odd", lines[1])
        self.assertEqual(lines[-2:], ["known: 1", "stale: 0"])

    def test_check_never_writes_without_the_flag(self):
        self.article("2026-02-01-other", status="finished")
        before = sorted(p.relative_to(self.private).as_posix()
                        for p in self.private.rglob("*") if ".git/" not in p.as_posix())
        self.run_check(code=1)
        after = sorted(p.relative_to(self.private).as_posix()
                       for p in self.private.rglob("*") if ".git/" not in p.as_posix())
        self.assertEqual(before, after)
        self.assertFalse((self.private / "settings" / "check-baseline.txt").exists())

    def test_write_baseline_records_current_findings_and_keeps_comments(self):
        self.article("2026-02-01-other", status="finished")
        self.baseline("# keep this note", "entry-orphan:published/old.md")
        self.run_check("--write-baseline", code=0)
        text = (self.private / "settings" / "check-baseline.txt").read_text()
        self.assertIn("# keep this note", text)
        self.assertIn("article-status:articles/2026-02-01-other/article.md:finished", text)
        self.assertNotIn("old.md", text)
        self.run_check(code=0)

    def test_write_baseline_creates_the_file_with_a_header(self):
        self.article("2026-02-01-other", status="finished")
        self.run_check("--write-baseline", code=0)
        text = (self.private / "settings" / "check-baseline.txt").read_text()
        self.assertTrue(text.startswith("#"))
        self.assertIn("article-status:articles/2026-02-01-other/article.md:finished", text)

    # Setup errors.

    def test_requires_the_private_repo(self):
        env = {k: v for k, v in self.env.items() if k != "WRITING_PRIVATE"}
        result = subprocess.run([str(self.script), "check"], cwd=self.public, env=env,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 3)


if __name__ == "__main__":
    unittest.main()
