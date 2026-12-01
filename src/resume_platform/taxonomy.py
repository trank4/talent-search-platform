"""Fixed taxonomies shared by the prompt, the Pydantic schema, the app, and gold labels.

Why these are here and not in the schema: the same label sets drive the structured-output
enums, the Streamlit filter options, and the gold-label format, so they live in one place.
Values are the stable machine codes (stored in JSON/CSV); the ``*_LABELS`` maps give the
human-readable text shown in the UI and prompt.
"""

from __future__ import annotations

from enum import StrEnum


class Region(StrEnum):
    """Where the candidate *currently works* (not phone or school)."""

    US = "us"
    EMEA = "emea"
    APAC = "apac"
    UNKNOWN = "unknown"


REGION_LABELS: dict[Region, str] = {
    Region.US: "US",
    Region.EMEA: "EMEA",
    Region.APAC: "APAC",
    Region.UNKNOWN: "Unknown",
}


class Strategy(StrEnum):
    FUNDAMENTAL_EQUITY = "fundamental_equity"
    SYSTEMATIC_QUANT = "systematic_quant"
    QUANT_DEV = "quant_dev"
    CREDIT = "credit"
    MACRO = "macro"
    PRIVATE_MARKETS = "private_markets"
    OTHER = "other"


STRATEGY_LABELS: dict[Strategy, str] = {
    Strategy.FUNDAMENTAL_EQUITY: "Fundamental Equity",
    Strategy.SYSTEMATIC_QUANT: "Systematic / Quant",
    Strategy.QUANT_DEV: "Quant Developer",
    Strategy.CREDIT: "Credit",
    Strategy.MACRO: "Macro",
    Strategy.PRIVATE_MARKETS: "Private Markets",
    Strategy.OTHER: "Other",
}

# One-line meanings, rendered into the system prompt (and reusable as UI tooltips).
STRATEGY_DEFS: dict[Strategy, str] = {
    Strategy.FUNDAMENTAL_EQUITY: "company-level research and modelling, long/short equity",
    Strategy.SYSTEMATIC_QUANT: "builds or backtests signals or models",
    Strategy.QUANT_DEV: "engineering in pricing or trading libraries (C++/C#)",
    Strategy.CREDIT: "corporate/sovereign credit, high yield, distressed",
    Strategy.MACRO: "rates, FX, cross-asset macro",
    Strategy.PRIVATE_MARKETS: "private equity, venture, private credit",
    Strategy.OTHER: "none of the above",
}


class Sector(StrEnum):
    """Industry coverage only; no overlap with Strategy (credit/macro are strategies)."""

    TECHNOLOGY = "technology"
    MEDIA_TELECOM = "media_telecom"
    HEALTHCARE = "healthcare"
    FINANCIALS = "financials"
    ENERGY = "energy"
    INDUSTRIALS = "industrials"
    CONSUMER = "consumer"
    REAL_ESTATE = "real_estate"
    MATERIALS = "materials"
    UTILITIES = "utilities"
    GENERALIST = "generalist"


SECTOR_LABELS: dict[Sector, str] = {
    Sector.TECHNOLOGY: "Technology",
    Sector.MEDIA_TELECOM: "Media & Telecom",
    Sector.HEALTHCARE: "Healthcare",
    Sector.FINANCIALS: "Financials",
    Sector.ENERGY: "Energy",
    Sector.INDUSTRIALS: "Industrials",
    Sector.CONSUMER: "Consumer",
    Sector.REAL_ESTATE: "Real Estate",
    Sector.MATERIALS: "Materials",
    Sector.UTILITIES: "Utilities",
    Sector.GENERALIST: "Generalist",
}

SECTOR_DEFS: dict[Sector, str] = {
    Sector.TECHNOLOGY: "software, semis, hardware, internet",
    Sector.MEDIA_TELECOM: "media, telecom, entertainment (TMT = technology + media_telecom)",
    Sector.HEALTHCARE: "pharma, biotech, medtech, diagnostics, hospitals",
    Sector.FINANCIALS: "banks, insurers, asset managers, exchanges",
    Sector.ENERGY: "oil & gas, renewables, utilities-adjacent power",
    Sector.INDUSTRIALS: "capital goods, transport, aerospace & defence",
    Sector.CONSUMER: "retail, staples, discretionary, leisure",
    Sector.REAL_ESTATE: "REITs, property",
    Sector.MATERIALS: "chemicals, metals & mining, packaging",
    Sector.UTILITIES: "regulated power, water, gas utilities",
    Sector.GENERALIST: "no stated sector focus",
}


class FirmType(StrEnum):
    HEDGE_FUND = "hedge_fund"
    ASSET_MANAGER = "asset_manager"
    SELL_SIDE_RESEARCH = "sell_side_research"
    INVESTMENT_BANK = "investment_bank"
    PRIVATE_EQUITY = "private_equity"
    COMMERCIAL_BANK = "commercial_bank"
    CORPORATE = "corporate"
    OTHER = "other"


FIRM_TYPE_LABELS: dict[FirmType, str] = {
    FirmType.HEDGE_FUND: "Hedge Fund",
    FirmType.ASSET_MANAGER: "Asset Manager",
    FirmType.SELL_SIDE_RESEARCH: "Sell-side Research",
    FirmType.INVESTMENT_BANK: "Investment Bank",
    FirmType.PRIVATE_EQUITY: "Private Equity",
    FirmType.COMMERCIAL_BANK: "Commercial Bank",
    FirmType.CORPORATE: "Corporate",
    FirmType.OTHER: "Other",
}

# Firm types that count as buy-side experience (PLAN §9, buy_side_years).
BUY_SIDE_FIRM_TYPES: frozenset[FirmType] = frozenset(
    {FirmType.HEDGE_FUND, FirmType.ASSET_MANAGER, FirmType.PRIVATE_EQUITY}
)


class EmploymentType(StrEnum):
    FULL_TIME = "full_time"
    INTERNSHIP = "internship"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    PROJECT = "project"


EMPLOYMENT_TYPE_LABELS: dict[EmploymentType, str] = {
    EmploymentType.FULL_TIME: "Full-time",
    EmploymentType.INTERNSHIP: "Internship",
    EmploymentType.PART_TIME: "Part-time",
    EmploymentType.CONTRACT: "Contract",
    EmploymentType.PROJECT: "Project",
}


class DegreeLevel(StrEnum):
    BACHELOR = "bachelor"
    MASTER = "master"
    MBA = "mba"
    PHD = "phd"
    DIPLOMA = "diploma"
    OTHER = "other"


DEGREE_LEVEL_LABELS: dict[DegreeLevel, str] = {
    DegreeLevel.BACHELOR: "Bachelor's",
    DegreeLevel.MASTER: "Master's",
    DegreeLevel.MBA: "MBA",
    DegreeLevel.PHD: "PhD",
    DegreeLevel.DIPLOMA: "Diploma",
    DegreeLevel.OTHER: "Other",
}

# Ranking for "highest degree" (PLAN §9, features). Higher wins.
DEGREE_LEVEL_RANK: dict[DegreeLevel, int] = {
    DegreeLevel.OTHER: 0,
    DegreeLevel.DIPLOMA: 1,
    DegreeLevel.BACHELOR: 2,
    DegreeLevel.MASTER: 3,
    DegreeLevel.MBA: 3,
    DegreeLevel.PHD: 4,
}


class CfaStatus(StrEnum):
    CHARTERHOLDER = "charterholder"
    LEVEL3_PASSED = "level3_passed"
    LEVEL2_PASSED = "level2_passed"
    LEVEL1_PASSED = "level1_passed"
    CANDIDATE = "candidate"
    NONE = "none"


CFA_STATUS_LABELS: dict[CfaStatus, str] = {
    CfaStatus.CHARTERHOLDER: "CFA Charterholder",
    CfaStatus.LEVEL3_PASSED: "CFA Level III Passed",
    CfaStatus.LEVEL2_PASSED: "CFA Level II Passed",
    CfaStatus.LEVEL1_PASSED: "CFA Level I Passed",
    CfaStatus.CANDIDATE: "CFA Candidate",
    CfaStatus.NONE: "None",
}


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SeniorityBand(StrEnum):
    """Computed from total full-time years, not extracted (PLAN §6/§9)."""

    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"


SENIORITY_BAND_LABELS: dict[SeniorityBand, str] = {
    SeniorityBand.JUNIOR: "Junior (< 3 yrs)",
    SeniorityBand.MID: "Mid (3–7 yrs)",
    SeniorityBand.SENIOR: "Senior (≥ 7 yrs)",
}


def label_choices(labels: dict[StrEnum, str]) -> list[tuple[str, str]]:
    """Return ``(code, label)`` pairs for building ordered UI dropdowns."""

    return [(member.value, text) for member, text in labels.items()]
