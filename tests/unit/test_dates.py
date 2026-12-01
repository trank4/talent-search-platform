import pytest

from resume_platform.postprocess.dates import (
    parse_date,
    parse_duration_months,
    split_range,
)


@pytest.mark.parametrize(
    "raw, year, month",
    [
        ("May'23", 2023, 5),
        ("Mayr'23", 2023, 5),  # typo
        ("Oct-'20", 2020, 10),
        ("Sept.2021", 2021, 9),
        ("June.2021", 2021, 6),
        ("August/2019", 2019, 8),
        ("Sep 2021", 2021, 9),
        ("Mar 2023", 2023, 3),
        ("October 2019", 2019, 10),
        ("May 2017", 2017, 5),
        ("Apr-'18", 2018, 4),
        ("Since May 2022", 2022, 5),  # "Since" is a start, not present
    ],
)
def test_month_year_formats(raw, year, month):
    d = parse_date(raw)
    assert (d.year, d.month) == (year, month)
    assert not d.is_present
    assert d.ok


def test_year_only_flags_but_is_ok():
    d = parse_date("2013")
    assert (d.year, d.month) == (2013, None)
    assert d.note == "year only"
    assert d.ok


@pytest.mark.parametrize("raw", ["till date", "till now", "Present", "Current", "to date"])
def test_present_tokens(raw):
    d = parse_date(raw)
    assert d.is_present and d.ok


@pytest.mark.parametrize("raw", ["", "n/a", "tbd"])
def test_unparseable(raw):
    d = parse_date(raw)
    assert not d.ok and d.note == "unparseable"


@pytest.mark.parametrize(
    "raw, start, end",
    [
        ("From June 2021 to August 2021", "From June 2021", "August 2021"),
        ("Oct-'20 to Apr'22", "Oct-'20", "Apr'22"),
        ("May'22 to till now", "May'22", "till now"),
        ("Apr-'18 – Apr-'20", "Apr-'18", "Apr-'20"),
        ("2013", "2013", ""),
    ],
)
def test_split_range(raw, start, end):
    assert split_range(raw) == (start, end)


def test_split_range_then_parse_handles_leading_from():
    start, end = split_range("From June 2021 to August 2021")
    assert (parse_date(start).year, parse_date(start).month) == (2021, 6)
    assert (parse_date(end).year, parse_date(end).month) == (2021, 8)


@pytest.mark.parametrize(
    "raw, months",
    [
        ("8 years 10 months", 106),
        ("2 years", 24),
        ("6 months", 6),
        ("1 year 1 month", 13),
        ("", None),
        ("no numbers here", None),
    ],
)
def test_parse_duration_months(raw, months):
    assert parse_duration_months(raw) == months
