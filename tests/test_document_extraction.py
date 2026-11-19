from scripts.document_extraction import quote_found

PAGES = [
    "5.1 General rule\nNo saleable re-\nturns. The only returns accepted are non-saleable",
    "Page two",
]


def test_quote_found_ignores_line_breaks_and_punctuation():
    assert quote_found("No saleable returns. The only returns accepted", PAGES, 1)


def test_quote_on_wrong_page_or_invented_is_rejected():
    assert not quote_found("No saleable returns", PAGES, 2)
    assert not quote_found("Saleable returns are accepted", PAGES, 1)
    assert not quote_found("No saleable returns", PAGES, 9)
    assert not quote_found("", PAGES, 1)
