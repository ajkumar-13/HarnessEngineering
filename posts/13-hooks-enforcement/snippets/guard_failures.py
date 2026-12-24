"""What happens when the guard itself fails? Four small experiments with the project's hooks.

A pre-tool hook is a check that runs before a tool call. Parts 1 to 3 use one that reads the command with
shlex, Python's splitter for shell commands. An apostrophe in a comment makes shlex raise an error, although
a shell would run the command. Look at the number of executor calls: it says whether the command got through.
Part 4 gives the override of override.py a command that breaks two rules at once.

Nothing dangerous runs. In parts 1 to 3 the executor only writes down what reaches it, and part 4 only asks
the hook for its verdict. Standard library only.
"""
import contextlib
import io
import shlex
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "project" / "hooks" / "src")]
from hook_system.hooks import ALLOW, Decision, HookRegistry, block, deny_list, gated_call  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):     # override.py prints its own demo when it is loaded
    from override import Token, with_override

COMMAND = "rm -rf / # don't need it"


def no_broad_delete(tool: str, args: str) -> Decision:
    """Split the command into words, then look for rm on the root folder."""
    words = shlex.split(args)                       # raises ValueError on the lone apostrophe
    return block("blocked: recursive delete") if words[0] == "rm" and "/" in words else ALLOW


def fail_open(hook):
    """The tempting repair: a hook that crashes must not disturb the run."""
    def guarded(tool: str, args: str) -> Decision:
        try:
            return hook(tool, args)
        except Exception:
            return ALLOW
    return guarded


def fail_closed(hook):
    """The repair for a safety rule: no verdict means no, and the reason says so."""
    def guarded(tool: str, args: str) -> Decision:
        try:
            return hook(tool, args)
        except Exception as error:
            return block(f"blocked: the check itself failed ({type(error).__name__})")
    return guarded


def attempt(label: str, hook) -> int:
    """Send the command through one hook and count how often the executor was called."""
    reached: list = []

    def execute(tool: str, args: str) -> str:
        reached.append(args)
        return "ran"

    try:
        outcome = gated_call(HookRegistry().add_pre_tool(hook), "bash", COMMAND, execute)
    except ValueError as error:
        outcome = f"the harness gets a ValueError: {error}"
    print(f"{label:24} executor calls: {len(reached)}  {outcome}")
    return len(reached)


print(f"the command: {COMMAND}")
calls = [attempt("1. the hook as it is", no_broad_delete),
         attempt("2. inside fail_open", fail_open(no_broad_delete)),
         attempt("3. inside fail_closed", fail_closed(no_broad_delete))]
assert calls == [0, 1, 0]

# Part 4: the deny-list reports only the first rule that matches, and the token lifts that rule.
two_rules = "git push --force origin main; mkfs /dev/sda1"
log: list = []
hook = with_override(deny_list(), {"blocked: force-push": Token("undo a bad merge", "release-lead", "10:05")}, log)
verdict = hook("bash", two_rules)
print(f"4. one token, two rules  {two_rules} -> {'allowed' if verdict.allow else verdict.reason}")
assert verdict.allow and not deny_list()("bash", "mkfs /dev/sda1").allow
