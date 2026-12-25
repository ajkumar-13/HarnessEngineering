"""Case "the untouched carrot", figure 1 (hero): the way of the pellets, and the four first suspects.

Writes diagrams/01-from-the-silo-to-the-bowl.svg. The case is invented, so the figure measures nothing. The suspects are dashed
ink cards beside the part where each could stand; the two guards are not drawn, because the text introduces them.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
KIT = next(p / "series-standard" / "tools" for p in Path(__file__).resolve().parents
           if (p / "series-standard" / "tools" / "figkit.py").exists())
sys.path.insert(0, str(KIT))
from figkit import Box, Figure  # noqa: E402

fig = Figure(
    "01-from-the-silo-to-the-bowl", "From the silo to the bowl",
    "Three cards in a row, joined by arrows: the silo, which holds the pellets and weighs itself; the doser, which weighs and sends "
    "each portion; the bowls, one for each donkey. The assistant stands above the doser and sends it an order for each portion. In "
    "dashed outlines, a suspect stands beside each part: a leak below the silo, a wrong weight below the doser, a kind hand below "
    "the bowls, and a loop to the right of the assistant.",
    subtitle="The silo is nearly empty three days too soon. Where did the pellets go?", height=540, data_w=True)

W, H, XS = 240, 88, (32, 360, 688)
AY, RY, SY = 104, 240, 376


def suspect(x, y, head, line):
    b = Box(x, y, W, H)
    fig.outline(b, "ink-muted", width=1.5, dash="lead", radius=8)
    fig.text(b.x + 16, b.y + 32, head, "head")
    fig.text(b.x + 16, b.y + 64, line, "note")
    return b


fig.card(XS[1], AY, W, H, heading="The assistant", lines=["orders each portion"], style="note")
row = []
for x, head, line in zip(XS, ("The silo", "The doser", "The bowls"),
                         ("holds the pellets", "weighs and sends a portion", "one for each donkey")):
    fig.card(x, RY, W, H, heading=head, lines=[line], style="note")
    row.append(Box(x, RY, W, H))
fig.chain(row)
fig.arrow((row[1].cx, AY + H), (row[1].cx, RY))
for x, head, line in zip(XS, ("A leak?", "A wrong weight?", "A kind hand?"),
                         ("a hole, or mice", "more than it was told", "extra pellets for hungry eyes")):
    b = suspect(x, SY, head, line)
    fig.arrow((b.cx, SY), (b.cx, RY + H), dash="proj")
b = suspect(XS[2], AY, "A loop?", "the same order again and again")
fig.arrow((b.x, b.cy), (XS[1] + W, b.cy), dash="proj")
fig.caption("Each suspect stands beside the part where the pellets could go astray.")
fig.write()
