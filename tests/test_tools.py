import pytest

from assistant.tools import TOOLS
from assistant.tools.executor import execute_tool
from assistant.tools.policy import PolicyContext, ToolPolicyError
from assistant.tools import executor

def test_tools_registry_contains_calculator():
    assert "calculator" in TOOLS


def test_tools_registry_contains_datetime():
    assert "datetime" in TOOLS


def test_execute_calculator():
    result = execute_tool(
        "calculator",
        {"expression": "2 + 5"},
        PolicyContext(),
    )

    assert result == 7


def test_execute_datetime():
    result = execute_tool(
        "datetime",
        {},
        PolicyContext(),
    )

    assert isinstance(result, str)


def test_execute_unknown_tool():
    with pytest.raises(ToolPolicyError):
        execute_tool(
            "unknown_tool",
            {},
            PolicyContext(),
        )


def test_execute_tool_passes_arguments(monkeypatch):
    captured = {}

    def fake_worker(name, arguments, timeout):
        captured["name"] = name
        captured["arguments"] = arguments
        captured["timeout"] = timeout
        return 42

    monkeypatch.setattr(
        executor,
        "run_tool_isolated",
        fake_worker,
    )

    result = execute_tool(
        "calculator",
        {"expression": "6 * 7"},
        PolicyContext(),
    )

    assert captured["name"] == "calculator"
    assert captured["arguments"] == {"expression": "6 * 7"}
    assert captured["timeout"] == executor.TOOL_TIMEOUT
    assert result == 42


def test_denied_tool_is_never_executed(monkeypatch):
    calls = []

    def forbidden_tool():
        calls.append("executed")

    monkeypatch.setitem(TOOLS, "forbidden_tool", forbidden_tool)

    with pytest.raises(ToolPolicyError):
        execute_tool(
            "forbidden_tool",
            {},
            PolicyContext(),
        )

    assert calls == []
