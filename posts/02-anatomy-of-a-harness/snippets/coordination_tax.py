"""What do several agents cost compared with one? This script puts numbers on the coordination tax.

It prices one task in three shapes: a chat, a single agent in a loop, and an orchestrator that leads
sub-agents. Look at the last line of the output, which gives the gap between the last two.

The multipliers come from Anthropic: in its data an agent uses about 4x the tokens of a chat, and a
multi-agent system about 15x ("How we built our multi-agent research system", 13 June 2025). They
are typical values and not a law. The 40,000 tokens for the chat are an illustrative number.
"""

CHAT_TOKENS = 40_000  # illustrative: what the task costs as a chat

# each shape, with its tokens as a multiple of the chat (Anthropic, 2025)
SHAPES = [
    ("one chat", 1),
    ("single agent in a loop", 4),
    ("orchestrator with sub-agents", 15),
]


def rows(chat_tokens=CHAT_TOKENS):
    """For each shape: its name, its multiplier, its tokens, and its tokens above the chat."""
    return [(shape, m, m * chat_tokens, (m - 1) * chat_tokens) for shape, m in SHAPES]


def coordination_tax(chat_tokens=CHAT_TOKENS):
    """How many tokens the orchestrator spends above the single agent, and how many chats that is."""
    single = 4 * chat_tokens
    multi = 15 * chat_tokens
    return multi - single, (multi - single) / chat_tokens


if __name__ == "__main__":
    print(f"{'shape':<30}{'multiplier':>11}{'tokens':>10}{'above chat':>12}")
    for shape, m, tokens, above in rows():
        print(f"{shape:<30}{str(m) + 'x':>11}{tokens:>10,}{above:>12,}")
    tax, chats = coordination_tax()
    print(f"coordination tax, orchestrator over single agent: {tax:,} tokens, {chats:.0f} chats")
