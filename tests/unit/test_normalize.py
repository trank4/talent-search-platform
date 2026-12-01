from resume_platform.conversion.normalize import fix_ligatures, normalize


def test_fixes_ti_ligature_replacement_char():
    # The "ti" ligature dropped to the Unicode replacement char (seen in a real PDF font).
    assert normalize("Quan�ta�ve Developer") == "Quantitative Developer"


def test_fixes_fi_fl_ligatures():
    assert fix_ligatures("oﬃce ﬂow ﬁle") == "office flow file"


def test_collapses_horizontal_whitespace():
    assert normalize("a   b\t  c") == "a b c"


def test_collapses_blank_lines_but_keeps_paragraphs():
    assert normalize("a\n\n\n\n\nb") == "a\n\nb"


def test_strips_trailing_space_and_outer_whitespace():
    assert normalize("  line one   \n  line two  \n") == "line one\n line two"
