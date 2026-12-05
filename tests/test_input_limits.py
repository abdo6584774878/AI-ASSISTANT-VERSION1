import pytest

from assistant.tools.input_limits import (
    validate_tool_input,
    ToolInputError,
)


def test_accepts_valid_input():
    arguments = {"expression": "2 + 5"}
    assert validate_tool_input(arguments) == arguments


def test_rejects_non_dictionary():
    with pytest.raises(ToolInputError):
        validate_tool_input("invalid")


def test_rejects_too_many_arguments():
    arguments = {f"arg{i}": i for i in range(11)}

    with pytest.raises(ToolInputError):
        validate_tool_input(arguments)


def test_rejects_oversized_string():
    arguments = {"query": "a" * 2001}

    with pytest.raises(ToolInputError):
        validate_tool_input(arguments)


def test_rejects_oversized_total_input():
    arguments = {
        "query": "a" * 1500,
        "other": "b" * 1500,
        "third": "c" * 1500,
        "fourth": "d" * 1500,
    }

    with pytest.raises(ToolInputError):
        validate_tool_input(arguments)


def test_rejects_excessive_nesting():
    arguments = {"value": [[[[[[1]]]]]]}

    with pytest.raises(ToolInputError):
        validate_tool_input(arguments)


def test_rejects_non_json_values():
    arguments = {"value": float("nan")}

    with pytest.raises(ToolInputError):
        validate_tool_input(arguments)
