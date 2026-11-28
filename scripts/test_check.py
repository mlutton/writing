"""Test `scripts/writing check` against small fictional private repos."""

import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parent


def digest(value):
    """The key form of a value taken from a file."""
    return "v-" + hashlib.sha256(value.encode("utf-8")).hexdigest()[:10]


OTHER = "article-status:articles/2026-02-01-other/article.md:" + digest("finished")
TWO = "article-status:articles/2026-02-02-two/article.md:" + digest("odd")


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
        self.assertEqual(self.new_keys(), [OTHER])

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
                         ["series-part-duplicate:articles/2026-02-01-draft-part/article.md:" + digest("tools") + "/1"])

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
            "2026-02-02-b": ("no-such-topic", "topic-link:articles/2026-02-02-b/article.md:missing:" + digest("no-such-topic")),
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
            "topic-fields:topics/bad-origin.md:origin-value:" + digest("guessed"),
            "topic-fields:topics/bad-status.md:status-value:" + digest("done"),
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
        self.assertEqual(self.new_keys(), sorted([
            "dead-path:guides/voice.md:" + digest("research/gone.md"),
            "dead-path:guides/voice.md:" + digest("topics/gone.md"),
        ]))

    def test_secret_reports_file_and_line_never_the_match(self):
        token = "gh" + "p_" + "a" * 36
        (self.private / "guides" / "notes.md").write_text(f"ok\nkey {token}\n")
        subprocess.run(["git", "add", "-A"], cwd=self.private, check=True)
        result = self.run_check(code=1)
        self.assertIn("secret:guides/notes.md:1", result.stdout)
        self.assertIn("line 2", result.stdout)
        self.assertNotIn(token, result.stdout + result.stderr)
        self.assertNotIn(token, self.run_check("--json").stdout)

    def test_secret_only_in_tracked_files(self):
        token = "gh" + "p_" + "a" * 36
        (self.private / "guides" / "notes.md").write_text(f"{token}\n")
        self.assertEqual(self.new_keys(), [])

    # Keys never echo raw text.

    def test_missing_status_has_its_own_token(self):
        self.article("2026-02-01-other", status="draft", drop=("status",))
        self.assertEqual(self.new_keys(),
                         ["article-status:articles/2026-02-01-other/article.md:missing"])

    def test_secret_like_and_odd_values_never_appear_anywhere(self):
        values = {
            "hex": "0123456789abcdef0123456789abcdef01234567",
            "lowercased key": "akia" + "abcd1234efgh5678",
            "base64": "dGhpcyBpcyBhIHRva2Vu+Zm9vYmFy/ZGF0YQ==",
            "long": "s" * 200,
            "spaced": "Caf\u00e9 \u00fcn\u00efcode words here",
        }
        for number, (name, value) in enumerate(values.items(), 1):
            with self.subTest(name=name):
                self.article(f"2026-02-0{number}-odd", status=value, series=value, part="4",
                             topic=None)
                self.article(f"2026-03-0{number}-twin", status="draft", series=value, part="4")
                self.topic(f"odd-{number}", status=value, origin=value)
        result = self.run_check("--json", "--write-baseline", code=0)
        baseline = (self.private / "settings" / "check-baseline.txt").read_text(
            encoding="utf-8")
        listing = self.run_check().stdout
        for name, value in values.items():
            for where in (result.stdout, result.stderr, baseline, listing):
                self.assertNotIn(value, where, name)
        self.assertEqual(self.new_keys(), [])
        self.assertIn(digest(values["hex"]), baseline)

    def test_messages_say_the_value_is_not_shown(self):
        self.article("2026-02-01-other", status="finished")
        message = self.keys()["new"][0]["message"]
        self.assertIn("value not shown", message)
        self.assertNotIn("finished", message)

    def test_different_unknown_values_on_one_note_are_different_keys(self):
        self.topic("t", origin="first guess")
        first = self.new_keys()
        self.topic("t", origin="second guess")
        second = self.new_keys()
        self.assertEqual(len(first), 1)
        self.assertEqual(len(second), 1)
        self.assertNotEqual(first, second)
        self.assertTrue(first[0].endswith(":origin-value:" + digest("first guess")))
        self.baseline(*first)
        self.assertEqual(self.new_keys(), second)

    def test_a_dead_path_keeps_its_key_when_another_is_inserted_above(self):
        guide = self.private / "guides" / "g.md"
        guide.write_text("`research/two.md`\n")
        before = self.new_keys()
        guide.write_text("`research/one.md` and `research/two.md`\n")
        after = self.new_keys()
        self.assertIn(before[0], after)
        self.assertEqual(len(after), 2)

    def test_topic_and_duplicate_key_values_are_digested(self):
        self.article("2026-02-01-a", status="draft", topic="no-such-topic")
        path = self.private / "topics" / "dup.md"
        path.write_text("---\nstatus: proposed\norigin: idea\nfirst_seen: 2026-01-01\n"
                        "Token-AbC: x\nToken-AbC: y\n---\n")
        keys = self.new_keys()
        self.assertIn("frontmatter-duplicate-key:topics/dup.md:" + digest("Token-AbC"), keys)
        self.assertIn("topic-link:articles/2026-02-01-a/article.md:missing:"
                      + digest("no-such-topic"), keys)

    def test_secret_keys_stay_readable_with_a_count(self):
        token = "gh" + "p_" + "a" * 36
        (self.private / "guides" / "notes.md").write_text(f"{token}\n")
        subprocess.run(["git", "add", "-A"], cwd=self.private, check=True)
        self.assertEqual(self.new_keys(), ["secret:guides/notes.md:1"])

    def test_missing_values_keep_fixed_tokens(self):
        self.article("2026-02-01-other", status="draft", drop=("status",))
        path = self.private / "articles" / "2026-02-02-bare" / "article.md"
        path.parent.mkdir()
        path.write_text("No frontmatter.\n")
        self.assertEqual(self.new_keys(), [
            "article-status:articles/2026-02-01-other/article.md:missing",
            "article-status:articles/2026-02-02-bare/article.md:no-frontmatter",
        ])

    def test_topic_link_missing_names_a_safe_slug(self):
        self.article("2026-02-01-a", status="draft", topic="no-such-topic")
        self.assertEqual(self.new_keys(),
                         ["topic-link:articles/2026-02-01-a/article.md:missing:" + digest("no-such-topic")])

    def test_a_different_bad_value_is_a_new_key(self):
        self.topic("t", status="done")
        self.baseline("topic-fields:topics/t.md:status-value:" + digest("done"))
        self.run_check(code=0)
        self.topic("t", status="finished")
        self.assertEqual(self.new_keys(), ["topic-fields:topics/t.md:status-value:" + digest("finished")])

    def test_secret_keys_count_occurrences_not_lines(self):
        token = "gh" + "p_" + "a" * 36
        (self.private / "guides" / "notes.md").write_text(f"{token}\nok\nok\n{token}\n")
        subprocess.run(["git", "add", "-A"], cwd=self.private, check=True)
        keys = self.new_keys()
        self.assertEqual(keys, ["secret:guides/notes.md:1", "secret:guides/notes.md:2"])
        (self.private / "guides" / "notes.md").write_text(f"x\ny\n{token}\nok\n{token}\n")
        self.assertEqual(self.new_keys(), keys)

    # Series parts.

    def test_series_parts_compare_as_numbers(self):
        for number, part in enumerate(("2", "02", "2.0")):
            self.article(f"2026-02-0{number + 1}-p", status="draft", series="tools", part=part)
        self.article("2026-02-09-q", status="draft", series="tools", part="2")
        keys = self.new_keys()
        self.assertEqual(len(keys), 3, keys)
        self.assertTrue(all(k.endswith(":" + digest("tools") + "/2") for k in keys), keys)

    def test_quoted_and_plain_numbers_match(self):
        self.article("2026-02-01-a", status="draft", series="tools", part="'1'")
        self.assertEqual(self.new_keys(),
                         ["series-part-duplicate:articles/2026-02-01-a/article.md:" + digest("tools") + "/1"])

    def test_non_numeric_parts_stay_as_written(self):
        self.article("2026-02-01-a", status="draft", series="tools", part="intro")
        self.article("2026-02-02-b", status="draft", series="tools", part="intro")
        self.article("2026-02-03-c", status="draft", series="tools", part="outro")
        self.assertEqual(self.new_keys(),
                         ["series-part-duplicate:articles/2026-02-02-b/article.md:" + digest("tools") + "/" + digest("intro")])

    # Dead paths.

    def test_dead_path_strips_line_suffixes_skips_fences_and_walks_subfolders(self):
        (self.private / "research").mkdir()
        (self.private / "research" / "real.md").write_text("x\n")
        (self.private / "guides" / "deep" / "er").mkdir(parents=True)
        (self.private / "guides" / "deep" / "er" / "g.md").write_text(
            "`research/real.md:12`, `research/real.md:12:3`, `research/gone.md:7`\n"
            "```\n`research/in-fence.md`\n```\n"
            "~~~sh\n`research/in-tilde.md`\n~~~\n"
            "`docs/anything.md`\n`research/after.md`\n")
        self.assertEqual(self.new_keys(), sorted([
            "dead-path:guides/deep/er/g.md:" + digest("research/after.md"),
            "dead-path:guides/deep/er/g.md:" + digest("research/gone.md"),
        ]))

    # Folders and duplicate keys.

    def test_odd_article_folders_are_findings(self):
        (self.private / "articles" / "scratch").mkdir()
        (self.private / "articles" / "2026-03-01-empty").mkdir()
        (self.private / "articles" / "stray.md").write_text("not a folder\n")
        self.assertEqual(self.new_keys(), [
            "article-folder:articles/2026-03-01-empty",
            "article-folder:articles/scratch",
        ])

    def test_duplicate_frontmatter_keys(self):
        path = self.article("2026-02-01-dup", status="draft")
        path.write_text("---\ntitle: A\nstatus: draft\nstatus: published\n---\n")
        self.assertEqual(self.new_keys(),
                         ["frontmatter-duplicate-key:articles/2026-02-01-dup/article.md:" + digest("status")])

    def test_every_code_the_module_can_emit_is_listed(self):
        sys.path.insert(0, str(SCRIPTS))
        import writing_check
        tree = ast.parse((SCRIPTS / "writing_check.py").read_text(encoding="utf-8"))
        literal = {node.args[0].value for node in ast.walk(tree)
                   if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Finding"
                   and node.args and isinstance(node.args[0], ast.Constant)}
        self.assertEqual(literal, set(writing_check.CODES))
        with self.assertRaises(AssertionError):
            writing_check.Finding("not-a-code", "x")

    def test_runbook_list_of_codes_equals_the_code_list(self):
        sys.path.insert(0, str(SCRIPTS))
        import writing_check
        runbook = (SCRIPTS.parent / "docs" / "runbooks" / "check-the-records.md").read_text()
        listed = set()
        for line in runbook.splitlines():
            if line.startswith("   - `"):
                listed.update(re.findall(r"`([a-z-]+)`", line.split(":", 1)[0]))
        self.assertEqual(listed, set(writing_check.CODES))
        self.assertIn(f"{len(writing_check.CODES)} finding codes", runbook)

    def test_docstring_list_of_codes_equals_the_code_list(self):
        sys.path.insert(0, str(SCRIPTS))
        import writing_check
        doc = " ".join(writing_check.__doc__.split())
        match = re.search(r"CODES\): (.*?)\. A finding", doc)
        self.assertTrue(match)
        self.assertEqual({c.strip() for c in match[1].split(",")}, set(writing_check.CODES))
        self.assertIn(f"{len(writing_check.CODES)} finding codes", doc)

    # Robustness.

    def test_huge_and_odd_series_parts_never_crash(self):
        huge = "9" * 400
        for number, part in enumerate((huge, huge, "9007199254740993", "9007199254740992",
                                       "nan", "nan", "inf", "1e5", "1e5", "02", "2.0", "2.50",
                                       "2.5"), 1):
            self.article(f"2026-02-{number:02d}-p", status="draft", series="tools", part=part)
        result = self.run_check("--json", code=1)
        self.assertNotIn("Traceback", result.stderr)
        keys = [k for k in self.new_keys() if k.startswith("series-part-duplicate:")]
        tails = sorted(k.rsplit(":", 1)[1].split("/", 1)[1] for k in keys)
        self.assertEqual(tails, sorted([
            digest(huge), digest("nan"), digest("1e5"), "2", "2.5"]))

    def test_distinct_big_numbers_are_not_equal(self):
        self.article("2026-02-01-a", status="draft", series="tools", part="9007199254740993")
        self.article("2026-02-02-b", status="draft", series="tools", part="9007199254740992")
        self.assertEqual(self.new_keys(), [])

    def test_an_error_in_one_file_becomes_a_finding(self):
        sys.path.insert(0, str(SCRIPTS))
        import writing_check
        self.topic("boom")
        self.topic("fine", status="done")
        real = writing_check.read_fields

        def explode(path):
            if path.name == "boom.md":
                raise RuntimeError("secret detail from the file")
            return real(path)

        writing_check.read_fields = explode
        try:
            found = writing_check.find_findings(self.public, self.private)
        finally:
            writing_check.read_fields = real
        by_key = {f.key: f for f in found}
        self.assertIn("check-error:topics/boom.md", by_key)
        message = by_key["check-error:topics/boom.md"].message
        self.assertIn("RuntimeError", message)
        self.assertNotIn("secret detail", message)
        self.assertIn("topic-fields:topics/fine.md:status-value:" + digest("done"), by_key)

    # Nits.

    def test_a_dangling_symlink_under_articles_is_a_finding(self):
        (self.private / "articles" / "2026-03-01-gone").symlink_to("nowhere")
        self.assertEqual(self.new_keys(), ["article-folder:articles/2026-03-01-gone"])

    def test_indented_code_blocks_are_skipped_and_list_continuations_are_not(self):
        (self.private / "guides" / "g.md").write_text(
            "Text.\n\n    `research/in-code.md`\n\n"
            "- item\n\n    `research/in-list.md`\n\n"
            "Paragraph.\n    `research/lazy.md`\n")
        keys = self.new_keys()
        self.assertEqual(keys, sorted([
            "dead-path:guides/g.md:" + digest("research/in-list.md"),
            "dead-path:guides/g.md:" + digest("research/lazy.md")]))

    @unittest.skipIf(os.geteuid() == 0, "root ignores folder permissions")
    def test_read_only_folder_explains_the_baseline_was_not_written(self):
        self.article("2026-02-01-other", status="finished")
        folder = self.private / "settings"
        folder.chmod(0o555)
        try:
            result = self.run_check("--write-baseline", code=2)
        finally:
            folder.chmod(0o755)
        self.assertIn("baseline could not be written", result.stderr)
        self.assertIn("settings/check-baseline.txt", result.stderr)
        self.assertNotIn(".check-baseline-", result.stderr)

    def test_comments_above_keys_survive_a_second_write(self):
        self.article("2026-02-01-other", status="finished")
        self.run_check("--write-baseline", code=0)
        path = self.private / "settings" / "check-baseline.txt"
        path.write_text(path.read_text().replace(OTHER, "# an odd status\n" + OTHER))
        self.run_check("--write-baseline", code=0)
        self.assertIn("# an odd status\n" + OTHER, path.read_text())

    # Baseline.

    def test_baseline_splits_known_new_and_stale(self):
        self.article("2026-02-01-other", status="finished")
        self.article("2026-02-02-two", status="odd")
        self.baseline("# header", "",
                      OTHER,
                      "topic-fields:topics/long-gone.md:origin-missing")
        result = self.keys()
        self.assertFalse(result["ok"])
        self.assertEqual([i["key"] for i in result["new"]],
                         [TWO])
        self.assertEqual([i["key"] for i in result["known"]],
                         [OTHER])
        self.assertEqual(result["stale"], ["topic-fields:topics/long-gone.md:origin-missing"])

    def test_known_findings_pass_and_stale_only_warns(self):
        self.article("2026-02-01-other", status="finished")
        self.baseline(OTHER,
                      "dead-path:guides/old.md:research/old.md")
        result = self.run_check(code=0)
        self.assertIn("known: 1", result.stdout)
        self.assertIn("stale: 1", result.stdout)
        self.assertIn("dead-path:guides/old.md:research/old.md", result.stdout)

    def test_human_output_lists_new_findings_first(self):
        self.article("2026-02-01-other", status="finished")
        self.article("2026-02-02-two", status="odd")
        self.baseline(OTHER)
        lines = self.run_check(code=1).stdout.splitlines()
        self.assertTrue(lines[0].startswith("new:"), lines)
        self.assertIn(TWO, lines[1])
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
        self.assertIn(OTHER, text)
        self.assertNotIn("old.md", text)
        self.run_check(code=0)

    def test_write_baseline_creates_the_file_with_a_header(self):
        self.article("2026-02-01-other", status="finished")
        self.run_check("--write-baseline", code=0)
        text = (self.private / "settings" / "check-baseline.txt").read_text()
        self.assertTrue(text.startswith("#"))
        self.assertIn(OTHER, text)

    def test_baseline_tolerates_a_byte_order_mark(self):
        self.article("2026-02-01-other", status="finished")
        (self.private / "settings" / "check-baseline.txt").write_bytes(
            b"\xef\xbb\xbf" + OTHER.encode() + b"\n")
        self.run_check(code=0)

    def test_undecodable_baseline_is_a_clear_error(self):
        (self.private / "settings" / "check-baseline.txt").write_bytes(b"\xff\xfe\x00bad\n")
        result = self.run_check(code=2)
        self.assertIn("check-baseline.txt", result.stderr)

    def test_baseline_that_is_a_directory_is_a_clear_error(self):
        (self.private / "settings" / "check-baseline.txt").mkdir()
        result = self.run_check(code=2)
        self.assertIn("check-baseline.txt", result.stderr)
        self.run_check("--write-baseline", code=2)

    def test_write_baseline_keeps_comments_and_blank_lines_in_place(self):
        self.article("2026-02-01-other", status="finished")
        self.article("2026-02-02-two", status="odd")
        original = ("# top\n\n# about the first\n"
                    + OTHER + "\n"
                    "\n# about the stale one\nentry-orphan:published/old.md\n\n# end\n")
        (self.private / "settings" / "check-baseline.txt").write_text(original)
        result = self.run_check("--write-baseline", "--json", code=0)
        text = (self.private / "settings" / "check-baseline.txt").read_text()
        self.assertEqual(text, "# top\n\n# about the first\n"
                         + OTHER + "\n"
                         "\n# about the stale one\n\n# end\n"
                         + TWO + "\n")
        wrote = json.loads(result.stdout)["wrote"]
        self.assertEqual(wrote["added"], [TWO])
        self.assertEqual(wrote["removed"], ["entry-orphan:published/old.md"])

    def test_write_baseline_prints_added_keys(self):
        self.article("2026-02-01-other", status="finished")
        out = self.run_check("--write-baseline", code=0).stdout
        self.assertIn("added: 1", out)
        self.assertIn("  " + OTHER, out)

    def test_write_baseline_is_atomic_and_leaves_no_temporary_files(self):
        self.article("2026-02-01-other", status="finished")
        self.run_check("--write-baseline", code=0)
        self.assertEqual([p.name for p in (self.private / "settings").iterdir()],
                         ["check-baseline.txt"])

    def test_write_baseline_without_json_has_no_wrote_field(self):
        self.assertNotIn("wrote", self.keys())

    # Setup errors.

    def test_requires_the_private_repo(self):
        env = {k: v for k, v in self.env.items() if k != "WRITING_PRIVATE"}
        result = subprocess.run([str(self.script), "check"], cwd=self.public, env=env,
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 3)


if __name__ == "__main__":
    unittest.main()
