from regrag.generation.verify import find_page, normalise

PAGES = {
    12: "| Period for which the asset has been considered as doubtful | Provision (in per cent) |\n| One to three years   |   30 |",
    13: "Where hire charges or lease rentals are overdue up to 12 months: Nil.",
}


def test_case_and_spacing_differences_still_match():
    assert find_page("one to three years 30", PAGES) == 12


def test_table_bars_and_line_breaks_are_ignored():
    assert find_page("Provision (in per cent) One to three years | 30", PAGES) == 12


def test_changed_number_is_rejected():
    assert find_page("One to three years | 40", PAGES) is None


def test_too_short_quote_is_rejected():
    assert find_page("", PAGES) is None
    assert find_page("30", PAGES) is None


def test_finds_the_right_page_in_a_range():
    assert find_page("overdue up to 12 months", PAGES) == 13


def test_normalise():
    assert normalise("  A |  B\n---|C  ") == "a b c"