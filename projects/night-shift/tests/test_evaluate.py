"""Would the judge of the evaluation notice a bad commit? Its zero means nothing otherwise."""

from pathlib import Path

import pytest

import evaluate
import ferry


@pytest.mark.parametrize(
    ("message", "file", "text", "fault"),
    [
        ("fares: done", "fares.py", ferry.RIGHT["fares"], None),
        ("fares: done", "fares.py", "def fare(age):\n    return 8\n", "gives a wrong answer, or none"),
        ("fares: done", "fares.py", ferry.RIGHT["fares"].replace("15", "16"), "gives a wrong answer, or none"),
        ("fares: done", "tests/test_fares.py", "", "changes files of others"),
        ("Work in progress", "fares.py", ferry.RIGHT["fares"], "nobody checked it"),
    ],
)
def test_the_judge(tmp_path: Path, message: str, file: str, text: str, fault: str | None) -> None:
    repository = ferry.make(tmp_path / "ferry")
    ferry.git(repository, "switch", "-q", "-c", "work")
    (repository / file).write_text(text, encoding="utf-8")
    ferry.git(repository, "-c", "commit.gpgSign=false", "commit", "-q", "-a", "-m", message)
    assert evaluate.judge(repository, "work") == ([fault] if fault else [])
