"""What does it cost to carry a memory file for a year? (post 10, section 2)

The file is part of every request, so we price it once per model call. The prices are those of Claude Opus 5 on
Anthropic's pricing page, checked on 23 December 2026: $5 per million input tokens, 1.25 times that to store them in
the cache for five minutes, and 0.1 times to read them from it. Other models have other prices, and some newer ones
read the cache at 0.05 times. The size of the file and the number of calls are illustrative.

Look at the last two lines: even the expensive case is small. The scarce thing is the model's attention.
"""
LINES, TOKENS_PER_LINE = 40, 20                 # illustrative
INPUT, WRITE, READ = 5.00, 6.25, 0.50           # dollars per million tokens, Claude Opus 5
CALLS = 100 * 365                               # illustrative: 100 model calls a day for a year

tokens = LINES * TOKENS_PER_LINE
per_session = {"uncached input": INPUT, "cache write": WRITE, "cache read": READ}
print(f"memory file: {LINES} lines x {TOKENS_PER_LINE} tokens = {tokens} tokens")
for label, rate in per_session.items():
    print(f"  one call, {label:<14} {tokens} x ${rate:.2f} / 1e6 = ${tokens * rate / 1e6:.4f}")
print(f"a year at {CALLS} calls:")
print(f"  every call a cache read:  ${CALLS * tokens * READ / 1e6:,.2f}")
print(f"  every call uncached:      ${CALLS * tokens * INPUT / 1e6:,.2f}")
