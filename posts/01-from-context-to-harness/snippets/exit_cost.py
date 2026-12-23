"""What a doom loop costs in tokens, under each exit that could stop it.

A doom loop is a run that repeats the same useless action. Here the stuck model of
harness_loop.py asks for the same failing edit from turn 3 on. We run it with one exit
switched on at a time and print the tokens that each run reads and writes.

The sizes are illustrative: 4,000 tokens of instructions and tool descriptions, 1,200 tokens
added to the history on each turn, and 400 written per turn.

What to look for in the output: the column "total", and the last line, where a cap that is
twice as high costs more than twice as much.
"""
from harness_loop import ScriptedModel, run_loop

TASK = "Fix the failing test in app.py."
RUNS = [
    ("iteration cap of 12, nothing else", {"max_iters": 12}),
    ("token budget of 40,000", {"max_iters": 1_000, "token_budget": 40_000}),
    ("no progress, window of 3", {"max_iters": 1_000, "window": 3}),
]


def table(runs=RUNS):
    rows = []
    for label, kwargs in runs:
        r = run_loop(ScriptedModel(), TASK, **kwargs)
        rows.append((label, r["exit"], r["turn"], r["read"], r["written"], r["read"] + r["written"]))
    return rows


if __name__ == "__main__":
    rows = table()
    print(f"{'exit enabled':36}{'fires':>14}{'turn':>6}{'read':>10}{'written':>9}{'total':>10}")
    for label, fired, turn, read, written, total in rows:
        print(f"{label:36}{fired:>14}{turn:>6}{read:>10,}{written:>9,}{total:>10,}")
    # The same stuck run with a cap that is twice as high.
    cap24 = table([("iteration cap of 24, nothing else", {"max_iters": 24})])[0]
    print(f"{cap24[0]:36}{cap24[1]:>14}{cap24[2]:>6}{cap24[3]:>10,}{cap24[4]:>9,}{cap24[5]:>10,}")
    print(f"cap of 12 / no progress: {rows[0][5] / rows[2][5]:.2f} times")
    print(f"cap of 24 / cap of 12:   {cap24[5] / rows[0][5]:.2f} times")
