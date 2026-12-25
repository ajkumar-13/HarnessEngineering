# 0007. A worker that fails at a task sets it aside

- Status: accepted
- Date: 2026-12-25

## Context

A provider that is down, a key that has expired and a worker with a typing mistake look alike: the worker ends with an error. It says nothing about the task, or the task is the reason, and we cannot see which. If it counted as an attempt, an hour without a network would give up every task of the night. If it stopped the run, one task that the worker cannot do would take the night from all the others.

An agent that ends without an error and has changed nothing is another case. "I cannot do this" is an ordinary answer.

## Decision

- An attempt in which the worker ended with an error or could not start does not count against `max_attempts`. After three of them in a row at one task, the task is set aside with the state `worker fails`, and the night goes on. A task that needs it waits, and stays `open`.
- If the next task also begins with three of them, the worker has failed six times in a row. That is no longer about one task, and the run stops with `worker fails`.
- A list that ends with tasks set aside also stops with `worker fails`. It is not finished, and `resume` tries them again: first the tasks that were not set aside, then these.
- An attempt that changed nothing counts like any other. It is never called the same change coming back. The same holds for one that took too long or printed too much.
- With `max_dollars`, a failure without a bill stops the run at once with `cost unknown`. These failures add up over the sessions, so that the third one sets the task aside.

## Consequences

- Every session ends. A task has at most `max_attempts` attempts that count, and at most two failures before each of them.
- A task that always breaks the worker costs three calls in each session, until a person takes it out of the way with `close --give-up` and a new list.
- If the provider is down, two tasks notice it, with six calls. The others keep all their attempts.
