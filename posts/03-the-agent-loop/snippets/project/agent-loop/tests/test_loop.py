"""Offline tests for the agent loop: every stop condition, and no API key needed.

The safety surface here is the set of exits: a test for each of the four forces that
stop condition and asserts the loop takes it. The others cover the tools, the
settings and the adapter for a real model, which gets a fake client.
"""
import os
import subprocess
import sys
from types import SimpleNamespace

import pytest

from agent_loop.loop import StopReason, run
from agent_loop.models import AnthropicModel, ScriptedModel, text_response, tool_response
from agent_loop.tools import DEFAULT_TOOLS, calculator


def test_stop1_completes_on_final_answer():
    model = ScriptedModel([text_response("hello", tokens=5)])
    res = run(model, DEFAULT_TOOLS, "say hi")
    assert res.stop_reason is StopReason.COMPLETED
    assert res.answer == "hello"
    assert res.iterations == 1


def test_tool_result_feeds_back_then_completes():
    model = ScriptedModel([
        tool_response("calculator", {"expression": "2 + 3 * 4"}, tokens=10),
        text_response("the answer is 14", tokens=8),
    ])
    res = run(model, DEFAULT_TOOLS, "compute 2 + 3 * 4")
    assert res.stop_reason is StopReason.COMPLETED
    assert res.answer == "the answer is 14"
    assert res.iterations == 2
    # the tool's real output was fed back into the transcript as a tool_result
    tool_results = [b for m in res.transcript if isinstance(m["content"], list)
                    for b in m["content"] if b.get("type") == "tool_result"]
    assert tool_results and tool_results[0]["content"] == "14"


def test_stop2_max_iters_backstop():
    # a model that always calls a tool (with distinct args) never finishes
    script = [tool_response("echo", {"text": str(i)}, id=f"t{i}", tokens=1)
              for i in range(100)]
    res = run(ScriptedModel(script), DEFAULT_TOOLS, "run forever", max_iters=5)
    assert res.stop_reason is StopReason.MAX_ITERS
    assert res.iterations == 5


def test_stop3_budget():
    script = [tool_response("echo", {"text": str(i)}, id=f"t{i}", tokens=50)
              for i in range(100)]
    res = run(ScriptedModel(script), DEFAULT_TOOLS, "spend it",
              max_iters=100, token_budget=120)
    assert res.stop_reason is StopReason.BUDGET
    assert res.tokens_used >= 120


def test_stop4_no_progress():
    # the identical tool call every turn -> thrashing
    script = [tool_response("echo", {"text": "same"}, id="t", tokens=1)
              for _ in range(20)]
    res = run(ScriptedModel(script), DEFAULT_TOOLS, "repeat",
              max_iters=20, no_progress_window=3)
    assert res.stop_reason is StopReason.NO_PROGRESS
    assert res.iterations == 3


def test_calculator_is_sandboxed():
    assert calculator.run({"expression": "2 + 3 * 4"}) == "14"
    # anything that is not arithmetic is refused, not executed
    assert "error" in calculator.run({"expression": "__import__('os').getcwd()"})


def test_unknown_tool_is_reported_not_raised():
    model = ScriptedModel([
        tool_response("does_not_exist", {}, tokens=1),
        text_response("done", tokens=1),
    ])
    res = run(model, DEFAULT_TOOLS, "call a missing tool")
    assert res.stop_reason is StopReason.COMPLETED
    tool_results = [b for m in res.transcript if isinstance(m["content"], list)
                    for b in m["content"] if b.get("type") == "tool_result"]
    assert "unknown tool" in tool_results[0]["content"]


def test_calculator_refuses_a_power_that_would_never_end():
    # in a process of its own, so that a calculator that hangs fails the test and does not block it
    code = ("from agent_loop.tools import calculator\n"
            "for e in ('9**9**8', '((9**999)**999)**999', '1**99999', '2**10'):\n"
            "    print(calculator.run({'expression': e}))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=20,
                         env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)})
    assert out.stdout.splitlines() == ["error: power too large", "error: power too large", "1", "1024"]


def test_calculator_reads_numbers_and_returns_every_error():
    assert calculator.run({"expression": " 7 // 2"}) == "3"
    for bad in ({"expression": "True + 1"}, {"expression": ""}, None, ["2 + 3"]):
        assert calculator.run(bad).startswith("error"), bad


def test_settings_that_switch_an_exit_off_are_refused():
    for bad in ({"max_iters": 0}, {"no_progress_window": 1}, {"no_progress_window": 0},
                {"token_budget": 0}, {"token_budget": float("nan")}):
        with pytest.raises(ValueError):
            run(ScriptedModel([]), DEFAULT_TOOLS, "task", **bad)


def fake_client(stop_reason, *blocks):
    """Stands in for `anthropic.Anthropic()`: every call returns the same response."""
    content = [SimpleNamespace(model_dump=lambda b=b: b) for b in blocks]
    usage = SimpleNamespace(input_tokens=10, output_tokens=5)
    response = SimpleNamespace(stop_reason=stop_reason, content=content, usage=usage)
    return SimpleNamespace(messages=SimpleNamespace(create=lambda **kwargs: response))


THINKING = {"type": "thinking", "thinking": "Let me see.", "signature": "abc"}


def test_adapter_never_passes_off_an_incomplete_response_as_an_answer():
    for reason in ("max_tokens", "refusal", "pause_turn", "model_context_window_exceeded", "a_new_reason"):
        with pytest.raises(RuntimeError, match=reason):
            run(AnthropicModel(_client=fake_client(reason, THINKING)), DEFAULT_TOOLS, "task")


def test_adapter_returns_an_answer_and_keeps_the_thinking_block():
    text = {"type": "text", "text": "20"}
    res = run(AnthropicModel(_client=fake_client("end_turn", THINKING, text)), DEFAULT_TOOLS, "task")
    assert (res.stop_reason, res.answer, res.tokens_used) == (StopReason.COMPLETED, "20", 15)
    assert res.transcript[-1]["content"] == [THINKING, text]
