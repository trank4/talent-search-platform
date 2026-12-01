"""Structured-output schema for a parsed resume (PLAN §6).

Structured outputs limit optional parameters and unions, so every field is required; the
model emits "" or [] for "not present" and post-processing converts those to None. Dates are
copied verbatim (``*_raw``) and normalized later in code. Each label carries an evidence quote
that grounding checks against our own converted Markdown.
"""

from __future__ import annotations

from pydantic import BaseModel

from ..taxonomy import (
    CfaStatus,
    Confidence,
    DegreeLevel,
    EmploymentType,
    FirmType,
    Region,
    Sector,
    Strategy,
)


class Job(BaseModel):
    firm: str
    title: str
    location: str  # "" if absent
    start_raw: str  # verbatim, e.g. "May'23"; "" if only a duration is given
    end_raw: str  # verbatim, e.g. "till date", "Present"
    duration_raw: str  # verbatim, e.g. "8 years 10 months"; "" if absent
    employment_type: EmploymentType
    firm_type: FirmType
    sectors: list[Sector]
    evidence: str  # exact line naming firm and/or title


class Education(BaseModel):
    institution: str
    degree: str
    degree_level: DegreeLevel
    field: str
    end_raw: str
    evidence: str


class LabelEvidence(BaseModel):
    confidence: Confidence
    evidence: str  # verbatim quote supporting the label


class ResumeExtract(BaseModel):
    name: str  # as written, without titles/suffixes ("Dr.", ", CFA")
    email: str
    phone: str
    current_location: str
    region: Region
    region_evidence: LabelEvidence
    strategies: list[Strategy]
    strategy_evidence: LabelEvidence
    primary_sectors: list[Sector]
    sector_evidence: LabelEvidence
    cfa_status: CfaStatus
    other_certifications: list[str]
    languages: list[str]
    technical_skills: list[str]
    jobs: list[Job]  # most recent first
    education: list[Education]
    summary: str  # 1-2 neutral sentences for the results table
    extraction_notes: list[str]  # the model's own doubts
