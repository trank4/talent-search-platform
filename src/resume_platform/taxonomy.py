"""Fixed label sets shared by the prompt, the Pydantic schema, the features and the app.

Kept outside ``parsing`` so the app can import them: importing anything from ``parsing``
pulls in ``anthropic``, which the deployed app does not install.

Each member carries its machine code (the enum value, stored in JSON/CSV), a display label
(UI) and an optional one-line definition (rendered into the system prompt), so the three can't
drift apart. Pydantic still sees a plain string enum.
"""

from __future__ import annotations

from enum import StrEnum


class Label(StrEnum):
    """A fixed label set: ``Member = "code", "Display label", "definition for the prompt"``."""

    label: str
    definition: str

    def __new__(cls, code: str, label: str, definition: str = "") -> Label:
        member = str.__new__(cls, code)
        member._value_ = code
        member.label = label
        member.definition = definition
        return member

    @classmethod
    def labels(cls) -> dict[str, str]:
        """Code -> display label, in declaration order (the app's lookups and dropdowns)."""

        return {m.value: m.label for m in cls}

    @classmethod
    def prompt_bullets(cls) -> str:
        """``- code: definition`` lines; one-liners keep label accuracy high."""

        return "\n".join(f"- {m.value}: {m.definition}" for m in cls)


class Region(Label):
    """Where the candidate *currently works* (not phone or school)."""

    US = "us", "US"
    EMEA = "emea", "EMEA"
    APAC = "apac", "APAC"
    UNKNOWN = "unknown", "Unknown"


class Strategy(Label):
    FUNDAMENTAL_EQUITY = (
        "fundamental_equity",
        "Fundamental Equity",
        "company-level research and modelling, long/short equity",
    )
    SYSTEMATIC_QUANT = (
        "systematic_quant",
        "Systematic / Quant",
        "builds or backtests signals or models",
    )
    QUANT_DEV = (
        "quant_dev",
        "Quant Developer",
        "engineering in pricing or trading libraries (C++/C#)",
    )
    CREDIT = "credit", "Credit", "corporate/sovereign credit, high yield, distressed"
    MACRO = "macro", "Macro", "rates, FX, cross-asset macro"
    PRIVATE_MARKETS = (
        "private_markets",
        "Private Markets",
        "private equity, venture, private credit",
    )
    OTHER = "other", "Other", "none of the above"


class Sector(Label):
    """Industry coverage only; no overlap with Strategy (credit/macro are strategies)."""

    TECHNOLOGY = "technology", "Technology", "software, semis, hardware, internet"
    MEDIA_TELECOM = (
        "media_telecom",
        "Media & Telecom",
        "media, telecom, entertainment (TMT = technology + media_telecom)",
    )
    HEALTHCARE = (
        "healthcare",
        "Healthcare",
        "pharma, biotech, medtech, diagnostics, hospitals",
    )
    FINANCIALS = "financials", "Financials", "banks, insurers, asset managers, exchanges"
    ENERGY = "energy", "Energy", "oil & gas, renewables, utilities-adjacent power"
    INDUSTRIALS = "industrials", "Industrials", "capital goods, transport, aerospace & defence"
    CONSUMER = "consumer", "Consumer", "retail, staples, discretionary, leisure"
    REAL_ESTATE = "real_estate", "Real Estate", "REITs, property"
    MATERIALS = "materials", "Materials", "chemicals, metals & mining, packaging"
    UTILITIES = "utilities", "Utilities", "regulated power, water, gas utilities"
    GENERALIST = "generalist", "Generalist", "no stated sector focus"


class FirmType(Label):
    HEDGE_FUND = "hedge_fund", "Hedge Fund"
    ASSET_MANAGER = "asset_manager", "Asset Manager"
    SELL_SIDE_RESEARCH = "sell_side_research", "Sell-side Research"
    INVESTMENT_BANK = "investment_bank", "Investment Bank"
    PRIVATE_EQUITY = "private_equity", "Private Equity"
    COMMERCIAL_BANK = "commercial_bank", "Commercial Bank"
    CORPORATE = "corporate", "Corporate"
    OTHER = "other", "Other"

    @property
    def is_buy_side(self) -> bool:
        """Counts toward buy-side years (PLAN §9)."""

        return self in {FirmType.HEDGE_FUND, FirmType.ASSET_MANAGER, FirmType.PRIVATE_EQUITY}


class EmploymentType(Label):
    FULL_TIME = "full_time", "Full-time"
    INTERNSHIP = "internship", "Internship"
    PART_TIME = "part_time", "Part-time"
    CONTRACT = "contract", "Contract"
    PROJECT = "project", "Project"


class DegreeLevel(Label):
    BACHELOR = "bachelor", "Bachelor's"
    MASTER = "master", "Master's"
    MBA = "mba", "MBA"
    PHD = "phd", "PhD"
    DIPLOMA = "diploma", "Diploma"
    OTHER = "other", "Other"

    @property
    def rank(self) -> int:
        """For "highest degree" (PLAN §9): higher wins; an MBA ties with a Master's."""

        return {"other": 0, "diploma": 1, "bachelor": 2, "master": 3, "mba": 3, "phd": 4}[
            self.value
        ]


class CfaStatus(Label):
    CHARTERHOLDER = "charterholder", "CFA Charterholder"
    LEVEL3_PASSED = "level3_passed", "CFA Level III Passed"
    LEVEL2_PASSED = "level2_passed", "CFA Level II Passed"
    LEVEL1_PASSED = "level1_passed", "CFA Level I Passed"
    CANDIDATE = "candidate", "CFA Candidate"
    NONE = "none", "None"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SeniorityBand(Label):
    """Computed from total full-time years, not extracted (PLAN §6/§9)."""

    JUNIOR = "junior", "Junior (< 3 yrs)"
    MID = "mid", "Mid (3–7 yrs)"
    SENIOR = "senior", "Senior (≥ 7 yrs)"
