"""The project's two-task demo, call by call, and then one rules file across three processes.

No model is called. A scripted generator plays the model. It writes a wrong add() until a rule about add is in front
of it.

What to look for in the output:
  - Part 1, call 3: the failure report is gone, because it belonged to the first task, and the rule is still there;
  - Part 2, second line: after a restart the same mistake is made again, and the file holds the same rule twice;
  - Part 2, third line: here the caller has read the file and handed over the rules.
"""
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "26-capstone-coding-agent" / "snippets" / "project" / "coding-agent" / "src"))
from coding_agent import CostMeter, Ratchet, Spec, Task, Tracer, Workspace, build, python_function_verifier  # noqa: E402
from coding_agent.__main__ import generator  # noqa: E402

EXIT = {"spec_complete": "exit (1), completed", "task_failed": "exit (2), the per-task attempt cap",
        "budget": "exit (3), budget"}


def demo_spec():
    """The two tasks of the project's demo."""
    return Spec([
        Task("add", python_function_verifier("calc.py", "add", [((2, 3), 5), ((0, 0), 0)])),
        Task("is_even", python_function_verifier("parity.py", "is_even", [((4,), True), ((3,), False)])),
    ])


def recording(gen, calls):
    """Wrap a generator and note what the driver hands to each call. There is nothing else in its context."""
    def wrapped(task, feedback, memory):
        rules = [line for line in memory.splitlines() if line.startswith("- ")]
        files = gen(task, feedback, memory)
        calls.append({"task": task.name, "feedback": feedback, "rules": len(rules), "files": sorted(files)})
        return files
    return wrapped


def money(cost):
    return f"${cost.cost():.4f}"


def part1():
    calls, tracer, ratchet = [], Tracer(), Ratchet()
    cost = CostMeter(budget_usd=1.00)
    ws = Workspace()
    res = build(demo_spec(), recording(generator, calls), workspace=ws, ratchet=ratchet,
                cost=cost, tracer=tracer, max_attempts=3)
    attempts = [s for _, s in tracer.root.walk() if s.name == "attempt"]
    print("Part 1: the demo's spec, one line per generator call")
    commits = 0
    for n, (call, att) in enumerate(zip(calls, attempts), 1):
        handed = "no report" if call["feedback"] is None else "last report"
        verdict = att.attributes["outcome"]
        if verdict == "pass":
            commits += 1
        print(f"  call {n}: task {call['task']:<8} handed {handed}, {call['rules']} rule(s); "
              f"wrote {', '.join(call['files'])}; verdict {verdict}; commits {commits}")
    print(f"rules learned: {res.rules_learned}")
    print(f"commits: {[c.task for c in res.commits]}; files in the last commit: {sorted(res.commits[-1].files)}")
    print(f"cost: {money(cost)}, {cost.input_tokens} in ({cost.cached_tokens} cached), "
          f"{cost.output_tokens} out, {cost.seconds:.1f} s")
    print(f"stop reason: {res.stop_reason} -> {EXIT[res.stop_reason]}")
    print()
    print(tracer.render())
    return res, calls


def part2():
    print()
    print("Part 2: one rules file, three processes")
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "rules.txt"
        rows = []
        for label in ("first process", "restart, Ratchet(path=...)", "restart, rules read back"):
            if label.endswith("read back"):
                lines = path.read_text(encoding="utf-8").splitlines()
                ratchet = Ratchet(rules=list(dict.fromkeys(lines)), path=str(path))  # read back, de-duplicated
            else:
                ratchet = Ratchet(path=str(path))
            start = len(ratchet.rules)
            tracer = Tracer()
            build(demo_spec(), generator, ratchet=ratchet, tracer=tracer, max_attempts=3)
            failed = sum(1 for _, s in tracer.root.walk()
                         if s.name == "attempt" and s.attributes["outcome"] == "fail")
            lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
            rows.append((label, start, failed, len(lines), len(set(lines))))
            print(f"  {label:<27} rules at start {start}; failed attempts {failed}; "
                  f"lines in the file {len(lines)} ({len(set(lines))} distinct)")
    return rows


if __name__ == "__main__":
    part1()
    part2()
