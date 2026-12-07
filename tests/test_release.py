import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

if sys.version_info < (3, 11):  # tomllib in the release tool, contextlib.chdir here
    raise unittest.SkipTest("the release tool needs Python 3.11")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import release  # noqa: E402


def run(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


class PublishTest(unittest.TestCase):
    """Runs `publish` in a throwaway repository with a local bare remote."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        # Run from a git hook or `git rebase -x`, git's variables point at this repository.
        clean = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        self.enterContext(mock.patch.dict(os.environ, clean, clear=True))
        run("init", "-q", "--bare", "-b", "main", str(root / "remote.git"))
        run("init", "-q", "-b", "main", str(root / "work"))
        self.enterContext(contextlib.chdir(root / "work"))
        run("config", "user.name", "Test")
        run("config", "user.email", "test@example.invalid")
        run("config", "commit.gpgsign", "false")
        run("config", "tag.gpgsign", "false")
        release.MANIFEST.parent.mkdir()
        release.MANIFEST.write_text('schema_version = "1.0.0"\nversion = "0.1.0"\n')
        release.CHANGELOG.write_text(
            "# Changelog\n\n## [Unreleased]\n\n### Added\n\n- First change\n", encoding="utf-8"
        )
        run("add", "-A")
        run("commit", "-qm", "init")
        run("remote", "add", "origin", str(root / "remote.git"))
        run("push", "-q", "origin", "main")

    def call(self, *argv):
        self.output = io.StringIO()
        with contextlib.redirect_stdout(self.output), contextlib.redirect_stderr(io.StringIO()):
            return release.main(list(argv))

    def add_change(self, line):
        text = release.CHANGELOG.read_text(encoding="utf-8")
        text = text.replace("## [Unreleased]\n", f"## [Unreleased]\n\n- {line}\n", 1)
        release.CHANGELOG.write_text(text, encoding="utf-8")
        run("commit", "-qam", line)

    def test_first_release_keeps_the_manifest_version(self):
        self.assertEqual(self.call("publish", "0.1.0"), 0)
        self.assertEqual(release.current_version(), "0.1.0")
        self.assertIn("refs/tags/v0.1.0", run("ls-remote", "origin"))

    def test_each_release_gets_only_its_own_notes(self):
        self.assertEqual(self.call("publish", "0.1.0"), 0)
        self.add_change("Second change")
        self.assertEqual(self.call("publish", "0.2.0"), 0)

        self.assertEqual(self.call("notes", "0.2.0"), 0)
        self.assertEqual(self.output.getvalue().strip(), "- Second change")
        self.assertEqual(self.call("notes", "0.1.0"), 0)
        self.assertEqual(self.output.getvalue().strip(), "### Added\n\n- First change")
        self.assertEqual(self.call("notes"), 1)  # nothing left unreleased

    def test_long_notes_are_cut_between_entries(self):
        notes = "### Added\n\n- First entry\n  on two lines\n- Second entry\n\n### Fixed\n\n- Third"
        self.assertEqual(release.shorten(notes, 500, "More"), notes)
        cut = release.shorten(notes, 53, "More")
        self.assertEqual(cut, "### Added\n\n- First entry\n  on two lines\n\nMore")
        self.assertLessEqual(len(cut), 53)
        self.assertEqual(release.shorten(notes, 20, "More"), "More")  # no room for an entry

    def test_release_without_changes_is_refused(self):
        self.assertEqual(self.call("publish", "0.1.0"), 0)
        head = run("rev-parse", "HEAD")
        self.assertEqual(self.call("publish", "0.2.0"), 1)
        self.assertEqual(run("rev-parse", "HEAD"), head)
        self.assertEqual(release.current_version(), "0.1.0")
        self.assertEqual(run("status", "--porcelain"), "")

    def test_new_version_is_committed_tagged_and_pushed(self):
        self.assertEqual(self.call("publish", "0.2.0"), 0)
        self.assertEqual(release.current_version(), "0.2.0")
        self.assertIn('schema_version = "1.0.0"', release.MANIFEST.read_text())
        self.assertEqual(run("rev-parse", "HEAD"), run("rev-parse", "v0.2.0^{commit}"))
        self.assertEqual(run("rev-parse", "HEAD"), run("rev-parse", "origin/main"))
        self.assertEqual(self.call("check-tag", "v0.2.0"), 0)

    def test_refusals(self):
        self.assertEqual(self.call("publish", "0.0.9"), 1)  # older
        self.assertEqual(self.call("publish", "v1.0"), 1)  # malformed
        self.assertEqual(self.call("check-tag", "v9.9.9"), 1)  # mismatch
        Path("dirty.txt").write_text("x")
        self.assertEqual(self.call("publish", "0.2.0"), 1)  # uncommitted changes
        self.assertEqual(run("tag", "--list"), "")

    def test_existing_tag_is_refused(self):
        self.assertEqual(self.call("publish", "0.1.0"), 0)
        self.add_change("Another change")
        self.assertEqual(self.call("publish", "0.1.0"), 1)


if __name__ == "__main__":
    unittest.main()
