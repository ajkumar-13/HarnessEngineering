"""Post 15, hero: four stops on the autonomy spectrum, chosen per action rather than per agent.

The four stops and what the human becomes at each are section 1's table; the five actions and their stops are
section 1's per-action rule and section 2's two axes (reversibility, visibility). Each is asserted against the body.
Roles (hrn_fig_design.md section 0): the approve stop and the gated actions are purple (an approval is a gate the
human decides); the human and the other stops are neutral. No numbers.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Users\admin\Desktop\series-standard\tools")
from figkit import Figure  # noqa: E402

POST = Path(__file__).resolve().parents[2]
BODY = (POST / "index.md").read_text(encoding="utf-8")
for phrase in (
    "| **Suggest** | proposes an action and does not take it | the operator |",
    "| **Approve** | acts after a decision on each action | the approver |",
    "| **Act and notify** | acts, and only risky calls wait | the supervisor |",
    "| **Autonomous** | acts, and the work is reviewed afterwards | the observer |",
    "Choose the row **per action, not per agent**",
    "An edit in the agent's own working copy can be rolled back to a checkpoint",
    "But it lands in other people's queues before you close it",
    "you cannot undo what users have met in the meantime",
):
    assert phrase in BODY, phrase

fig = Figure(
    "01-autonomy-spectrum", "Choose the stop per action, not per agent",
    "Four cards on an axis from less autonomy to more. Suggest: the agent proposes and does not act; the human is "
    "the operator. Approve, drawn as a gate: the agent acts after a decision on each action; the human is the "
    "approver. Act and notify: the agent acts and only risky calls wait; the human is the supervisor. "
    "Autonomous: the agent acts and the work is reviewed afterwards; the human is the observer. Below, a table of "
    "one coding agent's five actions: read the logs and run the tests are autonomous because they leave nothing "
    "behind, and editing its own working copy because a checkpoint undoes it; open a pull request needs approval because others see it first; deploy to "
    "production needs approval because users meet it at once.",
    subtitle="What the human becomes at each stop, and where one coding agent's actions land.",
    data_w=True)

# the axis
AY = 112
fig.arrow((40, AY), (920, AY))
fig.text(40, AY - 8, "less autonomy", "note")
fig.text(920, AY - 8, "more autonomy", "note", anchor="end")

STOPS = [
    ("Suggest", None, ["proposes an action,", "does not take it"], "the operator"),
    ("Approve", "gate", ["acts after a decision", "on each action"], "the approver"),
    ("Act and notify", None, ["acts; only risky", "calls wait"], "the supervisor"),
    ("Autonomous", None, ["acts; the work is", "reviewed afterwards"], "the observer"),
]
CW, CY, CH = 208, 128, 128
for i, (name, role, lines, human) in enumerate(STOPS):
    x = 40 + i * (CW + 16)
    fig.card(x, CY, CW, CH, color=role)
    fig.text(x + 16, CY + 28, name, "head", color=role)
    for k, s in enumerate(lines):
        fig.text(x + 16, CY + 56 + 20 * k, s, "label")
    fig.text(x + 16, CY + 108, "human:", "note")
    fig.text(x + 72, CY + 108, human, "label", bold=True)

# one agent, five actions, each placed on its own stop
fig.text(40, 288, "One coding agent: the stop is chosen for each action", "head")
rows = [
    ["action", "its stop", "why"],
    ["read the logs", "autonomous", "changes nothing"],
    ["run the tests", "autonomous", "changes nothing outside its own copy"],
    ["edit its own working copy", "autonomous", "reversible: a checkpoint undoes it"],
    ["open a pull request", "approve", "visible: others see it before it can be undone"],
    ["deploy to production", "approve", "irreversible: users have met it already"],
]
fig.table(40, 304, rows, [272, 176, 432], row_h=28, highlight_row={4: "gate", 5: "gate"})

fig.caption("One stop for the whole agent wastes attention on safe actions, or lets the dangerous ones through.")
fig.write()
