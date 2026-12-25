# 0004. The journal line comes before the branch

- Status: accepted
- Date: 2026-12-25

## Context

A commit that passed has to be written down in two places, the journal and the branch, and a kill can fall between them. If the branch moves first, `resume` finds a commit of which the journal knows nothing. It could be ours, the worker's or a person's.

## Decision

1. Write the commit object. No branch leads to it.
2. Write the line `accept` with the tree, the parent and the commit, and wait for the disk.
3. Move the branch, only if it is still at the parent.

`resume` compares. The branch is at the commit: nothing to do. The branch is at the parent, and `accept` is the last thing that happened: move it. Anything else: refuse, name both commits, change nothing.

Only night-shift moves the branch. `HEAD` of the worker's folder names a commit and not the branch. If it were on the branch, a commit of the worker would lie there until the gate has looked, and a kill in that moment would leave it there.

## Consequences

- A kill at any of these places loses at most the attempt that was running.
- A commit of the worker lies on no branch. `resume` makes the folders again, and git deletes the commit some day.
- If the worker moves the branch itself, with `git update-ref`, and night-shift is killed in the same attempt, `resume` refuses, because it cannot know who did it. The message has the command that puts the branch back, and `report` says that the branch is not at the last commit that passed.
- An attempt that was cut off does not count against `max_attempts`.
