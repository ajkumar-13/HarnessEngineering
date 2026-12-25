"""What the demo's bill consists of, and what the driver's fixed sizes leave out of it.

The prices are the defaults of the project's CostMeter, those of Claude Sonnet 5.6 (Anthropic's pricing page, checked
on 25 December 2026): 2 dollars per million input tokens, 10 for output, 0.05 times the input price for a cache read,
1.25 times for a cache write that lasts five minutes.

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

ATTEMPTS = 3


def meter(inp, prefix, out, writes=0):
    """The project's own meter after three attempts. `writes` of them store the prefix, and the rest read it."""
    m = CostMeter()
    for n in range(ATTEMPTS):
        stored = prefix if n < writes else 0
        m.add(input_tokens=inp - prefix, written_tokens=stored, cached_tokens=prefix - stored, output_tokens=out)
    return m


def main():
    demo = meter(2000, 1500, 300)
    inp = demo.input_tokens + demo.cached_tokens
    print(f"the demo, as the driver books it: ${demo.cost():.4f} for {demo.input_tokens} fresh in, "
          f"{demo.cached_tokens} read from the cache, {demo.output_tokens} out")
    out_dollars = demo.output_tokens * demo.output_price / 1e6
    print(f"cached share of input: {demo.cached_tokens / inp:.0%}; "
          f"output: {demo.output_tokens / (inp + demo.output_tokens):.0%} of the tokens, "
          f"${out_dollars:.4f} = {out_dollars / demo.cost():.0%} of the money")
    print()
    print("run shape (3 attempts)          input : output       75% cached   no cache   penalty")
    for label, inp, out in (("the demo, generation-heavy", 2000, 300),
                            ("a context-heavy task", 4000, 400),
                            ("a long-horizon re-read", 8000, 400)):
        c, u = meter(inp, inp * 3 // 4, out).cost(), meter(inp, 0, out).cost()
        print(f"  {label:<29} {ATTEMPTS * inp:>6,} : {ATTEMPTS * out:<6,} ({inp / out:4.1f} to 1)"
              f"   ${c:.4f}     ${u:.4f}    {u / c:.2f}x")
    print()
    print("what the driver leaves out: storing the prefix (the demo's attempts, for five minutes)")
    u = meter(2000, 0, 300).cost()
    for label, writes in (("as the driver books it: every attempt reads", 0),
                          ("one write, then reads within five minutes", 1),
                          ("a write every attempt, each more than five minutes apart", ATTEMPTS)):
        c = meter(2000, 1500, 300, writes).cost()
        print(f"  {label:<57} ${c:.4f}  ({c / u - 1:+.0%} against no cache, ${u:.4f})")


if __name__ == "__main__":
    main()
