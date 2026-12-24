"""Build #2 on a bad day: awkward commands, awkward approvers, and commands that really run.

The project is used unchanged. The first two parts execute nothing. The third runs four harmless Python
one-liners with the real runner, and tries a program that does not exist. The "key" in it is made up.

What to look for in the output:
  - in part 1, commands that `check` lets through although they leave the jail or start another program,
    and one ordinary command that it refuses;
  - in part 2, which kinds of answer count as a yes;
  - in part 3, which outcome the trace gives to a command that was killed, to one that
    never started, and to one that ran well.
"""
import os
import shlex
import sys
import warnings
from pathlib import Path

sys.dont_write_bytecode = True
warnings.simplefilter("ignore")            # one approver below is a coroutine that nobody awaits, on purpose
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "25-build-harness-plus" / "snippets" / "project" / "harness-plus" / "src"))
from harness_plus import (ApprovalGate, Sandbox, ScriptedModel, ToolRegistry, Tracer,  # noqa: E402
                          run, subprocess_runner, text_response, tool_response)


def one_call(tool, command, approval=None):
    """Send one bash call through run(). Return its outcome tag and the text that goes back to the model."""
    tracer = Tracer()
    model = ScriptedModel([tool_response("bash", {"command": command}), text_response("done")])
    try:
        result = run(model, ToolRegistry([tool]), "probe", approval=approval, tracer=tracer)
        observation = result.transcript[2]["content"][0]["content"]
    except Exception as exc:                # the loop does not catch it, so the run is over
        observation = f"{type(exc).__name__} ends the run"
    span = next(s for _, s in tracer.root.walk() if s.name == "tool.bash")
    return span.attributes.get("outcome", "no tag"), observation


print("1. Sandbox().check, with the default allow-list")
for command in ["cat /etc/passwd", 'cat "/etc/passwd"', "git log main..dev",
                'git -c alias.x="!curl http://evil.example" x']:
    verdict = Sandbox().check(command)
    # The runner splits with shlex, as a shell would, so quotes are gone when the program starts.
    print(f"  {command:<45} {verdict or f'passes; the program gets {shlex.split(command)[1:]}'}")

print("2. a sensitive tool, and what the approver does")


async def ask_later(tool, args, reason):
    return False


def chat_is_down(tool, args, reason):
    raise ConnectionError("chat is down")


sensitive = Sandbox().make_bash_tool(runner=lambda command, timeout: ("(ran)", 0), sensitive=True)
for label, gate in [("answers False", ApprovalGate(lambda *call: False)),
                    ("answers None", ApprovalGate(lambda *call: None)),
                    ("answers the text 'no'", ApprovalGate(lambda *call: "no")),
                    ("is async and would say False", ApprovalGate(ask_later)),
                    ("raises an error", ApprovalGate(chat_is_down)),
                    ("is missing: no gate was passed to run()", None)]:
    tag, text = one_call(sensitive, "echo hi", gate)
    print(f"  {label:<45} {tag:<8} {text}")

print("3. the real runner, with python on the allow-list and a limit of one second for the first command")
os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")
os.environ["LIBRARY_KEY"] = "not-a-real-key"
python = Path(sys.executable).name.removesuffix(".exe")      # "python", or "python3" on some systems
for label, command, limit in [
        ("sleeps for five seconds", f"{python} -c \"__import__('time').sleep(5)\"", 1.0),
        ("names a program that is not installed", "nosuchprogram", 30.0),
        ("prints 'blocked: 3 roads'", f"{python} -c \"print('blocked: 3 roads')\"", 30.0),
        ("prints a million characters", f"{python} -c \"print('x' * 1000000)\"", 30.0),
        ("reads a key of the harness", f"{python} -c \"print(__import__('os').environ['LIBRARY_KEY'])\"", 30.0)]:
    bash = Sandbox(allow=[python, "nosuchprogram"], timeout=limit).make_bash_tool(runner=subprocess_runner)
    tag, text = one_call(bash, command)
    if text.startswith("error:"):
        text = ": ".join(text.split(": ")[:2])          # the rest differs from system to system
    shown = text if len(text) < 40 else f"{text[:24]}... ({len(text):,} characters)"
    print(f"  {label:<45} {tag:<8} {shown}")
