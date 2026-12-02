"""Write the Streamlit secret for the deployed app from the pipeline's candidates.json.

Run: PYTHONPATH=src poetry run python -m resume_platform.pack_secret

The output goes to the gitignored ``.streamlit/secrets.toml`` (never stdout), so candidate data
doesn't land in terminal logs. Copy its contents into Streamlit Cloud -> app Settings -> Secrets.
"""

from __future__ import annotations

from pathlib import Path

from .config import PROJECT_ROOT, settings
from .storage.repository import SECRET_KEY, pack

OUT = PROJECT_ROOT / ".streamlit" / "secrets.toml"


def main(src: Path | None = None, out: Path = OUT) -> Path:
    src = src or settings.exports_dir / "candidates.json"
    if not src.exists():
        raise SystemExit(f"{src} not found: run the pipeline first.")
    out.write_text(f'{SECRET_KEY} = "{pack(src.read_bytes())}"\n', encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size:,} bytes).")
    print("Paste its contents into Streamlit Cloud -> Settings -> Secrets.")
    return out


if __name__ == "__main__":
    main()
