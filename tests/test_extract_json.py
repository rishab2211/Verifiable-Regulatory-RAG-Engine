import pytest

from regrag.judge import extract_json


def test_plain_json():
    assert extract_json('{"faithful": true}') == {"faithful": True}


def test_thoughts_before_the_json_are_skipped():
    reply = '<thought>Let me check {this} carefully...</thought>\n{"faithful": false}'
    assert extract_json(reply) == {"faithful": False}


def test_code_fence_and_extra_words_are_skipped():
    reply = 'Here is my verdict:\n```json\n{"faithful": true, "reason": "ok"}\n```'
    assert extract_json(reply) == {"faithful": True, "reason": "ok"}


def test_no_json_raises_an_error():
    with pytest.raises(ValueError):
        extract_json("I cannot decide.")