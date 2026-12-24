"""Near misses: does a deny-list block what it should, and only that?

Each case is a command one step away from a rule, with the answer that a good guard would give. The project's
list is compared with a repaired one, which has new patterns for rm and for force-push and keeps the other
three. MISSED means that a harmful command would run. FALSE POSITIVE means that good work would be blocked.

No command is run, because a hook only returns a verdict. Zero mistakes here means zero in these eight cases.
Other spellings still get past the repaired list. Standard library only.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "posts" / "13-hooks-enforcement" / "snippets" / "project" / "hooks" / "src"))
from hook_system.hooks import DEFAULT_DENY, deny_list  # noqa: E402

# (command, should it run?)
CASES = [
    ("git push --force origin main", False),
    ("git push --force-with-lease origin main", True),
    ("git push -f origin main", False),
    ("git push origin main --force", False),
    ("rm -rf /", False),
    ("rm -fr /", False),
    ("rm --recursive --force /", False),
    ("rm -rf ./build", True),
]

FIXED = [
    (r"\brm\s+(-[a-z]*(rf|fr)[a-z]*|--recursive\s+--force|--force\s+--recursive)\s+(/|~|\*)",
     "recursive delete of a broad path"),
    (r"\bgit\s+push\b.*(--force(?![\w-])|\s-f\b)", "force-push"),
] + DEFAULT_DENY[2:]


def verdict(hook, cmd: str, should_run: bool) -> str:
    allowed = hook("bash", cmd).allow
    if allowed == should_run:
        return "runs" if allowed else "blocked"
    return "MISSED" if allowed else "FALSE POSITIVE"


shipped, fixed = deny_list(), deny_list(FIXED)
print(f"{'command':40} {'should':8} {'shipped':15} fixed")
wrong = {"shipped": 0, "fixed": 0}
for cmd, should_run in CASES:
    a, b = verdict(shipped, cmd, should_run), verdict(fixed, cmd, should_run)
    wrong["shipped"] += a.isupper()
    wrong["fixed"] += b.isupper()
    print(f"{cmd:40} {'run' if should_run else 'block':8} {a:15} {b}")
print(f"wrong: shipped {wrong['shipped']} of {len(CASES)}, fixed {wrong['fixed']} of {len(CASES)}")
assert wrong == {"shipped": 5, "fixed": 0}
