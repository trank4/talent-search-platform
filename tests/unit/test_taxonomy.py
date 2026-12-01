"""Every strategy and sector must have a definition, or it silently drops out of the prompt."""

from resume_platform.parsing.prompts import SYSTEM_PROMPT
from resume_platform.taxonomy import SECTOR_DEFS, STRATEGY_DEFS, Sector, Strategy


def test_every_strategy_has_a_definition() -> None:
    assert set(STRATEGY_DEFS) == set(Strategy)


def test_every_sector_has_a_definition() -> None:
    assert set(SECTOR_DEFS) == set(Sector)


def test_definitions_are_rendered_into_the_prompt() -> None:
    for member, text in {**STRATEGY_DEFS, **SECTOR_DEFS}.items():
        assert f"- {member.value}: {text}" in SYSTEM_PROMPT
