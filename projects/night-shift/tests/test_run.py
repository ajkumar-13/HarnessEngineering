"""How a run stops, how it goes on, and what the commands say."""

import json
import os
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from conftest import Night
from night_shift import cli, journal, place, shift
from night_shift.journal import JournalError, Lock
from night_shift.place import GitError

RIGHT = "P(task).write_text('right')"
Out = pytest.CaptureFixture[str]


def test_every_way_a_task_can_end(night: Night, capsys: Out) -> None:
    code = """
if task == "b.txt": P(task).write_text(str(n))          # another wrong change each time
elif task == "c.txt": P(task).write_text("A" * (n % 2))  # goes back and forth
elif task == "e.txt": P(task).write_text("right")
"""
    ready = {"check": ["python", "-c", "pass", "a.txt"]}
    tasks = {"d.txt": {"needs": ["b"]}, "a.txt": ready, "b.txt": {}, "c.txt": {}, "e.txt": {"needs": ["a"]}}
    night.tasks(code, tasks, max_attempts=3)
    assert night("run") == 1
    now = night.story
    assert (now.already, now.passed, now.over, now.stop) == (["a"], ["a", "e"], True, "")
    assert now.ended == {"b": "attempts used up", "c": "no progress", "d": "skipped"}
    assert [len(now.refused(t)) for t in "abcd"] == [0, 3, 3, 0]
    assert night.log() == ["e: do e.txt"]
    capsys.readouterr()
    assert night("status") == 0 and "already passes" in (said := capsys.readouterr().out) and "finished: at the end" in said
    assert night("report", "n", "--out", "../report.md") == 0
    text = (night.folder / "report.md").read_text(encoding="utf-8")
    assert "Passed: 1 of 5, already passing: 1\n" in text
    assert "Attempt 3 (0 s): refused, because its check ended with exit code 1" in text
    assert night("resume") == 2 and "is finished" in capsys.readouterr().err


def costs(night: Night, *dollars: str, ceiling: float = 1.0) -> int:
    """One task for each attempt, and each attempt writes its bill, given as the text of the file."""
    tasks = {f"{chr(97 + i)}.txt": {} for i in range(len(dollars))}
    bills = dict(zip(tasks, dollars, strict=True))
    code = f"{RIGHT}\nbill = {bills!r}[task]\nif bill: P(os.environ['NIGHT_SHIFT_USAGE']).write_text(bill)"
    night.tasks(code, tasks, max_dollars=ceiling)
    return night("run")


def test_the_dollars_are_asked_before_an_attempt(night: Night, capsys: Out) -> None:
    """0.10 and 0.60 are spent. Another 0.60 would make 1.30, so the third attempt does not start."""
    assert costs(night, '{"dollars": 0.1}', '{"dollars": 0.6, "input_tokens": 9}', '{"dollars": 0.1}') == 3
    now = night.story
    assert now.stop == "dollars" and len(now.attempts) == 2 and now.spent == pytest.approx(0.7)
    assert "would cross 1.00" in capsys.readouterr().out
    assert night("resume") == 3, "the money is spent for the whole run, not for one session"
    assert night("resume", "--max-dollars", "1.3") == 0 and len(night.log()) == 3
    capsys.readouterr()
    assert night("report") == 0 and "0.80 dollars, as the worker said" in capsys.readouterr().out


def test_an_unknown_cost_is_not_zero(night: Night, capsys: Out) -> None:
    assert costs(night, "", '{"dollars": 0.1}') == 3
    assert night.story.stop == "cost unknown" and len(night.log()) == 1, "the work that has passed is kept"
    assert night("resume") == 2 and "--unknown-cost" in capsys.readouterr().err
    assert night("resume", "--unknown-cost", "0.95") == 3 and night.story.stop == "dollars"
    assert night("resume", "--max-dollars", "2") == 0 and night.story.spent == pytest.approx(1.05)
    capsys.readouterr()
    assert night("report") == 0 and "1.05 dollars, as the worker and you said" in capsys.readouterr().out


def test_a_bill_that_is_none(tmp_path: Path) -> None:
    class Here:
        usage = tmp_path / "usage.json"

    def read(said: str) -> dict | None:
        Here.usage.write_text(said)
        return shift.read_usage(Here)  # type: ignore[arg-type]

    assert shift.read_usage(Here) is None  # type: ignore[arg-type]
    assert read('{"dollars": 0}') == {"dollars": 0} and read('{"dollars": -1, "input_tokens": 5}') == {"input_tokens": 5}
    for value in ("NaN", "1e999", "-Infinity", "true", '"0.1"', "null", "-0.1", "[]"):
        assert read(f'{{"dollars": {value}}}') is None, value
    for text in ("[1]", "{", "\0", "", "[" * 60_000, " " * 70_000 + '{"dollars": 1}'):
        assert read(text) is None, text[:20]
    Here.usage.unlink()
    Here.usage.mkdir()
    assert shift.read_usage(Here) is None  # type: ignore[arg-type]


def test_the_minutes_end_an_attempt_and_a_resume_has_new_ones(night: Night) -> None:
    commit = "git('-c', 'user.name=x', '-c', 'user.email=x', 'commit', '-q', '--allow-empty', '-m', 'mine')"
    night.tasks(f"if not (away / 'go').exists(): {commit}; time.sleep(60)\n{RIGHT}", max_minutes=0.05)
    began = time.monotonic()
    assert night("run") == 3
    assert "is lost" in night.records[-1]["said"]
    assert time.monotonic() - began < 15 and night.story.stop == "minutes" and night.story.refused("a") == []
    (night.folder / "go").write_text("")
    night.journal.write_text(night.journal.read_text().replace("max_minutes = 0.05", "max_minutes = 5"))
    assert night("resume") == 0 and [a.result for a in night.story.attempts] == ["cut off", "passed"]
    assert night.log() == ["a: do a.txt"], "the worker's own commit is not on the branch"


def test_timeouts_of_worker_and_check(night: Night) -> None:
    look = "import os, sys, time; t = open('a.txt').read() if os.path.exists('a.txt') else ''; 'slow' in t and time.sleep(60); "
    task = {"check": ["python", "-c", look + "sys.exit('right' not in t)"]}
    code = "if n == 1: time.sleep(60)\nP('a.txt').write_text('right slow' if n == 2 else 'right')"
    night.tasks(code, {"a.txt": task}, worker_timeout=1.5, check_timeout=1.5)
    assert night("run") == 0
    assert [kind for kind, _ in night.reasons()] == ["limit", "check"]
    assert all("was stopped after" in reason for _, reason in night.reasons())


def test_a_polite_end_is_an_interruption(night: Night) -> None:
    """Ctrl+Break on Windows and SIGTERM elsewhere. The worker ends with us, and nothing that it wrote is committed."""
    night.tasks(
        "P('a.txt').write_text('right'); (away / 'started').write_text(''); time.sleep(2.5); (away / 'late').write_text('')"
    )
    group = subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0
    p = subprocess.Popen(
        [sys.executable, "-m", "night_shift", "run", "--name", "n"],
        cwd=night.repo,
        stdout=subprocess.DEVNULL,
        creationflags=group,
    )
    while not (night.folder / "started").exists():
        time.sleep(0.05)
    assert night("status") == 0, "somebody may look while it runs"
    p.send_signal(signal.CTRL_BREAK_EVENT if sys.platform == "win32" else signal.SIGTERM)
    assert p.wait(20) == 1 and night.story.stop == "interrupted" and night.log() == []
    time.sleep(max(0, 2.8 - (time.time() - (night.folder / "started").stat().st_mtime)))
    assert not (night.folder / "late").exists()


def test_folders_that_are_gone(night: Night, monkeypatch: pytest.MonkeyPatch) -> None:
    """A folder that cannot be put back stops the run. A folder that is gone, or whose .git is gone, is made again."""

    def broken(*_: object) -> None:
        raise GitError("the disk is full")

    base = repr(str(night.base))
    gone = f"import shutil; os.chdir('../..'); shutil.rmtree({base}, onerror=lambda f, p, _: (os.chmod(p, 0o700), f(p)))"
    night.tasks(f"if n == 1: P('a.txt').write_text('wrong')\nelif n == 2: {gone}\nelse: {RIGHT}")
    with monkeypatch.context() as m:
        m.setattr(place.Place, "put_back", broken)
        assert night("run") == 1 and night.story.stop == "folder trouble"
    place.wipe(night.base / "work")
    place.wipe(night.base / "check" / ".git")
    assert night("resume") == 0 and len(night.log()) == 1 and [k for k, _ in night.reasons()] == ["check", "files"]


def test_starting_and_not_starting(night: Night, capsys: Out, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def said(*args: str) -> str:
        assert night(*args) == 2
        return capsys.readouterr().err

    assert "night-shift init" in said("run")
    assert night("init") == 0 and "exists already" in said("init")
    night.tasks(RIGHT)
    good = night.list.read_text(encoding="utf-8")
    assert "small letters" in said("run", "--name", "../x")
    night.list.write_text(good.replace('"python", "{here}', '"no-such-program", "{here}'), encoding="utf-8")
    assert "worker 'no-such-program' was not found" in said("run")
    night.list.write_text(good.replace("worker.py", "wroker.py"), encoding="utf-8")
    assert "The worker names" in said("run") and "wroker.py" in said("check")
    night.list.write_text(good.replace('check = ["python"', 'check = ["no-such-program"'), encoding="utf-8")
    assert "check of task 'a'" in said("check")
    night.list.write_text(good.replace("[run]", '[run]\nkeep = ["tests"]'), encoding="utf-8")
    assert "has files in it" in said("run")
    night.list.write_text(good, encoding="utf-8")
    night.git("branch", "night-shift/n")
    assert "Choose another name" in said("run")
    night.git("branch", "-D", "night-shift/n")
    assert "no run in the repository" in said("status") and "no run 'x'" in said("report", "x")
    assert not list(night.folder.glob("*night-shift*")) and "night-shift" not in night.git("for-each-ref", "refs/heads")
    with Lock(night.repo / ".git" / "night-shift"):
        assert f"process {os.getpid()}" in said("run")
    monkeypatch.chdir(tmp_path)
    assert cli.main(["run", "--list", str(night.list)]) == 2 and "not inside the working tree" in capsys.readouterr().err
    subprocess.run(["git", "init", "-q", "."], check=True)
    assert cli.main(["run", "--list", str(night.list)]) == 2 and "no commit yet" in capsys.readouterr().err


def test_check_runs_every_check_and_leaves_nothing(night: Night, capsys: Out) -> None:
    tasks = {
        "a.txt": {},
        "b.txt": {"check": ["python", "-c", "pass"]},
        "c.txt": {"check": ["python", "-c", "open('fares.py', 'w').close(); exit(1)"]},
        "d.txt": {"check": ["python", "-c", "import time; time.sleep(30)", "tests.test_fares"], "files": ["tests/**"]},
    }
    night.tasks(RIGHT, tasks, check_timeout=1.5)
    before = night.git("for-each-ref"), night.git("status", "--porcelain")
    assert night("check") == 1
    a, b, c, warning, d, end = capsys.readouterr().out.splitlines()
    assert "a: fails, as it should" in a and "PASSES ALREADY" in b and "changes files of the repository: fares.py" in c
    assert warning == "d: the worker may change tests/test_fares.py, which its own check names"
    assert "d: TROUBLE, the check was stopped after" in d and end == "3 of 4 checks need a look."
    assert (night.git("for-each-ref"), night.git("status", "--porcelain")) == before
    assert not list(night.folder.glob("*night-shift*")) and len(night.git("worktree", "list").splitlines()) == 1


def test_an_unfinished_run_an_edited_list_and_a_moved_branch(night: Night, capsys: Out) -> None:
    night.tasks(f"{RIGHT}\nif n == 1 and task == 'b.txt': git('config', 'x.y', 'z')", {"a.txt": {}, "b.txt": {}})
    assert night("run") == 1 and night.story.passed == ["a"]
    assert night("run", "--name", "other") == 2 and "night-shift resume" in capsys.readouterr().err
    assert night("close") == 2 and "--give-up" in capsys.readouterr().err
    good = night.git("rev-parse", "night-shift/n")
    night.git("update-ref", "refs/heads/night-shift/n", "main")
    assert night("resume", "--settings-ok") == 2
    err = capsys.readouterr().err
    assert (
        good in err
        and "Nothing was changed" in err
        and night.git("rev-parse", "night-shift/n") == night.git("rev-parse", "main")
    )
    night.git("update-ref", "refs/heads/night-shift/n", good)
    night.list.write_text("nonsense")
    assert night("resume", "--settings-ok") == 0 and "goes on with the list it started with" in capsys.readouterr().out
    assert night.log() == ["a: do a.txt", "b: do b.txt"]


def test_a_worker_that_fails_at_one_task_does_not_end_the_night(night: Night, capsys: Out) -> None:
    """Task a is set aside, b has to wait for it, and the others go on. The next session tries a again, after the rest."""
    code = "ok = (away / 'ok').exists()\nif task == 'a.txt' and not ok or n == 1: sys.exit('no credit left')\n"
    night.tasks(code + RIGHT, {"a.txt": {}, "b.txt": {"needs": ["a"]}, "c.txt": {}, "d.txt": {}}, max_attempts=1)
    assert night("run") == 1
    said = capsys.readouterr().out
    assert "a: set aside, because 3 times in a row the worker ended with exit code 1." in said
    assert "b: waits for a." in said and "Stopped: worker fails. These tasks are still open: a, b." in said
    now = night.story
    assert (now.made, now.ended, now.aside, now.over, now.stop) == (["c", "d"], {}, ["a"], False, "worker fails")
    assert night("status") == 0 and "worker fails" in (said := capsys.readouterr().out) and "not finished" in said
    (night.folder / "ok").write_text("")
    assert night("resume") == 0 and night.story.made == ["c", "d", "a", "b"] and night.story.aside == []


def test_a_worker_that_fails_at_two_tasks_stops_the_run(night: Night, capsys: Out) -> None:
    night.tasks(f"if task in ('a.txt', 'b.txt'): sys.exit(1)\n{RIGHT}", {"a.txt": {}, "b.txt": {}, "c.txt": {}})
    assert night("run") == 1 and "The worker failed 6 times in a row" in capsys.readouterr().out
    assert len(night.story.attempts) == 6 and night.story.aside == ["a", "b"]
    assert night("resume") == 1 and night.story.made == ["c"], "what has not been tried comes first"
    assert len(night.story.attempts) == 13 and not night.story.over
    assert night("resume") == 1 and len(night.story.attempts) == 19, "and each session has an end"


def test_failures_without_a_bill_add_up(night: Night) -> None:
    code = f"if task == 'a.txt': sys.exit(1)\nusage(dollars=0.1)\n{RIGHT}"
    night.tasks(code, {"a.txt": {}, "b.txt": {}}, max_dollars=9)
    assert night("run") == 3
    assert [night("resume", "--unknown-cost", "0") for _ in range(3)] == [3, 3, 1]
    assert night.story.made == ["b"] and night.story.aside == ["a"]


def test_a_worker_that_does_nothing_uses_up_its_attempts(night: Night) -> None:
    night.tasks(f"if task != 'a.txt': {RIGHT}", {"a.txt": {}, "b.txt": {}}, max_attempts=3)
    assert night("run") == 1 and night.log() == ["b: do b.txt"]
    assert night.story.over and night.story.ended == {"a": "attempts used up"}
    assert night.reasons() == [("nothing", "nothing was changed")] * 3


def test_a_task_that_passes_already_is_not_counted_as_passed(night: Night, capsys: Out) -> None:
    night.tasks(RIGHT, {"a.txt": {"check": ["python", "-c", "pass"]}})
    assert night("check") == 1 and "1 of 1 checks need a look" in capsys.readouterr().out
    assert night("run") == 1 and "Passed: 0 of 1, already passing: 1." in capsys.readouterr().out


def test_the_report_says_when_the_branch_is_not_ours(night: Night, capsys: Out) -> None:
    night.tasks(RIGHT)
    assert night("run") == 0 and night("report") == 0 and "Every commit of this run passed" in capsys.readouterr().out
    night.git("update-ref", "refs/heads/night-shift/n", "main")
    assert night("report") == 0
    said = capsys.readouterr().out
    assert "Careful: the branch is at" in said and "Every commit" not in said
    night.git("branch", "-D", "night-shift/n")
    assert night("close") == 0 and "Careful: the branch is at no commit" in capsys.readouterr().out


def test_the_report_is_utf_8_in_a_file(night: Night) -> None:
    night.tasks(RIGHT, {"a.txt": {"goal": "Łódź"}})
    assert night("run") == 0
    argv = [sys.executable, "-m", "night_shift", "report"]
    env = {**os.environ, "PYTHONUTF8": "0", "PYTHONIOENCODING": ""}
    assert "> Łódź" in subprocess.run(argv, cwd=night.repo, env=env, capture_output=True, check=True).stdout.decode("utf-8")


def test_the_worker_of_the_manual(night: Night, monkeypatch: pytest.MonkeyPatch) -> None:
    """It asks a pretended model for a file that does not exist yet."""
    asked = []

    class Model(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            asked.append(self.rfile.read(int(self.headers["Content-Length"])).decode())
            answer = json.dumps({"choices": [{"message": {"content": "right\nand done\n"}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(answer)))
            self.end_headers()
            self.wfile.write(answer)

        def log_message(self, format: str, *args: object) -> None:
            pass

    root = Path(__file__).resolve().parents[1]
    manual = root / "download" / "README.md"  # in the archive for readers, it lies at the top
    text = (manual if manual.exists() else root / "README.md").read_text(encoding="utf-8")
    night.tasks("", {"a.txt": {}}, max_attempts=1)
    (night.folder / "worker.py").write_text(text.split("```python\n")[1].split("```")[0], encoding="utf-8")
    with ThreadingHTTPServer(("127.0.0.1", 0), Model) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        monkeypatch.setenv("WORKER_MODEL", "pretended")
        monkeypatch.setenv("WORKER_URL", f"http://127.0.0.1:{server.server_port}/")
        assert night("run") == 0
        server.shutdown()
    assert "there is none yet" in asked[0] and (night.base / "work" / "a.txt").read_bytes() == b"right\nand done\n"


def test_a_damaged_journal_stops_only_its_own_run(night: Night, capsys: Out) -> None:
    night.tasks(RIGHT)
    assert night("run") == 0 and night("close") == 0
    first, second, *others = night.journal.read_bytes().split(b"\n")
    night.journal.write_bytes(b"\n".join([first, b"noise", *others]))
    assert night("run", "--name", "other") == 0 and night("status") == 0 and "Line 2 of" in capsys.readouterr().err
    assert night("report", "n") == 2 and night("run") == 2
    line = json.loads(first)
    without = [{k: v for k, v in line.items() if k != key} for key in ("commit", "branch")]
    for damaged in (*without, line | {"list": "nonsense"}):
        night.journal.write_bytes(b"\n".join([json.dumps(damaged).encode(), second, *others]))
        capsys.readouterr()
        assert night("close", "n") == 2 and night("status") == 0
        err = capsys.readouterr().err
        assert "is damaged" in err and str(night.base) in err and "git worktree prune" in err


def test_check_uses_no_folder_of_others(night: Night, capsys: Out) -> None:
    night.tasks(RIGHT)
    assert night("run", "--name", "only-checks") == 0 and night("check") == 0
    assert (night.folder / "the ferry-night-shift-only-checks" / "work").exists()
    ours = night.folder / "the ferry-night-shift-only_checks"
    ours.mkdir()
    (ours / "mine.txt").write_text("the only copy")
    assert night("check") == 2 and "something else in it" in capsys.readouterr().err and os.listdir(ours) == ["mine.txt"]
    (ours / "mine.txt").rename(ours / "check")
    assert night("check") == 2 and (ours / "check").read_text() == "the only copy"
    (ours / "check").unlink()
    ours.rmdir()
    ours.write_text("a file")
    assert night("check") == 2 and "something else in it" in capsys.readouterr().err
    ours.unlink()
    assert night.killed("git", 12, "check") == 99 and (ours / "check").exists()
    assert night("check") == 0 and not ours.exists()


def test_giving_up(night: Night) -> None:
    night.tasks("git('config', 'x.y', 'z')")
    assert night("run") == 1 and night("close", "n", "--give-up") == 0 and night.story.over
    night.tasks(RIGHT)
    assert night("run", "--name", "again") == 0
    assert cli.stop_of(night.story) == "given up"


# The journal


def lines(tmp_path: Path, tail: bytes) -> Path:
    file = tmp_path / "journal.jsonl"
    book = journal.Journal(file)
    book.write("start", format=1, commit="c", max_dollars=None)
    book.write("ready", configuration="x")
    book.close()
    file.write_bytes(file.read_bytes() + tail)
    return file


@pytest.mark.parametrize(
    "tail", [b'{"n": 3, "wh', b"\0\0\0\0\0", b"\0\0\0\n", b"\xff\xfe"], ids=["half", "zeros", "zero line", "noise"]
)
def test_a_half_line_at_the_end_is_dropped(tmp_path: Path, tail: bytes) -> None:
    file = lines(tmp_path, tail)
    assert len(journal.read(file)[0]) == 2
    book = journal.Journal(file)
    assert book.cut_line
    book.write("end")
    book.close()
    assert [r["what"] for r in journal.read(file)[0]] == ["start", "ready", "end"]


@pytest.mark.parametrize("bad", [b"{", b'{"n": 9, "what": "ready"}', b'"ready"', b""], ids=["half", "number", "text", "empty"])
def test_a_damaged_line_before_the_end_is_an_error(tmp_path: Path, bad: bytes) -> None:
    file = lines(tmp_path, b'{"n": 3, "what": "end"}\n')
    first, _, last, _ = file.read_bytes().split(b"\n")
    file.write_bytes(b"\n".join([first, bad, last, b""]))
    with pytest.raises(JournalError, match="Line 2"):
        journal.read(file)


def test_a_journal_of_another_version() -> None:
    with pytest.raises(JournalError, match="another version"):
        journal.story([{"what": "start", "format": 2, "commit": "c", "max_dollars": None, "at": "2026-01-01"}])


def test_the_lock_is_free_after_its_owner(tmp_path: Path) -> None:
    code = "import pathlib, sys; from night_shift.journal import Lock; "
    code += f"lock = Lock(pathlib.Path({str(tmp_path)!r})); print('locked', flush=True); sys.stdin.read()"
    p = subprocess.Popen([sys.executable, "-c", code], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    assert p.stdout and p.stdout.readline().strip() == b"locked"
    with pytest.raises(JournalError, match=r"process \d+"):
        Lock(tmp_path)
    p.kill()
    p.communicate()
    with Lock(tmp_path):
        pass


def test_control_characters_are_made_visible(capsys: Out) -> None:
    cli.say("a\x1b[2Jb")
    assert capsys.readouterr().out == "a<1b>[2Jb\n"
