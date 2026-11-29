import ast
import math

MAX_NODES = 64
MAX_DEPTH = 20
MAX_ABS_RESULT = 1e12
MAX_EXPONENT = 100


def calculate(expression):
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("Invalid expression")

    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError, ValueError:
        raise ValueError("Invalid mathematical expression")

    if len(list(ast.walk(tree))) > MAX_NODES:
        raise ValueError("Expression is too complex")

    return evaluate(tree.body)


def evaluate(node, depth=0):
    if depth > MAX_DEPTH:
        raise ValueError("Expression is too deeply nested")

    if isinstance(node, ast.Constant):
        value = node.value

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Invalid numeric value")

        return validate_result(value)

    if isinstance(node, ast.UnaryOp):
        operand = evaluate(node.operand, depth + 1)

        if isinstance(node.op, ast.USub):
            return validate_result(-operand)

        if isinstance(node.op, ast.UAdd):
            return validate_result(operand)

        raise ValueError("Unsupported operator")

    if isinstance(node, ast.BinOp):
        left = evaluate(node.left, depth + 1)
        right = evaluate(node.right, depth + 1)

        if isinstance(node.op, ast.Add):
            result = left + right

        elif isinstance(node.op, ast.Sub):
            result = left - right

        elif isinstance(node.op, ast.Mult):
            result = left * right

        elif isinstance(node.op, ast.Div):
            result = left / right

        elif isinstance(node.op, ast.Pow):
            if abs(right) > MAX_EXPONENT:
                raise ValueError("Exponent exceeds permitted limit")

            result = left**right

        elif isinstance(node.op, ast.Mod):
            result = left % right

        elif isinstance(node.op, ast.FloorDiv):
            result = left // right

        else:
            raise ValueError("Unsupported operator")

        return validate_result(result)

    raise ValueError("Unsupported expression")


def validate_result(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Invalid numeric result")

    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("Result is not finite")

    if abs(value) > MAX_ABS_RESULT:
        raise ValueError("Result exceeds permitted limit")

    return value
