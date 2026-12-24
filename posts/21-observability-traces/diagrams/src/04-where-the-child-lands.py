"""Post 21, section 6: where a sub-agent's span lands, for four ways of handing over the trace header.

Computed: the script imports the post's trace_context.py, launches the child process in the same four ways as that
snippet, and draws each child under the parent that it reports. Roles: the parent's spans neutral, the child's span
orange, red where the tree says something wrong, green for the span link.
"""
import importlib.util
import random
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Users\admin\Desktop\series-standard\tools")
from figkit import Box, Figure  # noqa: E402

POST = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("trace_context", POST / "snippets" / "trace_context.py")
snip = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snip)
BODY = (POST / "index.md").read_text(encoding="utf-8")

rng = random.Random(21)
trace_id = f"{rng.getrandbits(128):032x}"
SPANS = {name: f"{rng.getrandbits(64):016x}" for name in ("agent.run", "iteration 1", "iteration 2", "iteration 3")}
NAMES = {v: k for k, v in SPANS.items()}
now = snip.make_traceparent(trace_id, SPANS["iteration 3"])
early = snip.make_traceparent(trace_id, SPANS["iteration 1"])
CASES = [("built at launch", {"TRACEPARENT": now}, "iteration 3", None),
         ("no header", {}, None, None),
         ("built at start-up", {"TRACEPARENT": early}, "iteration 1", None),
         ("queued, with a link", {"TRACELINK": now}, None, "iteration 3")]
for seed, (_, env, parent, link) in enumerate(CASES, 1):
    child = snip.launch(env, seed)
    assert NAMES.get(child["parent_id"]) == parent, child
    assert (NAMES[child["links"][0]["span_id"]] if child["links"] else None) == link, child
for phrase in ["subagent.run hangs under iteration 3", "the child hangs under iteration 1, in red",
               "a dashed link back to iteration 3"]:
    assert phrase in BODY, phrase

fig = Figure(
    "04-where-the-child-lands", "Where the child's span lands depends on the header",
    "Four small trees of spans, each with a root agent.run and iterations 1 to 3; the sub-agent is always launched from "
    "iteration 3. Header built at launch: subagent.run is a child of iteration 3. No header: subagent.run is a root of "
    "its own, unconnected, in red. Header built at start-up: subagent.run is a child of iteration 1, in red. Queued, "
    "with a link: subagent.run is a root of its own, with a dashed link back to iteration 3.",
    subtitle="Computed by trace_context.py. The sub-agent is always launched from iteration 3.")

BW, BH, STEP, INDENT = 136, 32, 44, 20
VERDICT = ["right", "wrong: no connection", "wrong: too early in the run", "right for queued work"]


def span_box(x, y, name, role):
    box = Box(x, y, BW, BH)
    fig.fill(box, f"{role}-soft")
    fig.outline(box, {"neutral": "border"}.get(role, role), width=1.5 if role == "error" else 1)
    fig.text(x + 12, y + 21, name, "code")
    return box


def hang(parent, child):
    x = parent.x + 8
    fig.edge((x, parent.y + BH), (x, child.y + BH // 2), color="ink-muted", width=1)
    fig.edge((x, child.y + BH // 2), (child.x, child.y + BH // 2), color="ink-muted", width=1)


for panel, (title, _, parent, link), verdict in zip(fig.row(4), CASES, VERDICT):
    bad = verdict.startswith("wrong")
    body = fig.panel(panel, title)
    y = body.y + 8
    root = span_box(body.x, y, "agent.run", "neutral")
    boxes = {}
    for k in (1, 2, 3):
        y += STEP
        name = f"iteration {k}"
        boxes[name] = span_box(body.x + INDENT, y, name, "neutral")
        hang(root, boxes[name])
        if name == parent:
            y += STEP
            hang(boxes[name], span_box(body.x + 2 * INDENT, y, "subagent.run", "error" if bad else "act"))
    if parent is None:
        y += STEP + 24
        child = span_box(body.x, y, "subagent.run", "error" if bad else "act")
        if link:
            fig.arrow((child.x + BW - 24, child.y), (child.x + BW - 24, boxes[link].y + BH), color="state", dash="proj")
            fig.text(child.x + BW - 12, child.y - 14, "link", "note", color="state-ink")
    fig.text(body.x, body.y + 300, verdict, "note", color="error-ink" if bad else None)

fig.write()
