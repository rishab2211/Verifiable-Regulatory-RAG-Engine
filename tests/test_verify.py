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



def test_quote_across_a_page_break_is_found_on_its_first_page():
    pages = {
        19: "hire purchase / leased asset which has been renegotiated or",
        20: "rescheduled as referred to in sub-paragraph 43(2) shall be a sub-standard asset.",
    }
    assert find_page("which has been renegotiated or rescheduled as referred to", pages) == 19


def test_pages_that_are_not_next_to_each_other_are_not_joined():
    pages = {3: "the start of a", 7: "sentence that never existed"}
    assert find_page("the start of a sentence that never existed", pages) is None