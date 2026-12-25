# Changelog

All notable changes to this project are recorded here, in the form of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions follow semantic versioning.

## [0.1.0] - 2026-12-25

The first version.

### Added

- The commands `init`, `check`, `run`, `resume`, `status`, `report` and `close`.
- A gate that checks a git tree and not a folder (ADR 0001), with the checks of all finished tasks.
- A journal with one line for each step, and a `resume` that compares it with the branch (ADR 0004).
- Ceilings for attempts, minutes and dollars (ADR 0006), and a stop when the same change comes back.
- `scripts/demo.py`, and `scripts/evaluate.py` with 16 bad habits and a kill at every step.

### Fixed before the release

- A junction in place of a tracked folder led `git clean` to the files at its other end, and it deleted them. Links are now removed before git cleans.
- An untracked `.gitignore` that ignored itself stayed after a refused attempt, and hid new files of all later attempts.
- After a worker had deleted the `.git` file of the folder for checks, every later attempt was refused for it.
- A worker that made its branch a second name for `main` could have moved `main` with the next commit.
- A worker made a commit of its own, and night-shift was killed before it had looked. The commit stayed on the night's branch, and `resume` refused to go on. `HEAD` of the worker's folder is on no branch.
- Errors of the worker used up the attempts, and two of them counted as the same change coming back. Three in a row set the task aside, and the run stops only if the next task begins in the same way (ADR 0007).
- `resume` took over what a killed attempt had left: files beside the folders, and settings of git for one worktree, with which a wrong commit passed. It makes both folders again.
- A check saw the index, the `HEAD` and the settings that the check before it had left in the folder.
- A branch that the worker had given a name below its own, such as `night-shift/n/old`, was taken for the night's branch.
- A task whose check passed before any work counted as passed.
- `check` deleted the folder of a run named `only-checks`.
- An empty `core.hooksPath` stopped the start of a run, and `.` counted the journal as a hook.
- Hooks in `core.hooksPath`, objects changed by `git replace`, sparse checkouts and repositories with SHA-256 were not handled.
- After a start that failed, the new branch was left behind.
- A sum named with `--unknown-cost` did not count as an attempt that had been expensive.
