"""When should a correction loop give up? (post 11)

solve_until_stuck() is the project's solve() with one more exit: it stops when the verifier has returned the same
report `window` times in a row. That is exit (4), no progress. We run it on two scripted models. One reaches the
right answer at its third attempt, and the other never changes its answer. Look at window 2 on the first model:
it gives up one attempt before the correct one.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "posts" / "11-verification-loops" / "snippets" / "project" / "verification-loop" / "src"))

from verification_loop import Solution, VerifyResult, solve  # noqa: E402
from verification_loop.__main__ import make_mock_model  # noqa: E402
from verification_loop.checks import test_cases  # noqa: E402


def solve_until_stuck(generate, verify, *, max_attempts=5, window=3):
    feedback = None
    reports = []
    candidate, result = None, VerifyResult(ok=False, report="not attempted")
    for attempt in range(1, max_attempts + 1):
        candidate = generate(feedback)
        result = verify(candidate)
        if result.ok:
            return Solution(candidate, attempt, verified=True)
        reports.append(result.report)          # keep every report, not only the last one
        if len(reports) >= window and len(set(reports[-window:])) == 1:   # exit (4): no progress
            return Solution(candidate, attempt, verified=False, report=result.report)
        feedback = result.report
    return Solution(candidate, max_attempts, verified=False, report=result.report)


# The seven cases of the project's demo. The first two candidates of its model fail on the case for 1.
CASES = [((1,), False), ((2,), True), ((3,), True), ((4,), False), ((9,), False), ((13,), True), ((25,), False)]


def stuck_model():
    """A model that proposes its first answer every time, whatever the feedback says."""
    return lambda feedback: {"is_prime": lambda n: all(n % d for d in range(2, n))}


def show(label, sol):
    status = "verified" if sol.verified else "UNVERIFIED"
    print(f"{label:<34} {status:<10} after {sol.attempts} attempt(s)")


verify = test_cases("is_prime", CASES)
show("companion solve(), demo model", solve(make_mock_model(), verify))
show("window 2, demo model", solve_until_stuck(make_mock_model(), verify, window=2))
show("window 3, demo model", solve_until_stuck(make_mock_model(), verify, window=3))
show("companion solve(), stuck model", solve(stuck_model(), verify))
show("window 3, stuck model", solve_until_stuck(stuck_model(), verify, window=3))
