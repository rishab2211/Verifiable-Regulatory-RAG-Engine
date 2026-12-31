from regrag.db import get_conn
from regrag.generation.answer import answer_question

QUESTION = "What provision is needed for a loan that has been doubtful for two years?"


def fake_model(reply: str):
    """Make a pretend model that always gives this reply."""
    def ask(messages):
        return reply
    return ask


def answer_with(reply: str):
    with get_conn() as conn:
        return answer_question(conn, QUESTION, ask_model=fake_model(reply))


def test_real_quote_gets_its_page():
    a = answer_with('{"status": "answered", "answer": "30 per cent.", '
                    '"citations": [{"source": 1, "quote": "One to three years | 30"}]}')
    assert a.status == "answered"
    assert (a.citations[0].document_id, a.citations[0].page) == ("irac", 12)
    assert "Income Recognition" in a.citations[0].title


def test_invented_quote_is_dropped_and_answer_refused():
    a = answer_with('{"status": "answered", "answer": "40 per cent.", '
                    '"citations": [{"source": 1, "quote": "One to three years | 40"}]}')
    assert a.status == "not_found"
    assert a.dropped == 1


def test_real_quote_with_wrong_source_number_is_still_found():
    # The model mislabelled the source (there is no source 9), but the quote is real.
    a = answer_with('{"status": "answered", "answer": "30 per cent.", '
                    '"citations": [{"source": 9, "quote": "One to three years | 30"}]}')
    assert a.status == "answered"
    assert (a.citations[0].document_id, a.citations[0].page) == ("irac", 12)


def test_quote_from_a_page_we_did_not_retrieve_is_rejected():
    # This sentence is real (credit-facilities page 47), but none of the 5 chunks
    # retrieved for the doubtful-asset question contain it.
    a = answer_with('{"status": "answered", "answer": "x", "citations": [{"source": 1, '
                    '"quote": "There shall be a ceiling of ₹1 crore per borrower for financing '
                    'subscription to Initial Public Offer (IPO)."}]}')
    assert a.status == "not_found"


def test_model_saying_not_found_is_respected():
    a = answer_with('{"status": "not_found", "answer": "", "citations": []}')
    assert a.status == "not_found"


def test_broken_json_is_retried_once_then_refused():
    calls = []

    def broken(messages):
        calls.append(1)
        return "Sure! Here is your answer: 30%"

    with get_conn() as conn:
        a = answer_question(conn, QUESTION, ask_model=broken)
    assert a.status == "not_found"
    assert len(calls) == 2  # first try + one retry


def test_one_bad_quote_refuses_the_whole_answer():
    a = answer_with('{"status": "answered", "answer": "30 per cent of the secured portion.", '
                    '"citations": ['
                    '{"source": 1, "quote": "One to three years | 30"}, '
                    '{"source": 1, "quote": "This sentence is not in the document at all"}]}')
    assert a.status == "not_found"
    assert a.citations == []
    assert a.dropped_quotes == ["This sentence is not in the document at all"]



def test_disagreement_flag_reaches_the_user():
    a = answer_with('{"status": "answered", "answer": "Sources disagree.", "sources_disagree": true, '
                    '"citations": [{"source": 1, "quote": "One to three years | 30"}]}')
    assert a.status == "answered"
    assert a.sources_disagree is True