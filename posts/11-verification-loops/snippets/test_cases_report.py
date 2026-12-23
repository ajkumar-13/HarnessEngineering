"""A verifier made from test cases, and the reports it writes (post 11).

test_cases() takes pairs of arguments and expected results and returns a function that checks a candidate.
We hand it three broken candidates for is_prime. Look at the reports: each one says what went wrong in words
that a model could act on, even for the candidate that crashes.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "posts" / "11-verification-loops" / "snippets" / "project" / "verification-loop" / "src"))

from verification_loop.checks import test_cases

# A candidate is a dictionary from names to functions: what the model "wrote".
verify = test_cases("is_prime", [((1,), False), ((2,), True), ((25,), False)])
# Wrong for 1: there is nothing to divide by, and all() of nothing is True.
print(verify({"is_prime": lambda n: all(n % d for d in range(2, n))}))
# Crashes for 1 and for primes: the list of divisors is empty, so [0] fails.
print(verify({"is_prime": lambda n: not [d for d in range(2, n) if n % d == 0][0]}))
# Defines nothing at all.
print(verify({}))
