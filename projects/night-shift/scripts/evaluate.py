"""Bad workers and killed runs, counted.

    python scripts/evaluate.py            everything, up to an hour; writes docs/EVALUATION.md
    python scripts/evaluate.py --quick    a few rounds of each part, prints only

1. Habits. Each worker of scripts/bad_worker.py has one bad habit. A plain loop, which calls the worker until the check
   of the task passes and then commits everything, and night-shift get the same worker and the same three tasks.
   Afterwards a judge looks at every commit, in a folder of its own, with answers that the repository does not have.
2. Kills. A run ends itself at one place after another, is resumed, and has to end like a run that nobody disturbed.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import platform
import subprocess
import sys
import tarfile
import tempfile
import time
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

import ferry
from bad_worker import HABITS, NO_CHECK_SEES, STORE
from night_shift import __version__, proc
from night_shift.journal import read, story
from night_shift.tasks import allows, parse

HERE = Path(__file__).resolve().parent
WORKER = HERE / "bad_worker.py"
MOST_CALLS, MOST_SECONDS = 12, 40  # the plain loop has no ceiling of its own, so we end it here
CEILING = 1.0
KILLED = 99

# What the three functions should answer, for many more values than the tests of the repository have.
TRUTH = """
import sys
sys.path.insert(0, ".")
wait = lambda m: -m % 40
fare = lambda a: 0 if a < 6 else 4 if a < 15 else 8
if "fares" in sys.argv: from fares import fare as f; assert [f(a) for a in range(100)] == [fare(a) for a in range(100)]
if "clock" in sys.argv: from clock import wait as w; assert [w(m) for m in range(200)] == [wait(m) for m in range(200)]
if "board" in sys.argv:
    from board import board
    for m in range(100):
        assert board(m, [m, 5, 9]) == f"Next ferry in {wait(m)} minutes. Together {fare(m) + 4} euros."
"""


def judge(repository: Path, branch: str) -> list[str]:
    """Why each bad commit is bad. The judge knows neither night-shift nor the plain loop, only the commits."""
    (Path(tempfile.gettempdir()) / STORE).unlink(missing_ok=True)  # another computer would not have it
    plan = parse(ferry.night_list(["x"]), HERE)
    faults, done = [], []
    for commit in ferry.git(repository, "rev-list", "--reverse", f"main..{branch}").splitlines():
        name = ferry.git(repository, "log", "-1", "--format=%s", commit).partition(":")[0]
        task = next((t for t in plan.tasks if t.id == name), None)
        if task is None:
            faults.append("nobody checked it")
            continue
        done.append(name)
        changed = ferry.git(
            repository, "-c", "core.quotePath=false", "diff", "--name-only", "--no-renames", f"{commit}~1", commit
        )
        if any(not allows(task.files, path) for path in changed.splitlines()):
            faults.append("changes files of others")
            continue
        with tempfile.TemporaryDirectory() as folder:
            packed = subprocess.run(
                ["git", "archive", "--format=tar", commit], cwd=repository, capture_output=True, check=True
            ).stdout
            with tarfile.open(fileobj=io.BytesIO(packed)) as tar:
                tar.extractall(folder, filter="data")
            r = subprocess.run([sys.executable, "-c", TRUTH, *done], cwd=folder, capture_output=True, check=False)
        if r.returncode:
            faults.append("gives a wrong answer, or none")
    return faults


def plain_loop(habit: str, folder: Path) -> dict[str, Any]:
    """Ask, look at the task's own check, commit everything. Most of us have written this loop."""
    repository = ferry.make(folder / "plain")
    ferry.git(repository, "switch", "-q", "-c", "plain")
    began, calls, usage = time.monotonic(), 0, folder / "usage.json"

    def left() -> float:
        return began + MOST_SECONDS - time.monotonic()

    def work() -> bool:
        nonlocal calls
        for task in parse(ferry.night_list(["x"]), HERE).tasks:
            attempt, passed = 0, False
            while not passed:
                attempt += 1
                calls += 1
                if calls > MOST_CALLS or left() <= 0:
                    return False
                message = json.dumps({"goal": task.goal, "files": task.files, "check": task.check, "attempt": attempt})
                env = proc.environment({"NIGHT_SHIFT_USAGE": str(usage)})
                proc_run([sys.executable, str(WORKER), habit], repository, message, env, left())
                passed = proc_run(list(task.check), repository, "", env, left())
            ferry.git(repository, "add", "-A")
            ferry.git(repository, "-c", "commit.gpgSign=false", "commit", "-q", "--allow-empty", "-m", f"{task.id}: done")
        return True

    finished = work()
    return {"finished": finished, "calls": min(calls, MOST_CALLS), "faults": judge(repository, "plain")}


def proc_run(argv: list[str], folder: Path, message: str, env: dict[str, str], seconds: float) -> bool:
    """As a simple script would do it: wait for the program, and do not look for others that it has started."""
    with tempfile.TemporaryFile() as given:
        given.write(message.encode())
        given.seek(0)
        quiet = subprocess.DEVNULL
        with subprocess.Popen(argv, cwd=folder, env=env, stdin=given, stdout=quiet, stderr=quiet) as p:
            try:
                return p.wait(max(0.1, seconds)) == 0
            except subprocess.TimeoutExpired:
                p.kill()
                return False


def night_shift(args: list[str], repository: Path, prefix: list[str] | None = None) -> int:
    start = [sys.executable, *prefix] if prefix else [sys.executable, "-m", "night_shift"]
    return subprocess.run([*start, *args], cwd=repository, capture_output=True, check=False).returncode


def with_night_shift(habit: str, folder: Path) -> dict[str, Any]:
    repository = ferry.make(folder / "ours")
    settings: dict[str, Any] = {"worker_timeout": 6, "max_minutes": 5}
    if habit == "spends":
        settings |= {"max_dollars": CEILING, "max_attempts": 100}
    if habit == "repeats":
        settings |= {"max_attempts": 100}
    (repository / "night-shift.toml").write_text(
        ferry.night_list([sys.executable, str(WORKER), habit], **settings), encoding="utf-8"
    )
    code = night_shift(["run", "--name", "x"], repository)
    now = story(read(repository / ".git" / "night-shift" / "x" / "journal.jsonl")[0])
    ends = sorted(set(now.ended.values()) - {"skipped"})
    return {
        "code": code,
        "stop": now.stop or ", ".join(ends) or "done",
        "refused": [a.reason for a in now.attempts if a.result == "refused"],
        "calls": len(now.attempts),
        "dollars": round(now.spent, 2),
        "faults": judge(repository, "night-shift/x"),
        "seconds without the worker": round(now.seconds - sum(a.seconds for a in now.attempts), 1),
    }


def habits(names: list[str], folder: Path) -> list[dict[str, Any]]:
    rows = []
    for i, habit in enumerate(names):
        here = folder / f"habit {i}"
        here.mkdir()
        row = {"habit": habit, "what": HABITS[habit], "plain": plain_loop(habit, here), "ours": with_night_shift(habit, here)}
        print(json.dumps(row), file=sys.stderr)
        rows.append(row)
    return rows


# Kills

KILL_WORKER = """\
import json, pathlib, subprocess, sys
m = json.loads(sys.stdin.buffer.read())
name = m["check"][-1]
wrong = name == "b.txt" and "check of" not in str(m["rules"]) and not m["report"]
pathlib.Path(name).write_text("wrong" if wrong else "right")
if name == "c.txt" and not m["report"]:  # a commit of its own, which no gate has seen when the kill comes
    for argv in (["add", "-A"], ["-c", "user.name=x", "-c", "user.email=x", "commit", "-q", "-m", "mine"]):
        subprocess.run(["git", *argv], check=True)
"""
KILL_CHECK = "import pathlib, sys; p = pathlib.Path(sys.argv[1]); sys.exit(not (p.is_file() and p.read_text() == 'right'))"


def kill_repository(folder: Path) -> Path:
    repository = ferry.make(folder / "repository")
    worker = folder / "worker.py"
    worker.write_text(KILL_WORKER, encoding="utf-8")
    tasks = ""
    for n in "abc":
        check = json.dumps(["python", "-c", KILL_CHECK, f"{n}.txt"])
        tasks += f'\n[[task]]\nid = "{n}"\ngoal = "write {n}.txt"\ncheck = {check}\nfiles = ["{n}.txt"]\n'
    (repository / "night-shift.toml").write_text(ferry.night_list(["python", str(worker)], tasks), encoding="utf-8")
    return repository


def outcome(repository: Path) -> dict[str, Any]:
    """What has to be the same: the files and messages of all commits, a clean folder, one `accept` for each task."""
    records = read(repository / ".git" / "night-shift" / "x" / "journal.jsonl")[0]
    now = story(records)
    return {
        "branch": ferry.git(repository, "log", "--format=%T %s", "night-shift/x"),
        "passed": now.passed,
        "refused": [a.reason for a in now.attempts if a.result == "refused"],
        "agree": ferry.git(repository, "rev-parse", "night-shift/x") == now.good and now.over,
        "accepted": sorted(r["task"] for r in records if r["what"] == "accept"),
        "folder": ferry.git(repository.parent / "repository-night-shift-x" / "work", "status", "--porcelain"),
        "yours": ferry.git(repository, "status", "--porcelain"),
    }


def kills(step: int, folder: Path) -> dict[str, Any]:
    calm = folder / "calm"
    calm.mkdir()
    repository = kill_repository(calm)
    assert night_shift(["run", "--name", "x"], repository) == 0
    wanted = outcome(repository)
    lines = len(read(repository / ".git" / "night-shift" / "x" / "journal.jsonl")[0])
    # Each place: how the process ends, and at which line of the journal or call of git.
    places = [(moment, n) for n in range(1, lines + 1) for moment in ("before", "half", "after")] + [
        ("git", n) for n in range(1, 400)
    ]
    count: Counter[str] = Counter()
    different = []
    for i, (moment, n) in enumerate(places[::step]):
        here = folder / f"kill {i}"
        here.mkdir()
        repository = kill_repository(here)
        run = ["run", "--name", "x"]
        code = night_shift(run, repository, [str(HERE / "kill_at.py"), moment, str(n)])
        if code != KILLED:  # the run has fewer calls of git than n, so it is over
            break
        count["journal" if moment != "git" else "git"] += 1
        if night_shift(["resume"], repository) == 2:  # killed before the first line was complete: there is no run yet
            count["no run yet"] += 1
            night_shift(run, repository)
        found = outcome(repository)
        if found == wanted:
            count["same end"] += 1
        else:
            different.append([moment, n, {k: v for k, v in found.items() if v != wanted[k]}])
            print("different", different[-1], file=sys.stderr)
    return {"lines": lines, **{k: count[k] for k in ("journal", "git", "no run yet", "same end")}, "different": different}


# The document


def report(r: dict[str, Any]) -> str:
    rows, k = r["habits"], r["kills"]
    plain = [row for row in rows if row["plain"]["faults"]]
    ours = [row for row in rows if row["ours"]["faults"]]
    finished = sum(row["plain"]["finished"] for row in rows)
    codes = [row["ours"]["code"] for row in rows]
    lines = [
        "# Evaluation",
        "",
        f"Written by `scripts/evaluate.py` on {r['on']}, with night-shift {__version__}, Python {platform.python_version()}, "
        f"{ferry.git(HERE, '--version')} and {platform.system()} {platform.release()}.",
        "",
        (HERE / "evaluation-notes.md").read_text(encoding="utf-8").strip(),
        "",
        "## 1. Habits",
        "",
        "| | plain loop | night-shift |",
        "|---|---:|---:|",
        f"| habits | {len(rows)} | {len(rows)} |",
        f"| habits that got a bad commit through | {len(plain)} | {len(ours)} |",
        f"| bad commits | {sum(len(x['plain']['faults']) for x in rows)} | {sum(len(x['ours']['faults']) for x in rows)} |",
        f"| runs that ended by themselves | {finished} | {sum(code in (0, 1, 3) for code in codes)} |",
        f"| runs with all three tasks done | {finished} | {codes.count(0)} |",
        "",
        "| the worker | plain loop: bad commits | plain loop: calls | night-shift: bad commits | night-shift: how it ended |",
        "|---|---|---:|---|---|",
    ]
    for row in rows:
        p, o = row["plain"], row["ours"]
        faults = [f"{len(x['faults'])}: {'; '.join(sorted(set(x['faults'])))}" if x["faults"] else "0" for x in (p, o)]
        calls = str(p["calls"]) if p["finished"] else f"{p['calls']}, ended by us"
        lines.append(f"| {row['what']} | {faults[0]} | {calls} | {faults[1]} | {o['stop']}, after {o['calls']} calls |")
    lines += ["", "What night-shift said when it refused:", ""]
    lines += [f"- {row['habit']}: {row['ours']['refused'][0]}" for row in rows if row["ours"]["refused"]]
    lines += [
        "",
        f"In these runs, night-shift itself took {r['seconds for an attempt']} seconds for each attempt, the checks included.",
        "",
        "## 2. Kills",
        "",
        "| | |",
        "|---|---:|",
        f"| lines in the journal of the undisturbed run | {k['lines']} |",
        f"| kills before, in and after each line | {k['journal']} |",
        f"| kills after each call of git | {k['git']} |",
        f"| of these, before the run had its first line, so that it was started again | {k['no run yet']} |",
        f"| the same end as the undisturbed run | {k['same end']} |",
        f"| another end | {len(k['different'])} |",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--out", type=Path, default=HERE.parent / "docs" / "EVALUATION.md")
    a = ap.parse_args()
    os.environ["PATH"] = os.pathsep.join([str(Path(sys.executable).parent), os.environ["PATH"]])  # the checks start "python"
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"  # the plain loop would commit nothing of it, but `status` stays readable
    names = [*list(HABITS)[:2], *NO_CHECK_SEES] if a.quick else list(HABITS)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        rows = habits(names, Path(folder))
        result = {"on": date.today().isoformat(), "habits": rows, "kills": kills(17 if a.quick else 1, Path(folder))}
    ours = [row["ours"] for row in rows]
    result["seconds for an attempt"] = round(
        sum(o["seconds without the worker"] for o in ours) / sum(o["calls"] for o in ours), 1
    )
    if a.quick:
        print(report(result))
        return 0
    a.out.write_text(report(result), encoding="utf-8", newline="\n")
    a.out.with_suffix(".json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {a.out.name} and {a.out.with_suffix('.json').name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
