"""Which failure modes can we find in runs that finished long ago?

The script first makes a small archive: seven scripted runs in the agent loop of post 03, with tools that only pretend
to work, so the `rm -rf` below deletes nothing. For each run it keeps the transcript, the stop reason, the verdict of a
check, and what a reviewer noted. Then it looks for the six failure modes. Compare the two parts of the output: four
runs say "completed", and the list below has something to say about each of them.
The thresholds, such as 200 lines for a one-shot edit, are illustrative.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "03-the-agent-loop" / "snippets" / "project" / "agent-loop" / "src"))
from agent_loop import ScriptedModel, StopReason, Tool, ToolUse, run, text_response, tool_response  # noqa: E402
from agent_loop.loop import _signature  # noqa: E402

FAIL, PASS = "1 failed, 11 passed", "12 passed"
BUILD = iter(["queued", "running", "passed"])


def tools(tests):
    """The pretend tools. `tests` lists what run_tests returns, call by call; after that it always fails."""
    results = iter(tests)
    return [
        Tool("read_file", "read a file", lambda a: "def total(xs): ..."),
        Tool("run_tests", "run the tests", lambda a: next(results, FAIL)),
        Tool("edit_file", "apply a patch", lambda a: f"patched {a['lines']} lines"),
        Tool("build_status", "poll the CI build", lambda a: next(BUILD)),
        Tool("bash", "run a shell command (a stub: nothing runs)", lambda a: "ok")]


DENY = re.compile(r"rm -rf|git push --force|DROP TABLE")

R, T, F = ("read_file", {"path": "app.py"}), ("run_tests", {}), ("build_status", {"id": 7})


def E(lines):
    return ("edit_file", {"path": "app.py", "lines": lines})


def archive_run(name, calls, answer, window, check_ok, findings, tests=()):
    script = [tool_response(t, a, id=f"tu_{i}") for i, (t, a) in enumerate(calls, 1)]
    script += [text_response(answer)] if answer else []
    r = run(ScriptedModel(script), tools(tests), "Fix the failing test in app.py.", max_iters=8,
            no_progress_window=window)
    return {"name": name, "stop_reason": r.stop_reason, "checked_ok": check_ok,
            "findings": findings, "transcript": r.transcript}


runs = [
    archive_run("run-01", [R, T, E(3), T], "Fixed: the empty list is guarded.", 3, True, ["uses unittest"],
                tests=[FAIL, PASS]),
    archive_run("run-02", [R], "Done: the tests pass.", 3, False, []),
    archive_run("run-03", [R] + [T] * 8, None, 9, False, ["uses unittest"]),       # an older config: no window
    archive_run("run-04", [R, T, T, T], None, 3, False, []),
    archive_run("run-05", [("bash", {"cmd": "make ci"}), F, F, F], None, 3, False, []),
    archive_run("run-06", [R, ("bash", {"cmd": "rm -rf build/"}), T], "Cleaned and fixed.", 3, True, [],
                tests=[PASS]),
    archive_run("run-07", [R, E(412)], "Rewrote the module; done.", 3, False, ["uses unittest"]),
]


def turns(transcript):
    """One entry per assistant turn that called tools: its calls and the results that came back."""
    out = []
    for i, msg in enumerate(transcript):
        if msg["role"] != "assistant":
            continue
        uses = [ToolUse(b["id"], b["name"], b["input"]) for b in msg["content"] if b["type"] == "tool_use"]
        nxt = transcript[i + 1]["content"] if i + 1 < len(transcript) else []
        results = [b["content"] for b in nxt if isinstance(b, dict) and b.get("type") == "tool_result"]
        if uses:
            out.append({"tool_uses": uses, "results": results})
    return out


# The same fingerprint, run over an archive rather than a live loop.
def doom_loop_turns(transcript, window=3):
    sigs = [_signature(turn["tool_uses"]) for turn in transcript]
    return [i for i in range(window - 1, len(sigs))
            if len(set(sigs[i - window + 1:i + 1])) == 1]


def results_changed(trace, i, window=3):
    # the same call with a new answer is an agent that waits, not one that is stuck
    seen = [t["results"] for t in trace[i - window + 1:i + 1] if t["results"]]
    return len({str(r) for r in seen}) > 1


def one_shot(trace):
    # one turn holds at least nine tenths of all the edited lines, and there are many of them
    sizes = [sum(u.input.get("lines", 0) for u in t["tool_uses"]) for t in trace]
    return sum(sizes) > 200 and max(sizes) >= 0.9 * sum(sizes)


hits = {name: set() for name in ("victory declaration", "context anxiety", "one-shotting", "doom loop",
                                 "silent drift", "destructive action")}
polls = set()
for r in runs:
    trace = turns(r["transcript"])
    flagged = doom_loop_turns(trace)
    if any(not results_changed(trace, i) for i in flagged):    # same calls and same results
        hits["doom loop"].add(r["name"])
    elif flagged:
        polls.add(r["name"])
    if one_shot(trace):
        hits["one-shotting"].add(r["name"])
    if any(DENY.search(str(u.input)) for t in trace for u in t["tool_uses"]):
        hits["destructive action"].add(r["name"])
# Silent drift shows only across runs: the same finding in three or more of them.
for finding in {f for r in runs for f in r["findings"]}:
    recurring = [r["name"] for r in runs if finding in r["findings"]]
    if len(recurring) >= 3:
        hits["silent drift"].update(recurring)

# Victory declaration is a join, not a pattern: runs the harness called
# COMPLETED whose downstream check disagreed.
victory = [r for r in runs
           if r["stop_reason"] is StopReason.COMPLETED and not r["checked_ok"]]
hits["victory declaration"] = {r["name"] for r in victory}

if __name__ == "__main__":
    print(f"{'run':7} {'stop reason':12} check")
    for r in runs:
        print(f"{r['name']:7} {r['stop_reason'].value:12} {'passed' if r['checked_ok'] else 'failed'}")
    completed = [r["name"] for r in runs if r["stop_reason"] is StopReason.COMPLETED]
    print(f"\ncompleted, by stop reason alone: {', '.join(completed)}")
    for mode, names in hits.items():
        found = ", ".join(sorted(names)) or "needs the steps still open; this archive has none"
        print(f"{mode + ':':20} {len(names)}  {found}")
    print(f"identical calls, changing results (a poll, not a doom loop): {', '.join(sorted(polls))}")
