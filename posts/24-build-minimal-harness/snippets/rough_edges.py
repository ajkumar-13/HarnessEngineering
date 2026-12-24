"""Where Build #1 is rougher than it looks: ten awkward runs of an unchanged harness.

Everything is scripted. No model is called and no command is executed.

What to look for in the output:
  - which repetitions exit (4), no progress, does not notice, and what the line `recent.clear()` is worth;
  - the three lines that end in "no Result": there the harness does not stop, it falls over;
  - how much of a long output goes into the next request.
"""
import inspect
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "24-build-minimal-harness" / "snippets" / "project" / "minimal-harness" / "src"))
from minimal_harness import (ScriptedModel, ToolRegistry, VerifyResult, Workspace,  # noqa: E402
                             harness, make_bash_tool, make_write_file_tool, python_function_tests, run,
                             text_response, tool_response)

quiet = ToolRegistry([make_bash_tool(runner=lambda command, timeout: ("", 0))])


def bash(command):
    return tool_response("bash", {"command": command})


def ending(call):
    """How a run ends: with a Result, or with an exception that leaves run() and takes the transcript along."""
    try:
        r = call()
        return f"{r.stop_reason.value} at iteration {r.iterations}"
    except BaseException as exc:          # BaseException, because sys.exit() raises SystemExit
        return f"{type(exc).__name__}, no Result"


def rejecting(times):
    """A gate that gives the same report `times` times and then passes."""
    verdicts = iter([VerifyResult(False, "1 test failed")] * times)
    return lambda candidate: next(verdicts, VerifyResult(True))


def run_without_clear():
    """run() with its one line `recent.clear()` taken out, to see what the line is for."""
    source = inspect.getsource(harness.run)
    assert source.count("recent.clear()") == 1
    scope = dict(vars(harness))
    exec(source.replace("recent.clear()", "pass"), scope)
    return scope["run"]


def main():
    out = {}

    def show(label, value):
        out[label] = value
        print(f"{label:47} {value}")

    # Three rounds: the agent runs the tests and says "done"; the gate rejects it twice and then passes it.
    honest = [bash("pytest -q"), text_response("done")] * 3
    # The same, but each round begins with a different edit.
    edits = [r for i in range(3) for r in (bash(f"edit {i}"), bash("pytest -q"), text_response("done"))]
    plain = run_without_clear()
    show("tests, done, three times", ending(
        lambda: run(ScriptedModel(honest), quiet, "t", verify=rejecting(2), max_iters=30)))
    show("the same without recent.clear()", ending(
        lambda: plain(ScriptedModel(honest), quiet, "t", verify=rejecting(2), max_iters=30)))
    show("a new edit each time, without recent.clear()", ending(
        lambda: plain(ScriptedModel(edits), quiet, "t", verify=rejecting(2), max_iters=30)))

    # Two agents that get nowhere, with a cap of 30 turns.
    show("tests, done, for ever, always rejected", ending(
        lambda: run(ScriptedModel(honest * 20), quiet, "t", verify=rejecting(99), max_iters=30)))
    show("two commands in turn, for ever", ending(
        lambda: run(ScriptedModel([bash("port 8080"), bash("port 8081")] * 20), quiet, "t", max_iters=30)))

    # The caller forgets to hand run() the workspace that the tools write to.
    ws = Workspace()
    tools = ToolRegistry([make_write_file_tool(ws)])
    gate = python_function_tests("solution.py", "f", [((1,), 1)])
    script = [tool_response("write_file", {"path": "solution.py", "content": "def f(x):\n    return x\n"}),
              text_response("done")]
    lost = run(ScriptedModel(script), tools, "t", verify=gate, max_iters=2)
    show("run() without workspace=ws", f"{lost.transcript[-1]['content']}")

    # Faults on the way: in the model call, in the gate, in the code that the gate executes.
    class Down:
        def respond(self, system, messages, tools):
            raise ConnectionError("the provider is down")

    def broken_gate(candidate):
        raise RuntimeError("the test database is down")

    ws.files["solution.py"] = "import sys\nsys.exit(0)\n"
    show("the model call fails", ending(lambda: run(Down(), quiet, "t")))
    show("the gate fails", ending(lambda: run(ScriptedModel([text_response("done")]), quiet, "t", verify=broken_gate)))
    show("the checked file calls sys.exit(0)", ending(
        lambda: run(ScriptedModel([text_response("done")]), quiet, "t", verify=gate, workspace=ws)))

    # A command with a long output: nothing shortens it.
    loud = ToolRegistry([make_bash_tool(runner=lambda command, timeout: ("x" * 1_000_000, 0))])
    r = run(ScriptedModel([bash("cat log"), text_response("done")]), loud, "t")
    show("characters of one output in the next request", f"{len(r.transcript[2]['content'][0]['content']):,}")
    return out


if __name__ == "__main__":
    main()
