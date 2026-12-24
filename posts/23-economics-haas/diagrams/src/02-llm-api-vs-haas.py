"""Post 23, section 8: where the vendor's boundary falls for a model API, an SDK the team hosts and a hosted runtime.

Run from the series root:  uv run python posts/23-economics-haas/diagrams/src/02-llm-api-vs-haas.py
Writes posts/23-economics-haas/diagrams/02-llm-api-vs-haas.svg.
No numbers. The placement follows the post's tier table: a model API keeps only the model behind the vendor's
boundary; an SDK the team hosts is the vendor's code (loop, tools, hooks, context management) run on the team's
machines (Anthropic, "Agent SDK overview"; post 20); a hosted harness such as Claude Managed Agents or LangSmith
Managed Agents keeps the loop and the session state on the vendor's side (their documentation, checked on 24 December
2026). Amazon's AgentCore Runtime alone is not drawn: there, you bring the loop. What each bills is the table's "What the harness costs" column, shortened.
Roles (hrn_fig_design.md): the model is blue; the vendor's boundary is a gate-coloured frame (a trust boundary,
section 3); harness components are neutral cards named by the series' component names.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Users\admin\Desktop\series-standard\tools")
from figkit import Box, Figure  # noqa: E402

POST = Path(__file__).resolve().parents[2]
BODY = (POST / "index.md").read_text(encoding="utf-8")
for phrase in ("the vendor supplies the loop", "In every case you pay for the model's tokens too",
               "A hosted harness holds the loop, the tools' sandbox, context management and state"):
    assert phrase in BODY, phrase

COLUMNS = [
    ("Model API", None, ("you build and run", ["loop, tools", "context management", "state"]), "tokens"),
    ("SDK that you host", None,
     ("you run", ["the vendor's SDK: loop,", "tools, context", "management; state"]), "tokens + your compute"),
    ("Hosted harness", ["loop, sandbox, state", "context management"],
     ("you keep", ["instructions, own tools", "ceilings for the month"]), "tokens + runtime"),
]

fig = Figure(
    "02-llm-api-vs-haas", "Renting the loop moves it inside the vendor's boundary",
    "Three columns, each with the vendor's boundary drawn as a purple frame. Model API: only the model is inside; "
    "you build and run the loop, tools, context management and state, and pay for tokens. SDK that you host: only the "
    "model is inside; you run the vendor's SDK, which supplies the loop, tools and context management, and keep the "
    "state; you pay for tokens and your own compute. Hosted harness: the model, the loop, the sandbox, context "
    "management and state are all inside; you keep your instructions, your own tools and the ceiling for the month; "
    "you pay for tokens and runtime.",
    subtitle="What the vendor runs in each case, what stays with you, and what you pay for.",
    data_w=True)

W, GUT = 272, 32
for k, (head, inside, (side, lines), bills) in enumerate(COLUMNS):
    x = 40 + k * (W + GUT)
    fig.text(x, 120, head, "head")
    frame = Box(x, 136, W, 176)
    fig.outline(frame, "gate", width=1.5, radius=8)
    fig.text(x + 16, 160, "vendor", "label", color="gate")
    fig.card(x + 16, 172, W - 32, 48, lines=["model"], color="model")
    if inside:
        fig.card(x + 16, 228, W - 32, None, lines=inside, fit=True)
    fig.text(x, 336, side, "note")
    fig.card(x, 348, W, None, lines=lines, fit=True)
    fig.text(x, 476, "you pay: " + bills, "label", bold=True)

fig.caption("You pay for tokens in every case. Renting the loop adds a second meter.")
fig.write()
