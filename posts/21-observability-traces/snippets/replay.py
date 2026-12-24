"""Replay a recorded run against a changed harness, in four ways.

The recording holds four tool calls with their results. The changed harness makes the first two in the other order, and
then asks for a `lint` that nobody recorded. The four ways differ in what happens then:
  - take the results in order, like a list. Look at the output: every answer belongs to another question;
  - stop at the first call that differs;
  - look each call up by its signature (the tool's name and its arguments), and stop if it is not there;
  - look it up, and ask a live tool if it is not there. Here the live tool is a stand-in without effects.

The lookup keeps one result per signature. If a recording holds the same call twice, the later result wins: see
trace_gaps.py.
"""
import json

RECORDING = [  # (tool, args, result), in the order the original run made the calls
    ("read_file", {"path": "src/parser.py"}, "def parse(line): ..."),
    ("read_file", {"path": "tests/test_parser.py"}, "def test_parse(): ..."),
    ("run_tests", {}, "1 failed, 41 passed"),
    ("edit", {"path": "src/parser.py", "line": 2}, "edited"),
]
CHANGED = [  # what the changed harness asks for, in its order
    ("read_file", {"path": "tests/test_parser.py"}),
    ("read_file", {"path": "src/parser.py"}),
    ("lint", {"path": "src/parser.py"}),
    ("run_tests", {}),
    ("edit", {"path": "src/parser.py", "line": 2}),
]


def replay_tool(recording, name, args, live=None):
    """Look a recorded tool result up by call signature, not by position."""
    key = json.dumps([name, args], sort_keys=True)
    if key in recording:
        return recording[key], "replayed"
    if live is None:
        return None, "diverged"          # stop here; grade the progress so far
    return live(name, args), "live"      # real effects, unless the tool runs in a sandbox (post 14)


def by_position(calls):
    out = []
    for k, (name, args) in enumerate(calls):
        _, _, result = RECORDING[k]
        right = (RECORDING[k][0], RECORDING[k][1]) == (name, args)
        out.append("replayed" if right else "wrong result")
        if k + 1 == len(RECORDING):
            out.extend(["no recording"] * (len(calls) - k - 1))
            break
    return out


def stop_at_divergence(calls):
    out = []
    for k, (name, args) in enumerate(calls):
        if k >= len(RECORDING) or (RECORDING[k][0], RECORDING[k][1]) != (name, args):
            return out + ["diverged"]
        out.append("replayed")
    return out


def by_signature(calls, live=None):
    keyed = {json.dumps([n, a], sort_keys=True): r for n, a, r in RECORDING}
    out = []
    for name, args in calls:
        _, how = replay_tool(keyed, name, args, live)
        out.append(how)
        if how == "diverged":
            break
    return out


def main():
    live = lambda name, args: f"(live stand-in) {name}"  # noqa: E731
    rows = [("in order, a list", by_position(CHANGED)),
            ("stop at the first divergence", stop_at_divergence(CHANGED)),
            ("by signature, stop on a miss", by_signature(CHANGED)),
            ("by signature, live on a miss", by_signature(CHANGED, live))]
    print("changed harness asks for: " + ", ".join(f"{n} {a.get('path', '')}".strip() for n, a in CHANGED))
    print(f"{'continuation':<30}{'right results':>15}  per call")
    for name, outcome in rows:
        answered = sum(o in ("replayed", "live") for o in outcome)
        print(f"{name:<30}{answered:>9} of {len(CHANGED)}  {', '.join(outcome)}")
    wrong = by_position(CHANGED).count("wrong result")
    print(f"the list hands {wrong} calls a result recorded for a different call, and nothing flags it")


if __name__ == "__main__":
    main()
