#!/usr/bin/env python3
"""Check that every *.yml / *.yaml file under a directory is well-formed YAML.

Rejects syntax errors and duplicate mapping keys. Prints one line per problem
as `<path>:<line>:<column>: <message>` on stderr and exits 1 if any file is
malformed. Needs PyYAML (pinned in requirements-dev.txt, installed by
`just bootstrap`).

Skipped: VCS and tool directories, vendor/ (owned by `just sync-spec`) and
tests/fixtures/lint/ (deliberately malformed inputs for the lint tests).

Usage: python3 scripts/check_yaml.py [ROOT]
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("check_yaml: PyYAML is not installed; run `just bootstrap`", file=sys.stderr)
    sys.exit(2)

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


class StrictLoader(yaml.SafeLoader):
    """SafeLoader that rejects duplicate mapping keys."""


def construct_mapping(loader, node, deep=False):
    seen = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise yaml.constructor.ConstructorError(
                None, None, f"duplicate key {key!r}", key_node.start_mark
            )
        seen.add(key)
    return loader.construct_mapping(node, deep=deep)


StrictLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_mapping)


def check(path: Path) -> str | None:
    try:
        with path.open(encoding="utf-8") as handle:
            for _ in yaml.load_all(handle, Loader=StrictLoader):
                pass
    except yaml.MarkedYAMLError as err:
        mark = err.problem_mark or err.context_mark
        line, col = (mark.line + 1, mark.column + 1) if mark else (1, 1)
        return f"{path}:{line}:{col}: {err.problem or err.context}"
    except yaml.YAMLError as err:
        return f"{path}:1:1: {err}"
    return None


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else ".")
    files = files_with_suffix(root, (".yml", ".yaml"))
    problems = [p for p in (check(f) for f in files) if p]
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
