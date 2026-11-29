from assistant.tools import TOOLS
from assistant.tools.policy import PolicyContext, PolicyEngine, ToolPolicyError

policy_engine = PolicyEngine()


def execute_tool(name, arguments, context: PolicyContext):
    decision = policy_engine.check(name, arguments, context)

    if not decision.allowed:
        raise ToolPolicyError(decision.reason)

    tool = TOOLS.get(name)

    if tool is None:
        raise ToolPolicyError(f"Tool '{name}' is not registered.")

    return tool(**arguments)
