import json

MAX_INPUT_SIZE = 5_000
MAX_STRING_LENGTH = 2_000
MAX_ARGUMENTS = 10
MAX_NESTING_DEPTH = 5


class ToolInputError(Exception):
    pass


def validate_tool_input(arguments):
    if not isinstance(arguments, dict):
        raise ToolInputError("Tool arguments must be a dictionary.")

    if len(arguments) > MAX_ARGUMENTS:
        raise ToolInputError("Too many tool arguments.")

    def check_depth(value, depth=0):
        if depth > MAX_NESTING_DEPTH:
            raise ToolInputError("Input nesting is too deep.")

        if isinstance(value, str):
            if len(value) > MAX_STRING_LENGTH:
                raise ToolInputError("String argument is too long.")

        elif isinstance(value, dict):
            for key, item in value.items():
                check_depth(key, depth + 1)
                check_depth(item, depth + 1)

        elif isinstance(value, (list, tuple)):
            for item in value:
                check_depth(item, depth + 1)

    check_depth(arguments)

    try:
        serialized = json.dumps(
            arguments,
            ensure_ascii=False,
            allow_nan=False,
        )
    except TypeError, ValueError, RecursionError:
        raise ToolInputError("Tool arguments are not JSON-compatible.")

    if len(serialized) > MAX_INPUT_SIZE:
        raise ToolInputError("Tool input exceeds the permitted size.")

    return arguments
