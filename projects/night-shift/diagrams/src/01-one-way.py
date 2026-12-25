"""Project night-shift, hero: the only way from the worker's folder to the branch leads through a tree and the checks.

Writes diagrams/01-one-way.svg.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve()
KIT = next(p / "series-standard" / "tools" for p in HERE.parents if (p / "series-standard" / "tools" / "figkit.py").exists())
sys.path.insert(0, str(KIT))
from figkit import Box, Figure  # noqa: E402

PLACE = (HERE.parents[2] / "src" / "night_shift" / "place.py").read_text(encoding="utf-8")
assert '"add", "-A"' in PLACE and '"write-tree"' in PLACE and 'base / "work", base / "check"' in PLACE

fig = Figure(
    "01-one-way", "Only what git has written down reaches the checks",
    "Four boxes from left to right. The folder work, where the worker edits files, also holds an ignored file and an installed "
    "package. An arrow leads from it to a tree, the list of files as git would commit them. From the tree, an arrow leads to the "
    "folder check, a clean checkout in which this task's check and all earlier checks run. If all pass, an arrow leads to the branch, "
    "which gets a commit of the same tree. If one fails, an arrow leads back to work: the files are put back, and "
    "the reason goes to the next attempt.",
    subtitle="One attempt, from the worker's folder to the branch.", data_w=True)
work, tree = Box(40, 136, 200, 168), Box(304, 136, 152, 168)
check, branch = Box(520, 136, 200, 168), Box(784, 136, 136, 168)
fig.card(work.x, work.y, work.w, work.h, heading="work", lines=["the worker edits", "files here"], style="label", color="blue")
fig.text(work.x + 16, 260, "ignored files and", "note")
fig.text(work.x + 16, 284, "packages stay here", "note")
fig.card(tree.x, tree.y, tree.w, tree.h, heading="a git tree", lines=["the files, as", "a commit would", "have them"], style="label", color="orange")
fig.card(check.x, check.y, check.w, check.h, heading="check", lines=["a clean checkout:", "this task's check,", "then all earlier ones"], style="label", color="purple")
fig.card(branch.x, branch.y, branch.w, branch.h, heading="the branch", lines=["one commit,", "of the same", "tree"], style="label")
fig.arrow((work.right, 220), (tree.x, 220))
fig.arrow((tree.right, 220), (check.x, 220))
fig.arrow((check.right, 220), (branch.x, 220), label="pass")
fig.arrow((check.cx, check.bottom), (work.cx, work.bottom), via=((check.cx, 376), (work.cx, 376)), label="one check fails: files back, reason to the next attempt",
          side="below")
fig.caption("What passes is not the worker's folder but the tree, and the same tree is committed.")
fig.write()
