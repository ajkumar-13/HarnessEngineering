"""How many questions does a gate ask, and how many of them come late in the day?

All inputs are illustrative: a run of 180 tool calls, 34 of them writes, 3 of those outside the agent's own folder,
15 seconds of reading for each request, and six runs in one reviewer's session. One number is cited. Anthropic's
study found the lower rate of stopped commands after 50 or more earlier prompts in a session ("Auto mode is now the
default in Claude Code for Pro, Max, Ultra, and Team plans", 7 August 2026). Compare the last number of each pair.
"""
CALLS, WRITES, OUTSIDE_TREE = 180, 34, 3     # illustrative run
SECONDS_PER_REQUEST, RUNS = 15, 6            # illustrative reviewer
DECAY_AFTER = 50                             # cited: "after 50 or more prior prompts"


def budget(per_run):
    total = per_run * RUNS
    late = max(0, total - DECAY_AFTER)
    return total, total * SECONDS_PER_REQUEST, late


for label, per_run in (("tool granularity", WRITES), ("argument granularity", OUTSIDE_TREE)):
    total, seconds, late = budget(per_run)
    print(f"{label}: {per_run} requests per run of {CALLS} calls, "
          f"{per_run * SECONDS_PER_REQUEST:,} s of reading per run")
    print(f"  {RUNS} runs: {total:,} requests, {seconds:,} s ({seconds / 60:.1f} min); "
          f"past prompt {DECAY_AFTER}: {late:,} ({late / total:.0%})")
print(f"requests saved per run: {WRITES - OUTSIDE_TREE}")
