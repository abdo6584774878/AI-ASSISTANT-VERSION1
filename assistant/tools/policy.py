import ast
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from platform import node
from uuid import uuid4


class ToolPolicyError(ValueError):
    """Raised when a tool call violates the execution policy."""


@dataclass
class PolicyContext:
    """Tracks tool usage for one assistant task."""

    task_id: str = field(default_factory=lambda: str(uuid4()))
    call_counts: dict = field(default_factory=dict)


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason: str


class PolicyEngine:

    def __init__(self, policy_path=None):
        if policy_path is None:
            policy_path = Path(__file__).with_name("policy.json")

        with open(policy_path, "r", encoding="utf-8") as file:
            self.policy = json.load(file)

        if not isinstance(self.policy.get("tools"), dict):
            raise ValueError("Invalid policy: 'tools' must be an object.")
        self._validate_policy()
    def check(self, name, arguments, context):
        if not isinstance(context, PolicyContext):
            return PolicyDecision(False, "Invalid policy context.")

        tools = self.policy["tools"]
        tool_policy = tools.get(name)

        if tool_policy is None:
            return PolicyDecision(False, f"Tool '{name}' is not permitted.")

        if tool_policy.get("allowed") is not True:
            return PolicyDecision(False, f"Tool '{name}' is disabled.")

        if not isinstance(arguments, dict):
            return PolicyDecision(False, "Tool arguments must be an object.")

        argument_policy = tool_policy.get("arguments", {})

        # Deny unexpected arguments.
        unexpected = set(arguments) - set(argument_policy)

        if unexpected:
            return PolicyDecision(
                False, f"Unexpected argument(s): {', '.join(sorted(unexpected))}."
            )

        # Check required arguments and their values.
        for argument_name, rules in argument_policy.items():

            if argument_name not in arguments:
                if rules.get("required", False):
                    return PolicyDecision(
                        False, f"Missing required argument: '{argument_name}'."
                    )
                continue

            value = arguments[argument_name]
            argument_type = rules.get("type")

            if argument_type == "math_expression":
                reason = self._validate_math_expression(value, rules)

            elif argument_type == "bounded_string":
                reason = self._validate_bounded_string(value, rules)

            else:
                reason = f"Unsupported policy argument type: {argument_type}."

            if reason:
                return PolicyDecision(False, reason)

        # Enforce the per-task call limit.
        max_calls = tool_policy.get("max_calls")

        if not isinstance(max_calls, int) is not int or max_calls < 1:
            return PolicyDecision(False, "Invalid tool call limit in policy.")

        current_calls = context.call_counts.get(name, 0)

        if current_calls >= max_calls:
            return PolicyDecision(False, f"Call limit reached for tool '{name}'.")

        # Approved attempts consume a call, even if execution later fails.
        context.call_counts[name] = current_calls + 1

        return PolicyDecision(True, "Allowed.")

    @staticmethod
    def _validate_bounded_string(value, rules):
        if not isinstance(value, str):
            return "Argument must be a string."

        min_length = rules.get("min_length", 0)
        max_length = rules.get("max_length")

        if len(value.strip()) < min_length:
            return "Argument is too short."

        if max_length is not None and len(value) > max_length:
            return f"Argument exceeds the maximum length of {max_length}."

        if any(ord(char) < 32 and char not in "\t\n\r" for char in value):
            return "Argument contains invalid control characters."

        return None

    @staticmethod
    def _validate_math_expression(value, rules):
        if not isinstance(value, str):
            return "Calculator expression must be a string."

        if not value.strip():
            return "Calculator expression cannot be empty."

        if len(value) > rules["max_length"]:
            return "Calculator expression is too long."
        

        try:
            tree = ast.parse(value, mode="eval")
        except (SyntaxError, ValueError):
            return "Invalid mathematical expression."

        allowed_nodes = (
            ast.Expression,
            ast.Constant,
            ast.BinOp,
            ast.UnaryOp,
            ast.Add,
            ast.Sub,
            ast.Mult,
            ast.Div,
            ast.Pow,
            ast.Mod,
            ast.FloorDiv,
            ast.UAdd,
            ast.USub,
        )

        nodes = list(ast.walk(tree))

        if len(nodes) > 64:
            return "Expression is too complex."

        for node in nodes:
            if not isinstance(node, allowed_nodes):
                return "Expression contains a forbidden operation."

            if isinstance(node, ast.Constant):
                if isinstance(node.value, bool):
                    return "Boolean values are not permitted."
            

                if not isinstance(node.value, (int, float)):
                    return "Only numeric values are permitted."
                if isinstance(node.value, float) and not math.isfinite(node.value):
                    return "Numeric value must be finite."
                if abs(node.value) > 1e12:
                    return "Numeric value exceeds the permitted limit."
                

            # Prevent enormous or nested exponent calculations.
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
                if not isinstance(node.right, ast.Constant):
                    return "Exponent must be a numeric constant."

                exponent = node.right.value

                if isinstance(exponent, bool) or not isinstance(exponent, (int, float)):
                    return "Invalid exponent."

                if abs(exponent) > 100:
                    return "Exponent exceeds the permitted limit."

        return None

    def _validate_policy(self):
        if not isinstance(self.policy, dict):
            raise ValueError("Policy must be a JSON object.")

        if type(self.policy.get("version")) is not int:
            raise ValueError("Invalid policy version.")

        if self.policy["version"] != 1:
            raise ValueError("Unsupported policy version.")

        tools = self.policy.get("tools")

        if not isinstance(tools, dict):
            raise ValueError("Policy tools must be an object.")

        supported_types = {"math_expression", "bounded_string"}

        for tool_name, tool_config in tools.items():
            if not isinstance(tool_config, dict):
                raise ValueError(f"Invalid configuration for tool '{tool_name}'.")

            if type(tool_config.get("allowed")) is not bool:
                raise ValueError(f"Invalid allowed setting for '{tool_name}'.")

            max_calls = tool_config.get("max_calls")

            if type(max_calls) is not int or max_calls < 1:
                raise ValueError(f"Invalid call limit for '{tool_name}'.")

            arguments = tool_config.get("arguments")

            if not isinstance(arguments, dict):
                raise ValueError(f"Invalid arguments configuration for '{tool_name}'.")

            for argument_name, rules in arguments.items():
                if not isinstance(rules, dict):
                    raise ValueError(f"Invalid rules for '{argument_name}'.")

                if rules.get("type") not in supported_types:
                    raise ValueError(f"Unsupported argument type for '{argument_name}'.")

                if type(rules.get("required", False)) is not bool:
                    raise ValueError(f"Invalid required setting for '{argument_name}'.")

                for limit in ("min_length", "max_length"):
                    if limit in rules:
                        value = rules[limit]
                        if type(value) is not int or value < 0:
                            raise ValueError(f"Invalid {limit} for '{argument_name}'.")

                if (
                    "min_length" in rules
                    and "max_length" in rules
                    and rules["min_length"] > rules["max_length"]
                ):
                    raise ValueError(f"Invalid length range for '{argument_name}'.")

                if rules["type"] == "math_expression":
                    if type(rules.get("max_length")) is not int:
                        raise ValueError(f"Missing max_length for '{argument_name}'.")
