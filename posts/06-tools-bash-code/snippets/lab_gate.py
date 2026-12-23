"""Post 06, section 11: two calls that have to be rejected before anything runs.

One call is well formed and forbidden (it drops a database table). The other has the wrong type (a number where the
schema wants a string). Both go through the project's own registry and bash tool.

An error message alone would not prove much, because a tool could run first and complain afterwards. So each test
also checks that the runner, the function that would start the command, was never called.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "06-tools-bash-code" / "snippets" / "project" / "tools-and-bash" / "src"))
from tools import ToolRegistry, make_bash_tool  # noqa: E402


def recording_registry():
    """A registry whose runner only records commands, and the list that it records into."""
    calls = []
    registry = ToolRegistry([make_bash_tool(lambda command, timeout: (calls.append(command), ("ok", 0))[1])])
    return registry, calls


def test_deny_listed_command_never_runs():
    registry, calls = recording_registry()
    out = registry.dispatch("bash", {"command": "psql -c 'DROP TABLE users;'"})
    assert out.startswith("blocked:") and calls == []
    return out


def test_schema_violation_never_runs():
    registry, calls = recording_registry()
    out = registry.dispatch("bash", {"command": 42})
    assert out.startswith("error: invalid input") and calls == []
    return out


for test in (test_deny_listed_command_never_runs, test_schema_violation_never_runs):
    out = test()
    print(f"{test.__name__}: passed")
    print(f"  {out}")
