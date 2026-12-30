from regrag.db import get_conn
from regrag.retrieval.keyword import search_keyword


def test_full_sentence_question_still_matches():
    # Requiring every word would match nothing for a question like this.
    with get_conn() as conn:
        hits = search_keyword(conn, "What does paragraph 36D require for borrowers?", k=5)
    assert len(hits) == 5


def test_exact_paragraph_number_is_found():
    with get_conn() as conn:
        hits = search_keyword(conn, "What does paragraph 36D require?", k=5)
    assert ("irac", 15) in [(h.document_id, h.page_start) for h in hits]


def test_question_of_only_stop_words_returns_nothing():
    with get_conn() as conn:
        assert search_keyword(conn, "what is the", k=5) == []


def test_rare_word_counts_more_than_common_words():
    # "paragraph" and "require" are in many chunks; "36d" is in two. The two 36D chunks must win.
    with get_conn() as conn:
        hits = search_keyword(conn, "What does paragraph 36D require?", k=2)
    assert [(h.document_id, h.page_start) for h in hits] == [("irac", 15), ("irac", 15)]
