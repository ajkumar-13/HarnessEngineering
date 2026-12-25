"""Start night-shift in a process that ends itself, without any tidying, at one chosen place.

    python kill_at.py before 7 run          just before line 7 of the journal is written
    python kill_at.py half 7 run            in the middle of line 7
    python kill_at.py after 7 run           just after line 7
    python kill_at.py git 7 run             just after the seventh call of git

The rest of the command goes to night-shift. The process ends with code 99, or as usual if it never gets to the place.
"""

from __future__ import annotations

import json
import os
import sys

from night_shift import cli, journal, place


def main() -> int:
    moment, count, rest = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    write, git, calls = journal.Journal.write, place.git, [0]

    def dying_write(self: journal.Journal, what: str, **more) -> None:
        here = len(self.records) + 1 == count
        if here and moment == "before":
            os._exit(99)
        if here and moment == "half":
            os.write(self.fd, json.dumps({"n": count, "what": what, **more}).encode()[:25])
            os._exit(99)
        write(self, what, **more)
        if here and moment == "after":
            os._exit(99)

    def dying_git(*args, **more) -> str:
        out = git(*args, **more)
        calls[0] += 1
        if moment == "git" and calls[0] == count:
            os._exit(99)
        return out

    journal.Journal.write, place.git = dying_write, dying_git  # type: ignore[method-assign]
    return cli.main(rest)


if __name__ == "__main__":
    sys.exit(main())
