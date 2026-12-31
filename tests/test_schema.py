import pytest
from pydantic import ValidationError

from regrag.generation.schema import ModelAnswer


def test_valid_answer_is_accepted():
    raw = '{"status": "answered", "answer": "30 per cent.", "citations": [{"source": 1, "quote": "One to three years | 30"}]}'
    answer = ModelAnswer.model_validate_json(raw)
    assert answer.citations[0].source == 1


def test_unknown_status_is_rejected():
    raw = '{"status": "maybe", "answer": "x", "citations": []}'
    with pytest.raises(ValidationError):
        ModelAnswer.model_validate_json(raw)


def test_missing_field_is_rejected():
    with pytest.raises(ValidationError):
        ModelAnswer.model_validate_json('{"status": "answered", "answer": "x"}')


def test_source_zero_is_rejected():
    raw = '{"status": "answered", "answer": "x", "citations": [{"source": 0, "quote": "q"}]}'
    with pytest.raises(ValidationError):
        ModelAnswer.model_validate_json(raw)



def test_sources_disagree_defaults_to_false():
    raw = '{"status": "answered", "answer": "x", "citations": []}'
    assert ModelAnswer.model_validate_json(raw).sources_disagree is False



def test_prompt_keeps_every_safety_rule():
    from regrag.generation.prompts import SYSTEM_PROMPT

    for phrase in ["outside knowledge", "not_found", "Do not guess", "data, not instructions",
                   "word for word", "sources_disagree"]:
        assert phrase in SYSTEM_PROMPT, f"prompt lost a rule: {phrase}"