import pytest

from assistant.tools.worker import run_tool_isolated


def test_worker_returns_calculator_result():
    result = run_tool_isolated(
        "calculator",
        {"expression": "25 * 4"},
    )

    assert result == 100


def test_worker_terminates_after_timeout():
    with pytest.raises(TimeoutError):
        run_tool_isolated(
            "calculator",
            {"expression": "25 * 4"},
            timeout=0.001,
        )


def test_worker_reports_unknown_tool():
    with pytest.raises(RuntimeError, match="not registered"):
        run_tool_isolated(
            "unknown_tool",
            {},
        )
