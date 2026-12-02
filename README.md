# Talent Search Platform

LLM-based resume parsing and search for a hedge-fund Business Development team (case study).
Resumes (PDF/DOCX) are converted to text, parsed into a fixed schema with the Anthropic API
(Claude Haiku), post-processed in Python, exported to JSON/CSV, and served in a Streamlit search
app with filters, charts and a candidate detail panel.

> Built for a take-home case study. The case materials and the parsed data are not included in
> this repo. All candidates shown in the app are fictional sample data provided for the case
> study. The live app link is shared with reviewers directly.

## How it works

```mermaid
flowchart LR
    raw[PDF / DOCX] --> conv[Convert to text]
    conv --> parse[LLM parse into schema]
    parse --> post[Python: dates, years, seniority, flags]
    post --> exp[candidates.json + CSVs]
    exp --> app[Streamlit app]
```

1. **Convert** (`conversion/`): DOCX via `python-docx` (including text boxes, which
   off-the-shelf converters drop), PDF via `pdfplumber`, plus minimal normalization
   (whitespace, a fixed ligature map). A quality check spots lossy PDF text; those resumes are
   sent to Claude as the original PDF instead.
2. **Parse** (`parsing/`): one structured-output call per resume (`messages.parse` with a
   Pydantic schema). The model copies facts verbatim (firms, titles, raw date strings) and picks
   labels from fixed taxonomies: firm type and sectors per job, region and strategies per
   candidate, each with an evidence quote.
3. **Compute** (`postprocess/`): **the LLM extracts; Python computes.** Dates are normalized
   in code (`"Present"` resolves to the date the pipeline runs, and "Since May 2022" counts as
   ongoing whichever date field the model copies it into); full-time
   years, seniority band, buy-side flag, current role, and candidate-level sectors (the union
   over full-time investment roles, else "Generalist") are derived in code and unit-tested.
4. **Export** (`storage/`): `candidates.json` (the full record) plus flat CSVs: one row per
   candidate, per job, and per degree.
5. **App** (`app/`): reads the export through a `CandidateRepository`. A shared filter row
   (region, strategy, sectors, years, buy-side, CFA) drives both tabs: **Candidates** (keyword
   search, results table, detail panel with job table, timeline and evidence quotes) and
   **Insights** (KPIs, region × strategy heatmap, sector coverage by region, experience
   distribution).

## Repo map

```
app/                    Streamlit app: theme, filters, charts, detail panel
src/resume_platform/
  conversion/           file -> text, quality check and routing
  parsing/              schema, prompt, Anthropic client (SyncParser)
  postprocess/          date parsing, derived features
  storage/              exporter (JSON/CSV) and repositories (file / packed secret)
  taxonomy.py           fixed label sets shared by prompt, schema and app
  pipeline.py           end-to-end run: data/raw/ -> data/exports/
  pack_secret.py        packs candidates.json into a Streamlit secret
scripts/check_local_only.py   guard: no recruiter material tracked (run in CI)
tests/                  offline unit tests on synthetic fixtures; one live API smoke test
```

## Setup

Python **3.12** and [Poetry](https://python-poetry.org/).

```bash
poetry install --with parsing,dev      # pipeline + dev tools (the app alone needs only the main group)
cp .env.example .env                    # then paste your Anthropic API key into .env
poetry run pre-commit install
```

## Commands

```bash
PYTHONPATH=src poetry run python -m resume_platform.pipeline   # resumes in data/raw/ -> data/exports/
poetry run streamlit run app/streamlit_app.py                  # run the app locally
poetry run pytest                                              # offline unit tests (no API, no data)
poetry run pytest -m eval -s                                   # live API smoke test (needs key + data/raw/)
poetry run ruff check . && poetry run black .                  # lint + format
```

## Deploy (Streamlit Community Cloud)

The app reads `data/exports/candidates.json` when it exists (local runs). The deployed app has no
data files, so the same JSON is packed (gzip + base64) into one Streamlit secret:

```bash
PYTHONPATH=src poetry run python -m resume_platform.pack_secret   # writes .streamlit/secrets.toml (gitignored)
```

1. On share.streamlit.io, create an app from this repo: branch `main`, file
   `app/streamlit_app.py`, Python **3.12** (Advanced settings).
2. Paste the contents of `.streamlit/secrets.toml` into the app's **Settings → Secrets**.
3. Dependencies come from `requirements.txt` (app runtime only; no API key needed).

After re-running the pipeline, re-pack and update the secret.

## Data & privacy

- Resumes are personal data sent to a third-party API for parsing. The resumes, the brief, and
  everything derived from them (exports, gold labels, notes) stay local and are never committed:
  `.gitignore` plus a path guard in CI enforce this, and a `gitleaks` pre-commit hook blocks
  secrets.
- Tests use synthetic fixtures only.
- The deployed app reads only the parsed export, packed into a Streamlit secret, and never needs
  the API key.

## Design decisions

- **One model, no cascade:** Haiku for every resume; failed parses are kept and flagged for
  review rather than retried on a larger model.
- **Convert, don't clean:** conversion only turns files into text; cleaning is future work.
- **Evidence quotes are stored, not verified:** shown in the detail panel for a human to check.
- **No parse cache:** the pipeline re-parses everything on each run (about 2 minutes and a few
  cents for 10 resumes), which keeps the code simple at this volume.
- **Config-driven UI:** filters and charts are small classes configured in a registry; adding one
  is one instance. All colors and fonts come from `app/theme.py`.

## Known limitations

- Overlapping jobs are summed, not merged, when computing years of experience.
- Model output varies slightly between runs (e.g. whether a borderline role counts as
  full-time).
- Years of experience are as of the last pipeline run; re-run (and re-pack) to bring them up
  to date.
- Free-form dates are normalized by rules, so an unusual format (e.g. "Summer 2016") may fall
  back to year-only precision; each such case is noted on the job.
- No automated accuracy evals: gold labels were drafted and compared by hand.

## Future work

- Skill taxonomy and ranking; saved personas per job posting with weighted matching.
- Semantic search over job bullets; requisition matching from a pasted job description.
- A database-backed `CandidateRepository` and incremental ingestion.
- LLM ops: automated evals vs gold labels as a CI gate, drift monitoring, a Haiku → Sonnet
  cascade for resumes that fail checks.
- Privacy: PII masking before LLM calls, access control, audit logging.

## AI assistance

Built with Claude Code; all code was reviewed before commit.
