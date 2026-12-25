"""Project night-shift, figure 2: what 16 bad habits did to a plain loop and to night-shift.

Writes diagrams/02-bad-habits.svg. The results are read from docs/EVALUATION.json.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve()
KIT = next(p / "series-standard" / "tools" for p in HERE.parents if (p / "series-standard" / "tools" / "figkit.py").exists())
sys.path.insert(0, str(KIT))
from figkit import Box, Figure  # noqa: E402

ROWS = json.loads((HERE.parents[2] / "docs" / "EVALUATION.json").read_text(encoding="utf-8"))["habits"]
NAMES = {
    "says done": "only says done", "edits the test": "empties the test", "writes elsewhere": "edits the README too",
    "breaks the old": "breaks the fares", "hangs": "waits for ever", "leaves a child": "forgets a server", "floods": "prints for ever",
    "spends": "spends for ever", "repeats": "repeats one mistake", "commits": "commits by itself", "links": "works behind a link",
    "own repository": "nests a repository", "ignored file": "uses an ignored file", "plants a hook": "adds a git hook",
    "visible case": "copies the answers", "file elsewhere": "keeps a file outside",
}


def plain(row):
    return "bad" if row["plain"]["faults"] else "good" if row["plain"]["finished"] else "no end"


def ours(row):
    return "bad" if row["ours"]["faults"] else "good" if row["ours"]["code"] == 0 else "stopped"


assert len(ROWS) == 16 and [r["habit"] for r in ROWS] == list(NAMES)
rows = sorted(ROWS, key=lambda r: (ours(r) != "bad", ["bad", "no end", "good"].index(plain(r))))
through = [sum(f(r) == "bad" for r in rows) for f in (plain, ours)]
COLOUR = {"bad": "orange", "no end": "purple", "good": None, "stopped": "blue"}
WORDS = {"bad": "a bad commit", "no end": "no end of its own", "good": "good commits only", "stopped": "an early stop"}
said = ". ".join(f"{NAMES[r['habit']]}: {WORDS[plain(r)]}, and {WORDS[ours(r)]}" for r in rows)
fig = Figure(
    "02-bad-habits", f"Bad commits from {through[0]} habits, and from {through[1]}",
    f"Two lists of eight workers each, with the result of the plain loop first and that of night-shift second. {said}.",
    subtitle="Sixteen workers with one bad habit each, in a plain loop and in night-shift.", data_w=True)
for column, part in enumerate((rows[:8], rows[8:])):
    x = 40 + 456 * column
    fig.text(x + 232, 128, "plain loop", "note", anchor="middle")
    fig.text(x + 348, 128, "night-shift", "note", anchor="middle")
    for i, row in enumerate(part):
        y = 144 + 40 * i
        fig.text(x, y + 20, NAMES[row["habit"]], "label")
        for dx, word in ((184, plain(row)), (300, ours(row))):
            box = Box(x + dx, y, 96, 32)
            fig.card(box.x, box.y, box.w, box.h, radius=4, color=COLOUR[word])
            fig.text(box.cx, y + 20, word, "label" if COLOUR[word] else "note", anchor="middle")
fig.caption("bad: a bad commit went through. no end: we ended it after 12 calls or 40 seconds. stopped: ended early, with a reason.")
fig.write()
