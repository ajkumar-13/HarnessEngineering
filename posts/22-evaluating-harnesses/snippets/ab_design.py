"""The A/B of ab_runner.py, repeated 2,000 times for each way of spending the runs.

The harnesses are the stand-ins of ab_runner.py: A runs a task once, and B adds a gate that catches some of the wrong
results and allows one more attempt. So we know the truth: B is better by about 5.4 points. "Called" means that the
paired 95% interval lies above zero.

What to look for:
  - rows 1 to 3 cost the same 360 runs. They differ only in how the runs are split between tasks and seeds;
  - the last column asks the same question of a gate that helps on 3 tasks in 10 and does nothing on the others. The
    average gain is about the same. Compare the row with 20 tasks;
  - the last lines try eight changes that do nothing at all, and ask how often one of them wins all the same.
"""
import math
import random
import statistics
from bisect import bisect
from functools import lru_cache

REPEATS = 2000
DESIGNS = [(60, 3), (180, 1), (20, 9), (60, 10), (312, 3)]     # (tasks, seeds)
VARIANTS, ROUNDS = 8, 6000


def t95(df):
    """The factor for a two-sided 95% interval, a little above 1.96 for a small set (a series approximation)."""
    z = 1.959964
    return z + (z ** 3 + z) / (4 * df) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * df ** 2)


def make_tasks(n, catch):
    """Resolve probabilities for A and for B; catch(i) is the share of wrong results that B's gate catches on task i."""
    ps = [0.05 + 0.9 * i / (n - 1) for i in range(n)]
    return [(p, p + catch(i) * p * (1 - p)) for i, p in enumerate(ps)]


@lru_cache(maxsize=None)
def ladder(p, seeds):
    """The chance of at most 0, 1, 2 ... solved runs out of `seeds`. Drawing from it is faster than run by run."""
    total, steps = 0.0, []
    for c in range(seeds):
        total += math.comb(seeds, c) * p ** c * (1 - p) ** (seeds - c)
        steps.append(total)
    return steps


def solved(rng, p, seeds):
    """How many of `seeds` independent runs of one task are solved."""
    return bisect(ladder(p, seeds), rng.random())


def lift_and_low(diffs):
    """The mean lift and the lower end of its paired 95% interval."""
    n, lift = len(diffs), statistics.fmean(diffs)
    spread = math.sqrt(sum((d - lift) ** 2 for d in diffs) / (n - 1))
    return lift, lift - t95(n - 1) * spread / math.sqrt(n)


def called(tasks, seeds, rng):
    """The share of experiments that call B better, and the mean lift that those experiments report."""
    wins = []
    for _ in range(REPEATS):
        lift, low = lift_and_low([(solved(rng, b, seeds) - solved(rng, a, seeds)) / seeds for a, b in tasks])
        if low > 0:
            wins.append(lift)
    return len(wins) / REPEATS, statistics.fmean(wins)


def false_winner(n_tasks, seeds, variants, rng):
    """How often at least one of several useless variants beats the same baseline, 'significantly'."""
    hits, ps = 0, [a for a, _ in make_tasks(n_tasks, lambda i: 0)]
    for _ in range(ROUNDS):
        base = [solved(rng, p, seeds) for p in ps]
        hits += any(lift_and_low([(solved(rng, p, seeds) - a) / seeds for p, a in zip(ps, base)])[1] > 0
                    for _ in range(variants))
    return hits / ROUNDS


def main():
    everywhere, some = (lambda i: 0.3), (lambda i: 1.0 if i % 10 in (0, 3, 7) else 0.0)
    print(f"{REPEATS} experiments per row; B is truly better by about 5.4 points")
    print("tasks  seeds  runs  B called better  lift when called  B called, if it helps 3 tasks in 10")
    for n, seeds in DESIGNS:
        rng = random.Random(f"design|{n}|{seeds}")
        share, lift = called(make_tasks(n, everywhere), seeds, rng)
        share_some, _ = called(make_tasks(n, some), seeds, rng)
        print(f"{n:5d}  {seeds:5d}  {n * seeds * 2:4d}  {share:15.0%}  {lift * 100:+16.1f}  {share_some:35.0%}")
    for variants in (1, VARIANTS):
        share = false_winner(60, 3, variants, random.Random(f"useless|{variants}"))
        print(f"useless changes tried: {variants}; at least one is called better in {share:.0%} of {ROUNDS} rounds")


if __name__ == "__main__":
    main()
