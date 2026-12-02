"""Derived candidate columns computed in code from the LLM extract (PLAN §9).

The model only copies facts; everything here is arithmetic or lookups, so it is deterministic,
unit-tested and cheap to change (re-running it never calls the API).

Years of experience = sum of full-time job durations (no overlap merging; a known limitation).
"Present" resolves to the date the pipeline runs, so years are current as of each run.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from datetime import date

from ..config import settings
from ..parsing.result import ParseResult
from ..parsing.schema import Job
from ..taxonomy import (
    EmploymentType,
    FirmType,
    Sector,
    SeniorityBand,
)
from .dates import ParsedDate, parse_date, parse_duration_months

PRESENT = "present"
ONGOING = ParsedDate(None, None, True, "")
# "Since May 2022" means an ongoing job; the model may copy it into any of the three fields.
_SINCE = re.compile(r"^\s*since\b", re.IGNORECASE)


@dataclass
class NormalizedJob:
    """One job with dates parsed: start/end as "YYYY-MM", "YYYY" or "present"."""

    firm: str
    title: str
    employment_type: str
    firm_type: str
    sectors: list[str]
    start: str | None
    end: str | None
    months: int | None  # None when the dates can't be turned into a duration
    notes: list[str] = field(default_factory=list)

    @property
    def years(self) -> float:
        return round((self.months or 0) / 12, 2)

    @property
    def is_full_time(self) -> bool:
        return self.employment_type == EmploymentType.FULL_TIME

    def to_dict(self) -> dict:
        return asdict(self) | {"years": self.years}


def _fmt(d: ParsedDate) -> str | None:
    if d.is_present:
        return PRESENT
    if d.year is None:
        return None
    return f"{d.year}-{d.month:02d}" if d.month else str(d.year)


def _month_index(d: ParsedDate, as_of: date, *, is_end: bool) -> int | None:
    """Months since year 0. Year-only dates count as January (start) or December (end)."""

    if d.is_present:
        return as_of.year * 12 + as_of.month - 1
    if d.year is None:
        return None
    month = d.month or (12 if is_end else 1)
    return d.year * 12 + month - 1


def normalize_job(job: Job, as_of: date) -> NormalizedJob:
    """Parse a job's verbatim dates into normalized start/end and a duration in months."""

    since = next((f for f in (job.start_raw, job.end_raw, job.duration_raw) if _SINCE.match(f)), "")
    start = parse_date(job.start_raw.strip() or since)
    # Ongoing unless a real end date was given alongside the "since".
    if since and (not job.end_raw.strip() or _SINCE.match(job.end_raw)):
        end = ONGOING
    else:
        end = parse_date(job.end_raw)

    notes: list[str] = []
    months: int | None = None
    s_idx = _month_index(start, as_of, is_end=False)
    e_idx = _month_index(end, as_of, is_end=True)
    if s_idx is not None and e_idx is not None:
        months = e_idx - s_idx
        if months < 0:
            notes.append("end before start")
            months = None
    elif job.duration_raw:
        months = parse_duration_months(job.duration_raw)
        if months is None:
            notes.append(f"unparseable duration: {job.duration_raw!r}")
    else:
        notes.append("no usable dates")

    for label, raw, parsed in (("start", job.start_raw, start), ("end", job.end_raw, end)):
        if raw and parsed.note:
            notes.append(f"{label} {parsed.note}: {raw!r}")

    return NormalizedJob(
        firm=job.firm,
        title=job.title,
        employment_type=job.employment_type.value,
        firm_type=job.firm_type.value,
        sectors=[s.value for s in job.sectors],
        start=_fmt(start),
        end=_fmt(end),
        months=months,
        notes=notes,
    )


def candidate_id(name: str, email: str) -> str:
    """Stable ID from normalized name + email: a hook for future de-duplication."""

    key = f"{' '.join(name.lower().split())}|{email.lower().replace(' ', '')}"
    return hashlib.sha256(key.encode()).hexdigest()[:12]


def candidate_sectors(jobs: list[NormalizedJob]) -> list[str]:
    """Union of full-time job sectors, most recent job first.

    Why computed here: the model tags sectors per job (empty for banking/consulting roles), and
    the candidate-level list is plain set logic. ``generalist`` is only a fallback, used when no
    job names a specific sector.
    """

    seen: list[str] = []
    for job in jobs:
        if job.is_full_time:
            seen += [s for s in job.sectors if s not in seen]
    specific = [s for s in seen if s != Sector.GENERALIST]
    return specific or [Sector.GENERALIST.value]


def seniority_band(years: float) -> SeniorityBand:
    if years < settings.seniority_mid_min_years:
        return SeniorityBand.JUNIOR
    if years < settings.seniority_senior_min_years:
        return SeniorityBand.MID
    return SeniorityBand.SENIOR


class FeatureBuilder:
    """Turns one ParseResult into flat candidate columns plus its normalized jobs."""

    def __init__(self, as_of: date | None = None) -> None:
        self.as_of = as_of or date.today()  # "Present" = the day the pipeline runs

    def jobs(self, result: ParseResult) -> list[NormalizedJob]:
        if result.data is None:
            return []
        return [normalize_job(j, self.as_of) for j in result.data.jobs]

    def build(self, result: ParseResult, jobs: list[NormalizedJob] | None = None) -> dict:
        jobs = self.jobs(result) if jobs is None else jobs
        meta = {
            "parse_model": result.model,
            "route": result.route,
            "source_file": result.file,
            "needs_review": result.status != "ok",
        }
        d = result.data
        if d is None:
            return {"candidate_id": candidate_id(result.file, ""), "flags": [result.error]} | meta

        full_time = [j for j in jobs if j.is_full_time]
        total_years = round(sum(j.years for j in full_time), 2)
        buy_side_years = round(
            sum(j.years for j in full_time if FirmType(j.firm_type).is_buy_side), 2
        )
        # Jobs are most-recent-first: prefer an ongoing full-time job, else the latest one.
        current = next((j for j in full_time if j.end == PRESENT), None) or next(
            iter(full_time or jobs), None
        )
        degrees = sorted(d.education, key=lambda e: e.degree_level.rank)

        return {
            "candidate_id": candidate_id(d.name, d.email),
            "name": d.name,
            "email": d.email or None,
            "phone": d.phone or None,
            "current_location": d.current_location or None,
            "region": d.region.value,
            "strategies": [s.value for s in d.strategies],
            "primary_sectors": candidate_sectors(jobs),
            "cfa_status": d.cfa_status.value,
            "current_firm": current.firm if current else None,
            "current_title": current.title if current else None,
            "current_firm_type": current.firm_type if current else None,
            "total_years_ft": total_years,
            "buy_side_years": buy_side_years,
            "seniority_band": seniority_band(total_years).value,
            "has_buy_side": buy_side_years > 0,
            "ex_millennium": any("millennium" in j.firm.lower() for j in jobs),
            "highest_degree": degrees[-1].degree_level.value if degrees else None,
            "schools": [e.institution for e in d.education],
            "n_jobs_ft": len(full_time),
            "summary": d.summary,
            "flags": list(d.extraction_notes),
        } | meta
