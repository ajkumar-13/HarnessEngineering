# 0006. Minutes for a session, dollars for the run

- Status: accepted
- Date: 2026-12-25

## Context

Two ceilings, and a run that can be resumed. If both held for the whole run, a `resume` after `minutes` would stop at once. If both held for a session, five resumes would cost five times the ceiling.

## Decision

- `max_minutes` holds for one `run` or `resume`. A worker or a check that reaches the end of it is ended, and its attempt is lost.
- `max_dollars` holds for the whole run. Before each attempt we ask whether the money spent, plus the dearest attempt so far, would cross it. `resume --max-dollars` sets another ceiling.
- With a ceiling, an attempt that did not report its cost stops the run. A person names the sum with `resume --unknown-cost`, and that sum also counts as the dearest attempt.

## Consequences

- The first attempt has no earlier one to compare with. An attempt that costs more than all before it can cross the ceiling, once.
- The figures come from the worker. One that reports too little gets past the ceiling, but never past the gate.
