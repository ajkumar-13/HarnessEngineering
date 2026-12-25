"""What one run of the agent loop costs, paid for in three ways.

The run is the running example of the series. Its sizes are illustrative: the first request sends 6,000 input tokens,
and each turn adds about 600 tokens of output and 2,500 of tool result. So request n sends 6,000 + 3,100 (n - 1)
tokens. Prices are Anthropic's for Claude Sonnet 5.6, checked on 25 December 2026.

  uncached     every input token at the normal price
  static head  5,000 tokens of tools and system prompt are stored once at 1.25 times the price and then read at 0.05;
               the rest of each request costs the normal price
  rolling      the cache breakpoint moves to the end of each request, so everything that the previous request sent is
               read at 0.05 times the price, and only what is new is stored, at 1.25

What to look for: from 12 to 40 turns the uncached bill grows far faster than the number of turns, and the rolling one
does not. The last lines price single things: one long explanation and one large log. The script price_by_model.py
moves single turns to another model.
"""
INPUT_PRICE, OUTPUT_PRICE = 2.00 / 1e6, 10.00 / 1e6      # dollars per token (pricing page, 25 December 2026)
WRITE, READ = 1.25, 0.05                                 # five-minute cache, multiples of the input price
FIRST, GROWTH, OUTPUT, HEAD = 6_000, 3_100, 600, 5_000   # tokens, illustrative
MODEL_SECONDS, TOOL_SECONDS = 2.0, 1.0                    # per iteration, illustrative


def requests(n):
    """Input tokens sent by each of n requests."""
    return [FIRST + GROWTH * i for i in range(n)]


def iteration_costs(n, mode):
    """Dollars for each of n iterations, input and output, under one way of paying."""
    costs, prev = [], 0
    for i, sent in enumerate(requests(n)):
        if mode == "uncached":
            dollars = sent * INPUT_PRICE
        elif mode == "static head":
            head = HEAD * INPUT_PRICE * (WRITE if i == 0 else READ)
            dollars = head + (sent - HEAD) * INPUT_PRICE
        elif mode == "rolling":
            dollars = (prev * READ + (sent - prev) * WRITE) * INPUT_PRICE
        else:
            raise ValueError(mode)
        costs.append(dollars + OUTPUT * OUTPUT_PRICE)
        prev = sent
    return costs


def run_cost(n, mode):
    return sum(iteration_costs(n, mode))


def cumulative(n, mode):
    """Dollars spent after each iteration. The first figure of the post draws these values."""
    total, out = 0.0, []
    for c in iteration_costs(n, mode):
        total += c
        out.append(total)
    return out


def main():
    for n in (12, 40):
        sent = requests(n)
        print(f"{n} iterations: last request {sent[-1]:,} tokens; input {sum(sent):,}, of which "
              f"{sum(sent[:-1]):,} already sent the turn before; output {n * OUTPUT:,}")
        for mode in ("uncached", "static head", "rolling"):
            print(f"  {mode:<12} ${run_cost(n, mode):.3f}")
    u12, r12, u40, r40 = (run_cost(n, m) for n in (12, 40) for m in ("uncached", "rolling"))
    print(f"growth from 12 to 40 iterations: uncached {u40 / u12:.1f}x, rolling {r40 / r12:.1f}x, "
          f"uncached per iteration {(u40 / 40) / (u12 / 12):.1f}x")
    print(f"saved by the rolling breakpoint: {1 - r12 / u12:.0%} at 12 iterations, {1 - r40 / u40:.0%} at 40; "
          f"by the static head: {1 - run_cost(12, 'static head') / u12:.0%} at 12")
    print(f"input side only at 12 iterations: rolling ${r12 - 12 * OUTPUT * OUTPUT_PRICE:.3f}, "
          f"uncached ${u12 - 12 * OUTPUT * OUTPUT_PRICE:.3f}")

    unc, rol = iteration_costs(12, "uncached"), iteration_costs(12, "rolling")
    print(f"one iteration: uncached ${unc[0]:.3f} first, ${unc[-1]:.3f} twelfth; "
          f"rolling ${rol[0]:.4f} first, ${rol[-1]:.4f} twelfth")
    print(f"a 600-token narration at iteration 3: ${600 * OUTPUT_PRICE:.3f} to generate, "
          f"{600 * 9:,} tokens re-read on 9 later turns, ${600 * 9 * INPUT_PRICE:.4f} uncached")
    log = 12_000
    print(f"a 12,000-token test log at iteration 3, in requests 4 to 12: {log * 9:,} input tokens, "
          f"${log * 9 * INPUT_PRICE:.3f} uncached ({log * 9 * INPUT_PRICE / u12:.0%} of the run), "
          f"${(log * WRITE + log * 8 * READ) * INPUT_PRICE:.3f} on a rolling breakpoint")
    sent = requests(12)
    print(f"latency: 12 iterations of {MODEL_SECONDS:.0f} s model and {TOOL_SECONDS:.0f} s tool is "
          f"{12 * (MODEL_SECONDS + TOOL_SECONDS):.0f} s; at iteration 12 a warm cache leaves "
          f"{GROWTH:,} of {sent[-1]:,} tokens to prefill")

    if (FIRST, GROWTH, OUTPUT, HEAD) != (6_000, 3_100, 600, 5_000):
        return                                  # other sizes: the values below do not apply
    assert [round(run_cost(12, m), 3) for m in ("uncached", "static head", "rolling")] == [0.625, 0.523, 0.196]
    assert (round(u40, 2), round(r40, 2)) == (5.56, 0.81)


if __name__ == "__main__":
    main()
