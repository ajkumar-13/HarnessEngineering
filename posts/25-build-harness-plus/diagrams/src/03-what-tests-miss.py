"""Post 25, section 10: four defects beside a green suite.

Writes 03-what-tests-miss.svg.

One row per defect the section tells: the layer, what the suite asserted (a gate, purple: it passed), the defect
in the neighbouring property (red), and the gap. The words are the post's. The facts the figure states about
the code are asserted against the project: the runner takes an argv list with shell=False, the dispatcher tags
a sandbox refusal "refused", the default deny-list still lets the respelled commands through, and the jail still
passes an outside path in quotes.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Users\admin\Desktop\series-standard\tools")
from figkit import Figure, Box  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "posts" / "25-build-harness-plus" / "snippets" / "project" / "harness-plus" / "src" / "harness_plus"
sys.path.insert(0, str(SRC.parent))
from harness_plus import Sandbox, deny_list  # noqa: E402

assert "shell=False" in (SRC / "sandbox.py").read_text(encoding="utf-8")
assert 'outcome = "refused" if observation.startswith("blocked:")' in (SRC / "harness.py").read_text(encoding="utf-8")
hook = deny_list()
for cmd in ("rm -fr /", "git push -f origin main"):
    assert hook("bash", {"command": cmd}).allow, cmd

assert Sandbox().check('cat "/etc/passwd"') is None and Sandbox().check('cat /etc/passwd') is not None

ROWS = [
    ("sandbox allow-list", "repaired", ["commands that should pass", "and that should fail"],
     ["a shell ran the raw string,", "so one echo ran two commands"], ["none tried to get past"]),
    ("tracer", "repaired", ["the shape of the", "span tree"],
     ["every sandbox refusal", "was tagged ok"], ["shape, not contents"]),
    ("deny-list hook", "still in the code", ["the phrases the patterns", "were written from"],
     ["rm -fr / and git push -f", "walk past it"], ["the code's own words"]),
    ("sandbox jail", "still in the code", ["/etc/passwd, written", "without quotes"],
     ['the same path in quotes,', '"/etc/passwd", passes'], ["one spelling of a path"]),
]

fig = Figure(
    "03-what-tests-miss", "Each test passed; each defect sat next door",
    "Four rows, one per defect, with four columns: the layer, what the suite checked, the defect next to it, and "
    "the gap. Sandbox allow-list, repaired: commands that should pass and that should fail; a shell ran the raw "
    "string, so one echo ran two commands; none tried to get past. Tracer, repaired: the shape of the span tree; "
    "every sandbox refusal was tagged ok; shape, not contents. Deny-list hook, still in the code: the phrases the "
    "patterns were written from; rm -fr / and git push -f walk past it; the code's own words. Sandbox jail, still in "
    "the code: /etc/passwd without quotes; the same path in quotes passes; one spelling of a path.",
    subtitle="Four defects of Build #2 beside a test suite that was green each time.",
    data_w=True)

COLS = [(40, 176), (232, 232), (480, 248), (744, 176)]
HEADS = ["layer", "the suite checked", "the defect next to it", "the gap"]
for (x, _), head in zip(COLS, HEADS):
    fig.text(x, 132, head, "head")
for k, (layer, status, asserted, defect, gap) in enumerate(ROWS):
    y = 148 + k * 84
    fig.text(COLS[0][0], y + 30, layer, "label", bold=True)
    fig.text(COLS[0][0], y + 54, status, "note")
    for (x, w), lines, role in ((COLS[1], asserted, "gate"), (COLS[2], defect, "error")):
        b = Box(x, y, w, 72)
        fig.fill(b, f"{role}-soft", radius=8)
        fig.outline(b, f"{role}-line" if role == "gate" else role, radius=8)
        for i, line in enumerate(lines):
            fig.text(x + 16, y + 30 + 24 * i, line, "label")
    fig.text(COLS[3][0], y + 42, gap[0], "label")
fig.caption("The tests asked a true question each time, and the hole was in the question beside it.")
fig.write()
