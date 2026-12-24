"""Post 26, section 3: a task that passed once, and a later commit that broke it.

Writes posts/26-capstone-coding-agent/diagrams/04-checked-once.svg.

Computed: the script runs the project's build() on a spec of two tasks whose scripted generator, in the second task,
also overwrites the file of the first one (the first awkward run of awkward_runs.py). It then runs the check of the
first task on both commits. Every verdict and the driver's report are read from that run and asserted.
Roles: a commit is state (green), a check is a gate (purple), a failure is red; a check that was not run is dashed.
"""
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Users\admin\Desktop\series-standard\tools")
from figkit import Box, Figure  # noqa: E402

POST = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("awkward_runs", POST / "snippets" / "awkward_runs.py")
snip = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snip)
from coding_agent import Spec, Workspace, build  # noqa: E402  (on the path the snippet set)


def careless(task, feedback, memory):
    return {"calc.py": snip.GOOD} if task.name == "add" else {"parity.py": snip.EVEN, "calc.py": snip.BUG}


res = build(Spec([snip.add_task(), snip.even_task()]), careless)
first, second = (Workspace(c.files) for c in res.commits)
assert res.stop_reason == "spec_complete" and res.completed == ["add", "is_even"]
assert snip.add_task().verify(first).ok and snip.even_task().verify(second).ok
broken = snip.add_task().verify(second)
assert not broken.ok and broken.report == "add(2, 3) == -1, expected 5"
assert broken.report in (POST / "index.md").read_text(encoding="utf-8")

fig = Figure(
    "04-checked-once", "A check that passed once can fail later",
    "Two commits side by side. After task 1, commit 1 holds calc.py with a correct add, and the check of add passes. "
    "After task 2, commit 2 holds a correct parity.py and a calc.py overwritten with the wrong add. The check of "
    "is_even passes. The check of add was not run on commit 2; run now, it fails with add(2, 3) == -1, expected 5. "
    "Below, the driver's report: spec_complete, completed add and is_even.",
    subtitle="Computed with the project's build(); the second task also overwrites the file of the first.",
    height=540, data_w=True)

COLS, W = (40, 504), 416


def card(x, y, h, role, lines, dashed=False):
    b = Box(x, y, W, h)
    if dashed:
        fig.outline(b, role, width=1.5, dash="proj", radius=8)
    else:
        fig.fill(b, f"{role}-soft", radius=8)
        fig.outline(b, f"{role}-line" if role == "state" else role, radius=8)
    for k, (s, style, color) in enumerate(lines):
        fig.text(x + 16, y + 28 + k * 24, s, style, color=color)


card(COLS[0], 120, 104, "state", [("commit 1, after task add", "head", None),
                                  ("calc.py: return a + b", "code", None)])
card(COLS[1], 120, 104, "state", [("commit 2, after task is_even", "head", None),
                                  ("parity.py: return n % 2 == 0", "code", None),
                                  ("calc.py: return a - b", "code", "error")])
fig.arrow((COLS[0] + W, 172), (COLS[1], 172))
card(COLS[0], 256, 48, "gate", [("check of add: pass", "label", None)])
card(COLS[1], 256, 48, "gate", [("check of is_even: pass", "label", None)])
card(COLS[1], 328, 72, "error", [("check of add: not run", "label", None),
                                 (f"run now: {broken.report}", "code", "error")], dashed=True)
for x in COLS:
    fig.arrow((x + W / 2, 224), (x + W / 2, 256))

report = Box(40, 432, 880, 48)
fig.fill(report, "neutral-soft", radius=8)
fig.outline(report, "border", radius=8)
fig.text(56, 461, f"the driver's report: {res.stop_reason}, completed {', '.join(res.completed)}", "label")

fig.caption("The driver checks a task on its turn and never again.")
fig.write()
