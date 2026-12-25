"""Post 07, section 6: tokens reused from the prompt cache on each turn, under eager loading, swap and append.

Run from the series root:  uv run python posts/07-skills-mcp-runtime/diagrams/src/02-append-vs-swap.py
Writes posts/07-skills-mcp-runtime/diagrams/02-append-vs-swap.svg.
A section 5 chart of hrn_fig_design.md. Every plotted value is computed by run() and billed() of the post's
snippet prefix_cache.py; its token counts are illustrative (tiktoken o200k_base as a stand-in), so every
line is dashed and the subtitle says so. Swap is the failure (error red), append keeps what was appended (state
green), eager is the neutral baseline (ink); each also differs by marker shape.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Users\admin\Desktop\series-standard\tools")
POST = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(POST / "snippets"))
from figkit import Figure  # noqa: E402
from prefix_cache import REPLY, billed, request, run  # noqa: E402
from skill_registry import BASE_TOOLS, SKILLS, TASKS, SkillRegistry  # noqa: E402

BODY = (POST / "index.md").read_text(encoding="utf-8")
R = {s: run(s) for s in ("eager", "swap", "append")}
BILLED = {s: round(billed(rows)) for s, rows in R.items()}
assert [r for _, r in R["swap"]] == [0, 0, 0, 0, 0, 506]
assert BILLED == {"eager": 2_311, "swap": 3_372, "append": 1_313}, BILLED
assert round(billed(R["swap"]) / billed(R["append"]), 2) == 2.57
# the kinder cache of "How far these numbers reach": a request may reuse any earlier request that is its prefix.
# On turns 3 and 5 the swapped tool block is the base block again, so turns 1 and 3 can be found.
sent = [n for n, _ in R["swap"]]
kinder = list(zip(sent, [0, 0, sent[0], 0, sent[2], sent[4]]))
assert round(billed(kinder)) == 2_336 and round(billed(kinder) / billed(R["append"]), 2) == 1.78
# the kindest cache: a request may reuse the longest front that it shares with any earlier request
reg, history, seen, best = SkillRegistry(BASE_TOOLS, SKILLS), [], [], []
for task in TASKS:
    history.append(task)
    req = request(reg.tools_for(task), reg.catalogue(), history)
    best.append((len(req), max((next((i for i, (a, b) in enumerate(zip(req, old)) if a != b), min(len(req), len(old)))
                                for old in seen), default=0)))
    seen.append(req)
    history.append(REPLY.format(task=task))
assert round(billed(best) / billed(R["append"]), 2) == 1.32, (best, billed(best))
for phrase in ("billed as  2,311", "billed as  3,372", "billed as  1,313", "swap / append billed: 2.57 times",
               "swap falls to 2,336, or 1.78 times append", "to about 1.32 times"):
    assert phrase in BODY, phrase

turns = list(range(1, 7))
fig = Figure(
    "02-append-vs-swap", "Swapping the tool block loses the cached front",
    "A line chart of tokens reused from the prompt cache on each of six turns, for the same run built three ways. "
    "Eager loading, all 13 skill schemas in the tool block, reuses 0, then 1,427, 1,454, 1,480, 1,504 and 1,528, "
    "and is billed 2,311 token-equivalents. Swap, which rebuilds the tool block, reuses nothing on turns 1 to 5 and "
    "506 on turn 6, billed 3,372. Append reuses 0, 405, 667, 693, 861 and 885, billed 1,313. Cache reads count 0.05 "
    "and writes 1.25 of the base rate, and a request may reuse only the one before it. Illustrative counts.",
    subtitle="Same run, three ways. A request may reuse only the one just before it. Illustrative counts.",
    data_w=True)

body = fig.panel(fig.row(1)[0])
ax = fig.line_chart(
    body,
    [dict(xs=turns, ys=[r for _, r in R["eager"]], color="ink", dash="proj", shape="circle",
          label=f"eager: billed {BILLED['eager']:,}"),
     dict(xs=turns, ys=[r for _, r in R["append"]], color="state", dash="proj", shape="diamond",
          label=f"append: billed {BILLED['append']:,}"),
     dict(xs=turns, ys=[r for _, r in R["swap"]], color="error", dash="proj", shape="square",
          label=f"swap: billed {BILLED['swap']:,}")],
    x=(1, 6, turns), y=(0, 1_600, [0, 400, 800, 1_200, 1_600]),
    x_label="turn", y_label="tokens reused from the cache", fmt_x=lambda v: f"{v:g}",
    fmt_y=lambda v: f"{v:,.0f}", label_w=176)
ax.text(3.5, 0, "tool block changed: nothing reused", "label", anchor="middle", color="error", dy=-14)
fig.caption("Billed in token-equivalents. Swap sends the fewest tokens and pays 2.57 times as much as append.")
fig.write()
