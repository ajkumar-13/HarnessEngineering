"""Case "the soles for Stella", figure 1 (hero): the way of a length from the foot book to the sole, and four suspects.

Writes diagrams/01-from-the-foot-book-to-the-sole.svg. The case is invented, so the figure measures nothing. Every card is neutral;
the suspects are dashed ink cards.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
KIT = next(p / "series-standard" / "tools" for p in Path(__file__).resolve().parents
           if (p / "series-standard" / "tools" / "figkit.py").exists())
sys.path.insert(0, str(KIT))
from figkit import Box, Figure  # noqa: E402

fig = Figure(
    "01-from-the-foot-book-to-the-sole", "From the foot book to the sole, in four steps",
    "Four cards in a row, joined by arrows: the foot books, one for each customer; the harness, which saves a copy of a long "
    "book; the agent, which searches the books and writes the slips; the cutter, who cuts the soles by the slips. Below "
    "them, in dashed outlines, stand four suspects, each with an arrow to a step: the saved copies point to the harness, the new "
    "line and the names point to the agent, and the cutter points to the cutter.",
    subtitle="Stella’s soles are 37 millimetres too long. Where did the length change?", height=540, data_w=True)

W, H, STEP, TOP, SUS_Y = 200, 112, 226, 128, 328
STEPS = [("The foot books", ["one for each", "customer"]), ("The harness", ["saves a copy of", "a long book"]),
         ("The agent", ["searches the books,", "writes the slips"]), ("The cutter", ["cuts the soles", "by the slips"])]
XS = [40 + round(i * STEP / 4) * 4 for i in range(4)]
boxes = []
for x, (head, lines) in zip(XS, STEPS):
    fig.card(x, TOP, W, H, heading=head, lines=lines, style="note")
    boxes.append(Box(x, TOP, W, H))
fig.chain(boxes)


def suspect(x, head, lines, to_x):
    b = Box(x, SUS_Y, W, H)
    fig.outline(b, "ink-muted", width=1.5, dash="lead", radius=8)
    fig.text(b.x + 16, b.y + 32, head, "head")
    for j, line in enumerate(lines):
        fig.text(b.x + 16, b.y + 64 + j * 24, line, "note")
    fig.arrow((b.cx, SUS_Y), (to_x, TOP + H), dash="proj")


suspect(XS[0], "The saved copies?", ["a book damaged", "on the way"], boxes[1].x + 40)
suspect(XS[1], "The new line?", ["a line that upsets", "the work"], boxes[2].x + 40)
suspect(XS[2], "The names?", ["one dancer taken", "for another"], boxes[2].cx)
suspect(XS[3], "The cutter?", ["the wrong slip, or", "a slip misread"], boxes[3].cx)
fig.caption("Each suspect points to the step where it could spoil a length.")
fig.write()
