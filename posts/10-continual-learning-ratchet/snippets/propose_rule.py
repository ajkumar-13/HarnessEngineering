"""A new rule goes into a waiting room and not straight into the memory file (post 10, section 4).

propose_rule() writes two notes. The proposed line goes to AGENTS.proposed.md, and a person moves it into AGENTS.md
or doesn't. A description of the check that should enforce it goes to .checks/enforce.txt. That second file is a
to-do list: nothing is enforced until somebody has built the hook.

The demo proposes Osmani's example, the commented-out test. Look at the last line of the output: the real memory
file is exactly as it was.
"""
import tempfile
from pathlib import Path


def propose_rule(cwd: str | Path, rule: str, why: str, check: str) -> None:
    """Stage a rule for review, with a note of the check that should stand behind it.

    The rule lands in a staging file; a person moves accepted lines into AGENTS.md.
    ``why`` is the provenance: the failure it came from, with a date or issue id.
    ``check`` is only written down here. Somebody still has to build it.
    """
    proposed = Path(cwd, "AGENTS.proposed.md")
    with proposed.open("a", encoding="utf-8") as f:      # a person reviews this
        f.write(f"- {rule} [{why}]\n")

    enforce = Path(cwd, ".checks", "enforce.txt")
    enforce.parent.mkdir(parents=True, exist_ok=True)
    with enforce.open("a", encoding="utf-8") as f:       # a to-do list for hooks, not a hook
        f.write(f"{check}\n")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        live = Path(d, "AGENTS.md")
        live.write_text("# Project rules\n- Use `uv add` to add a dependency. [#412, 2026-05-02]\n",
                        encoding="utf-8")
        before = live.read_text(encoding="utf-8")
        propose_rule(d, "Never comment out tests; delete them or fix them.",
                     "#455, 2026-06-08",
                     "pre-commit: fail if the diff adds '.skip(' or 'xit('")
        for name in ("AGENTS.proposed.md", ".checks/enforce.txt"):
            print(f"{name}:")
            print("  " + Path(d, name).read_text(encoding="utf-8").rstrip("\n"))
        print(f"AGENTS.md unchanged: {live.read_text(encoding='utf-8') == before}")
