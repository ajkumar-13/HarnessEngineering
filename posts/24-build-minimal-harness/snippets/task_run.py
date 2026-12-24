"""The demo of Build #1, one line for each step, and then the same script without the gate.

The first run is the project's own demo, which the output calls "the companion's demo". The second run gives the same
scripted model, task and tools to a harness without a verifier. The token counts are set by hand in the demo.

What to look for: iteration 2, where the model says "done" and the harness disagrees, and the word "verified" in the
run that nobody has verified.
"""
import contextlib
import io
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "24-build-minimal-harness" / "snippets" / "project" / "minimal-harness" / "src"))
import minimal_harness.__main__ as demo  # noqa: E402

REAL_RUN = demo.run


def run_demo(**override):
    """Call the demo's main(); return the Result its run() produced and the file it left."""
    captured = {}

    def recording_run(*args, **kwargs):
        kwargs.update(override)
        captured["result"] = REAL_RUN(*args, **kwargs)
        captured["workspace"] = kwargs["workspace"]
        return captured["result"]

    demo.run = recording_run
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            demo.main()
    finally:
        demo.run = REAL_RUN
    return captured["result"], captured["workspace"]


def body_line(source):
    """The return line of the function the agent wrote."""
    return next(line.strip() for line in source.splitlines() if line.strip().startswith("return"))


def iterations(result):
    """One row per model call: what the model did, and what the harness did with it."""
    rows, messages = [], result.transcript[1:]
    for i, msg in enumerate(messages):
        if msg["role"] != "assistant":
            continue
        calls = [b for b in msg["content"] if b["type"] == "tool_use"]
        after = messages[i + 1]["content"] if i + 1 < len(messages) else None
        if calls:
            call = calls[0]
            did = f"{call['name']} {call['input']['path']}: {body_line(call['input']['content'])}"
            seen = after[0]["content"]
        else:
            did = "final answer"
            seen = after if isinstance(after, str) else "the gate passes and run() returns"
        rows.append((did, seen))
    return rows


def main():
    gated, ws = run_demo()
    print("the companion's demo, with the palindrome gate:")
    for n, (did, seen) in enumerate(iterations(gated), 1):
        print(f"  iteration {n}  model: {did}")
        print(f"               harness: {seen}")
    print(f"  stop_reason {gated.stop_reason.value}, verified {gated.verified}, "
          f"iterations {gated.iterations}, tokens_used {gated.tokens_used}")

    bare, ws_bare = run_demo(verify=None)
    print("\nthe same model and script, two harnesses:")
    for name, r, w in (("verify=None", bare, ws_bare), ("palindrome gate", gated, ws)):
        print(f"  {name:16} {r.stop_reason.value}, verified {r.verified}, {r.iterations} iterations, "
              f"{r.tokens_used} tokens, leaves: {body_line(w.files['solution.py'])}")
    return dict(gated=gated, bare=bare, rows=iterations(gated),
                files=(body_line(ws_bare.files["solution.py"]), body_line(ws.files["solution.py"])))


if __name__ == "__main__":
    main()
