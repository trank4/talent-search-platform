# CLAUDE.md — Resume Search Platform (Millennium BD take-home)

Standing instructions for Claude Code in this repo. The full spec is in `docs/PLAN.md` —
read it before starting any milestone, and re-read the relevant section before each one.

## What this is
A take-home case study: parse 10 resumes (PDF/DOCX) with the Anthropic API into structured
data, export JSON/CSV, and serve a Streamlit search app for a hedge fund Business Development
team. Deliverables: this repo, a Jupyter notebook write-up generated from the repo's modules,
a deployed Streamlit link, and JSON/CSV exports. Total budget is about 9 hours of build time.

## How we work
- Build **one milestone at a time** (see PLAN.md §16). At each **CHECKPOINT**, stop, summarize
  what was built and what you observed, and wait for Khoa's go-ahead.
- After a milestone's tests pass, **commit** with a conventional message
  (`feat(extraction): walk docx text boxes`). Small, meaningful commits. **Never push** unless asked.
- When something in PLAN.md is ambiguous or conflicts with what the data shows, ask — don't guess.
- If a milestone is running long, say so and propose cuts from the cut list (PLAN.md §16).

## Commands
```bash
poetry install --with parsing,dev          # full dev environment
poetry run pytest                          # offline unit tests (default; no API calls)
poetry run pytest -m eval                  # LLM evals vs gold labels (uses API / parsed outputs)
poetry run ruff check . && poetry run ruff format .
poetry run resume-platform convert         # files → Markdown + conversion report
poetry run resume-platform parse --mode batch   # LLM parsing (batch, Haiku)
poetry run resume-platform export          # post-process + JSON/CSV exports
poetry run build-notebook                  # regenerate notebooks/case_study.ipynb (local only)
poetry run pack-secrets                    # print Streamlit secrets snippet for the deployed app
poetry run streamlit run app/streamlit_app.py
```

## Rules
- **Secrets (the repo is PUBLIC):** the API key lives in `.env` (gitignored). Never print, log,
  echo, or commit it; never write it into cache files, reports or notebooks. Run the secret-scan
  pre-commit hook before every commit. If a key ever reaches a commit, stop and tell Khoa so he can
  rotate it. The deployed app must not need the key.
- **API usage:** don't guess SDK parameters. Check the current Anthropic docs/SDK
  (structured outputs via `output_config.format` / `messages.parse`, Message Batches) before writing
  API code. Pin exact model IDs in `config.py`; no "latest" aliases.
- **Recruiter material stays local (PLAN.md §15.1).** The resumes, the brief, and everything
  derived from them never get committed: converted Markdown, LLM cache, gold labels, exports, eval
  reports, the notebook, and `docs/PLAN.md`. Before every commit, check `git status` and confirm
  the path-guard hook passed. Never use `git add -f` on these paths. Never copy resume text,
  candidate names or resume file names into code, tests, comments or prompt examples: use
  synthetic fixtures and the synthetic `data/demo/` dataset instead. If anything from these paths
  ever gets committed, stop and tell Khoa before going further.
- **Don't modify `data/raw/`.** Treat the resumes as read-only inputs.
- **The LLM extracts; Python computes.** Dates are copied verbatim by the model and normalized
  in code; years of experience, seniority, and derived flags are computed in code.
- **Pure logic vs. UI:** filter masks, chart figure builders, and feature engineering are pure
  functions/methods with unit tests. Streamlit calls live only in `render()` methods and `app/`.
- **Design system:** all colors, fonts, and Plotly styling come from `app/theme.py`. No hardcoded
  hex values or font names in components.
- **Keep it simple:** one base class plus a few generic subclasses per concept, configured by
  instances in a registry. No Docker, no extra infrastructure, no new dependencies without a reason
  stated in the commit message.
- **Tests:** unit tests must run offline and fast, and must pass in CI without the local-only files.
  Anything that hits the API is marked `@pytest.mark.eval`. Anything that needs `data/raw/` is
  marked `@pytest.mark.local_data` and skips automatically when the folder is missing.
- **Notebook:** it is a display-only submission document and is never executed. Never hand-edit
  `notebooks/case_study.ipynb`; edit modules or `notebooks/story/*.md` and rebuild.
- **Convert, don't clean:** the conversion layer only turns files into Markdown plus minimal
  normalization (whitespace, fixed ligature map). Don't add content cleaning; it's listed as future work.
- **One model, no cascade:** all parsing uses Haiku. Results that fail validation or grounding are
  flagged `needs_review`, not retried on another model. Grounding always checks against our own
  converted Markdown, never LLM output.
- **Code style:** type hints, short docstrings on public classes/functions explaining *why*,
  ruff-clean. Readable over clever; reviewers will read this code.
