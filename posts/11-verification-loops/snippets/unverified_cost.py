"""What does an error cost when nobody notices it until the end? (post 11)

The run is the example of post 23. It is illustrative and not measured: the first request sends 6,000 input tokens,
and each later one sends 3,100 more, because the model reads the whole history again. An error enters at iteration 2.
Without a gate it is found at the end, and all iterations from 2 on are lost. With a gate on every step only
iteration 2 is lost. The last two lines price a judge model that reads 12,000 tokens per call.

Look at the 97.8%: eleven of twelve iterations are 92% of the steps and 98% of the tokens.
"""
ITERATIONS, FIRST, GROWTH, ERROR_AT = 12, 6_000, 3_100, 2
JUDGE_READS, CHECKPOINTS = 12_000, 3

tokens = [FIRST + GROWTH * (k - 1) for k in range(1, ITERATIONS + 1)]


def run_total():
    return sum(tokens)


def forfeited(caught_at):
    """Input tokens of the iterations from the error's entry up to the one where it is caught."""
    return sum(tokens[ERROR_AT - 1:caught_at])


if __name__ == "__main__":
    total = run_total()
    print("input tokens per iteration:", ", ".join(f"{t:,}" for t in tokens))
    print(f"run total: {total:,}")
    for label, caught in [("no gate", ITERATIONS), ("gate on every step", ERROR_AT)]:
        lost = forfeited(caught)
        span = f"iteration {caught}" if caught == ERROR_AT else f"iterations {ERROR_AT} to {caught}"
        print(f"{label}: caught at iteration {caught}, {span} forfeit, {lost:,} tokens ({lost / total:.1%})")
    for label, calls in [("judge on every step", ITERATIONS), ("judge at checkpoints", CHECKPOINTS)]:
        extra = calls * JUDGE_READS
        print(f"{label}: {calls} x {JUDGE_READS:,} = {extra:,} tokens (+{extra / total:.1%})")
