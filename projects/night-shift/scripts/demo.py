"""One short night with a worker that behaves badly on purpose. No model, no key, nothing outside a temporary folder.

    python scripts/demo.py

It makes a small repository, writes a list with three tasks, starts night-shift, and shows the report and the branch.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import ferry


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="night-shift-demo-", ignore_cleanup_errors=True) as folder:
        repository = ferry.make(Path(folder) / "ferry")
        worker = [sys.executable, str(Path(__file__).with_name("bad_worker.py")), "demo"]
        (repository / "night-shift.toml").write_text(ferry.night_list(worker), encoding="utf-8")
        # The checks of the example start "python". Let that be the Python that runs this script.
        env = os.environ | {"PATH": os.pathsep.join([str(Path(sys.executable).parent), os.environ.get("PATH", "")])}

        def night_shift(*args: str) -> int:
            print(f"\n$ night-shift {' '.join(args)}", flush=True)
            return subprocess.run([sys.executable, "-m", "night_shift", *args], cwd=repository, env=env, check=False).returncode

        night_shift("check")
        code = night_shift("run", "--name", "demo")
        night_shift("report")
        print("\n$ git log --oneline night-shift/demo")
        print(ferry.git(repository, "log", "--oneline", "night-shift/demo"))
        night_shift("close")
        return code


if __name__ == "__main__":
    sys.exit(main())
