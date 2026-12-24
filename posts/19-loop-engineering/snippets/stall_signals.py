"""Post 19: what you compare decides which stall you notice.

Four scripted traces, three signals. For each turn we keep the tool call that the agent made, a hash of the files
afterwards, and the number of failing tests. A detector fires when the last three values of its signal are the same.
Read the output row by row: each signal misses a stall that the next one finds. The traces are invented, and the
signature function comes unchanged from the project of post 03.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "posts" / "03-the-agent-loop" / "snippets" / "project" / "agent-loop" / "src"))
from agent_loop import ToolUse  # noqa: E402
from agent_loop.loop import _signature  # noqa: E402

WINDOW = 3


def tree(files):
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()[:12]


def turn(name, args, files, failing):
    return {"sig": _signature([ToolUse("tu", name, args)]), "effect": tree(files), "score": failing}


def stalled_at(trace, key):
    """The turn on which the last WINDOW values of `key` are first all equal, or None."""
    for t in range(WINDOW, len(trace) + 1):
        if len({turn[key] for turn in trace[t - WINDOW:t]}) == 1:
            return t
    return None


SRC = {"parser.py": "v1"}
TRACES = {
    "doom loop: the same call": [turn("run_tests", {"path": "tests/"}, SRC, 3) for _ in range(6)],
    "wandering: new calls, no edits": [turn("read_file", {"path": p}, SRC, 3)
                                       for p in ("a.py", "b.py", "c.py", "d.py", "e.py", "f.py")],
    "busy edits, no closer": [turn("edit_file", {"path": "parser.py", "rev": k}, {"parser.py": f"v{k}"}, 3)
                              for k in range(2, 8)],
    "healthy: tests 3, 2, 1, 0": [turn("edit_file", {"path": "parser.py", "rev": k}, {"parser.py": f"v{k}"}, f)
                                  for k, f in zip(range(2, 6), (3, 2, 1, 0))],
}
SIGNALS = [("sig", "signature"), ("effect", "effect on disk"), ("score", "verifier score")]

if __name__ == "__main__":
    print(f"{'trace':32}" + "".join(f"{label:>16}" for _, label in SIGNALS))
    for name, trace in TRACES.items():
        cells = []
        for key, _ in SIGNALS:
            t = stalled_at(trace, key)
            cells.append(f"turn {t}" if t else "never")
        print(f"{name:32}" + "".join(f"{c:>16}" for c in cells))
