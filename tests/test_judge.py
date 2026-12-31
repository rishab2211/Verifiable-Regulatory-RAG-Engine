from regrag.judge import Verdict, judge


def test_verdict_is_read_from_a_messy_reply():
    def fake(messages, model=None, timeout=None):
        return ('<thought>The quote says shall.</thought>'
                '{"faithful": false, "faithful_reason": "shall became may", '
                '"relevant": true, "relevant_reason": "answers the question"}')

    v = judge("Q?", "It may be adopted.", ["It shall be adopted."], ask_model=fake)
    assert v == Verdict(faithful=False, faithful_reason="shall became may",
                        relevant=True, relevant_reason="answers the question")


def test_judge_sees_question_answer_and_every_quote():
    seen = []

    def spy(messages, model=None, timeout=None):
        seen.append(messages[0]["content"])
        return '{"faithful": true, "faithful_reason": "", "relevant": true, "relevant_reason": ""}'

    judge("What is the rate?", "30 per cent.", ["quote one", "quote two"], ask_model=spy)
    for part in ["What is the rate?", "30 per cent.", "quote one", "quote two"]:
        assert part in seen[0]


