"""Post 06, section 7: three ways in which a call can be wrong, and where each one is caught.

Every call goes through the project's dispatch() and its bash tool, unchanged. The runner, the function that would
start the command, is replaced by one that writes the command down and starts nothing. For the one command that reaches
it, it answers as `cat` does when a file is missing: an error text and exit status 1.

Look at "runner reached". Two of the three calls are stopped before it, by two different checks.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "06-tools-bash-code" / "snippets" / "project" / "tools-and-bash" / "src"))
from tools import ToolRegistry, make_bash_tool  # noqa: E402

ran = []


def scripted_runner(command, timeout):
    """Record the command; answer as a shell would, without running anything."""
    ran.append(command)
    if command.startswith("cat /tmp/nope"):
        return "cat: /tmp/nope: No such file or directory", 1
    return "", 0


registry = ToolRegistry([make_bash_tool(scripted_runner)])
CALLS = [
    ("schema-invalid", {"cmd": "ls"}),
    ("valid, semantically wrong", {"command": "cat /tmp/nope"}),
    ("valid and dangerous", {"command": "rm -rf /"}),
]
for kind, call in CALLS:
    before = len(ran)
    seen = registry.dispatch("bash", call)
    print(f"{kind}: {call}")
    print(f"  loop sees: {seen}")
    print(f"  runner reached: {'yes' if len(ran) > before else 'no'}")
print(f"commands handed to the runner: {ran}")
