"""A way through the guard: a token that lets one blocked call pass, with a reason and an entry in the log.

with_override wraps a pre-tool hook of the project. A blocked call passes only if there is a token for the rule
that blocked it, and only if the token gives a reason. The first such call uses the token up. Look at the two
force-pushes in the output: the first passes and the second does not.

Two limits. Nothing here checks who made the token, so it has to come from a place that the agent cannot write
to. And the token names a rule and not a command, so whatever else stands in the command passes too.
The project does not include this function. Standard library only.
"""
import sys
from dataclasses import dataclass
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "13-hooks-enforcement" / "snippets" / "project" / "hooks" / "src"))
from hook_system.hooks import ALLOW, Decision, deny_list  # noqa: E402


@dataclass
class Token:
    reason: str     # why, in prose
    who: str        # the person who gives it (nobody checks this)
    at: str         # when


def with_override(hook, tokens, log):
    """Wrap a pre-tool hook so a named, reasoned, single-use override can pass one call."""
    def gated(tool: str, args: str) -> Decision:
        decision = hook(tool, args)
        if decision.allow:
            return decision
        token = tokens.pop(decision.reason, None)          # one rule, one token
        if token is None or not token.reason.strip():      # no token, or no reason: stay blocked
            return decision
        log.append({"rule": decision.reason, "why": token.reason, "who": token.who,
                    "at": token.at, "command": f"{tool} {args}"})
        return ALLOW                                       # spent: the token is gone
    return gated


def show(label: str, decision: Decision) -> None:
    print(f"{label:34} -> {'allowed' if decision.allow else decision.reason}")


log: list = []
tokens = {
    "blocked: destructive SQL": Token("", "release-lead", "2026-10-15T10:02"),
    "blocked: force-push": Token("rewrite a leaked secret out of history", "release-lead", "2026-10-15T10:05"),
}
hook = with_override(deny_list(), tokens, log)
push = "git push --force origin main"

show("DROP TABLE, token has no reason", hook("sql", "DROP TABLE users"))
show("rm -rf /, no token for that rule", hook("bash", "rm -rf /"))
show("force-push, token for this rule", hook("bash", push))
show("force-push again, token spent", hook("bash", push))
print(f"override log: {log}")
print(f"tokens left: {sorted(tokens)}")
assert len(log) == 1 and list(tokens) == []
