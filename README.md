# Talent Search Platform

LLM-based resume parsing and search for a hedge-fund Business Development team
(Millennium BD case study). Resumes (PDF/DOCX) are converted to Markdown, parsed into a
structured schema with the Anthropic API (Haiku), post-processed and scored in Python, and
served through a Streamlit search app. **Live app:** _link added after deploy._

> Built for a take-home case study. The case materials are not included; the bundled demo
> dataset is synthetic. All candidates shown are fictional.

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
code; years of experience, seniority and derived flags are computed in code. Every evidence quote
is grounded against our own converted Markdown.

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
poetry run pytest -m eval                        # evals vs gold labels (uses API/cache)
poetry run ruff check . && poetry run black .    # lint + format
poetry run resume-platform convert               # resumes -> Markdown + report
poetry run resume-platform parse --mode batch    # LLM parsing (batch, Haiku)
poetry run resume-platform export                # post-process + JSON/CSV exports
poetry run pack-secrets                          # Streamlit secrets snippet for deploy
poetry run streamlit run app/streamlit_app.py    # run the app locally
```

## Data & privacy

Resumes are PII sent to a third-party API. The recruiter materials and everything derived from
them stay local and are never committed (see `docs/PLAN.md` §15.1); `.gitignore` plus a CI guard
enforce this. The deployed app reads only the parsed export (via `CandidateRepository`), not the
API key. PII masking and zero-retention options are future work.

## Design decisions & future work

See `docs/PLAN.md` (local only). Highlights: convert-don't-clean, one model (Haiku) with no
cascade, structured outputs with grounded evidence, config-driven filters and charts.

## AI assistance

Built with Claude Code. Code was reviewed before commit.
