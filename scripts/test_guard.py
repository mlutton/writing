"""Exercise the guard in isolated repositories."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


GUARD = Path(__file__).resolve().with_name("guard")
HOOK = GUARD.parent.parent / ".githooks/pre-commit"
MESSAGE_HOOK = GUARD.parent.parent / ".githooks/commit-msg"


class GuardTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(dir=GUARD.parent.parent)
        self.addCleanup(temporary.cleanup)
        self.workspace = Path(temporary.name)
        self.repo = self.workspace / "public"
        self.repo.mkdir()
        self.env = os.environ.copy()
        self.env.pop("WRITING_PRIVATE", None)
        self.git("init", "-q")
        self.write("scripts/guard", GUARD.read_text(encoding="utf-8"))
        self.write("README.md", "# Sample repository\n")
        self.write(".gitignore", "settings.local.toml\n")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=True,
                       capture_output=True)

    def write(self, name, content):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")

    def run_guard(self, *args):
        return subprocess.run(
            [sys.executable, "scripts/guard", *args], cwd=self.repo, env=self.env,
            capture_output=True, text=True,
        )

    def assert_finding(self, result, path, rule, line=1):
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f"{path}:{line}: {rule}: ", result.stdout)

    def test_clean_tree(self):
        self.write("published/sample.md", "---\nstatus: published\n---\nSummary.\n")
        self.write("examples/image.bin", b"\0\xff")
        self.write("docs/example.md", "person" + "@example.com\nhttp://localhost:8080\n")
        result = self.run_guard("--all")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout, "")
        self.assertIn("using built-in rules only", result.stderr)

    def test_home_paths(self):
        for value in ("/" + "home/sample/note", "/" + "Users/sample/note", "C:" + r"\Users\sample"):
            with self.subTest(value=value):
                self.write("README.md", value)
                self.assert_finding(self.run_guard("--all"), "README.md", "home-path")

    def test_private_ip_addresses(self):
        for value in ("10" + ".0.0.1", "172" + ".16.0.1", "172" + ".31.255.255",
                      "192" + ".168.0.1"):
            with self.subTest(value=value):
                self.write("README.md", f"http://{value}:8080")
                self.assert_finding(self.run_guard("--all"), "README.md", "private-ip")

    def test_email_addresses(self):
        value = "person" + "@sample.invalid"
        self.write("README.md", value)
        result = self.run_guard("README.md")
        self.assert_finding(result, "README.md", "email")
        self.assertNotIn(value, result.stdout)

    def test_the_public_attribution_address_is_allowed_but_not_other_addresses_there(self):
        self.write("README.md", "Co-Authored-By: Claude <noreply" + "@anthropic.com>\n")
        self.assertEqual(self.run_guard("--all").returncode, 0)
        self.write("README.md", "person" + "@anthropic.com\n")
        self.assert_finding(self.run_guard("--all"), "README.md", "email")

    def test_credentials(self):
        for value in ("BEGIN RSA " + "PRIVATE KEY", "gh" + "p_" + "a" * 36,
                      "github" + "_pat_" + "b" * 36, "s" + "k-" + "c" * 20,
                      "AK" + "IA" + "D" * 16):
            with self.subTest(value=value):
                self.write("README.md", value)
                result = self.run_guard("--all")
                self.assert_finding(result, "README.md", "credential")
                self.assertNotIn(value, result.stdout)

    def test_unpublished_frontmatter_statuses(self):
        for value in ("draft", "drafting", "proposed", "queued", "ready", "posted"):
            with self.subTest(value=value):
                self.write("README.md", "---\n" + f"status: '{value}' # note\n---\n")
                self.assert_finding(self.run_guard("--all"), "README.md", "draft-status", 2)

    def test_published_entry_requires_status(self):
        path = "published/sample.md"
        self.write(path, "Summary.\n")
        self.assert_finding(self.run_guard("--all"), path, "published-status")
        self.write(path, "---\n" + "status: archived\n---\n")
        self.assert_finding(self.run_guard("--all"), path, "published-status", 2)

    def test_binary_outside_examples_and_docs(self):
        self.write("skills/sample.bin", b"\0\xff")
        self.assert_finding(self.run_guard("--all"), "skills/sample.bin", "binary")

    def test_path_allowlist(self):
        for path in ("unknown.md", "personas/sample.md", "docs/personas/sample.md"):
            with self.subTest(path=path):
                self.write(path, "Sample.\n")
                self.assert_finding(self.run_guard("--all"), path, "path")

    def test_research_directory_is_private_but_research_skill_is_not(self):
        self.write("docs/research/report.md", "Sample.\n")
        self.assert_finding(self.run_guard("--all"), "docs/research/report.md", "path")
        (self.repo / "docs/research/report.md").unlink()
        self.write("skills/article-research/SKILL.md", "Writes to research/ in the private repo.\n")
        result = self.run_guard("--all")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_recommendations_directory_is_private_but_recommendation_skill_is_not(self):
        for path in ("docs/recommendations/person.md", "docs/Recommendations/person.md", "docs/recommendation/person.md"):
            with self.subTest(path=path):
                self.write(path, "Sample.\n")
                self.assert_finding(self.run_guard("--all"), path, "path")
                (self.repo / path).unlink()
        self.write("skills/colleague-recommendation/SKILL.md", "Writes to recommendations/ in the private repo.\n")
        result = self.run_guard("--all")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_person_frontmatter_is_rejected_whatever_the_status(self):
        for status in ("posted", "published", None):
            with self.subTest(status=status):
                extra = f"status: {status}\n" if status else ""
                self.write("README.md", f"---\nperson: Sample Person\n{extra}---\n")
                self.assert_finding(self.run_guard("--all"), "README.md", "person-record", 2)
        self.write("README.md", "---\nPerson: Sample Person\n---\n")
        self.assert_finding(self.run_guard("--all"), "README.md", "person-record", 2)
        self.write("README.md", "---\nperson: Sample Person\nSample.\n")
        result = self.run_guard("--all")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.write("README.md", "Sample.\n\n    person: <full name>\n")
        result = self.run_guard("--all")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_local_settings_path_is_rejected(self):
        path = "settings.local.toml"
        self.write(path, "# Local settings.\n")
        self.assert_finding(self.run_guard(path), path, "path")
        self.git("add", "-f", path)
        self.assert_finding(self.run_guard("--staged"), path, "path")

    def test_builtin_denylist_term(self):
        self.write("README.md", "INTERNAL" + " ONLY")
        self.assert_finding(self.run_guard("--all"), "README.md", "denylist")

    def test_private_denylist_from_env_or_settings(self):
        private_root = self.workspace / "private"
        settings = private_root / "settings"
        settings.mkdir(parents=True)
        term = "A confidential sample term"
        (settings / "guard-denylist.txt").write_text(
            f"# Comment\n\n{term}\nre:sample-[0-9]+\n", encoding="utf-8",
        )
        self.write("settings.local.toml", 'private_root = "../private"\n')
        self.write("README.md", term.upper() + "\nsample-42\n")
        for location in (None, str(private_root)):
            with self.subTest(location=location):
                if location is not None:
                    self.env["WRITING_PRIVATE"] = location
                    self.write("settings.local.toml", 'private_root = "../missing"\n')
                result = self.run_guard("--all")
                self.assert_finding(result, "README.md", "denylist")
                self.assert_finding(result, "README.md", "denylist", 2)
                self.assertEqual(result.stderr, "")
                self.assertNotIn(term.lower(), result.stdout.lower())

    def test_denylist_file_from_environment_wins_over_private_repo(self):
        listed = self.workspace / "ci-denylist.txt"
        term = "A confidential sample term"
        listed.write_text(f"# Comment\n{term}\nre:sample-[0-9]+\n", encoding="utf-8")
        other = self.workspace / "private"
        (other / "settings").mkdir(parents=True)
        (other / "settings/guard-denylist.txt").write_text("unrelated words\n")
        self.env["WRITING_PRIVATE"] = str(other)
        self.env["GUARD_DENYLIST_FILE"] = str(listed)
        self.write("README.md", term + "\nsample-42\nunrelated words\n")
        result = self.run_guard("--all")
        self.assert_finding(result, "README.md", "denylist")
        self.assert_finding(result, "README.md", "denylist", 2)
        self.assertNotIn("README.md:3:", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_denylist_file_that_cannot_be_read_is_an_error(self):
        self.env["GUARD_DENYLIST_FILE"] = str(self.workspace / "missing.txt")
        result = self.run_guard("--all")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")

    def make_denylist(self, name="private", words="a confidential sample term\n"):
        private_root = self.workspace / name
        (private_root / "settings").mkdir(parents=True, exist_ok=True)
        (private_root / "settings/guard-denylist.txt").write_text(words, encoding="utf-8")
        return private_root

    def make_worktree(self):
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "base")
        linked = self.workspace / "linked"
        self.git("worktree", "add", "-q", "-b", "other", str(linked))
        return linked

    def run_in(self, cwd, *args):
        return subprocess.run(
            [sys.executable, "scripts/guard", *args], cwd=cwd, env=self.env,
            capture_output=True, text=True,
        )

    def test_linked_worktree_finds_settings_in_main_worktree(self):
        self.make_denylist()
        self.write("settings.local.toml", 'private_root = "../private"\n')
        linked = self.make_worktree()
        (linked / "README.md").write_text("A confidential sample term\n", encoding="utf-8")
        result = self.run_in(linked, "--all", "--require-denylist")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("README.md:1: denylist: ", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_relative_private_root_is_relative_to_its_settings_file(self):
        self.make_denylist()
        self.write("settings.local.toml", 'private_root = "../private"\n')
        self.make_worktree()
        # A path joined to the linked root would also resolve if the worktree sat
        # beside the main one, so nest it deeper to tell the two apart.
        deeper = self.workspace / "nest" / "linked2"
        self.git("worktree", "add", "-q", "-b", "other2", str(deeper))
        (deeper / "README.md").write_text("A confidential sample term\n", encoding="utf-8")
        result = self.run_in(deeper, "--all", "--require-denylist")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("README.md:1: denylist: ", result.stdout)

    def test_current_worktree_settings_win_over_main_worktree(self):
        self.make_denylist("private", "main only term\n")
        self.make_denylist("private2", "linked only term\n")
        self.write("settings.local.toml", 'private_root = "../private"\n')
        linked = self.make_worktree()
        (linked / "settings.local.toml").write_text('private_root = "../private2"\n')
        (linked / "README.md").write_text("linked only term\nmain only term\n")
        result = self.run_in(linked, "--all", "--require-denylist")
        self.assertIn("README.md:1: denylist: ", result.stdout)
        self.assertNotIn("README.md:2:", result.stdout)

    def test_git_environment_for_another_repository_is_ignored(self):
        self.make_denylist("foreign-private", "foreign only term\n")
        foreign = self.workspace / "foreign"
        foreign.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=foreign, check=True, capture_output=True)
        (foreign / "settings.local.toml").write_text(
            'private_root = "../foreign-private"\n', encoding="utf-8")
        linked = self.make_worktree()
        # The git directory is another repo's; GIT_WORK_TREE, when set, is this repo's.
        forms = {
            "git dir and work tree": {"GIT_DIR": str(foreign / ".git"),
                                      "GIT_WORK_TREE": str(linked)},
            "git dir only": {"GIT_DIR": str(foreign / ".git")},
        }
        for name, variables in forms.items():
            with self.subTest(form=name, main_settings=False):
                self.env = {k: v for k, v in self.env.items() if not k.startswith("GIT_")}
                self.env.update(variables)
                (self.repo / "settings.local.toml").unlink(missing_ok=True)
                result = self.run_in(linked, "--all", "--require-denylist")
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        # With the main checkout's settings and list present, that list is the one applied.
        self.make_denylist("private", "main only term\n")
        self.write("settings.local.toml", 'private_root = "../private"\n')
        (linked / "README.md").write_text("main only term\nforeign only term\n")
        for name, variables in forms.items():
            with self.subTest(form=name, main_settings=True):
                self.env = {k: v for k, v in self.env.items() if not k.startswith("GIT_")}
                self.env.update(variables)
                result = self.run_in(linked, str(linked / "README.md"), "--require-denylist")
                self.assertIn("README.md:1: denylist: ", result.stdout + result.stderr)
                self.assertNotIn("README.md:2:", result.stdout)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)

    def test_require_denylist_fails_without_a_list(self):
        for args in (("--all",), ("--staged",)):
            with self.subTest(args=args):
                result = self.run_guard(*args, "--require-denylist")
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("WRITING_PRIVATE", result.stderr)
                self.assertIn("settings.local.toml", result.stderr)

    def test_require_denylist_fails_when_configured_list_is_missing(self):
        self.write("settings.local.toml", 'private_root = "../absent"\n')
        result = self.run_guard("--all", "--require-denylist")
        self.assertEqual(result.returncode, 2)
        self.assertIn("WRITING_PRIVATE", result.stderr)
        self.env["WRITING_PRIVATE"] = str(self.workspace / "absent")
        self.assertEqual(self.run_guard("--all", "--require-denylist").returncode, 2)

    def test_require_denylist_passes_with_a_list(self):
        self.write("settings.local.toml", 'private_root = "../private"\n')
        self.make_denylist()
        result = self.run_guard("--all", "--require-denylist")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")

    def test_writing_private_wins_over_settings(self):
        self.make_denylist("private", "settings term\n")
        self.make_denylist("env-private", "env term\n")
        self.write("settings.local.toml", 'private_root = "../private"\n')
        self.env["WRITING_PRIVATE"] = str(self.workspace / "env-private")
        self.write("README.md", "env term\nsettings term\n")
        result = self.run_guard("--all", "--require-denylist")
        self.assertIn("README.md:1: denylist: ", result.stdout)
        self.assertNotIn("README.md:2:", result.stdout)

    def test_without_the_flag_a_missing_list_still_falls_back(self):
        result = self.run_guard("--all")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("using built-in rules only", result.stderr)
        linked = self.make_worktree()
        result = self.run_in(linked, "--all")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("using built-in rules only", result.stderr)

    def test_denylist_file_override_satisfies_the_flag(self):
        listed = self.workspace / "ci-denylist.txt"
        listed.write_text("a confidential sample term\n")
        self.env["GUARD_DENYLIST_FILE"] = str(listed)
        self.assertEqual(self.run_guard("--all", "--require-denylist").returncode, 0)

    def test_require_denylist_messages_tell_the_cases_apart(self):
        private = self.make_denylist("private", "")
        listing = private / "settings/guard-denylist.txt"
        def fail(*needles, forbid=()):
            result = self.run_guard("--all", "--require-denylist")
            self.assertEqual(result.returncode, 2, result.stderr)
            for needle in needles:
                self.assertIn(needle, result.stderr)
            for word in forbid:
                self.assertNotIn(word, result.stderr)
        # nothing configured
        fail("no private deny list is configured")
        # empty and comments-only lists, from settings
        self.write("settings.local.toml", 'private_root = "../private"\n')
        fail("configured by settings.local.toml has no terms", forbid=(str(private),))
        listing.write_text("# only a comment\n\n", encoding="utf-8")
        fail("has no terms")
        # missing, from WRITING_PRIVATE
        self.env["WRITING_PRIVATE"] = str(self.workspace / "absent")
        fail("configured by WRITING_PRIVATE does not exist", forbid=(str(self.workspace),))
        # not a regular file
        self.env["WRITING_PRIVATE"] = str(private)
        listing.unlink()
        listing.mkdir()
        fail("unreadable or not a regular file", forbid=(str(private),))
        listing.rmdir()
        # broken settings
        del self.env["WRITING_PRIVATE"]
        self.write("settings.local.toml", "private_root = [\n")
        fail("settings.local.toml could not be read")
        self.write("settings.local.toml", "private_root = 3\n")
        fail("settings.local.toml could not be read")

    def test_empty_override_file_fails_under_the_flag_only(self):
        for content in ("", "# comment\n\n"):
            with self.subTest(content=content):
                listed = self.workspace / "ci-denylist.txt"
                listed.write_text(content, encoding="utf-8")
                self.env["GUARD_DENYLIST_FILE"] = str(listed)
                result = self.run_guard("--all", "--require-denylist")
                self.assertEqual(result.returncode, 2)
                self.assertIn("GUARD_DENYLIST_FILE", result.stderr)
                self.assertEqual(self.run_guard("--all").returncode, 0)
        self.env["GUARD_DENYLIST_FILE"] = "/dev/null"
        self.assertEqual(self.run_guard("--all", "--require-denylist").returncode, 2)

    def test_relative_writing_private_is_relative_to_the_worktree_root(self):
        self.make_denylist("private", "a confidential sample term\n")
        (self.repo / "private").mkdir()
        (self.repo / "private/settings").mkdir()
        (self.repo / "private/settings/guard-denylist.txt").write_text("repo local term\n")
        self.env["WRITING_PRIVATE"] = "private"
        self.write("README.md", "repo local term\na confidential sample term\n")
        result = self.run_guard("--all", "--require-denylist")
        self.assertIn("README.md:1: denylist: ", result.stdout)
        self.assertNotIn("README.md:2:", result.stdout)

    def test_list_with_a_byte_order_mark_still_catches_its_first_term(self):
        private = self.make_denylist("private", "")
        (private / "settings/guard-denylist.txt").write_bytes(
            b"\xef\xbb\xbfa confidential sample term\n")
        self.env["WRITING_PRIVATE"] = str(private)
        self.write("README.md", "A confidential sample term\n")
        for args in (("--all",), ("--all", "--require-denylist")):
            with self.subTest(args=args):
                self.assert_finding(self.run_guard(*args), "README.md", "denylist")

    def test_real_pre_commit_hook_in_a_linked_worktree(self):
        self.make_denylist("private", "a confidential sample term\n")
        self.write("settings.local.toml", 'private_root = "../private"\n')
        self.write(".githooks/pre-commit", HOOK.read_text(encoding="utf-8"))
        (self.repo / ".githooks/pre-commit").chmod(0o755)
        (self.repo / "scripts/guard").chmod(0o755)
        linked = self.make_worktree()
        self.git("config", "core.hooksPath", ".githooks")
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.com")
        def commit(message):
            return subprocess.run(
                ["git", *identity, "commit", "-qm", message], cwd=linked, env=self.env,
                capture_output=True, text=True,
            )
        (linked / "README.md").write_text("Clean text.\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=linked, env=self.env, check=True)
        result = commit("clean")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("built-in rules only", result.stderr)
        (linked / "README.md").write_text("A confidential sample term\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=linked, env=self.env, check=True)
        result = commit("listed term")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("README.md:1: denylist: ", result.stdout + result.stderr)
        # With nothing configured anywhere the hook must fail, not run weaker.
        (self.repo / "settings.local.toml").unlink()
        (linked / "README.md").write_text("Clean text again.\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=linked, env=self.env, check=True)
        result = commit("nothing configured")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no private deny list is configured", result.stdout + result.stderr)

    def test_denylist_hit_never_prints_the_term(self):
        listed = self.workspace / "ci-denylist.txt"
        term = "zebra-crossing-sample"
        listed.write_text(f"{term}\nre:giraffe-[0-9]+\n", encoding="utf-8")
        self.env["GUARD_DENYLIST_FILE"] = str(listed)
        self.write("docs/note.md", f"has {term} here\ngiraffe-7\n")
        result = self.run_guard("--all")
        self.assertEqual(result.stdout.splitlines(), [
            "docs/note.md:1: denylist: restricted term",
            "docs/note.md:2: denylist: restricted term",
        ])
        self.assertNotIn("zebra", result.stdout + result.stderr)
        self.assertNotIn("giraffe", result.stdout + result.stderr)

    def test_inline_exemption_applies_to_one_rule_and_line(self):
        email = "person" + "@sample.invalid"
        self.write("README.md", f"{email} guard: allow email\n")
        self.assertEqual(self.run_guard("--all").returncode, 0)
        private_ip = "192" + ".168.0.1"
        self.write("README.md", f"{email} {private_ip} guard: allow email\n{email}\n")
        result = self.run_guard("--all")
        self.assert_finding(result, "README.md", "private-ip")
        self.assert_finding(result, "README.md", "email", 2)
        self.assertNotIn("README.md:1: email:", result.stdout)

    def test_staged_checks_only_index_contents(self):
        email = "person" + "@sample.invalid"
        self.git("add", "README.md")
        self.write("README.md", email)
        self.write("docs/untracked.md", email)
        self.assertEqual(self.run_guard("--staged").returncode, 0)
        self.git("add", "README.md")
        self.write("README.md", "Clean working copy.\n")
        result = self.run_guard("--staged")
        self.assert_finding(result, "README.md", "email")
        self.assertNotIn("docs/untracked.md", result.stdout)

    def text_file(self, content, name="message.txt"):
        path = self.workspace / name
        path.write_text(content, encoding="utf-8")
        return path

    def test_text_mode_clean_and_each_rule_kind(self):
        self.make_denylist()
        self.env["WRITING_PRIVATE"] = str(self.workspace / "private")
        clean = self.text_file("Fixes a typo.\nSee person@example.com\n")
        result = self.run_guard("--text", str(clean))
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
        cases = {
            "home-path": "/" + "home/sample/note",
            "private-ip": "192" + ".168.0.1",
            "email": "person" + "@sample.invalid",
            "credential": "gh" + "p_" + "a" * 36,
            "denylist": "a confidential sample term",
            "denylist ": "internal" + " only",
        }
        for rule, value in cases.items():
            with self.subTest(rule=rule):
                path = self.text_file(f"first\nhas {value} here\n")
                result = self.run_guard("--text", str(path))
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertEqual(result.stdout, f"{path}:2: {rule.strip()}: "
                                 + ("restricted term" if rule.startswith("denylist")
                                    else "restricted content") + "\n")
                self.assertNotIn(value, result.stdout + result.stderr)

    def test_text_mode_reads_stdin_and_several_files(self):
        self.make_denylist()
        self.env["WRITING_PRIVATE"] = str(self.workspace / "private")
        email = "person" + "@sample.invalid"
        for args in (("--text",), ("--text", "-")):
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, "scripts/guard", *args], cwd=self.repo, env=self.env,
                    input=f"ok\n{email}\n", capture_output=True, text=True)
                self.assertEqual(result.stdout, "<stdin>:2: email: restricted content\n")
                self.assertEqual(result.returncode, 1)
        first, second = self.text_file("ok\n", "a.txt"), self.text_file(f"{email}\n", "b.txt")
        result = self.run_guard("--text", str(first), str(second))
        self.assertEqual(result.stdout, f"{second}:1: email: restricted content\n")

    def test_text_mode_fails_closed_without_a_usable_list(self):
        message = self.text_file("Clean.\n")
        result = self.run_guard("--text", str(message))
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("no private deny list is configured", result.stderr)
        self.env["WRITING_PRIVATE"] = str(self.workspace / "absent")
        self.assertEqual(self.run_guard("--text", str(message)).returncode, 2)
        private = self.make_denylist(words="# only a comment\n\n")
        self.env["WRITING_PRIVATE"] = str(private)
        result = self.run_guard("--text", str(message))
        self.assertEqual(result.returncode, 2)
        self.assertIn("has no terms", result.stderr)
        denylist = private / "settings/guard-denylist.txt"
        denylist.unlink()
        denylist.mkdir()
        result = self.run_guard("--text", str(message))
        self.assertEqual(result.returncode, 2)
        self.assertIn("unreadable", result.stderr)

    def test_text_mode_skips_path_and_binary_rules_but_not_undecodable_text(self):
        self.make_denylist()
        self.env["WRITING_PRIVATE"] = str(self.workspace / "private")
        outside = self.text_file("Clean.\n", "personas-draft.md")
        self.assertEqual(self.run_guard("--text", str(outside)).returncode, 0)
        self.assertEqual(self.run_guard("--all").returncode, 0)
        binary = self.workspace / "blob.bin"
        binary.write_bytes(b"\0\xff")
        result = self.run_guard("--text", str(binary))
        self.assertEqual(result.stdout, f"{binary}:1: binary: text could not be decoded\n")
        big = self.text_file("x" * (1024 * 1024 + 1), "big.txt")
        self.assertEqual(self.run_guard("--text", str(big)).returncode, 2)
        self.assertEqual(self.run_guard("--text", str(self.workspace / "nope")).returncode, 2)

    def test_text_mode_honours_inline_exemption(self):
        self.make_denylist()
        self.env["WRITING_PRIVATE"] = str(self.workspace / "private")
        email = "person" + "@sample.invalid"
        path = self.text_file(f"{email} guard: allow email\n")
        self.assertEqual(self.run_guard("--text", str(path)).returncode, 0)

    def test_text_mode_rejects_other_modes(self):
        self.make_denylist()
        self.env["WRITING_PRIVATE"] = str(self.workspace / "private")
        for flag in ("--staged", "--all"):
            with self.subTest(flag=flag):
                result = self.run_guard("--text", flag)
                self.assertEqual(result.returncode, 2)
                self.assertIn("not allowed with", result.stderr)

    def hook_repo(self):
        self.make_denylist("private", "a confidential sample term\n")
        self.env["WRITING_PRIVATE"] = str(self.workspace / "private")
        self.write(".githooks/commit-msg", MESSAGE_HOOK.read_text(encoding="utf-8"))
        (self.repo / ".githooks/commit-msg").chmod(0o755)
        (self.repo / "scripts/guard").chmod(0o755)
        self.git("config", "core.hooksPath", ".githooks")
        self.git("config", "user.name", "t")
        self.git("config", "user.email", "t@example.com")
        self.git("add", ".")
        self.env["GIT_EDITOR"] = "true"

    def commit(self, *args):
        return subprocess.run(["git", "commit", "-q", "--allow-empty", *args], cwd=self.repo,
                              env=self.env, capture_output=True, text=True)

    def test_commit_msg_hook_blocks_a_listed_term_and_allows_clean_text(self):
        self.hook_repo()
        result = self.commit("-m", "Fix a typo")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        result = self.commit("-m", "Subject\n\nA confidential sample term here")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("COMMIT_EDITMSG:3: denylist: restricted term", result.stdout + result.stderr)
        self.assertNotIn("confidential", result.stdout + result.stderr)
        self.assertIn("the whole message file was checked", result.stderr)
        # With -m git keeps comment lines, so they are checked.
        result = self.commit("-m", "Subject\n\n# a confidential sample term")
        self.assertNotEqual(result.returncode, 0)

    def test_commit_msg_hook_fails_closed_without_a_list(self):
        self.hook_repo()
        del self.env["WRITING_PRIVATE"]
        result = self.commit("-m", "Clean")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no private deny list is configured", result.stdout + result.stderr)
        self.assertNotIn("whole message file", result.stdout + result.stderr)

    def editor(self, body_before, body_after=""):
        script = self.workspace / "editor.sh"
        script.write_text(
            "#!/bin/sh\n{ printf '%s' \"$BEFORE\"; cat \"$1\"; printf '%s' \"$AFTER\"; }"
            " > \"$1.new\" && mv \"$1.new\" \"$1\"\n", encoding="utf-8")
        script.chmod(0o755)
        self.env.update(GIT_EDITOR=str(script), BEFORE=body_before, AFTER=body_after)

    def test_commit_msg_hook_checks_comment_and_scissors_text_in_every_mode(self):
        self.hook_repo()
        term = "a confidential sample term"
        scissors = "# " + "-" * 24 + " >8 " + "-" * 24
        for cleanup in (None, "strip", "whitespace", "verbatim", "scissors"):
            for before, after in ((f"Subject\n# {term}\n", ""),
                                  ("Subject\n", f"{scissors}\n{term}\n"),
                                  ("Subject\n", f"{scissors} \n{term}\n"),
                                  ("Subject\n", f"{scissors}\r\n{term}\r\n")):
                with self.subTest(cleanup=cleanup, after=after, before=before):
                    self.editor(before, after)
                    args = ["--edit"] + ([f"--cleanup={cleanup}"] if cleanup else [])
                    result = self.commit(*args)
                    self.assertNotEqual(result.returncode, 0, result.stdout)
                    self.assertIn("denylist: restricted term", result.stdout + result.stderr)
                    self.assertNotIn("confidential", result.stdout + result.stderr)
        self.editor("Clean subject\n")
        self.assertEqual(self.commit("--edit").returncode, 0)

    def test_commit_msg_hook_checks_a_message_that_forges_the_template_line(self):
        self.hook_repo()
        for cleanup in ("whitespace", "verbatim"):
            with self.subTest(cleanup=cleanup):
                result = self.commit(f"--cleanup={cleanup}", "-m",
                                     "Subject\n# Please enter the commit message\n"
                                     "# a confidential sample term")
                self.assertNotEqual(result.returncode, 0)

    def test_text_mode_never_honours_an_exemption_for_a_deny_term(self):
        self.make_denylist()
        self.env["WRITING_PRIVATE"] = str(self.workspace / "private")
        path = self.text_file("a confidential sample term guard: allow denylist\n")
        self.assertEqual(self.run_guard("--text", str(path)).returncode, 1)

    def test_text_mode_failure_message_is_worded_for_text(self):
        result = self.run_guard("--text", str(self.text_file("Clean.\n")))
        self.assertIn("the text check will not run", result.stderr)
        self.assertNotIn("commit", result.stderr)

    def test_commit_msg_hook_passes_text_and_the_installer_enables_it(self):
        hook = MESSAGE_HOOK.read_text(encoding="utf-8")
        self.assertIn("scripts/guard --text", hook)
        self.assertNotIn("--staged", hook)
        self.assertTrue(os.access(MESSAGE_HOOK, os.X_OK))
        installer = (GUARD.parent / "install-hooks").read_text(encoding="utf-8")
        self.assertIn(".githooks/commit-msg", installer)


if __name__ == "__main__":
    unittest.main()
