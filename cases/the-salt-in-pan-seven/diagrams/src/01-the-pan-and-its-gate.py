"""Case "the salt in pan seven", figure 1 (hero): the channel, the gate and the pan in cross-section, and four suspects.

Writes diagrams/01-the-pan-and-its-gate.svg. The case is invented, so the figure measures nothing and is not to scale. It shows
Friday evening before the first order. Blue is brine here, and the suspects are dashed ink cards.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
KIT = next(p / "series-standard" / "tools" for p in Path(__file__).resolve().parents
           if (p / "series-standard" / "tools" / "figkit.py").exists())
sys.path.insert(0, str(KIT))
from figkit import Box, Figure  # noqa: E402

fig = Figure(
    "01-the-pan-and-its-gate", "Pan 7, its gate, and four suspects",
    "A cross-section. At the left the channel, filled high with strong brine; then the gate with its motor; then the flat pan 7 with "
    "a thin layer of brine over a crust of salt, and a gauge standing in it. Above them the agent in the office: an arrow leads from "
    "the agent to the gate, and one from the gauge to the agent. Below, four dashed cards: a passer-by, the motor, the model and the "
    "gauge, each a suspect.",
    subtitle="Friday evening, before the first order. Not to scale.", height=540, data_w=True)

# the ground line, the two bodies of brine, the crust
BED = 328
fig.fill(Box(32, 256, 264, BED - 256), "blue-soft", fit=False)
fig.edge((32, 256), (296, 256), color="blue-line", width=1.5)
fig.fill(Box(312, 312, 616, BED - 312), "blue-soft", fit=False)
fig.edge((312, 312), (928, 312), color="blue-line", width=1.5)
fig.fill(Box(312, BED - 4, 616, 4), "ink-muted", fit=False)
fig.edge((32, BED), (928, BED), color="ink-muted", width=1.5)
fig.text(48, 296, "the channel, strong brine", "label")
fig.text(520, 300, "pan 7: thin brine, crust of salt", "label", anchor="middle")

# the gate and its motor
fig.fill(Box(296, 240, 16, BED - 240), "ink-muted", fit=False)
fig.card(264, 192, 80, 48)
fig.text(304, 220, "motor", "label", anchor="middle")

# the gauge
fig.edge((776, 240), (776, BED), color="ink-muted", width=2.5)
fig.text(792, 260, "gauge", "label")

# the agent
fig.card(432, 104, 216, 80, heading="The agent", lines=["in the office"], style="note")
fig.arrow((432, 144), (304, 192), via=[(304, 144)])
fig.text(288, 148, "orders", "note", anchor="end")
fig.arrow((776, 240), (648, 144), via=[(776, 144)])
fig.text(792, 148, "readings", "note")

SUSPECTS = [("A passer-by?", ["turned the crank", "of the gate"]), ("The motor?", ["new since", "Wednesday"]),
            ("The model?", ["new since", "Thursday"]), ("The gauge?", ["showed a", "wrong depth"])]
for i, (head, lines) in enumerate(SUSPECTS):
    b = Box(32 + i * 232, 368, 200, 104)
    fig.outline(b, "ink-muted", width=1.5, dash="lead", radius=8)
    fig.text(b.x + 16, b.y + 32, head, "head")
    for j, line in enumerate(lines):
        fig.text(b.x + 16, b.y + 60 + j * 24, line, "note")
fig.caption("Dashed: a suspect. Each of the four could have left the gate open.")
fig.write()
