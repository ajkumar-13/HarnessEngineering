"""Four awkward cases for the tracer in trace_loop.py and the lookup in replay.py, and what each one leaves behind.

1. A process that is killed. We copy the span file in the middle of a tool call: that copy is what would be on
   disk if the process died at that moment. Look for the root span.
2. Secrets in places that `redact` does not look at.
3. A recording that holds the same call twice, with a different result each time. Look at the first answer.
4. A sub-agent on a machine whose clock is 4 seconds behind. Sorted by start time, it comes before its parent.

Keys, passwords and names are made up. Nothing touches the network.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from replay import replay_tool  # noqa: E402
from trace_loop import READ, Clock, Tool, Tracer, redact, scripted, traced_run, traced_tool  # noqa: E402


def killed(folder):
    """Return the spans that are on disk while the third tool call is still running."""
    path, seen = folder / "spans.jsonl", []
    clock = Clock()
    tracer = Tracer(path, clock)

    def read(args):
        seen.append(path.read_text(encoding="utf-8"))      # what a kill at this moment would leave
        return f"part {len(seen)} of the file"

    tool = traced_tool(Tool("read_file", "Read a file.", read), tracer, clock, folder)
    traced_run(tracer, clock, scripted([READ] * 3 + ["done"]), [tool], "killed", no_progress_window=9)
    return [json.loads(line) for line in seen[2].splitlines()]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        spans = killed(Path(tmp))
    ids = {s["span_id"] for s in spans}
    orphans = [s["name"] for s in spans if s["parent_id"] not in ids]
    print("1. killed in the middle of the third tool call")
    print(f"   on disk: {len(spans)} spans; root span: {'yes' if 'agent.run' in {s['name'] for s in spans} else 'none'}; "
          f"spans whose parent is missing: {len(orphans)}")

    print("2. what redact() does with a secret")
    for where, args in [("an sk- key in a string", {"command": "curl -H 'Bearer sk-live-4f9a2c71' example.com"}),
                        ("the same key, nested", {"headers": {"auth": "Bearer sk-live-4f9a2c71"}}),
                        ("a password in an address", {"command": "psql postgres://app:hunter2@db/shop"}),
                        ("a customer's name", {"query": "orders of Anna Example"})]:
        left = redact(args)
        print(f"   {where:<26}{'removed' if '[redacted]' in left else 'STILL THERE':<13}{left}")

    recording = [("run_tests", {}, "1 failed, 41 passed"), ("edit", {"path": "src/parser.py"}, "edited"),
                 ("run_tests", {}, "42 passed")]
    keyed = {json.dumps([n, a], sort_keys=True): r for n, a, r in recording}
    print("3. the tests ran twice; the lookup by signature answers")
    for name, args, was in recording:
        print(f"   {name:<10} recorded: {was:<21} replayed: {replay_tool(keyed, name, args)[0]}")

    spans = [("agent.run", "a", None, 100.0), ("iteration 3", "b", "a", 103.0), ("subagent.run", "c", "b", 103.5 - 4.0)]
    print("4. the sub-agent's clock is 4 seconds behind")
    print("   by start time: " + ", ".join(name for name, _, _, _ in sorted(spans, key=lambda s: s[3])))
    order, parent = [], None
    while (child := next((s for s in spans if s[2] == parent), None)) is not None:
        order.append(child[0])
        parent = child[1]
    print("   by parent id:  " + ", ".join(order))


if __name__ == "__main__":
    main()
