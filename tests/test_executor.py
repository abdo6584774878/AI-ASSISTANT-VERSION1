import pytest

from assistant.tools.executor import execute_tool
from assistant.tools.policy import PolicyContext, ToolPolicyError
from unittest.mock import patch
from assistant.tools import executor

def test_executor_blocks_unknown_tool():
    with pytest.raises(ToolPolicyError):
        execute_tool("unknown_tool", {}, PolicyContext())


def test_executor_blocks_invalid_arguments():
    with pytest.raises(ToolPolicyError):
        execute_tool(
            "datetime",
            {"unexpected": "value"},
            PolicyContext(),
        )


def test_executor_requires_policy_context():
    with pytest.raises(ToolPolicyError):
        execute_tool("datetime", {}, None)


def test_denied_call_never_executes_tool():
    with patch.dict(
        executor.TOOLS,
        {"datetime": lambda: pytest.fail("Tool was executed!")},
    ):
        with pytest.raises(ToolPolicyError):
            executor.execute_tool(
                "datetime",
                {"unexpected": "argument"},
                PolicyContext(),
            )


from unittest.mock import patch

import pytest

from assistant.tools import executor
from assistant.tools.policy import PolicyContext


def test_failed_execution_still_consumes_quota(monkeypatch):
    context = PolicyContext()

    def failing_worker(name, arguments, timeout):
        raise RuntimeError("failure")

    monkeypatch.setattr(
        executor,
        "run_tool_isolated",
        failing_worker,
    )

    with pytest.raises(RuntimeError, match="failure"):
        executor.execute_tool("datetime", {}, context)

    assert context.call_counts["datetime"] == 1
