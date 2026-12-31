from regrag.db import get_conn
from regrag.generation.answer import answer_question, should_refuse
from regrag.retrieval.vector import Hit


def hit(score: float) -> Hit:
    return Hit(1, "irac", 1, 1, "", "", score)


def test_no_hits_means_refuse():
    assert should_refuse([], threshold=-6.0) is True


def test_top_score_below_threshold_means_refuse():
    assert should_refuse([hit(-7.6)], threshold=-6.0) is True


def test_top_score_at_or_above_threshold_means_answer():
    assert should_refuse([hit(-6.0)], threshold=-6.0) is False
    assert should_refuse([hit(3.9)], threshold=-6.0) is False


def test_refused_question_never_calls_the_model():
    calls = []

    def spy(messages):
        calls.append(1)
        return '{"status": "not_found", "answer": "", "citations": []}'

    with get_conn() as conn:
        a = answer_question(conn, "What is the current RBI repo rate?", ask_model=spy)
    assert a.status == "not_found"
    assert calls == []  # refused before the model: no request used