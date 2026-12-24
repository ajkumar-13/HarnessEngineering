"""A hook in front of an action can stop it. A hook behind it can only report. This script shows both.

First, the command rm -rf workspace goes through the project's deny-list, and then through the same list with
one more rule. Look at the marker file: is it still there afterwards? Then a file with a bug is written, and a
hook that runs the tests reports it. The file stays on the disk.

Everything happens in a temporary folder that is deleted at the end. The executor stands in for a shell. It
carries out rm -rf <folder> with shutil.rmtree inside the temporary folder, so real files disappear, on Windows
as on Linux. The tests run in a separate Python process. Standard library only.
"""
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "13-hooks-enforcement" / "snippets" / "project" / "hooks" / "src"))
from hook_system.hooks import HookRegistry, deny_list, gated_call, post_edit_tests  # noqa: E402

COMMAND = "rm -rf workspace"
ADDED_RULE = [(r"\brm\s+-(rf|fr)\s+workspace\b", "recursive delete of the workspace")]


def make_executor(cwd: Path, calls: list):
    """Stand in for a shell, for the one command that this demo sends: rm -rf <folder>, below cwd."""
    def execute(tool: str, args: str) -> str:
        calls.append(args)
        argv = shlex.split(args)
        if argv[:2] == ["rm", "-rf"] and len(argv) == 3:
            shutil.rmtree(cwd / argv[2], ignore_errors=True)
        return f"ran: {tool} {args}"
    return execute


def pre_tool(cwd: Path, registry: HookRegistry) -> tuple[str, bool, int]:
    """Make a workspace with a marker file, send the command through the hooks, and see what is left."""
    marker = cwd / "workspace" / "marker.txt"
    marker.parent.mkdir(exist_ok=True)
    marker.write_text("still here\n", encoding="utf-8")
    calls: list = []
    out = gated_call(registry, "bash", COMMAND, make_executor(cwd, calls))
    return out, marker.exists(), len(calls)


def run_tests(cwd: Path):
    """Return a function that tests calc.py as it is on the disk now, in a new Python process."""
    def run() -> tuple[bool, str]:
        r = subprocess.run([sys.executable, "-B", "-c", "import calc; assert calc.add(2, 2) == 4, 'add(2, 2) != 4'"],
                           cwd=cwd, capture_output=True, text=True)
        last = (r.stderr.strip().splitlines() or [""])[-1]
        return r.returncode == 0, last
    return run


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        cwd = Path(tmp)

        # Pre-tool: the project's list blocks rm -rf only on /, ~ and *, so this command gets through.
        shipped = HookRegistry().add_pre_tool(deny_list())
        out, kept, calls = pre_tool(cwd, shipped)
        print(f"shipped deny-list:     {COMMAND!r} -> {out}")
        print(f"  executor calls: {calls}; marker file exists afterwards: {kept}")
        assert out.startswith("ran:") and calls == 1 and not kept

        # The same list and one more rule, as a second pre-tool hook. The first block wins.
        guarded = HookRegistry().add_pre_tool(deny_list()).add_pre_tool(deny_list(ADDED_RULE))
        out, kept, calls = pre_tool(cwd, guarded)
        print(f"with the added rule:   {COMMAND!r} -> {out}")
        print(f"  executor calls: {calls}; marker file exists afterwards: {kept}")
        assert out.startswith("blocked:") and calls == 0 and kept

        # Post-edit: the file is written first. Then the hook runs the tests and reports.
        reports = HookRegistry().add_post_edit(post_edit_tests(run_tests(cwd)))
        broken = "def add(a, b):\n    return a - b\n"
        (cwd / "calc.py").write_text(broken, encoding="utf-8")
        problems = reports.after_edit("calc.py", broken)
        print("post-edit, calc.py written with a bug:")
        print(f"  report: {problems[0]}")
        on_disk = (cwd / "calc.py").read_text(encoding="utf-8") == broken
        print(f"  the broken edit is still on disk: {on_disk}")
        assert len(problems) == 1 and on_disk


if __name__ == "__main__":
    main()
