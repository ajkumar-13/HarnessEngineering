"""How many lines of code is a harness of your own?

This script reads the two harnesses that this series builds and counts their lines: the implementation, the tests,
and the number of test functions. Blank lines and comments count too. It only reads files.

The second harness brings its own loop and its own tool registry, but no verifier. So a harness with the features of
both is the second one plus the verifier of the first, and not the sum of the two. Look at the last line of the output.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BUILDS = [("Build #1", "posts/24-build-minimal-harness/snippets/project/minimal-harness"), ("Build #2", "posts/25-build-harness-plus/snippets/project/harness-plus")]


def lines(paths):
    return sum(p.read_bytes().count(b"\n") for p in paths)


def count(directory):
    base = ROOT / directory
    src, tests = sorted((base / "src").rglob("*.py")), sorted((base / "tests").rglob("*.py"))
    n_tests = sum(len(re.findall(r"^\s*def test_", p.read_text(encoding="utf-8"), re.M)) for p in tests)
    return lines(src), lines(tests), n_tests


def main():
    totals = {}
    for name, directory in BUILDS:
        impl, test, n = count(directory)
        totals[name] = impl, test
        print(f"{name}: {impl} implementation lines, {test} test lines, {n} tests")
    verifier = lines([ROOT / "posts/24-build-minimal-harness/snippets/project/minimal-harness/src/minimal_harness/verify.py"])
    union = totals["Build #2"][0] + verifier
    print(f"union: Build #2's {totals['Build #2'][0]} implementation lines plus Build #1's {verifier}-line verifier "
          f"= {union}")


if __name__ == "__main__":
    main()
