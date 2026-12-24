"""What the demo's bill consists of, and what the project's meter leaves out.

The prices are those of Claude Sonnet 4.6 (Anthropic's pricing page, checked on 24 December 2026): 3 dollars per
million input tokens, 15 for output, 0.1 times the input price for a cache read, 1.25 times for a cache write that
lasts five minutes. CostMeter uses the first three and has no price for a write.

An attempt sends 2,000 input tokens, 1,500 of them a prefix that can be cached, and gets 300 back. These are the
default sizes in the project's driver, and they are illustrative, as are the two larger runs.

What to look for in the output: the last row. If every attempt comes too late for the cache, caching costs more than
no cache at all.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "26-capstone-coding-agent" / "snippets" / "project" / "coding-agent" / "src"))
from coding_agent import CostMeter  # noqa: E402

RATES = {"input": 3.00, "output": 15.00, "cache_read": 0.1, "cache_write_5m": 1.25}   # $ per million; multipliers
ATTEMPTS = 3


def meter(inp, cached, out, attempts=ATTEMPTS):
    """The project's own meter, fed with `attempts` attempts of the same size."""
    m = CostMeter(input_price=RATES["input"], output_price=RATES["output"], cache_discount=RATES["cache_read"])
    for _ in range(attempts):
        m.add(input_tokens=inp, cached_tokens=cached, output_tokens=out)
    return m


def uncached(inp, out, attempts=ATTEMPTS):
    return attempts * (inp * RATES["input"] + out * RATES["output"]) / 1e6


def with_writes(inp, cached, out, writes, attempts=ATTEMPTS):
    """The same attempts, but `writes` of them store the prefix at 1.25 times the price, and the rest read it."""
    fresh = (inp - cached) * RATES["input"]
    write = cached * RATES["input"] * RATES["cache_write_5m"]
    read = cached * RATES["input"] * RATES["cache_read"]
    return (attempts * (fresh + out * RATES["output"]) + writes * write + (attempts - writes) * read) / 1e6


def main():
    demo = meter(2000, 1500, 300)
    print(f"the demo, as the meter prices it: ${demo.cost():.4f} for {demo.input_tokens} in "
          f"({demo.cached_tokens} cached), {demo.output_tokens} out")
    share = demo.cached_tokens / demo.input_tokens
    out_dollars = demo.output_tokens * RATES["output"] / 1e6
    tokens = demo.input_tokens + demo.output_tokens
    print(f"cached share of input: {share:.0%}; output: {demo.output_tokens / tokens:.0%} of the tokens, "
          f"${out_dollars:.4f} = {out_dollars / demo.cost():.0%} of the money")
    print()
    print("run shape (3 attempts)          input : output       75% cached   no cache   penalty")
    for label, inp, out in (("the demo, generation-heavy", 2000, 300),
                            ("a context-heavy task", 4000, 400),
                            ("a long-horizon re-read", 8000, 400)):
        cached = inp * 3 // 4
        m = meter(inp, cached, out)
        u = uncached(inp, out)
        print(f"  {label:<29} {ATTEMPTS * inp:>6,} : {ATTEMPTS * out:<6,} ({ATTEMPTS * inp / (ATTEMPTS * out):4.1f} to 1)"
              f"   ${m.cost():.4f}     ${u:.4f}    {u / m.cost():.2f}x")
    print()
    print("the write side the meter omits (the demo's attempts, five-minute tier)")
    rows = (("as metered: every attempt reads", None),
            ("one write, then reads within five minutes", 1),
            ("a write every attempt, each more than five minutes apart", ATTEMPTS))
    u = uncached(2000, 300)
    for label, writes in rows:
        c = demo.cost() if writes is None else with_writes(2000, 1500, 300, writes)
        print(f"  {label:<57} ${c:.4f}  ({c / u - 1:+.0%} against no cache, ${u:.4f})")


if __name__ == "__main__":
    main()
