"""The journal of a run: one JSON object in each line, only ever added at the end, and on the disk before we go on.

Everything that night-shift knows about a run is made from these lines, so a run that was killed and one that is still
going look the same from here. The file lies in git's own folder, where no commit and no `git clean` finds it.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

FORMAT = 1
Record = dict[str, Any]


class JournalError(Exception):
    pass


class Lock:
    """One night-shift at a time in a repository. The system frees the lock when its owner ends, however it ends, so

    there is never an old lock to delete by hand.
    """

    def __init__(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        self.fd = os.open(folder / "lock", os.O_RDWR | os.O_CREAT)
        try:
            if sys.platform == "win32":
                import msvcrt

                os.lseek(self.fd, 1000, os.SEEK_SET)  # behind the text, because Windows does not let others read a locked part
                msvcrt.locking(self.fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.lseek(self.fd, 0, os.SEEK_SET)
            owner = os.read(self.fd, 20).decode("ascii", "replace").strip()
            os.close(self.fd)
            raise JournalError(
                f"Another night-shift works in the repository (process {owner or 'unknown'}). Wait for it, or stop it. "
                "If that process has ended, a program that it had started is still running."
            ) from None
        os.lseek(self.fd, 0, os.SEEK_SET)
        os.write(self.fd, f"{os.getpid():<20}".encode("ascii"))

    def __enter__(self) -> Lock:
        return self

    def __exit__(self, *_: object) -> None:
        os.close(self.fd)


def read(file: Path) -> tuple[list[Record], int]:
    """The records, and how many bytes of the file they fill. What follows is a line that was cut off."""
    data = file.read_bytes()
    lines = data.split(b"\n")
    records: list[Record] = []
    good = 0
    for position, line in enumerate(lines[:-1]):
        try:
            record = json.loads(line)
            if not isinstance(record, dict) or "what" not in record or record.get("n") != position + 1:
                raise ValueError
        except ValueError:
            if position == len(lines) - 2 and not lines[-1]:
                break  # the last line: a power cut can leave zeros there
            said = f"Line {position + 1} of {file} cannot be read, and night-shift does not guess."
            raise JournalError(said) from None
        records.append(record)
        good += len(line) + 1
    return records, good


class Journal:
    """The only writer. Open it only while you hold the lock."""

    def __init__(self, file: Path) -> None:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()
        self.records, good = read(file)
        self.cut_line = file.stat().st_size > good
        self.fd = os.open(file, os.O_RDWR | getattr(os, "O_BINARY", 0))
        os.ftruncate(self.fd, good)
        os.lseek(self.fd, 0, os.SEEK_END)
        if sys.platform != "win32":  # the name of a new file has to reach the disk as well
            folder = os.open(file.parent, os.O_RDONLY)
            os.fsync(folder)
            os.close(folder)

    def write(self, what: str, **more: Any) -> None:
        record = {"n": len(self.records) + 1, "at": datetime.now(UTC).isoformat(timespec="seconds"), "what": what, **more}
        line = json.dumps(record).encode("ascii") + b"\n"
        while line:
            line = line[os.write(self.fd, line) :]
        os.fsync(self.fd)
        self.records.append(record)

    def close(self) -> None:
        os.close(self.fd)


@dataclass
class Attempt:
    task: str
    number: int
    at: str
    how: str = ""
    seconds: float = 0.0
    usage: Record | None = None
    result: str = "cut off"  # "refused", "passed", or it was lost in a stop
    kind: str = ""  # of the refusal
    reason: str = ""
    report: str = ""
    tree: str = ""
    commit: str = ""

    @property
    def dollars(self) -> float | None:
        return self.usage.get("dollars") if self.usage else None


@dataclass
class Story:
    """What the lines say, put together."""

    start: Record
    good: str  # the last commit that passed
    parent: str  # the one before it
    passed: list[str] = field(default_factory=list)  # tasks, in the order in which their checks joined the old ones
    already: list[str] = field(default_factory=list)  # those among them that needed no work
    ended: dict[str, str] = field(default_factory=dict)  # tasks that will not be tried again, and why
    aside: list[str] = field(default_factory=list)  # tasks at which the worker failed; a later session tries them again
    red: list[str] = field(default_factory=list)  # tasks whose check was seen failing before the work
    attempts: list[Attempt] = field(default_factory=list)
    named_costs: list[float] = field(default_factory=list)  # what a person said about attempts without a bill
    session: int = 0  # attempts that were made before this session
    settled: int = 0  # attempts, from the first one on, whose costs a person has settled
    ceiling: float | None = None  # dollars
    configuration: Record = field(default_factory=dict)  # git's settings when the last session began, as hashes
    stop: str = ""  # why the last session ended, or "" if it is running, was killed or came to the end of the list
    over: bool = False
    seconds: float = 0.0

    @property
    def unknown(self) -> list[Attempt]:
        return [a for a in self.attempts[self.settled :] if a.dollars is None]

    @property
    def spent(self) -> float:
        return sum(a.dollars for a in self.attempts if a.dollars is not None) + sum(self.named_costs)

    @property
    def dearest(self) -> float:
        """A sum that a person has named counts as one attempt here, because we do not know how it was divided."""
        return max([a.dollars for a in self.attempts if a.dollars is not None] + self.named_costs, default=0.0)

    @property
    def made(self) -> list[str]:
        """Tasks with a commit. A check that passed before any work has shown nothing about work."""
        return [t for t in self.passed if t not in self.already]

    @property
    def failing(self) -> list[Attempt]:
        """The last attempts of this session, as far back as the worker did nothing but fail."""
        row: list[Attempt] = []
        for a in reversed(self.attempts[self.session :]):
            if a.kind != "worker":
                break
            row.append(a)
        return row

    @property
    def lost(self) -> bool:
        """Is there an attempt in this session that did not come to its end?"""
        return len(self.attempts) > self.session and self.attempts[-1].result == "cut off"

    def refused(self, task: str) -> list[Attempt]:
        return [a for a in self.attempts if a.task == task and a.result == "refused"]


def story(records: list[Record]) -> Story:
    try:
        return told(records)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError) as error:
        raise JournalError(f"A line of the journal is not complete ({type(error).__name__}: {error}).") from None


def told(records: list[Record]) -> Story:
    first = records[0]
    if first["what"] != "start" or first.get("format") != FORMAT:
        raise JournalError("This journal was written by another version of night-shift.")
    if not all(isinstance(first.get(k), str) for k in ("name", "branch", "base", "commit", "list", "list_file")):
        raise JournalError("The first line of the journal is not complete.")
    s = Story(first, good=first["commit"], parent=first["commit"], ceiling=first["max_dollars"])
    began = datetime.fromisoformat(first["at"])
    before = began
    for r in records:
        at = datetime.fromisoformat(r["at"])
        match r["what"]:
            case "ready":
                s.configuration = r["configuration"]
            case "resume":
                if s.stop != "cost unknown":  # with a ceiling, each failure without a bill stops the run, and they still add up
                    s.session = len(s.attempts)
                s.stop, s.over, s.ceiling = "", False, r["max_dollars"]
                s.seconds += (before - began).total_seconds()  # the hours between two sessions are not working time
                began = at
            case "cost":
                s.named_costs.append(r["dollars"])
                s.settled = len(s.attempts)
            case "first":
                (s.passed if r["passes"] else s.red).append(r["task"])
                if r["passes"]:
                    s.already.append(r["task"])
            case "attempt":
                s.attempts.append(Attempt(r["task"], r["number"], r["at"]))
                s.aside = [t for t in s.aside if t != r["task"]]
            case "aside":
                s.aside.append(r["task"])
            case "worker":
                a = s.attempts[-1]
                a.how, a.seconds, a.usage = r["how"], r["seconds"], r["usage"]
            case "refuse":
                a = s.attempts[-1]
                a.result, a.kind, a.reason, a.report, a.tree = "refused", r["kind"], r["reason"], r["report"], r["tree"]
            case "accept":
                a = s.attempts[-1]
                a.result, a.tree, a.commit = "passed", r["tree"], r["commit"]
                s.parent, s.good = r["parent"], r["commit"]
                s.passed.append(r["task"])
            case "end_task":
                s.ended[r["task"]] = r["why"]
            case "stop":
                s.stop = r["why"]
            case "end":
                s.over, s.stop = True, r.get("why", s.stop)
        before = at
    s.seconds += (before - began).total_seconds()
    return s
