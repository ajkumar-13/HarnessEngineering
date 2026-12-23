"""A tool never raises into the loop: a failure goes back to the model as a result, marked with is_error.

One turn asks for three things: a sum, a file that does not exist, and a tool that nobody offered. call_tools() answers
all three by id, in one list for one user message. Look at the second and third line of the output: both calls failed,
and the run can still go on. The last line shows the calculator of the post's project ("the companion"), which returns
its error as plain text without the flag.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "posts" / "03-the-agent-loop" / "snippets" / "project" / "agent-loop" / "src"))
from agent_loop import Tool, ToolUse, calculator  # noqa: E402


def call_tools(tool_uses, tool_map):
    results = []
    for tu in tool_uses:
        tool = tool_map.get(tu.name)
        if tool is None:                      # the model invented a tool
            results.append({"type": "tool_result", "tool_use_id": tu.id,
                            "content": f"error: unknown tool '{tu.name}'", "is_error": True})
            continue
        try:
            output = tool.run(tu.input)
        except Exception as e:                # the tool failed; the run has not
            results.append({"type": "tool_result", "tool_use_id": tu.id,
                            "content": f"error: {e}", "is_error": True})
            continue
        results.append({"type": "tool_result", "tool_use_id": tu.id, "content": output})
    return results


def _read_file(args):
    return Path(args["path"]).read_text(encoding="utf-8")


read_file = Tool("read_file", "Read a text file.", _read_file)

if __name__ == "__main__":
    turn = [ToolUse("tu_1", "calculator", {"expression": "(2 + 3) * 4"}),
            ToolUse("tu_2", "read_file", {"path": "no/such/file.txt"}),
            ToolUse("tu_3", "search", {"query": "agent loop"})]
    results = call_tools(turn, {t.name: t for t in (calculator, read_file)})
    for r in results:
        r = dict(r, content=r["content"].replace("\\\\", "/").replace("\\", "/"))  # one path style on every OS
        print(json.dumps(r))
    print(f"one user message, {len(results)} results, ids {[r['tool_use_id'] for r in results]}")
    print(f"companion calculator on 1 / 0: {calculator.run({'expression': '1 / 0'})!r}")
