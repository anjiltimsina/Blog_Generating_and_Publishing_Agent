import pytest

from app.llm.factory import _extract_json


def test_extract_json_strips_prose_and_fences():
    reply = 'Sure!\n```json\n{"query": "solar nepal"}\n```'
    assert _extract_json(reply) == '{"query": "solar nepal"}'


def test_extract_json_raises_when_there_is_no_json():
    with pytest.raises(ValueError):
        _extract_json("I cannot do that.")