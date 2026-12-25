"""What does one long build log cost, if it stays in the context window instead of going to a file?

The script makes a log of 2,000 lines, and the short pointer that could stand in its place. The log arrives in
iteration 3 of a run with 12, and the loop sends the whole history again on each later request. Compare the last two
columns of the output: the log arrives once, and nine requests carry it.
Two assumptions: four characters make about one token, which is a rough rule, and a million input tokens cost
$2 without caching, the Claude Sonnet 5.6 rate of post 03 (Anthropic's pricing page, checked on 25 December 2026).
Reading the log back from the file is not counted, and neither are output tokens.
"""
LINES, CHARS_PER_LINE, CHARS_PER_TOKEN = 2_000, 50, 4    # the last is a rough rule, not a tokeniser
ARRIVES, CAP, RATE = 3, 12, 2.00                         # iteration, iteration cap, $ per million input tokens

log = "".join(f"[{i:05d}] compiling module_{i % 97:02d}.c ... ok".ljust(CHARS_PER_LINE - 1) + "\n"
              for i in range(LINES))
pointer = "wrote 2,000 lines to scratch/build.log; grep it for errors."


def tokens(text):
    return round(len(text) / CHARS_PER_TOKEN)


def carried(size):
    """How many requests carry a result of this size, and how many input tokens that makes in all."""
    resent = CAP - ARRIVES
    return resent, size * resent


if __name__ == "__main__":
    print(f"log: {LINES:,} lines, {len(log):,} characters, about {tokens(log):,} tokens; "
          f"pointer: {len(pointer)} characters, about {tokens(pointer)} tokens")
    print(f"{'':22}{'tokens':>8}{'requests':>10}{'carried':>10}{'at $2/M':>10}")
    rows = []
    for label, text in (("left in the window", log), ("offloaded, pointer", pointer)):
        resent, total = carried(tokens(text))
        rows.append(total)
        print(f"{label:22}{tokens(text):>8,}{resent:>10}{total:>10,}{total * RATE / 1e6:>10.4f}")
    print(f"ratio: {rows[0] / rows[1]:,.0f} to 1")
