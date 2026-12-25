# 0001. Checks run in a folder of their own

- Status: accepted
- Date: 2026-12-25

## Context

After an attempt, the worker's folder holds more than git sees: ignored files, installed packages, empty folders, a repository inside the repository. A check that runs there can pass because of something that no commit will contain. We measured one more danger: `git clean` follows a Windows junction that stands in place of a tracked folder, and deletes the files at its other end.

| Way | Why not |
|---|---|
| Run the check where the worker has worked | passes with files that are not in the commit |
| Delete ignored files first | every virtual environment is built again for the worker, and a junction or a nested repository still slips through |
| A second folder, filled only from the tree that git has written | chosen |

## Decision

When the worker has ended, `work` is written as a git tree, with a fresh index of our own. The gate reads the paths from this tree, checks it out in `check`, and runs every check there. The commit is made from the same tree, without looking at the folder again.

## Consequences

- What was checked is what is committed. There is no moment between the two in which a program that is still running can change it.
- A project takes twice the room on the disk, and a check may have to install its packages for itself.
- Files outside both folders, such as the temporary folder or a Python that worker and check share, are not covered. The habit `file elsewhere` of the evaluation gets through in this way.
