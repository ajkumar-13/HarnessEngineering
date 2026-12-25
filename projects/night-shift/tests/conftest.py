from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import ferry
from night_shift import cli
from night_shift.journal import Story

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
PRELUDE = """\
import json, os, pathlib, subprocess, sys, time
m = json.loads(sys.stdin.buffer.read())
task, n, P = m["check"][-1], m["attempt"], pathlib.Path
away = P("..", "..")
def usage(**more): P(os.environ["NIGHT_SHIFT_USAGE"]).write_text(json.dumps(more))
def git(*a): return subprocess.run(["git", *a], check=True, capture_output=True, encoding="utf-8").stdout.strip()
"""
# A check for tests: the file that is named must hold the word "right".
CHECK = "import pathlib, sys; p = pathlib.Path(sys.argv[1]); sys.exit(not (p.is_file() and 'right' in p.read_text()))"


@pytest.fixture(autouse=True)
def nobody(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    """git without the settings and the name of whoever runs the tests, and a fast Python as `python`."""
    settings = tmp_path_factory.getbasetemp() / "gitconfig"
    settings.write_text("[core]\n\tautocrlf = true\n" if os.name == "nt" else "")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(settings))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    # The one behind a virtual environment, because on Windows the other one is a second process each time.
    python = Path(getattr(sys, "_base_executable", sys.executable)).parent
    monkeypatch.setenv("PATH", os.pathsep.join([str(python), str(Path(sys.executable).parent), os.environ["PATH"]]))


@pytest.fixture(scope="session")
def ferry_repository(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return ferry.make(tmp_path_factory.mktemp("prepared") / "ferry")


class Night:
    """A repository with a space and foreign letters in its path, a worker in one line of Python, and the commands."""

    def __init__(self, folder: Path, source: Path) -> None:
        self.folder = folder / "Fähre über Łódź"
        self.repo = self.folder / "the ferry"
        shutil.copytree(source, self.repo)
        self.base = self.folder / "the ferry-night-shift-n"
        self.list = self.repo / "night-shift.toml"

    def tasks(self, code: str, tasks: dict[str, dict] | None = None, **settings) -> None:
        """Each task has a check that wants the word "right" in a file named like the task."""
        worker = self.folder / "worker.py"
        worker.write_text(PRELUDE + code, encoding="utf-8")
        text = ""
        for name, more in (tasks or {"a.txt": {}}).items():
            task = {
                "id": name.partition(".")[0],
                "goal": f"do {name}",
                "check": ["python", "-c", CHECK, name],
                "files": [name],
            } | more
            text += "\n[[task]]\n" + "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in task.items())
        self.list.write_text(ferry.night_list(["python", "{here}/../worker.py"], text, **settings), encoding="utf-8")

    def habit(self, habit: str, **settings) -> None:
        self.list.write_text(
            ferry.night_list([sys.executable, str(SCRIPTS / "bad_worker.py"), habit], **settings), encoding="utf-8"
        )

    def __call__(self, *args: str) -> int:
        if args == ("run",):
            args = ("run", "--name", "n")
        back = Path.cwd()
        os.chdir(self.repo)
        try:
            return cli.main(args)
        finally:
            os.chdir(back)

    def killed(self, moment: str, count: int, *args: str) -> int:
        argv = [sys.executable, str(SCRIPTS / "kill_at.py"), moment, str(count), *args]
        return subprocess.run(argv, cwd=self.repo, capture_output=True, check=False).returncode

    @property
    def journal(self) -> Path:
        return self.repo / ".git" / "night-shift" / "n" / "journal.jsonl"

    @property
    def records(self) -> list[dict]:
        return [json.loads(line) for line in self.journal.read_text().splitlines()]

    @property
    def story(self) -> Story:
        back = Path.cwd()
        os.chdir(self.repo)
        try:
            return cli.Desk().pick("n")[1]
        finally:
            os.chdir(back)

    def git(self, *args: str) -> str:
        return ferry.git(self.repo, *args)

    def log(self) -> list[str]:
        return self.git("log", "--reverse", "--format=%s", "main..night-shift/n").splitlines()

    def reasons(self) -> list[tuple[str, str]]:
        return [(r["kind"], r["reason"]) for r in self.records if r["what"] == "refuse"]


@pytest.fixture
def night(tmp_path: Path, ferry_repository: Path) -> Night:
    return Night(tmp_path, ferry_repository)
