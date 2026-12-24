"""Four gates in a row, and a trace that can say which of them stopped a call.

Each call meets the deny-list hook of post 13's project, the permission table of permissions.py, an approver who
plays the person and says no, and the wrapper in sandbox.py. The outcome is `blocked` (hook), `denied` (table or
approver), `refused` (sandbox) or `ok`.

Compare the last two columns. The naive tag knows only the hook and the approver, so it calls the sandbox's
refusal `ok`. One weakness remains in the better version too: it reads the outcome from the returned text, so a
command that was killed at the time limit is also called `refused`, although it had started.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "posts" / "13-hooks-enforcement" / "snippets" / "project" / "hooks" / "src")]
from hook_system.hooks import deny_list  # noqa: E402
from permissions import decide  # noqa: E402
from sandbox import default_allow, sandboxed_run  # noqa: E402

HOOK = deny_list()                                              # the five patterns of post 13
CALLS = [
    ("deployer", "bash", {"command": "rm -rf ~"}),
    ("deployer", "deploy", {"target": "production"}),
    ("deployer", "bash", {"command": "git status ../work-private"}),
    ("deployer", "bash", {"command": "git status --short"}),
]


def approver(tool: str, args: dict) -> bool:
    """Plays the person who is asked. This one says no."""
    return False


def gated_call(role: str, tool: str, args: dict, jail: Path) -> tuple:
    """Run one call through the four gates; return (outcome, the gate that decided, what came back)."""
    decision = HOOK(tool, str(args.get("command", args)))      # 1. the hook, before anything runs
    if not decision.allow:
        return "blocked", "hook", decision.reason
    verdict = decide(role, tool, args)                          # 2. the permission table
    if verdict == "deny" or (verdict == "ask" and not approver(tool, args)):   # 3. the approver
        return "denied", "approver" if verdict == "ask" else "permission", f"{verdict}: refused"
    if tool == "bash":                                          # 4. the sandbox, inside the tool
        observation = sandboxed_run(args["command"], jail=jail, allow=default_allow(), log=lambda line: None)
        outcome = "refused" if observation.startswith("blocked:") else "ok"
        return outcome, "sandbox" if outcome == "refused" else "none", observation
    return "ok", "none", f"{tool} ran"


def naive_tag(outcome: str) -> str:
    """A tag that knows only the hook and the approver, and calls everything else a success."""
    return outcome if outcome in ("blocked", "denied") else "ok"


def run() -> list:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        jail = Path(tmp, "work")
        jail.mkdir()
        (jail / "README.txt").write_text("the task's only file\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=jail, check=True)
        return [(tool, args, *gated_call(role, tool, args, jail)) for role, tool, args in CALLS]


if __name__ == "__main__":
    print(f"{'call':<36} {'decided by':<11} {'outcome':<8} naive tag")
    for tool, args, outcome, gate, _ in run():
        shown = f"{tool} {args.get('command') or args.get('target')}"
        print(f"{shown:<36} {gate:<11} {outcome:<8} {naive_tag(outcome)}")
