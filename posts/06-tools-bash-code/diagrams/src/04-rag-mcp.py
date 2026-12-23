"""Post 06, section 10: RAG-MCP's Table 1, three ways to show a model the same catalogue.

Run from the series root:  uv run python posts/06-tools-bash-code/diagrams/src/04-rag-mcp.py
Writes posts/06-tools-bash-code/diagrams/04-rag-mcp.svg.
Every value is cited, not run: Gan and Sun, "RAG-MCP: Mitigating Prompt Bloat in LLM Tool Selection via
Retrieval-Augmented Generation" (arXiv:2505.03275, 6 May 2025), Table 1: "Blank Conditioning" (every MCP
description in the prompt) against "Actual Match" (a keyword filter first) and RAG-MCP (search first, and send only the best match), on the
web-search subset of MCPBench with qwen-max-0125. Drawn as hollow marks with the word "cited". The figure
prints no ratio: the text explains why the gain is mostly the search's and not the model's.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Users\admin\Desktop\series-standard\tools")
from figkit import Figure  # noqa: E402

BODY = (Path(__file__).resolve().parents[2] / "index.md").read_text(encoding="utf-8")

# source: Gan and Sun, arXiv:2505.03275, 6 May 2025, Table 1 (Blank Conditioning, RAG-MCP)
ACCURACY = [("every description", 13.62), ("keyword filter", 18.20), ("best match only", 43.13)]   # % of trials
PROMPT = [("every description", 2133.84), ("keyword filter", 1646.00), ("best match only", 1084.00)]
for phrase in ("13.62% of the trials", "it was 43.13%", "it reached 18.20%", "the prompt was about half as long",
               "from MCPBench", "`qwen-max-0125`", "(Gan and Sun, arXiv, 6 May 2025)"):
    assert phrase in BODY, phrase
assert 0.45 < PROMPT[2][1] / PROMPT[0][1] < 0.55

fig = Figure(
    "04-rag-mcp", "One retrieved description beat the whole catalogue",
    "Cited values from the RAG-MCP paper, drawn as hollow marks in two panels. Trials in which the right server "
    "was selected: 13.62% with every MCP server description in the prompt, 18.20% after a keyword filter, 43.13% "
    "when only the best match of a search was sent. Average prompt tokens in the same order: 2,133.84, 1,646.00 "
    "and 1,084.00. One model, qwen-max-0125, on the web-search subset of MCPBench.",
    subtitle="Cited: Gan and Sun, arXiv, 6 May 2025, Table 1; qwen-max-0125 on MCPBench web search.",
    data_w=True)

left, right = fig.row(2, y=136, h=264)
for box, rows, hi, ticks, unit, fmt, axis in (
        (left, ACCURACY, 50, [0, 10, 20, 30, 40, 50], "%", lambda v: f"{v:.2f}", "trials with the right server, %"),
        (right, PROMPT, 3000, [0, 1000, 2000, 3000], "", lambda v: f"{v:,.2f}", "average prompt tokens")):
    body = fig.panel(box)
    fig.dot_plot(body, [(label, [v]) for label, v in rows], 0, hi, ticks, colors=("ink",), hollow=True,
                 unit=unit, values=True, label_w=144, pad_right=72, fmt_tick=lambda v: f"{v:,g}", fmt_value=fmt,
                 axis_label=axis)

fig.legend(left.x, 448, [dict(color="ink", label="cited value", mark="circle", hollow=True)], direction="row")
fig.caption("One model and one kind of task: read it as a shape, not a constant.")
fig.write()
