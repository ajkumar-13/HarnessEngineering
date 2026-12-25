"""A per-run cost and latency meter with a budget ceiling (Post 23).

Every attempt spends tokens and seconds. The meter sums them across the whole
long-horizon run and prices them. The ceiling is an economic guardrail *and* a
stop condition (Post 19): once the run has reached it, the driver starts no
further attempt.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class CostMeter:
    """Prices are US dollars per million tokens, by default those of Claude
    Sonnet 5.6; ``budget_usd`` is the ceiling (``None`` means unbounded).

    The three input counts do not overlap, as in the provider's usage figures:
    ``input_tokens`` holds only what was neither read from the cache nor stored."""
    input_price: float = 2.0
    output_price: float = 10.0
    budget_usd: float | None = None
    read_rate: float = 0.05      # a cache read, times the input price
    write_rate: float = 1.25     # storing for five minutes, times the input price

    input_tokens: int = 0
    cached_tokens: int = 0
    written_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0

    def __post_init__(self) -> None:
        # "n >= 0" is also false for NaN, which would switch the ceiling off
        if not all(n is None or n >= 0 for n in vars(self).values()):
            raise ValueError("prices, counts and the ceiling must be 0 or more")

    def add(self, *, input_tokens: int = 0, cached_tokens: int = 0, written_tokens: int = 0,
            output_tokens: int = 0, seconds: float = 0.0) -> None:
        new = (input_tokens, cached_tokens, written_tokens, output_tokens, seconds)
        if not all(0 <= n < math.inf for n in new):
            raise ValueError(f"counts must be finite and 0 or more: {new}")
        self.input_tokens += input_tokens
        self.cached_tokens += cached_tokens
        self.written_tokens += written_tokens
        self.output_tokens += output_tokens
        self.seconds += seconds

    def cost(self) -> float:
        fresh = self.input_tokens
        reads = self.cached_tokens * self.read_rate
        writes = self.written_tokens * self.write_rate
        dollars = ((fresh + reads + writes) * self.input_price
                   + self.output_tokens * self.output_price) / 1_000_000
        return round(dollars, 6)

    def over_budget(self) -> bool:
        return self.budget_usd is not None and self.cost() >= self.budget_usd

    def summary(self) -> str:
        return (f"${self.cost():.4f}: {self.input_tokens} fresh in, {self.cached_tokens} read "
                f"from the cache, {self.written_tokens} stored, {self.output_tokens} out, "
                f"{self.seconds:.1f} s")
