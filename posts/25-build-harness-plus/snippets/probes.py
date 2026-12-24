"""Ask Build #2's sandbox and its deny-list hook about single commands, and print their answers unedited.

Nothing is executed. The first block uses the demo's allow-list, which contains python.

What to look for in the output: `None` means that the sandbox lets the command through. `python -c` gets one,
although it can run any code, and so does a relative path. In the last block, compare the spellings of one command.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "25-build-harness-plus" / "snippets" / "project" / "harness-plus" / "src"))

from harness_plus import Sandbox, deny_list  # noqa: E402

print("Sandbox(allow=['echo', 'python', 'pytest'], jail='/work').check:")
box = Sandbox(allow=["echo", "python", "pytest"], jail="/work")
for command in ["curl http://x", "python /etc/x.py", "echo hi; curl http://evil.example",
                "python -c __import__('os').system('id')"]:
    print(f"  {command!r:45} -> {box.check(command)!r}")

print("the jail test, Sandbox(allow=['cat'], jail='/work').check:")
cat = Sandbox(allow=["cat"], jail="/work")
for command in ["cat /work/sub/deep.txt", "cat /worksecrets/passwd", "cat notes.txt"]:
    print(f"  {command!r:45} -> {cat.check(command)!r}")

print("the default deny-list hook on the bash tool:")
hook = deny_list()
for command in ["rm -rf /", "rm -fr /", "rm -r -f /", "rm --recursive --force /",
                "git push --force", "git push -f origin main", "rm -rf /work/build"]:
    decision = hook("bash", {"command": command})
    verdict = "allowed" if decision.allow else decision.reason
    print(f"  {command!r:45} -> {verdict}")
