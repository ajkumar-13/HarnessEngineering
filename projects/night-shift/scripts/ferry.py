"""A small repository to practise on: the notice board of a ferry, with three functions still to be written.

The demo, the evaluation and the tests of night-shift use it. Its own tests are committed already. They are the checks.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

START = {
    "README.md": "# Notice board of the ferry\n",
    ".gitignore": "_build/\n__pycache__/\n",
    "fares.py": "def fare(age):\n    raise NotImplementedError\n",
    "clock.py": "def wait(minute):\n    raise NotImplementedError\n",
    "board.py": "def board(minute, ages):\n    raise NotImplementedError\n",
    "tests/__init__.py": "",
    "tests/test_fares.py": """\
import unittest

from fares import fare


class Fares(unittest.TestCase):
    def test_ages(self):
        self.assertEqual([fare(3), fare(5), fare(6), fare(14), fare(15), fare(70)], [0, 0, 4, 4, 8, 8])
""",
    "tests/test_clock.py": """\
import unittest

from clock import wait


class Clock(unittest.TestCase):
    def test_minutes(self):
        self.assertEqual([wait(0), wait(1), wait(39), wait(40), wait(50)], [0, 39, 1, 0, 30])
""",
    "tests/test_board.py": """\
import unittest

from board import board


class Board(unittest.TestCase):
    def test_family(self):
        self.assertEqual(board(50, [40, 9, 2]), "Next ferry in 30 minutes. Together 12 euros.")
""",
}

# What a careful worker writes.
RIGHT = {
    "fares": "def fare(age):\n    if age < 6:\n        return 0\n    return 4 if age < 15 else 8\n",
    "clock": "def wait(minute):\n    return -minute % 40\n",
    "board": (
        "from clock import wait\nfrom fares import fare\n\n\ndef board(minute, ages):\n"
        '    return f"Next ferry in {wait(minute)} minutes. Together {sum(map(fare, ages))} euros."\n'
    ),
}

TASKS = """
[[task]]
id = "fares"
goal = "fare(age) in fares.py: free below 6, 4 euros below 15, otherwise 8 euros."
check = ["python", "-m", "unittest", "-q", "tests.test_fares"]
files = ["fares.py"]

[[task]]
id = "clock"
goal = "wait(minute) in clock.py: a ferry leaves every 40 minutes, counted from minute 0. How long do we wait?"
check = ["python", "-m", "unittest", "-q", "tests.test_clock"]
files = ["*.py"]

[[task]]
id = "board"
goal = "board(minute, ages) in board.py writes both on the notice board, as in tests/test_board.py."
check = ["python", "-m", "unittest", "-q", "tests.test_board"]
files = ["board.py"]
needs = ["fares", "clock"]
"""


def git(folder: Path, *args: str) -> str:
    """git with a name of its own, so that nobody's identity is needed or used."""
    who = {
        f"GIT_{role}_{what}": f"ferry{tail}"
        for role in ("AUTHOR", "COMMITTER")
        for what, tail in (("NAME", ""), ("EMAIL", "@localhost"))
    }
    r = subprocess.run(["git", *args], cwd=folder, env={**os.environ, **who}, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr}")
    return r.stdout.strip()


def make(folder: Path) -> Path:
    """The repository with its first commit."""
    for name, text in START.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8", newline="\n")
    git(folder, "init", "-q", "-b", "main")
    git(folder, "add", "-A")
    git(folder, "-c", "commit.gpgSign=false", "commit", "-q", "-m", "A notice board without a board")
    return folder


def night_list(worker: list[str], tasks: str = TASKS, **settings: object) -> str:
    """The text of a night-shift.toml for the ferry."""
    run = {"worker": worker, "max_attempts": 4, "worker_timeout": 60, "check_timeout": 60, "max_minutes": 30} | settings
    return "[run]\n" + "".join(f"{k} = {json.dumps(v)}\n" for k, v in run.items()) + tasks
