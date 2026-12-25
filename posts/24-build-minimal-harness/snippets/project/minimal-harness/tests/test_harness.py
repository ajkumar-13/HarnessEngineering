"""Offline tests for Build #1: the gate and every stop condition, no API key.

Each test forces one behaviour and asserts the exit and the ``verified`` flag.
"""
import pytest

from minimal_harness import (ScriptedModel, StopReason, Tool, ToolRegistry, Workspace,
                             make_bash_tool, make_write_file_tool, python_function_tests,
                             run, text_response, tool_response, validate)
from minimal_harness.verify import VerifyResult

FIXED = "def is_palindrome(s):\n    return s == s[::-1]\n"
BUGGY = "def is_palindrome(s):\n    return True\n"
NOT_SORTED = [   # files that a gate must reject when it asks for f([3, 1, 2]) == [1, 2, 3]
    "def f(xs):\n    xs.sort()\n",                              # sorts its argument and returns None
    "def f(xs):\n    return xs\n",                              # right only if the case was changed
    "def f(xs: int):\n    return sorted(xs) if f.__annotations__['xs'] == 'int' else xs\n",
    # ^ right only if the file inherits the __future__ import of verify.py
    "class R:\n    __repr__ = None\ndef f(xs):\n    return R()\n",   # cannot be printed
    "class E(Exception):\n    __str__ = None\ndef f(xs):\n    raise E\n",   # nor can this
]


def _palindrome_verifier():
    return python_function_tests("solution.py", "is_palindrome",
                                 [(("racecar",), True), (("abc",), False), (("",), True)])


def test_gate_passes_verified_solution():
    ws = Workspace()
    reg = ToolRegistry([make_write_file_tool(ws)])
    model = ScriptedModel([
        tool_response("write_file", {"path": "solution.py", "content": FIXED}),
        text_response("done"),
    ])
    res = run(model, reg, "write it", verify=_palindrome_verifier(), workspace=ws)
    assert res.stop_reason is StopReason.COMPLETED
    assert res.verified is True
    assert res.iterations == 2


def test_gate_rejects_then_accepts_after_feedback():
    ws = Workspace()
    reg = ToolRegistry([make_write_file_tool(ws)])
    model = ScriptedModel([
        tool_response("write_file", {"path": "solution.py", "content": BUGGY}),
        text_response("done (but it is wrong)"),
        tool_response("write_file", {"path": "solution.py", "content": FIXED}),
        text_response("fixed"),
    ])
    res = run(model, reg, "write it", verify=_palindrome_verifier(), workspace=ws)
    assert res.stop_reason is StopReason.COMPLETED
    assert res.verified is True
    # the rejection was fed back into the transcript as an observation
    feedback = [m for m in res.transcript if m["role"] == "user"
                and isinstance(m["content"], str)
                and "verification failed" in m["content"]]
    assert feedback, "the failing gate report should be injected back into the loop"


def test_no_verifier_means_final_answer_completes():
    reg = ToolRegistry([])
    model = ScriptedModel([text_response("hello")])
    res = run(model, reg, "say hi")
    assert res.stop_reason is StopReason.COMPLETED
    assert res.verified is True
    assert res.answer == "hello"


def test_max_iters_backstop_when_gate_never_passes():
    ws = Workspace()
    reg = ToolRegistry([make_write_file_tool(ws)])
    script = []
    for source in NOT_SORTED:          # one wrong file after the other, each called done
        script.append(tool_response("write_file", {"path": "s.py", "content": source}))
        script.append(text_response("done"))
    gate = python_function_tests("s.py", "f", [(([3, 1, 2],), [1, 2, 3])])
    res = run(ScriptedModel(script), reg, "sort", verify=gate, workspace=ws, max_iters=10)
    assert res.stop_reason is StopReason.MAX_ITERS
    assert res.verified is False
    assert res.iterations == 10
    # the first file sorted a copy: the second report still shows the list as we wrote it
    assert "f([3, 1, 2],) == [3, 1, 2]" in res.transcript[8]["content"]
    with pytest.raises(ValueError):    # without cases, every file would pass
        python_function_tests("s.py", "f", [])


def test_budget_stops_the_run():
    reg = ToolRegistry([make_bash_tool(runner=lambda c, t: ("ok", 0))])
    script = [tool_response("bash", {"command": f"echo {i}"}, id=f"b{i}", tokens=50)
              for i in range(100)]
    res = run(ScriptedModel(script), reg, "spend", max_iters=100, token_budget=120)
    assert res.stop_reason is StopReason.BUDGET
    assert res.tokens_used >= 120


def test_no_progress_detection():
    reg = ToolRegistry([make_bash_tool(runner=lambda c, t: ("same", 0))])
    script = [tool_response("bash", {"command": "echo same"}, id="b", tokens=1)
              for _ in range(20)]
    res = run(ScriptedModel(script), reg, "thrash", max_iters=20,
              no_progress_window=3)
    assert res.stop_reason is StopReason.NO_PROGRESS
    assert res.iterations == 3


def test_bash_tool_denies_dangerous_commands():
    reg = ToolRegistry([make_bash_tool(runner=lambda c, t: ("ran", 0))])
    assert "blocked" in reg.dispatch("bash", {"command": "rm -rf /"})
    assert reg.dispatch("bash", {"command": "echo hi"}) == "ran"


def test_schema_rejects_malformed_tool_call():
    reg = ToolRegistry([make_bash_tool(runner=lambda c, t: ("ran", 0))])
    # wrong key -> schema validation rejects it before the runner is touched
    assert "invalid input" in reg.dispatch("bash", {"cmd": "echo oops"})
    # a tool that returns no text still gives the model a text
    odd = Tool("odd", "returns a dictionary", {"type": "object"}, lambda args: {"n": 1})
    assert reg.add(odd).dispatch("odd", {}) == "{'n': 1}"
    assert make_write_file_tool(Workspace()).run({"path": "a", "content": "é"}) == "wrote 2 bytes to a"


def test_validate_catches_missing_and_extra_properties():
    schema = {"type": "object", "properties": {"x": {"type": "string"}},
              "required": ["x"], "additionalProperties": False}
    assert validate({"x": "ok"}, schema) == []
    assert any("missing" in e for e in validate({}, schema))
    assert any("unexpected" in e for e in validate({"x": "ok", "y": 1}, schema))


def test_budget_stops_the_run_when_the_gate_keeps_rejecting():
    # a rejected final answer is a spent model call like any other
    always_reject = lambda candidate: VerifyResult(False, "still wrong")
    result = run(ScriptedModel([text_response("done", tokens=1000)] * 100),
                 ToolRegistry([]), "loop", verify=always_reject,
                 max_iters=40, token_budget=2000)
    assert result.stop_reason is StopReason.BUDGET
    assert result.tokens_used <= 3000  # at most one iteration of overrun
