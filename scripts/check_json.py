#!/usr/bin/env python3
"""Check that every *.json file under a directory is well-formed JSON.

Rejects syntax errors and duplicate object keys. Prints one line per problem
as `<path>:<line>:<column>: <message>` on stderr and exits 1 if any file is
malformed. Stdlib only.

Skipped: VCS and tool directories, vendor/ (owned by `just sync-spec`) and
tests/fixtures/lint/ (deliberately malformed inputs for the lint tests).

Usage: python3 scripts/check_json.py [ROOT]
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

SKIP_DIRS = {".git", "vendor", "node_modules", "target", ".venv", "__pycache__"}
SKIP_PATHS = {Path("tests/fixtures/lint")}


def files_with_suffix(root: Path, suffixes: tuple[str, ...]):
    for dirpath, dirnames, filenames in os.walk(root):
        rel = Path(dirpath).relative_to(root)
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIRS and rel / d not in SKIP_PATHS
        )
        for name in sorted(filenames):
            if name.endswith(suffixes):
                yield Path(dirpath) / name


class DuplicateKey(ValueError):
    pass


def reject_duplicates(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise DuplicateKey(f"duplicate key {key!r}")
        seen[key] = value
    return seen


def check(path: Path) -> str | None:
    text = path.read_text(encoding="utf-8")
    try:
        json.loads(text, object_pairs_hook=reject_duplicates)
    except json.JSONDecodeError as err:
        return f"{path}:{err.lineno}:{err.colno}: {err.msg}"
    except DuplicateKey as err:
        return f"{path}:1:1: {err}"
    return None


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else ".")
    problems = [p for p in (check(f) for f in files_with_suffix(root, (".json",))) if p]
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
