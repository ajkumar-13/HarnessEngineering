"""A meter for the cost and the time of one recorded run, and the cost per successful run.

The recorded run is the running example of the series, with illustrative sizes: twelve requests of 6,000 + 3,100 (n - 1)
input tokens and 600 output tokens each, two seconds for the model and one for the tool per turn. The script writes it
to a temporary file, one line of JSON per call with the `usage` fields of the Anthropic Messages API, and reads it
back, as you would read the log of a harness. Prices are those of Claude Sonnet 4.6, checked on 24 December 2026.

What to look for:
  - The three input fields have three prices. `input_tokens` alone is not the whole request.
  - The meter knows the usage of each call in advance, because the run is recorded. A live guard has to estimate it.
  - `CostMeter` is the meter of the project in post 26, here called the companion. It runs on the same calls,
    unchanged. It leaves out the extra price of cache writes, and it stops only when the ceiling has been reached.
  - In the last table, the harness with the dearer run has the cheaper result. Both harnesses are illustrative.
"""
import json
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "26-capstone-coding-agent" / "snippets" / "project" / "coding-agent" / "src"))
from coding_agent.cost import CostMeter  # noqa: E402

FIRST, GROWTH, OUTPUT = 6_000, 3_100, 600   # the running example's sizes, illustrative

# Prices of Claude Sonnet 4.6 (Anthropic's pricing page, checked on 24 December 2026).
IN_PRICE, OUT_PRICE = 3.00 / 1e6, 15.00 / 1e6   # dollars per input and per output token
READ, WRITE = 0.1, {"5m": 1.25, "1h": 2.0}        # multiples of the input price


def meter_run(calls, budget_usd=None, ttl="5m"):
    cost = seconds = 0.0
    for i, u in enumerate(calls):            # u: one call's provider-reported usage
        step = (u["input_tokens"] * IN_PRICE
                + u["cache_creation_input_tokens"] * IN_PRICE * WRITE[ttl]
                + u["cache_read_input_tokens"] * IN_PRICE * READ
                + u["output_tokens"] * OUT_PRICE)
        if budget_usd is not None and cost + step > budget_usd:
            return cost, seconds, f"budget: refused iteration {i + 1}"
        cost, seconds = cost + step, seconds + u["model_seconds"] + u["tool_seconds"]
    return cost, seconds, "completed"


def capture(n, cached=True):
    """The usage of each call in a run of n turns, with a breakpoint at the end of every request or without a cache."""
    calls, prev = [], 0
    for i in range(n):
        sent = FIRST + GROWTH * i
        read, write = (prev, sent - prev) if cached else (0, 0)
        calls.append({"input_tokens": sent - read - write, "cache_creation_input_tokens": write,
                      "cache_read_input_tokens": read, "output_tokens": OUTPUT,
                      "model_seconds": 2.0, "tool_seconds": 1.0})
        prev = sent
    return calls


def round_trip(calls):
    """Write the calls to a file, one line of JSON each, and read them back."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "run.jsonl"
        path.write_text("".join(json.dumps(c) + "\n" for c in calls), encoding="utf-8")
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def companion(calls, budget_usd=None):
    """The CostMeter of post 26 on the same calls. It gets the whole input and the part read from the cache, and it
    asks before each turn whether the ceiling has been reached."""
    m = CostMeter(budget_usd=budget_usd)
    done = 0
    for u in calls:
        if m.over_budget():
            break
        total = u["input_tokens"] + u["cache_creation_input_tokens"] + u["cache_read_input_tokens"]
        m.add(input_tokens=total, cached_tokens=u["cache_read_input_tokens"], output_tokens=u["output_tokens"],
              seconds=u["model_seconds"] + u["tool_seconds"])
        done += 1
    return m.cost(), done


TEN_RUNS = [(7, True), (9, True), (12, False), (8, True), (12, False),
            (10, True), (6, True), (12, False), (11, True), (9, True)]   # (iterations, passed), illustrative

HARNESSES = {  # illustrative: checking every step costs B four more turns per run
    "A, no gate": {"iterations": 12, "first_pass": 0.48, "review_minutes": 18, "escape": 0.14},
    "B, gate on every step": {"iterations": 16, "first_pass": 0.84, "review_minutes": 6, "escape": 0.04},
}
REVIEW_PER_HOUR = 90.0   # an assumption: what an hour of review costs


def shipped(h):
    per_run = meter_run(capture(h["iterations"]))[0]
    per_accepted = per_run / h["first_pass"]
    review = h["review_minutes"] / 60 * REVIEW_PER_HOUR
    per_shipped = (per_accepted + review) / (1 - h["escape"])
    return per_run, per_accepted, review, per_shipped


def main():
    run = round_trip(capture(12))
    print(f"captured run: {len(run)} calls written as JSON lines and read back")
    for label, calls, ttl in (("no cache", round_trip(capture(12, cached=False)), "5m"),
                              ("rolling breakpoint, five-minute tier", run, "5m"),
                              ("rolling breakpoint, one-hour tier", run, "1h")):
        print("%-38s $%.4f  %.1fs  %s" % ((label,) + meter_run(calls, ttl=ttl)))
    print("%-38s $%.4f  %.1fs  %s" % (("ceiling $0.25, five-minute tier",) + meter_run(run, 0.25)))
    full, n = companion(run)
    capped, m = companion(run, budget_usd=0.25)
    print(f"companion CostMeter: ${full:.4f} for {n} calls (fresh input at 1.0x, no write premium)")
    print(f"companion with budget_usd=0.25: stops after {m} calls at ${capped:.4f} by its own count, "
          f"${meter_run(run[:m])[0]:.4f} at the write price")

    costs = [meter_run(capture(it))[0] for it, _ in TEN_RUNS]
    passed = sum(ok for _, ok in TEN_RUNS)
    win = [c for c, (_, ok) in zip(costs, TEN_RUNS) if ok]
    print(f"ten runs, {passed} passed: spend ${sum(costs):.3f}, ${sum(costs) / len(costs):.4f} per run, "
          f"${sum(costs) / passed:.4f} per successful run; a successful run alone averages ${sum(win) / passed:.4f}")
    print(f"{'harness':<24}{'per run':>9}{'per accepted':>14}{'review':>9}{'per shipped':>13}")
    rows = {k: shipped(h) for k, h in HARNESSES.items()}
    for k, (r, a, v, s) in rows.items():
        print(f"{k:<24}{'$%.3f' % r:>9}{'$%.3f' % a:>14}{'$%.2f' % v:>9}{'$%.2f' % s:>13}")
    (ra, _, _, sa), (rb, _, _, sb) = rows.values()
    print(f"B costs {rb / ra - 1:.0%} more per run and {sb / sa:.2f} times as much per unit shipped")

    assert round(meter_run(run)[0], 4) == 0.3293 and meter_run(run, 0.25)[2] == "budget: refused iteration 10"


if __name__ == "__main__":
    main()
