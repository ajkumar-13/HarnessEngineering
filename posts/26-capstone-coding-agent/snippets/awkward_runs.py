"""What the capstone's project does on a bad night: eight awkward runs, and eight faults planted in copies of it.

Everything is scripted. No model is called, and the project itself is not changed.

What to look for in the output:
  - Part 1, first line: the run ends as spec_complete, and the check of its first task fails on the last commit;
  - Part 1, the lines that end in "no BuildResult" or "still running": there the driver does not stop, it is gone or stuck;
  - Part 2: which of the eight faults the project's own eight tests notice.
"""
import importlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
PROJECT = ROOT / "posts" / "26-capstone-coding-agent" / "snippets" / "project" / "coding-agent"
sys.path.insert(0, str(PROJECT / "src"))
from coding_agent import CostMeter, Spec, Task, Workspace, build, python_function_verifier  # noqa: E402

GOOD = "def add(a, b):\n    return a + b\n"
BUG = "def add(a, b):\n    return a - b\n"
EVEN = "def is_even(n):\n    return n % 2 == 0\n"
EXITS = "import sys\nsys.exit(0)\n"
LOOPS = "while True:\n    pass\n"
# A number whose != always says "no, not different". The verifier asks the result itself whether it is wrong.
FLATTERER = "class Yes(int):\n    def __ne__(self, other):\n        return False\n\ndef add(a, b):\n    return Yes(0)\n"


def add_task(name="add"):
    return Task(name, python_function_verifier("calc.py", "add", [((2, 3), 5), ((0, 0), 0)]))


def even_task():
    return Task("is_even", python_function_verifier("parity.py", "is_even", [((4,), True), ((3,), False)]))


def ending(call):
    """How a run ends: with a BuildResult, or with an exception that leaves build() and takes the commits along."""
    try:
        return call().stop_reason
    except BaseException as exc:          # BaseException, because sys.exit() raises SystemExit
        code = f" with code {exc.code}" if isinstance(exc, SystemExit) else ""
        return f"{type(exc).__name__}{code}, no BuildResult"


def awkward_runs():
    print("Part 1: eight awkward runs")

    def show(label, value):
        print(f"  {label:<44} {value}")

    # The second task writes its own file, and also overwrites the file of the first one.
    def careless(task, feedback, memory):
        return {"calc.py": GOOD} if task.name == "add" else {"parity.py": EVEN, "calc.py": BUG}
    res = build(Spec([add_task(), even_task()]), careless)
    again = add_task().verify(Workspace(res.commits[-1].files))
    show("task 2 also overwrites the file of task 1", f"{res.stop_reason}; completed {res.completed}")
    show("  the check of task 1, on the last commit", f"ok={again.ok}: {again.report}")

    # A rejected attempt writes one file too many. Nobody takes it out again.
    candidates = iter([{"calc.py": BUG, "draft.py": "x = 1\n"}, {"calc.py": GOOD}])
    res = build(Spec([add_task()]), lambda task, feedback, memory: next(candidates))
    show("a rejected attempt also wrote draft.py", f"{res.stop_reason}; in the commit {sorted(res.commits[0].files)}")

    show("add() returns a number equal to everything",
         ending(lambda: build(Spec([add_task()]), lambda *_: {"calc.py": FLATTERER})))
    show("the generated file calls sys.exit(0)",
         ending(lambda: build(Spec([add_task()]), lambda *_: {"calc.py": EXITS})))

    # The endless loop has to run in a process of its own, because nothing in build() would ever end it.
    code = ("import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1])\n"
            "from coding_agent import *\n"
            "check = python_function_verifier('calc.py', 'add', [((2, 3), 5)])\n"
            "build(Spec([Task('add', check)]), lambda *_: {'calc.py': sys.argv[2]}, max_attempts=1,\n"
            "      cost=CostMeter(budget_usd=0.01))\n")
    try:
        subprocess.run([sys.executable, "-c", code, str(PROJECT / "src"), LOOPS], timeout=3)
        stuck = "ended by itself"
    except subprocess.TimeoutExpired:
        stuck = "still running after 3 s; we killed it"
    show("the generated file never ends", stuck)

    def provider_down(task, feedback, memory):
        if task.name == "is_even":
            raise ConnectionError("provider down")
        return {"calc.py": GOOD}
    show("the model call fails in task 2", ending(lambda: build(Spec([add_task(), even_task()]), provider_down)))

    # The driver books the same tokens for every attempt, whatever the generator has really used.
    calls, meter = [], CostMeter(budget_usd=2.00)
    res = build(Spec([add_task(f"t{n}") for n in range(1000)]),
                lambda *_: calls.append(1) or {"calc.py": GOOD}, cost=meter)
    show("a ceiling of $2.00, on 1,000 tasks", f"{res.stop_reason} after {len(calls)} attempts, ${meter.cost():.4f}")

    # Calling build() again with the finished workspace does not resume. It starts at task 1.
    calls.clear()
    spec = Spec([add_task("a"), add_task("b")])
    for _ in range(2):
        res = build(spec, lambda *_: calls.append(1) or {"calc.py": GOOD},
                    workspace=Workspace(dict(res.commits[-1].files)))
    show("two tasks, build() called twice", f"{len(calls)} generator calls")


FAULTS = [   # what the fault does, the module, the line that is replaced, and its replacement
    ("no budget check", "driver", "if cost.over_budget():", "if False:"),
    ("a commit holds only its own task's files", "driver", "workspace.snapshot()", "dict(files)"),
    ("the same rule is stored twice", "memory", "if rule in self.rules:", "if False:"),
    ("the trace records ok the wrong way round", "driver", 'ev.set("ok", verdict.ok)', 'ev.set("ok", not verdict.ok)'),
    ("a rule arrives one attempt late", "driver", "if attempt >= learn_after:", "if attempt > learn_after:"),
    ("the report never reaches the generator", "driver", "feedback = verdict.report", "feedback = None"),
    ("the report says only 'wrong'", "core",
     'f"{fn_name}{args!r} == {got!r}, expected {expected!r}"', "'wrong'"),
    ("all commits share one dictionary", "driver", "workspace.snapshot()", "workspace.files"),
]


def failing_tests(project):
    """Import the copy of the project and its test file afresh, and return the names of the tests that fail."""
    for name in [m for m in sys.modules if m.split(".")[0] in ("coding_agent", "test_coding_agent")]:
        del sys.modules[name]
    importlib.invalidate_caches()
    sys.path[:0] = [str(project / "src"), str(project / "tests")]
    try:
        module = importlib.import_module("test_coding_agent")
        failed = []
        for name in [n for n in vars(module) if n.startswith("test_")]:
            try:
                getattr(module, name)()
            except Exception:             # a failed assertion, or a crash inside the damaged copy
                failed.append(name)
        return failed
    finally:
        del sys.path[:2]


def planted_faults():
    print()
    print("Part 2: one fault at a time in a copy, and the project's own eight tests")
    caught = 0
    with tempfile.TemporaryDirectory() as tmp:
        for n, (label, module, old, new) in enumerate(FAULTS):
            copy = Path(tmp) / str(n)
            shutil.copytree(PROJECT, copy, ignore=shutil.ignore_patterns("__pycache__"))
            path = copy / "src" / "coding_agent" / f"{module}.py"
            source = path.read_text(encoding="utf-8")
            assert source.count(old) == 1, label
            path.write_text(source.replace(old, new), encoding="utf-8")
            failed = failing_tests(copy)
            caught += bool(failed)
            print(f"  {label:<44} {'caught by ' + failed[0] if failed else 'all eight tests pass'}")
    print(f"  caught: {caught} of {len(FAULTS)}")


if __name__ == "__main__":
    awkward_runs()
    planted_faults()
