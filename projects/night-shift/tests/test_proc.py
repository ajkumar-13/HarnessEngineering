import os
import sys
import time
from pathlib import Path

import pytest

from night_shift import proc

# Starts a child that would write a file one second later, and does not wait for it.
LEAVES_A_CHILD = """
import subprocess, sys
later = "import time, pathlib; time.sleep(1); pathlib.Path('late.txt').write_text('x')"
quiet = subprocess.DEVNULL
subprocess.Popen([sys.executable, "-c", {middle!r}, later], stdin=quiet, stdout=quiet, stderr=quiet)
"""
CHILD = "import sys; exec(sys.argv[1])"
# The one in the middle ends at once, so the last one has no living parent.
ORPHAN = "import subprocess, sys; subprocess.Popen([sys.executable, '-c', sys.argv[1]])"


def python(code: str, folder: Path, seconds: float = 20, stdin: str | None = None) -> proc.Ended:
    return proc.run([sys.executable, "-c", code], folder, os.environ, seconds, stdin)


def test_output_code_and_foreign_letters(tmp_path: Path) -> None:
    ended = python("import sys; sys.stdout.buffer.write(b'gr\\xc3\\xbc\\xc3\\x9fe \\xff'); sys.exit(3)", tmp_path)
    assert (ended.how, ended.code, ended.tail) == ("exit", 3, "grüße \ufffd") and not ended.ok
    assert str(ended) == "ended with exit code 3"


def test_only_the_end_of_a_long_output_is_kept(tmp_path: Path) -> None:
    ended = python("print('x' * 100_000 + 'the end')", tmp_path)
    assert ended.ok and ended.tail.endswith("the end") and len(ended.tail) < proc.TAIL + 100


@pytest.mark.parametrize("middle", [CHILD, ORPHAN])
def test_nothing_stays_after_the_end(tmp_path: Path, middle: str) -> None:
    assert python(LEAVES_A_CHILD.format(middle=middle), tmp_path).ok
    time.sleep(1.6)
    assert not (tmp_path / "late.txt").exists()


def test_a_child_does_get_that_far_if_we_wait(tmp_path: Path) -> None:
    """The test above would mean nothing if the child could not write its file."""
    assert python(LEAVES_A_CHILD.format(middle=ORPHAN) + "import time; time.sleep(1.8)", tmp_path).ok
    assert (tmp_path / "late.txt").exists()


def test_a_timeout_ends_the_whole_tree(tmp_path: Path) -> None:
    began = time.monotonic()
    ended = python(LEAVES_A_CHILD.format(middle=ORPHAN) + "import time; time.sleep(60)", tmp_path, seconds=0.6)
    assert ended.how == "time" and time.monotonic() - began < 6 and "stopped after" in str(ended)
    time.sleep(1.2)
    assert not (tmp_path / "late.txt").exists()


def test_a_flood_is_stopped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(proc, "MOST_OUTPUT", 1_000_000)
    ended = python("while True: print('x' * 10_000)", tmp_path)
    assert ended.how == "output" and "printing more than 1 MB" in str(ended)


def test_input_that_nobody_reads_and_no_input(tmp_path: Path) -> None:
    assert python("pass", tmp_path, stdin="x" * 1_000_000).ok
    assert python("import sys; sys.exit(len(sys.stdin.read()))", tmp_path).ok


def test_a_program_that_is_not_there(tmp_path: Path) -> None:
    for name in ("no-such-program-4711", "./no/such"):
        ended = proc.run([name], tmp_path, os.environ, 5)
        assert ended.how == "start" and name in ended.tail
    broken = tmp_path / "broken.exe"
    broken.write_text("no program")
    broken.chmod(0o755)
    assert proc.run(["./broken.exe"], tmp_path, os.environ, 5).how == "start"


def test_a_program_beside_the_code_is_found_there(tmp_path: Path) -> None:
    (tmp_path / "go.bat").write_text("@echo here\n")
    (tmp_path / "go.sh").write_text("#!/bin/sh\necho here\n")
    (tmp_path / "go.sh").chmod(0o755)
    assert proc.run(["./go.bat" if os.name == "nt" else "./go.sh"], tmp_path, os.environ, 10).tail == "here"


def test_secrets_stay_out(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("MY_API_KEY", "Github_Token", "DB_PASSWORD", "A_SECRET_B", "TEST_KEY", "GIT_DIR"):
        monkeypatch.setenv(name, "x")
    names = {n.upper() for n in proc.without_secrets(["TEST_KEY"])}
    assert not names & {"MY_API_KEY", "GITHUB_TOKEN", "DB_PASSWORD", "A_SECRET_B", "GIT_DIR"}
    assert {"TEST_KEY", "PATH"} <= names
