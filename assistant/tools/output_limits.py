import json

MAX_OUTPUT_SIZE = 10_000


class ToolOutputError(Exception):
    pass


def validate_tool_output(result):
    try:
        serialized = json.dumps(
            result,
            ensure_ascii=False,
            allow_nan=False,
        )
    except TypeError, ValueError:
        raise ToolOutputError("Tool returned an unsupported output.")

    if len(serialized) > MAX_OUTPUT_SIZE:
        raise ToolOutputError("Tool output exceeds the permitted size.")

    return result
