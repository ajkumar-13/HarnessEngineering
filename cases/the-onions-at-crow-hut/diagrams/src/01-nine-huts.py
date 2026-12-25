"""Case "the onions at Crow Hut", figure 1 (hero): the mule yard and its nine huts.

Writes diagrams/01-nine-huts.svg. The mountain is invented and not to scale. The number of mules is that of Tuesday's sheets for
Wednesday, 15 July. The figure marks no hut, because which huts got a wrong load is part of the story.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
KIT = next(p / "series-standard" / "tools" for p in Path(__file__).resolve().parents
           if (p / "series-standard" / "tools" / "figkit.py").exists())
sys.path.insert(0, str(KIT))
from figkit import Box, Figure  # noqa: E402

# hut: (x, y of the roof's tip, mules)
HUTS = {"Marmot": (208, 380, 1), "Bell": (348, 356, 1), "Larch": (284, 292, 2), "Sorrel": (440, 280, 2), "Fog": (384, 232, 1),
        "Crow": (520, 196, 2), "Tarn": (616, 316, 3), "Kettle": (736, 236, 3), "Ridge": (640, 160, 3)}
TOTAL = sum(m for _, _, m in HUTS.values())
assert TOTAL == 18

fig = Figure(
    "01-nine-huts", "One yard, nine huts, eighteen mules",
    "A mountain with a yard at its foot on the left, and nine huts on its slopes, joined to the yard by paths. The mules planned for "
    "Wednesday are: Marmot Hut 1, Bell Hut 1, Larch Hut 2, Sorrel Hut 2, Fog Hut 1, Crow Hut 2, Tarn Hut 3, Kettle Hut 3 and Ridge "
    "Hut 3. On the path to Kettle Hut lies a footbridge.",
    subtitle="The plan for Wednesday, 15 July. Not to scale.", height=540, data_w=True)

fig.polygon([(32, 456), (208, 300), (352, 180), (440, 188), (636, 108), (760, 184), (928, 400), (928, 456)], color="ink-muted",
            edge="line", fill=False, width=1.5)


def foot(name):
    x, y, _ = HUTS[name]
    return (x, y + 32)


YARD = (136, 432)
PATHS = [[YARD, foot("Marmot"), foot("Bell"), foot("Sorrel"), foot("Crow"), foot("Ridge")],
         [foot("Marmot"), foot("Larch"), foot("Fog")], [foot("Bell"), foot("Tarn"), foot("Kettle")]]
for path in PATHS:
    for p, q in zip(path, path[1:]):
        fig.edge(p, q, color="ink-muted", width=1.5, dash="lead")

for name, (x, y, m) in HUTS.items():
    fig.polygon([(x - 16, y + 16), (x, y), (x + 16, y + 16)], color="ink-muted", edge="line", width=1.5)
    fig.fill(Box(x - 12, y + 16, 24, 16), "ink-muted", fit=False)
    fig.text(x, y - 8, f"{name}: {m}", "label", anchor="middle")

bx, by = 676, 308
fig.edge((bx - 12, by - 12), (bx + 12, by + 12), color="ink", width=2.5)
fig.text(bx + 24, by + 16, "footbridge", "note")

fig.card(40, 392, 96, 56, heading="The yard")
fig.caption("The number beside each hut is the number of mules on Tuesday’s load sheets.")
fig.write()
