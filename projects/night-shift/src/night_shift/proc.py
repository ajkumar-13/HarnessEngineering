"""Run one program with a clock, and leave nothing of it behind.

A worker or a check may hang, print without end, or start other programs that stay. So its output goes to a file with
a limit, and when it has ended, in whatever way, everything that it has started is ended too.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

MOST_OUTPUT = 50_000_000  # bytes; a program that prints more is stopped before it fills the disk
TAIL = 6_000  # bytes of output that go into a report
SECRET = ("KEY", "TOKEN", "SECRET", "PASSWORD")
# Variables that would send git to another repository, for example when night-shift is started from a git hook.
GIT_PLACE = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY",
    "GIT_NAMESPACE",
    "GIT_PREFIX",
)


@dataclass(frozen=True)
class Ended:
    how: str  # "exit", "time", "output" or "start"
    code: int
    tail: str
    seconds: float

    @property
    def ok(self) -> bool:
        return self.how == "exit" and self.code == 0

    def __str__(self) -> str:
        return {
            "exit": f"ended with exit code {self.code}",
            "time": f"was stopped after {self.seconds:.0f} seconds",
            "output": f"was stopped after printing more than {MOST_OUTPUT // 1_000_000} MB",
            "start": "could not be started",
        }[self.how]


def environment(extra: Mapping[str, str] | None = None) -> dict[str, str]:
    # `git replace` shows other files than those that a commit holds. Nobody here should look through it.
    return {k: v for k, v in os.environ.items() if k not in GIT_PLACE} | {"GIT_NO_REPLACE_OBJECTS": "1"} | dict(extra or {})


def without_secrets(allowed: Sequence[str]) -> dict[str, str]:
    """For checks: they run code that the worker wrote. The names decide, so a secret with a harmless name stays."""
    return {k: v for k, v in environment().items() if k in allowed or not any(word in k.upper() for word in SECRET)}


def find(program: str, folder: Path) -> str | None:
    """The full path of a program. A name with a slash is looked up in the folder where the program will run."""
    if "/" in program or "\\" in program:
        return shutil.which(str(folder / program))
    return shutil.which(program)


def run(
    argv: Sequence[str],
    folder: Path,
    env: Mapping[str, str],
    seconds: float,
    stdin: str | None = None,
    hold: int | None = None,
) -> Ended:
    """`hold` is the file of the run's lock. On POSIX the program inherits it, so a program that outlives a killed

    night-shift keeps the lock, and `resume` refuses while it still works. On Windows the program ends with us.
    """
    began = time.monotonic()
    program = find(argv[0], folder)
    if program is None:
        return Ended("start", -1, f"The program {argv[0]!r} was not found.", 0.0)
    # Files and no pipes: a pipe stays open as long as any grandchild holds it, and a worker may never read its input.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as given:
        given.write((stdin or "").encode("utf-8"))
        given.seek(0)
        try:
            tree = Tree([program, *argv[1:]], folder, env, given, out, hold)
        except OSError as error:
            return Ended("start", -1, str(error), 0.0)
        how, code = "exit", -1
        try:
            while True:
                left = began + seconds - time.monotonic()
                try:
                    code = tree.proc.wait(max(0.0, min(left, 0.2)))
                    break
                except subprocess.TimeoutExpired:
                    pass
                if os.fstat(out.fileno()).st_size > MOST_OUTPUT:
                    how = "output"
                    break
                if left <= 0:
                    how = "time"
                    break
        finally:  # also after Ctrl+C
            tree.end()
        size = out.seek(0, os.SEEK_END)
        out.seek(max(0, size - TAIL))
        tail = out.read(TAIL).decode("utf-8", errors="replace").replace("\r\n", "\n").strip()
    if size > TAIL:
        tail = f"(the last {TAIL} of {size} bytes)\n{tail}"
    return Ended(how, code, tail, time.monotonic() - began)


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    ntdll = ctypes.WinDLL("ntdll")
    HANDLE = wintypes.HANDLE
    kernel32.CreateJobObjectW.restype = HANDLE
    for name, types in {
        "SetInformationJobObject": [HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD],
        "QueryInformationJobObject": [HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p],
        "AssignProcessToJobObject": [HANDLE, HANDLE],
        "TerminateJobObject": [HANDLE, wintypes.UINT],
        "CloseHandle": [HANDLE],
    }.items():
        getattr(kernel32, name).argtypes = types
    ntdll.NtResumeProcess.argtypes = [HANDLE]
    KILL_ON_CLOSE, LIMITS, COUNTS = 0x2000, 9, 1
    SUSPENDED, NO_WINDOW = 0x4, 0x08000000

    class Tree:
        """A job object holds the program and all its descendants, also those whose parent has already ended. Windows

        ends the job when its last handle is closed, so nothing survives a night-shift that is killed.
        """

        def __init__(self, argv: list[str], folder: Path, env: Mapping[str, str], given, out, hold: int | None) -> None:
            self.job = kernel32.CreateJobObjectW(None, None)
            limits = (ctypes.c_ubyte * (144 if ctypes.sizeof(ctypes.c_void_p) == 8 else 112))()
            ctypes.c_uint32.from_buffer(limits, 16).value = KILL_ON_CLOSE  # LimitFlags, after two 64-bit numbers
            # The program starts asleep, so that it cannot start another one before it belongs to the job.
            flags = SUSPENDED | NO_WINDOW
            ready = kernel32.SetInformationJobObject(self.job, LIMITS, limits, len(limits))
            try:
                self.proc = subprocess.Popen(
                    argv, cwd=folder, env=dict(env), stdin=given, stdout=out, stderr=out, creationflags=flags
                )
            except OSError:
                kernel32.CloseHandle(self.job)
                raise
            handle = int(self.proc._handle)  # type: ignore[attr-defined]
            if not (ready and kernel32.AssignProcessToJobObject(self.job, handle)):
                self.proc.kill()
                kernel32.CloseHandle(self.job)
                raise OSError("Windows did not put the program into a job object, so it could not be ended safely.")
            ntdll.NtResumeProcess(handle)

        def end(self) -> None:
            kernel32.TerminateJobObject(self.job, 1)
            counts = (ctypes.c_uint32 * 12)()  # the number of living processes is at byte 40
            for _ in range(100):  # until the files that they held are free again
                kernel32.QueryInformationJobObject(self.job, COUNTS, counts, 48, None)
                if counts[10] == 0:
                    break
                time.sleep(0.05)
            kernel32.CloseHandle(self.job)
            self.proc.wait()

else:

    class Tree:
        """A session of its own holds the program and its descendants, except one that starts a session for itself."""

        def __init__(self, argv: list[str], folder: Path, env: Mapping[str, str], given, out, hold: int | None) -> None:
            fds = () if hold is None else (hold,)
            self.proc = subprocess.Popen(
                argv, cwd=folder, env=dict(env), stdin=given, stdout=out, stderr=out, start_new_session=True, pass_fds=fds
            )

        def end(self) -> None:
            # Nobody may be left in the group, which macOS says in the second way.
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(self.proc.pid, signal.SIGKILL)  # the group outlives its first process
            self.proc.wait()
