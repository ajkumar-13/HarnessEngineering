"""What an eval sweep costs, in runs, in time and in dollars, for four schedules.

One run is the example with twelve turns from post 03: 276,600 input tokens, at $2 per million, the input rate of Claude
Sonnet 5.6 (pricing page, December 2026), without caching. Output is left out, and post 23 prices the whole run. Four
minutes per run and 20 runs side by side are illustrative.

What to look for: the last row, which is the number of tasks that ab_runner.py asks for.
"""
import math

INPUT_TOKENS, RATE = 276_600, 2.00     # per run; dollars per million input tokens
MINUTES, PARALLEL = 4, 20              # illustrative

CADENCES = [  # (when, tasks, seeds, configs)
    ("every harness diff: smoke subset", 15, 1, 2),
    ("nightly and every model upgrade", 60, 3, 2),
    ("at release: held-out split", 30, 3, 1),
    ("sized to call a 5.4-point lift", 312, 3, 2),
]


def main():
    per_run = INPUT_TOKENS * RATE / 1e6
    print(f"one run: {INPUT_TOKENS:,} input tokens at ${RATE:.2f} per million = ${per_run:.2f}")
    print("cadence                             runs  machine-hours  wall-clock at 20-way  input spend")
    rows = []
    for when, tasks, seeds, configs in CADENCES:
        runs = tasks * seeds * configs
        hours = runs * MINUTES / 60
        wall = math.ceil(runs / PARALLEL) * MINUTES
        rows.append((when, runs, hours, wall, runs * per_run))
        spend = f"${runs * per_run:,.2f}"
        print(f"{when:34}  {runs:5,}  {hours:13.1f}  {wall:15,} min  {spend:>11}")
    return {"per_run": per_run, "rows": rows}


if __name__ == "__main__":
    main()
