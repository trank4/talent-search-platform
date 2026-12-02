"""FeatureBuilder and job-date normalization on a synthetic resume (no real resume text)."""

import pytest

from resume_platform.postprocess.features import (
    FeatureBuilder,
    candidate_id,
    candidate_sectors,
    normalize_job,
    seniority_band,
)
from tests.synthetic import AS_OF
from tests.synthetic import make_edu as _edu
from tests.synthetic import make_job as _job
from tests.synthetic import make_result as _result

# --- normalize_job ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "start, end, duration, exp_start, exp_end, months",
    [
        ("May 2021", "Aug 2021", "", "2021-05", "2021-08", 3),
        ("Jan'24", "Present", "", "2024-01", "present", 21),  # present -> AS_OF (Oct 2025)
        # "Since May 2024" means ongoing, whichever field the model copied it into:
        ("May 2024", "Since May 2024", "", "2024-05", "present", 17),
        ("Since May 2024", "", "", "2024-05", "present", 17),
        ("May 2024", "", "Since May 2024", "2024-05", "present", 17),
        ("Since 2019", "Mar 2021", "", "2019", "2021-03", 26),  # a real end date wins
        ("2016", "2019", "", "2016", "2019", 47),  # year-only: Jan start, Dec end
        ("", "", "8 years 10 months", None, None, 106),  # duration only
    ],
)
def test_normalize_job_dates(start, end, duration, exp_start, exp_end, months):
    j = normalize_job(_job(start=start, end=end, duration=duration), AS_OF)
    assert (j.start, j.end, j.months) == (exp_start, exp_end, months)


def test_year_only_dates_are_noted():
    j = normalize_job(_job(start="2016", end="2019"), AS_OF)
    assert any("year only" in n for n in j.notes)


def test_end_before_start_gives_no_duration():
    j = normalize_job(_job(start="May 2022", end="Jan 2021"), AS_OF)
    assert j.months is None and "end before start" in j.notes


def test_no_dates_gives_no_duration():
    j = normalize_job(_job(), AS_OF)
    assert j.months is None and j.years == 0 and "no usable dates" in j.notes


def test_unparseable_duration_is_noted():
    j = normalize_job(_job(duration="8 weeks"), AS_OF)
    assert j.months is None and j.notes


# --- FeatureBuilder ------------------------------------------------------------------------


def test_years_count_full_time_only_and_buy_side_by_firm_type():
    result = _result(
        [
            _job(start="Jan 2023", end="Present", ftype="hedge_fund"),  # 33 months, buy-side
            _job(start="Jan 2020", end="Jan 2023", ftype="investment_bank"),  # 36 months
            _job(start="Jun 2019", end="Aug 2019", etype="internship"),  # excluded
        ]
    )
    f = FeatureBuilder(AS_OF).build(result)
    assert f["total_years_ft"] == pytest.approx(5.75)
    assert f["buy_side_years"] == pytest.approx(2.75)
    assert f["has_buy_side"] is True
    assert f["n_jobs_ft"] == 2
    assert f["seniority_band"] == "mid"


def test_current_job_prefers_ongoing_full_time():
    result = _result(
        [
            _job(firm="Side Project", start="Jan 2025", end="Present", etype="project"),
            _job(firm="Acme Capital", start="Jan 2023", end="Present"),
        ]
    )
    f = FeatureBuilder(AS_OF).build(result)
    assert f["current_firm"] == "Acme Capital"
    assert f["current_firm_type"] == "hedge_fund"


def test_current_job_falls_back_to_most_recent():
    result = _result([_job(firm="Latest Co", start="2020", end="2022"), _job(firm="Older Co")])
    assert FeatureBuilder(AS_OF).build(result)["current_firm"] == "Latest Co"


def test_flags_highest_degree_and_ex_millennium():
    result = _result(
        [_job(firm="Millennium Management", start="2018", end="2020")],
        education=[_edu("bachelor"), _edu("mba", "Business School")],
    )
    f = FeatureBuilder(AS_OF).build(result)
    assert f["ex_millennium"] is True
    assert f["highest_degree"] == "mba"
    assert f["schools"] == ["State University", "Business School"]
    assert f["flags"] == ["dates ambiguous"]
    assert f["needs_review"] is False


def test_failed_parse_still_gives_a_row_needing_review():
    result = _result([])
    result.data, result.status, result.error = None, "error", "truncated (max_tokens)"
    f = FeatureBuilder(AS_OF).build(result)
    assert f["needs_review"] is True
    assert f["flags"] == ["truncated (max_tokens)"]
    assert f["source_file"] == "jane.docx"


def test_candidate_id_is_stable_across_spacing_and_case():
    assert candidate_id("Jane  Doe", "Jane.Doe@Example.com") == candidate_id(
        "jane doe", "jane.doe@example.com"
    )


@pytest.mark.parametrize(
    "years, band", [(0, "junior"), (2.99, "junior"), (3, "mid"), (7, "senior")]
)
def test_seniority_band_thresholds(years, band):
    assert seniority_band(years) == band


# --- candidate_sectors -----------------------------------------------------------------------


def _sector_jobs(*specs):
    return [normalize_job(_job(etype=etype, sectors=sectors), AS_OF) for etype, sectors in specs]


@pytest.mark.parametrize(
    "specs, expected",
    [
        # union in most-recent-first order, de-duplicated
        (
            [("full_time", ["healthcare"]), ("full_time", ["technology", "healthcare"])],
            ["healthcare", "technology"],
        ),
        # internships don't count
        ([("full_time", ["energy"]), ("internship", ["consumer"])], ["energy"]),
        # generalist dropped once a specific sector exists
        ([("full_time", ["generalist"]), ("full_time", ["consumer"])], ["consumer"]),
        # nothing specific (e.g. quant dev, banking-only) -> generalist
        ([("full_time", []), ("full_time", [])], ["generalist"]),
        ([], ["generalist"]),
    ],
)
def test_candidate_sectors(specs, expected):
    assert candidate_sectors(_sector_jobs(*specs)) == expected
