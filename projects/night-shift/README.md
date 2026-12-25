# night-shift

`hrn-p01` of the Harness Engineering series. You leave a list of tasks, each with a check. A worker of your choice tries them one after another on a branch of its own, and every commit on that branch has passed its check and the checks of all finished tasks before it. It goes on from [the capstone](hrn-026), whose driver keeps its state in memory, runs its checks inside itself and looks at each task once. It uses ideas from posts [05](hrn-005), [08](hrn-008), [11](hrn-011), [14](hrn-014), [18](hrn-018) and [19](hrn-019).

The page for readers is `index.md`. This file and `docs/` are for people who work on the code. `project.yaml` holds the state of the release.

## Where things are

| Path | What it holds |
|---|---|
| `index.md`, `frontmatter.yaml`, `diagrams/` | the page on the website |
| `download/` | the readers' manual, the list of files they get, and the archive |
| `src/night_shift/` | the list, the processes, the two folders, the journal, the loop and the commands |
| `scripts/demo.py` | one short night with a worker that behaves badly on purpose |
| `scripts/ferry.py`, `scripts/bad_worker.py`, `scripts/kill_at.py` | the example repository, the workers with one bad habit each, and a run that ends itself at a chosen place |
| `scripts/evaluate.py` | the evaluation, which writes `docs/EVALUATION.md` and `docs/EVALUATION.json` |
| `docs/ARCHITECTURE.md`, `docs/adr/` | the parts, an attempt step by step, and seven decisions |
| `docs/SECURITY.md` | what the gate holds against, and what is left open |

## Quickstart

From this directory, with [uv](https://docs.astral.sh/uv/) and git 2.36 or later:

```bash
uv sync --frozen
uv run python scripts/demo.py
```

`download/README.md` shows the rest: a list of your own, a worker, the commands, and what each result means.

## Checks

```bash
uv run pytest --cov=src --cov-fail-under=90
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run python scripts/evaluate.py
```

After a change to a file that readers get, build the archive again with `readerzip.py` of the shared standard. After a new evaluation, run `diagrams/src/02-bad-habits.py` again and compare the numbers on the page.

## What was measured

Of 16 workers with one bad habit each, a plain loop let 10 get a bad commit through, and night-shift 2: the worker that writes down the answers of the test, and the one that needs a file outside the repository. No check in the repository can see either of them. We killed runs 235 times, at every line of the journal and after every call of git, and each of them ended with the same branch. (Six kills came before the first line, so there was nothing to resume, and the run was started again.) `docs/EVALUATION.md` has the tables and what they do not show.

## Limits

- It is no sandbox. The worker has the rights of the user. A model that writes commands belongs in a container or a virtual machine.
- A check can be weak, and then weak work is committed. The promise is "passed its check", and never "is right".
- A check needs an environment of its own, for example with `uv run --isolated`. One that shares a Python with the worker can pass with a package that no commit holds.
- It costs what the worker costs, and it believes the worker's bill.
- Tested on Windows only, with Python 3.11, 3.12 and 3.13. The part for Linux and macOS (process groups, the inherited lock, links) has not run yet.
- No language model has worked in it yet, and no person other than its author has attacked or used it.

## Contributing

The series takes no outside contributions, and corrections go through its website. The owner is Ajay.

Licence: MIT for the code, CC BY 4.0 for the text and the figures (see `LICENSE`).
