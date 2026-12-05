import multiprocessing
from multiprocessing.connection import Connection


def _run_tool(name, arguments, sender: Connection):
    try:
        from assistant.tools import TOOLS

        tool = TOOLS.get(name)

        if tool is None:
            raise ValueError(f"Tool '{name}' is not registered.")

        result = tool(**arguments)
        sender.send(("success", result))

    except Exception as exc:
        try:
            sender.send(("error", f"{type(exc).__name__}: {exc}"))
        except Exception:
            pass

    finally:
        sender.close()


def run_tool_isolated(name, arguments, timeout=15):
    context = multiprocessing.get_context("spawn")
    receiver, sender = context.Pipe(duplex=False)

    process = context.Process(
        target=_run_tool,
        args=(name, arguments, sender),
    )

    try:
        process.start()
        sender.close()

        if not receiver.poll(timeout):
            process.terminate()
            process.join()
            raise TimeoutError(
                f"Tool '{name}' exceeded the {timeout}-second execution limit."
            )

        try:
            status, result = receiver.recv()
        except EOFError:
            process.join()
            raise RuntimeError("Tool worker exited without returning a result.")

        process.join()

        if status == "error":
            raise RuntimeError(result)

        return result

    finally:
        receiver.close()

        if process.is_alive():
            process.terminate()
            process.join()
