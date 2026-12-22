"""Shared helpers for the repository tests (stdlib only)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LINT_FIXTURES = REPO_ROOT / "tests" / "fixtures" / "lint"


def run(args, cwd=REPO_ROOT, **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(
        args, cwd=cwd, capture_output=True, text=True, check=False, **kwargs
    )


def run_script(name: str, *args, cwd=REPO_ROOT) -> subprocess.CompletedProcess:
    return run([sys.executable, str(REPO_ROOT / "scripts" / name), *map(str, args)], cwd=cwd)


def just_dump() -> dict:
    result = run(["just", "--dump", "--dump-format", "json"])
    if result.returncode != 0:
        raise AssertionError(f"just --dump failed: {result.stderr}")
    return json.loads(result.stdout)


def recipe_dependencies(recipe: dict) -> list[str]:
    return [dep["recipe"] for dep in recipe.get("dependencies", [])]


def recipe_body_text(recipe: dict) -> str:
    """Join a recipe body from `just --dump` JSON into plain text lines."""
    lines = []
    for line in recipe.get("body", []):
        parts = []
        for fragment in line:
            parts.append(fragment if isinstance(fragment, str) else "{{...}}")
        lines.append("".join(parts))
    return "\n".join(lines)
