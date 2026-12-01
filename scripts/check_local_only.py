#!/usr/bin/env python3
"""Reject commits that stage recruiter material or secrets (PLAN.md §15.1).

The repo is PUBLIC. .gitignore is the first line of defence; this check is the backstop in
case it is edited or a file is force-added with `git add -f`. Run in CI over the tracked file
list with `--all-tracked`.
"""

from __future__ import annotations

import subprocess
import sys

# Path prefixes that must never be committed. Directories end with "/".
FORBIDDEN_PREFIXES: tuple[str, ...] = (
    "data/raw/",
    "data/interim/",
    "data/cache/",
    "data/gold/",
    "data/exports/",
    "notebooks/",
)

# Exact files that must never be committed (kept separate from allowed siblings).
FORBIDDEN_FILES: frozenset[str] = frozenset(
    {
        "docs/PLAN.md",
        "docs/brief.ipynb",
        ".env",
        ".streamlit/secrets.toml",
        "evals/report.json",
        "evals/report_first_run.json",
        "evals/model_comparison.json",
    }
)


def is_forbidden(path: str) -> bool:
    path = path.lstrip("./")
    if path in FORBIDDEN_FILES:
        return True
    return any(path.startswith(prefix) for prefix in FORBIDDEN_PREFIXES)


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout
    return [line for line in out.splitlines() if line]


def main(argv: list[str]) -> int:
    if "--all-tracked" in argv:
        paths = tracked_files()
    else:
        paths = [a for a in argv if not a.startswith("-")]

    violations = sorted(p for p in paths if is_forbidden(p))
    if violations:
        print("ERROR: these paths are local-only and must never be committed (PLAN.md §15.1):")
        for path in violations:
            print(f"  - {path}")
        print("\nIf this is a mistake, unstage them (`git restore --staged <path>`).")
        print("Never use `git add -f` on these paths.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
