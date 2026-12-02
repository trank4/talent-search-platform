"""Synthetic resume builders shared by unit tests (invented data only, never real resumes)."""

from datetime import date

from resume_platform.parsing.result import ParseResult
from resume_platform.parsing.schema import Education, Job, LabelEvidence, ResumeExtract

AS_OF = date(2025, 10, 1)
_EV = LabelEvidence(confidence="high", evidence="")


def make_job(
    firm="Acme Capital",
    start="",
    end="",
    duration="",
    etype="full_time",
    ftype="hedge_fund",
    sectors=("technology",),
):
    return Job(
        firm=firm,
        title="Analyst",
        location="",
        start_raw=start,
        end_raw=end,
        duration_raw=duration,
        employment_type=etype,
        firm_type=ftype,
        sectors=list(sectors),
        evidence="",
    )


def make_edu(level, institution="State University"):
    return Education(
        institution=institution, degree="", degree_level=level, field="", end_raw="", evidence=""
    )


def make_result(jobs, education=(), status="ok") -> ParseResult:
    data = ResumeExtract(
        name="Jane  Doe",
        email="jane.doe@example.com",
        phone="",
        current_location="New York",
        region="us",
        region_evidence=_EV,
        strategies=["fundamental_equity"],
        strategy_evidence=_EV,
        cfa_status="none",
        other_certifications=[],
        languages=[],
        technical_skills=[],
        jobs=list(jobs),
        education=list(education),
        summary="",
        extraction_notes=["dates ambiguous"],
    )
    return ParseResult(
        doc_sha="x",
        file="jane.docx",
        model="m",
        prompt_version="v2",
        route="markdown",
        status=status,
        data=data,
        error=None,
        usage={"input": 0, "output": 0},
        latency_s=0.0,
    )
