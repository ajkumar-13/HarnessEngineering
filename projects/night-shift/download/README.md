# night-shift

You leave a list of tasks, each with a check. A worker of your choice (a coding agent, a local model, a script) tries them one after another on a branch of its own. In the morning, every commit on that branch has passed its check and the checks of all finished tasks before it.

Your files, your branch, your index and your stash are not touched by night-shift. Nothing is merged and nothing is pushed. This folder belongs to a project page on axonn.in, which explains how it was built and tested.

**It is no sandbox.** The worker is a program with your rights. It can read your files and use the network. If a model writes the commands, run all of it in a container or a virtual machine.

## Install

You need [uv](https://docs.astral.sh/uv/), and git 2.36 or later. In this folder:

```bash
uv sync --frozen --no-dev
uv run --no-dev night-shift --help
```

It needs Python 3.11 or later, which uv installs if you do not have it, and no other package.

## See it work, without a model

```bash
uv run --no-dev python scripts/demo.py
```

The script makes a small repository in a temporary folder, with three functions to be written. Its worker says that it is done and has done nothing, empties a test, breaks the first task while it works on the second, and then does everything right. You see what night-shift says to each of these.

## Use it on your own repository

Install the command, so that you can call it in any folder:

```bash
uv tool install .
```

(`uv tool uninstall night-shift` removes it again. If the command is not found afterwards, run `uv tool update-shell` and open a new terminal.) Then, in the top folder of your repository:

```bash
night-shift init
night-shift check
night-shift run
```

`init` writes the example list `night-shift.toml`. Put in your worker and your tasks before you go on. `check` looks for the files that the list names with `{here}`, runs every check once on the last commit, and changes nothing. `run` starts the night.

| Command | What it does |
|---|---|
| `init`, `check`, `run` | as above; `--list FILE` takes another list, and `run --name NAME` another name than the date |
| `status` | says in a few lines how each task stands, also while a run works |
| `report` | the whole story as Markdown; `--out FILE` writes it into a file |
| `resume` | goes on with a run that is not finished |
| `close` | deletes the two folders of a run |

`status`, `report` and `close` take the name of a run. Without one they mean the unfinished run, or else the newest.

The run starts from your last commit. What is not committed is not part of it. That holds for the files that your checks need, too: commit them first.

## The list

| In `[run]` | Meaning | If left out |
|---|---|---|
| `worker` | the program that does the work, as a list of words | has to be there |
| `max_attempts` | attempts for each task; one in which the worker ended with an error does not count | 3 |
| `max_minutes` | for one `run` or one `resume` | 480 |
| `worker_timeout`, `check_timeout` | seconds for one attempt, and for one check | 1800, 300 |
| `max_dollars` | for the whole run; the worker has to report its cost, and one attempt dearer than all before it can still cross the ceiling | no ceiling |
| `keep` | folders that may stay in the folder for checks, such as `.venv` | none |
| `allow_env` | variables that checks may see although their name looks like a secret | none |

| In `[[task]]` | Meaning |
|---|---|
| `id` | small letters, digits and hyphens |
| `goal` | what is to be done, for the worker |
| `check` | the program that decides, as a list of words; exit code 0 means passed |
| `files` | what the task may change: `*` in one folder, `**` through all folders below |
| `needs` | tasks that have to pass first |

`{here}` in `worker` or `check` is the folder of the list. A word is not split at spaces, and no shell reads it. If you need a shell, name it: `["bash", "-c", "make test"]`.

A check runs in a clean checkout, without ignored files. If it needs packages, let it install them, for example with `npm ci`, and name the folder in `keep`.

**A check needs an environment of its own.** If the worker and the check use the same Python, a package that the worker installs helps the check, and is missing on every other computer. And if your repository is installed there in editable mode (`pip install -e .`), the check tests your folder and not the change. night-shift cannot see such a mistake. This line gives a check an environment that is made for it and deleted afterwards:

```toml
check = ["uv", "run", "--isolated", "python", "-m", "unittest", "tests.test_clock"]
```

Plain `uv run` does that only in a repository with a `pyproject.toml`. In any other, it takes the virtual environment that is active, or the common Python.

**If `python` is not found,** or `check` prints "Python was not found": uv brings a Python and does not put it on the PATH. Write `["uv", "run", "--no-project", "python", "{here}/worker.py"]` for the worker, and the line above for a check.

## A worker

A worker is any program that reads one JSON message on its standard input, changes files in the folder where it starts, and ends with exit code 0. This one asks a local model that speaks the common chat format, and writes one file:

```python
import json, os, sys, urllib.request
from pathlib import Path

job = json.load(sys.stdin)
file = Path(job["files"][0])
ask = f"{job['goal']}\nAnswer with the whole new text of {file} and nothing else, without a code fence.\n"
ask += f"The file now:\n{file.read_text(encoding='utf-8') if file.exists() else '(there is none yet)'}\n"
ask += f"The last attempt: {job['report']}\nRules: {job['rules']}\n"
body = {"model": os.environ["WORKER_MODEL"], "messages": [{"role": "user", "content": ask}]}
request = urllib.request.Request(os.environ["WORKER_URL"], json.dumps(body).encode(), {"Content-Type": "application/json"})
answer = json.load(urllib.request.urlopen(request, timeout=600))
file.write_text(answer["choices"][0]["message"]["content"], encoding="utf-8", newline="\n")
```

For a hosted model, add its key as a header, and read the key from an environment variable. If you have a coding agent with a command for use without a person, let the worker start that command with the goal as its text.

The message has the keys `goal`, `files`, `check`, `attempt`, `report` (why the last attempt was refused, and the end of what was printed), `rules` (one sentence for each earlier refusal in this run) and `note`.

A worker can report its cost. It writes `{"dollars": 0.12, "input_tokens": 9000, "output_tokens": 800}` into the file named by the environment variable `NIGHT_SHIFT_USAGE`. With `max_dollars`, it has to.

## In the morning

```bash
night-shift report
git log --oneline night-shift/2026-12-25
```

These are the words in the table of the report:

| State of a task | Meaning |
|---|---|
| `passed` | there is a commit, and it has passed |
| `already passes` | the check passed when the turn of this task came, so nothing was tried; often the check is too weak, and sometimes an earlier task of the night has done the work; it does not count as passed |
| `attempts used up` | every attempt was refused, or changed nothing; the report says why |
| `no progress` | the same change came back |
| `skipped` | a task that it needs has not passed |
| `worker fails` | the worker ended with an error three times in a row; the task is set aside, and `night-shift resume` tries it again after the others |
| `open` | its turn did not come, or it waits for a task with `worker fails` |

And these stand behind `Ended`:

| The run ended with | What to do |
|---|---|
| `at the end of the list` | nothing; there is nothing left to try |
| `minutes` | `night-shift resume` gives it new minutes |
| `dollars` | `night-shift resume --max-dollars 8` sets a new ceiling for the whole run |
| `cost unknown` | look the cost up, then `night-shift resume --unknown-cost 0.40`; a worker that fails before it has written its bill ends here, too |
| `worker fails` | tasks are set aside, or the worker failed at two tasks one after the other; look at the worker or its provider, then `night-shift resume` |
| `interrupted` | `night-shift resume` |
| `still running, or killed` | wait, or `night-shift resume`; it refuses while the run still works |
| `given up` | nothing; you have ended it with `close --give-up` |
| `repository changed` | git's settings, hooks or ignore rules have changed; read them, then `night-shift resume --settings-ok` |
| `folder trouble` | the message names the file or git's reason; repair it, then `night-shift resume` |

Read the commits before you merge them. Then `night-shift close` deletes the two folders of the run, and leaves the branch and the journal. `night-shift close --give-up` ends a run that is not finished.

`resume` makes both folders again, because nobody has judged what the last attempt left there. So the folders in `keep` begin empty. If the branch is not where the journal says, for example because a worker moved or deleted it just before a kill, `resume` changes nothing and prints the command that puts it back.

Exit codes: 0 if all tasks have passed, 1 if some have not (or passed already) or the run stopped for another reason, 2 if the command could not do its work, 3 if a ceiling stopped the run (`minutes`, `dollars`, `cost unknown`). `check` ends with 1 if a check needs a look: it passes already, hangs, cannot start, or changes files of the repository.

## Where things are

The two folders of a run lie beside your repository, in `REPOSITORY-night-shift-NAME`. The journal is in `.git/night-shift/NAME/journal.jsonl`. It holds the end of what your worker and your checks have printed.

## What it does not do

- It does not see what lies outside its two folders. A check that shares an environment with the worker can pass with a package that no commit holds.
- It asks the check of a task for the first time when its turn comes. A commit of an earlier task can have turned it green, or red.
- It does not know whether the work is right. A check can be weak, and then weak work is committed.
- It does not watch your other branches, your tags, your stash, or files outside the repository. A worker can change them.
- It believes the bill that the worker writes.
- It does not run the hooks of your repository, and it does not sign commits.
- If you change git's settings in another window during a run, it stops.
- Submodules are not filled.

It was tested on Windows 10 with Python 3.11, 3.12 and 3.13. It has code for Linux and macOS, which nobody has run yet.

## Tests and evaluation

```bash
uv sync --frozen
uv run pytest
uv run python scripts/evaluate.py --quick
```

The tests take four to five minutes. The full evaluation, without `--quick`, takes half an hour to an hour and writes `docs/EVALUATION.md` again. `docs/ARCHITECTURE.md` explains the parts, and `docs/SECURITY.md` what they protect against and what not.

## Licence

MIT for the code, CC BY 4.0 for the text and the figure. See `LICENSE`.
