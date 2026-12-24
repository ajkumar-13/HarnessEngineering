"""Post 19: inputs that the other three scripts of this post were not built for.

The simple loop, the controller and the stall signals are imported unchanged. Each meets one awkward case: a reply
longer than expected, two exits true at once, a reply that gets lost, an agent that goes back and forth, a check that
crashes, a damaged handoff, and two loops that draw on one budget. Look for the lines in which a wrong result arrives
without any error message. Everything is scripted: no model, no network, and the token sizes are illustrative.
"""
import sys
import tempfile
import threading
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from layered_loop import (BUDGET, DEFAULT_TOOLS, MODULES, BudgetReserve, Controlled, Flaky, ScriptedModel,  # noqa: E402
                          handoff_text, migrated, read_handoff, request_size, run, script, write_handoff)
from run_loop import run_loop, scripted  # noqa: E402
from stall_signals import stalled_at, turn  # noqa: E402

TASK = "Migrate the modules."


def controlled(model, budget=BUDGET):
    """Post 03's loop under the controller, with a ceiling of our choice."""
    ctl = Controlled(model, budget, base=0.0)
    try:
        return run(ctl, DEFAULT_TOOLS, TASK, max_iters=40).stop_reason.value, ctl
    except BudgetReserve:
        return "budget", ctl


def long_reply(room):
    """The model's tenth reply is 4,000 tokens long. `room` is what we keep free for a reply, before every call."""
    responses = script(MODULES, "done")
    responses[9].tokens += 4_000
    reason, ctl = controlled(ScriptedModel(responses), BUDGET - room)
    return f"{reason} after call {ctl.calls}, {ctl.spent:,} of {BUDGET:,} spent"


def two_exits():
    """The third step uses up the budget, and it is also the third step without any change."""
    step, meter = scripted([7] * 10, 50)
    reason, i = run_loop(step, lambda state: False, meter, token_budget=120)
    return f"{reason} at iteration {i}"


def lost_reply():
    """The provider works on call 4 three times. Two replies never arrive, and the controller cannot see their price."""
    model = Flaky(ScriptedModel(script(MODULES, "done")), {4: ["timeout", "timeout"]})
    _, ctl = controlled(model)
    worst = ctl.spent + len(ctl.retries) * request_size(4)
    return f"meter {ctl.spent:,}, up to {worst:,} on the bill"


def shown(t):
    return f"turn {t}" if t else "never"


BACK_AND_FORTH = [turn("edit_file", {"port": p}, {"server.cfg": p}, 3) for p in (8080, 8081) * 5]


def few_values(trace, key, window=6, most=2):
    """A wider look: the last `window` values hold at most `most` different ones."""
    for t in range(window, len(trace) + 1):
        if len({x[key] for x in trace[t - window:t]}) <= most:
            return t
    return None


def crashing_check():
    def goal_met(state):
        raise RuntimeError("the test database is down")
    step, meter = scripted(range(9), 50)
    try:
        return run_loop(step, goal_met, meter)
    except RuntimeError as err:
        return f"no stop reason, no handoff: {err}"


def silent_check():
    """This check swallows its own crash and returns no score, while the agent goes on working."""
    trace = [turn("edit_file", {"rev": k}, {"parser.py": k}, None) for k in range(6)]
    return f"no progress on {shown(stalled_at(trace, 'score'))}"


def handoffs():
    """Three bad handoffs: one cut off inside its Next line, one cut off before it, one that trusts an error message."""
    reason, ctl = controlled(ScriptedModel(script(MODULES, "done")))
    done = migrated(ctl.messages)
    text = handoff_text(done, [m for m in MODULES if m not in done], reason, ctl)
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "handoff.md"
        for cut in (text.index("m12") + 2, text.index("## Next")):
            write_handoff(path, text[:cut])
            out.append(read_handoff(path).get("Next", "field missing"))
    ctl.messages[2]["content"][0]["content"] = "error: disk full, could not migrate m01"
    out.append("m01 counted as done" if "m01" in migrated(ctl.messages) else "m01 still open")
    return out


def shared_pool(take_first):
    """40,000 tokens are left, and two loops want 30,000 each at the same moment."""
    left, lock, both_looked, sent = [40_000], threading.Lock(), threading.Barrier(2), []

    def loop():
        if take_first:                               # look and take in one step, which nobody can interrupt
            with lock:
                ok = left[0] >= 30_000
                left[0] -= 30_000 if ok else 0
        else:                                        # look first, pay after the call
            ok = left[0] >= 30_000
            both_looked.wait()
            with lock:
                left[0] -= 30_000 if ok else 0
        if ok:
            sent.append(30_000)

    threads = [threading.Thread(target=loop) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return f"{sum(sent):,} spent of 40,000"


if __name__ == "__main__":
    cut, lost, failed = handoffs()
    rows = [("long reply, only the request reserved", long_reply(0)),
            ("long reply, 4,000 reserved for it too", long_reply(4_000)),
            ("budget and stall in the same step", two_exits()),
            ("call 4 times out twice", lost_reply()),
            ("back and forth: signature", shown(stalled_at(BACK_AND_FORTH, "sig"))),
            ("back and forth: effect on disk", shown(stalled_at(BACK_AND_FORTH, "effect"))),
            ("back and forth: verifier score", shown(stalled_at(BACK_AND_FORTH, "score"))),
            ("back and forth: 2 values in 6 turns", shown(few_values(BACK_AND_FORTH, "effect"))),
            ("the check crashes", crashing_check()),
            ("the check returns nothing", silent_check()),
            ("handoff cut off inside Next", f"read without complaint: {cut}"),
            ("handoff cut off before Next", lost),
            ("a tool reported an error for m01", failed),
            ("two loops look, then spend", shared_pool(False)),
            ("two loops take before they call", shared_pool(True))]
    for label, result in rows:
        print(f"{label:39}{result}")
