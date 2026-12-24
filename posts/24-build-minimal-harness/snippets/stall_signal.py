"""What exit (4), no progress, compares, and three runs that show its limits.

After each turn the harness writes the names and arguments of the tool calls into one string, and it stops when the
last three strings are equal. It never looks at the results. Three scripted runs, in which no command is executed:
  1. an agent that waits for a build: always the same request, and the answers change (a false alarm);
  2. an agent that keeps busy: always a new request, and nothing is achieved (a miss);
  3. an agent whose answer is rejected twice: each rejection empties the detector's memory, and the run gets through.
"""
import itertools
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "24-build-minimal-harness" / "snippets" / "project" / "minimal-harness" / "src"))
from minimal_harness import (ScriptedModel, ToolRegistry, VerifyResult, make_bash_tool, run,  # noqa: E402
                             text_response, tool_response)


def bash(command, i):
    return tool_response("bash", {"command": command}, id=f"b{i}")


def main():
    states = itertools.cycle(["build queued", "build running", "build passed"])
    polling = ToolRegistry([make_bash_tool(runner=lambda c, t: (next(states), 0))])
    poll = run(ScriptedModel([bash("ci status", i) for i in range(20)]), polling, "wait for the build",
               max_iters=20)
    outputs = [m["content"][0]["content"] for m in poll.transcript if m["role"] == "user"
               and isinstance(m["content"], list)]
    print(f"1. poll 'ci status', output changing {outputs}: exit {poll.stop_reason.value} "
          f"at iteration {poll.iterations}")

    quiet = ToolRegistry([make_bash_tool(runner=lambda c, t: ("", 0))])
    busy = run(ScriptedModel([bash(f"echo {i}", i) for i in range(20)]), quiet, "do something", max_iters=20)
    print(f"2. 'echo 0', 'echo 1', ... for 20 turns, nothing achieved: exit {busy.stop_reason.value} "
          f"at iteration {busy.iterations}")

    verdicts = iter([VerifyResult(False, "1 test failed"), VerifyResult(False, "1 test failed"),
                     VerifyResult(True)])
    script = []
    for i in range(3):
        script += [bash("pytest -q", i), text_response("done")]
    fixed = run(ScriptedModel(script), quiet, "fix the test", verify=lambda c: next(verdicts), max_iters=20)
    print(f"3. 'pytest -q' then done, three times over, the first two rejected: exit {fixed.stop_reason.value} "
          f"at iteration {fixed.iterations}, verified {fixed.verified}")
    return dict(poll=poll, busy=busy, fixed=fixed)


if __name__ == "__main__":
    main()
