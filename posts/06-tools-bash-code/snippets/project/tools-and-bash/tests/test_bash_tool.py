"""The bash tool's safety surface: dangerous commands are refused before running,
and every failure comes back as an observation instead of an exception. The tests at
the end use a real bash, and are skipped where there is none."""
import shlex
import subprocess
import sys
import time

import pytest

from tools.bash_tool import find_bash, make_bash_tool

needs_bash = pytest.mark.skipif(find_bash() is None, reason="no bash on this computer")
PYTHON = shlex.quote(sys.executable)


def recording_runner():
    """A fake runner that records calls, so tests can assert a command never ran."""
    calls: list[str] = []

    def runner(command, timeout):
        calls.append(command)
        return f"ran: {command}", 0

    runner.calls = calls  # type: ignore[attr-defined]
    return runner


def test_safe_command_reaches_the_runner():
    runner = recording_runner()
    tool = make_bash_tool(runner)
    out = tool.run({"command": "echo hi"})
    assert runner.calls == ["echo hi"]
    assert out == "ran: echo hi"


def test_dangerous_commands_blocked_and_never_run():
    runner = recording_runner()
    tool = make_bash_tool(runner)
    for cmd in ["rm -rf /", "sudo rm x", "git push origin main --force",
                "mkfs.ext4 /dev/sda"]:
        assert tool.run({"command": cmd}).startswith("blocked:")
    assert runner.calls == []  # the runner was never reached


def test_nonzero_exit_is_prefixed():
    tool = make_bash_tool(lambda command, timeout: ("boom", 2))
    assert tool.run({"command": "false"}) == "(exit 2) boom"


def test_runner_exception_becomes_an_observation():
    def runner(command, timeout):
        raise TimeoutError("timed out")

    tool = make_bash_tool(runner)
    out = tool.run({"command": "sleep 999"})
    assert out.startswith("error:") and "timed out" in out


@needs_bash
def test_timeout_stops_the_program_and_not_only_the_shell(tmp_path):
    script, late = tmp_path / "slow.py", tmp_path / "late.txt"
    script.write_text("import sys, time\ntime.sleep(4)\nopen(sys.argv[1], 'w').close()\n")
    command = f"{PYTHON} {shlex.quote(script.as_posix())} {shlex.quote(late.as_posix())}; echo end"
    start = time.monotonic()
    out = make_bash_tool(timeout=1).run({"command": command})
    assert out == "error: TimeoutError: stopped after 1 seconds"
    assert time.monotonic() - start < 3
    time.sleep(4)                # by now a program that was still running would have written
    assert not late.exists()


@needs_bash
def test_output_that_is_not_plain_text_survives(tmp_path):
    script = tmp_path / "say.py"
    script.write_text(r"import sys; sys.stdout.buffer.write(b'ok\xe2\x9d\x8f \xff')")
    out = make_bash_tool().run({"command": f"{PYTHON} {shlex.quote(script.as_posix())}"})
    assert out == "ok\u274f \ufffd"      # the last byte is no UTF-8, and only that byte is lost


@needs_bash
def test_the_shell_is_bash_and_keeps_every_line():
    out = make_bash_tool().run({"command": "echo ' one'\necho $((1 + 1))"})
    assert out == " one\n2"


@needs_bash
@pytest.mark.parametrize("command, expected", [
    ("true\nfalse", "(exit 1) (no output)"),
    (r"echo 'a\\b'", r"a\\b"),
    ('X="a";echo${IFS}$X', "a"),
])
def test_the_command_reaches_bash_unchanged(command, expected):
    assert make_bash_tool().run({"command": command}) == expected


@needs_bash
def test_an_interrupt_stops_the_command(monkeypatch):
    started, wait = [], subprocess.Popen.wait

    def interrupted(proc, timeout=None):
        if timeout is not None and not started:     # the runner's own wait, once
            started.append(proc)
            raise KeyboardInterrupt
        return wait(proc, timeout)

    monkeypatch.setattr(subprocess.Popen, "wait", interrupted)
    with pytest.raises(KeyboardInterrupt):
        make_bash_tool(timeout=30).run({"command": "sleep 20; echo end"})
    assert started[0].poll() is not None


@needs_bash
def test_a_command_that_reads_input_does_not_wait():
    assert make_bash_tool(timeout=5).run({"command": "cat"}) == "(no output)"
