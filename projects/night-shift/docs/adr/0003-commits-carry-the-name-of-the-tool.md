# 0003. Commits carry the name of the tool

- Status: accepted
- Date: 2026-12-25

## Context

The commits could carry the identity of the user. Then nobody could tell them later from work that a person has seen, and a machine without a configured identity could not commit at all.

## Decision

Author and committer are `night-shift <night-shift@localhost>`. The commits are not signed, and no hook of the repository runs. The message is the id and the first line of the goal, and below it the check that has passed.

## Consequences

- `git log --author=night-shift` finds everything that was made unwatched.
- A rule such as "every commit is signed" is met by the person who merges, for example with a squash.
- A hook that formats or lints does not run. Whoever relies on it makes it a check.
