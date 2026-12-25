"""Offline demo of the tools package.

It builds a registry with the bash tool and sends it three calls: a safe command,
which runs in a real bash, a dangerous one, which the deny-list blocks, and a
malformed one, which the schema check rejects. All three come back as text.
On Windows, bash comes with Git for Windows; without it, the first call says so.
There is no sandbox here.
"""
from .bash_tool import make_bash_tool
from .registry import ToolRegistry


def main() -> None:
    registry = ToolRegistry([make_bash_tool()])

    print("tools exposed to the model:")
    for spec in registry.specs():
        print(f"  - {spec['name']}: {spec['description'][:58]}...")
    print()

    cases = [
        ("safe", {"command": "echo hello from the bash tool"}),
        ("dangerous", {"command": "rm -rf /"}),
        ("malformed", {"cmd": "echo oops"}),   # wrong key -> schema rejects it
    ]
    for label, tool_input in cases:
        result = registry.dispatch("bash", tool_input)
        print(f"[{label:9}] dispatch('bash', {tool_input})")
        print(f"            -> {result}\n")


if __name__ == "__main__":
    main()
