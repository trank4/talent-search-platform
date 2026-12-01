from resume_platform.conversion.normalize import normalize
from resume_platform.postprocess.grounding import grounding_score, is_grounded

_SOURCE = "| Organization | Axis Mutual Fund (US$1.2 billion+) | Duration | 2 months |"


def test_exact_quote_with_table_pipes_is_grounded():
    assert is_grounded("Axis Mutual Fund", _SOURCE)


def test_missing_quote_is_not_grounded():
    assert not is_grounded("Goldman Sachs", _SOURCE)


def test_empty_evidence_scores_zero():
    assert grounding_score("", _SOURCE) == 0.0
    assert not is_grounded("", _SOURCE)


def test_ligature_normalization_rescues_a_false_alarm():
    # Before normalization the broken glyphs drag the score below threshold; after, it is exact.
    raw = "Senior Quan�ta�ve Developer at a fund"
    evidence = "Quantitative Developer"
    assert grounding_score(evidence, raw) < 90
    assert grounding_score(evidence, normalize(raw)) == 100
    assert is_grounded(evidence, normalize(raw))
