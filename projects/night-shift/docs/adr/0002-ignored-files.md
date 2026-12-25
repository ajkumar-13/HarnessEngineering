# 0002. Ignored files stay with the worker and go from the checks

- Status: accepted
- Date: 2026-12-25

## Context

Ignored files are often expensive (`.venv`, `node_modules`), so nobody wants to lose them after every refused attempt. They are also a good place to hide something.

## Decision

- In `work`, ignored files stay from one attempt to the next. After ADR 0001 they cannot reach a check.
- In `check`, everything that is not in the tree is deleted after each check. The list can name folders in `keep` that may stay. The default is none.
- A name in `keep` is refused if the repository has files in that folder.
- An untracked `.gitignore` inside a tracked folder is deleted when `work` is put back. It can hide itself, and then every new file beside it, from all later attempts.

## Consequences

- A check cannot leave something for the next one, except in a folder that a person has named. The code of the worker runs during a check and can change what lies there. That is the price of `keep`.
- A check with `uv run` or `npm ci` installs again each time, until somebody names the folder.
