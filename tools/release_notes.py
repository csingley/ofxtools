"""
Print one version's section of CHANGELOG.md, for its GitHub release notes::

    python tools/release_notes.py 1.6.0 > notes.md
    gh release create 1.6.0 --title 1.6.0 --notes-file notes.md --generate-notes

Exit with an error if the changelog has no section for the version, or only
an empty one: e.g. if "Unreleased" wasn't renamed to the version.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Sequence
from pathlib import Path

CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"

# A version's heading: "## Unreleased", "## 1.6.0 – date", or with the version
# linked, "## [1.6.0](url) – date"
HEADING = re.compile(r"^## \[?(?P<version>[^\]\s]+)", re.MULTILINE)


def release_notes(changelog: str, version: str) -> str:
    """Return the body of version's section of changelog."""
    headings = list(HEADING.finditer(changelog))
    for heading, following in zip(headings, [*headings[1:], None]):
        if heading.group("version") == version:
            end = following.start() if following else len(changelog)
            body = changelog[heading.end() : end]
            body = body.partition("\n")[2].strip()  # Drop the rest of the heading
            if not body:
                raise ValueError(f"The changelog's section for {version} is empty")
            return body + "\n"
    raise ValueError(f"The changelog has no section for {version}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(__doc__ or "").strip().partition("\n")[0]
    )
    parser.add_argument("version", help='e.g. "1.6.0", or "Unreleased"')
    parser.add_argument("--changelog", type=Path, default=CHANGELOG)
    args = parser.parse_args(argv)
    try:
        print(
            release_notes(args.changelog.read_text(encoding="utf-8"), args.version),
            end="",
        )
    except ValueError as error:
        raise SystemExit(str(error)) from None
    return 0


if __name__ == "__main__":
    sys.exit(main())
