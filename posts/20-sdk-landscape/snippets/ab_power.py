"""The same small A/B test, repeated a thousand times.

harness_ab.py runs one experiment and prints one verdict. A real team also gets only one. Here we repeat the whole
experiment with fresh luck each time and count how often it reaches the right verdict. The two harnesses are the ones of
harness_ab.py: A gives the model's first answer, and B checks it, catches 4 in 10 of the wrong ones and allows one
retry. So we know the truth: B is better by 6.2 points.

What to look for: how rarely 20 tasks are enough, how large the lift looks when they do reach a verdict, and what
happens at 83 tasks, the number that the single experiment had recommended. The last row gives both arms harness A. There
is nothing to find, and some experiments find something all the same.
"""
import math
import random
import statistics

# The error rates of the twenty tasks and the share of errors that B's check catches, as in harness_ab.py.
ERR = [0.0, 0.0, 0.05, 0.05, 0.1, 0.1, 0.15, 0.2, 0.25, 0.3,
       0.3, 0.35, 0.4, 0.45, 0.5, 0.5, 0.6, 0.7, 0.8, 0.9]
CATCHABLE = 0.4
SEEDS = 5
REPEATS = 1000
T95 = {20: 2.093, 83: 1.989, 124: 1.979}   # two-sided 95% t quantile for that many tasks, minus one


def rate_a(err):
    return 1 - err


def rate_b(err):
    return 1 - err + CATCHABLE * err * (1 - err)   # right at once, or caught and then right on the retry


def experiment(rng, n_tasks, arm_b):
    """One A/B: the measured lift and the lower end of its 95% interval, paired by task."""
    diffs = []
    for i in range(n_tasks):
        err = ERR[i % len(ERR)]                    # a larger set repeats the same mix of easy and hard tasks
        a = sum(rng.random() < rate_a(err) for _ in range(SEEDS))
        b = sum(rng.random() < arm_b(err) for _ in range(SEEDS))
        diffs.append((b - a) / SEEDS)
    lift = statistics.fmean(diffs)
    half = T95[n_tasks] * statistics.stdev(diffs) / math.sqrt(n_tasks)
    return lift, lift - half


def main():
    truth = statistics.fmean(rate_b(e) - rate_a(e) for e in ERR)
    print(f"{REPEATS} experiments per row, {SEEDS} seeds per task; true lift {truth * 100:+.1f} points")
    print("tasks  B called better  B not ahead  mean lift when called")
    for n_tasks, arm_b, note in ((20, rate_b, ""), (83, rate_b, ""), (124, rate_b, ""),
                                 (20, rate_a, "  (no true lift: A against A)")):
        rng = random.Random(f"power|{n_tasks}|{arm_b.__name__}")
        results = [experiment(rng, n_tasks, arm_b) for _ in range(REPEATS)]
        called = [lift for lift, low in results if low > 0]
        behind = sum(lift <= 0 for lift, _ in results)
        print(f"{n_tasks:5d}  {len(called) / REPEATS:15.0%}  {behind / REPEATS:11.0%}  "
              f"{statistics.fmean(called) * 100:+14.1f} points{note}")


if __name__ == "__main__":
    main()
