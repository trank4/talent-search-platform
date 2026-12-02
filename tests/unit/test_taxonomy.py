"""Label sets: every member needs a display label, and prompt-facing ones a definition."""

import pytest

from resume_platform.parsing.prompts import SYSTEM_PROMPT
from resume_platform.parsing.schema import ResumeExtract
from resume_platform.taxonomy import (
    CfaStatus,
    DegreeLevel,
    EmploymentType,
    FirmType,
    Label,
    Region,
    Sector,
    SeniorityBand,
    Strategy,
)

LABEL_SETS = [Region, Strategy, Sector, FirmType, EmploymentType, DegreeLevel, CfaStatus]


@pytest.mark.parametrize("enum", [*LABEL_SETS, SeniorityBand])
def test_every_member_has_a_display_label(enum: type[Label]) -> None:
    assert all(m.label for m in enum)
    assert list(enum.labels()) == [m.value for m in enum]


@pytest.mark.parametrize("enum", [Strategy, Sector])
def test_prompt_labels_have_definitions_rendered_into_the_prompt(enum: type[Label]) -> None:
    for m in enum:
        assert m.definition, m
        assert f"- {m.value}: {m.definition}" in SYSTEM_PROMPT


def test_members_are_plain_strings_to_pydantic() -> None:
    assert Strategy.CREDIT == "credit"
    defs = ResumeExtract.model_json_schema()["$defs"]
    assert defs["Strategy"] == {
        "enum": [m.value for m in Strategy],
        "title": "Strategy",
        "type": "string",
    }


def test_buy_side_and_degree_rank() -> None:
    assert {f for f in FirmType if f.is_buy_side} == {
        FirmType.HEDGE_FUND,
        FirmType.ASSET_MANAGER,
        FirmType.PRIVATE_EQUITY,
    }
    assert DegreeLevel.PHD.rank > DegreeLevel.MBA.rank == DegreeLevel.MASTER.rank
