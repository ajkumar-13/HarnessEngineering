"""The same run at the prices of four models, and what happens if a small model takes over the easy turns.

The run is the post's running example, with illustrative sizes: twelve requests, the first with 6,000 input tokens and
each later one with 3,100 more, and 600 output tokens per turn. Prices are from Anthropic's pricing page, checked on
25 December 2026. Every model gets the same token counts here. In practice, models need different numbers of turns, so
compare the columns within a row rather than the rows with each other.

First table: look at the three parts of the cached bill. The part that everybody worries about, reading the history
again, is the smallest one on every model.

Second table: turns 4, 6, 8 and 10 go to a small model, which reads the whole history to do its work. Its output and the
tool results still join the main conversation. So the main model saves the output of four turns and four reads of the
history, and it still has to store everything that is new.

Last lines: one turn moved out of a long conversation. Above 100,000 tokens, Haiku 5.5 has a higher price.
"""
PRICES = {  # dollars per million tokens: input, five-minute cache write, cache read, output
    "Sonnet 5.6": (2.00, 2.50, 0.10, 10.00),
    "Opus 5.6": (4.00, 5.00, 0.20, 20.00),
    "Fable 5.2": (8.00, 10.00, 0.20, 40.00),
    "Haiku 5.5": (0.10, 0.125, 0.01, 0.50),         # for requests of up to 100,000 tokens
    "Haiku 5.5, long": (0.50, 0.625, 0.05, 2.50),   # for longer ones, the whole request
}
OUTPUT = 600
SIZES = [6_000 + 3_100 * i for i in range(12)]    # input tokens of each request
MOVED = (4, 6, 8, 10)                             # the turns that the small model takes over


def cached(sizes, model):
    """Dollars for reads, writes and output when each request reads what the one before it sent."""
    _, write, read, out = PRICES[model]
    return (sum(sizes[:-1]) * read / 1e6, sizes[-1] * write / 1e6, len(sizes) * OUTPUT * out / 1e6)


def uncached(sizes, model):
    price, _, _, out = PRICES[model]
    return (sum(sizes) * price + len(sizes) * OUTPUT * out) / 1e6


def main():
    print("model         no cache   cached  = reads + writes + output   saved")
    for model in ("Sonnet 5.6", "Opus 5.6", "Fable 5.2", "Haiku 5.5"):
        plain, parts = uncached(SIZES, model), cached(SIZES, model)
        print(f"{model:<12} {plain:9.3f} {sum(parts):8.3f}  = {parts[0]:.3f} + {parts[1]:.3f}  + {parts[2]:.3f}   "
              f"{1 - sum(parts) / plain:7.0%}")

    main_turns = [s for i, s in enumerate(SIZES, 1) if i not in MOVED]
    small_turns = [s for i, s in enumerate(SIZES, 1) if i in MOVED]
    print("\nfour turns moved          all on one   small uncached   small with its own cache")
    for big, small in (("Opus 5.6", "Sonnet 5.6"), ("Sonnet 5.6", "Haiku 5.5")):
        alone, rest = sum(cached(SIZES, big)), sum(cached(main_turns, big))
        plain, own = rest + uncached(small_turns, small), rest + sum(cached(small_turns, small))
        print(f"{big + ' + ' + small:<22} {alone:12.3f}   {plain:.3f} ({plain / alone - 1:+.0%})     "
              f"{own:.3f} ({own / alone - 1:+.0%})")

    late = 110_000                                # the size of one late request
    _, _, read, out = PRICES["Sonnet 5.6"]
    stays = ((late - 3_100) * read + OUTPUT * out) / 1e6
    print(f"\none turn of {late:,} tokens: Sonnet 5.6 saves ${stays:.3f} without it, "
          f"Haiku 5.5 uncached asks ${uncached([late], 'Haiku 5.5, long'):.3f}")


if __name__ == "__main__":
    main()
