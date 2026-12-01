#!/usr/bin/env python3
"""Step through parsing a resume, stage by stage, for manual/debugger inspection.

Run it:
    poetry run python scripts/debug_parse.py                 # first two resumes in data/raw/
    poetry run python scripts/debug_parse.py --files "<file name in data/raw>.pdf"

In PyCharm: set the interpreter to ./.venv, working directory to the project root, and set
breakpoints at the "BREAKPOINT" comments below to inspect `doc`, `content`, and `result`.
"""

from __future__ import annotations

import argparse
import sys
import textwrap
from pathlib import Path

# Make the script runnable regardless of install state (poetry's editable .pth is flaky in
# this virtualenv). In PyCharm you can instead mark src/ as a Sources Root.
_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from resume_platform.config import settings  # noqa: E402
from resume_platform.conversion import convert_file  # noqa: E402
from resume_platform.parsing.prompts import SYSTEM_PROMPT, build_user_content  # noqa: E402
from resume_platform.parsing.sync_parser import SyncParser  # noqa: E402

# File names are never written in code (recruiter material): default to the first two files.
DEFAULT_FILES = sorted(p.name for p in settings.raw_dir.glob("*") if p.suffix in {".docx", ".pdf"})[
    :2
]


def rule(title: str) -> None:
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def show_conversion(doc) -> None:
    rule(f"STAGE 1 — CONVERT: {doc.path.name}")
    print(f"sha256      : {doc.sha256[:16]}...")
    print(f"route       : {doc.route}   (markdown = send text; pdf = send original file)")
    print(f"char_count  : {doc.char_count}")
    print(
        f"quality     : email={doc.quality.has_email} "
        f"replacement_char={doc.quality.has_replacement_char} reasons={doc.quality.reasons}"
    )
    print("\n--- converted Markdown (first 1200 chars) ---")
    print(doc.markdown[:1200])
    # BREAKPOINT: inspect `doc` (doc.markdown is the exact text grounding checks against).


def show_prompt(doc) -> None:
    rule(f"STAGE 2 — BUILD PROMPT: {doc.path.name}")
    content = build_user_content(doc)
    print("--- SYSTEM PROMPT (first 900 chars) ---")
    print(textwrap.shorten(SYSTEM_PROMPT, width=900, placeholder=" ...[truncated]"))
    print("\n--- USER CONTENT blocks ---")
    for block in content:
        if block["type"] == "text":
            print(f"[text] {block['text'][:600]} ...")
        else:
            src = block["source"]
            print(f"[{block['type']}] media_type={src['media_type']} base64_len={len(src['data'])}")
    # BREAKPOINT: inspect `content` — exactly what is sent to messages.parse.


def show_result(result) -> None:
    rule(f"STAGE 4 — RESULT: {result.file}")
    print(
        f"status   : {result.status}   latency={result.latency_s:.1f}s   "
        f"tokens in/out={result.usage['input']}/{result.usage['output']}"
    )
    if result.error:
        print(f"error    : {result.error}")
        return
    print("\n--- parsed ResumeExtract (pretty JSON) ---")
    print(result.data.model_dump_json(indent=2))
    # BREAKPOINT: inspect `result.data` — the validated Pydantic object.


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--files", nargs="*", default=DEFAULT_FILES, help="resume filenames in data/raw/"
    )
    args = ap.parse_args()

    settings.require_api_key()  # fails fast with setup instructions if .env is missing
    parser = SyncParser()

    for name in args.files:
        path = settings.raw_dir / name
        if not path.exists():
            print(f"!! not found: {path}")
            continue

        doc = convert_file(path)
        show_conversion(doc)
        show_prompt(doc)

        rule(f"STAGE 3 — CALL API: {doc.path.name}")
        # BREAKPOINT: step INTO parser.parse -> _call -> client.messages.parse
        result = parser.parse([doc], settings.parse_model)[0]

        show_result(result)


if __name__ == "__main__":
    main()
