"""Pick the next dev version, write it into the manifest and print it.

HACS offers releases, not branches, so .github/workflows/dev-release.yml publishes
every push to a dev branch as a pre-release. Each needs its own, higher version:
HACS compares versions to announce updates, and the panel's module URL carries the
version to bust the browser cache.

Usage: git tag --list | python3 tools/dev_version.py
"""

from __future__ import annotations

from collections.abc import Iterable
import json
from pathlib import Path
import re
import sys

MANIFEST = Path(__file__).parent.parent / "custom_components" / "z2m" / "manifest.json"


def next_version(current: str, tags: Iterable[str]) -> str:
    """The next free beta of the release that `current` leads up to."""
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:b(\d+))?", current)
    if match is None:
        raise ValueError(f"Unsupported manifest version: {current}")
    major, minor, patch = (int(part) for part in match.groups()[:3])
    tags = {tag.strip() for tag in tags}
    # A beta sorts below its final release, so once that is out (or the manifest
    # already names it) dev builds must lead up to the following patch instead.
    beta = int(match[4] or 1)
    if match[4] is None:
        patch += 1
    while f"v{major}.{minor}.{patch}" in tags:
        patch += 1
        beta = 1
    base = f"{major}.{minor}.{patch}"
    betas = [
        int(found[1])
        for tag in tags
        if (found := re.fullmatch(rf"v{re.escape(base)}b(\d+)", tag))
    ]
    return f"{base}b{max(beta, max(betas, default=0) + 1)}"


def main() -> None:
    text = MANIFEST.read_text(encoding="utf-8")
    current = json.loads(text)["version"]
    version = next_version(current, sys.stdin)
    MANIFEST.write_text(
        text.replace(f'"version": "{current}"', f'"version": "{version}"'),
        encoding="utf-8",
    )
    print(version)


if __name__ == "__main__":
    main()
