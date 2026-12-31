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