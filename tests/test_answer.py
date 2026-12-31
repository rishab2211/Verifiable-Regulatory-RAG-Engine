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


def test_source_number_that_does_not_exist_is_dropped():
    a = answer_with('{"status": "answered", "answer": "x", '
                    '"citations": [{"source": 9, "quote": "One to three years | 30"}]}')
    assert a.status == "not_found"
    assert a.dropped == 1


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