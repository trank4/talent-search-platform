# Talent Search Platform

LLM-based resume parsing and search for a hedge-fund Business Development team
(Millennium BD case study). Resumes (PDF/DOCX) are converted to Markdown, parsed into a
structured schema with the Anthropic API (Haiku), post-processed and scored in Python, and
served through a Streamlit search app. **Live app:** _link added after deploy._

> Built for a take-home case study. The case materials and parsed data are not included in this
> repo. All candidates shown in the app are fictional sample data provided for the case study.

## Architecture

```mermaid
flowchart LR
    raw[PDF / DOCX] --> conv[Convert -> Markdown]
    conv --> parse[LLM parse -> schema]
    parse --> post[Post-process + ground + features]
    post --> exp[JSON / CSV exports]
    exp --> app[Streamlit search app]
    post --> eval[Evals vs gold labels]
```

The **LLM extracts; Python computes.** Dates are copied verbatim by the model and normalized in
code; years of experience, seniority and derived flags are computed in code. Each label comes
with an evidence quote from the resume, kept for review (automated checking is future work).

## Requirements

Python **3.12** and [Poetry](https://python-poetry.org/).

## Setup

```bash
poetry install --with parsing,dev     # full dev environment
cp .env.example .env                   # then paste your Anthropic API key into .env
poetry run pre-commit install
```

## Commands

```bash
poetry run pytest                               # offline unit tests (no API)
poetry run pytest -m eval                        # evals vs gold labels (reads data/exports/)
poetry run ruff check . && poetry run black .    # lint + format
PYTHONPATH=src poetry run python -m resume_platform.pipeline   # parse (Haiku) + features + JSON/CSV exports
poetry run streamlit run app/streamlit_app.py    # run the app locally
```

## Deploy (Streamlit Community Cloud)

The app reads `data/exports/candidates.json` when it exists (local runs). The deployed app has no
data files, so the same JSON is packed (gzip + base64) into one Streamlit secret:

```bash
PYTHONPATH=src poetry run python -m resume_platform.pipeline      # writes data/exports/
PYTHONPATH=src poetry run python -m resume_platform.pack_secret   # writes .streamlit/secrets.toml (gitignored)
```

1. On share.streamlit.io, create an app from this repo: branch `main`, file
   `app/streamlit_app.py`, Python **3.12** (Advanced settings).
2. Paste the contents of `.streamlit/secrets.toml` into the app's **Settings → Secrets**.
3. Dependencies come from `requirements.txt` (app runtime only; no API key needed).

After re-running the pipeline, re-pack and update the secret.

## Data & privacy

Resumes are PII sent to a third-party API. The recruiter materials and everything derived from
them stay local and are never committed (see `docs/PLAN.md` §15.1); `.gitignore` plus a CI guard
enforce this. The deployed app reads only the parsed export, packed into a Streamlit secret, and never
needs the API key. PII masking and zero-retention options are future work.

## Design decisions & future work

See `docs/PLAN.md` (local only). Highlights: convert-don't-clean, one model (Haiku) with no
cascade, structured outputs with evidence quotes, config-driven filters and charts.

## AI assistance

Built with Claude Code. Code was reviewed before commit.
