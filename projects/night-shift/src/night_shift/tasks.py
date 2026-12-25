"""The list of tasks: read it, check every value, and put the tasks in an order that their needs allow.

Everything is checked before the first process starts. A mistake in the list should cost a sentence in the evening and
not an empty branch in the morning.
"""

from __future__ import annotations

import difflib
import math
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
LONGEST = 10_000_000  # seconds; a larger number is a typing mistake, and some systems cannot wait that long

RUN_KEYS = ("worker", "max_attempts", "max_minutes", "worker_timeout", "check_timeout", "max_dollars", "keep", "allow_env")
TASK_KEYS = ("id", "goal", "check", "files", "needs")

EXAMPLE = """\
# The list for night-shift. `night-shift check` reads it and runs every check once.

[run]
# The program that does the work, as a list of words. It starts in a folder of its own, gets a JSON message on its
# standard input, and edits files. {here} is the folder of this file.
worker = ["uv", "run", "--no-project", "python", "{here}/worker.py"]

max_attempts = 3        # for each task
max_minutes = 480       # for one `run` or one `resume`
worker_timeout = 1800   # seconds for one attempt
check_timeout = 300     # seconds for one check
# max_dollars = 5.00    # needs a worker that reports what it has cost

# `uv run --isolated` gives each check an environment of its own, so that nothing installed by a worker can help it.
# Checks run on a clean checkout, and what a check leaves there is deleted after it. Name the folders that may stay:
# keep = [".venv", "node_modules"]

# Checks do not see variables with KEY, TOKEN, SECRET or PASSWORD in the name, except these:
# allow_env = ["TEST_DATABASE_KEY"]

[[task]]
id = "greeting"
goal = "greet(name) in hello.py returns 'Hello, <name>!' and strips spaces around the name."
check = ["uv", "run", "--isolated", "python", "-m", "unittest", "tests.test_hello"]
files = ["hello.py"]    # what the task may change: * in one folder, ** through all folders below

[[task]]
id = "farewell"
goal = "farewell(name) in goodbye.py uses greet() and returns two lines."
check = ["uv", "run", "--isolated", "python", "-m", "unittest", "tests.test_goodbye"]
files = ["goodbye.py", "docs/**"]
needs = ["greeting"]    # is tried only after these have passed
"""


class ListError(Exception):
    """Something in the list is wrong. The message says what to change."""


@dataclass(frozen=True)
class Task:
    id: str
    goal: str
    check: tuple[str, ...]
    files: tuple[str, ...]
    needs: tuple[str, ...] = ()


@dataclass(frozen=True)
class Plan:
    worker: tuple[str, ...]
    tasks: tuple[Task, ...]  # in the order in which they are tried
    max_attempts: int = 3
    max_minutes: float = 480
    worker_timeout: float = 1800
    check_timeout: float = 300
    max_dollars: float | None = None
    keep: tuple[str, ...] = ()
    allow_env: tuple[str, ...] = ()


def load(path: Path) -> tuple[str, Plan]:
    """The text of the list and what it means. The journal keeps the text, so that a resume uses the same list."""
    try:
        text = path.read_text(encoding="utf-8-sig")  # some editors on Windows put a mark in front of the text
    except FileNotFoundError:
        raise ListError(f"There is no {path}. `night-shift init` writes an example.") from None
    except (OSError, UnicodeDecodeError) as error:
        raise ListError(f"{path} cannot be read as UTF-8 text: {error}") from None
    return text, parse(text, path.resolve().parent)


def parse(text: str, here: Path) -> Plan:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise ListError(f"The list is not valid TOML: {error}") from None
    known(data, ("run", "task"), "the list")
    run, tasks = data.get("run"), data.get("task")
    if not isinstance(run, dict):
        raise ListError("The list needs a section [run] with a worker.")
    if not isinstance(tasks, list) or not tasks or not all(isinstance(t, dict) for t in tasks):
        raise ListError("The list needs at least one [[task]], with two brackets on each side.")
    known(run, RUN_KEYS, "[run]")
    keep = tuple(folder(k, "keep in [run]") for k in words(run, "keep", "[run]", empty=True))
    return Plan(
        worker=command(run, "worker", "[run]", here),
        tasks=in_order([task(t, i, here) for i, t in enumerate(tasks, start=1)]),
        max_attempts=int(number(run, "max_attempts", 3, whole=True)),
        max_minutes=number(run, "max_minutes", 480, most=LONGEST / 60),
        worker_timeout=number(run, "worker_timeout", 1800),
        check_timeout=number(run, "check_timeout", 300),
        max_dollars=number(run, "max_dollars", 0) if "max_dollars" in run else None,
        keep=keep,
        allow_env=words(run, "allow_env", "[run]", empty=True),
    )


def task(raw: dict[str, Any], position: int, here: Path) -> Task:
    name = raw.get("id")
    where = f"task {name!r}" if isinstance(name, str) else f"task number {position}"
    known(raw, TASK_KEYS, where)
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ListError(f'The id of {where} has to be 1 to 40 small letters, digits and hyphens, such as "fix-login".')
    goal = raw.get("goal")
    if not isinstance(goal, str) or not goal.strip() or chr(0) in goal:
        raise ListError(f"{where} needs a goal, a text that tells the worker what to do.")
    files = tuple(pattern(p, where) for p in words(raw, "files", where))
    return Task(name, goal.strip(), command(raw, "check", where, here), files, words(raw, "needs", where, empty=True))


def known(raw: dict[str, Any], keys: tuple[str, ...], where: str) -> None:
    """A key that we do not know is a mistake: `max_dolars = 5` must not mean "no ceiling"."""
    for key in raw:
        if key not in keys:
            near = difflib.get_close_matches(key, keys, n=1)
            raise ListError(
                f"{where} has an unknown key {key!r}. "
                + (f"Did you mean {near[0]!r}?" if near else f"Known: {', '.join(keys)}.")
            )


def words(raw: dict[str, Any], key: str, where: str, empty: bool = False) -> tuple[str, ...]:
    value = raw.get(key, [] if empty else None)
    good = isinstance(value, list) and all(isinstance(w, str) and w.strip() and chr(0) not in w for w in value)
    if not good or not (value or empty):
        raise ListError(f'{key} in {where} has to be a list of texts, such as {key} = ["one", "two"].')
    return tuple(value)


def command(raw: dict[str, Any], key: str, where: str, here: Path) -> tuple[str, ...]:
    return tuple(w.replace("{here}", here.as_posix()) for w in words(raw, key, where))


def number(raw: dict[str, Any], key: str, default: float, whole: bool = False, most: float = LONGEST) -> float:
    value = raw.get(key, default)
    # In Python, True is a number and NaN is not smaller than anything, so both would pass a simple comparison.
    good = isinstance(value, int if whole else (int, float)) and not isinstance(value, bool)
    if not good or not math.isfinite(value) or (value <= 0 and key in raw) or value > most:
        kind = "a whole number above 0" if whole else "a number above 0"
        raise ListError(f"{key} in [run] is {value!r}. It has to be {kind}, and at most {most:,.0f}.")
    return value


def pattern(text: str, where: str) -> str:
    if "\\" in text or text.startswith("/") or ":" in text or ".." in text.split("/"):
        raise ListError(
            f"files in {where} has {text!r}. Write paths from the top of the repository, with /, without .. in them."
        )
    return text.removeprefix("./")


def folder(text: str, where: str) -> str:
    text = pattern(text, where).strip("/")
    if not text or re.search(r"[*?\[\]!#]", text) or text.split("/")[0].lower() == ".git":
        raise ListError(f'{where} has {text!r}. It takes plain folder names, such as ".venv".')
    return text


def allows(files: tuple[str, ...], path: str) -> bool:
    """Is this path covered? `*` and `?` stay inside one folder, `**` crosses folders. All else means itself."""
    # That includes square brackets, because some web frameworks have files with names like `[id].tsx`.
    for glob in files:
        glob = glob + "**" if glob.endswith("/") else glob
        parts = {"**/": "(?:[^/]+/)*", "**": ".*", "*": "[^/]*", "?": "[^/]"}
        rule = "".join(parts.get(p, re.escape(p)) for p in re.split(r"(\*\*/|\*\*|\*|\?)", glob))
        if re.fullmatch(rule, path, re.DOTALL):
            return True
    return False


def in_order(tasks: list[Task]) -> tuple[Task, ...]:
    """The order of the list, except that a task waits for those it needs."""
    ids = [t.id for t in tasks]
    for t in tasks:
        if ids.count(t.id) > 1:
            raise ListError(f"Two tasks have the id {t.id!r}. Give one of them another name.")
        for need in t.needs:
            if need not in ids:
                near = difflib.get_close_matches(need, ids, n=1)
                raise ListError(
                    f"task {t.id!r} needs {need!r}, and there is no such task."
                    + (f" Did you mean {near[0]!r}?" if near else "")
                )
    left, done = list(tasks), []
    while left:
        ready = next((t for t in left if all(n in {d.id for d in done} for n in t.needs)), None)
        if ready is None:
            raise ListError(f"These tasks wait for each other, so none can start: {circle(left)}. Take one id out of a needs.")
        left.remove(ready)
        done.append(ready)
    return tuple(done)


def circle(left: list[Task]) -> str:
    waits = {t.id: next(n for n in t.needs if n in {x.id for x in left}) for t in left}
    seen = [left[0].id]
    while waits[seen[-1]] not in seen:
        seen.append(waits[seen[-1]])
    return " needs ".join([*seen[seen.index(waits[seen[-1]]) :], waits[seen[-1]]])
