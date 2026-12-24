"""Two boards that look right and are not: claiming a task by moving its file.

Do not copy these two functions. They are the first two versions of the board in post 17, and they are here to
be raced. Eight threads empty a board of 400 tasks, all starting together, as in claim_race.py:

  rename and trust   the task is mine if os.rename raised no error
  rename and check   the same, and afterwards look whether the file has arrived and the old one is gone

A run counts if at least one task went to two agents. What to look for: whether the check brings the count to
zero, and the last column, where the folder looks perfect all the same. The counts measure the computer, its
system and its filesystem, and they change from run to run. It takes about a minute.
"""
import os
import platform
import sys
import tempfile
import threading
from pathlib import Path

sys.dont_write_bytecode = True
TASKS, THREADS = 400, 8


def rename_and_trust(root, agent):
    for name in sorted(p.name for p in (root / "open").iterdir()):
        try:
            os.rename(root / "open" / name, root / "claimed" / f"{name}.{agent}")
        except OSError:
            continue
        return name
    return None


def rename_and_check(root, agent):
    for name in sorted(p.name for p in (root / "open").iterdir()):
        src, dst = root / "open" / name, root / "claimed" / f"{name}.{agent}"
        try:
            os.rename(src, dst)
        except OSError:
            continue
        if dst.exists() and not src.exists():   # too late: another rename can still change this
            return name
    return None


def one_run(claim):
    """Empty one board. Returns (claims beyond the first for a task, claims reported, files in claimed/)."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for state in ("open", "claimed"):
            (root / state).mkdir()
        for i in range(TASKS):
            (root / "open" / f"task-{i:03d}").write_text("", encoding="utf-8")
        claims, lock = [], threading.Lock()
        barrier = threading.Barrier(THREADS)

        def agent(name):
            barrier.wait()
            while any((root / "open").iterdir()):
                task = claim(root, name)
                if task is not None:
                    with lock:
                        claims.append(task)

        threads = [threading.Thread(target=agent, args=(f"agent-{i}",)) for i in range(THREADS)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        return len(claims) - len(set(claims)), len(claims), len(list((root / "claimed").iterdir()))


def main():
    print(f"platform: {platform.system()}; {TASKS} tasks, {THREADS} threads per run")
    for label, claim, runs in (("rename and trust", rename_and_trust, 8), ("rename and check", rename_and_check, 20)):
        results = [one_run(claim) for _ in range(runs)]
        bad = sum(1 for doubles, _, _ in results if doubles)
        files = sorted({f for _, _, f in results})
        print(f"{label}: runs with a double claim: {bad} of {runs}; files in claimed/ per run: {files}")


if __name__ == "__main__":
    main()
