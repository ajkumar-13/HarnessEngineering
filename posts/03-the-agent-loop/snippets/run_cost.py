"""What does one task cost when the whole history is sent again on every turn? Three runs under the same cap of 12.

The sizes are illustrative, the running example of the series. The first request sends 6,000 input tokens and each turn
adds 3,100, so request n sends 6,000 + 3,100 * (n - 1). In the third run a log of 20,000 tokens is read on turn 5. It
joins the history and is sent again on every later turn. The rate is $2 per million input tokens, the Claude Sonnet 5.6
input rate on Anthropic's pricing page (checked in December 2026). Output tokens and caching are left out.
Look at the last line: the ratios between the runs do not depend on the rate.
"""
FIRST, GROWTH, LOG, LOG_TURN, RATE = 6_000, 3_100, 20_000, 5, 2.00   # tokens, tokens, tokens, turn, $ per million


def inputs(turns, log_turn=None):
    """Input tokens of each request, turn 1 to turns."""
    return [FIRST + GROWTH * (n - 1) + (LOG if log_turn and n > log_turn else 0) for n in range(1, turns + 1)]


RUNS = [
    ("answers at iteration 6", 6, None),
    ("runs to the cap", 12, None),
    ("runs to the cap, one 20,000-token log at turn 5", 12, LOG_TURN),
]


def table():
    return [(label, turns, sum(inputs(turns, log)), sum(inputs(turns, log)) * RATE / 1e6) for label, turns, log in RUNS]


if __name__ == "__main__":
    print(f"{'run, max_iters=12':49}{'turns':>6}{'input re-read':>15}{'at $2/M':>9}")
    rows = table()
    for label, turns, total, dollars in rows:
        print(f"{label:49}{turns:>6}{total:>15,}{dollars:>9.2f}")
    print(f"request 1: {inputs(12)[0]:,}  request 12: {inputs(12)[-1]:,}  log re-sent on {12 - LOG_TURN} turns: "
          f"+{LOG * (12 - LOG_TURN):,}")
    print(f"row 3 / row 2: {rows[2][2] / rows[1][2]:.2f}   row 3 / row 1: {rows[2][2] / rows[0][2]:.2f}")
