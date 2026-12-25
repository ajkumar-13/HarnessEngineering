"""Case "the owl's front door", figure 1 (hero): the way of an order from the letter to the parcel, and four suspects.

Writes diagrams/01-from-the-letter-to-the-parcel.svg. The case is invented, so the figure measures nothing. The suspects are dashed
ink cards under the step where each could stand.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
KIT = next(p / "series-standard" / "tools" for p in Path(__file__).resolve().parents
           if (p / "series-standard" / "tools" / "figkit.py").exists())
sys.path.insert(0, str(KIT))
from figkit import Box, Figure  # noqa: E402

fig = Figure(
    "01-from-the-letter-to-the-parcel", "From the letter to the parcel",
    "Five cards in a row, joined by arrows: the letter, in which a customer describes a bird and a place; the agent, which reads the "
    "letter in its harness; the plan, which lists every board; the saw, which cuts the boards; the parcel, which goes to the customer. "
    "Below, in dashed outlines, a suspect stands under four of the cards: harder orders under the letter, a changed model under the "
    "agent, a test with kind marks under the plan, and a wrong cut under the saw.",
    subtitle="An owl’s box has a door for a much smaller bird. Where did the order go wrong?", height=540, data_w=True)

STEPS = [("The letter", ["which bird,", "which wall"]), ("The agent", ["reads it, in", "its harness"]),
         ("The plan", ["lists every", "board"]), ("The saw", ["cuts what the", "plan says"]),
         ("The parcel", ["goes to the", "customer"])]
SUSPECTS = [("The letters?", ["harder orders", "in February"]), ("The model?", ["changed since", "the test"]),
            ("The test?", ["good marks", "too easily"]), ("The saw?", ["a wrong", "cut"]), None]

TOP, H, W, STEP = 128, 112, 160, 184
SUS_Y = 320
boxes = []
for i, (head, lines) in enumerate(STEPS):
    x = 32 + i * STEP
    fig.card(x, TOP, W, H, heading=head, lines=lines, style="note")
    boxes.append(Box(x, TOP, W, H))
fig.chain(boxes)
for i, s in enumerate(SUSPECTS):
    if s is None:
        continue
    b = Box(32 + i * STEP, SUS_Y, W, H)
    fig.outline(b, "ink-muted", width=1.5, dash="lead", radius=8)
    fig.text(b.x + 16, b.y + 32, s[0], "head")
    for j, line in enumerate(s[1]):
        fig.text(b.x + 16, b.y + 64 + j * 24, line, "note")
    fig.arrow((b.cx, SUS_Y), (b.cx, TOP + H), dash="proj")
fig.caption("Each suspect stands at the step where it could spoil an order.")
fig.write()
