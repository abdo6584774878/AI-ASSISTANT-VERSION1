from assistant.tools import TOOLS
from assistant.tools.policy import (
    PolicyContext,
    PolicyEngine,
    ToolPolicyError,
)
from assistant.tools.input_limits import (
    validate_tool_input,
    ToolInputError,
)
from assistant.tools.output_limits import validate_tool_output, ToolOutputError
from assistant.tools.worker import run_tool_isolated

policy_engine = PolicyEngine()

TOOL_TIMEOUT = 15


def execute_tool(name, arguments, context: PolicyContext):
    decision = policy_engine.check(name, arguments, context)

    if not decision.allowed:
        raise ToolPolicyError(decision.reason)

    if name not in TOOLS:
        raise ToolPolicyError(f"Tool '{name}' is not registered.")
    
    validate_tool_input(arguments)
    
    try:
        result = run_tool_isolated(
            name,
            arguments,
            timeout=TOOL_TIMEOUT,
        )

        return validate_tool_output(result)

    except TimeoutError:
        raise

    except (RuntimeError, ToolOutputError):
        raise
