import pytest

from assistant.tools.output_limits import (
    ToolOutputError,
    validate_tool_output,
)


def test_accepts_valid_output():
    result = {"answer": 42}

    assert validate_tool_output(result) == result


def test_accepts_list_output():
    result = [{"title": "Python"}]

    assert validate_tool_output(result) == result


def test_rejects_oversized_output():
    result = "A" * 10_001

    with pytest.raises(ToolOutputError):
        validate_tool_output(result)


def test_rejects_unsupported_objects():
    with pytest.raises(ToolOutputError):
        validate_tool_output(object())


def test_rejects_non_finite_numbers():
    with pytest.raises(ToolOutputError):
        validate_tool_output(float("nan"))
