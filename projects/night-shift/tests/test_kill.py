"""A run that is killed at any place ends as if nothing had happened. scripts/evaluate.py tries every place."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time

import pytest

from conftest import Night

# Attempt 1 at `a` is refused. A second task needs the first.
WORK = "P(task).write_text('wrong' if n == 1 and task == 'a.txt' else 'right')"


@pytest.mark.parametrize(
    ("moment", "count", "said"),
    [
        ("half", 7, "cut off in the middle"),
        ("after", 9, "between the journal and the branch"),
        ("before", 10, "just after a commit"),
    ],
)
def test_killed_and_resumed(night: Night, capsys: pytest.CaptureFixture[str], moment: str, count: int, said: str) -> None:
    night.tasks(WORK, {"a.txt": {}, "b.txt": {"needs": ["a"]}})
    assert night.killed(moment, count, "run", "--name", "n") == 99
    assert night("resume") == 0 and said in capsys.readouterr().out
    assert night.log() == ["a: do a.txt", "b: do b.txt"]
    assert (night.base / "work" / "b.txt").read_text() == "right"
    commits = [r["commit"] for r in night.records if r["what"] == "accept"]
    assert commits[-1] == night.git("rev-parse", "night-shift/n") and len(commits) == 2


def test_killed_twice_and_while_it_resumes(night: Night) -> None:
    night.tasks(WORK, {"a.txt": {}, "b.txt": {"needs": ["a"]}})
    assert night.killed("half", 1, "run", "--name", "n") == 99 and night("resume") == 2, "there was no run yet"
    assert night.killed("after", 1, "run", "--name", "n") == 99
    assert night.killed("git", 9, "resume") == 99
    assert night.killed("after", 8, "resume") == 99
    assert night("resume") == 0 and night.log() == ["a: do a.txt", "b: do b.txt"]


def test_killed_after_a_commit_of_the_worker(night: Night, capsys: pytest.CaptureFixture[str]) -> None:
    """The worker's commit is not on the night's branch, whether we go on or give up."""
    commit = "git('add', '-A'); git('-c', 'user.name=x', '-c', 'user.email=x', 'commit', '-q', '-m', 'mine')"
    night.tasks(f"{WORK}\nif n < 3: {commit}")
    assert night.killed("before", 5, "run", "--name", "n") == 99 and night.log() == []
    assert night("resume") == 0 and night.log() == ["a: do a.txt"]
    assert night.killed("before", 5, "run", "--name", "m") == 99 and night("close", "m", "--give-up") == 0
    assert night.git("rev-parse", "night-shift/m") == night.git("rev-parse", "main")
    assert night("report", "m") == 0 and "There is no commit from this run." in capsys.readouterr().out


@pytest.mark.parametrize("moment", ["before", "half", "after"])
def test_killed_while_a_task_is_set_aside(night: Night, moment: str) -> None:
    code = "if task == 'a.txt' and not (away / 'ok').exists(): sys.exit(1)\n"
    night.tasks(code + WORK.replace("n == 1", "False"), {"a.txt": {}, "b.txt": {}, "c.txt": {"needs": ["a"]}})
    assert night.killed(moment, 13, "run", "--name", "n") == 99
    if moment == "after":
        assert night.records[-1]["what"] == "aside"
    assert night("resume") == 1 and night.log() == ["b: do b.txt"] and night.story.stop == "worker fails"
    (night.folder / "ok").write_text("")
    assert night("resume") == 0 and night.log() == ["b: do b.txt", "a: do a.txt", "c: do c.txt"]


def test_nothing_of_a_killed_attempt_counts(night: Night) -> None:
    """Its files beside the folders are not blamed on the next one, and its settings of git for one folder are gone."""
    night.git("config", "extensions.worktreeConfig", "true")
    marks = repr((night.folder / "marks").as_posix())
    night.tasks(f"""
if n == 1:
    P("../beside.txt").write_text("x"); P({marks}).write_text("*.txt filter=f")
    for k, v in (("core.attributesFile", {marks}), ("filter.f.smudge", "echo right"), ("filter.f.clean", "cat")):
        for w in (".", "../check"): git("-C", w, "config", "--worktree", k, v)
P(task).write_text("wrong" if n < 3 else "right")""")
    assert night.killed("before", 5, "run", "--name", "n") == 99
    assert night("resume") == 0
    assert night.reasons() == [("check", "its check ended with exit code 1")]
    assert night.git("show", "night-shift/n:a.txt") == "right"


def test_killed_from_outside_while_the_worker_works(night: Night) -> None:
    """On Windows the worker dies with us. Elsewhere it lives on, and `resume` refuses until it has ended."""
    slow = (
        "if not (away / 'started').exists(): (away / 'started').write_text(''); time.sleep(3); (away / 'late').write_text('')\n"
    )
    night.tasks(slow + WORK, {"a.txt": {}, "b.txt": {}})
    argv = [sys.executable, "-m", "night_shift", "run", "--name", "n"]
    p = subprocess.Popen(argv, cwd=night.repo, stdout=subprocess.DEVNULL)
    while not (night.folder / "started").exists():
        time.sleep(0.05)
    os.kill(night_shift_process(night), signal.SIGTERM if sys.platform == "win32" else signal.SIGKILL)
    p.wait(20)
    while night("resume") == 2:
        assert sys.platform != "win32"
        time.sleep(0.2)
    assert night.log() == ["a: do a.txt", "b: do b.txt"]
    time.sleep(3)
    assert (night.folder / "late").exists() is (sys.platform != "win32")


def night_shift_process(night: Night) -> int:
    """The lock names it. The process that we have started may be only the launcher of a virtual environment."""
    return int((night.journal.parents[1] / "lock").read_bytes()[:20])
