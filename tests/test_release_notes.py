"""Unit tests for tools/release_notes.py, and for CHANGELOG.md itself"""

# stdlib imports
import re
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import release_notes  # noqa: E402

CHANGELOG = """# Changelog

Intro.

## Unreleased

### Fixed

- A fix. (#3)

## [1.1.0](https://example.com/1.1.0) – 2026-02-01

- A feature. (#2)

## 1.0.0 – 2026-01-01

- First.
"""


class ReleaseNotesTestCase(unittest.TestCase):
    def test_sections(self):
        for version, notes in (
            ("Unreleased", "### Fixed\n\n- A fix. (#3)\n"),
            ("1.1.0", "- A feature. (#2)\n"),
            ("1.0.0", "- First.\n"),
        ):
            with self.subTest(version=version):
                self.assertEqual(release_notes.release_notes(CHANGELOG, version), notes)

    def test_missing_or_empty(self):
        with self.assertRaisesRegex(
            ValueError, "^The changelog has no section for 1.2.0$"
        ):
            release_notes.release_notes(CHANGELOG, "1.2.0")
        with self.assertRaisesRegex(
            ValueError, "^The changelog has no section for 1.1$"
        ):
            release_notes.release_notes(CHANGELOG, "1.1")  # Not a prefix match
        empty = "## Unreleased\n\n## 1.0.0\n\n- First.\n"
        with self.assertRaisesRegex(
            ValueError, "^The changelog's section for Unreleased is empty$"
        ):
            release_notes.release_notes(empty, "Unreleased")


@unittest.skipUnless((ROOT / "CHANGELOG.md").exists(), "no CHANGELOG.md")
class ChangelogTestCase(unittest.TestCase):
    """CHANGELOG.md is in the form release_notes.py reads."""

    @classmethod
    def setUpClass(cls):
        cls.changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        cls.versions = [
            m.group("version") for m in release_notes.HEADING.finditer(cls.changelog)
        ]

    def test_released_versions(self):
        # Newest first, after "Unreleased" and before "Earlier releases"
        self.assertEqual(self.versions[0], "Unreleased")
        self.assertEqual(self.versions[-1], "Earlier")
        released = self.versions[1:-1]
        for version in released:
            self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        key = [tuple(map(int, v.split("."))) for v in released]
        self.assertEqual(key, sorted(key, reverse=True))
        self.assertEqual(len(set(released)), len(released))

    def test_current_version_has_notes(self):
        # The version in pyproject.toml has been released, or is being: its
        # section must exist, so that tools/release_notes.py can find it
        with open(ROOT / "pyproject.toml", "rb") as f:
            version = tomllib.load(f)["project"]["version"]
        self.assertIn(version, self.versions)
        release_notes.release_notes(self.changelog, version)

    def test_links_name_their_versions(self):
        for match in re.finditer(r"^## \[([^\]]+)\]\(([^)]+)\)", self.changelog, re.M):
            version, url = match.groups()
            with self.subTest(version=version):
                self.assertRegex(url, rf"/releases/tag/v?{re.escape(version)}$")
