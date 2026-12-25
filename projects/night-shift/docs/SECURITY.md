# Security notes

**night-shift is no sandbox.** The worker is a program with your rights. It can read your files, use the network and your keys, and change anything that you can change, also the journal and other branches. Run it in a container or a virtual machine if a model writes the commands.

## What the gate holds against

We assume a worker that makes mistakes, takes short cuts and says "done" too early. For its own branch, the gate checks these points on every attempt:

- Only paths that the task names are changed. Deleted, renamed and new files, modes, links and submodules count as well.
- The branch, `HEAD`, the `.git` files of both folders, and the settings, hooks (also in `core.hooksPath`) and private ignore rules of git are as they were. `HEAD` is on no branch, so a commit of the worker never lies on the night's branch.
- The task's own check and those of all finished tasks pass, on a checkout of exactly what will be committed.
- No check changes a file of the repository. What it does to git's index, `HEAD` or settings in its folder is undone before the next one.
- After a stop or a kill, `resume` makes both folders again, so nothing of an attempt that nobody has judged is left there.
- The worker's processes have ended, also those that it has started and forgotten.

## What it does not hold against

- **A worker that attacks.** It could write into the folder of the checks at the right moment, change the journal, or end night-shift.
- **A weak check.** The promise is "passed its checks", and never "is right". A check runs once, so one that passes by chance can let something through.
- **Files outside the repository.** Code that reads a file from the temporary folder passes here and fails elsewhere.
- **An environment that worker and check share.** A package that the worker installs into the Python of the check goes round the tree. An editable install of the same repository makes the check test another folder. A check needs an environment of its own, for example with `uv run --isolated`. Plain `uv run` is not enough in a repository without a `pyproject.toml`: it takes the virtual environment that is active, or the common Python.
- **The folders in `keep`.** The worker's code runs during a check and can change them.
- **Your other branches, tags and stash.** All worktrees of a repository share them. We tell the worker to leave them alone, and do not look.
- **Processes that hide.** On Linux and macOS, a program that starts a session of its own is not ended with the others. On Windows, a program started by a service, such as the task scheduler, is not ours either.
- **A bill that is too low.** The worker reports its own cost.

## Secrets

Checks run code that the worker has written. They do not get environment variables with KEY, TOKEN, SECRET or PASSWORD in the name, unless `allow_env` names them. The name decides, so a secret in a variable called `DATABASE_URL` stays visible. Files with secrets are not hidden at all. The worker itself gets the whole environment, because it usually needs a key.

The end of what a worker or a check prints is stored in `.git/night-shift/` and handed to the next attempt. If it prints a secret, the secret is in both.

## Dependencies

None at run time but Python's standard library and your `git`. The tools for development are pinned with hashes in `uv.lock`.

`pip-audit` found no known vulnerability in the 12 pinned packages on 2026-12-25.
