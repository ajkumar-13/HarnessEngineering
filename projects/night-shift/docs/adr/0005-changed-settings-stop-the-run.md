# 0005. Changed settings of git stop the run

- Status: accepted
- Date: 2026-12-25

## Context

A worktree shares the configuration, the hooks and `info/exclude` with the user's repository. A worker that changes them reaches the user's own work. But the user may also change them in another window, and we cannot tell the two apart.

## Decision

Before and after the checks of each attempt, we compare hashes of the settings, the hooks (in the folder that git uses, with all folders below) and the private ignore rules. A difference stops the run, with the names of what has changed. We restore nothing. `resume` goes on when the old state is back, or with `--settings-ok`. Keys that begin with `branch.` do not count, because every first push writes them.

## Consequences

- Independent tasks do not go on in this case. That is a lost night, and we prefer it to a hook that nobody knows about.
- `git config` in another window during a run stops it.
- Other branches, tags and the stash are not watched. A worker can change them.
