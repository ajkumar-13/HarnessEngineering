"""Project night-shift, architecture: which module does what. Writes docs/diagrams/architecture.svg."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve()
KIT = next(p / "series-standard" / "tools" for p in HERE.parents if (p / "series-standard" / "tools" / "figkit.py").exists())
sys.path.insert(0, str(KIT))
from figkit import Box, Figure  # noqa: E402

fig = Figure(
    "architecture", "One loop, and three modules that touch the world",
    "The module cli reads the list with the module tasks and starts the module shift, which holds the loop and the gate. "
    "The module shift uses three modules. The module proc runs the worker and the checks. The module place asks git "
    "for the folders work and check, for the tree and for the commit. The module journal writes one line for each step into the "
    "file journal.jsonl.",
    subtitle="Only proc starts programs of others, only place calls git, and only journal writes the journal.", data_w=True)
tasks, cli, shift = Box(40, 120, 176, 88), Box(40, 256, 176, 88), Box(288, 256, 176, 88)
fig.card(tasks.x, tasks.y, tasks.w, tasks.h, heading="tasks", lines=["the list, checked"], style="note")
fig.card(cli.x, cli.y, cli.w, cli.h, heading="cli", lines=["commands, report"], style="note")
fig.card(shift.x, shift.y, shift.w, shift.h, heading="shift", lines=["loop, gate, stops"], style="note", color="blue")
fig.arrow((cli.cx, cli.y), (tasks.cx, tasks.bottom))
fig.arrow((cli.right, cli.cy), (shift.x, shift.cy))
rows = [(120, "proc", "a program, a clock", "worker and checks", "end with all they started"),
        (256, "place", "all calls of git", "work, check, branch", "a tree between them"),
        (392, "journal", "one line a step", "journal.jsonl", "in git's own folder")]
for y, name, what, thing, more in rows:
    mid, far = Box(536, y, 168, 88), Box(752, y, 168, 88)
    fig.card(mid.x, mid.y, mid.w, mid.h, heading=name, lines=[what], style="note")
    fig.card(far.x, far.y, far.w, far.h, heading=None, lines=[thing], style="label", color="orange")
    fig.text(far.x + 16, y + 64, more if len(more) < 22 else "ended completely", "note")
    fig.arrow((mid.right, mid.cy), (far.x, far.cy))
fig.arrow((shift.right, shift.cy), (536, shift.cy))
fig.arrow((shift.cx, shift.y), (536, 164), via=((shift.cx, 164),))
fig.arrow((shift.cx, shift.bottom), (536, 436), via=((shift.cx, 436),))
fig.caption("A resume reads the journal, compares it with the branch, and starts the same loop.")
fig.write()
