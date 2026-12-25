# Architecture

![The module cli reads the list with tasks and starts shift, which holds the loop and the gate. shift uses three modules: proc runs the worker and the checks, place asks git for the folders work and check, the tree between them and the branch, and journal writes one line for each step into journal.jsonl.](diagrams/architecture.svg)

| Module | Its job |
|---|---|
| `tasks.py` | the list: reads it, checks every value, orders the tasks, matches paths |
| `proc.py` | runs one program with a clock, and ends everything that it has started |
| `place.py` | the two folders, and everything that we ask git to do |
| `journal.py` | the lines on the disk, the lock, and the story that the lines tell |
| `shift.py` | the loop, the gate, the stops |
| `cli.py` | the commands and the report |

## An attempt, step by step

1. The meters are asked. A line `attempt` is written.
2. The worker runs in `work`. A line `worker` follows, with the time and the bill.
3. The settings of git are compared, then the branch and `HEAD`. Both folders have a `HEAD` that names a commit and no branch.
4. `git add -A` and `git write-tree`, with an index of our own, turn `work` into a tree. The index begins empty, so git reads every file and does not trust a mark or a date.
5. The gate looks at the worker's exit code, at the changed paths, and at whether the same tree was refused before.
6. The tree is checked out in `check`. The task's check runs, then those of the finished tasks. After each one, the files of the tree are read again, everything else is deleted, and git's side of the folder (index, `HEAD`, locks, an unfinished merge) is put back.
7. If all is well: commit object, line `accept`, branch, and `work` is put on the new commit.
8. If not: line `refuse` with a reason, and `work` goes back to the last good commit. We look whether that has worked. If not, the folder is thrown away and made again.

## Where things lie

| Place | What |
|---|---|
| `.git/night-shift/lock` | one night-shift at a time in a repository |
| `.git/night-shift/NAME/journal.jsonl` | the journal of a run, and beside it our two indexes |
| `../REPOSITORY-night-shift-NAME/work`, `check` | the two folders, both worktrees of git without a branch |
| `refs/heads/night-shift/NAME` | the branch |

## The lines of the journal

`start` (the list, the first commit), `ready` (hashes of git's settings and hooks), `resume`, `first` (did the check pass before the work), `attempt`, `worker`, `refuse`, `accept`, `end_task` (attempts used up, no progress, skipped), `aside` (the worker failed three times in a row), `cost` (named by a person), `stop` (interrupted, minutes, dollars, cost unknown, worker fails, repository changed, folder trouble), `end`. Each has a number, and a number that is missing makes the journal invalid. Only a last line that was cut off is dropped.

## What `resume` does

It compares git's settings and the branch with the journal, and refuses if they differ (ADR 0004 and 0005). Then it deletes both folders and git's side of them, and makes them again from the last good commit. The attempt that was running has not been judged, so nothing of it may stay: no file beside the folders, no setting for one worktree. What a run had in the folders of `keep` is lost, too.

## Processes

On Windows, each program starts asleep, is put into a job object, and is then woken. The job ends with night-shift, also if night-shift is killed. On Linux and macOS, each program gets a session of its own, and its group is ended. If night-shift is killed there, the worker lives on, but it has inherited the lock, so `resume` refuses until it has ended.

## Numbers that were chosen

| Number | Value | Why |
|---|---|---|
| `MOST_OUTPUT` | 50 MB | a program that prints more is stopped before it fills the disk |
| `TAIL` | 6,000 bytes | the end of an output usually names the error, and the next attempt has to read it |
| `FAILURES` | 3 in a row | a provider that fails twice may be back at the third try (ADR 0007) |
| rules in a message | the last 20 | more would crowd out the task |
