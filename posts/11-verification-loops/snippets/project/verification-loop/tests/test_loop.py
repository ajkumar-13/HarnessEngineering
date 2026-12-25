"""Tests for the verification loop. They need no key and no network."""
import sys

import pytest

from verification_loop.checks import test_cases as build_verifier
from verification_loop.loop import VerifyResult, solve


def test_passes_first_attempt_is_silent():
    calls = []

    def verify(candidate):
        calls.append(candidate)
        return VerifyResult(True)

    result = solve(lambda feedback: "x", verify)
    assert result.verified
    assert result.attempts == 1
    assert len(calls) == 1  # success is silent: no retry once a check passes


def test_retries_until_green():
    verdicts = iter([VerifyResult(False, "nope"), VerifyResult(False, "still"), VerifyResult(True)])
    result = solve(lambda feedback: "cand", lambda c: next(verdicts))
    assert result.verified
    assert result.attempts == 3


def test_failure_report_is_threaded_back():
    seen = []

    def generate(feedback):
        seen.append(feedback)
        return "cand"

    verdicts = iter([VerifyResult(False, "err-1"), VerifyResult(True)])
    solve(generate, lambda c: next(verdicts))
    assert seen == [None, "err-1"]  # None first, then the previous failure report


def test_gives_up_after_max_attempts():
    result = solve(
        lambda feedback: "bad",
        lambda c: VerifyResult(False, "always fails"),
        max_attempts=3,
    )
    assert not result.verified
    assert result.attempts == 3
    assert "always fails" in result.report


def test_rejects_bad_max_attempts():
    with pytest.raises(ValueError):
        solve(lambda feedback: "x", lambda c: VerifyResult(True), max_attempts=0)


def test_test_cases_verifier_passes_and_reports():
    verify = build_verifier("f", [((2,), 4), ((3,), 9)])
    good = verify({"f": lambda x: x * x})
    assert good.ok and good.report == ""
    bad = verify({"f": lambda x: x + x})  # f(3) == 6, not 9
    assert not bad.ok and "expected 9" in bad.report


def test_test_cases_missing_function_is_reported_not_raised():
    verify = build_verifier("f", [((1,), 1)])
    result = verify({})
    assert not result.ok and "no callable" in result.report


def test_test_cases_exception_is_reported_not_raised():
    verify = build_verifier("f", [((0,), 1)])
    result = verify({"f": lambda x: 1 / x})  # ZeroDivisionError
    assert not result.ok and "ZeroDivisionError" in result.report


def test_a_candidate_cannot_change_the_cases():
    def sorts_in_place(xs):
        xs.sort()                       # returns None, and leaves its argument sorted

    def does_nothing(xs):
        return xs

    attempts = iter([{"f": sorts_in_place}, {"f": does_nothing}])
    reports = []

    def generate(feedback):
        reports.append(feedback)
        return next(attempts)

    result = solve(generate, build_verifier("f", [(([3, 1, 2],), [1, 2, 3])]), max_attempts=2)
    assert not result.verified
    assert "[3, 1, 2]" in reports[1]    # the report shows the argument that was given


class Awkward:
    """A result that cannot be compared."""
    def __eq__(self, other):
        raise RuntimeError("no comparison")


class Unprintable:
    def __repr__(self):
        raise RuntimeError("no repr")


class Mute(Exception):
    def __str__(self):
        raise RuntimeError("no message")


def raises_mute(x):
    raise Mute


@pytest.mark.parametrize("namespace", [
    {"f": lambda x: sys.exit(1)},
    {"f": lambda x: Awkward()},
    {"f": lambda x: Unprintable()},
    {"f": raises_mute},
    None,                               # the model produced nothing usable
])
def test_no_candidate_crashes_the_verifier(namespace):
    result = build_verifier("f", [((1,), 1)])(namespace)
    assert not result.ok and result.report


def test_an_empty_case_list_is_refused():
    with pytest.raises(ValueError):
        build_verifier("f", [])


def test_demo_model_converges_in_three_attempts():
    from verification_loop.__main__ import make_mock_model

    verify = build_verifier(
        "is_prime",
        [((1,), False), ((2,), True), ((4,), False), ((13,), True), ((25,), False)],
    )
    result = solve(make_mock_model(), verify, max_attempts=5)
    assert result.verified
    assert result.attempts == 3  # buggy, buggy, then correct


def test_a_function_may_return_the_object_it_was_given():
    class Node:                       # no __eq__: a Node is equal only to itself
        pass

    node = Node()
    assert build_verifier("f", [((node,), node)])({"f": lambda x: x}).ok


def test_arguments_that_cannot_be_copied_are_refused_at_once():
    with pytest.raises(TypeError):
        build_verifier("f", [((n for n in range(3)), 3)])


def test_a_note_does_not_hide_the_exception():
    def f(x):
        error = ValueError("bad")
        error.add_note("look here")
        raise error

    report = build_verifier("f", [((1,), 1)])({"f": f}).report
    assert "ValueError: bad" in report
